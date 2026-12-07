#!/usr/bin/env python3
"""TEST01Q: preserve the original bootloader's already initialized panel.

This is an isolation test, not a claim of complete factory host-driver
reconstruction. The physical boot logo is correct, so test Linux takeover
without the redundant SC3051 reset/table and peripheral-on on the first
verified factory handoff. Keep the original full reset/table for subsequent
normal panel power cycles or unrecognized handoff. Never bypass rail checks.
Host TCON/DSI/DRM still configured by TEST01O; no delayed correction.
"""
import sys
from pathlib import Path
root = Path(sys.argv[1])
def patch(path, pairs):
    p = root / path
    s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old)
        s = s.replace(old, new)
    p.write_text(s)

# The TEST01H snapshot is captured pre-MMU, before Linux changes the clocks.
# Validate the exact known factory values by address, not guessed array offsets.
patch("arch/arm/kernel/prugo-handoff.c", [
    ("static int __init prugo_handoff_report(void)", """bool prugo_factory_panel_handoff_valid(void)
{
    static const struct { u32 addr, value; } required[] = {
        { 0x01c20040, 0x90c00026 },
        { 0x01c20168, 0x85008000 },
        { 0x01c0c040, 0x81000000 },
        { 0x01c0c044, 0xf0000004 },
        { 0x01ca0000, 0x01010001 },
        { 0x01ca0010, 0x00030001 },
        { 0x01ca0014, 0x00000085 },
        { 0x01ca0090, 0x1507803e },
    };
    unsigned int i, j;
    for (i = 0; i < ARRAY_SIZE(required); i++) {
        for (j = 0; j < ARRAY_SIZE(prugo_addresses); j++)
            if (prugo_addresses[j] == required[i].addr)
                break;
        if (j == ARRAY_SIZE(prugo_addresses) ||
            prugo_boot_snapshot[j] != required[i].value)
            return false;
    }
    return true;
}

static int __init prugo_handoff_report(void)"""),
    ("static const u32 prugo_addresses[] __initconst", "static const u32 prugo_addresses[]"),
])
patch("drivers/gpu/drm/panel/panel-sc3051-port.c", [
    ("    unsigned int enabled_rails;\n};", """    unsigned int enabled_rails;
    bool inherit_once;
    bool inherited;
};
extern bool prugo_factory_panel_handoff_valid(void);
bool prugo_sc3051_inherited(struct mipi_dsi_device *dsi);
bool prugo_sc3051_inherited(struct mipi_dsi_device *dsi)
{
    struct prugo_panel *p = mipi_dsi_get_drvdata(dsi);
    return p && p->inherited;
}"""),
    ("    gpiod_set_value_cansleep(p->reset, 1);\n    while (p->enabled_rails)", "    p->inherited = false;\n    p->inherit_once = false;\n    gpiod_set_value_cansleep(p->reset, 1);\n    while (p->enabled_rails)"),
    ("    msleep(30);\n    msleep(10);", """    if (p->inherit_once) {
        p->inherit_once = false;
        p->inherited = true;
        dev_info(&p->dsi->dev, "SC3051 retained initialized factory panel; no reset or DCS replay\\n");
        return 0;
    }
    msleep(30);
    msleep(10);"""),
    ("    ret = gpiod_direction_output(p->reset, 1);", """    p->inherit_once = prugo_factory_panel_handoff_valid();
    /* The factory bootloader leaves physical reset high (logical 0). */
    ret = gpiod_direction_output(p->reset, p->inherit_once ? 0 : 1);"""),
])
patch("drivers/gpu/drm/sun4i/sun6i_mipi_dsi.c", [
    ("static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)", """extern bool prugo_sc3051_inherited(struct mipi_dsi_device *dsi);
static void sun6i_dsi_encoder_enable(struct drm_encoder *encoder)"""),
    ("	if (dsi->prugo_vblank_irq > 0) {\n		err = sun6i_dsi_inst_wait_for_completion(dsi);", """	if (dsi->prugo_vblank_irq > 0 &&
	    !(of_device_is_compatible(device->dev.of_node,
				    "prugo,gaminja-sc3051-experimental") &&
	      prugo_sc3051_inherited(device))) {
		err = sun6i_dsi_inst_wait_for_completion(dsi);"""),
])
print("TEST01Q: preserve validated factory panel state on first Linux takeover")
