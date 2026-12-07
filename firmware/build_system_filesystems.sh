#!/usr/bin/env bash
# Build final system partitions from already compiled goodluckOS archives.
# Regular files only; never accepts or mounts a physical block device.
set -euo pipefail
input=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -p "$out"
test -f "$input/gaminja-rootfs-staging.tar"
test -f "$input/home.tar"
(cd "$input" && sha256sum -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'sudo rm -rf "$tmp"' EXIT
mkdir "$tmp/root" "$tmp/home"
sudo tar --numeric-owner --same-owner --same-permissions -xf "$input/gaminja-rootfs-staging.tar" -C "$tmp/root"
sudo tar --numeric-owner --same-owner --same-permissions -xf "$input/home.tar" -C "$tmp/home"
test -f "$tmp/root/usr/share/prugo/board-policy.json"
test -x "$tmp/root/usr/bin/puppy"
test -x "$tmp/root/usr/bin/retroarch"
test -x "$tmp/root/usr/local/bin/appctl"
# The HOME archive uses uid 1001; the compiled rootfs defines player as 1000.
uid=$(awk -F: '$1=="player"{print $3}' "$tmp/root/etc/passwd")
gid=$(awk -F: '$1=="player"{print $4}' "$tmp/root/etc/passwd")
test "$uid" = 1000
test "$gid" = 1000
sudo chown -R "$uid:$gid" "$tmp/home"
# mke2fs -d copies children but may retain root inode ownership as 0:0.
# Explicitly set HOME filesystem root ownership below after mkfs.
sudo chmod 0755 "$tmp/home/.local/launcher.sh"
sudo mkdir -p "$tmp/root/home/player"
sudo chown "$uid:$gid" "$tmp/root/home/player"
# Initialise the measured Gaminja codec path before apps start.
sudo tee "$tmp/root/etc/init.d/S40alsa-prugo" >/dev/null <<'EOF'
#!/bin/sh
[ "$1" = start ] || exit 0
amixer -D hw:0 sset 'AIF1 DA0' 75%
amixer -D hw:0 sset 'DAC' 75% unmute
amixer -D hw:0 sset 'AIF1 Slot 0 Digital DAC' on
amixer -D hw:0 sset 'Headphone' 65% unmute
amixer -D hw:0 sset 'Speaker' on
EOF
sudo chmod 0755 "$tmp/root/etc/init.d/S40alsa-prugo"
# Re-enable the existing launcher supervisor, not GA36's peripheral scripts.
# It starts only when the final board exposes a DRM device; no restart storm
# if the hardware driver fails. This is part of final rootfs, not service media.
sudo tee "$tmp/root/etc/init.d/S99appd" >/dev/null <<'EOF'
#!/bin/sh
case "$1" in
start)
    for dev in /dev/dri/card*; do
        if [ -c "$dev" ]; then
            /usr/local/bin/appctl start
            exit $?
        fi
    done
    echo "Prugo: launcher requires a working DRM device" >/dev/kmsg
    ;;
stop) /usr/local/bin/appctl stop ;;
restart) "$0" stop; "$0" start ;;
status) /usr/local/bin/appctl status ;;
esac
EOF
sudo chmod 0755 "$tmp/root/etc/init.d/S99appd"
# Do not expose GA36 resize/USB commands in the launcher until adapted.
sudo python3 - "$tmp/root/usr/share/puppy/apps.puppy" <<'PY'
import re,sys
from pathlib import Path
p=Path(sys.argv[1])
s=p.read_text()
blocks=re.split(r'(?m)(?=^\[(?:ENTRY|ARCHIVE)\]\s*$)',s)
blocked={'Resize Home','System Settings','Eject TF-2'}
p.write_text(''.join(b for b in blocks if not any(re.search(r'(?m)^NAME='+re.escape(n)+r'\s*$',b) for n in blocked)))
PY
# Marker pairs ensure the final initramfs can distinguish our filesystem
# from the owner's original SD, before mounting anything read-write.
printf '%s\n' 'PRUGO-GAMINJA-TEST01-ROOT' | sudo tee "$tmp/root/etc/prugo-image-id" >/dev/null
printf '%s\n' 'PRUGO-GAMINJA-TEST01-HOME' | sudo tee "$tmp/home/.prugo-image-id" >/dev/null
sudo chown "$uid:$gid" "$tmp/home/.prugo-image-id"
# Exact TFGPT001 extents: rootfs 5309952..7407103, HOME 7407104..12649983.
# ext4 feature subset compatible with the new kernel; no physical mounts.
for name in rootfs home; do
    target="$out/$name.ext4"
    test ! -e "$target"
    case "$name" in
      rootfs) bytes=1073741824; label=PRUGO_ROOT; dir="$tmp/root" ;;
      home) bytes=2684354560; label=PRUGO_HOME; dir="$tmp/home" ;;
    esac
    truncate -s "$bytes" "$target"
    sudo mke2fs -q -t ext4 -F -L "$label" -m 0 -E lazy_itable_init=0,lazy_journal_init=0 -d "$dir" "$target"
    if [ "$name" = home ]; then
        debugfs -w -R "set_inode_field / uid $uid" "$target"
        debugfs -w -R "set_inode_field / gid $gid" "$target"
        debugfs -R "stat /" "$target" 2>/dev/null | grep -Eq "User:[[:space:]]+$uid[[:space:]]+Group:[[:space:]]+$gid([[:space:]]|$)"
    fi
    test "$(stat -c %s "$target")" = "$bytes"
    e2fsck -fn "$target"
done
debugfs -R 'cat /etc/prugo-image-id' "$out/rootfs.ext4" 2>/dev/null | grep -Fx PRUGO-GAMINJA-TEST01-ROOT
debugfs -R 'cat /.prugo-image-id' "$out/home.ext4" 2>/dev/null | grep -Fx PRUGO-GAMINJA-TEST01-HOME
debugfs -R 'stat /usr/bin/puppy' "$out/rootfs.ext4"
debugfs -R 'stat /.local/launcher.sh' "$out/home.ext4"
(cd "$out" && sha256sum rootfs.ext4 home.ext4 > SHA256SUMS)
