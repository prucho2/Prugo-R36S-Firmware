# Prugo R36S update and release policy

Owner requirement (2026-12-06): public repository and public versioned release assets; routine network/USB updates must transfer only changed components, not a full SD image. Initial TEST01 is being flashed to the disposable 64 GB card; no further write to it during flashing.

## Published build components

TEST01 release workflow downloads already completed artifacts 16009759031 and 16008359606, verifies their pinned ZIP SHA-256 and internal manifests and publishes immutable versioned assets with a JSON manifest. It does not rebuild ROOTFS or kernel. TEST01 is experimental; the manifest explicitly marks installable_ota=false. GitHub Actions artifacts expire; GitHub Releases are the intended persistent download source. Public release workflow: .github/workflows/publish-test01.yml. Actual publication must be verified.

Factory prefix is not included until its redistribution rights are established. No bank credentials or other secrets have been identified; this is a licensing limitation, not a finding of sensitive data. Public assembler can combine owner-supplied verified prefix and published components. No game ROMs included.

## Incremental OTA architecture

- Boot: distribute changed uImage (~4.33 MB in TEST01) and/or uInitrd (~0.81 MB). Current legacy U-Boot expects an appended DTB inside uImage, not a separate DTB file. DT-only transfer is possible with a local validated repacker, but the installed uImage still needs regeneration and verification. Update boot components as a compatible group, with prior boot backup and tested recovery; FAT overwrites are not inherently power-loss atomic.
- ROOTFS: TEST01 mounts the system read-only. Do not patch its live mounted filesystem. Prefer offline replacement of a staged alternate root filesystem with boot selection, health confirmation and rollback. Existing unused emusystem extent is a candidate for a second root slot, not an implemented feature. For file-level delta updates, require exact base version and verify the reconstructed filesystem before activation. Full compressed ROOTFS fallback (~100 MB based on present archive) avoids whole-card updates.
- Applications/menu/config: versioned file packages for explicitly managed system paths, staged and verified before replacement. Do not overwrite user settings, ROMs or saves. HOME initialization is only for fresh installations; normal updates never replace it wholesale.
- Transport: public HTTPS release downloads using device networking (USB network from PC is a candidate; console built-in Wi-Fi not established). Existing serial maintenance USB is not a bulk OTA transport. Test actual network and transfer before enabling automatic updates. Provide same packages for offline/USB installation.
- Manifest: board ID, release and required base version, dependency compatibility, lengths, SHA-256, and cryptographic signature validated against a trusted device public key. SHA-256 alone is integrity, not publisher authentication. Keep signing private key out of public repository. Prefer component hashes to skip unchanged downloads. Stable channel must not select experimental prereleases automatically.
- Update client: detect exact board, current components and storage layout; stage downloads, enforce space checks, authenticate, validate payload, apply only to intended locations, sync and verify, reboot only as required, health-check and roll back. Never format user storage during normal updates. No automatic update or remote raw disk writer enabled in TEST01.
- Second slot and game storage: still require separate integration and testing. Preserve game/saves storage independently from system updates.

No claim of implemented or hardware-tested OTA until client, recovery, signing, networking and installation tests pass. First confirm TEST01 boots; public packaging can proceed independently.
