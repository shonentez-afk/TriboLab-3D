"""Independent, metadata-only source-availability gate for the exact P2 R1 candidate.

No runtime/build changes, no source extraction to disk, no publishing source
archives, and no legal approval. The candidate lock SHA and notice hashes come
from independently verified native diagnostic artifact 15632111801.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import tomllib
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = '10105653a783e3a325d8e91a4ab2aca76baf2cb4'
NATIVE_LOCK_SHA = 'af648117390408c7480ff26f5f0210b5b99e15cb83318adb9f2a688eb319dd14'
LOCK_SHA = '46496c54e06b5813c636892c479964b522a5e1c63f11015c7ed1f232a4dbdec3'
REGISTRY = 'registry+https://github.com/rust-lang/crates.io-index'
MPL_URL = 'https://www.mozilla.org/media/MPL/2.0/index.f75d2927d3c1.txt'
MPL_SHA = '3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04'
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_MEMBER = 32 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_TEXT = 1024 * 1024
# name, version, Cargo.lock SHA-256, notice member, notice SHA-256, notice role.
TARGETS = (
    ('cssparser', '0.38.0', '11119743ad110e8c1bdccd930d7f5c30c99e5fc76a7b63ec9807e84eef0c5f59', 'LICENSE', 'fab3dd6bdab226f1c08630b1dd917e11fcb4ec5e1e020e2c16f83a0a13863e85', 'license'),
    ('cssparser-macros', '0.7.1', 'd045de693cb712d0b22c6a64be5b953f67b3ce00ab5ad3dd5d8b441886ab8e1a', 'LICENSE', 'fab3dd6bdab226f1c08630b1dd917e11fcb4ec5e1e020e2c16f83a0a13863e85', 'license'),
    ('dtoa-short', '0.3.5', 'cd1511a7b6a56299bd043a9c167a6d2bfb37bf84a6dfceaba651168adfb43c87', 'LICENSE', '1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5', 'license'),
    ('option-ext', '0.2.0', '04744f49eae99ab78e0d5c0b603ab218f515ea8cfe5a456d7629ad883a3b6e7d', 'LICENSE.txt', '66a3107d5ad6a058aab753eaac2047ccb2ed0e39465dd0fe5844da3e300d5172', 'license'),
    ('selectors', '0.41.0', '8322aebea94a6cc288ff884e8a49bdbceef60206c400c6c46d22e62fc4fd91a6', 'lib.rs', '766674381e88a468d55e07de3596987391cf0e8beebe51baf4fddf11078785b3', 'source_header'),
)

def digest(raw):
    return sha256(raw).hexdigest()

def fetch(url, limit):
    initial = urlparse(url)
    if initial.scheme != 'https' or initial.netloc not in ('static.crates.io', 'www.mozilla.org'):
        raise ValueError('Source host not approved')
    req = Request(url, headers={'User-Agent':'TriboLab-R1-source-review/1'})
    with urlopen(req, timeout=30) as response:
        final = urlparse(response.geturl())
        if final.scheme != 'https' or final.netloc != initial.netloc:
            raise ValueError('Unexpected source redirect')
        raw = response.read(limit + 1)
    if not raw or len(raw) > limit:
        raise ValueError('Empty/oversized source')
    return raw

def check_lock(raw, targets=TARGETS, expected_sha=LOCK_SHA):
    if digest(raw) != expected_sha:
        raise ValueError('Exact candidate Cargo.lock SHA mismatch')
    rows = tomllib.loads(raw.decode('utf-8'))['package']
    for name, version, checksum, *_ in targets:
        entries = [p for p in rows if (p['name'], p['version']) == (name, version)]
        if len(entries) != 1 or entries[0].get('source') != REGISTRY or entries[0].get('checksum') != checksum:
            raise ValueError('Lock identity mismatch: ' + name)

def verify_checkout_line_endings(raw, lf_sha=LOCK_SHA, crlf_sha=NATIVE_LOCK_SHA):
    # Both hashes were independently recomputed from the verified native R1
    # diagnostic ZIP: LF form also matches the exact Git tree blob.
    # Require exact LF bytes, then prove the one deterministic Windows CRLF
    # transformation; do not normalize arbitrary inputs or accept a new hash.
    if b'\r' in raw or digest(raw) != lf_sha:
        raise ValueError('Exact LF candidate Cargo.lock SHA mismatch')
    if digest(raw.replace(b'\n', b'\r\n')) != crlf_sha:
        raise ValueError('Native CRLF checkout SHA mismatch')

def inspect_archive(raw, target):
    name, version, checksum, notice_file, notice_sha, role = target
    if len(raw) > MAX_ARCHIVE or digest(raw) != checksum:
        raise ValueError('Crate SHA mismatch')
    root = name + '-' + version
    wanted = {root+'/Cargo.toml', root+'/.cargo_vcs_info.json', root+'/'+notice_file}
    collected, seen = {}, set()
    count = source_count = total = 0
    with tarfile.open(fileobj=BytesIO(raw), mode='r:gz') as archive:
        for member in archive:
            count += 1
            path = PurePosixPath(member.name)
            if (count > 20000 or path.is_absolute() or '\\' in member.name
                or '..' in path.parts or not path.parts or path.parts[0] != root
                or str(path) != member.name.rstrip('/') or str(path) in seen
                or not (member.isfile() or member.isdir())):
                raise ValueError('Unexpected archive member/path/type')
            seen.add(str(path))
            total += member.size
            if member.size < 0 or member.size > MAX_MEMBER or total > MAX_TOTAL:
                raise ValueError('Archive size limit')
            if member.isfile():
                if path.suffix == '.rs' and member.size > 0:
                    source_count += 1
                if str(path) in wanted:
                    if not 0 < member.size <= MAX_TEXT:
                        raise ValueError('Invalid metadata/notice size')
                    with archive.extractfile(member) as f:
                        collected[str(path)] = f.read()
    if source_count == 0:
        raise ValueError('No Rust source files')
    package = tomllib.loads(collected[root+'/Cargo.toml'].decode('utf-8'))['package']
    if (package['name'], package['version'], package.get('license')) != (name, version, 'MPL-2.0'):
        raise ValueError('Crate name/version/license mismatch')
    notice = collected[root+'/'+notice_file]
    if role == 'source_header':
        notice = b''.join(notice.splitlines(keepends=True)[:3])
        if b'Mozilla Public' not in notice or b'mozilla.org/MPL/2.0/' not in notice:
            raise ValueError('Source notice is not expected MPL header')
    elif role != 'license':
        raise ValueError('Unknown notice role')
    if digest(notice) != notice_sha:
        raise ValueError('Original notice differs from R1 installed notice')
    vcs = None
    if root+'/.cargo_vcs_info.json' in collected:
        v = json.loads(collected[root+'/.cargo_vcs_info.json'])
        git = v.get('git', {})
        if not re.fullmatch('[a-f0-9]{40}', git.get('sha1','')) or git.get('dirty', False):
            raise ValueError('Invalid or dirty VCS metadata')
        vcs = {'commit':git['sha1'], 'path':v.get('path_in_vcs','')}
        if name == 'selectors' and vcs != {'commit':'34d25f741765a0bdb894f8271852e633299352d8','path':'selectors'}:
            raise ValueError('Selectors exact provenance mismatch')
    elif name == 'selectors':
        raise ValueError('Selectors immutable provenance absent')
    return {'name':name,'version':version,'license':'MPL-2.0',
            'archive_sha256':checksum,'archive_bytes':len(raw),
            'member_count':count,'rust_source_files':source_count,
            'notice_member':notice_file,'notice_role':role,'notice_sha256':notice_sha,
            'repository_declared':package.get('repository'), 'vcs_metadata':vcs,
            'archive_available_and_verified':True,
            'actual_linkage_proven':False,'recipient_access_approved':False}

def run(output):
    lock = (ROOT/'apps/desktop/src-tauri/Cargo.lock').read_bytes()
    verify_checkout_line_endings(lock)
    check_lock(lock)
    rows = []
    for target in TARGETS:
        name, version = target[:2]
        url = f'https://static.crates.io/crates/{name}/{name}-{version}.crate'
        try:
            row = inspect_archive(fetch(url, MAX_ARCHIVE), target)
            if name == 'selectors':
                if digest(fetch(MPL_URL, MAX_TEXT)) != MPL_SHA:
                    raise ValueError('Official MPL steward text SHA mismatch')
                row['official_mpl_sha256'] = MPL_SHA
            row['source_url'] = url
        except Exception as e:
            row = {'name':name,'version':version,'source_url':url,
                   'archive_available_and_verified':False,
                   'error':f'{type(e).__name__}: {e}'}
        rows.append(row)
    ok = all(row['archive_available_and_verified'] for row in rows)
    doc = {'schema':'tribolab-r1-mpl-source-audit/1','candidate':CANDIDATE,
           'native_artifact':15632111801,'cargo_lock_lf_sha256':LOCK_SHA,
           'cargo_lock_native_crlf_sha256':NATIVE_LOCK_SHA,
           'expected_components':len(TARGETS),
           'verified_count':sum(row['archive_available_and_verified'] for row in rows),
           'status':'pass' if ok else 'fail','rows':rows,
           'scope':'Exact registry archives and matching notices; not an exact linked binary SBOM, source distribution or legal clearance.',
           'legal_approval':False,'public_distribution_approved':False,
           'recipient_access_approved':False,'source_archives_published':False}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x',encoding='utf-8') as f:
        json.dump(doc,f,indent=2,ensure_ascii=False)
        f.write('\n')
    print(f"Exact source archives verified: {doc['verified_count']}/{len(TARGETS)}")
    if not ok:
        for row in rows:
            if not row['archive_available_and_verified']:
                print(row['name'],row.get('error'))
    return 0 if ok else 1

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    raise SystemExit(run(p.parse_args().output))
