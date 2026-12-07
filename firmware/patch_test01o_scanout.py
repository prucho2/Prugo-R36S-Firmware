#!/usr/bin/env python3
"""Configure factory scanout before first video transmission, not after boot.

Derived from the twice owner-confirmed TEST01I live register sequence.
Retain TEST01I PLL fix, panel DCS, and TEST01L TF2. Unlike TEST01J,
keep TCON0 stopped while the final DSI configuration is established and
start TCON0 and DSI video together in the encoder enable path.
"""
import sys
from pathlib import Path
root = Path(sys.argv[1]) / "drivers/gpu/drm/sun4i"

def patch(name, pairs):
    p = root / name
    s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (name, old)
        s = s.replace(old, new)
    p.write_text(s)

patch("sun4i_tcon_dclk.c", [
    ("#include <linux/clk-provider.h>", "#include <linux/clk-provider.h>\n#include <linux/of.h>"),
    ("\tu8 div = parent_rate / rate;", """	u8 div = parent_rate / rate;

	if (of_machine_is_compatible("prugo,gaminja-sc3051-draft") &&
	    dclk->tcon->dclk_min_div == 4 && dclk->tcon->dclk_max_div == 4)
		div = 4;"""),
])

patch("sun4i_tcon.c", [
    ("\ttcon_div &= GENMASK(6, 0);\n\tblock_space =", """	tcon_div &= GENMASK(6, 0);
	if (of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental")) {
		tcon_div = 4;
		regmap_update_bits(tcon->regs, SUN4I_TCON0_DCLK_REG,
				   GENMASK(6, 0), 4);
	}
	if (!tcon_div)
		tcon_div = SUN6I_DSI_TCON_DIV;
	block_space ="""),
    ("""	clk = tcon->dclk;
		break;""", """	clk = tcon->dclk;
		break;"""), # retain generic channel selection
    ("""	sun4i_tcon_channel_set_status(tcon, channel, enabled);
}""", """	/* The Gaminja encoder owns the TCON0 start edge. Keep the
	 * channel stopped until its DSI clock and timings are ready.
	 * Still hold the normal clock references for the active CRTC. */
	if (enabled && encoder->encoder_type == DRM_MODE_ENCODER_DSI &&
	    of_machine_is_compatible("prugo,gaminja-sc3051-draft")) {
		regmap_update_bits(tcon->regs, SUN4I_TCON0_CTL_REG,
				   SUN4I_TCON0_CTL_TCON_ENABLE, 0);
		clk_prepare_enable(tcon->dclk);
		clk_rate_exclusive_get(tcon->dclk);
		return;
	}
	sun4i_tcon_channel_set_status(tcon, channel, enabled);
}"""),
])

patch("sun6i_mipi_dsi.c", [
    ("#include <linux/interrupt.h>", "#include <linux/interrupt.h>\n#include <linux/io.h>"),
    ("static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)", """/* Factory register values from the actual Gaminja boot handoff.
 * The sequence follows the successful live transition, but no malformed
 * initial HSD stream is started. CRTC clocks are already held. */
static void prugo_start_factory_scanout(struct sun6i_dsi *dsi,
				       struct drm_encoder *encoder)
{
	struct sun4i_crtc *scrtc = drm_crtc_to_sun4i_crtc(encoder->crtc);
	struct regmap *tcon = scrtc->tcon->regs;
	void __iomem *ccu_dsi;

	regmap_write(dsi->regs, PRUGO_DSI_GINT0_REG, 0xffff0000);
	regmap_write(dsi->regs, SUN6I_DSI_BASIC_CTL0_REG, 0x00030000);
	regmap_write(tcon, SUN4I_TCON0_CTL_REG, 0x01000000);
	ccu_dsi = ioremap(0x01c20168, 4);
	if (!ccu_dsi) {
		dev_err(dsi->dev, "SC3051 cannot map stock DSI clock\\n");
		return;
	}
	writel(0x85008000, ccu_dsi);
	readl(ccu_dsi);
	iounmap(ccu_dsi);
	regmap_write(tcon, SUN4I_TCON0_DCLK_REG, 0xf0000004);
	regmap_write(tcon, SUN4I_TCON0_CPU_TRI0_REG, 0x0161027f);
	regmap_write(tcon, SUN4I_TCON0_CPU_TRI2_REG, 0x0003000a);
	regmap_write(tcon, SUN4I_TCON_SAFE_PERIOD_REG, 0x013b0003);
	regmap_write(dsi->regs, SUN6I_DSI_BASIC_CTL1_REG, 0x00000085);
	regmap_write(tcon, SUN4I_TCON0_CTL_REG, 0x81000000);
	regmap_write(dsi->regs, SUN6I_DSI_INST_JUMP_SEL_REG, 0x63f07006);
	regmap_write(dsi->regs, SUN6I_DSI_BASIC_CTL0_REG, 0x00030001);
	dev_info(dsi->dev, "SC3051 factory scanout configured before first HSD\\n");
}

static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)"""),
    ("\tsun6i_dsi_start(dsi, DSI_START_HSD);\n\tif (dsi->prugo_vblank_irq > 0) {", """	if (dsi->prugo_vblank_irq > 0)
		prugo_start_factory_scanout(dsi, encoder);
	else
		sun6i_dsi_start(dsi, DSI_START_HSD);
	if (dsi->prugo_vblank_irq > 0) {"""),
])
print("TEST01O: factory TCON/DSI start sequence before first video transmission")
