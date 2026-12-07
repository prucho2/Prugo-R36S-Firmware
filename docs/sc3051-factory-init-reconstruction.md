# SC3051 clean factory initialization — architecture gate (2026-12-07)

TEST01O passed one start and failed subsequent reset and menu shutdown/start. TEST01P is a diagnostic build only, not the next accepted display baseline. Do not install successive timing-only candidates or add a postboot correction.

## Reference and boundary

Use the user's actual original Gaminja A33 ARM32 ROM, not GA36, and the verified original bootloader handoff. Source identity: R36S_boot.bin SHA256 58090a956adba5575155e92a2ee92b37f4f3c8177f156a8d5340b39b63a4fcb5; decompressed kernel SHA256 b5d8e64765fbf74d47295a8cb71cd58dfb32730d19e22360cca42b06ce921826. The extracted DCS table is only one part of the factory procedure. The full call graph and chronological register writes have NOT yet been recovered. The original binary is not available in this session's container or file search. Desktop Bridge verified stock filesystem images remain present; do not mistake them for the original boot dump.

## Required implementation design

One board-specific display initialization owner, with explicit phases from the original driver's open flow: clock tree, bus gates and resets, TCON and display engine, DPHY/DSI host, rail and pin setup, physical panel reset, complete DCS table and peripheral-on, TCON start and DSI video start, first-frame delivery, normal DRM page flips. The order of these phases above is an inventory, NOT a claimed verified factory chronological sequence. Reconstruct the chronological sequence from the actual original binary before translating it; include function calls, register masks, waits, polling, reset/clock transitions, and error handling. Preserve stock timing semantics rather than copying final register snapshots. Do not allow generic mainline modeset callbacks to independently configure the same registers or enable scanout before the board-specific sequence. Do not use postboot retries to disguise an invalid first image.

## Known evidence, not guesses

- ARM little-endian 32-bit CPU. Keep 64-bit intermediates for PLL products and timing arithmetic where overflow is possible; the TEST01I overflow fix is independently measured and must be retained. Original clock rate from verified registers, not assumed nominal clock.
- Factory panel 640x480, FEX 21 MHz nominal, total 689x514; RGB888 4 DSI lanes. Original 155 DCS writes and two delays preserved verbatim, including 0x3a=0x55. See docs/sc3051-analysis.md for exact binary offsets.
- Original rails/reset steps in that document. Preserve verified rails (3.0/1.8/2.8 V); do not change charging or supply configuration as part of display work.
- Original handoff CCU PLL-MIPI=90c00026, DSI clock=85008000, DEBE clock=85000001; TCON DCLK=f0000004, TRI0=0161027f, TRI2=0003000a, safe period=013b0003; DSI BASIC_CTL0=00030001, BASIC_CTL1=00000085. These are final-state checkpoints, not a sequence of initialization writes.
- Linux bad-boot snapshot shows matching TCON/DSI/DPHY static fields and 121 VBLK IRQs in 2s. DEBE clock/format differs from factory; color defect already present at console cursor. Do not infer correct pixels from frame interrupts or DCS host completion alone.
- Preserve TF2 OCR correction and non-display hardware work. Preserve ROOTFS/HOME, original card, and bootloader; any candidate is kernel-only unless a demonstrated need arises.

## Acceptance before release

Static review against actual factory call graph and ordered transitions; ARM32 arithmetic checks; no duplicate hardware owner, no hidden postboot worker; compile without rebuilding rootfs; inspect the first Linux console frame and same reference launcher screen; repeated physical starts (side reset, normal shutdown/start) must all show correct colors and no moving bands. A single successful boot is insufficient. Record results in parallel-firmware-build.md. TEST01P compilation already initiated; treat its result only as diagnostic evidence, not a substitute for reconstruction.

## Isolation test Q (2026-12-07)
The original 34 MiB boot dump was recovered from the user's previous Library upload and the decompressed ARM kernel SHA256 independently matches the known original. The original DCS short-write routine at c02315d8 polls previous instruction state at DSI offset 0x10, up to 50 iterations with 100-us wait, then starts the next command. Repeating table analysis alone is not a new solution. Instead TEST01Q patch 094c462ea5add12e82418d1fc6600236aefa4301 tests preserving the physically correct original bootloader's initialized panel state: on first recognized early handoff snapshot, leave reset deasserted, retain rail checks/references, skip the duplicate DCS table and peripheral-on. Later real power cycles or unrecognized handoff retain full reset/table. Existing O host/DRM configuration remains, so Q isolates the panel state but is NOT a complete reconstruction or guaranteed repair. Kernel build workflow c4f99c00f0624b68ecd34ffaee5fbb541551b427. TEST01P built successfully but not installed; avoid cycling through both without reason. Q is not installed or physically tested. No writes to original card, ROOTFS or HOME.
