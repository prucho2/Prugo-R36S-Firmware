#!/usr/bin/env python3
"""Prepare TEST01C from the already verified TEST01B local prefix; no disk writes."""
import hashlib
from pathlib import Path
from build_boot_diag import FAT12, BOOT, END, check_uimage

here=Path(__file__).resolve().parent
desktop=here.parent
import argparse
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("prefix",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
raw=bytearray(a.prefix.read_bytes())
if len(raw)!=END:
    raise ValueError("Expected TEST01B 32.75 MiB prefix")
expected=dict(line.split(None,1)[::-1] for line in (here/"TEST01B-SHA256SUMS").read_text().splitlines())
digest=lambda data: hashlib.sha256(data).hexdigest()
fat=FAT12(raw)
old=fat.read(b'UIMAGE     ')
initrd=fat.read(b'UINITRD    ')
for name,data,kind in [('uImage',old,2),('uInitrd',initrd,3)]:
    check_uimage(data,kind)
    if digest(data)!=expected[name]:
        raise ValueError("Not exact TEST01B "+name)
new=(here/"uImage").read_bytes()
check_uimage(new,2)
newhash=(here/"uImage.sha256").read_text().split()[0]
if digest(new)!=newhash: raise ValueError("TEST01C hash mismatch")
before=bytes(raw[:BOOT])
fat.replace(b'UIMAGE     ',new)
after=FAT12(raw)
assert after.read(b'UIMAGE     ')==new
assert after.read(b'UINITRD    ')==initrd
assert bytes(raw[:BOOT])==before
with a.output.open('xb') as f:f.write(raw[BOOT:END])
print("Verified TEST01C BOOT:",a.output,"SHA256",digest(raw[BOOT:END]))
