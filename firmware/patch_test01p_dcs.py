#!/usr/bin/env python3
"""TEST01P: verify completion of every factory SC3051 short DCS transfer.

TEST01O gave one correct start, then failed after both reset and menu
shutdown. The bootloader logo is correct; the Linux console cursor already
has the bad picture. Static timing and PHY state match stock, and reapplying
scanout did not recover it. The v7.2.9 short-write path returns before
completion; the next transfer silently aborts on timeout. Make this error
observable and retry the entire factory initialization once after the same
stock reset sequence, not individual potentially stateful DCS commands.
No change to DCS values, supply voltages, display timings or backlight policy.
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
p = root / "drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c"
s = p.read_text()
old = """static int sun6i_dsi_dcs_write_short(struct sun6i_dsi *dsi,
				     const struct mipi_dsi_msg *msg)
{
	regmap_write"""
assert s.count(old) == 1
s = s.replace(old, old.replace("{\n\tregmap_write", "{\n\tint ret;\n\n\tregmap_write"))
old = """	sun6i_dsi_start(dsi, DSI_START_LPTX);

	return msg->tx_len;
}"""
new = """	sun6i_dsi_start(dsi, DSI_START_LPTX);

	if (dsi->prugo_vblank_irq > 0) {
		ret = sun6i_dsi_inst_wait_for_completion(dsi);
		if (ret < 0) {
			sun6i_dsi_inst_abort(dsi);
			dev_err(dsi->dev, "SC3051 short DCS 0x%02x incomplete: %d\\n",
				((const u8 *)msg->tx_buf)[0], ret);
			return ret;
		}
	}

	return msg->tx_len;
}"""
assert s.count(old) == 1
s = s.replace(old, new)
old = """	ret = sun6i_dsi_inst_wait_for_completion(dsi);
	if (ret < 0)
		sun6i_dsi_inst_abort(dsi);

	regmap_write(dsi->regs, SUN6I_DSI_CMD_CTL_REG,"""
new = """	ret = sun6i_dsi_inst_wait_for_completion(dsi);
	if (ret < 0) {
		sun6i_dsi_inst_abort(dsi);
		if (dsi->prugo_vblank_irq > 0) {
			dev_err(dsi->dev, "SC3051 previous DSI instruction incomplete: %d\\n", ret);
			return ret;
		}
	}

	regmap_write(dsi->regs, SUN6I_DSI_CMD_CTL_REG,"""
assert s.count(old) == 1
p.write_text(s.replace(old, new))

p = root / "drivers/gpu/drm/panel/panel-sc3051-port.c"
s = p.read_text()
old = """    unsigned int i;

    for (i = 0; i < ARRAY_SIZE(p->rails); i++)"""
new = """    unsigned int i, attempt;

    for (i = 0; i < ARRAY_SIZE(p->rails); i++)"""
assert s.count(old) == 1
s = s.replace(old, new)
old = """    /* Logical active-low reset: physical high/low/high. */
    gpiod_set_value_cansleep(p->reset, 0);
    msleep(50);
    gpiod_set_value_cansleep(p->reset, 1);
    msleep(10);
    gpiod_set_value_cansleep(p->reset, 0);
    msleep(200);
    ret = sc3051_draft_init(p->dsi);
    if (ret)
        goto fail;
    msleep(200);
    dev_info(&p->dsi->dev, "SC3051 factory DCS initialization completed\\n");"""
new = """    /* Repeat the complete original reset/table only if a transfer
     * reports an error. No delayed repair once video is running. */
    for (attempt = 1; attempt <= 2; attempt++) {
        gpiod_set_value_cansleep(p->reset, 0);
        msleep(50);
        gpiod_set_value_cansleep(p->reset, 1);
        msleep(10);
        gpiod_set_value_cansleep(p->reset, 0);
        msleep(200);
        ret = sc3051_draft_init(p->dsi);
        if (!ret)
            break;
        dev_err(&p->dsi->dev, "SC3051 factory DCS attempt %u failed: %d\\n",
                attempt, ret);
    }
    if (ret)
        goto fail;
    msleep(200);
    dev_info(&p->dsi->dev, "SC3051 factory DCS initialization completed (attempt %u, synchronous host completion)\\n",
             attempt);"""
assert s.count(old) == 1
p.write_text(s.replace(old, new))
print("TEST01P: synchronous short DCS transfers and bounded factory reset retry")
