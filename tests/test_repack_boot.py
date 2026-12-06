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
