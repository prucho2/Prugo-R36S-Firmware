/* SPDX-License-Identifier: GPL-2.0-only
 * Gaminja control service, independent of game/menu process lifetime.
 * No display, charging or direct PMIC register writes.
 */
#include <linux/input.h>
#include <time.h>

static int controls_open(const char *name, char *path, size_t len)
{
    for (int i=0;i<32;i++) {
        char n[128]={0};
        snprintf(path,len,"/dev/input/event%d",i);
        int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
        if(fd<0) continue;
        if(ioctl(fd,EVIOCGNAME(sizeof(n)),n)>=0 && !strcmp(n,name))
            return fd;
        close(fd);
    }
    return -1;
}
static long long controls_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (long long)t.tv_sec*1000+t.tv_nsec/1000000;
}
static void controls_run(const char *path, char *const args[])
{
    pid_t p=fork();
    if(p==0){execv(path,args);_exit(127);}
    if(p>0){int status;while(waitpid(p,&status,0)<0 && errno==EINTR){}}
}
static void controls_volume(int direction)
{
    int vol=-1, percent, found=0;
    char buf[256], arg[12];
    FILE *f=popen("/usr/bin/amixer -D hw:0 sget Headphone","r");
    if(!f) return;
    while(fgets(buf,sizeof(buf),f)){
        char *p=strstr(buf,"Playback ");
        if(p && sscanf(p,"Playback %d [%d%%]",&vol,&percent)==2){found=1;break;}
    }
    pclose(f);
    if(!found || vol<0 || vol>63) return;
    vol+=4*direction;
    if(vol<0) vol=0;
    if(vol>63) vol=63;
    snprintf(arg,sizeof(arg),"%d",vol);
    char *args[]={"amixer","-q","-D","hw:0","sset","Headphone",arg,
                  vol?"unmute":"mute",NULL};
    controls_run("/usr/bin/amixer",args);
}
static void controls_worker(void)
{
    char path[64];
    int vol=controls_open("1c22800.lradc",path,sizeof(path));
    int power=controls_open("axp20x-pek",path,sizeof(path));
    int pad=controls_open("adc_gamepad",path,sizeof(path));
    /* The dedicated system keys belong to this service; do not intercept
       the gamepad itself. Never grab a device with an unexpected name. */
    if(vol>=0 && ioctl(vol,EVIOCGRAB,1)<0){close(vol);vol=-1;}
    if(power>=0 && ioctl(power,EVIOCGRAB,1)<0){close(power);power=-1;}
    struct pollfd pf[3]={{.fd=vol,.events=POLLIN},
                        {.fd=power,.events=POLLIN},
                        {.fd=pad,.events=POLLIN}};
    int direction=0, select_down=0, start_down=0, chord_sent=0;
    long long repeat=0, pressed=0, chord=0;
    boot_log("Prugo controls: volume, POWER and game exit service started\n");
    while(1){
        if(poll(pf,3,50)<0){if(errno==EINTR)continue;break;}
        long long now=controls_ms();
        for(int i=0;i<3;i++){
            struct input_event e;
            if(pf[i].fd<0)continue;
            while(read(pf[i].fd,&e,sizeof(e))==(ssize_t)sizeof(e)){
                if(e.type!=EV_KEY)continue;
                if(i==0 && (e.code==KEY_VOLUMEUP||e.code==KEY_VOLUMEDOWN)){
                    if(e.value==1){
                        direction=e.code==KEY_VOLUMEUP?1:-1;
                        controls_volume(direction);
                        repeat=now+450;
                    }else if(e.value==0){direction=0;repeat=0;}
                }else if(i==1 && e.code==KEY_POWER){
                    if(e.value==1)pressed=now;
                    else if(e.value==0)pressed=0;
                }else if(i==2){
                    if(e.code==BTN_SELECT)select_down=e.value!=0;
                    if(e.code==BTN_START)start_down=e.value!=0;
                }
            }
            if(pf[i].revents&(POLLERR|POLLHUP|POLLNVAL)){
                close(pf[i].fd);pf[i].fd=-1;
                if(i==0)direction=0;
                if(i==1)pressed=0;
                if(i==2)select_down=start_down=0;
            }
        }
        if(direction && repeat && now>=repeat){controls_volume(direction);repeat=now+150;}
        if(pressed && now-pressed>=1500){
            pressed=0;
            boot_log("Prugo controls: POWER long press, orderly shutdown\n");
            char *args[]={"poweroff",NULL};
            controls_run("/sbin/poweroff",args);
        }
        if(select_down&&start_down){
            if(!chord)chord=now;
            if(!chord_sent && now-chord>=700){
                chord_sent=1;
                char *args[]={"appctl","stop-application",NULL};
                controls_run("/usr/local/bin/appctl",args);
            }
        }else{chord=0;chord_sent=0;}
    }
}
static void controls_start(void)
{
    pid_t p=fork();
    if(p!=0)return;
    setsid();
    int fd=open("/dev/null",O_RDWR);
    if(fd>=0){for(int i=0;i<3;i++)dup2(fd,i);if(fd>2)close(fd);}
    setenv("PATH","/sbin:/bin:/usr/sbin:/usr/bin",1);
    /* BusyBox init finishes mounting proc/run before menu startup. */
    sleep(3);
    controls_worker();
    _exit(0);
}
