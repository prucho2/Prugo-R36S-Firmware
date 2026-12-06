#!/bin/sh
# RAM-only, bounded hardware trial; no SD writes, no host network changes.
# Usage: sh /tmp/prugo-usb-trial.sh prepare|live|rollback
set -eu
trap '' HUP
g=/sys/kernel/config/usb_gadget/prugo_trial
udc=musb-hdrc.2.auto
legacy=/sys/bus/gadget/drivers/g_serial
log=/tmp/prugo-usb-trial.log
helper=/tmp/prugo-ln-helper-01
record(){ printf '%s\n' "$*" >> "$log"; }
rollback(){
  set +e
  record ROLLBACK_BEGIN
  if test -d "$g"; then
    if test -n "$(cat "$g/UDC")"; then printf '\n' > "$g/UDC" || record UNBIND_FAILED; fi
    rm -f "$g/configs/c.1/acm.usb0" "$g/configs/c.1/ncm.usb0"
    rmdir "$g/configs/c.1/strings/0x409" "$g/configs/c.1" "$g/functions/acm.usb0" "$g/functions/ncm.usb0" "$g/strings/0x409" "$g" || record CLEANUP_FAILED
  fi
  if ! test -L "$legacy/gadget.0"; then printf '%s\n' gadget.0 > "$legacy/bind" || record LEGACY_BIND_FAILED; fi
  record "UDC_FUNCTION=$(cat /sys/class/udc/$udc/function)"
  record ROLLBACK_END
}
case "${1:-}" in
prepare)
  test "$(cat /sys/class/udc/$udc/function)" = g_serial
  test "$(cat /sys/block/mmcblk0/ro)" = 1
  test -x "$helper"
  test -w "$legacy/unbind"
  test -w "$legacy/bind"
  test ! -e "$g"
  if ! grep -q ' /sys/kernel/config ' /proc/mounts; then mount -t configfs none /sys/kernel/config; fi
  : > "$log"
  trap 'rollback' EXIT
  mkdir "$g"
  printf '%s\n' 0x1d6b > "$g/idVendor"
  printf '%s\n' 0x0104 > "$g/idProduct"
  printf '%s\n' 0xef > "$g/bDeviceClass"
  printf '%s\n' 2 > "$g/bDeviceSubClass"
  printf '%s\n' 1 > "$g/bDeviceProtocol"
  mkdir "$g/strings/0x409"
  printf '%s\n' 'Prugo Gaminja trial' > "$g/strings/0x409/product"
  printf '%s\n' 'Prugo development' > "$g/strings/0x409/manufacturer"
  printf '%s\n' 'PRUGO02BTRIAL' > "$g/strings/0x409/serialnumber"
  mkdir "$g/configs/c.1" "$g/configs/c.1/strings/0x409"
  printf '%s\n' 'ACM + NCM trial' > "$g/configs/c.1/strings/0x409/configuration"
  mkdir "$g/functions/acm.usb0" "$g/functions/ncm.usb0"
  "$helper" "$g/functions/acm.usb0" "$g/configs/c.1/acm.usb0"
  "$helper" "$g/functions/ncm.usb0" "$g/configs/c.1/ncm.usb0"
  port=$(cat "$g/functions/acm.usb0/port_num")
  case "$port" in 0|1|2|3) ;; *) exit 1;; esac
  record "ACM_LINE=$port"
  test -z "$(cat "$g/UDC")"
  trap - EXIT
  echo PREPARE_OK
  cat "$log"
  ;;
live)
  test "$(cat /sys/class/udc/$udc/function)" = g_serial
  test "$(cat /sys/block/mmcblk0/ro)" = 1
  test -z "$(cat "$g/UDC")"
  port=$(cat "$g/functions/acm.usb0/port_num")
  case "$port" in 0|1|2|3) ;; *) exit 1;; esac
  # Independent watchdog. No confirmation is required to restore legacy ACM.
  setsid /bin/sh "$0" rollback-timed </dev/null >>"$log" 2>&1 &
  record WATCHDOG_STARTED
  sleep 3
  if ! printf '%s\n' gadget.0 > "$legacy/unbind"; then record LEGACY_UNBIND_FAILED; exit 1; fi
  record LEGACY_UNBOUND
  if ! printf '%s\n' "$udc" > "$g/UDC"; then record COMPOSITE_BIND_FAILED; exit 1; fi
  record COMPOSITE_BOUND
  # A short-lived alternate diagnostic shell. No network service is started.
  setsid /bin/sh -c 'trap "" HUP; exec < "$1" > "$1" 2>&1; stty -echo 2>/dev/null || :; exec /bin/sh -i' sh "/dev/ttyGS$port" </dev/null >>"$log" 2>&1 &
  for i in 1 2 3 4 5; do
    sleep 5
    record "STATE=$(cat /sys/class/udc/$udc/state)"
    record "NET=$(cat "$g/functions/ncm.usb0/ifname")"
  done
  ;;
rollback-timed)
  sleep 45
  rollback
  ;;
rollback)
  rollback
  ;;
*) exit 2;;
esac
