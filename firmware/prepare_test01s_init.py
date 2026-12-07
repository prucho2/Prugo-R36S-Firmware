#!/usr/bin/env python3
"""Build a small initramfs-only control update from verified TEST01B init.
Keep installed TEST01R kernel, ROOTFS and HOME unchanged.
"""
from pathlib import Path
import sys
import re
base=Path(__file__).resolve().parent
s=(base/"init_test01b.c").read_text()
old="static int try_system(void)"
assert s.count(old)==1
s=s.replace(old,'#include "prugo-controls.c"\n'+old)
old='    if(mount("/dev","/newroot/dev",NULL,MS_MOVE,NULL)<0) goto fail;'
assert s.count(old)==1
s=s.replace(old,'''    /* Read-only menu override from the trusted initramfs.
       Resolve gamepad by kernel device identity, not GA36 event number. */
    char pad_path[64];
    int pad=controls_open("adc_gamepad",pad_path,sizeof(pad_path));
    if(pad>=0){
        close(pad);
        if(symlink(pad_path,"/dev/input/prugo-gamepad")<0 && errno!=EEXIST)
            boot_log("Prugo controls: cannot create gamepad alias\\n");
        else if(mount("/prugo/apps.puppy","/newroot/usr/share/puppy/apps.puppy",
                      NULL,MS_BIND,NULL)<0)
            boot_log("Prugo controls: menu override failed\\n");
        else
            boot_log("Prugo controls: Gaminja terminal input mapping installed\\n");
    }
'''+old)
old='    execl("/sbin/init","init",(char *)NULL);'
assert s.count(old)==1
s=s.replace(old,'    controls_start();\n'+old)
(base/"init_test01s_generated.c").write_text(s)
menu=Path(sys.argv[1]).read_text()
blocks=re.split(r'(?m)(?=^\[(?:ENTRY|ARCHIVE)\]\s*$)',menu)
blocked={'Resize Home','System Settings','Eject TF-2'}
menu=''.join(b for b in blocks if not any(re.search(r'(?m)^NAME='+re.escape(n)+r'\s*$',b) for n in blocked))
assert '/dev/input/event2' in menu
menu=menu.replace('/dev/input/event2','/dev/input/prugo-gamepad')
# Match the actual Gaminja button codes and keep the stock terminal UI.
menu=menu.replace('--map btn:south key:esc --output', '--map btn:south key:esc --map btn:east key:m --output')
Path(sys.argv[2]).write_text(menu)
