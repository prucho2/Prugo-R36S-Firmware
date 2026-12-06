#!/usr/bin/env python3
"""Verify the fixed-offset PY32 evidence against the exact factory kernel."""
import argparse
import json
import struct
from pathlib import Path
from extract_sc3051 import unpack_kernel

BASE = 0xc0008000

def word(k, offset):
    return struct.unpack_from('<I', k, offset)[0]

def cstr(k, ptr):
    offset = ptr - BASE
    if not 0 <= offset < len(k):
        raise ValueError('bad kernel string pointer')
    return k[offset:k.index(b'\0',offset)].decode('ascii')

def arm_bl(k, offset):
    ins = word(k, offset)
    if ins >> 24 != 0xeb:
        raise ValueError('expected unconditional ARM BL')
    imm = ins & 0xffffff
    if imm & 0x800000:
        imm -= 1 << 24
    return offset + 8 + imm*4

def verify(k):
    symbols = {}
    for off, expected in [(0x6a4d48,'py32_get_channel_data'),
                          (0x6a7b88,'ads1015_get_adc_channel_data'),
                          (0x6a2e48,'i2c_smbus_read_i2c_block_data')]:
        addr, ptr = struct.unpack_from('<II',k,off)
        if cstr(k,ptr) != expected:
            raise ValueError('export mismatch')
        symbols[expected] = addr - BASE
    if word(k,0x334fc0)!=0xe3500000 or word(k,0x334fcc)!=0x1a000003:
        raise ValueError('chip switch mismatch')
    if arm_bl(k,0x334fd0)!=symbols['ads1015_get_adc_channel_data']:
        raise ValueError('ADS1015 branch mismatch')
    if arm_bl(k,0x334fe0)!=symbols['py32_get_channel_data']:
        raise ValueError('PY32 branch mismatch')
    if arm_bl(k,0x2b41c0)!=0x2b4134 or arm_bl(k,0x2b417c)!=symbols['i2c_smbus_read_i2c_block_data']:
        raise ValueError('transport mismatch')
    if [word(k,o) for o in (0x2b41b4,0x2b41c4,0x2b41c8,0x2b41cc)]!=[0xe3a02002,0xe55b000e,0xe55b300d,0xe1830400]:
        raise ValueError('sample length or byte order mismatch')
    if struct.unpack_from('<HH',k,0x7edae0)!=(0x2e,0xfffe):
        raise ValueError('address list mismatch')
    return dict(chip0='ADS1015',chip_nonzero='PY32',address_candidate=46,
                read='SMBus I2C block read',sample_bytes=2,byte_order='big',
                stock_bus_candidate=0,channel_order=[0,2,3,1],symbols=symbols)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    a=p.parse_args()
    with a.image.open('rb') as f:
        print(json.dumps(verify(unpack_kernel(f.read(34*1024*1024))),indent=2))
