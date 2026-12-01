"""Collect real packaging inputs, license notices and installed file hashes.
No license inference, source redistribution, signature bypass, or claim that
the lock graph is the complete binary SBOM. CI only; never scan user data.
"""
import argparse
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
from audit import ROOT,digest,pins,normal,save
from recover_notices import main as recover_exact_notices, TARGETS

DESKTOP=ROOT/'apps/desktop'
TAURI=DESKTOP/'src-tauri'
SIDECAR=TAURI/'sidecar'
NOTICE=SIDECAR/'third-party'
MAX_NOTICE=2*1024*1024

def safe_file(path,root):
    if not path.is_file() or path.is_symlink():return False
    try:path.resolve().relative_to(root.resolve())
    except ValueError:return False
    return True

def notice_name(path):
    name=path.name.lower()
    return bool(re.match(r'^(license|licence|copying|copyright|notice|authors|patents)(?:$|[._ -])',name))

def root_notices(root,declared=None):
    if not root.is_dir():raise ValueError('Package source root missing')
    out={p for p in root.iterdir() if notice_name(p) and safe_file(p,root)}
    for directory in (root/'licenses',root/'LICENSES'):
        if directory.is_dir() and not directory.is_symlink():
            for p in directory.rglob('*'):
                if safe_file(p,root):out.add(p)
    if declared:
        f=root/declared
        if safe_file(f,root):out.add(f)
    return sorted(out)

class Notices:
    def __init__(self,root):
        self.root=root
        self.root.mkdir(parents=True,exist_ok=False)
        self.rows=[]
    def record(self,ecosystem,name,version,declared,scope,base,paths,reference=None):
        # Local package paths are not exposed in the public evidence.
        ident=f'{ecosystem}/{re.sub(r"[^a-zA-Z0-9._-]","_",name)}/{re.sub(r"[^a-zA-Z0-9._-]","_",version)}'
        dest=self.root/ident
        records=[]
        for f in sorted(set(paths)):
            if not safe_file(f,base):raise ValueError('License path escaped package root')
            rel=f.relative_to(base).as_posix()
            if f.stat().st_size>MAX_NOTICE:raise ValueError('Notice unexpectedly large: '+name+' '+rel)
            # Original bytes, no normalization or replacement by SPDX guesses.
            dst=dest/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.exists() and digest(dst)!=digest(f):raise ValueError('Notice collision')
            shutil.copyfile(f,dst)
            records.append(dict(package_path=rel,bundle_path=dst.relative_to(self.root).as_posix(),sha256=digest(dst),size_bytes=dst.stat().st_size))
        self.rows.append(dict(ecosystem=ecosystem,name=name,version=version,declared_license=declared or None,scope=scope,
                              reference=reference,notice_files=records,
                              evidence_status='original_notice_collected' if records else 'text_missing_review_required'))
    def index(self):
        rows=sorted(self.rows,key=lambda r:(r['ecosystem'],r['name'],r['version'],r['scope']))
        return dict(schema='tribolab-third-party-evidence/2',count=len(rows),with_original_notices=sum(bool(r['notice_files']) for r in rows),
                    notice_file_count=sum(len(r['notice_files']) for r in rows),
                    release_bound_recoveries=sum('source_recovery' in r for r in rows),
                    source_availability_review_required=[r['name'] for r in rows if r.get('source_recovery',{}).get('source_availability_review_required')],
                    gaps=[dict(ecosystem=r['ecosystem'],name=r['name'],version=r['version'],reason='missing text or declaration')
                          for r in rows if not r['notice_files'] or not r['declared_license']],
                    components=rows,legal_approval=False,
                    scope='Python runtime pins + PyInstaller bootloader + CPython notices; installed npm production graph; Cargo normal target dependency graph. Not an exact linked binary SBOM, not license clearance.',
                    separate_review=['Vendored native libraries inside wheels and Python DLLs','Microsoft WebView2 offline redistributable terms and installed shared runtime','NSIS installer and plugins, Microsoft runtime DLLs','Fonts embedded in exported PDF','Application, OEM data, documentation and imagery rights','Dual-license selection and obligation compliance'])

