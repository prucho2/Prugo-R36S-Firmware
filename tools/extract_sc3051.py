#!/usr/bin/env python3
"""Extract the SC3051 DCS sequence from this exact factory kernel, read only."""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

UIMAGE = 0x18C6200
IMAGE_SHA = 'b5d8e64765fbf74d47295a8cb71cd58dfb32730d19e22360cca42b06ce921826'
TABLE_SHA = 'fefcf44087b2829612db599cbe828b9aa5c3d8fa54fa44b66bf6d583a824346e'
TABLE = 0x7E2364
RECORD_SIZE = 72
MAX_KERNEL = 32 * 1024 * 1024


def unpack_kernel(raw):
    if len(raw) < UIMAGE + 64:
        raise ValueError('truncated uImage header')
    h = raw[UIMAGE:UIMAGE + 64]
    magic, hcrc, _, size, load, entry, dcrc, os_, arch, typ, comp, _ = struct.unpack('>7I4B32s', h)
    if (magic, os_, arch, typ, comp, load, entry) != (0x27051956, 5, 2, 2, 0, 0x40008000, 0x40008000):
        raise ValueError('unexpected legacy ARM uImage')
    if zlib.crc32(h[:4] + bytes(4) + h[8:]) != hcrc:
        raise ValueError('bad uImage header CRC')
    if not 0 < size <= len(raw) - UIMAGE - 64:
        raise ValueError('truncated uImage payload')
    p = raw[UIMAGE + 64:UIMAGE + 64 + size]
    if zlib.crc32(p) != dcrc:
        raise ValueError('bad uImage data CRC')
    start = p.find(b'\x1f\x8b\x08')
    if start < 0:
        raise ValueError('no embedded gzip stream')
    d = zlib.decompressobj(31)
    k = d.decompress(p[start:], MAX_KERNEL + 1)
    if not d.eof or len(k) > MAX_KERNEL:
        raise ValueError('invalid or oversized kernel')
    if hashlib.sha256(k).hexdigest() != IMAGE_SHA:
        raise ValueError('unknown factory kernel: offsets not valid')
    return k


def parse_table(data):
    steps = []
    for pos in range(0, len(data), RECORD_SIZE):
        if pos + RECORD_SIZE > len(data):
            raise ValueError('truncated panel record')
        cmd, count = struct.unpack_from('<II', data, pos)
        if cmd == 2:
            if count != 0 or pos + RECORD_SIZE != len(data):
                raise ValueError('unexpected end record')
            return steps
        if cmd == 1:
            if not 0 < count <= 1000:
                raise ValueError('bad delay')
            steps.append({'delay_ms': count})
        else:
            if cmd > 255 or count > 64:
                raise ValueError('bad DCS record')
            steps.append({'dcs': [cmd, *data[pos+8:pos+8+count]]})
    raise ValueError('missing end record')


def extract(raw):
    k = unpack_kernel(raw)
    if k[0x7E2328:0x7E232F] != b'sc3051\0':
        raise ValueError('panel descriptor not found')
    table = k[TABLE:TABLE + 158 * RECORD_SIZE]
    if hashlib.sha256(table).hexdigest() != TABLE_SHA:
        raise ValueError('panel table hash mismatch')
    steps = parse_table(table)
    if len(steps) != 157 or steps[-4:] != [{'dcs': [0x11]}, {'delay_ms': 120}, {'dcs': [0x29]}, {'delay_ms': 20}]:
        raise ValueError('unexpected panel sequence')
    return {'kernel_sha256': IMAGE_SHA, 'table_sha256': TABLE_SHA, 'steps': steps}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('image', type=Path)
    p.add_argument('-o', '--output', type=Path)
    args = p.parse_args()
    with args.image.open('rb') as f:
        result = extract(f.read(34 * 1024 * 1024))
    text = json.dumps(result, indent=2) + '\n'
    if args.output:
        args.output.write_text(text, encoding='utf-8')
    else:
        print(text, end='')


if __name__ == '__main__':
    main()
