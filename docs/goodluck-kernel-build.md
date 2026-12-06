# Complete kernel build gate

Pinned upstream goodluckOS 4598a3f911a5db88f2579b317db30e7d1064ebec uses Linux v7.2.9; corresponding stable tree commit 5fce161649b4d779d1b76d9fcd52dc77779774b8. Build the vanilla baseline, our disabled board DTB and compile-only driver objects. This does not integrate GA36-specific patches, the rootfs, or register the new drivers. CPU frequency and PMIC driver options are deliberately disabled. No boot authorization. Validate the legacy uImage envelope and appended DTB; report the 8 MiB stock FAT capacity limit. Do not use the GA36 Android boot layout. Diagnostic 03 remains the physical evidence gate for PMIC and live bindings.

## Input controls
The user supplied two additional exterior views of the console. Retain the FEX-derived 17 digital GPIO assignments and 4 analog channels (two sticks). Exterior appearance is not evidence for electrical pin mapping or Linux event codes. Confirm physical mapping via stock input events before enabling a final board profile. Do not assume stick press or shoulder mappings solely from a typical R36S layout.

## First completed baseline and incremental build cache
Run 47664162987 completed successfully in 17m06s (kernel build step 15m01s). Artifact 15994523271, legacy uImage 6,008,052 bytes, FAT data capacity 8,359,936 bytes before initrd/cluster overhead. The full kernel and appended DTB fit the stock boot area. Hardware boot remains unverified; board peripherals and PMIC are deliberately not enabled. No production goodluckOS image.

Use ccache for the ARM target compiler on later runs. Cache entries are saved using unique run/attempt keys with a stable source/compiler-specific restore prefix, compiler content checks, 1 GiB cap and stable Kbuild metadata. The initial cached run is cold: prior uncached artifacts cannot seed compiler objects. Compare ccache hits/misses and measured compile-step duration on the next warm run before claiming a speedup. Host tooling, source checkout, linking and packaging still run. Source, config and compile flag changes invalidate affected entries. No relaxed cache correctness settings.
