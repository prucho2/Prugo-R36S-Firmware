// SPDX-License-Identifier: GPL-2.0-only
/*
 * PY32 ADC transport reconstructed from the Gaminja vendor kernel.
 * Compile-only: intentionally has no probe, driver registration, or DT match.
 * Never auto-detect I2C addresses or send configuration writes.
 */
#include <linux/i2c.h>
#include <linux/errno.h>
#include <linux/module.h>
#include <linux/types.h>

#define PRUGO_PY32_ADDRESS 0x2e
#define PRUGO_PY32_CHANNELS 4

int prugo_py32_read_channel(struct i2c_client *client, unsigned int channel,
                          u16 *sample);
int prugo_py32_read_axes(struct i2c_client *client, u16 samples[4]);

int prugo_py32_read_channel(struct i2c_client *client, unsigned int channel,
                          u16 *sample)
{
    u8 bytes[2];
    int ret;

    if (!client || !sample || channel >= PRUGO_PY32_CHANNELS ||
        client->addr != PRUGO_PY32_ADDRESS)
        return -EINVAL;
    if (!i2c_check_functionality(client->adapter, I2C_FUNC_SMBUS_READ_I2C_BLOCK))
        return -EOPNOTSUPP;

    ret = i2c_smbus_read_i2c_block_data(client, channel, sizeof(bytes), bytes);
    if (ret < 0)
        return ret;
    if (ret != sizeof(bytes))
        return -EIO;
    *sample = ((u16)bytes[0] << 8) | bytes[1];
    return 0;
}

/* Preserve stock FEX channel order; do not assign axis names or scales yet. */
int prugo_py32_read_axes(struct i2c_client *client, u16 samples[4])
{
    static const u8 mapping[4] = { 0, 2, 3, 1 };
    u16 pending[4];
    int i, ret;

    if (!samples)
        return -EINVAL;
    for (i = 0; i < ARRAY_SIZE(mapping); i++) {
        ret = prugo_py32_read_channel(client, mapping[i], &pending[i]);
        if (ret)
            return ret;
    }
    for (i = 0; i < ARRAY_SIZE(mapping); i++)
        samples[i] = pending[i];
    return 0;
}

MODULE_LICENSE("GPL");
