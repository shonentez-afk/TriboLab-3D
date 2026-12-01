"""Mandatory P2 build gate using the independently verified committed locks.
Only runtime packages are hash locked here; QA/build tooling is separately
version-pinned and constrained, not claimed to be a complete hermetic build.
"""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile
from audit import ROOT,pins,normal,digest,run,save

def locked(text,expected):
    out={}
    for line in text.splitlines():
        m=re.fullmatch(r'([a-z0-9][a-z0-9-]*)==([A-Za-z0-9][A-Za-z0-9_.+-]*) --hash=sha256:([a-f0-9]{64})',line)
        if not m or m[1] in out:raise ValueError('Malformed or duplicate runtime hash pin')
        out[m[1]]={'version':m[2],'sha256':m[3]}
    if {k:v['version'] for k,v in out.items()}!=expected:raise ValueError('Runtime lock differs from requirements')
    return out

def main(output,check_only):
    key=f'{sys.platform}-{platform.machine().lower()}-cp{sys.version_info.major}{sys.version_info.minor}'
    path=ROOT/'tools/supply_chain/locks'/f'{key}.txt'
    if not path.is_file():raise ValueError('No accepted lock for '+key)
    requirements=pins((ROOT/'requirements-prototype.txt').read_text(encoding='utf-8'))
    lock=locked(path.read_text(encoding='utf-8'),requirements)
    output=output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('PIP_') and k!='PYTHONPATH'}
    env['PIP_CONFIG_FILE']=os.devnull;env['PYTHONUTF8']='1';env['PYTHONNOUSERSITE']='1'
    if not check_only:
        with tempfile.TemporaryDirectory(prefix='tribolab-locked-runtime-') as tmp:
            wheelhouse=Path(tmp)
            run([sys.executable,'-m','pip','--isolated','--disable-pip-version-check','download','--index-url','https://pypi.org/simple',
                 '--no-cache-dir','--require-hashes','--no-deps','--only-binary=:all:','-r',path,'-d',wheelhouse],env)
            found={}
            for file in sorted(wheelhouse.iterdir()):
                name=normal(file.name.split('-',1)[0])
                if file.suffix!='.whl' or name not in lock or name in found or digest(file)!=lock[name]['sha256']:
                    raise ValueError('Unexpected wheel or SHA256 mismatch: '+file.name)
                found[name]={**lock[name],'filename':file.name}
            if set(found)!=set(lock):raise ValueError('Incomplete wheelhouse')
            run([sys.executable,'-m','pip','--isolated','--disable-pip-version-check','install','--force-reinstall',
                 '--no-index','--find-links',wheelhouse,'--require-hashes','--no-deps','--only-binary=:all:','-r',path],env)
            evidence=dict(schema='tribolab-build-runtime-lock/1',platform=key,lock_sha256=digest(path),
                          no_index_install=True,verified_wheels=found,post_qa_check=False)
    else:
        evidence=json.loads(output.read_text(encoding='utf-8'))
        if evidence['platform']!=key or evidence['lock_sha256']!=digest(path) or not evidence['no_index_install']:
            raise ValueError('Runtime installation evidence does not match current lock')
    installed={k:version(k) for k in lock}
    if installed!=requirements:raise ValueError('Installed runtime version drift')
    # Mandatory checks after the QA/build tool installation as well.
    run([sys.executable,'-m','pip','--isolated','--disable-pip-version-check','check'],env)
    run([sys.executable,'-c','import pydantic, reportlab, PIL, charset_normalizer'],env)
    evidence['installed_versions']=installed;evidence['post_qa_check']=check_only
    save(output,evidence)
    print('Committed runtime hash lock verified: '+key+'; '+str(len(lock))+' packages')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--check-only',action='store_true');a=p.parse_args()
    main(a.output,a.check_only)
