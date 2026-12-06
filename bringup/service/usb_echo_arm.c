/* SPDX-License-Identifier: GPL-2.0-only */
/* ARM EABI, no libc. Fixed USB link-local echo, at most 1 MiB, one connection. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
static inline long sc(long n,long a,long b,long c){register long r0 asm("r0")=a,r1 asm("r1")=b,r2 asm("r2")=c,r7 asm("r7")=n; asm volatile("svc 0":"+r"(r0):"r"(r1),"r"(r2),"r"(r7):"memory","cc");return r0;}
static unsigned char buf[16384];
struct addr6 {u16 family,port;u32 flow;u8 addr[16];u32 scope;};
static struct addr6 addr={10,0x3baf,0,{0xfe,0x80,0,0,0,0,0,0,0,0,0x50,0x52,0x55,0x47,0x4f,0x02},0}; /* 44859 */
__attribute__((used,noreturn)) void run(int argc,char **argv){
 long s=-1,c=-1,r=1; unsigned total=0; if(argc!=2)goto done;
 for(char *p=argv[1];*p;p++){if(*p<'0'||*p>'9'||addr.scope>1000000)goto done;addr.scope=addr.scope*10+(*p-'0');}if(!addr.scope)goto done;
 s=sc(281,10,1,0);if(s<0)goto done;
 if(sc(282,s,(long)&addr,sizeof addr)<0||sc(284,s,1,0)<0)goto done;
 c=sc(285,s,0,0);if(c<0)goto done;
 while(total<1048576){unsigned left=1048576-total;long n=sc(3,c,(long)buf,left<sizeof buf?left:sizeof buf);if(n<=0)goto done;long off=0;while(off<n){long w=sc(4,c,(long)(buf+off),n-off);if(w<=0)goto done;off+=w;}total+=n;}
 r=0;
 done: if(c>=0)sc(6,c,0,0);if(s>=0)sc(6,s,0,0);sc(1,r,0,0);for(;;){}
}
__attribute__((naked,noreturn)) void _start(void){asm volatile("ldr r0, [sp]\nadd r1, sp, #4\nb run");}
