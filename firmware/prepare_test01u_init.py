#!/usr/bin/env python3
"""TEST01U: bounded read-only exFAT library in verified TF1 tail; retain controls."""
from pathlib import Path
import subprocess,sys
base=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(base/"prepare_test01t_init.py"),sys.argv[1],sys.argv[2]],check=True)
p=base/"init_test01t_generated.c"
s=p.read_text()
anchor='    stage("TEST01B: verified ROOT/HOME; switching root\\n");'
assert s.count(anchor)==1
s=s.replace(anchor,r'''    /* TF1 tail only: original system extents remain untouched. */
    {
        const uint64_t library_offset=33554432ULL*512ULL;
        const uint64_t library_size=88080384ULL*512ULL;
        unsigned char boot[512];
        if(bytes==122138624ULL*512ULL &&
           pread(disk,boot,sizeof(boot),library_offset)==sizeof(boot) &&
           !memcmp(boot+3,"EXFAT   ",8) && boot[510]==0x55 && boot[511]==0xaa){
            uint64_t length=0;
            for(int i=0;i<8;i++) length|=(uint64_t)boot[72+i]<<(8*i);
            if(length==88080384ULL && boot[108]==9){
                char lib_dev[40];
                mkdir("/newroot/home/player/library-original",0755);
                int lib=map_loop(disk,library_offset,library_size,1,lib_dev,sizeof(lib_dev));
                if(lib>=0){
                    const char *dir="/newroot/home/player/library-original";
                    if(mount(lib_dev,dir,"exfat",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,
                             "uid=1000,gid=1000,fmask=0133,dmask=0022")<0)
                        detach_loop(lib);
                    else if(!check_marker("/newroot/home/player/library-original/PRUGO-LIBRARY-ID",
                                         "PRUGO-GAMINJA-ORIGINAL-V1\n")){
                        umount(dir);detach_loop(lib);
                    }else{
                        close(lib);boot_log("Prugo: original library mounted read-only\n");
                    }
                }
            }
        }
    }
'''+anchor)
(base/"init_test01u_generated.c").write_text(s)
