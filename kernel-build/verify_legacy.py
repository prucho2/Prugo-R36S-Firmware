#!/usr/bin/env python3
"""Validate the legacy ARM envelope; no disk writes."""
import struct
import sys
import zlib
from pathlib import Path

def verify(image, kernel, dtb):
    if len(image)<64 or len(kernel)<48 or len(dtb)<40:
        raise ValueError('truncated input')
    h=struct.unpack('>7I4B32s',image[:64])
    if h[0]!=0x27051956 or h[3]!=len(image)-64 or h[4:6]!=(0x40008000,0x40008000) or h[7:11]!=(5,2,2,0):
        raise ValueError('invalid legacy ARM header')
    if zlib.crc32(image[:4]+bytes(4)+image[8:64])!=h[1] or zlib.crc32(image[64:])!=h[6]:
        raise ValueError('bad legacy CRC')
    if struct.unpack_from('<I',kernel,36)[0]!=0x016f2818:
        raise ValueError('not ARM zImage')
    magic,total=struct.unpack_from('>II',dtb)
    if magic!=0xd00dfeed or total!=len(dtb) or image[64:]!=kernel+dtb:
        raise ValueError('incorrect appended DTB')
    # Entire data area, not actual free space.
    return len(image), ((16384-1-16-32)//8)*4096

if __name__=='__main__':
    size,cap=verify(*(Path(p).read_bytes() for p in sys.argv[1:]))
    print(f'Legacy uImage verified: {size} bytes; stock FAT data area {cap} bytes.')
    print('Fits upper bound only' if size<=cap else 'Exceeds entire FAT data area; redesign boot storage')
    print('BUILD ONLY: no hardware validation, no flashable disk image.')
