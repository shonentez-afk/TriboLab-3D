"""Independent stdlib checks; actual bundle is verified separately."""
import hashlib
import json
import struct
import unittest
from stage_bundle import check_glb,parse_manifest,GLB_PATH

def chunk(kind,body):
    return struct.pack('<I4s',len(body),kind)+body

def fixture(uri=None):
    buffer={'byteLength':4}
    if uri is not None:buffer['uri']=uri
    doc={'asset':{'version':'2.0'},'buffers':[buffer],'meshes':[{}],'accessors':[{}],'bufferViews':[{'buffer':0,'byteLength':4}]}
    payload=json.dumps(doc).encode()
    payload+=b' '*(-len(payload)%4)
    body=chunk(b'JSON',payload)+chunk(b'BIN\x00',b'\0'*4)
    return struct.pack('<4sII',b'glTF',2,12+len(body))+body

class IntakeTests(unittest.TestCase):
    def test_self_contained_glb(self):
        check_glb(fixture())
    def test_corrupt_and_external(self):
        for data in (b'bad',fixture()[:-1],fixture('https://example.invalid/data.bin'),fixture('other.bin')):
            with self.assertRaises(ValueError):check_glb(data)
    def test_exact_manifest_count_and_path(self):
        rows=[f"{'a'*64}  apps/desktop/public/mounted-cad/T{i}.glb" for i in range(293)]
        self.assertEqual(len(parse_manifest(('\n'.join(rows)+'\n').encode())),293)
        for bad in (rows[:-1],rows+[rows[0]],rows[:-1]+['a'*64+'  apps/desktop/public/../secret.glb']):
            with self.assertRaises(ValueError):parse_manifest('\n'.join(bad).encode())
    def test_fixed_paths(self):
        self.assertIsNotNone(GLB_PATH.fullmatch('apps/desktop/public/snl-range/SNL528.glb'))
        self.assertIsNone(GLB_PATH.fullmatch('apps/desktop/public/snl-range/../../a.glb'))

if __name__=='__main__':unittest.main()
