#!/usr/bin/env python3
"""Uncompressed newc, same legacy envelope as physically verified Probe 01."""
import struct
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"diagnostic"))
from build_boot_diag import uimage,check_uimage

def executable(path):
    data=Path(path).read_bytes()
    if data[:6]!=b"\x7fELF\x01\x01" or struct.unpack_from("<HH",data,16)!=(2,40):
        raise ValueError("expected ARM ELF executable")
    return data

def archive(entries):
    raw=bytearray()
    for i,(name,mode,data,major,minor) in enumerate(entries,1):
        n=name.encode()+b"\0"
        fields=(i,mode,0,0,2 if mode&0o170000==0o040000 else 1,0,len(data),0,0,major,minor,len(n),0)
        raw+=b"070701"+"".join(f"{v:08x}" for v in fields).encode()+n
        raw+=bytes((-len(raw))%4);raw+=data;raw+=bytes((-len(raw))%4)
    raw+=bytes((-len(raw))%512)
    return bytes(raw)

def main():
    init,busy=map(executable,sys.argv[1:3])
    entries=[(d,0o40755,b"",0,0) for d in ("bin","dev","proc","sys","tmp","run","mnt")]
    entries += [("dev/console",0o20600,b"",5,1),("dev/null",0o20666,b"",1,3),("dev/tty",0o20666,b"",5,0),("bin/busybox",0o100755,busy,0,0),("init",0o100755,init,0,0),("TRAILER!!!",0,b"",0,0)]
    raw=archive(entries)
    out=uimage(raw)
    assert check_uimage(out,3)==raw
    Path(sys.argv[3]).write_bytes(out)
if __name__=="__main__":
    main()
