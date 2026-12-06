/* SPDX-License-Identifier: GPL-2.0-only
 * TEST01: boot the actual integrated goodluckOS filesystems on a disposable SD.
 * Fixed offsets from TFGPT001, read-only markers before any writable mount.
 * Retain physical-only USB maintenance shell if boot cannot proceed.
 */
#define _FILE_OFFSET_BITS 64
#define main service_main
#include "../bringup/service/init_service.c"
#undef main
#include <linux/loop.h>
#include <stdint.h>

#define ROOT_OFFSET (5309952ULL * 512ULL)
#define ROOT_SIZE (2097152ULL * 512ULL)
#define HOME_OFFSET (7407104ULL * 512ULL)
#define HOME_SIZE (5242880ULL * 512ULL)

static int map_loop(int disk, uint64_t offset, uint64_t size, int ro, char *path, size_t len)
{
    int ctl=open("/dev/loop-control",O_RDWR|O_CLOEXEC);
    if(ctl<0) return -1;
    int n=ioctl(ctl,LOOP_CTL_GET_FREE);
    close(ctl);
    if(n<0) return -1;
    snprintf(path,len,"/dev/loop%d",n);
    int fd=open(path,O_RDWR|O_CLOEXEC);
    if(fd<0) return -1;
    struct loop_config cfg={0};
    cfg.fd=(unsigned int)disk;
    cfg.info.lo_offset=offset;
    cfg.info.lo_sizelimit=size;
    cfg.info.lo_flags=ro?LO_FLAGS_READ_ONLY:0;
    if(ioctl(fd,LOOP_CONFIGURE,&cfg)<0) {close(fd);return -1;}
    return fd;
}
static void detach_loop(int fd)
{
    if(fd>=0){(void)ioctl(fd,LOOP_CLR_FD,0);close(fd);}
}
static int check_marker(const char *path,const char *expected)
{
    char buf[80]={0};
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0) return 0;
    ssize_t n=read(fd,buf,sizeof(buf)-1);
    close(fd);
    return n==(ssize_t)strlen(expected) && !memcmp(buf,expected,(size_t)n);
}
static void boot_log(const char *message)
{
    int fd=open("/dev/kmsg",O_WRONLY|O_CLOEXEC);
    if(fd>=0){say(fd,message);close(fd);}
}
static int try_system(void)
{
    int disk=-1, writable=-1, root=-1, home=-1;
    int root_mounted=0, home_mounted=0;
    char root_dev[40], home_dev[40], header[512];
    uint64_t bytes=0;
    struct stat a,b;
    mkdir("/newroot",0755);
    for(int i=0;i<20;i++){
        disk=open("/dev/mmcblk0",O_RDONLY|O_CLOEXEC);
        if(disk>=0) break;
        sleep(1);
    }
    if(disk<0 || ioctl(disk,BLKGETSIZE64,&bytes)<0 ||
       bytes<HOME_OFFSET+HOME_SIZE ||
       pread(disk,header,sizeof(header),512)!=sizeof(header) ||
       memcmp(header,"TFGPT001",8)) goto fail;
    root=map_loop(disk,ROOT_OFFSET,ROOT_SIZE,1,root_dev,sizeof(root_dev));
    if(root<0 || mount(root_dev,"/newroot","ext4",MS_RDONLY,"noload")<0) goto fail;
    root_mounted=1;
    if(!check_marker("/newroot/etc/prugo-image-id","PRUGO-GAMINJA-TEST01-ROOT\n") ||
       access("/newroot/sbin/init",X_OK)<0 ||
       access("/newroot/home/player",F_OK)<0) goto fail;
    home=map_loop(disk,HOME_OFFSET,HOME_SIZE,1,home_dev,sizeof(home_dev));
    if(home<0 || mount(home_dev,"/newroot/home/player","ext4",MS_RDONLY,"noload")<0) goto fail;
    home_mounted=1;
    if(!check_marker("/newroot/home/player/.prugo-image-id","PRUGO-GAMINJA-TEST01-HOME\n")) goto fail;
    /* Both independent markers are verified before opening the SD for writes. */
    if(umount("/newroot/home/player")<0) goto fail;
    home_mounted=0;
    detach_loop(home);home=-1;
    writable=open("/dev/mmcblk0",O_RDWR|O_CLOEXEC);
    if(writable<0 || fstat(disk,&a)<0 || fstat(writable,&b)<0 || a.st_rdev!=b.st_rdev ||
       pread(writable,header,sizeof(header),512)!=sizeof(header) ||
       memcmp(header,"TFGPT001",8)) goto fail;
    home=map_loop(writable,HOME_OFFSET,HOME_SIZE,0,home_dev,sizeof(home_dev));
    if(home<0 || mount(home_dev,"/newroot/home/player","ext4",MS_RDONLY,"noload")<0) goto fail;
    home_mounted=1;
    if(!check_marker("/newroot/home/player/.prugo-image-id","PRUGO-GAMINJA-TEST01-HOME\n")) goto fail;
    if(umount("/newroot/home/player")<0) goto fail;
    home_mounted=0;
    if(mount(home_dev,"/newroot/home/player","ext4",MS_NOSUID|MS_NODEV,NULL)<0) goto fail;
    home_mounted=1;
    boot_log("PRUGO TEST01 verified ROOT/HOME; starting goodluckOS\n");
    /* The existing init expects to mount /proc, /sys, /tmp and /run itself.
     * Move devtmpfs so it sees the kernel devices immediately. */
    if(mount("/dev","/newroot/dev",NULL,MS_MOVE,NULL)<0) goto fail;
    if(chdir("/newroot")<0 || mount(".","/",NULL,MS_MOVE,NULL)<0 ||
       chroot(".")<0 || chdir("/")<0) {
        /* Once devtmpfs is moved, recovery must not start the normal shell
         * from a partially switched root. Halt in place on error. */
        for(;;) sleep(10);
    }
    close(disk);close(writable);close(root);close(home);
    setenv("PATH","/sbin:/bin:/usr/sbin:/usr/bin",1);
    execl("/sbin/init","init",(char *)NULL);
    boot_log("PRUGO TEST01 could not exec /sbin/init\n");
    for(;;) sleep(10);
fail:
    if(home_mounted) umount("/newroot/home/player");
    detach_loop(home);
    if(root_mounted) umount("/newroot");
    detach_loop(root);
    if(writable>=0) close(writable);
    if(disk>=0) close(disk);
    boot_log("PRUGO TEST01 storage/marker check failed; RAM-only USB maintenance\n");
    return -1;
}
int main(void)
{
    mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755");
    if(try_system()<0) return service_main();
    return 1;
}
