# SC3051 compile-only implementation

The draft contains the exact 155 functional DCS writes and 2 delays normalized from the user's factory image. The table SHA256 test compares normalized packets against the locally extracted original. It does not contain the vendor kernel or ROMs.

Stock FEX hbp/vbp include sync pulses (see [sunxi DSI BSP source](https://github.com/BPI-SINOVOIP/BPI-M2M-bsp/blob/master/linux-sunxi/drivers/video/sunxi/disp/de/lowlevel_sun8iw5/de_dsi.c) and [sunxi LCD timing notes](https://linux-sunxi.org/LCD)). The candidate DRM mode is 640x480, HFP 21/HSA 4/HBP 24, VFP 16/VSA 4/VBP 14, 21000 kHz. Stock DSI format 0 corresponds to RGB888 on the wire; preserve the distinct panel register 0x3a=0x55 rather than changing it to match an assumption. Video mode flags remain to be verified.

Local compile succeeded with GCC 14.2 and Debian Linux 6.12.107 amd64 kernel headers:
`make -C /usr/src/linux-headers-6.12.107+deb13-amd64 M=$PWD/kernel-draft panel-sc3051-draft.o`
Object symbols for init, shutdown and mode were verified with nm. This checks the C implementation and DRM interface only, not ARM target or real panel operation. No device registration, DT binding or power/reset implementation is present. Do not load or flash this object.

## Stock kernel configuration
Extracted embedded IKCFG gzip at Image offset 0x51cafc; decompressed config 82503 bytes; SHA256 e8da8fe8a3841af98e06a236ccb6d0f16ade27b9845a21bdf3797f5893da91b6.
- CONFIG_ARCH_SUN8IW5P1=y confirms A33 platform.
- CONFIG_JOYSTICK_SINGLE_ADC=y; joystick source strings identify ADC and AMUX setup; FEX amux-chip=1 and mapping 0 2 3 1. ADC protocol still unknown.
- CONFIG_FB_SUNXI=y; CONFIG_FRAMEBUFFER_CONSOLE is not set. A plain text framebuffer diagnostic is not guaranteed visible.
- CONFIG_USB_G_SERIAL and CONFIG_USB_ETH are not set. Do not assume the stock kernel exposes USB serial/network.
- CONFIG_MMC_SUNXI=y. CONFIG_CMDLINE_FROM_BOOTLOADER=y. Stock cmdline default is not proof of the live bootargs.

Next: identify safe PMIC and reset sequencing, derive ADC transport and verify U-Boot handoff on a separate test SD. No flashing or hardware test has occurred.


## Display bring-up candidate, 2026-12-06
The Allwinner BSP enum in [drv_display.h](https://github.com/BPI-SINOVOIP/BPI-M2M-bsp/blob/master/linux-sunxi/include/video/drv_display.h) defines format 0 as RGB888 and interface 0 as video (not command or burst). [BSP de_dsi.c](https://github.com/BPI-SINOVOIP/BPI-M2M-bsp/blob/master/linux-sunxi/drivers/video/sunxi/disp/de/lowlevel_sun8iw5/de_dsi.c) explicitly emits HSS/HSE packets in non-burst mode; mainline candidate uses VIDEO_SYNC_PULSE and four lanes. Keep the extracted DCS 0x3a=0x55 unchanged. Stock GPIO PH4 reset physical high/low/high and 640x480 timing are recorded in the disabled panel node. This is not electrical validation. The mainline DSI host clamps HSA blanking payload to 10 bytes whereas stock computes 2 bytes at the 4-pixel sync width; four-lane vertical blank payload also differs. These are diagnostic targets if video fails, not reasons to patch the generic controller blindly. The PMIC exact variant, DSI host vcc-dsi rail, provider mapping and backlight pin/mux remain unverified; do not activate the node or fake supplies. Keep USB recovery and SD read-only. Driver now logs the failing DCS table index and command. No physical test or RootFS restart. Next gate: resolve rail providers and build an isolated display/service candidate, then test on disposable media with USB diagnostics. 
