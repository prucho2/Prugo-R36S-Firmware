# EmulationStation integration — 2026-12-13

Goal: preserve the TEST01T Goodluck OS hardware/controls and replace the default front end with real EmulationStation; retain Puppy as a rollback. The blue original R36S remains factory unchanged (gift). Factory images and ROMs remain local, read-only, never committed to the public firmware repo.

## Verified source inventory
Laptop L-PEK, Bridge branch bridge-ipc-laptop, target GAMES (read-only D:\gierki). FILE_LIST results laptop-r36s-stock-list-20261213-01 and laptop-r36s-extracted-list-20261213-02 confirm full clone image 15,728,640,000 B, original blue image 53,687,091,200 B, both with SHA256 sidecar files; extracted clone rootfs.img 1,073,741,824 B, rootfs_data.img 2,684,354,560 B, emusystem.squashfs 990,494,720 B. These are image sizes, not ROM counts or used space. Sidecars have not yet been verified against full images. Exact factory ES versions remain unknown: need read-only filesystem inspection and executable version/build metadata; do not execute vendor binaries on Windows or modify the images.

## Candidate
Latest checked release of alvesmaicon/goodluckOS-emulationstation v0.3.0, published 2026-12-11 20:37 UTC, https://github.com/alvesmaicon/goodluckOS-emulationstation/releases/tag/v0.3.0. Full ZIP 246775173 B SHA256 3580e03386bc035fde600bf28b8aa2774dabd8fdeb1970727de1ca85eb2efee2; update ZIP is not appropriate for first install. Upstream README on goodluckos branch documents GA36-MB A33 testing on v0.1.0 and newer builds, SDL2/SDL2_mixer/FreeType/ALSA/udev/GLES2 requirements, 640x480 themes, generation of es_systems.cfg from apps.puppy, and manual HOME/apps installation. Author reports about 37 MB resident memory while playing. This is an upstream claim, not a physical Gaminja result. Desktop ES-DE 3.5.0 official ARM AppImage is AArch64 and not directly compatible. Prefer the adapted Batocera fork over a new port unless tests fail.

## Gates
1. Read-only inspect both factory ES versions and layout, then identify exact current console kernel/HOME/apps.puppy and available libraries, space and input GUID. No kernel rebuild just to add a menu.
2. Obtain verified full release locally on D:; inspect package scripts, input mapping, dependencies, and game launch integration. Back up HOME configuration. Install as an optional app on test media first using upstream manual steps; no source card changes. Verify screen, pad, game launch/return, metadata, sound, memory, shutdown, and rollback. Only then enable autolaunch. Existing TEST01T game import and custom control worker may need adaptation (avoid duplicate hotkey handlers).
3. Inventory both game libraries by platform, size, SHA256 of ROM payloads, metadata and dependencies; preserve multi-file game sets. Merge to a separate working library, never delete from originals. Validate disk/card capacity before copying.

Status: source inventory and candidate selection completed. No package downloaded to laptop, no ES install, no physical test and no factory version confirmed. The current GAMES Bridge target can list files and read text but cannot inspect nested binary disk filesystems. Need an explicit read-only image inspection workflow.
