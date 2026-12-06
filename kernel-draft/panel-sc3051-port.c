// SPDX-License-Identifier: GPL-2.0-only
/* Mainline 7.2.9 DRM integration. No enabled DT node in the current board.
 * Requires explicit board-reviewed rail providers, reset and DSI mode.
 */
#include <linux/delay.h>
#include <linux/err.h>
#include <linux/gpio/consumer.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <drm/drm_connector.h>
#include <drm/drm_mipi_dsi.h>
#include <drm/drm_modes.h>
#include <drm/drm_panel.h>

extern const struct drm_display_mode sc3051_draft_mode;
int sc3051_draft_init(struct mipi_dsi_device *dsi);
int sc3051_draft_shutdown(struct mipi_dsi_device *dsi);

struct prugo_panel {
    struct drm_panel panel;
    struct mipi_dsi_device *dsi;
    struct regulator *rails[3];
    struct gpio_desc *reset;
    unsigned int enabled_rails;
};

static void prugo_power_off(struct prugo_panel *p)
{
    gpiod_set_value_cansleep(p->reset, 1);
    while (p->enabled_rails) {
        int ret = regulator_disable(p->rails[--p->enabled_rails]);
        if (ret)
            dev_err(&p->dsi->dev, "rail disable failed: %d\n", ret);
    }
}

static int prugo_prepare(struct drm_panel *panel)
{
    struct prugo_panel *p = container_of(panel, struct prugo_panel, panel);
    int ret;
    unsigned int i;

    for (i = 0; i < ARRAY_SIZE(p->rails); i++) {
        ret = regulator_enable(p->rails[i]);
        if (ret)
            goto fail;
        p->enabled_rails++;
    }
    msleep(30);
    msleep(10);
    /* Logical active-low reset: physical high/low/high. */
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
    return 0;
fail:
    prugo_power_off(p);
    return ret;
}

static int prugo_unprepare(struct drm_panel *panel)
{
    struct prugo_panel *p = container_of(panel, struct prugo_panel, panel);
    int ret = sc3051_draft_shutdown(p->dsi);
    prugo_power_off(p);
    return ret;
}

static int prugo_get_modes(struct drm_panel *panel, struct drm_connector *connector)
{
    struct drm_display_mode *mode = drm_mode_duplicate(connector->dev, &sc3051_draft_mode);
    if (!mode)
        return -ENOMEM;
    mode->type = DRM_MODE_TYPE_DRIVER | DRM_MODE_TYPE_PREFERRED;
    drm_mode_set_name(mode);
    drm_mode_probed_add(connector, mode);
    connector->display_info.width_mm = mode->width_mm;
    connector->display_info.height_mm = mode->height_mm;
    return 1;
}
static const struct drm_panel_funcs prugo_panel_funcs = {
    .prepare = prugo_prepare,
    .unprepare = prugo_unprepare,
    .get_modes = prugo_get_modes,
};

static int prugo_probe(struct mipi_dsi_device *dsi)
{
    struct device *dev = &dsi->dev;
    static const char * const names[] = {"switch", "iovcc", "avdd"};
    static const int expected_uv[] = {3000000, 1800000, 2800000};
    struct prugo_panel *p;
    u32 format, video;
    int i, ret;

    /* Do not select a DSI format based on an unresolved stock enum. */
    if (!of_property_read_bool(dev->of_node, "prugo,board-reviewed") ||
        of_property_read_u32(dev->of_node, "prugo,dsi-pixel-bits", &format) ||
        of_property_read_u32(dev->of_node, "prugo,dsi-video-mode", &video))
        return -EINVAL;
    if (format != 16 && format != 24)
        return -EINVAL;
    if (video > 2)
        return -EINVAL;

    p = devm_drm_panel_alloc(dev, struct prugo_panel, panel, &prugo_panel_funcs,
                             DRM_MODE_CONNECTOR_DSI);
    if (IS_ERR(p))
        return PTR_ERR(p);
    p->dsi = dsi;
    for (i = 0; i < ARRAY_SIZE(names); i++) {
        p->rails[i] = devm_regulator_get_optional(dev, names[i]);
        if (IS_ERR(p->rails[i]))
            return dev_err_probe(dev, PTR_ERR(p->rails[i]), "missing rail %s\n", names[i]);
    }
    /* Read the actual configured voltages before touching reset or
     * requesting any rail enable. Never program a voltage here.
     * A switch provider that cannot report its upstream voltage is
     * deliberately rejected until its mapping is established.
     */
    for (i = 0; i < ARRAY_SIZE(names); i++) {
        ret = regulator_get_voltage(p->rails[i]);
        if (ret < 0)
            return dev_err_probe(dev, ret, "cannot verify rail %s\n", names[i]);
        if (ret != expected_uv[i])
            return dev_err_probe(dev, -EINVAL,
                                 "rail %s reports %d uV; expected %d uV\n",
                                 names[i], ret, expected_uv[i]);
    }
    p->reset = devm_gpiod_get(dev, "reset", GPIOD_ASIS);
    if (IS_ERR(p->reset))
        return dev_err_probe(dev, PTR_ERR(p->reset), "missing reset\n");
    if (!gpiod_is_active_low(p->reset))
        return -EINVAL;
    ret = gpiod_direction_output(p->reset, 1);
    if (ret)
        return ret;
    dsi->lanes = 4;
    dsi->format = format == 24 ? MIPI_DSI_FMT_RGB888 : MIPI_DSI_FMT_RGB565;
    dsi->mode_flags = MIPI_DSI_MODE_VIDEO | MIPI_DSI_MODE_LPM;
    if (video == 1)
        dsi->mode_flags |= MIPI_DSI_MODE_VIDEO_SYNC_PULSE;
    else if (video == 2)
        dsi->mode_flags |= MIPI_DSI_MODE_VIDEO_BURST;
    p->panel.prepare_prev_first = true;
    ret = drm_panel_of_backlight(&p->panel);
    if (ret)
        return ret;
    mipi_dsi_set_drvdata(dsi, p);
    drm_panel_add(&p->panel);
    ret = mipi_dsi_attach(dsi);
    if (ret)
        drm_panel_remove(&p->panel);
    return ret;
}
static void prugo_remove(struct mipi_dsi_device *dsi)
{
    struct prugo_panel *p = mipi_dsi_get_drvdata(dsi);
    if (p->enabled_rails)
        prugo_unprepare(&p->panel);
    mipi_dsi_detach(dsi);
    drm_panel_remove(&p->panel);
}
static const struct of_device_id prugo_of_match[] = {
    { .compatible = "prugo,gaminja-sc3051-experimental" },
    {}
};
MODULE_DEVICE_TABLE(of, prugo_of_match);
static struct mipi_dsi_driver prugo_driver = {
    .probe = prugo_probe,
    .remove = prugo_remove,
    .driver = {
        .name = "prugo-sc3051",
        .of_match_table = prugo_of_match,
    },
};
module_mipi_dsi_driver(prugo_driver);
MODULE_LICENSE("GPL");
