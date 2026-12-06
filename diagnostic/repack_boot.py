#!/usr/bin/env python3
"""Offline stock FAT capacity/repack helper. No disk I/O or hardware authorization."""
import hashlib
import struct
from build_boot_diag import FAT12, BOOT, END, SIZE, FACTORY_HASH, check_uimage

NAMES = (b'UIMAGE     ', b'UINITRD    ')

def repack(factory, kernel, initrd):
    if len(factory) != SIZE or hashlib.sha256(factory).hexdigest() != FACTORY_HASH:
        raise ValueError('unexpected factory prefix')
    check_uimage(kernel, 2)
    check_uimage(initrd, 3)
    raw = bytearray(factory)
    fat = FAT12(raw)
    entries = []
    for p in range(fat.root, fat.data, 32):
        e = raw[p:p+32]
        if e[0] == 0:
            break
        if e[0] != 0xe5 and e[11] != 0x0f:
            entries.append(bytes(e[:11]))
    if sorted(entries) != sorted(NAMES):
        raise ValueError('unexpected boot directory entries')
    old = [fat.chain(fat.entry(name)[1]) for name in NAMES]
    if set(old[0]) & set(old[1]):
        raise ValueError('overlapping stock clusters')
    occupied = set(old[0]) | set(old[1])
    available = sorted(c for c in range(2, fat.ncluster+2)
                       if c in occupied or fat.next(c) == 0)
    payloads = (kernel, initrd)
    needs = [(len(p)+fat.cluster-1)//fat.cluster for p in payloads]
    if sum(needs) > len(available):
        raise ValueError(f'boot FAT capacity exceeded: need {sum(needs)} clusters, have {len(available)}')
    for c in occupied:
        fat.setnext(c,0)
        p = fat.pos(c)
        raw[p:p+fat.cluster] = bytes(fat.cluster)
    offset = 0
    for name,payload,n in zip(NAMES,payloads,needs):
        entry,_,_ = fat.entry(name)
        chain = available[offset:offset+n]
        offset += n
        for i,c in enumerate(chain):
            p = fat.pos(c)
            raw[p:p+fat.cluster] = payload[i*fat.cluster:(i+1)*fat.cluster].ljust(fat.cluster,b'\0')
            fat.setnext(c, chain[i+1] if i+1<n else 0xfff)
        struct.pack_into('<HI',raw,entry+26,chain[0],len(payload))
    verified = FAT12(raw)
    for name,payload in zip(NAMES,payloads):
        if verified.read(name) != payload:
            raise ValueError('readback mismatch')
    if raw[:BOOT] != factory[:BOOT] or raw[END:] != factory[END:]:
        raise ValueError('non-FAT region changed')
    return bytes(raw)
