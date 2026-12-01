from pathlib import Path
import tempfile
import unittest
from bundle_evidence import Notices,root_notices,compare_install,expected_nsis_host,TAURI_UNKNOWN,TAURI_NSIS

class BundleEvidenceTests(unittest.TestCase):
    def test_notice_original_bytes_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);src=base/'src';src.mkdir()
            (src/'LICENSE-MIT').write_bytes(b'original license\r\n')
            (src/'main.py').write_bytes(b'not a license')
            n=Notices(base/'notice')
            n.record('test','component','1','MIT','fixture',src,root_notices(src))
            n.record('test','no-text','2','MIT','fixture',src,[])
            index=n.index()
            self.assertEqual(index['with_original_notices'],1)
            self.assertEqual(index['notice_file_count'],1)
            self.assertEqual(len(index['gaps']),1)
            self.assertFalse(index['legal_approval'])
            rel=index['components'][0]['notice_files'][0]['bundle_path']
            self.assertEqual((n.root/rel).read_bytes(),b'original license\r\n')
    def test_exact_nsis_marker_and_no_other_differences(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);host=base/'host.exe';original=b'MZ-header'+TAURI_UNKNOWN+b'payload'
            host.write_bytes(original);side=base/'sidecar';side.mkdir()
            dest=base/'installed';dest.mkdir();(dest/'sidecar').mkdir()
            patched,offset=expected_nsis_host(original)
            self.assertEqual(patched,b'MZ-header'+TAURI_NSIS+b'payload')
            target=dest/'tribolab3d.exe';target.write_bytes(patched)
            v=compare_install(host,side,dest,allow_nsis_marker=True)
            self.assertTrue(v['verified']);self.assertEqual(v['host_comparison']['marker_offset'],offset)
            for bad in (original,patched+b'x',patched[:-1]+b'X',b'X'+patched[1:]):
                target.write_bytes(bad)
                self.assertFalse(compare_install(host,side,dest,allow_nsis_marker=True)['verified'])
            with self.assertRaises(ValueError):expected_nsis_host(b'no marker')
            with self.assertRaises(ValueError):expected_nsis_host(TAURI_UNKNOWN*2)
    def test_expected_installed_payload_exact_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);host=base/'host.exe';host.write_bytes(b'host')
            side=base/'sidecar';side.mkdir();(side/'engine.exe').write_bytes(b'engine')
            dest=base/'installed';dest.mkdir();(dest/'sidecar').mkdir()
            (dest/'tribolab3d.exe').write_bytes(b'host')
            (dest/'sidecar/engine.exe').write_bytes(b'engine')
            (dest/'uninstall.exe').write_bytes(b'uninstaller')
            v=compare_install(host,side,dest)
            self.assertTrue(v['verified']);self.assertEqual(v['other_installer_files'],['uninstall.exe'])
            (dest/'sidecar/engine.exe').write_bytes(b'wrong')
            self.assertFalse(compare_install(host,side,dest)['verified'])
            (dest/'sidecar/engine.exe').write_bytes(b'engine')
            (dest/'sidecar/extra.dll').write_bytes(b'extra')
            self.assertFalse(compare_install(host,side,dest)['verified'])
            (dest/'tribolab3d.exe').unlink()
            self.assertIn('tribolab3d.exe',compare_install(host,side,dest)['missing'])

if __name__=='__main__':unittest.main()
