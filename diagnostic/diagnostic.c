/* SPDX-License-Identifier: GPL-2.0-only */
/* ARM EABI, freestanding diagnostic init. No persistent writes. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
typedef int s32; typedef unsigned int usize;
#define NULL ((void *)0)
static long sc(long nr,long a,long b,long c,long d,long e,long f) {
 register long r0 asm("r0")=a,r1 asm("r1")=b,r2 asm("r2")=c,r3 asm("r3")=d,r4 asm("r4")=e,r5 asm("r5")=f,r7 asm("r7")=nr;
 asm volatile("svc 0" : "+r"(r0) : "r"(r1),"r"(r2),"r"(r3),"r"(r4),"r"(r5),"r"(r7) : "memory","cc");return r0;
}
void *memset(void *p,int x,usize n){u8 *q=p;while(n--)*q++=(u8)x;return p;}
void *memcpy(void *p,const void *s,usize n){u8 *q=p;const u8 *r=s;while(n--)*q++=*r++;return p;}
static usize len(const char *s){usize n=0;while(s[n])n++;return n;}
static long openf(const char*p,long flags){return sc(5,(long)p,flags,0,0,0,0);}
static long readf(long fd,void*p,usize n){return sc(3,fd,(long)p,n,0,0,0);}
static long writef(long fd,const void*p,usize n){return sc(4,fd,(long)p,n,0,0,0);}
static void closef(long fd){if(fd>=0)sc(6,fd,0,0,0,0,0);}
static long ioctl(long fd,long cmd,void*p){return sc(54,fd,cmd,(long)p,0,0,0);}
static void pause_sec(long s){long ts[2]={s,0};sc(162,(long)ts,0,0,0,0,0);}
static long mnt(const char *type,const char *where,long flags){sc(39,(long)where,0755,0,0,0,0);return sc(21,(long)type,(long)where,(long)type,flags,0,0);}
static int starts(const char *s,const char *p){while(*p){if(*s++!=*p++)return 0;}return 1;}
static int contains(const char *s,const char *p){for(;*s;s++)if(starts(s,p))return 1;return 0;}
static void cat(char *d,usize n,const char*s){usize i=len(d);if(i>=n)return;while(*s&&i+1<n)d[i++]=*s++;d[i]=0;}
static void number(char*d,usize n,u32 v){char t[12];int i=0;do{u32 q=v/10;t[i++]='0'+v-q*10;v=q;}while(v);while(i){char s[2]={t[--i],0};cat(d,n,s);}}
static int readtext(const char*p,char*b,usize n){long fd=openf(p,0),r;if(fd<0){b[0]=0;return 0;}r=readf(fd,b,n-1);closef(fd);if(r<=0){b[0]=0;return 0;}b[r]=0;return 1;}
static char lines[29][54];static int rows;
static void line(const char*s){if(rows>=29)return;usize i=0;while(s[i]&&s[i]!='\n'&&s[i]!='\r'&&i<53){lines[rows][i]=s[i];i++;}lines[rows][i]=0;writef(1,lines[rows],i);writef(1,"\n",1);rows++;}
static void status(const char *label,long rc){char s[96]={0};cat(s,sizeof s,label);if(rc<0){cat(s,sizeof s,"ERR ");number(s,sizeof s,(u32)-rc);}else {cat(s,sizeof s,"OK ");number(s,sizeof s,(u32)rc);}line(s);}
static void value(const char*label,const char*path){char b[256],s[128];s[0]=0;cat(s,sizeof s,label);if(readtext(path,b,sizeof b))cat(s,sizeof s,b);else cat(s,sizeof s,"N/A");line(s);}
static void list(const char *label,const char *dir,int filter,int max){char buf[4096],s[256],path[256],nm[128];long fd=openf(dir,0);int found=0;line(label);if(fd<0){status("  OPEN ",fd);return;}for(;;){long n=sc(217,fd,(long)buf,sizeof buf,0,0,0);if(n<0){status("  GETDENTS ",n);break;}if(!n)break;long pos=0;while(pos+20<=n){u8 *p=(u8*)buf+pos;u16 rec=(u16)p[16]|((u16)p[17]<<8);const char*name=(char*)p+19;if(rec<20||rec>n-pos)break;pos+=rec;if(name[0]=='.')continue;if(filter&&!contains(name,"axp")&&!contains(name,"pmu")&&!contains(name,"power"))continue;if(found>=max)continue;s[0]=0;cat(s,sizeof s,"  ");cat(s,sizeof s,name);path[0]=0;cat(path,sizeof path,dir);cat(path,sizeof path,"/");cat(path,sizeof path,name);cat(path,sizeof path,"/name");if(readtext(path,nm,sizeof nm)){cat(s,sizeof s," ");cat(s,sizeof s,nm);}line(s);found++;}}closef(fd);if(!found)line("  NONE FOUND");}
/* Original 5x7 bitmap glyphs, each number a row of five pixels. */
static const u8 font[][7]={
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},{14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,18,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},{15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},{17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},{2,6,10,18,31,2,2},{31,16,16,30,1,1,30},{14,16,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,1,14},
 {0,0,4,0,4,0,0},{0,0,0,31,0,0,0},{1,2,2,4,8,8,16},{0,0,0,0,0,4,4},{0,0,0,0,0,0,31},{0,0,31,0,31,0,0},{14,17,1,2,4,0,4},{0,0,0,0,0,0,0}};
