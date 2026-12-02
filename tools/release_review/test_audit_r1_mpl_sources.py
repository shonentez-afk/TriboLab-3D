from hashlib import sha256
from io import BytesIO
import tarfile
import unittest
from audit_r1_mpl_sources import inspect_archive, check_lock, verify_checkout_line_endings, REGISTRY

NAME, VERSION = 'qa-test', '1.2.3'
PREFIX = NAME + '-' + VERSION + '/'
LICENSE = b'Test license bytes, not a real MPL license.\n'

def make_fixture(*, licence=LICENSE, name=NAME, source=True, extra=None, link=False):
    items = {
        PREFIX+'Cargo.toml': f'[package]\nname="{name}"\nversion="{VERSION}"\nlicense="MPL-2.0"\n'.encode(),
        PREFIX+'LICENSE':licence,
    }
    if source:
        items[PREFIX+'src/lib.rs']=b'fn sample() {}'
    if extra:
        items[extra]=b'bad'
    out=BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as archive:
        for path, data in items.items():
            entry=tarfile.TarInfo(path)
            entry.size=len(data)
            archive.addfile(entry,BytesIO(data))
        if link:
            entry=tarfile.TarInfo(PREFIX+'escape')
            entry.type=tarfile.SYMTYPE
            entry.linkname='../outside'
            archive.addfile(entry)
    raw=out.getvalue()
    return raw,(NAME,VERSION,sha256(raw).hexdigest(),'LICENSE',sha256(LICENSE).hexdigest(),'license')

class TestAudit(unittest.TestCase):
    def test_exact(self):
        raw,target=make_fixture()
        row=inspect_archive(raw,target)
        self.assertTrue(row['archive_available_and_verified'])
        self.assertEqual(row['rust_source_files'],1)
        self.assertFalse(row['recipient_access_approved'])

    def test_bad_checksum(self):
        raw,target=make_fixture()
        with self.assertRaisesRegex(ValueError,'SHA'):
            inspect_archive(raw+b'x',target)

    def test_wrong_name(self):
        raw,target=make_fixture(name='other')
        with self.assertRaisesRegex(ValueError,'name/version/license'):
            inspect_archive(raw,target)

    def test_wrong_notice(self):
        raw,target=make_fixture(licence=b'altered')
        with self.assertRaisesRegex(ValueError,'notice differs'):
            inspect_archive(raw,target)

    def test_no_source(self):
        raw,target=make_fixture(source=False)
        with self.assertRaisesRegex(ValueError,'No Rust'):
            inspect_archive(raw,target)

    def test_traversal(self):
        raw,target=make_fixture(extra=PREFIX+'../outside')
        with self.assertRaisesRegex(ValueError,'member/path/type'):
            inspect_archive(raw,target)

    def test_symlink(self):
        raw,target=make_fixture(link=True)
        with self.assertRaisesRegex(ValueError,'member/path/type'):
            inspect_archive(raw,target)

    def test_exact_line_endings(self):
        raw=b'a\nb\n'
        lf=sha256(raw).hexdigest()
        crlf=sha256(raw.replace(b'\n',b'\r\n')).hexdigest()
        verify_checkout_line_endings(raw,lf,crlf)
        with self.assertRaisesRegex(ValueError,'Exact LF'):
            verify_checkout_line_endings(raw.replace(b'\n',b'\r\n'),lf,crlf)
        with self.assertRaisesRegex(ValueError,'Native CRLF'):
            verify_checkout_line_endings(raw,lf,'0'*64)
        with self.assertRaisesRegex(ValueError,'Exact LF'):
            verify_checkout_line_endings(raw+b'c\n',lf,crlf)

    def test_lock(self):
        _,target=make_fixture()
        raw=f'[[package]]\nname="{NAME}"\nversion="{VERSION}"\nsource="{REGISTRY}"\nchecksum="{target[2]}"\n'.encode()
        check_lock(raw,(target,),sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError,'SHA mismatch'):
            check_lock(raw+b'\n',(target,),sha256(raw).hexdigest())
        wrong=raw.replace(target[2].encode(),b'0'*64)
        with self.assertRaisesRegex(ValueError,'Lock identity mismatch'):
            check_lock(wrong,(target,),sha256(wrong).hexdigest())

if __name__=='__main__':
    unittest.main()
