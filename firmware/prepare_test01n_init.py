#!/usr/bin/env python3
"""Generate native init with exact once-per-boot TEST01I live restoration.

Run in the same maintenance mount namespace and use the same rootfs BusyBox
devmem applet as the two owner-confirmed manual operations. This deliberately
does not use TEST01J's in-modeset register changes.
"""
from pathlib import Path

base = Path(__file__).with_name("init_test01b.c")
s = base.read_text()
anchor = "    close(ready);\n    for(;;){"
assert s.count(anchor) == 1
worker = r'''
    /* Restore factory timings after the initial userspace modeset, not
     * during panel preparation. One invocation per boot. */
    pid_t lcd_worker = fork();
    if (lcd_worker == 0) {
        sleep(15);
        for (int i = 0; i < 15; ++i) {
            if (access("/proc/1/root/run/appd/appd.pid", F_OK) == 0)
                break;
            sleep(1);
        }
        if (!check_marker("/proc/1/root/etc/prugo-image-id",
                          "PRUGO-GAMINJA-TEST01-ROOT\n"))
            _exit(0);
        int log = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
        if (log >= 0) {
            dup2(log, STDOUT_FILENO);
            dup2(log, STDERR_FILENO);
            if (log > STDERR_FILENO) close(log);
        }
        execl("/bin/busybox", "busybox", "sh", "-c",
              "r=/proc/1/root; d(){ \"$r/lib/ld-linux-armhf.so.3\" --library-path \"$r/lib:$r/usr/lib\" \"$r/bin/busybox\" devmem \"$@\"; }; test \"$(d 0x01c20040 32)\" = 0x90C00026 && test \"$(d 0x01c0c044 32)\" = 0xF0000000 && d 0x01ca0004 32 0xffff0000 && d 0x01ca0010 32 0x00030000 && d 0x01c0c040 32 0x01000000 && d 0x01c20168 32 0x85008000 && d 0x01c0c044 32 0xf0000004 && d 0x01c0c160 32 0x0161027f && d 0x01c0c168 32 0x0003000a && d 0x01c0c1f0 32 0x013b0003 && d 0x01ca0014 32 0x00000085 && d 0x01c0c040 32 0x81000000 && d 0x01ca0048 32 0x63f07006 && d 0x01ca0010 32 0x00030001 && d 0x01ca0004 32 0xffff0004 && echo STOCK_TIMING_APPLIED; for a in 0x01c20168 0x01c0c044 0x01c0c160 0x01c0c168 0x01c0c1f0 0x01ca0014; do printf '%s ' \"$a\"; d \"$a\" 32; done; grep prugo-dsi-vblank /proc/interrupts; sleep 2; grep prugo-dsi-vblank /proc/interrupts", (char *)NULL);
        _exit(127);
    }
'''
s = s.replace(anchor, "    close(ready);\n" + worker + "    for(;;){")
base.with_name("init_test01n_generated.c").write_text(s)
