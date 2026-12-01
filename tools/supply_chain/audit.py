"""Independent supply-chain evidence for P2 (no production dependency changes).

Download exact pinned runtime wheels, verify against the corresponding PyPI
release's non-yanked SHA256 metadata, then install from that wheelhouse only
in a new venv. Emit a per-platform hash-lock candidate and dependency SBOM.
No redistribution of wheel bytes and no claim that lock entries equal
the installed Tauri binary's complete component inventory.
"""
import argparse
import base64
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import tomllib
from urllib.parse import quote
from urllib.request import Request,urlopen
import venv

ROOT=Path(__file__).resolve().parents[2]

def normal(name):
    return re.sub(r'[-_.]+','-',name).lower()

def pins(text):
    result={}
    for line in text.splitlines():
        line=line.split('#',1)[0].strip()
        if not line:continue
        m=re.fullmatch(r'([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9][A-Za-z0-9_.+-]*)',line)
        if not m:raise ValueError('Unpinned or unsupported requirement: '+line)
        key=normal(m[1])
        if key in result:raise ValueError('Duplicate dependency: '+key)
        result[key]=m[2]
    if not result:raise ValueError('Empty requirements')
    return result

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verified_release_wheel(path,name,version,release):
    if normal(release['info']['name'])!=name or release['info']['version']!=version:
        raise ValueError('Wrong PyPI release identity')
    matches=[x for x in release['urls'] if x['filename']==path.name and x.get('packagetype')=='bdist_wheel' and not x.get('yanked')]
    if len(matches)!=1:raise ValueError('Missing or yanked release wheel: '+path.name)
    meta=matches[0];actual=digest(path)
    if not re.fullmatch('[a-f0-9]{64}',meta['digests']['sha256']) or actual!=meta['digests']['sha256'] or path.stat().st_size!=meta['size']:
        raise ValueError('PyPI wheel hash or size mismatch: '+path.name)
    return dict(name=name,version=version,filename=path.name,sha256=actual,size_bytes=meta['size'],
                metadata_url=f'https://pypi.org/pypi/{name}/{version}/json',published=meta.get('upload_time_iso_8601'))

def fetch_release(name,version):
    url='https://pypi.org/pypi/'+quote(name,safe='')+'/'+quote(version,safe='')+'/json'
    req=Request(url,headers={'Accept':'application/json','User-Agent':'TriboLab-P2-supply-chain-audit/1'})
    with urlopen(req,timeout=30) as r:
        if not r.url.startswith('https://pypi.org/'):raise ValueError('Unexpected metadata redirect')
        data=r.read(8*1024*1024+1)
        if len(data)>8*1024*1024:raise ValueError('PyPI metadata too large')
        return json.loads(data)

def run(args,env,capture=False):
    return subprocess.run([str(x) for x in args],cwd=ROOT,env=env,check=True,timeout=300,
                          capture_output=capture,encoding='utf-8' if capture else None).stdout

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def component(ecosystem,name,version,ref,scope,hashes=(),extra=()):
    return dict(type='library',name=name,version=version,**{'bom-ref':ref},
                purl='pkg:'+ecosystem+'/'+quote(name,safe='/')+'@'+quote(version,safe=''),
                hashes=list(hashes),properties=[dict(name='tribolab:evidence:scope',value=scope),*extra])

def npm_components(lock):
    rows=[]
    for path,v in sorted(lock['packages'].items()):
        if not path:continue
        name=v.get('name') or path.rsplit('node_modules/',1)[-1]
        version=v['version'];integrity=v.get('integrity','')
        m=re.fullmatch(r'(sha512|sha384|sha256|sha1)-([A-Za-z0-9+/=]+)',integrity)
        if not m or not v.get('resolved','').startswith('https://registry.npmjs.org/'):
            raise ValueError('Missing registry integrity for '+path)
        raw=base64.b64decode(m[2],validate=True)
        if len(raw)!={'sha512':64,'sha384':48,'sha256':32,'sha1':20}[m[1]]:raise ValueError('Invalid npm digest length')
        rows.append(component('npm',name,version,'npm:'+path,'npm lock; dev/optional/all platforms',
                              [dict(alg='SHA-'+m[1][3:],content=raw.hex())],
                              [dict(name='tribolab:lock:path',value=path),dict(name='tribolab:license:declared',value=str(v.get('license','not recorded')))]))
    return rows

def cargo_components(lock):
    rows=[]
    for v in lock['package']:
        name,version=v['name'],v['version'];source=v.get('source','local')
        if source=='local':
            if name!='tribolab3d':raise ValueError('Unexpected local Cargo package: '+name)
            continue
        checksum=v.get('checksum','')
        if not source.startswith('registry+') or not re.fullmatch('[a-f0-9]{64}',checksum):
            raise ValueError('Unpinned/non-registry Cargo package: '+name)
        rows.append(component('cargo',name,version,f'cargo:{name}@{version}:{source}','Cargo lock; all target platforms/build graph',
                              [dict(alg='SHA-256',content=checksum)],
                              [dict(name='tribolab:source',value=source),dict(name='tribolab:license:declared',value='not recorded in Cargo.lock')]))
    return rows

