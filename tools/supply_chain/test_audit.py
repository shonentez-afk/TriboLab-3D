import hashlib
from pathlib import Path
import tempfile
import unittest
from audit import pins,verified_release_wheel,npm_components,cargo_components

class AuditTests(unittest.TestCase):
    def test_strict_pin_parser(self):
        self.assertEqual(pins('Py_Test==1.0\n# note\n'),{'py-test':'1.0'})
        for value in ('pydantic>=2','abc==1\nabc==2','-r requirements.txt',''):
            with self.assertRaises(ValueError):pins(value)
    def test_release_hash_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'demo-1-py3-none-any.whl';p.write_bytes(b'wheel fixture')
            row={'filename':p.name,'packagetype':'bdist_wheel','yanked':False,'size':p.stat().st_size,
                 'digests':{'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}}
            release={'info':{'name':'demo','version':'1'},'urls':[row]}
            self.assertEqual(verified_release_wheel(p,'demo','1',release)['sha256'],row['digests']['sha256'])
            p.write_bytes(b'changed bytes')
            with self.assertRaises(ValueError):verified_release_wheel(p,'demo','1',release)
            row['yanked']=True
            with self.assertRaises(ValueError):verified_release_wheel(p,'demo','1',release)
    def test_reject_unlocked_npm_and_cargo(self):
        with self.assertRaises(ValueError):npm_components({'packages':{'node_modules/demo':{'version':'1'}}})
        with self.assertRaises(ValueError):cargo_components({'package':[{'name':'demo','version':'1','source':'git+https://example.com/demo'}]})
if __name__=='__main__':unittest.main()
