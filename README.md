# Prugo-R36S-Firmware

Experimental port of [goodluckOS](https://github.com/CodeZombie/goodluckOS) for the Gaminja Batocera R36S clone, Allwinner A33/R16-family, SC3051 display. **Not flashable yet.** No factory-card backup required; use a separate test SD card. Never bypass the upstream compatibility gate.

Upstream baseline: [4598a3f](https://github.com/CodeZombie/goodluckOS/commit/4598a3f911a5db88f2579b317db30e7d1064ebec). GPL-2.0. See LICENSE. No vendor binaries, ROMs or credentials are committed.

## Current development status — TEST01J (2026-12-07)
TEST01J boots on the physical target from a separate test SD, using the vendor boot chain and the new kernel, ROOTFS and HOME. USB maintenance and 60 Hz display timing are verified; image completeness, persistent brightness, audio, game launches, input, secondary SD, charging/power and original game import remain unfinished. Not a production release. The chronological [live test log and outstanding gates](docs/parallel-firmware-build.md#test01j-owner-report-and-follow-up-diagnostics-2026-12-07-01240129-utc) supersedes earlier bring-up status below. Historical sections remain for traceability.

## Reproduce analysis
- `python tools/inspect_gaminja.py R36S_boot.bin -o full-profile.json`
- `python tools/audit_boot.py R36S_boot.bin`
- `python -m unittest discover -s tests -v`

The checked-in hardware JSON is a curated subset of the verified factory FEX. The inspector emits the full selected sections. FEX offset 0x1392000, 43008 bytes, 84 sections. The raw dump stays local.

## Current gates
| Subsystem | Factory evidence | GA36 baseline | Next |
|---|---|---|---|
| CPU | A33/R16 family, 1008 MHz boot | A33 up to 1200 MHz | Keep stock limits; confirm OPP |
| LCD | SC3051, 640x480, four DSI lanes | JD9366 | Recover exact panel init and power sequence |
| DSI | DLDO3 2800 mV, ELDO2 1800 mV, DC1SW | DLDO3 3000 mV, DC1SW | Verify regulator sequence before enabling |
| Backlight | PWM0 50 kHz | 20 kHz | Translate stock settings |
| SD detect | PE2 / PE1 | PB4 / broken-cd | Validate mux/polarity |
| Input | ADC joystick and GPIO keys | UART joystick | Identify ADC chip and protocol |
| Boot | TFGPT001, legacy uImage/uInitrd | MBR, Android boot | Establish actual SD boot chain before packaging |

Factory values are evidence, not measured electrical specifications. No GA36 power/charging defaults, overclocking or blind flashing. Initial target: diagnostic kernel with verified boot and conservative hardware configuration, panel disabled until verified. Related upstream [issue #152](https://github.com/CodeZombie/goodluckOS/issues/152) concerns a different LCD variant.

See [boot evidence](docs/boot-evidence.md). Current CI is validation only; no deploy or firmware image.

## SC3051 analysis
The exact factory panel command table has been located and extracted locally (155 DCS writes, two delays). See [SC3051 analysis](docs/sc3051-analysis.md) for reproduction, evidence and outstanding safety gates. Still no bootable image.

The [compile-only SC3051 draft](docs/sc3051-draft.md) implements the recovered DCS data and DRM timings; local compilation passed against Linux 6.12 headers. It is not registered as a panel driver and is not a flashable firmware.

## Gaminja board and ADC
[Board and PY32 evidence](docs/gaminja-board-py32.md): corrected ADC selection (PY32, not ADS1015), 17 GPIO keys, disabled board DTS, and ARM cross-compile workflow. The first cross-compile uses Linux v6.12 as an API baseline. Artifacts are explicitly not flashable.

## Stock boot diagnostic 01
A separate stock-kernel diagnostic prefix has been generated and verified offline from the 34 MiB factory dump. [Reproduction and limitations](docs/boot-diagnostic-01.md). No vendor binaries or games are stored in the repository. Actual test on the console is still required.

## Physical boot test
Diagnostic 01 booted on real hardware. 512 MiB nominal RAM; stock kernel and custom init confirmed. Diagnostic 02 improves mount and enumeration diagnostics; [results and limitations](docs/boot-diagnostic-02.md).

Diagnostic 02 passed on physical hardware; both MMC devices and I2C registrations confirmed. [Diagnostic 03](docs/boot-diagnostic-03.md) captures live boot arguments, driver bindings, regulator reports and filtered kernel log.

## GoodluckOS kernel baseline
[Full ARM kernel build gate](docs/goodluck-kernel-build.md): pinned upstream version, disabled board draft, legacy boot envelope validation. Build artifacts are not flashable.

## Diagnostic 03 results
[Physical live hardware evidence and boot FAT repacking](docs/diagnostic-03-results.md). No PMIC activation and no flashable mainline image yet.

## Parallel firmware build
[Kernel integration and separate userspace/HOME staging](docs/parallel-firmware-build.md). No flashable image yet.

## Mandatory target board policy
[Prugo Gaminja hardware contract](docs/gaminja-board-contract.md). GA36 hardware assumptions are excluded; adapt completed userspace staging archives with the board-specific policy tool before any future image assembly.
