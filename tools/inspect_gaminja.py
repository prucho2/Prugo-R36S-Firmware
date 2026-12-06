#!/usr/bin/env python3
"""Read-only inspector for the observed Gaminja A33 factory header."""
import argparse, hashlib, json, struct
from pathlib import Path

OFFSET = 0x1392000

def name(raw):
    return raw.split(b'\0', 1)[0].decode('ascii')

def decode(blob):
    count, length, major, minor = struct.unpack_from('<4I', blob)
    if not 1 <= count <= 256 or length != len(blob) or 16 + 40 * count > length:
        raise ValueError('Invalid FEX header')
    def entry(pos):
        if pos < 0 or pos + 40 > length:
            raise ValueError('Entry out of bounds')
        n, a, b = struct.unpack_from('<32sII', blob, pos)
        return name(n), a, b
    sections = {}
    for i in range(count):
        n, keys, offset = entry(16 + 40*i)
        if n in sections or keys > 4096 or offset*4 + keys*40 > length:
            raise ValueError('Invalid section')
        values = {}
        for j in range(keys):
            k, off, kind = entry(offset*4 + j*40)
            typ, words = kind >> 16, kind & 0xffff
            start, end = off*4, (off+words)*4
            if end > length or k in values:
                raise ValueError('Invalid property')
            raw = blob[start:end]
            if typ == 1 and words == 1:
                v = struct.unpack('<i', raw)[0]
            elif typ == 2:
                v = raw.split(b'\0',1)[0].decode('ascii',errors='replace')
            elif typ == 4 and words == 6:
                bank,pin,mux,pull,drive,data = struct.unpack('<6i',raw)
                v = dict(bank=bank,pin=pin,mux=mux,pull=pull,drive=drive,data=data)
            else:
                v = dict(type=typ,raw_hex=raw.hex())
            values[k] = v
        sections[n] = values
    return sections

def inspect(raw):
    if raw[512:520] != b'TFGPT001':
        raise ValueError('Not the observed TFGPT001 layout; refusing to guess')
    if len(raw) < OFFSET + 16:
        raise ValueError('Truncated dump')
    count,size,_,_ = struct.unpack_from('<4I',raw,OFFSET)
    if not 1 <= count <= 256 or not 16 <= size <= 1024*1024 or OFFSET+size > len(raw):
        raise ValueError('Invalid script extent')
    script = raw[OFFSET:OFFSET+size]
    sections = decode(script)
    if sections.get('product',{}).get('machine') != 'parrot' or sections.get('lcd0_para',{}).get('lcd_driver_name') != 'sc3051':
        raise ValueError('Unexpected board/panel; not the target of this port')
    relevant = ['product','target','power_sply','dram_para','lcd0_para','pwm0_para','joypad','gpiokey_para','mmc0_para','mmc1_para','mmc2_para','audio0','pmu1_para','wifi_para','led_para','usbc0']
    return {'schema':1,'layout':'TFGPT001','fex_offset':OFFSET,'fex_size':size,'fex_sha256':hashlib.sha256(script).hexdigest(),'section_count':count,'sections':{k:sections[k] for k in relevant}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('-o','--output',type=Path)
    a=p.parse_args()
    with a.image.open('rb') as f:
        raw=f.read(34*1024*1024)
    data=json.dumps(inspect(raw),indent=2,sort_keys=True)+'\n'
    if a.output: a.output.write_text(data,encoding='utf-8')
    else: print(data,end='')

if __name__ == '__main__': main()
