"""Recover exact-version missing Cargo notice evidence (build/QA only).

The release archive must match the committed Cargo.lock SHA-256. Its
.cargo_vcs_info.json supplies the immutable upstream commit. Do not fetch
a floating branch, fabricate a copyright holder, or substitute an unrelated
license file. No application runtime requests. No source archive extraction.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath
import re
import tarfile
import tomllib
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request,urlopen
from audit import ROOT,save

TARGETS={
 ('alloc-stdlib','0.3.0'):('dropbox/rust-alloc-no-stdlib','BSD-3-Clause','alloc-stdlib'),
 ('selectors','0.41.0'):('servo/stylo','MPL-2.0','selectors'),
 ('webview2-com','0.39.1'):('wravery/webview2-rs','MIT','crates/webview2-com'),
 ('webview2-com-sys','0.39.1'):('wravery/webview2-rs','MIT','crates/bindings'),
 ('webview2-com-macros','0.8.1'):('wravery/webview2-rs','MIT','crates/callback-macros'),
}
# Independently recovered and SHA/CRC-checked artifact 15462513709
# (Actions 46599738327). Do not silently refresh these accepted identities.
ACCEPTED={
 ('alloc-stdlib','0.3.0'):('0a81fd6928ea3b33c8cd484aa4575d50ffb98012',{'UPSTREAM-LICENSE.txt':'c0c56f26d9c051cac4d200c34c84e7ae9aaa853e01a982a1df08b09931e518ae'}),
 ('selectors','0.41.0'):('34d25f741765a0bdb894f8271852e633299352d8',{'SOURCE-NOTICE.txt':'766674381e88a468d55e07de3596987391cf0e8beebe51baf4fddf11078785b3','MPL-2.0.txt':'3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04'}),
 ('webview2-com','0.39.1'):('edc2caf886175ccaebe86078c9cfe1ae2a187328',{'UPSTREAM-LICENSE.txt':'0dcf41516e608bbcb6cdc5229feb7b86fe4a643b85e7df251133c93408fdac73'}),
 ('webview2-com-sys','0.39.1'):('edc2caf886175ccaebe86078c9cfe1ae2a187328',{'UPSTREAM-LICENSE.txt':'0dcf41516e608bbcb6cdc5229feb7b86fe4a643b85e7df251133c93408fdac73'}),
 ('webview2-com-macros','0.8.1'):('dffa41a8a46d3f5565eefbff2de57d38d399f158',{'UPSTREAM-LICENSE.txt':'0dcf41516e608bbcb6cdc5229feb7b86fe4a643b85e7df251133c93408fdac73'}),
}
REGISTRY='registry+https://github.com/rust-lang/crates.io-index'
MPL_URL='https://www.mozilla.org/media/MPL/2.0/index.f75d2927d3c1.txt'
MAX_ARCHIVE=64*1024*1024
MAX_TEXT=1024*1024

def fetch(url,limit,missing_ok=False):
    request=Request(url,headers={'User-Agent':'TriboLab-versioned-license-audit/1'})
    try:
        with urlopen(request,timeout=45) as r:
            final=urlparse(r.geturl())
            initial=urlparse(url)
            if final.scheme!='https' or final.netloc!=initial.netloc:
                raise ValueError('Unexpected notice/source redirect')
            raw=r.read(limit+1)
    except HTTPError as e:
        if e.code==404 and missing_ok:return None
        raise
    if not raw or len(raw)>limit:raise ValueError('Missing or oversized response: '+url)
    return raw

def member(tar,name,limit):
    found=[m for m in tar.getmembers() if m.name==name]
    if len(found)!=1 or not found[0].isfile() or not 0<found[0].size<=limit:
        raise ValueError('Missing/ambiguous/invalid release member: '+name)
    with tar.extractfile(found[0]) as f:return f.read()

def release_identity(data,name,version,expected_hash,repo,license_id,expected_path):
    if sha256(data).hexdigest()!=expected_hash:raise ValueError('Cargo release checksum mismatch')
    prefix=name+'-'+version+'/'
    with tarfile.open(fileobj=BytesIO(data),mode='r:gz') as t:
        package=tomllib.loads(member(t,prefix+'Cargo.toml',MAX_TEXT).decode('utf-8'))['package']
        vcs=json.loads(member(t,prefix+'.cargo_vcs_info.json',65536))
        commit=vcs.get('git',{}).get('sha1','')
        path=vcs.get('path_in_vcs','')
        if (package['name'],package['version'],package.get('license'))!=(name,version,license_id):
            raise ValueError('Cargo release name/version/license mismatch')
        if package.get('repository','').rstrip('/').removesuffix('.git')!='https://github.com/'+repo:
            raise ValueError('Unexpected upstream repository')
        if not re.fullmatch('[a-f0-9]{40}',commit) or vcs.get('git',{}).get('dirty',False):
            raise ValueError('No clean immutable upstream revision')
        if path!=expected_path:raise ValueError('Unexpected path_in_vcs: '+path)
        header=None
        if license_id=='MPL-2.0':
            text=member(t,prefix+'lib.rs',MAX_TEXT)
            lines=text.splitlines(keepends=True)
            # Original top-of-file source notice, not generic guessed text.
            header=b''.join(lines[:3])
            if b'Mozilla Public' not in header or b'mozilla.org/MPL/2.0/' not in header:
                raise ValueError('Expected source license header not found')
    return commit,path,header

def store(path,raw,url,role):
    text=raw.decode('utf-8')
    if '\x00' in text or text.lstrip().lower().startswith(('<html','<!doctype')):
        raise ValueError('Not a license text: '+url)
    path.write_bytes(raw)
    return dict(file=path.name,sha256=sha256(raw).hexdigest(),size_bytes=len(raw),source_url=url,role=role)

def verify_accepted(row):
    key=(row['name'],row['version'])
    if key not in ACCEPTED:raise ValueError('Unreviewed release')
    commit,files=ACCEPTED[key]
    actual={f['file']:f['sha256'] for f in row['files']}
    if row['commit']!=commit or len(actual)!=len(row['files']) or files!=actual:
        raise ValueError('Exact accepted upstream notice identity drift: '+row['name'])
    return row

def main(output):
    lock=tomllib.loads((ROOT/'apps/desktop/src-tauri/Cargo.lock').read_text(encoding='utf-8'))
    rows=[]
    output.mkdir(parents=True,exist_ok=True)
    for (name,version),(repo,license_id,expected_path) in TARGETS.items():
        matches=[p for p in lock['package'] if (p['name'],p['version'])==(name,version)]
        if len(matches)!=1 or matches[0]['source']!=REGISTRY:
            raise ValueError('Unexpected Cargo lock identity: '+name)
        checksum=matches[0]['checksum']
        if not re.fullmatch('[a-f0-9]{64}',checksum):raise ValueError('Missing crate SHA256')
        url=f'https://static.crates.io/crates/{name}/{name}-{version}.crate'
        archive=fetch(url,MAX_ARCHIVE)
        commit,path,header=release_identity(archive,name,version,checksum,repo,license_id,expected_path)
        base=output/(name+'-'+version);base.mkdir(exist_ok=False)
        row=dict(name=name,version=version,declared_license=license_id,archive_url=url,archive_sha256=checksum,
                 repository='https://github.com/'+repo,commit=commit,path_in_vcs=path,files=[],legal_approval=False)
        upstream=f'https://raw.githubusercontent.com/{repo}/{commit}/'
        if license_id=='MPL-2.0':
            # Package has a source notice rather than a root LICENSE file.
            # Mozilla is the license steward; mark full license separately
            # from original source notice and preserve the release source URL.
            row['files'].append(store(base/'SOURCE-NOTICE.txt',header,url+'#lib.rs','original_release_source_notice'))
            raw=fetch(MPL_URL,MAX_TEXT)
            if b'Mozilla Public License Version 2.0' not in raw or b'3.2. Distribution of Executable Form' not in raw:
                raise ValueError('Unexpected Mozilla license text')
            row['files'].append(store(base/'MPL-2.0.txt',raw,MPL_URL,'official_license_steward_text'))
            row['source_availability_review_required']=True
            row['scope']='Source notice and official terms; downstream executable/source availability obligations not approved'
        else:
            raw=fetch(upstream+'LICENSE',MAX_TEXT)
            if b'Copyright' not in raw and b'copyright' not in raw:raise ValueError('No original copyright statement')
            if license_id=='MIT' and b'Permission is hereby granted' not in raw:raise ValueError('Unexpected MIT text')
            if license_id=='BSD-3-Clause' and b'Redistribution and use' not in raw:raise ValueError('Unexpected BSD text')
            row['files'].append(store(base/'UPSTREAM-LICENSE.txt',raw,upstream+'LICENSE','original_upstream_license_at_release_commit'))
            row['scope']='Original root license bound to verified release commit, not full redistribution approval'
        verify_accepted(row)
        save(base/'provenance.json',row);rows.append(row)
        print(name,version,commit,len(row['files']),'texts verified')
    save(output/'recovery-index.json',dict(schema='tribolab-cargo-notice-recovery/1',count=len(rows),records=rows,legal_approval=False))
    print('Exact-version notice recovery completed; legal approval remains false')
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();main(a.output.resolve())
