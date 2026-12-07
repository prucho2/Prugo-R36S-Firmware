#!/usr/bin/env python3
"""TEST01G: match exact stock SC3051 tail and DSI mode bits.
Evidence: extracted factory ARM Image SHA256
b5d8e64765fbf74d47295a8cb71cd58dfb32730d19e22360cca42b06ce921826.
LCD_panel_init c0247924 calls sunxi_lcd_dsi_clk_enable c0243108 at c02479cc
then dsi_turn_on_peripheral_command c0231510 at c02479d4.
The latter emits packet type 0x32, data bytes 0,0, ECC, starts LPDT.
Factory dsi_cfg c0232294 sets bit2 of BASIC_CTL1 and c02322a0 clears bit1.
Both are actual binary differences, not generic BSP assumptions.
"""
import sys
from pathlib import Path
p=Path(sys.argv[1])/'drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c'
s=p.read_text()
old='''		     SUN6I_DSI_BASIC_CTL1_VIDEO_FILL |
		     SUN6I_DSI_BASIC_CTL1_VIDEO_PRECISION |
		     SUN6I_DSI_BASIC_CTL1_VIDEO_MODE);'''
assert s.count(old)==1
s=s.replace(old,'''		     SUN6I_DSI_BASIC_CTL1_VIDEO_FILL |
		     (dsi->prugo_vblank_irq > 0 ? 0 :
		      SUN6I_DSI_BASIC_CTL1_VIDEO_PRECISION) |
		     SUN6I_DSI_BASIC_CTL1_VIDEO_MODE);''')
old='''	udelay(1000);

	sun6i_dsi_start(dsi, DSI_START_HSD);'''
assert s.count(old)==1
s=s.replace(old,'''	udelay(1000);

	/* SC3051 stock LCD_panel_init explicitly starts the HS clock,
	 * then sends the MIPI Turn On Peripheral short packet before
	 * enabling video. It is not DCS Display On (0x29).
	 */
	if (dsi->prugo_vblank_irq > 0) {
		err = sun6i_dsi_inst_wait_for_completion(dsi);
		if (!err) {
			regmap_write(dsi->regs, SUN6I_DSI_CMD_CTL_REG,
				     SUN6I_DSI_CMD_CTL_RX_OVERFLOW |
				     SUN6I_DSI_CMD_CTL_RX_FLAG |
				     SUN6I_DSI_CMD_CTL_TX_FLAG | 3);
			regmap_write(dsi->regs, SUN6I_DSI_CMD_TX_REG(0),
				     sun6i_dsi_build_sync_pkt(0x32, device->channel, 0, 0));
			sun6i_dsi_start(dsi, DSI_START_LPTX);
			err = sun6i_dsi_inst_wait_for_completion(dsi);
		}
		if (err)
			dev_err(dsi->dev, "SC3051 stock peripheral-on transfer failed: %d\\n", err);
		else
			dev_info(dsi->dev, "SC3051 stock peripheral-on packet completed\\n");
		/* Stock open-flow waits 10ms after LCD_panel_init. */
		msleep(10);
	}

	sun6i_dsi_start(dsi, DSI_START_HSD);''')
p.write_text(s)
print("SC3051 TEST01G exact stock peripheral-on and BASIC_CTL1 bit corrections applied")