def prepare(output):
    if NOTICE.exists():raise ValueError('Notice staging directory already exists; use clean checkout/build')
    out=Notices(NOTICE)
    expected=pins((ROOT/'requirements-prototype.txt').read_text(encoding='utf-8'))
    for name in sorted(set(expected)|{'pyinstaller'}):
        d=metadata.distribution(name)
        if name in expected and d.version!=expected[name]:raise ValueError('Python runtime dependency drift: '+name)
        base=Path(d.locate_file('')).resolve()
        files=[]
        for f in d.files or []:
            rel=Path(str(f))
            if '..' in rel.parts:continue
            if (notice_name(rel) or any(x.lower()=='licenses' for x in rel.parts[:-1])):
                p=Path(d.locate_file(f)).resolve()
                if safe_file(p,base):files.append(p)
        out.record('pypi',name,d.version,d.metadata.get('License-Expression') or d.metadata.get('License'),
                   'bootloader/build tool (PyInstaller)' if name=='pyinstaller' else 'verified runtime wheel candidate',
                   base,files,'https://pypi.org/project/'+name+'/'+d.version+'/')
    base=Path(sys.base_prefix)
    out.record('runtime','cpython',sys.version.split()[0],'See original Python license',
               'interpreter and standard library distribution',base,root_notices(base),'https://www.python.org/')
    lock=json.loads((DESKTOP/'package-lock.json').read_text(encoding='utf-8'))
    for rel,item in sorted(lock['packages'].items()):
        if not rel or item.get('dev'):continue
        base=DESKTOP/rel
        package=json.loads((base/'package.json').read_text(encoding='utf-8'))
        if package['version']!=item['version']:raise ValueError('npm production package drift: '+rel)
        out.record('npm',package['name'],package['version'],package.get('license') or item.get('license'),
                   'installed production dependency, not proof of inclusion in JS bundle',base,root_notices(base),item.get('resolved'))
    cargo=json.loads(subprocess.run(['cargo','metadata','--locked','--format-version','1','--filter-platform','x86_64-pc-windows-msvc'],
        cwd=TAURI,check=True,timeout=300,capture_output=True,encoding='utf-8').stdout)
    resolve=cargo['resolve'];nodes={n['id']:n for n in resolve['nodes']};pkgs={p['id']:p for p in cargo['packages']}
    root=resolve['root']
    if root not in nodes:raise ValueError('Missing Cargo app root')
    pending=[root];seen=set()
    # Follow normal dependency edges of the filtered Windows graph. Some
    # proc-macro crates are build-time; this is deliberately not link proof.
    while pending:
        ident=pending.pop()
        if ident in seen:continue
        seen.add(ident)
        pending.extend(d['pkg'] for d in nodes[ident]['deps'] if any(k['kind'] is None for k in d['dep_kinds']))
    # Independent recovery uses the Cargo.lock archive SHA, exact upstream
    # commit, and accepted original-text SHA. Only the five reviewed versions
    # receive this additional evidence, with original provenance preserved.
    with tempfile.TemporaryDirectory(prefix='tribolab-cargo-notices-') as td:
        recovered_base=Path(td)
        recovered={(r['name'],r['version']):r for r in recover_exact_notices(recovered_base)}
        recovered_used=set()
        for ident in sorted(seen-{root}):
            p=pkgs[ident]
            if not str(p.get('source') or '').startswith('registry+'):raise ValueError('Unexpected nonregistry Cargo package')
            base=Path(p['manifest_path']).parent
            key=(p['name'],p['version'])
            paths=root_notices(base,p.get('license_file'))
            if key not in recovered:
                out.record('cargo',p['name'],p['version'],p.get('license'),'Windows normal dependency graph, not exact static linkage',base,
                           paths,p.get('repository') or p.get('source'))
                continue
            row=recovered[key]
            if p.get('license')!=row['declared_license']:raise ValueError('Recovered notice license identity drift')
            stage=recovered_base/(p['name']+'-'+p['version'])
            files=[stage/f['file'] for f in row['files']]+[stage/'provenance.json']
            # Preserve package-local notices too if future packaging includes
            # them; do not silently prefer our recovered texts over originals.
            for f in paths:
                dst=stage/'package-original'/f.relative_to(base)
                dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst);files.append(dst)
            out.record('cargo',p['name'],p['version'],p.get('license'),'Windows normal dependency graph; exact release-bound supplemental notices, not linkage proof',stage,
                       files,row['repository']+'/tree/'+row['commit'])
            out.rows[-1]['source_recovery']=row
            out.rows[-1]['evidence_status']='release_bound_notice_collected'
            recovered_used.add(key)
        if recovered_used!=set(TARGETS):raise ValueError('Reviewed recovered notice set no longer matches runtime graph; review dependency change')
    index=out.index()
    save(NOTICE/'notice-index.json',index)
    (NOTICE/'README.txt').write_text(
        'TriboLab 3D - third-party source notices and evidence\n\n'
        'Original license/notice bytes from packaging inputs. See notice-index.json for provenance, scope and gaps.\n'
        'A dependency graph does not prove that every component is linked into the installed application.\n'
        'This collection is not a legal opinion, license selection or redistribution clearance.\n'
        'Microsoft WebView2/VC runtime, NSIS/plugin, native vendored libraries, font embedding and OEM data rights require separate review.\n',
        encoding='utf-8')
    output.mkdir(parents=True,exist_ok=True)
    save(output/'third-party-index.json',index)
    # This full directory is included through existing sidecar/ resources.
    print(f"Third-party input evidence: {index['count']} components, {index['notice_file_count']} original notice files, {len(index['gaps'])} review gaps (not legal approval)")

