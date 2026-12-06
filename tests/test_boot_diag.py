import importlib.util,struct,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('bootdiag',Path(__file__).resolve().parents[1]/'diagnostic/build_boot_diag.py')
b=importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
class DiagTests(unittest.TestCase):
    def test_crc_and_archive(self):
        payload=b.cpio(b'fake-init-test')
        self.assertEqual(len(payload)%512,0)
        self.assertIn(b'TRAILER!!!',payload)
        self.assertEqual(b.check_uimage(b.uimage(payload),3),payload)
        broken=bytearray(b.uimage(payload));broken[-1]^=1
        with self.assertRaises(ValueError): b.check_uimage(broken,3)
    def test_fat_replace(self):
        raw=bytearray(b.SIZE)
        struct.pack_into('<HBHBHHBH',raw,b.BOOT+11,512,8,1,2,512,16384,248,8)
        fat=b.FAT12(raw)
        raw[fat.root:fat.root+11]=b'UINITRD    '
        struct.pack_into('<HI',raw,fat.root+26,2,8192)
        fat.setnext(2,3);fat.setnext(3,0xfff)
        raw[fat.pos(2):fat.pos(2)+8192]=b'a'*8192
        self.assertEqual(fat.read(b'UINITRD    '),b'a'*8192)
        fat.replace(b'UINITRD    ',b'b'*500)
        verified=b.FAT12(raw)
        self.assertEqual(verified.read(b'UINITRD    '),b'b'*500)
        self.assertEqual(verified.next(3),0)
        self.assertEqual(verified.chain(2),[2])
    def test_reject_other_dump(self):
        with self.assertRaises(ValueError): b.build(b'bad',b'bad')