static const u8*glyph(char c){if(c>='a'&&c<='z')c-=32;if(c>='A'&&c<='Z')return font[c-'A'];if(c>='0'&&c<='9')return font[26+c-'0'];switch(c){case ':':return font[36];case '-':return font[37];case '/':return font[38];case '.':return font[39];case '_':return font[40];case '=':return font[41];case ' ':return font[43];default:return font[42];}}
struct fbfix{char id[16];u32 start,length,type,type_aux,visual;u16 xp,yp,yw,pad;u32 stride,mmio,mmio_len,accel;u16 cap,reserved[2];};
struct bitfield{u32 offset,length,msb;};
struct fbvar{u32 x,y,xv,yv,xo,yo,bpp,gray;struct bitfield r,g,b,a;u32 rest[24];};
static u32 mask(struct bitfield b,u32 bpp){if(!b.length)return 0;if(b.length>16||b.offset>=bpp||b.length>bpp-b.offset||b.msb)return 0;return ((1u<<b.length)-1)<<b.offset;}
static void pix(u8 *p,u32 n,u32 c){for(u32 i=0;i<n;i++)p[i]=(u8)(c>>(8*i));}
static int show(void){struct fbfix f;struct fbvar v;long fd=openf("/dev/fb0",2);if(fd<0)return 0;memset(&f,0,sizeof f);memset(&v,0,sizeof v);if(ioctl(fd,0x4602,&f)<0||ioctl(fd,0x4600,&v)<0){closef(fd);return 0;}
 if(f.type!=0||f.visual!=2||v.gray||v.x<320||v.x>2048||v.y<240||v.y>2048||v.xo>v.xv||v.yo>v.yv||v.x>v.xv-v.xo||v.y>v.yv-v.yo||v.xv>4096||v.yv>4096||(v.bpp!=16&&v.bpp!=24&&v.bpp!=32)||f.length>32*1024*1024||f.stride>16384){closef(fd);return 0;}
 u32 n=v.bpp>>3;if(!f.stride||f.stride<(v.xo+v.x)*n||f.length<(v.yo+v.y)*f.stride){closef(fd);return 0;}
 u32 r=mask(v.r,v.bpp),g=mask(v.g,v.bpp),b=mask(v.b,v.bpp),a=mask(v.a,v.bpp);if(!r||!g||!b){closef(fd);return 0;}u32 fg=r|g|b|a,bg=a;
 long addr=sc(192,0,f.length,3,1,fd,0);if((u32)addr>=0xfffff001u){closef(fd);return 0;}u8*mem=(u8*)addr;u8*screen=mem+v.yo*f.stride+v.xo*n;u32 scale=(v.x>=620&&v.y>=470)?2:1;
 for(u32 y=0;y<v.y;y++)for(u32 x=0;x<v.x;x++)pix(screen+y*f.stride+x*n,n,bg);
 for(int i=0;i<rows;i++){u32 y0=4+i*8*scale;if(y0+7*scale>v.y)break;for(u32 j=0;lines[i][j];j++){u32 x0=4+j*6*scale;if(x0+5*scale>v.x)break;const u8 *p=glyph(lines[i][j]);for(u32 y=0;y<7;y++)for(u32 x=0;x<5;x++)if(p[y]&(16>>x))for(u32 sy=0;sy<scale;sy++)for(u32 sx=0;sx<scale;sx++)pix(screen+(y0+y*scale+sy)*f.stride+(x0+x*scale+sx)*n,n,fg);}}
 sc(91,addr,f.length,0,0,0,0);closef(fd);return 1;}
