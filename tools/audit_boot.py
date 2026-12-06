#!/usr/bin/env python3
"""Inspect vendor partition metadata and legacy uImages; never write to source."""
import argparse, json, struct, zlib
from pathlib import Path

def audit(raw):
    if len(raw)<1024 or raw[512:520]!=b'TFGPT001':
        raise ValueError('unexpected partition format')
    h=struct.unpack_from('<8sIIIIQQQQ16sQIII',raw,512)
    size, expected=h[2:4]
    if not 92<=size<=512:
        raise ValueError('invalid header length')
    header=bytearray(raw[512:512+size])
    header[16:20]=bytes(4)
    if zlib.crc32(header)!=expected:
        raise ValueError('header CRC mismatch')
    lba,count,stride,crc=h[-4:]
    if not 1<=count<=256 or not 128<=stride<=4096 or lba*512+count*stride>len(raw):
        raise ValueError('invalid partition array')
    table=raw[lba*512:lba*512+count*stride]
    if zlib.crc32(table)!=crc:
        raise ValueError('partition CRC mismatch')
    partitions=[]
    for i in range(count):
        p=table[i*stride:(i+1)*stride]
        if not any(p[:16]): continue
        first,last,flags=struct.unpack_from('<QQQ',p,32)
        if first>last or last>h[8]: raise ValueError('invalid LBA range')
        partitions.append(dict(name=p[56:128].decode('utf-16le').rstrip('\0'),first=first,last=last))
    ordered=sorted(partitions,key=lambda p:p['first'])
    if any(a['last']>=b['first'] for a,b in zip(ordered,ordered[1:])):
        raise ValueError('overlapping partitions')
    boot=next(p for p in partitions if p['name']=='boot')
    images=[]
    pos=boot['first']*512
    end=min(len(raw),(boot['last']+1)*512)
    while True:
        pos=raw.find(b'\x27\x05\x19\x56',pos,end)
        if pos<0: break
        if pos+64<=end:
            header=raw[pos:pos+64]
            f=struct.unpack('>7I4B32s',header)
            payload=raw[pos+64:pos+64+f[3]]
            if (pos+64+f[3]<=end and zlib.crc32(header[:4]+bytes(4)+header[8:])==f[1]
                    and len(payload)==f[3] and zlib.crc32(payload)==f[6]):
                images.append(dict(offset=pos,payload_bytes=f[3],load=f[4],entry=f[5],name=f[-1].split(b'\0')[0].decode('ascii',errors='replace')))
        pos+=4
    return dict(layout='TFGPT001',partitions=partitions,images=images)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    a=p.parse_args()
    with a.image.open('rb') as f:
        print(json.dumps(audit(f.read(34*1024*1024)),indent=2))
