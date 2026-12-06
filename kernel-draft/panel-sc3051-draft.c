// SPDX-License-Identifier: GPL-2.0-only
/* Compile-only SC3051 building blocks. No probe, DT match, power or registration. */
#include <linux/delay.h>
#include <linux/errno.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <drm/drm_mipi_dsi.h>
#include <drm/drm_modes.h>

struct sc3051_step {
    u16 delay_ms;
    u8 len;
    u8 data[2];
};
#include "sc3051-sequence.h"

int sc3051_draft_init(struct mipi_dsi_device *dsi);
int sc3051_draft_shutdown(struct mipi_dsi_device *dsi);

/* BSP hbp/vbp include sync pulses. See docs/sc3051-analysis.md. */
const struct drm_display_mode sc3051_draft_mode = {
    .clock = 21000,
    .hdisplay = 640,
    .hsync_start = 661,
    .hsync_end = 665,
    .htotal = 689,
    .vdisplay = 480,
    .vsync_start = 496,
    .vsync_end = 500,
    .vtotal = 514,
    .width_mm = 70,
    .height_mm = 53,
};

/* Deliberately not called until board power, reset and DSI flags are verified. */
int sc3051_draft_init(struct mipi_dsi_device *dsi)
{
    size_t i;
    for (i = 0; i < ARRAY_SIZE(sc3051_init_steps); ++i) {
        const struct sc3051_step *s = &sc3051_init_steps[i];
        ssize_t ret;
        if (s->delay_ms) {
            msleep(s->delay_ms);
            continue;
        }
        if (!s->len || s->len > sizeof(s->data))
            return -EINVAL;
        ret = mipi_dsi_dcs_write_buffer(dsi, s->data, s->len);
        if (ret < 0 || ret != s->len) {
            dev_err(&dsi->dev, "SC3051 init step %zu command 0x%02x failed: %zd (expected %u)\n",
                    i, s->data[0], ret, s->len);
            return ret < 0 ? (int)ret : -EIO;
        }
    }
    return 0;
}

int sc3051_draft_shutdown(struct mipi_dsi_device *dsi)
{
    int ret;
    ret = mipi_dsi_dcs_set_display_off(dsi);
    if (ret < 0)
        return ret;
    msleep(80);
    ret = mipi_dsi_dcs_enter_sleep_mode(dsi);
    if (ret < 0)
        return ret;
    msleep(5);
    return 0;
}

MODULE_LICENSE("GPL");