def tree_files(root):
    root=root.resolve()
    if not root.is_dir():raise ValueError('Inventory root missing')
    entries={};folded=set()
    for path in sorted(root.rglob('*')):
        s=path.lstat()
        if path.is_symlink() or getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0):
            raise ValueError('Link/reparse point in application tree')
        if path.is_dir():continue
        if not path.is_file():raise ValueError('Non-regular file in application tree')
        rel=path.relative_to(root).as_posix()
        if rel.casefold() in folded:raise ValueError('Case-colliding application paths')
        folded.add(rel.casefold())
        entries[rel]=dict(size_bytes=s.st_size,sha256=digest(path))
        if len(entries)>20000:raise ValueError('Unexpected application file count')
    return entries

# Tauri CLI 2.13.0 restores its original executable after packaging.
# crates/tauri-bundler/src/bundle.rs at tag tauri-cli-v2.13.0:
# patch_binary replaces the first UNK marker by NSS, then the original
# is copied back. Reconstruct only that exact documented transformation.
# Do NOT mask checksums, PE resources, signatures, or any other byte changes.
TAURI_UNKNOWN=b'__TAURI_BUNDLE_TYPE_VAR_UNK'
TAURI_NSIS=b'__TAURI_BUNDLE_TYPE_VAR_NSS'
TAURI_PATCH_SOURCE='https://github.com/tauri-apps/tauri/blob/tauri-cli-v2.13.0/crates/tauri-bundler/src/bundle.rs'

def expected_nsis_host(data):
    offset=data.find(TAURI_UNKNOWN)
    if offset<0:raise ValueError('Tauri NSIS original marker absent; inspect bundler revision, do not bypass gate')
    if data.find(TAURI_UNKNOWN,offset+len(TAURI_UNKNOWN))>=0:
        raise ValueError('Multiple Tauri markers; exact transformation ambiguous')
    return data[:offset]+TAURI_NSIS+data[offset+len(TAURI_UNKNOWN):],offset

def host_evidence(build_host,installed_host,allow_nsis_marker=False):
    original=build_host.read_bytes()
    base=dict(size_bytes=len(original),sha256=sha256(original).hexdigest())
    record=dict(original=base,mode='exact',source=None,marker_offset=None,matched=False)
    if not installed_host.is_file():return base,record
    observed=installed_host.read_bytes()
    record['observed']=dict(size_bytes=len(observed),sha256=sha256(observed).hexdigest())
    if not allow_nsis_marker:
        record['matched']=observed==original
        return base,record
    expected,offset=expected_nsis_host(original)
    expected_info=dict(size_bytes=len(expected),sha256=sha256(expected).hexdigest())
    record.update(mode='exact_tauri_nsis_marker',source=TAURI_PATCH_SOURCE,marker_offset=offset,
                  expected=expected_info,matched=observed==expected)
    return expected_info,record

