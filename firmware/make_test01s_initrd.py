#!/usr/bin/env python3
"""Package TEST01S initramfs and the trusted menu override, without kernel changes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bringup/service"))
from make_native_initrd import archive, executable, uimage, check_uimage
init,busy=map(executable,sys.argv[1:3])
menu=Path(sys.argv[3]).read_bytes()
entries=[(d,0o40755,b"",0,0) for d in ("bin","dev","proc","sys","tmp","run","mnt","prugo")]
entries += [("dev/console",0o20600,b"",5,1),("dev/null",0o20666,b"",1,3),("dev/tty",0o20666,b"",5,0),("bin/busybox",0o100755,busy,0,0),("init",0o100755,init,0,0),("prugo/apps.puppy",0o100644,menu,0,0),("TRAILER!!!",0,b"",0,0)]
raw=archive(entries)
out=uimage(raw)
assert check_uimage(out,3)==raw
assert (len(out)+4095)//4096+(4367996+4095)//4096<=2041
Path(sys.argv[4]).write_bytes(out)
