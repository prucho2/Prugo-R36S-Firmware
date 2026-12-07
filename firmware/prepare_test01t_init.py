#!/usr/bin/env python3
"""TEST01T: mount verified imported GAMES extent, retain S-r2 controls."""
from pathlib import Path
import subprocess,sys,re
base=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(base/"prepare_test01s_init.py"),sys.argv[1],sys.argv[2]],check=True)
p=base/"init_test01s_generated.c"
s=p.read_text()
anchor='    stage("TEST01B: verified ROOT/HOME; switching root\\n");'
assert s.count(anchor)==1
s=s.replace(anchor,'''    /* Only the exact GAMES extent on the already identified system card.
       Source TF2 is never opened. No formatting, partition table writes or
       automatic repair. HOME marker authorizes the completed import. */
    if(check_marker("/newroot/home/player/.prugo-games-imported",
                    "PRUGO-GAMINJA-GAMES-20261207\\n")){
        unsigned char e[128], boot[512];
        uint64_t first=0,last=0;
        const uint64_t games_start=12650496ULL, games_end=30719966ULL;
        if(bytes>=(games_end+1)*512ULL &&
           pread(disk,e,sizeof(e),1792)==sizeof(e) &&
           pread(disk,boot,sizeof(boot),games_start*512ULL)==sizeof(boot)){
            for(int i=0;i<8;i++){
                first|=(uint64_t)e[32+i]<<(8*i);
                last|=(uint64_t)e[40+i]<<(8*i);
            }
            if(first==games_start && last==games_end &&
               !memcmp(e+56,"G\\0A\\0M\\0E\\0S\\0",10) &&
               !memcmp(boot+82,"FAT32   ",8) &&
               boot[510]==0x55 && boot[511]==0xaa){
                char game_dev[40];
                mkdir("/newroot/home/player/imported-games",0755);
                int game=map_loop(disk,games_start*512ULL,
                                  (games_end-games_start+1)*512ULL,1,
                                  game_dev,sizeof(game_dev));
                if(game>=0){
                    if(mount(game_dev,"/newroot/home/player/imported-games",
                             "vfat",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,
                             "uid=1000,gid=1000,utf8=1,fmask=0133,dmask=0022")<0){
                        detach_loop(game);
                        boot_log("Prugo: imported GAMES mount failed\\n");
                    }else{
                        close(game);
                        boot_log("Prugo: imported TF1 GAMES mounted read-only\\n");
                    }
                }
            }
        }
    }
'''+anchor)
(base/"init_test01t_generated.c").write_text(s)
p=Path(sys.argv[2])
menu=p.read_text()
# Fix terminal exit even when evsieve holds the gamepad exclusively.
menu=menu.replace('--map btn:dpad_down key:down --output repeat=enable & less',
                  '--map btn:dpad_down key:down --map btn:south key:q --map btn:east key:q --output repeat=enable & less')
# The same eight installed cores are the only supported launch targets.
# Leave the remaining copied platforms intact, but don't expose broken launchers.
roms="/home/player/imported-games/roms"
supported={
"Playstation":("psx","bin;cue;chd;m3u;iso;pbp"),
"Game Boy (Color)":("gb;gbc","gb;gbc;zip"),
"Super Nintendo":("snes;sfc","sfc;smc;zip;7z"),
"Game Boy Advance":("gba","gba;zip;7z"),
"Nintendo Entertainment System":("nes;famicom","nes;fds;unf;unif;zip;7z"),
"PSP":("psp","iso;cso;chd;pbp"),
"Sega Genesis":("megadrive;genesis","md;smd;gen;bin;zip"),
"Sega Master System":("mastersystem","sms;zip"),
"Sega Game Gear":("gamegear","gg;zip"),
"Sega CD":("megacd","cue;chd;iso"),
}
blocks=re.split(r'(?m)(?=^\[(?:ENTRY|ARCHIVE)\]\s*$)',menu)
out=[]
for block in blocks:
    m=re.search(r'(?m)^NAME=(.*)$',block)
    name=m.group(1).strip() if m else ""
    if block.startswith("[ARCHIVE]"):
        if name in ("DOSBox","Nintendo DS"): continue
        if name in supported:
            names,exts=supported[name]
            paths=[roms+"/"+n for n in names.split(";")]
            block=re.sub(r'(?m)^ENTRY_DIRECTORIES=(.*)$',lambda m:"ENTRY_DIRECTORIES="+m.group(1)+";"+";".join(paths),block)
            block=re.sub(r'(?m)^ENTRY_EXTENSIONS=.*$',"ENTRY_EXTENSIONS="+exts,block)
            block=re.sub(r'(?m)^ENTRY_ICONS_DIRECTORIES=(.*)$',lambda m:"ENTRY_ICONS_DIRECTORIES="+m.group(1)+";"+";".join(x+"/downloaded_images" for x in paths),block)
    out.append(block)
p.write_text("".join(out))
