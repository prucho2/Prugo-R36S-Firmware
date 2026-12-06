import hashlib, struct, sys, unittest, zlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'diagnostic'))
import repack_boot as r
from build_boot_diag import FAT12, uimage

def kernel(data):
    h=struct.pack('>7I4B32s',0x27051956,0,0,len(data),0x40008000,0x40008000,zlib.crc32(data),5,2,2,0,b'test')
    return h[:4]+struct.pack('>I',zlib.crc32(h))+h[8:]+data

class RepackTests(unittest.TestCase):
    def setUp(self):
        raw=bytearray(r.SIZE)
        struct.pack_into('<HBHBHHBH',raw,r.BOOT+11,512,8,1,2,512,16384,248,8)
        f=FAT12(raw)
        for i,name in enumerate(r.NAMES):
            e=f.root+i*32
            raw[e:e+11]=name
            struct.pack_into('<HI',raw,e+26,i+2,100)
            f.setnext(i+2,0xfff)
        self.factory=bytes(raw)
        self.digest=hashlib.sha256(self.factory).hexdigest()
    def test_grow_kernel_and_shrink_initrd(self):
        k=kernel(bytes(500000)); i=uimage(b'init')
        with patch.object(r,'FACTORY_HASH',self.digest):
            image=r.repack(self.factory,k,i)
        f=FAT12(bytearray(image))
        self.assertEqual(f.read(r.NAMES[0]),k)
        self.assertEqual(f.read(r.NAMES[1]),i)
        self.assertEqual(image[:r.BOOT],self.factory[:r.BOOT])
        self.assertEqual(image[r.END:],self.factory[r.END:])
    def test_overflow(self):
        with patch.object(r,'FACTORY_HASH',self.digest):
            with self.assertRaisesRegex(ValueError,'capacity'):
                r.repack(self.factory,kernel(bytes(9*1024*1024)),uimage(b'init'))

    def test_service_update_preserves_rollback_and_bounds(self):
        old_k, old_i = kernel(b'old kernel'), uimage(b'old init')
        with patch.object(r,'FACTORY_HASH',self.digest):
            prefix = r.repack(self.factory,old_k,old_i)
        h = hashlib.sha256(prefix).hexdigest()
        fat_h = hashlib.sha256(prefix[r.BOOT:r.END]).hexdigest()
        k, i = kernel(b'new kernel'), uimage(b'new init')
        with patch.object(r,'SERVICE_02B_HASH',h), patch.object(r,'SERVICE_02B_FAT_HASH',fat_h):
            manifest, old, new = r.prepare_service_update(prefix,k,i)
            self.assertEqual(old,prefix[r.BOOT:r.END])
            self.assertEqual(len(new),8*1024*1024)
            self.assertEqual(manifest['first_lba'],50688)
            self.assertEqual(manifest['sector_count'],16384)
            self.assertEqual(manifest['rollback_fat_sha256'],fat_h)
            candidate = prefix[:r.BOOT]+new+prefix[r.END:]
            self.assertEqual(manifest['prefix_after_sha256'],hashlib.sha256(candidate).hexdigest())
            self.assertEqual(FAT12(candidate).read(r.NAMES[0]),k)
            self.assertEqual(FAT12(candidate).read(r.NAMES[1]),i)
            self.assertEqual(candidate[:r.BOOT]+old+candidate[r.END:],prefix)
            with self.assertRaisesRegex(ValueError,'not the verified'):
                r.prepare_service_update(bytes(r.SIZE),k,i)
            with self.assertRaisesRegex(ValueError,'capacity'):
                r.prepare_service_update(prefix,kernel(bytes(9*1024*1024)),i)
            with self.assertRaises(ValueError):
                r.prepare_service_update(prefix,k,b'invalid'*10)
        with patch.object(r,'SERVICE_02B_HASH',h), patch.object(r,'SERVICE_02B_FAT_HASH','0'*64):
            with self.assertRaisesRegex(ValueError,'FAT digest'):
                r.prepare_service_update(prefix,k,i)
