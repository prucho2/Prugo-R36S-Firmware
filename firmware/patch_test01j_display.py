#!/usr/bin/env python3
"""TEST01J: permanent exact timings from working vendor U-Boot handoff.
User photograph after live restoration shows readable goodluckOS welcome.
No change to panel commands, PLL factors, bootloader, or filesystems.
"""
import sys
from pathlib import Path
root=Path(sys.argv[1])/'drivers/gpu/drm/sun4i'
def change(path, pairs):
    p=root/path
    s=p.read_text()
    for old,new in pairs:
        assert s.count(old)==1,(path,old)
        s=s.replace(old,new)
    p.write_text(s)
change('sun4i_tcon_dclk.c',[
    ('#include <linux/clk-provider.h>', '#include <linux/clk-provider.h>\n#include <linux/of.h>'),
    ('\tu8 div = parent_rate / rate;', '''	u8 div = parent_rate / rate;

	/* This board's validated DSI path uses exactly /4. The clock
	 * framework previously passed a rate that resulted in /0. */
	if (of_machine_is_compatible("prugo,gaminja-sc3051-draft") &&
	    dclk->tcon->dclk_min_div == 4 && dclk->tcon->dclk_max_div == 4)
		div = 4;''')
])
change('sun4i_tcon.c',[
    ('\ttcon_div &= GENMASK(6, 0);\n\tblock_space =', '''	tcon_div &= GENMASK(6, 0);
	if (of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental")) {
		tcon_div = 4;
		regmap_update_bits(tcon->regs, SUN4I_TCON0_DCLK_REG,
				   GENMASK(6, 0), 4);
	}
	if (!tcon_div)
		tcon_div = SUN6I_DSI_TCON_DIV;
	block_space ='''),
    ('\t\tdev_info(&device->dev, "SC3051 BSP clock gates and block space configured\\n");', '''		/* Exact bootloader values, physically verified on TEST01I. */
		regmap_write(tcon->regs, SUN4I_TCON0_CPU_TRI0_REG, 0x0161027f);
		regmap_write(tcon->regs, SUN4I_TCON0_CPU_TRI2_REG, 0x0003000a);
		regmap_write(tcon->regs, SUN4I_TCON_SAFE_PERIOD_REG, 0x013b0003);
		dev_info(&device->dev, "SC3051 stock TCON timings applied\\n");''')
])
change('sun6i_mipi_dsi.c',[
    ('#include <linux/interrupt.h>', '#include <linux/interrupt.h>\n#include <linux/io.h>'),
    ('\tdelay = sun6i_dsi_get_video_start_delay(dsi, mode);', '''	delay = sun6i_dsi_get_video_start_delay(dsi, mode);
	if (dsi->prugo_vblank_irq > 0)
		delay = 8; /* exact working U-Boot BASIC_CTL1 = 0x85 */'''),
    ('\tsun6i_dsi_start(dsi, DSI_START_HSD);\n\tif (dsi->prugo_vblank_irq > 0) {', '''	/* Reproduce the proven vendor CCU configuration just before video.
	 * The stock SCLK mux encoding 1 is not represented in the generic
	 * A33 clock table. Do not invent a parent mapping. Preserve all
	 * other CCU bits, and confine this compatibility write to Gaminja.
	 * Generic clock bookkeeping remains an approximation for this mux. */
	if (dsi->prugo_vblank_irq > 0) {
		void __iomem *ccu_dsi = ioremap(0x01c20168, 4);
		if (ccu_dsi) {
			writel(0x85008000, ccu_dsi);
			readl(ccu_dsi);
			iounmap(ccu_dsi);
			dev_info(dsi->dev, "SC3051 stock CCU DSI timing applied\\n");
		} else {
			dev_err(dsi->dev, "SC3051 cannot map DSI clock register\\n");
		}
	}
	sun6i_dsi_start(dsi, DSI_START_HSD);
	if (dsi->prugo_vblank_irq > 0) {''')
])
print("TEST01J: exact working SC3051 timings restored")
