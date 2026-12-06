#!/usr/bin/env bash
set -euo pipefail
base=$(realpath "$1")
post="$base/board/my-device/post-build.sh"
test -f "$post"
# Quarantine GA36-specific startup services; no edits to the original upstream repository.
cat >> "$post" <<'EOF'

# Gaminja staging only. These services must be reviewed before activation.
mkdir -p "$TARGET_DIR/usr/share/prugo/disabled-init"
for script in S01resize-home S30usb-gadget S32battery-care S40alsa S50dropbear S90backlight S99appd S99triggerhappy; do
    if [ -f "$TARGET_DIR/etc/init.d/$script" ]; then
        mv "$TARGET_DIR/etc/init.d/$script" "$TARGET_DIR/usr/share/prugo/disabled-init/$script"
    fi
done
# Do not expose an upstream default password through a USB serial login.
sed -i '/^ttyGS0::/d' "$TARGET_DIR/etc/inittab"
# Disk paths are deliberately not selected until the Gaminja partition plan is validated.
sed -i '\|^/dev/mmcblk|d' "$TARGET_DIR/etc/fstab"
EOF
