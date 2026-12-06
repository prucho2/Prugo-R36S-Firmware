#!/usr/bin/env bash
set -euo pipefail
version=1.38.0
curl -fL --retry 3 "https://busybox.net/downloads/busybox-$version.tar.bz2" -o busybox.tar.bz2
echo "34f9ea6ff8636f2c9241153b9114eefa9e65674a45318ae1ef95bb5f31c53bb2  busybox.tar.bz2" | sha256sum -c -
tar -xf busybox.tar.bz2
cd "busybox-$version"
make CROSS_COMPILE=arm-linux-gnueabihf- allnoconfig
python3 - <<'PY'
from pathlib import Path
p=Path('.config')
s=p.read_text()
opts='BUSYBOX FEATURE_INSTALLER STATIC LFS TIME64 FEATURE_SH_MATH FEATURE_SH_MATH_64 FEATURE_DD_IBS_OBS FEATURE_DD_STATUS FEATURE_MOUNT_LOOP_CREATE DESKTOP LONG_OPTS FEATURE_VERBOSE_USAGE FEATURE_INSTALLER ASH SH_IS_ASH ASH_JOB_CONTROL ASH_BASH_COMPAT ASH_ALIAS ASH_EXPAND_PRMT ASH_PRINTF ASH_TEST ASH_HELP ASH_GETOPTS ASH_CMDCMD FEATURE_EDITING FEATURE_TAB_COMPLETION CAT CHMOD CHOWN CP CUT DD FEATURE_DD_SIGNAL_HANDLING DF DU ECHO ENV FALSE HEAD ID LN LS MKDIR MKNOD MV PRINTF PWD READLINK REALPATH RM RMDIR SHA256SUM FEATURE_MD5_SHA1_SUM_CHECK SLEEP SORT STAT STTY SYNC TAIL TEE TEST TOUCH TRUE UNAME WC BASE64 TR GREP FIND XARGS SED AWK TAR FEATURE_TAR_CREATE FEATURE_TAR_GNU_EXTENSIONS GZIP GUNZIP ZCAT HEXDUMP DMESG FEATURE_DMESG_PRETTY MOUNT FEATURE_MOUNT_FLAGS FEATURE_MOUNT_LOOP UMOUNT LOSETUP BLOCKDEV BLKID MKFS_EXT2 FSCK PS TOP KILL KILLALL FREE UPTIME PIDOF REBOOT POWEROFF HALT SETSID CTTYHACK IP FEATURE_IP_ADDRESS FEATURE_IP_LINK FEATURE_IP_ROUTE INSMOD RMMOD LSMOD MODPROBE OD VI FEATURE_VI_COLON FEATURE_VI_SEARCH FEATURE_VI_YANKMARK EXPR DATE CMP DIFF TIMEOUT'.split()
for opt in opts:
    old='# CONFIG_'+opt+' is not set'
    if old in s: s=s.replace(old,'CONFIG_'+opt+'=y')
    elif 'CONFIG_'+opt+'=y' not in s: print('option absent:',opt)
p.write_text(s)
PY
# BusyBox oldconfig may introduce dependencies. Consume defaults, avoid yes/SIGPIPE under pipefail.
set +o pipefail
yes '' | make CROSS_COMPILE=arm-linux-gnueabihf- oldconfig
set -o pipefail
grep -qx CONFIG_STATIC=y .config
grep -qx CONFIG_ASH=y .config
grep -qx CONFIG_LFS=y .config
grep -qx CONFIG_BUSYBOX=y .config
grep -qx CONFIG_FEATURE_INSTALLER=y .config
grep -qx CONFIG_LN=y .config
make -j"$(nproc)" CROSS_COMPILE=arm-linux-gnueabihf-
arm-linux-gnueabihf-strip busybox
