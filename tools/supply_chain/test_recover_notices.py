from hashlib import sha256
from io import BytesIO
import json
import tarfile
import unittest
from recover_notices import release_identity,verify_accepted,ACCEPTED

def archive(dirty=False,path='alloc-stdlib'):
    data=BytesIO()
    with tarfile.open(fileobj=data,mode='w:gz') as t:
        files={
            'Cargo.toml':b'[package]\nname="alloc-stdlib"\nversion="0.3.0"\nlicense="BSD-3-Clause"\nrepository="https://github.com/dropbox/rust-alloc-no-stdlib"\n',
            '.cargo_vcs_info.json':json.dumps({'git':{'sha1':'a'*40,'dirty':dirty},'path_in_vcs':path}).encode(),
        }
        for name,value in files.items():
            m=tarfile.TarInfo('alloc-stdlib-0.3.0/'+name);m.size=len(value);t.addfile(m,BytesIO(value))
    return data.getvalue()

def identity(raw,digest):
    return release_identity(raw,'alloc-stdlib','0.3.0',digest,'dropbox/rust-alloc-no-stdlib','BSD-3-Clause','alloc-stdlib')

class RecoveryTests(unittest.TestCase):
    def test_exact_release_checksum_and_commit(self):
        a=archive();self.assertEqual(identity(a,sha256(a).hexdigest()),('a'*40,'alloc-stdlib',None))
        with self.assertRaises(ValueError):identity(a,'0'*64)
    def test_accepted_provenance_rejects_hash_commit_or_extra(self):
        from copy import deepcopy
        name,version='alloc-stdlib','0.3.0'
        commit,files=ACCEPTED[(name,version)]
        row=dict(name=name,version=version,commit=commit,files=[dict(file=k,sha256=v) for k,v in files.items()])
        self.assertEqual(verify_accepted(row),row)
        for key in ('commit','version'):
            bad={**row,key:'changed'}
            with self.assertRaises(ValueError):verify_accepted(bad)
        bad=deepcopy(row);bad['files'][0]['sha256']='0'*64
        with self.assertRaises(ValueError):verify_accepted(bad)
        bad=deepcopy(row);bad['files'].append(bad['files'][0])
        with self.assertRaises(ValueError):verify_accepted(bad)
    def test_dirty_and_unexpected_path_rejected(self):
        for a in (archive(dirty=True),archive(path='../untrusted')):
            with self.assertRaises(ValueError):identity(a,sha256(a).hexdigest())
if __name__=='__main__':unittest.main()
