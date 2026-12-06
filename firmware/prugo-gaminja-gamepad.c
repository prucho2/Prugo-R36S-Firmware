// SPDX-License-Identifier: GPL-2.0-only
/* Gaminja unified PY32/GPIO gamepad. Stock transport, pins and key codes.
 * Neutral-centre scaling is an initial candidate, not factory calibration.
 * No ADC configuration writes or bus scanning. */
#include <linux/gpio/consumer.h>
#include <linux/i2c.h>
#include <linux/input.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/property.h>
#include <linux/slab.h>

#define NKEY 17
struct gaminja_pad {
	struct i2c_client *client;
	struct gpio_desc *keys[NKEY];
	u32 codes[NKEY];
	bool previous[NKEY], stable[NKEY];
	u16 centre[4];
	bool centred;
};

static void gaminja_poll(struct input_dev *input)
{
	static const u8 channels[] = {0, 2, 3, 1};
	static const unsigned int axes[] = {ABS_X, ABS_Y, ABS_RX, ABS_RY};
	struct gaminja_pad *pad = input_get_drvdata(input);
	u16 raw[4];
	int i, value, ret, delta;
	u8 b[2];

	for (i = 0; i < NKEY; i++) {
		value = gpiod_get_value_cansleep(pad->keys[i]);
		if (value < 0)
			continue;
		/* Two identical readings at 3 ms implement stock ~5 ms debounce. */
		if (!!value == pad->previous[i] && !!value != pad->stable[i]) {
			pad->stable[i] = !!value;
			input_report_key(input, pad->codes[i], value);
		}
		pad->previous[i] = !!value;
	}

	for (i = 0; i < 4; i++) {
		ret = i2c_smbus_read_i2c_block_data(pad->client, channels[i], 2, b);
		if (ret != 2)
			goto sync;
		raw[i] = ((u16)b[0] << 8) | b[1];
	}
	if (!pad->centred) {
		for (i = 0; i < 4; i++)
			if (raw[i] <= 64)
				goto sync;
		for (i = 0; i < 4; i++)
			pad->centre[i] = raw[i];
		pad->centred = true;
		dev_info(&pad->client->dev, "PY32 neutral %u %u %u %u\n",
			 raw[0], raw[1], raw[2], raw[3]);
	}
	for (i = 0; i < 4; i++) {
		delta = (int)raw[i] - (int)pad->centre[i];
		if (abs(delta) <= 64)
			delta = 0;
		else
			delta = clamp_t(s64, (s64)delta * 32767 / pad->centre[i],
					-32767, 32767);
		if (i < 2)
			delta = -delta; /* factory invert-absx, invert-absy */
		input_report_abs(input, axes[i], delta);
	}
sync:
	input_sync(input);
}

static int gaminja_probe(struct i2c_client *client)
{
	struct device *dev = &client->dev;
	struct gaminja_pad *pad;
	struct input_dev *input;
	int i, ret;

	if (client->addr != 0x2e ||
	    !i2c_check_functionality(client->adapter, I2C_FUNC_SMBUS_READ_I2C_BLOCK))
		return -ENODEV;
	pad = devm_kzalloc(dev, sizeof(*pad), GFP_KERNEL);
	if (!pad)
		return -ENOMEM;
	pad->client = client;
	ret = device_property_read_u32_array(dev, "linux,keycodes", pad->codes, NKEY);
	if (ret)
		return ret;
	input = devm_input_allocate_device(dev);
	if (!input)
		return -ENOMEM;
	input->name = "adc_gamepad";
	input->id.bustype = BUS_I2C;
	input->id.vendor = 307;
	input->id.product = 4488;
	input->id.version = 392;
	input_set_drvdata(input, pad);
	for (i = 0; i < NKEY; i++) {
		if (pad->codes[i] > KEY_MAX)
			return -EINVAL;
		pad->keys[i] = devm_gpiod_get_index(dev, "key", i, GPIOD_IN);
		if (IS_ERR(pad->keys[i]))
			return dev_err_probe(dev, PTR_ERR(pad->keys[i]), "key %d\n", i);
		input_set_capability(input, EV_KEY, pad->codes[i]);
	}
	input_set_abs_params(input, ABS_X, -32767, 32767, 32, 32);
	input_set_abs_params(input, ABS_Y, -32767, 32767, 32, 32);
	input_set_abs_params(input, ABS_RX, -32767, 32767, 32, 32);
	input_set_abs_params(input, ABS_RY, -32767, 32767, 32, 32);
	ret = input_setup_polling(input, gaminja_poll);
	if (ret)
		return ret;
	input_set_poll_interval(input, 3);
	return input_register_device(input);
}
static const struct of_device_id gaminja_of_match[] = {
	{ .compatible = "prugo,gaminja-py32-gamepad" },
	{}
};
MODULE_DEVICE_TABLE(of, gaminja_of_match);
static struct i2c_driver gaminja_driver = {
	.driver = {
		.name = "prugo-gaminja-gamepad",
		.of_match_table = gaminja_of_match,
	},
	.probe = gaminja_probe,
};
module_i2c_driver(gaminja_driver);
MODULE_LICENSE("GPL");
