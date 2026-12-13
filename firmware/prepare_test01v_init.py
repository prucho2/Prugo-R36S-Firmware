#!/usr/bin/env python3
"""TEST01V: one read-only exFAT library replacing old GAMES; retain controls."""
from pathlib import Path
import subprocess,sys
base=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(base/"prepare_test01u_init.py"),sys.argv[1],sys.argv[2]],check=True)
p=base/"init_test01u_generated.c"
s=p.read_text()
# Remove the obsolete FAT32 import entirely. Keep system extents unchanged.
a=s.index("    /* Only the exact GAMES extent")
b=s.index("    /* TF1 tail only:",a)
s=s[:a]+s[b:]
assert s.count("33554432ULL*512ULL")==1
s=s.replace("33554432ULL*512ULL","12650496ULL*512ULL")
s=s.replace("TF1 tail only: original system extents remain untouched.","Single exFAT library replaces old GAMES; system extents unchanged.")
(base/"init_test01v_generated.c").write_text(s)
menu=Path(sys.argv[2])
menu.write_text(menu.read_text().replace("/home/player/imported-games/roms","/home/player/library-original/roms"))
