#!/usr/bin/env python3
"""Offline stock FAT capacity/repack helper. No disk I/O or hardware authorization."""
import hashlib
import struct
from build_boot_diag import FAT12, BOOT, END, SIZE, FACTORY_HASH, check_uimage

NAMES = (b'UIMAGE     ', b'UINITRD    ')

def repack(factory, kernel, initrd, *, expected_hash=None):
    if expected_hash is None:
        expected_hash = FACTORY_HASH
    if len(factory) != SIZE or hashlib.sha256(factory).hexdigest() != expected_hash:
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


# Only the independently read-back, physically booted Service 02B prefix.
SERVICE_02B_HASH = '33f7462cf961935b762f5ea2f34442e227af942885f5fe92eccae0d4755273d5'
SERVICE_02B_FAT_HASH = 'a36b8e8d8c2cfc2f4e3bc87d75c1060fba535d31003f315edb65a83e56f812df'

def prepare_service_update(prefix, kernel, initrd):
    """Build offline candidate and rollback FAT blobs. Never accesses a device.

    Reject unknown boot state instead of guessing offsets or accepting arbitrary
    cards. A future device-side updater must independently check the live card,
    current FAT digest and rollback availability before any write.
    """
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    if len(prefix) != SIZE or digest(prefix) != SERVICE_02B_HASH:
        raise ValueError('not the verified Service 02B prefix')
    old = bytes(prefix[BOOT:END])
    if digest(old) != SERVICE_02B_FAT_HASH:
        raise ValueError('unexpected Service 02B FAT digest')
    current = FAT12(prefix)
    for name, kind in zip(NAMES, (2, 3)):
        check_uimage(current.read(name), kind)
    candidate = repack(prefix, kernel, initrd, expected_hash=SERVICE_02B_HASH)
    new = candidate[BOOT:END]
    if len(new) != len(old) or len(old) != 8 * 1024 * 1024:
        raise ValueError('unexpected boot partition extent')
    manifest = {
        'schema': 1, 'kind': 'offline-candidate-not-authorized-for-write',
        'sector_size': 512, 'first_lba': BOOT // 512,
        'sector_count': (END - BOOT) // 512,
        'prefix_before_sha256': digest(prefix),
        'prefix_after_sha256': digest(candidate),
        'rollback_fat_sha256': digest(old), 'candidate_fat_sha256': digest(new),
        'kernel_sha256': digest(kernel), 'initrd_sha256': digest(initrd),
    }
    return manifest, old, new
