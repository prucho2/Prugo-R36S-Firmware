#!/usr/bin/env python3
"""TEST01F: keep the DSI bus clock enabled while video scanout is active.
Measured TEST01E: bus-mipi-dsi enable_count=0; IRQ count 8 unchanged
over 2s, regmap reads increase it to 14, then it stops again.
The regmap clock attachment only enables the bus during register accesses.
Maintain a clock reference for the full active encoder lifetime.
"""
import sys
from pathlib import Path
p=Path(sys.argv[1])/'drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c'
s=p.read_text()
old='''	reset_control_deassert(dsi->reset);
	clk_prepare_enable(dsi->mod_clk);'''
assert s.count(old)==1
s=s.replace(old,'''	/* DSI VIDEO_VBLK delivery requires the bus clock, not merely the
	 * module/PHY clocks. Match the active video lifetime of the BSP. */
	if (dsi->prugo_vblank_irq > 0) {
		err = clk_prepare_enable(dsi->bus_clk);
		if (err) {
			dev_err(dsi->dev, "SC3051 DSI bus clock enable failed: %d\\n", err);
			regulator_disable(dsi->regulator);
			return;
		}
		dev_info(dsi->dev, "SC3051 DSI bus clock held during scanout\\n");
	}
	reset_control_deassert(dsi->reset);
	clk_prepare_enable(dsi->mod_clk);''')
old='''	clk_disable_unprepare(dsi->mod_clk);
	reset_control_assert(dsi->reset);
	regulator_disable(dsi->regulator);'''
assert s.count(old)==1
s=s.replace(old,old+'''
	if (dsi->prugo_vblank_irq > 0)
		clk_disable_unprepare(dsi->bus_clk);''')
p.write_text(s)
print("SC3051 TEST01F DSI bus clock lifetime corrected")
