# Parallel firmware and goodluckOS userspace — 2026-12-06

## Kernel
Linux v7.2.9 integration now includes the SC3051 DRM panel lifecycle (prepare, mode, shutdown, remove), regulator enable sequencing, GPIO reset and the previously recovered DCS table. The composite driver is built into the kernel when DRM panel directory is selected. No matching enabled board node exists. Probe additionally requires explicit board review property and DSI mode selection. No guessed PMIC voltage settings or charger setup. The physical DSI format, video flags, rail mapping, PMIC exact model and reset lifecycle must still be reviewed; the port is not hardware-tested. Legacy image boot first requires a validated output channel (UART/USB or safe framebuffer handoff) and a board DT with appropriate memory and boot handoff. Not a flashable image.

## Userspace
Separate GitHub workflow starts pinned goodluckOS 4598a3f911a5db88f2579b317db30e7d1064ebec userspace and HOME builds. Buildroot version 2026.08-rc2 is from upstream Dockerfile, ARM Cortex-A7 hardfloat, same upstream packages including Puppy, RetroArch and cores. Upstream libretro recipes fetch moving refs, so the rootfs is not entirely reproducible until those dependencies are pinned. Home archive is separate. Staging rootfs post-build quarantines GA36-specific startup scripts including disk resize, battery-care, USB, SSH, backlight, ALSA, launcher and input hotkeys. It removes fixed mmc partition fstab entries and USB serial login; no default-password exposure on unverified USB. This is a build artifact, not runnable firmware. No original games copied or uploaded.

USB Gadget remains a future enabled option: upstream S30usb-gadget supports ACM plus MTP or NCM and Dropbear. Confirm data port and safe peripheral mode, configure authenticated access before enabling. Game importer will use read-only secondary card and explicit destination, with no automatic formatting. No physical operations until reviewed.

Workflow uses fresh hosted runner; full Buildroot may be resource-intensive. Failure logs must be reviewed before retry. No claim of successful build before CI completion.
