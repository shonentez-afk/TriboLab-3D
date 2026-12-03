#!/usr/bin/env python3
"""Stage the user's exact four-part P2 CAD bundle on an isolated Git branch.

This does not apply the original UI patch, replace the working branch,
change calculation code, or publish an installer. 05 FreeCAD/STEP stays out.
Requires only Python 3 and Git. No credentials are read or stored.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
import tempfile
import zipfile

BRANCH='feature/p2-cad-intake-20261203'
BASE='22603774054af6735428de362f2e87ff76a88296'
ROOT=Path(__file__).resolve().parents[2]
STAGE='tools/cad_intake/staged'
MANIFEST='SHA256_активных_GLB.txt'
PATCH='Только_новый_CAD.patch'
SRC='apps/desktop/src/'
PUBLIC='apps/desktop/public/'
UC=PUBLIC+'mounted-cad/'
SNL=PUBLIC+'snl-range/'
SOURCES={SRC+n for n in ('mounted_cad_catalog.json','mounted_cad_resolver.ts','mounted_cad_switcher.tsx',
    'snl_range_registry.json','snl_resolver.ts','snl_view.tsx','snl_feed.tsx')}
SUPPORT={MANIFEST,PATCH,'ЧИТАЙ_СНАЧАЛА.md','ЧТО_ОТПРАВИТЬ_В_НОВЫЙ_ЧАТ.md','Проверка_нового_маршрута.json'}
GLB_PATH=re.compile(r'apps/desktop/public/(?:mounted-cad|snl-range)/[A-Za-z0-9_-]+\.glb')
HEX=re.compile(r'[0-9a-f]{64}')
MAX_ASSET=16*1024*1024

def require(ok,message):
    if not ok: raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def json_strict(data):
    def pairs(xs):
        result={}
        for k,v in xs:
            require(k not in result,'Duplicate JSON key: '+k)
            result[k]=v
        return result
    def invalid(x):
        raise ValueError('Nonfinite JSON: '+x)
    return json.loads(data,object_pairs_hook=pairs,parse_constant=invalid)

def parse_manifest(data):
    rows={}
    for line in data.decode('utf-8-sig').splitlines():
        if not line.strip():continue
        parts=line.split(maxsplit=1)
        require(len(parts)==2 and HEX.fullmatch(parts[0]),'Invalid manifest line')
        digest,path=parts[0],parts[1].strip()
        require(GLB_PATH.fullmatch(path) and path not in rows,'Duplicate or forbidden manifest path: '+path)
        rows[path]=digest
    require(len(rows)==293,'Expected 293 GLB manifest entries')
    return rows

def check_glb(data):
    require(20<=len(data)<=MAX_ASSET,'GLB size invalid')
    magic,version,length=struct.unpack_from('<4sII',data)
    require(magic==b'glTF' and version==2 and length==len(data),'Invalid GLB header')
    chunks=[];at=12
    while at<len(data):
        require(at+8<=len(data),'Truncated GLB chunk')
        n,kind=struct.unpack_from('<I4s',data,at);at+=8
        require(n%4==0 and at+n<=len(data),'Invalid GLB chunk length')
        chunks.append((kind,data[at:at+n]));at+=n
    require([k for k,_ in chunks]==[b'JSON',b'BIN\x00'],'Expected self-contained JSON and BIN chunks')
    doc=json_strict(chunks[0][1].decode('utf-8'))
    require(isinstance(doc,dict) and doc.get('asset',{}).get('version')=='2.0','Invalid glTF 2.0 document')
    def no_uri(value):
        if isinstance(value,dict):
            require('uri' not in value,'External or embedded URI not allowed in this bundle')
            for x in value.values():no_uri(x)
        elif isinstance(value,list):
            for x in value:no_uri(x)
    no_uri(doc)
    buffers=doc.get('buffers',[])
    require(len(buffers)==1 and type(buffers[0].get('byteLength')) is int,'Expected one embedded buffer')
    require(0<=len(chunks[1][1])-buffers[0]['byteLength']<=3,'Binary buffer length mismatch')
    require(bool(doc.get('meshes')) and bool(doc.get('accessors')),'Empty geometry')
    for view in doc.get('bufferViews',[]):
        offset=view.get('byteOffset',0);size=view.get('byteLength')
        require(type(offset) is int and type(size) is int and view.get('buffer')==0 and
                0<=offset and 0<=size and offset+size<=buffers[0]['byteLength'],'Invalid buffer view')

def catalog_assets(files):
    uc=json_strict(files[SRC+'mounted_cad_catalog.json'])
    snl=json_strict(files[SRC+'snl_range_registry.json'])
    require(len(uc['housings'])==111 and len(uc['inserts'])==23,'UC/UK counts differ')
    require({k:len(snl[k]) for k in ('bearings','housings','pairs','seals')}==
        {'bearings':58,'housings':19,'pairs':58,'seals':24},'SNL registry counts differ')
    assets={}
    def add(prefix,asset,name):
        path=prefix+asset[name]
        require(GLB_PATH.fullmatch(path) and path not in assets,'Duplicate or invalid registry file: '+path)
        require(HEX.fullmatch(asset['sha256']) and type(asset['bytes']) is int and 0<asset['bytes']<=MAX_ASSET,'Invalid asset metadata')
        assets[path]=(asset['sha256'],asset['bytes'])
    hids=set();combos=0
    for housing in uc['housings']:
        require(housing['id'] not in hids,'Duplicate UC housing')
        hids.add(housing['id']);add(UC,housing['asset'],'name')
        for c in housing['combinations']:
            combos+=1
            require(c['bearing'] in uc['inserts'] and 'BRM' not in c['bearing'].upper(),'Unknown or BRM automatic insert')
    require(combos==185,'Expected 185 UC/UK combinations')
    for asset in uc['inserts'].values():add(UC,asset,'name')
    indexes={}
    for kind in ('bearings','housings','pairs','seals'):
        rows=snl[kind];index={r['id']:r for r in rows}
        require(len(index)==len(rows),'Duplicate SNL '+kind+' ID')
        indexes[kind]=index
        for r in rows:add(SNL,r,'file')
    grease=oil=0
    for pair in snl['pairs']:
        require(pair['housingId'] in indexes['housings'] and pair['bearingId'] in indexes['bearings'],'Missing SNL component')
        housing=indexes['housings'][pair['housingId']];bearing=indexes['bearings'][pair['bearingId']]
        require(pair['housing']==housing['designation'] and pair['bearing']==bearing['bearing'],'Inconsistent SNL designation')
        if housing['kind']=='grease':grease+=1
        else:oil+=1
        if pair.get('sealId') is not None:
            require(pair['sealId'] in indexes['seals'] and indexes['seals'][pair['sealId']]['shaft']==pair['shaft'],'Seal shaft mismatch')
    require((grease,oil)==(56,2),'Expected 56 grease and 2 separate oil pairs')
    return assets

def verify(files):
    require((SOURCES|SUPPORT)<=files.keys(),'Missing source, patch or handoff file')
    manifest=parse_manifest(files[MANIFEST])
    assets=catalog_assets(files)
    require(set(assets)==set(manifest),'Registry and manifest sets differ')
    require({p for p in files if GLB_PATH.fullmatch(p)}==set(manifest),'Asset path set differs')
    for path,digest in manifest.items():
        data=files[path];expected,n=assets[path]
        require(expected==digest and len(data)==n and sha(data)==digest,'Size/SHA-256 mismatch: '+path)
        check_glb(data)
    return {'status':'assets_verified_not_integrated','assets':len(manifest),
        'asset_bytes':sum(len(files[p]) for p in manifest),'manifest_sha256':sha(files[MANIFEST]),
        'patch_sha256':sha(files[PATCH]),'source_sha256':{p:sha(files[p]) for p in sorted(SOURCES)},
        'uc_uk_combinations':185,'grease_pairs':56,'oil_pairs':2,
        'physical_windows_radeon':False}

def read_packs(directory):
    # Only the four explicitly named program archives. The source archive 05
    # and other ZIPs are never read or uploaded.
    pattern=re.compile(r'TriboLab_CAD_Все_корпуса_0([1-4])_Программа(?: ?\(\d+\))?\.zip',re.I)
    parts={}
    for p in directory.iterdir():
        m=pattern.fullmatch(p.name)
        if not m or not p.is_file():continue
        i=int(m[1]);require(i not in parts,'Duplicate part '+str(i));parts[i]=p
    require(set(parts)=={1,2,3,4},'Expected exactly archives 01, 02, 03, 04 in '+str(directory))
    data={}
    for i,p in sorted(parts.items()):
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            require(len(infos)<2000 and sum(x.file_size for x in infos)<=300*1024*1024,'Archive limits exceeded: '+p.name)
            require(z.testzip() is None,'ZIP CRC failure: '+p.name)
            for x in infos:
                name=x.filename
                if name not in SOURCES|SUPPORT and not GLB_PATH.fullmatch(name):continue
                require(not x.is_dir() and not stat.S_ISLNK(x.external_attr>>16),'Forbidden entry: '+name)
                require(0<x.file_size<=MAX_ASSET,'Member exceeds limit: '+name)
                require(name not in data,'Duplicate staged file: '+name)
                data[name]=z.read(x)
    return data,{str(i):sha(p.read_bytes()) for i,p in sorted(parts.items())}

def read_stage(directory):
    files={}
    for path in directory.rglob('*'):
        if not path.is_file():continue
        rel=path.relative_to(directory).as_posix()
        if rel=='intake-result.json':continue
        require(rel in SOURCES|SUPPORT or GLB_PATH.fullmatch(rel),'Unexpected staged file: '+rel)
        require(not path.is_symlink() and path.stat().st_size<=MAX_ASSET,'Invalid staged file: '+rel)
        files[rel]=path.read_bytes()
    return files

def git(*args,cwd=ROOT,capture=False):
    p=subprocess.run(['git',*args],cwd=cwd,check=True,text=True,capture_output=capture)
    return p.stdout.strip() if capture else None

def check_repo():
    require(git('branch','--show-current',capture=True)==BRANCH,'Use only '+BRANCH)
    require(not git('status','--porcelain','--untracked-files=all',capture=True),'Worktree must be clean')
    git('merge-base','--is-ancestor',BASE,'HEAD')
    origin=git('remote','get-url','origin',capture=True)
    require(origin in ('https://github.com/shonentez-afk/TriboLab-3D.git','https://github.com/shonentez-afk/TriboLab-3D',
                       'git@github.com:shonentez-afk/TriboLab-3D.git'),'Unexpected origin')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packs',type=Path,default=Path.home()/'Downloads')
    parser.add_argument('--push',action='store_true',help='Stage, make an asset-only commit, and push only to the isolated branch')
    parser.add_argument('--verify-staged',action='store_true')
    a=parser.parse_args()
    if a.verify_staged:
        root=ROOT/STAGE;files=read_stage(root);result=verify(files)
        stored=json_strict((root/'intake-result.json').read_bytes())
        require(all(stored.get(k)==v for k,v in result.items()),'Staged evidence differs')
        git('apply','--check',str(root/PATCH))
        print(json.dumps(result,ensure_ascii=False,indent=2));return
    files,archives=read_packs(a.packs)
    result=verify(files);result['archive_sha256']=archives
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not a.push:
        print('Verified locally only; no repository changes. Use --push for the isolated intake branch.');return
    check_repo()
    git('fetch','--no-tags','origin',BRANCH)
    require(git('rev-parse','HEAD',capture=True)==git('rev-parse','FETCH_HEAD',capture=True),'Branch moved; clone again')
    stage=ROOT/STAGE
    require(not stage.exists(),'Staging directory already exists; no overwrite')
    # Check patch against the actual accepted branch before touching it.
    with tempfile.TemporaryDirectory() as tmp:
        patch=Path(tmp)/'new-cad.patch';patch.write_bytes(files[PATCH])
        git('apply','--check',str(patch))
    for rel,data in files.items():
        path=stage/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    (stage/'intake-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    require(verify(read_stage(stage))=={k:v for k,v in result.items() if k!='archive_sha256'},'Staging verification failed')
    git('add','--',STAGE)
    staged=git('diff','--cached','--name-only',capture=True).splitlines()
    # Git quotes non-ASCII names by default. Check paths with NUL framing instead.
    staged=subprocess.run(['git','-c','core.quotepath=false','diff','--cached','--name-only','-z'],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout.decode('utf-8').split('\0')
    require(all(p.startswith(STAGE+'/') for p in staged if p),'Unexpected staged changes')
    git('commit','-m','P2 CAD: stage exact user-supplied 293 GLB assets and source patch only')
    git('push','origin','HEAD:refs/heads/'+BRANCH)
    print('Staged commit:',git('rev-parse','HEAD',capture=True))
    print('Not integrated. Do not treat this commit as a tested Windows installer.')

if __name__=='__main__':
    main()
