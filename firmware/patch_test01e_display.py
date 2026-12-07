#!/usr/bin/env python3
"""TEST01E: use real DSI VIDEO_VBLK events as in Allwinner sun8iw5 BSP.
TEST01D physical readback: DSI line counter 193,474,189; GINT0=0x0f170004
(VIDEO_VBLK enabled and pending), TCON IRQ count zero. Route real DSI
frame interrupts into existing DRM page-flip completion; no synthetic vblank.
"""
import sys
from pathlib import Path
root=Path(sys.argv[1])/'drivers/gpu/drm/sun4i'
def patch(file, changes):
    p=root/file
    s=p.read_text()
    for old,new in changes:
        assert s.count(old)==1,(file,old)
        s=s.replace(old,new)
    p.write_text(s)
patch('sun4i_tcon.h', [
    ('void sun4i_tcon_enable_vblank(struct sun4i_tcon *tcon, bool enable);',
     'void sun4i_tcon_enable_vblank(struct sun4i_tcon *tcon, bool enable);\nvoid sun4i_tcon_dsi_vblank(struct drm_crtc *crtc);'),
])
patch('sun4i_tcon.c', [
    ('\tif (enable)\n\t\tval = mask;\n\n\tregmap_update_bits(tcon->regs, SUN4I_TCON_GINT0_REG, mask, val);',
     '\t/* The A33 Gaminja video path uses DSI VIDEO_VBLK, as in BSP. */\n\tif (enable && !of_machine_is_compatible("prugo,gaminja-sc3051-draft"))\n\t\tval = mask;\n\n\tregmap_update_bits(tcon->regs, SUN4I_TCON_GINT0_REG, mask, val);'),
    ('static irqreturn_t sun4i_tcon_handler(int irq, void *private)',
     '''/* Complete real DSI frame events through the same DRM path as TCON. */
void sun4i_tcon_dsi_vblank(struct drm_crtc *crtc)
{
	struct sun4i_crtc *scrtc = drm_crtc_to_sun4i_crtc(crtc);
	struct sunxi_engine *engine = scrtc->engine;

	drm_crtc_handle_vblank(crtc);
	sun4i_tcon_finish_page_flip(crtc->dev, scrtc);
	if (engine->ops->vblank_quirk)
		engine->ops->vblank_quirk(engine);
}
EXPORT_SYMBOL_GPL(sun4i_tcon_dsi_vblank);

static irqreturn_t sun4i_tcon_handler(int irq, void *private)'''),
])
patch('sun6i_mipi_dsi.h',[
    ('\tstruct drm_panel\t*panel;', '\tstruct drm_panel\t*panel;\n\tint\t\t\tprugo_vblank_irq;'),
])
patch('sun6i_mipi_dsi.c', [
    ('#include <linux/clk.h>', '#include <linux/clk.h>\n#include <linux/interrupt.h>\n#include <linux/of.h>'),
    ('#define SUN6I_DSI_BASIC_CTL_REG\t\t0x00c',
     '''/* sun8iw5 BSP: low half enables, high half W1C pending flags. */
#define PRUGO_DSI_GINT0_REG		0x004
#define PRUGO_DSI_VIDEO_VBLK_EN		BIT(2)
#define PRUGO_DSI_VIDEO_VBLK_FLAG	BIT(18)

#define SUN6I_DSI_BASIC_CTL_REG		0x00c'''),
    ('static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)',
     '''static irqreturn_t prugo_dsi_vblank_irq(int irq, void *data)
{
	struct sun6i_dsi *dsi = data;
	struct drm_crtc *crtc;
	unsigned int status;

	if (regmap_read(dsi->regs, PRUGO_DSI_GINT0_REG, &status))
		return IRQ_NONE;
	if (!(status & PRUGO_DSI_VIDEO_VBLK_EN) ||
	    !(status & PRUGO_DSI_VIDEO_VBLK_FLAG))
		return IRQ_NONE;

	regmap_write(dsi->regs, PRUGO_DSI_GINT0_REG,
		     (status & 0xffff) | PRUGO_DSI_VIDEO_VBLK_FLAG);
	crtc = READ_ONCE(dsi->encoder.crtc);
	if (crtc)
		sun4i_tcon_dsi_vblank(crtc);
	return IRQ_HANDLED;
}

static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)'''),
    ('\tsun6i_dsi_start(dsi, DSI_START_HSD);\n}\n\nstatic void sun6i_dsi_encoder_disable',
     '''	sun6i_dsi_start(dsi, DSI_START_HSD);
	if (dsi->prugo_vblank_irq > 0) {
		regmap_write(dsi->regs, PRUGO_DSI_GINT0_REG,
			     GENMASK(31, 16) | PRUGO_DSI_VIDEO_VBLK_EN);
		enable_irq(dsi->prugo_vblank_irq);
		dev_info(dsi->dev, "SC3051 BSP DSI VIDEO_VBLK IRQ %d enabled\\n",
			 dsi->prugo_vblank_irq);
	}
}

static void sun6i_dsi_encoder_disable'''),
    ('\tDRM_DEBUG_DRIVER("Disabling DSI output\\n");',
     '''	DRM_DEBUG_DRIVER("Disabling DSI output\\n");

	if (dsi->prugo_vblank_irq > 0) {
		disable_irq(dsi->prugo_vblank_irq);
		regmap_write(dsi->regs, PRUGO_DSI_GINT0_REG, GENMASK(31, 16));
	}'''),
    ('\tret = mipi_dsi_host_register(&dsi->host);',
     '''	if (of_machine_is_compatible("prugo,gaminja-sc3051-draft")) {
		dsi->prugo_vblank_irq = platform_get_irq(pdev, 0);
		if (dsi->prugo_vblank_irq < 0) {
			ret = dsi->prugo_vblank_irq;
			goto err_unprotect_clk;
		}
		ret = devm_request_irq(dev, dsi->prugo_vblank_irq,
				       prugo_dsi_vblank_irq, IRQF_NO_AUTOEN,
				       "prugo-dsi-vblank", dsi);
		if (ret)
			goto err_unprotect_clk;
	}

	ret = mipi_dsi_host_register(&dsi->host);'''),
])
# Record whether the actual extracted panel DCS sequence completed.
p=Path(sys.argv[1])/'drivers/gpu/drm/panel/panel-sc3051-port.c'
s=p.read_text()
old='    msleep(200);\n    return 0;\nfail:'
assert s.count(old)==1
p.write_text(s.replace(old,'    msleep(200);\n    dev_info(&p->dsi->dev, "SC3051 factory DCS initialization completed\\n");\n    return 0;\nfail:'))
print("SC3051 TEST01E BSP VIDEO_VBLK routing applied")
