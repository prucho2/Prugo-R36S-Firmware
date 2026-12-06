#!/usr/bin/env python3
"""TEST01D: match same-SoC sun8iw5 BSP video-mode clock gates and packet geometry.

Reference: BPI-SINOVOIP/BPI-M2M-bsp linux-sunxi/drivers/video/sunxi/
disp/de/lowlevel_sun8iw5/{de_lcd.c,de_lcd.h,de_dsi.c}.
TEST01C verified on hardware, still zero TCON IRQ and black screen.
Keep its HSA correction. Restrict changes to SC3051; no voltage changes.
"""
import sys
from pathlib import Path

root=Path(sys.argv[1])/'drivers/gpu/drm/sun4i'
p=root/'sun4i_tcon.c'
s=p.read_text()
old='''	block_space -= mode->hdisplay + 40;'''
assert s.count(old)==1
s=s.replace(old,old+'''
	/* BSP writes the computed value directly; the mainline macro subtracts 1. */
	if (of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental"))
		block_space++;''')
old='''		     0xe0000000);
}

static void sun4i_tcon0_mode_set_lvds'''
assert s.count(old)==1
s=s.replace(old,'''		     0xe0000000);

	/* A33 BSP enables all four DCLK output gates (bits 31:28). */
	if (of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental")) {
		regmap_update_bits(tcon->regs, SUN4I_TCON0_DCLK_REG,
				   GENMASK(31, 28), GENMASK(31, 28));
		dev_info(tcon->dev, "SC3051 BSP clock gates and block space configured\\n");
	}
}

static void sun4i_tcon0_mode_set_lvds''')
# tcon does not necessarily carry a device pointer; use the verified DSI child.
s=s.replace('dev_info(tcon->dev, "SC3051 BSP','dev_info(&device->dev, "SC3051 BSP')
# Disable the three extra output gates when the associated CRTC is disabled.
old='''	if (enabled) {
		clk_prepare_enable(clk);'''
# Leave this common helper unchanged: gates are set during the specific modeset.
p.write_text(s)
p=root/'sun6i_mipi_dsi.c'
s=p.read_text()
old='''		vblk = 0;
	}

	if (of_device_is_compatible(device->dev.of_node,'''
assert s.count(old)==1
s=s.replace(old,'''		vblk = 0;
		if (device->lanes == 4 &&
		    of_device_is_compatible(device->dev.of_node,
					    "prugo,gaminja-sc3051-experimental")) {
			u32 frame_bytes = mode->htotal * Bpp * mode->vtotal;
			vblk = device->lanes -
			       (frame_bytes - (hblk + 6)) % device->lanes;
		}
	}

	if (of_device_is_compatible(device->dev.of_node,''')
p.write_text(s)
print("SC3051 TEST01D same-SoC BSP gate, block-space and VBLK adjustments applied")