def main(output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('PIP_') and k!='PYTHONPATH'}
    env['PIP_CONFIG_FILE']=os.devnull;env['PYTHONUTF8']='1';env['PYTHONNOUSERSITE']='1'
    expected=pins((ROOT/'requirements-prototype.txt').read_text(encoding='utf-8'))
    req=ROOT/'requirements-prototype.txt'
    with tempfile.TemporaryDirectory(prefix='tribolab-wheelhouse-') as tmp:
        tmp=Path(tmp);wheels=tmp/'wheels';wheels.mkdir()
        run([sys.executable,'-m','pip','--isolated','--disable-pip-version-check','download','--index-url','https://pypi.org/simple',
             '--no-cache-dir','--only-binary=:all:','--no-deps','-r',req,'-d',wheels],env)
        rows=[]
        for path in sorted(wheels.iterdir()):
            if path.suffix!='.whl':raise ValueError('Source distribution is forbidden')
            name=normal(path.name.split('-',1)[0])
            if name not in expected:raise ValueError('Unexpected wheel '+path.name)
            rows.append(verified_release_wheel(path,name,expected[name],fetch_release(name,expected[name])))
        if len(rows)!=len(expected) or {r['name'] for r in rows}!=set(expected):raise ValueError('Wheel inventory mismatch')
        lock=output/'runtime-platform.lock.txt'
        lock.write_text(''.join(f"{r['name']}=={r['version']} --hash=sha256:{r['sha256']}\n" for r in sorted(rows,key=lambda x:x['name'])),encoding='utf-8')
        # If a checked-in, platform-specific accepted hash lock exists, require
        # exact equality. First-run outputs are candidates for review.
        lock_id=f'{sys.platform}-{platform.machine().lower()}-cp{sys.version_info.major}{sys.version_info.minor}'
        accepted=ROOT/'tools/supply_chain/locks'/f'{lock_id}.txt'
        if accepted.is_file() and accepted.read_text(encoding='utf-8')!=lock.read_text(encoding='utf-8'):
            raise ValueError('Accepted hash lock drift: '+lock_id)
        venv.EnvBuilder(with_pip=True,clear=True).create(tmp/'venv')
        py=tmp/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        run([py,'-m','pip','--isolated','--disable-pip-version-check','install','--no-index','--find-links',wheels,
             '--require-hashes','--only-binary=:all:','-r',lock],env)
        run([py,'-m','pip','--isolated','--disable-pip-version-check','check'],env)
        metadata=json.loads(run([py,'-c',
            "import json,importlib.metadata as m,pydantic,reportlab,PIL,charset_normalizer; "
            "print(json.dumps([{'name':d.metadata['Name'],'version':d.version,'license_expression':d.metadata.get('License-Expression'),"
            "'license':d.metadata.get('License'),'license_files':d.metadata.get_all('License-File') or [],"
            "'requires_dist':d.requires or []} for d in m.distributions()],ensure_ascii=True))"],env,True))
        installed={normal(r['name']):r for r in metadata}
        if set(installed)-set(expected)-{'pip','setuptools'} or any(installed.get(k,{}).get('version')!=v for k,v in expected.items()):
            raise ValueError('Clean venv runtime inventory mismatch')
        save(output/'runtime-metadata.json',[installed[k] for k in sorted(expected)])
        save(output/'wheel-manifest.json',dict(schema='tribolab-wheel-evidence/1',platform=lock_id,
             python=sys.version,verified_against_pypi=True,accepted_lock_checked=accepted.is_file(),
             no_index_install=True,pip_check=True,components=rows))
    packages=[]
    for r in rows:
        meta=installed[r['name']]
        packages.append(component('pypi',r['name'],r['version'],'pypi:'+r['name'],
            'runtime verified wheel, installed no-index in fresh venv',[dict(alg='SHA-256',content=r['sha256'])],
            [dict(name='tribolab:wheel',value=r['filename']),
             dict(name='tribolab:license:declared',value=str(meta['license_expression'] or meta['license'] or 'not declared'))]))
    npm=npm_components(json.loads((ROOT/'apps/desktop/package-lock.json').read_text(encoding='utf-8')))
    cargo=cargo_components(tomllib.loads((ROOT/'apps/desktop/src-tauri/Cargo.lock').read_text(encoding='utf-8')))
    manifest=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']
    save(output/'sbom.cdx.json',dict(bomFormat='CycloneDX',specVersion='1.6',version=1,
         metadata=dict(timestamp=datetime.now(timezone.utc).isoformat(),
             component=dict(type='application',name='TriboLab 3D',version=manifest['version']),
             properties=[dict(name='tribolab:scope',value='Python runtime verified; npm/Cargo lock inventory; NOT installed-binary SBOM or license approval')]),
         components=packages+npm+cargo))
    print(f'Verified {len(packages)} runtime wheels; {len(npm)} npm and {len(cargo)} Cargo lock components; no-index install and pip check PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
