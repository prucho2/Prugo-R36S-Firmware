#!/bin/busybox sh
# USB service shell. Development only: physical USB cable grants root.
# No network service, no automatic mounting or writing to any SD partition.
export PATH=/bin
/bin/busybox --install -s /bin
mount -t proc -o nosuid,nodev,noexec proc /proc
mount -t sysfs -o nosuid,nodev,noexec sysfs /sys
mount -t devtmpfs -o nosuid devtmpfs /dev
mount -t tmpfs -o nosuid,nodev,mode=1777,size=256m tmpfs /tmp
mkdir -p /run /mnt/system /mnt/boot
# MMC remains unmounted. Try to mark every discovered card read-only initially.
# A deliberate maintenance command can unlock the verified system card later.
for disk in /dev/mmcblk[0-9]; do
    [ -b "$disk" ] && blockdev --setro "$disk"
done
# A late-discovered card must never be automounted. No factory card in this test.
while :; do
    if [ -c /dev/ttyGS0 ]; then
        stty -F /dev/ttyGS0 115200 -echo 2>/dev/null
        (
            printf '\r\nPRUGO SERVICE 02 READY\r\n'
            uname -a
            printf 'Development USB shell; no SD filesystems mounted.\r\n'
            export PS1='prugo# '
            exec setsid cttyhack /bin/sh -i
        ) </dev/ttyGS0 >/dev/ttyGS0 2>&1
    fi
    sleep 1
done