static void field(const char *path,const char *key,char *out,usize n){char p[256]={0};cat(p,sizeof p,path);cat(p,sizeof p,"/");cat(p,sizeof p,key);if(!readtext(p,out,n))cat(out,n,"N/A");for(usize i=0;out[i];i++)if(out[i]=='\n'||out[i]=='\r'){out[i]=0;break;}}
static void linkfield(const char *label,const char *path){char b[256],s[96]={0};long n=sc(85,(long)path,(long)b,sizeof(b)-1,0,0,0);cat(s,sizeof s,label);if(n<0){cat(s,sizeof s,"ERR ");number(s,sizeof s,(u32)-n);}else {b[n]=0;char *base=b;for(char *p=b;*p;p++)if(*p=='/')base=p+1;cat(s,sizeof s,base);}line(s);}
static void wrap(const char *text,int limit){while(*text&&limit-->0&&rows<28){char b[53];usize n=0;while(text[n]&&text[n]!='\n'&&n<52){b[n]=text[n];n++;}b[n]=0;line(b);text+=n;if(*text=='\n')text++;}}
static void boot_page(void){char b[1024];line("PRUGO DIAGNOSTIC 03 - PAGE 1/3");line("BOOT AND DEVICE BINDINGS");value("RAM: ","/proc/meminfo");value("KERNEL: ","/proc/sys/kernel/osrelease");value("SD0: ","/sys/class/block/mmcblk0/size");value("SD1: ","/sys/class/block/mmcblk1/size");line("BOOT COMMAND LINE:");if(readtext("/proc/cmdline",b,sizeof b))wrap(b,9);else line("N/A");line("I2C BOUND DRIVERS:");linkfield("0-002E: ","/sys/bus/i2c/devices/0-002e/driver");linkfield("0-0048: ","/sys/bus/i2c/devices/0-0048/driver");linkfield("2-003C: ","/sys/bus/i2c/devices/2-003c/driver");line("INPUT DEVICES:");list("INPUT CLASS:","/sys/class/input",0,6);}
static void power_page(void){char buf[4096],p[256],a[96],b[96],c[96],s[128];int count=0;line("PRUGO DIAGNOSTIC 03 - PAGE 2/3");line("REGULATORS: NAME / UV / STATE");long fd=openf("/sys/class/regulator",0);if(fd<0){status("OPEN REGULATOR: ",fd);return;}for(;;){long n=sc(217,fd,(long)buf,sizeof buf,0,0,0);if(n<0){status("GETDENTS: ",n);break;}if(!n)break;long pos=0;while(pos+20<=n){u8 *e=(u8*)buf+pos;u16 rec=(u16)e[16]|((u16)e[17]<<8);if(rec<20||rec>n-pos)break;pos+=rec;const char*name=(char*)e+19;if(!starts(name,"regulator."))continue;p[0]=0;cat(p,sizeof p,"/sys/class/regulator/");cat(p,sizeof p,name);field(p,"name",a,sizeof a);field(p,"microvolts",b,sizeof b);field(p,"state",c,sizeof c);s[0]=0;cat(s,sizeof s,a);cat(s,sizeof s," ");cat(s,sizeof s,b);cat(s,sizeof s," ");cat(s,sizeof s,c);line(s);count++;if(rows>=27)break;}if(rows>=27)break;}closef(fd);if(!count)line("NO REGULATOR ENTRIES");if(rows<26)list("POWER SUPPLY:","/sys/class/power_supply",0,2);}
static char logbuf[65537];
static int interesting(const char *s){return contains(s,"axp")||contains(s,"AXP")||contains(s,"pmu")||contains(s,"PMU")||contains(s,"rsb")||contains(s,"RSB")||contains(s,"py32")||contains(s,"PY32")||contains(s,"ads1015")||contains(s,"ADS1015")||contains(s,"sw2001")||contains(s,"SW2001");}
static void log_page(void){line("PRUGO DIAGNOSTIC 03 - PAGE 3/3");line("KERNEL LOG - PMIC AND I2C");long n=sc(103,3,(long)logbuf,sizeof(logbuf)-1,0,0,0);if(n<0){status("READ KERNEL LOG: ",n);return;}logbuf[n]=0;char *p=logbuf;int count=0;while(*p&&rows<27){char *q=p;while(*q&&*q!='\n')q++;char saved=*q;*q=0;if(interesting(p)){char *msg=p;for(char *r=p;*r;r++){if(*r==']'){msg=r+1;while(*msg==' ')msg++;break;}}wrap(msg,2);count++;}*q=saved;if(!saved)break;p=q+1;}if(!count)line("NO MATCHING LOG ENTRIES");}
__attribute__((noreturn)) void _start(void){mnt("proc","/proc",14);long s=mnt("sysfs","/sys",14);if(s<0)mnt("sysfs","/sys",0);mnt("devtmpfs","/dev",0);pause_sec(3);for(;;){for(int page=0;page<3;page++){rows=0;if(page==0)boot_page();else if(page==1)power_page();else log_page();if(rows<29)line("PHOTO PAGE - NEXT PAGE IN 12 SEC");show();pause_sec(12);}}}