def compare_install(build_host,build_sidecar,installed,*,allow_nsis_marker=False):
    expected_host,host=host_evidence(build_host,installed/'tribolab3d.exe',allow_nsis_marker)
    expected={'tribolab3d.exe':expected_host}
    expected.update({'sidecar/'+k:v for k,v in tree_files(build_sidecar).items()})
    actual=tree_files(installed)
    missing=sorted(expected.keys()-actual.keys())
    mismatches=sorted(k for k in expected.keys()&actual.keys() if expected[k]!=actual[k])
    extra=sorted(actual.keys()-expected.keys())
    extra_sidecar=[k for k in extra if k.startswith('sidecar/')]
    return dict(schema='tribolab-installed-files/2',verified=host['matched'] and not(missing or mismatches or extra_sidecar),host_comparison=host,
                expected_count=len(expected),installed_count=len(actual),installed_bytes=sum(v['size_bytes'] for v in actual.values()),
                binary_file_count=sum(Path(k).suffix.lower() in ('.exe','.dll','.pyd') for k in actual),
                missing=missing,mismatches=mismatches,extra_sidecar=extra_sidecar,
                other_installer_files=extra,files=[dict(path=k,**v) for k,v in sorted(actual.items())],
                scope='Actual clean CI install directory only; SHA and sizes, not an inventory of shared Windows/WebView2 runtime or statically linked dependencies.')

def verify(installed,setup,output):
    output.mkdir(parents=True,exist_ok=True)
    package=json.loads((DESKTOP/'package-lock.json').read_text(encoding='utf-8'))
    cli=package['packages']['node_modules/@tauri-apps/cli']['version']
    if cli!='2.13.0':raise ValueError('Re-review exact Tauri bundler transformation before changing pinned CLI')
    v=compare_install(TAURI/'target/release/tribolab3d.exe',SIDECAR,installed,allow_nsis_marker=True)
    v['tauri_cli']=cli
    v['installer']=dict(filename=setup.name,size_bytes=setup.stat().st_size,sha256=digest(setup))
    index=json.loads((NOTICE/'notice-index.json').read_text(encoding='utf-8'))
    v['notice_components']=index['count'];v['notice_review_gaps']=len(index['gaps'])
    v['notice_files']=index['notice_file_count'];v['legal_approval']=False
    v['release_bound_recoveries']=index['release_bound_recoveries']
    v['source_availability_review_required']=index['source_availability_review_required']
    # Verify each notice inside the build index, not just tree-to-tree match.
    for r in index['components']:
        for f in r['notice_files']:
            p=installed/'sidecar/third-party'/f['bundle_path']
            if not safe_file(p,installed) or digest(p)!=f['sha256'] or p.stat().st_size!=f['size_bytes']:
                v['verified']=False;v['mismatches'].append('notice index: '+f['bundle_path'])
    save(output/'installed-files.json',v)
    if not v['verified']:raise ValueError('Installed application files differ from build; see installed-files.json')
    # PyInstaller's own pinned archive reader; read-only listing, no extraction.
    engine=installed/'sidecar/tribolab-engine/tribolab-engine.exe'
    proc=subprocess.run(['pyi-archive_viewer','-l','-r','-b',str(engine)],check=True,timeout=120,capture_output=True)
    raw=proc.stdout.decode('utf-8',errors='replace')
    if 'tribolab.desktop' not in raw or 'tribolab.multicalc' not in raw:raise ValueError('Engine modules absent from embedded archive listing')
    (output/'engine-archive.txt').write_text(raw,encoding='utf-8')
    print(f"Actual installed file verification: {v['expected_count']} expected payload files match, {v['installed_count']} installed files total, {v['binary_file_count']} binary files; notices preserved")

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','verify'));p.add_argument('--output',type=Path,required=True)
    p.add_argument('--installed',type=Path);p.add_argument('--setup',type=Path);a=p.parse_args()
    if a.mode=='prepare':prepare(a.output.resolve())
    else:
        if a.installed is None or a.setup is None:raise ValueError('Verify needs installed directory and exact setup file')
        verify(a.installed.resolve(),a.setup.resolve(),a.output.resolve())
