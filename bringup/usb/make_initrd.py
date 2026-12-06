#!/usr/bin/env python3
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'diagnostic'))
from build_boot_diag import cpio,uimage,check_uimage
p=Path(sys.argv[1]).read_bytes()
out=uimage(cpio(p))
check_uimage(out,3)
Path(sys.argv[2]).write_bytes(out)
