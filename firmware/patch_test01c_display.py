#!/usr/bin/env python3
"""TEST01C: board-specific DSI horizontal packet accounting.
Keep all other TEST01B drivers, kernel configuration and native initramfs.
Live TEST01B: TCON GINT0 c8000200 (TRI_UNDERFLOW), zero IRQ, active 640x480.
The stock HSA is four pixels, RGB888 gives 12 bytes including packet overhead.
Mainline adds an unintended eight bytes by imposing a minimum payload of ten,
although that ten-byte minimum describes the complete packet, not its payload.
First candidate preserves exact total 689 pixels and corrects HSA payload to 2.
"""
import sys
from pathlib import Path

p=Path(sys.argv[1])/'drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c'
s=p.read_text()
old='''		hsa = max(HSA_PACKET_OVERHEAD,
			  (mode->hsync_end - mode->hsync_start) * Bpp - HSA_PACKET_OVERHEAD);'''
assert s.count(old)==1
new=old+'''
		if (of_device_is_compatible(device->dev.of_node,
					    "prugo,gaminja-sc3051-experimental")) {
			hsa = max(0, (mode->hsync_end - mode->hsync_start) *
				  Bpp - HSA_PACKET_OVERHEAD);
			dev_info(dsi->dev, "SC3051 HSA payload %u bytes (total %u)\\n",
				 hsa, hsa + HSA_PACKET_OVERHEAD);
		}'''
s=s.replace(old,new)
# Log actual selected packet sizes on the target to correlate with hardware.
old='''	/* How many bytes do we need to send all payloads? */'''
assert s.count(old)==1
s=s.replace(old,'''	if (of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental"))
		dev_info(dsi->dev, "SC3051 timing: HSA=%u HBP=%u HFP=%u HBLK=%u VBLK=%u\\n",
			 hsa, hbp, hfp, hblk, vblk);

'''+old)
p.write_text(s)
print("SC3051-specific packet accounting patch applied")
