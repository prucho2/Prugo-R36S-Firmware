/* SPDX-License-Identifier: GPL-2.0-only */
/* RAM-only service PID1: same nonblocking ttyGS0 open as physical Probe 01.
 * No mounts of storage, no PMIC operations; one explicit USB session at a time. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
#include <signal.h>
#include <linux/fs.h>

static void say(int fd,const char *s) {
    size_t n=strlen(s);
    for (int i=0;n && i<100;i++) {
        ssize_t w=write(fd,s,n);
        if (w>0) {s+=w;n-=(size_t)w;}
        else if (w<0 && errno!=EAGAIN && errno!=EINTR) break;
        else usleep(20000);
    }
}
static void readonly_disks(void) {
    char path[32];
    for(int i=0;i<10;i++) {
        snprintf(path,sizeof(path),"/dev/mmcblk%d",i);
        int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
        if(fd>=0) {int one=1; ioctl(fd,BLKROSET,&one);close(fd);}
    }
}
static int install_applets(void) {
    pid_t p=fork();
    if(p==0) {
        execl("/bin/busybox","busybox","--install","-s","/bin",(char *)NULL);
        _exit(127);
    }
    int status=0;
    if(p<0 || waitpid(p,&status,0)!=p) return -1;
    return WIFEXITED(status)?WEXITSTATUS(status):-1;
}
int main(void) {
    mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755");
    mount("tmpfs","/tmp","tmpfs",MS_NOSUID|MS_NODEV,"mode=1777,size=256m");
    mkdir("/mnt/system",0755);mkdir("/mnt/boot",0755);
    setenv("PATH","/bin",1);setenv("PS1","prugo# ",1);
    int installed=install_applets();
    readonly_disks();
    for (;;) {
        int fd=open("/dev/ttyGS0",O_RDWR|O_NOCTTY|O_NONBLOCK|O_CLOEXEC);
        if(fd<0) {sleep(1);continue;}
        struct termios t;
        if(tcgetattr(fd,&t)==0) {
            cfmakeraw(&t);
            t.c_cflag|=CLOCAL|CREAD;
            t.c_iflag|=ICRNL;
            t.c_oflag|=OPOST|ONLCR;
            t.c_lflag|=ICANON;
            cfsetispeed(&t,B115200);cfsetospeed(&t,B115200);
            tcsetattr(fd,TCSANOW,&t);
        }
        say(fd,"\nPRUGO SERVICE PID1 RUNNING\n");
        if(installed) say(fd,"WARNING: BusyBox applet installer failed\n");
        struct pollfd pfd={.fd=fd,.events=POLLIN};
        int n=poll(&pfd,1,3000);
        if(n>0 && (pfd.revents&POLLIN)) {
            pid_t p=fork();
            if(p==0) {
                setsid();
                (void)ioctl(fd,TIOCSCTTY,0);
                int flags=fcntl(fd,F_GETFL);
                if(flags>=0) fcntl(fd,F_SETFL,flags & ~O_NONBLOCK);
                for(int j=0;j<3;j++) if(dup2(fd,j)<0) _exit(126);
                if(fd>2)close(fd);
                say(STDOUT_FILENO,"\nPRUGO SERVICE SHELL READY\n");
                execl("/bin/busybox","busybox","sh","-i",(char *)NULL);
                say(STDERR_FILENO,"ERROR: BusyBox shell exec failed\n");
                _exit(127);
            }
            close(fd);
            if(p>0) {
                int status;
                while(waitpid(p,&status,0)<0 && errno==EINTR){}
            }
        } else close(fd);
        while(waitpid(-1,NULL,WNOHANG)>0){}
        sleep(1);
    }
}
