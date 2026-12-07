#!/usr/bin/env python3
"""TEST01M: use measured factory DSI clock before SC3051 DCS initialization.

TEST01J applies the stock clock only after the panel initialization and
peripheral-on packet. The successful TEST01I live transition and subsequent
bad cold starts make this ordering a specific candidate, not a proven cause.
Keep the original DCS table, PHY configuration and final stock timing.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c"
s = p.read_text()
old = """	phy_power_on(dsi->dphy);

	if (dsi->panel)
		drm_panel_prepare(dsi->panel);"""
assert s.count(old) == 1
new = """	phy_power_on(dsi->dphy);

	/* Initialize the panel using the same clock configuration as the
	 * original bootloader, not the transient generic CCF configuration.
	 * TEST01J also reapplies this value immediately before video start.
	 */
	if (dsi->prugo_vblank_irq > 0) {
		void __iomem *ccu_dsi = ioremap(0x01c20168, 4);

		if (ccu_dsi) {
			writel(0x85008000, ccu_dsi);
			readl(ccu_dsi);
			iounmap(ccu_dsi);
			dev_info(dsi->dev, "SC3051 stock CCU clock applied before DCS\\n");
		}
	}

	if (dsi->panel)
		drm_panel_prepare(dsi->panel);"""
p.write_text(s.replace(old, new))
print("TEST01M: stock DSI clock applied before SC3051 initialization")
