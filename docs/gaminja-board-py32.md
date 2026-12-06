# Gaminja board and PY32 ADC — 2026-12-06

Verified against the actual R36S_boot.bin (SHA256 58090a956adba5575155e92a2ee92b37f4f3c8177f156a8d5340b39b63a4fcb5). Unpacked ARM Image matches the existing SC3051 evidence.

## Important correction: joystick ADC

The vendor kernel contains both ADS1015 and PY32 support. At Image offset 0x334fb4, the ADC read wrapper compares the chip selector to zero; zero branches to ADS1015, nonzero calls PY32. Our FEX has amux-chip=1, hence PY32 is the selected transport. The kernel's export table independently identifies both functions. PY32 function at 0x2b41a4 passes the channel as command and requests two bytes; it combines the first byte as the high byte. The transport at 0x2b4134 calls exported i2c_smbus_read_i2c_block_data. The driver address list at 0x7edae0 is 0x002e followed by I2C_CLIENT_END=0xfffe. Detect routine at 0x2b4024 compares an adapter member at +0x198 to zero; bus 0 is the candidate, not yet a physical measurement. FEX enables TWI0 (PH2/PH3) and TWI2 (PE12/PE13). No blind I2C scans or writes are required.

Reproduce with `python tools/verify_py32.py R36S_boot.bin`. The compile-only C helper uses the inferred I2C address, reads channels 0,2,3,1, checks transfer length and errors and leaves the output unchanged on failure. It has no active driver registration. Axis ordering, raw scaling, initial centre and inversion still require verification; no input events yet.

## Board draft
The DTS uses mainline A33 definitions instead of inheriting GA36's board-level power settings. Factory UART0 PB0/PB1 (mux 3), MMC0 PF0-PF5 / PE2 card detect, MMC1 PG0-PG5 / PE1 card detect, and 17 GPIO key codes are described. FEX GPIO bank numbering is one-based; Linux GPIO bank numbering is zero-based. Active-low flags are candidates, not hardware-tested. All these peripherals and PY32 remain disabled. Do not boot the draft; it deliberately omits PMIC/rail configuration, memory geometry, and root filesystem selection.

## Boot/build gate
Upstream goodluckOS baseline 4598a3f builds Android boot images for GA36 at LBA 172032. Our factory boot partition starts at LBA 50688 and uses legacy uImage/uInitrd on FAT; these are different boot paths. No GA36 disk offsets are used here. The new CI cross-compiles the draft objects and DTB using pinned mainline Linux v6.12 (adc218676eef25575469234709c2d87185ca223a) as a known API baseline, not the final goodluckOS kernel version. Output is diagnostic compile artifacts only; no flashable IMG. Next: validate PMIC and DRAM/boot handoff (prefer read-only live evidence or a minimal FEL RAM probe), then integrate with the pinned goodluckOS kernel and build a gated image.

Sources: [mainline A33 DT](https://github.com/torvalds/linux/blob/v6.12/arch/arm/boot/dts/allwinner/sun8i-a33.dtsi), [common A23/A33 DT](https://github.com/torvalds/linux/blob/v6.12/arch/arm/boot/dts/allwinner/sun8i-a23-a33.dtsi), [upstream image builder](https://github.com/CodeZombie/goodluckOS/blob/4598a3f911a5db88f2579b317db30e7d1064ebec/image/Dockerfile).
