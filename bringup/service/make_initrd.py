#!/usr/bin/env python3
"""Create gzip-compressed newc archive; U-Boot wrapper passes it unchanged."""
import gzip,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'diagnostic'))
from build_boot_diag import uimage,check_uimage
base=Path(__file__).parent
busy=Path(sys.argv[1]).read_bytes()
assert busy[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<H',busy,18)[0]==40
entries=[(d,0o40755,b'',0,0) for d in ('bin','dev','proc','sys','tmp','run','mnt')]
entries += [('dev/console',0o20600,b'',5,1),('dev/null',0o20666,b'',1,3),('dev/tty',0o20666,b'',5,0),('bin/busybox',0o100755,busy,0,0),('init',0o100755,(base/'init.sh').read_bytes(),0,0),('TRAILER!!!',0,b'',0,0)]
raw=bytearray()
for i,(name,mode,data,major,minor) in enumerate(entries,1):
    n=name.encode()+b'\0'
    fields=(i,mode,0,0,2 if mode&0o170000==0o040000 else 1,0,len(data),0,0,major,minor,len(n),0)
    raw+=b'070701'+''.join(f'{v:08x}' for v in fields).encode()+n
    raw+=bytes((-len(raw))%4);raw+=data;raw+=bytes((-len(raw))%4)
raw+=bytes((-len(raw))%512)
compressed=gzip.compress(bytes(raw),compresslevel=9,mtime=0)
out=uimage(compressed)
assert gzip.decompress(check_uimage(out,3))==raw
Path(sys.argv[2]).write_bytes(out)
