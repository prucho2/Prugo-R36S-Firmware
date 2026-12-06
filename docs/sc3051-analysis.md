# SC3051 reverse-engineering evidence — 2026-12-06

Actual input: R36S_boot.bin (34 MiB), SHA256 58090a956adba5575155e92a2ee92b37f4f3c8177f156a8d5340b39b63a4fcb5. Local read-only inspection completed. No raw vendor firmware or extracted table is committed.

## Reproduce
`python tools/extract_sc3051.py R36S_boot.bin -o sc3051-sequence.json`

Tested against the actual uploaded dump: 157 executable records, including 155 DCS writes and two delays. Legacy uImage CRC checks pass. Decompressed ARM Image is 8,468,384 bytes, hash b5d8e64765fbf74d47295a8cb71cd58dfb32730d19e22360cca42b06ce921826. Embedded gzip starts at payload offset 16255.

## Panel evidence
ARM little-endian Image uses virtual base 0xc0008000. Descriptor "sc3051" at image offset 0x7e2328, referenced by panel registry at 0x7d82cc. Callback pointers are 0xc0247a14, 0xc02478a0, 0xc0247790, 0xc024777c. Init routine at image offset 0x23f924 references 0x7e236c (first record payload), loops in strides of 72. Each record has command byte in little-endian 32-bit field, count/delay in 32-bit field, 64 payload bytes. 1 means delay, 2 terminates. DSI send routine at 0x2295d8 emits DCS packet types 0x05 (zero args), 0x15 (one arg), 0x39 (long). Verified table hash fefcf44087b2829612db599cbe828b9aa5c3d8fa54fa44b66bf6d583a824346e.

Final operations: DCS 0x11, delay 120 ms, DCS 0x29, delay 20 ms. Before these, the table switches to page 0 and sends 0x36 with 0x02 and 0x3a with 0x55. Preserve the exact order; do not assume equivalence to another panel merely because its register-page prefix matches.

Observed open-flow callback sequence: calls indexed panel-power function for rails 0, 1, 2; waits 30 ms; sets pin configuration; waits 10 ms and writes reset line 1, wait 50 ms, 0, wait 10 ms, 1, wait 200 ms; sends table. Open-flow callback list carries delays 30, 10, 200, 0 ms in that order. Exact mapping and semantics of wrapper functions and their delays still need independent verification before implementing hardware enable. Factory close routine sends display-off 0x28, waits 80 ms, sleep-in 0x10, waits 5 ms.

FEX: 21 MHz pixel clock, 689x514 totals, 640x480 active, hbp 28, hsync 4, vbp 18, vsync 4. Approximately 59.3 Hz. FEX back porch conventions, DSI wire format (lcd_dsi_format=0 versus DCS 0x3a=0x55), reset polarity, regulator sequence and video flags must be resolved against the stock driver and mainline driver before enabling the panel. Do not copy GA36 defaults.

## Boot findings
Environment at 0x1880000 (partition env). Stock variables include console=ttyS0,115200, mmc_root=/dev/mmcblk0p5, emusystem=/dev/mmcblk0p4, userdata=/dev/mmcblk0p6. boot_normal loads uImage from the boot FAT partition via sunxi_flash to 0x40007fc0 and uInitrd to 0x48000000, then bootm. Default environment says setargs_nand, but runtime media selection can change it. No assumption of NAND or verified SD boot chain based solely on this default.

uInitrd is an uncompressed newc cpio; its /init implements media discovery, mounts emusystem and auto-detects Batocera, ROCKNIX or EmuELEC. This confirms a vendor-specific boot arrangement; a GA36 Android boot image is not a drop-in replacement.

## Next gates
1. Determine actual mainline U-Boot boot route, board/PMIC and storage mapping; no flash-writing commands.
2. Implement SC3051 DRM panel driver using user-extracted sequence; confirm rail/DSI format and timing. Keep panel disabled until reviewed.
3. Establish ADC controller and GPIO mapping; compile a diagnostic kernel on the pinned upstream baseline.
4. Only then build a test SD image and test on separate media.

No hardware test or firmware build has occurred. Successful parser tests are not a compatibility certification.
