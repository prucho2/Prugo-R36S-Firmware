/* SPDX-License-Identifier: GPL-2.0-only */
/* RAM-only PID 1. USB CDC ACM read-only diagnostic output, no shell or disk. */
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/utsname.h>
#include <sys/klog.h>
#include <termios.h>
#include <unistd.h>
#include <errno.h>

static void emit(int fd, const char *p, size_t n)
{
    /* A disconnected PC must not wedge PID 1. */
    for (unsigned i=0; n && i<100; i++) {
        ssize_t w=write(fd,p,n);
        if(w>0) {p+=w;n-=(size_t)w;}
        else if(w<0 && errno!=EAGAIN && errno!=EINTR) break;
        else usleep(20000);
    }
}
static void say(int fd,const char *s) { emit(fd,s,strlen(s)); }
static void file(int fd,const char *name)
{
    char b[1024]; int f=open(name,O_RDONLY|O_CLOEXEC);
    if(f<0) return;
    say(fd,name); say(fd,"\r\n");
    ssize_t n=read(f,b,sizeof(b));
    if(n>0) emit(fd,b,(size_t)n);
    close(f);
    say(fd,"\r\n");
}
int main(void)
{
    char line[512],logbuf[8192];
    struct utsname u;
    mount("proc","/proc","proc",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("sysfs","/sys","sysfs",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755");
    for (;;) {
        int fd=open("/dev/ttyGS0",O_RDWR|O_NOCTTY|O_NONBLOCK|O_CLOEXEC);
        if(fd>=0) {
            struct termios t;
            if(tcgetattr(fd,&t)==0) {cfmakeraw(&t); t.c_cflag|=CLOCAL;tcsetattr(fd,TCSANOW,&t);}
            say(fd,"\r\nPRUGO GAMINJA USB PROBE: PID1 RUNNING\r\n");
            if(uname(&u)==0) {
                snprintf(line,sizeof(line),"%s %s %s\r\n",u.sysname,u.release,u.machine);
                say(fd,line);
            }
            file(fd,"/proc/cmdline");file(fd,"/proc/meminfo");
            int n=klogctl(3,logbuf,sizeof(logbuf));
            if(n>0) {say(fd,"Recent kernel log:\r\n");emit(fd,logbuf,(size_t)n);}
            close(fd);
        }
        sleep(8);
    }
}
