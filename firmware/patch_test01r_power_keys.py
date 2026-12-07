#!/usr/bin/env python3
"""TEST01R: stock LRADC volume keys, AXP223 input and battery telemetry.
Keep TEST01Q display and original PMIC voltage/charging configuration.
Factory FEX: key_used=1, key_cnt=2, 190mV/114, 390mV/115;
pmu_irq_id=0, A33 NMI is R_INTC SPI32; live AXP223 ID=06.
The new battery interface is observation-only. ADC measurement bits
are enabled without changing the existing sampling rate or other channels.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "arch/arm/boot/dts/allwinner/sun8i-a33-prugo-gaminja-test01.dts"
s = p.read_text()
old = '        prugo,preserve-stock-rails;'
assert s.count(old) == 1
s = s.replace(old, old + '''
        interrupt-parent = <&r_intc>;
        interrupts = <GIC_SPI 32 IRQ_TYPE_LEVEL_LOW>;''')
s += '''
/* Original Gaminja key_para, not a GA36 keymap. */
&lradc {
    status = "okay";
    vref-supply = <&reg_dcdc1>;
    button-190 {
        label = "Volume Down";
        linux,code = <114>;
        channel = <0>;
        voltage = <190000>;
    };
    button-390 {
        label = "Volume Up";
        linux,code = <115>;
        channel = <0>;
        voltage = <390000>;
    };
};
/* No monitored-battery profile, charging voltage/current or cutoff changes. */
&battery_power_supply { status = "okay"; };
'''
p.write_text(s)

def replace_once(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

p = "drivers/power/supply/axp20x_battery.c"
# Do not permit generic applications to set PMIC charging properties on this board.
replace_once(p, '''static int axp20x_battery_prop_writeable(struct power_supply *psy,
					 enum power_supply_property psp)
{
''', '''static int axp20x_battery_prop_writeable(struct power_supply *psy,
					 enum power_supply_property psp)
{
	struct axp20x_batt_ps *batt = power_supply_get_drvdata(psy);

	if (device_property_read_bool(batt->dev->parent,
				      "prugo,preserve-stock-rails"))
		return 0;
''')
replace_once(p, '''	if (!power_supply_get_battery_info(axp20x_batt->batt, &info)) {''', '''	if (!device_property_read_bool(dev->parent, "prugo,preserve-stock-rails") &&
	    !power_supply_get_battery_info(axp20x_batt->batt, &info)) {''')

p = "drivers/iio/adc/axp20x_adc.c"
replace_once(p, '''	regmap_write(info->regmap, info->data->adc_en1,
		     info->data->adc_en1_mask);''', '''	if (device_property_read_bool(pdev->dev.parent, "prugo,preserve-stock-rails"))
		regmap_set_bits(info->regmap, info->data->adc_en1,
				info->data->adc_en1_mask);
	else
		regmap_write(info->regmap, info->data->adc_en1,
			     info->data->adc_en1_mask);''')
replace_once(p, '''	if (info->data->adc_rate)
		info->data->adc_rate(info, 100);''', '''	if (info->data->adc_rate &&
	    !device_property_read_bool(pdev->dev.parent, "prugo,preserve-stock-rails"))
		info->data->adc_rate(info, 100);''')
# Do not disable original ADC channels on probe failure or removal.
replace_once(p, '''fail_map:
	regmap_write(info->regmap, info->data->adc_en1, 0);''', '''fail_map:
	if (device_property_read_bool(pdev->dev.parent, "prugo,preserve-stock-rails"))
		return ret;
	regmap_write(info->regmap, info->data->adc_en1, 0);''')
replace_once(p, '''	iio_map_array_unregister(indio_dev);

	regmap_write(info->regmap, info->data->adc_en1, 0);''', '''	iio_map_array_unregister(indio_dev);

	if (device_property_read_bool(pdev->dev.parent, "prugo,preserve-stock-rails"))
		return;
	regmap_write(info->regmap, info->data->adc_en1, 0);''')
print("TEST01R: factory LRADC mapping, AXP223 PEK and battery observation")
