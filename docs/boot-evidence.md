# Boot evidence (2026-12-06)

Source: user's 34 MiB read-only dump R36S_boot.bin. Header CRC32 c92ffbc3 and partition array CRC32 7083646c independently verified locally. Boot0 marker eGON.BT0 at 0x2004; PHOENIX_CARD_IMG at 0x1c00. Partition header signature TFGPT001 (not standard EFI PART). 512-byte sectors.

| Partition | First LBA | Last LBA |
|---|---:|---:|
| boot-res | 41984 | 50175 |
| env | 50176 | 50687 |
| boot | 50688 | 67071 |
| emusystem | 67072 | 5309951 |
| rootfs | 5309952 | 7407103 |
| rootfs_data | 7407104 | 12649983 |
| GAMES | 12650496 | 30719966 |

Legacy uImages found inside boot:
- 0x18c6200: ARM OpenWrt Linux-3.4.39, payload 3786112 bytes, valid header and data CRC.
- 0x1c63200: initrd, payload 4307456 bytes, valid header and data CRC.

The complete uImage files are 64 bytes longer than their payloads. The stock partition geometry does not match the GA36 image builder. Do not apply GA36 dd offsets to this device. No claim that the vendor boot chain supports an appended DTB until verified. Next: inspect U-Boot environment, recover panel commands from decompressed stock kernel, and identify ADC path. No full card backup or destructive operations planned.
