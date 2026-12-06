#!/usr/bin/env python3
"""Configure the first full Gaminja system kernel from pinned Linux.
Board values come from factory FEX, stock driver and live Diagnostic 03.
Unverified charger/IRQ functions remain off. No disk access.
"""
import json
import subprocess
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[1]
linux = Path(sys.argv[1]).resolve()
dst = linux/'arch/arm/boot/dts/allwinner/sun8i-a33-prugo-gaminja-test01.dts'
subprocess.run([sys.executable,str(base/'bringup/service/make_dts.py'),str(base/'kernel-draft/sun8i-a33-prugo-gaminja-draft.dts'),str(dst)],check=True)
s=dst.read_text()
s=s.replace('Prugo Gaminja service','Prugo Gaminja TEST01')
# GPIO key codes/pins remain exactly as in factory FEX; polarity inferred from data=0.
# Unified input device uses same pin list and PY32 at stock-bound 0-002e.
s += '''
/ {
    speaker_amp: audio-amplifier {
        compatible = "simple-audio-amplifier";
        enable-gpios = <&pio 7 9 GPIO_ACTIVE_HIGH>;
        sound-name-prefix = "Speaker Amp";
    };
};
&r_rsb_pins { bias-pull-up; };
&r_rsb {
    status = "okay";
    axp22x: pmic@3a3 {
        compatible = "x-powers,axp223";
        reg = <0x3a3>;
        prugo,preserve-stock-rails;
        eldoin-supply = <&reg_dcdc1>;
    };
};
#include "axp223.dtsi"
&reg_dcdc1 { regulator-always-on; };
&reg_dc1sw { regulator-always-on; };
&reg_eldo2 { regulator-always-on; };
&reg_dldo3 { regulator-always-on; };
/* No voltage constraints, CPU DVFS, charger, VBUS or unverified PMIC IRQ. */
&dsi {
    status = "okay";
    vcc-dsi-supply = <&reg_dcdc1>;
    panel@0 {
        status = "okay";
        prugo,board-reviewed;
        switch-supply = <&reg_dc1sw>;
        iovcc-supply = <&reg_eldo2>;
        avdd-supply = <&reg_dldo3>;
        backlight = <&panel_backlight>;
    };
};
&dphy {
    status = "okay";
    vcc-supply = <&reg_dcdc1>;
};
&de { status = "okay"; };
&tcon0 { status = "okay"; };
&pwm { status = "okay"; };
&panel_backlight {
    status = "okay";
    power-supply = <&reg_dc1sw>;
};
&codec { status = "okay"; };
&dai { status = "okay"; };
&codec_analog { status = "okay"; };
&sound {
    status = "okay";
    simple-audio-card,name = "PrugoAudio";
    simple-audio-card,aux-devs = <&codec_analog>, <&speaker_amp>;
    simple-audio-card,widgets = "Speaker", "Speaker", "Headphone", "Headphone Jack";
    simple-audio-card,pin-switches = "Speaker";
    simple-audio-card,routing =
        "Left DAC", "DACL", "Right DAC", "DACR",
        "Speaker Amp INL", "HP", "Speaker Amp INR", "HP",
        "Speaker", "Speaker Amp OUTL", "Speaker", "Speaker Amp OUTR",
        "Headphone Jack", "HP", "Headphone Jack", "HPCOM";
};
/* Factory GPU dvfs_status=0 and lv0_freq=384 MHz. No invented supply. */
&mali {
    status = "okay";
    /delete-property/ operating-points-v2;
    assigned-clock-rates = <384000000>;
};
&i2c0 {
    status = "okay";
    adc@2e {
        compatible = "prugo,gaminja-py32-gamepad";
        status = "okay";
'''
j=json.loads((base/'hardware/gaminja-sc3051.json').read_text())['sections']['gpiokey_para']
s+='        key-gpios = '+',\n                    '.join(f'<&pio {j[f"key{i}_io"]["bank"]-1} {j[f"key{i}_io"]["pin"]} GPIO_ACTIVE_LOW>' for i in range(j['key_cnt']))+';\n'
s+='        linux,keycodes = <'+' '.join(str(j[f"key{i}_code"]) for i in range(j['key_cnt']))+'>;\n'
s+='    };\n};\n'
# Existing disabled &mali etc overridden above, standalone GPIO keys remain disabled.
# Keep secondary MMC disabled until supply and read-only import are established.
dst.write_text(s)
# Use existing MFD/regulator drivers but reject unexpected actual rail state
# before binding MFD, and do not program the DCDC switching frequency.
p=linux/'drivers/mfd/axp20x-rsb.c'
s=p.read_text()
old='\treturn axp20x_device_probe(axp20x);'
guard=r'''
	if (of_property_read_bool(rdev->dev.of_node, "prugo,preserve-stock-rails")) {
		unsigned int id, en1, en2, dcdc1, eldo2, dldo3;
		if (regmap_read(axp20x->regmap, 0x03, &id) ||
		    regmap_read(axp20x->regmap, AXP22X_PWR_OUT_CTRL1, &en1) ||
		    regmap_read(axp20x->regmap, AXP22X_PWR_OUT_CTRL2, &en2) ||
		    regmap_read(axp20x->regmap, AXP22X_DCDC1_V_OUT, &dcdc1) ||
		    regmap_read(axp20x->regmap, AXP22X_ELDO2_V_OUT, &eldo2) ||
		    regmap_read(axp20x->regmap, AXP22X_DLDO3_V_OUT, &dldo3))
			return dev_err_probe(&rdev->dev, -EIO, "Gaminja: cannot read stock AXP22 state\n");
		dev_info(&rdev->dev, "Gaminja: AXP id=%02x enables=%02x/%02x rail selectors=%02x/%02x/%02x\n",
			 id, en1, en2, dcdc1, eldo2, dldo3);
		/* ID family 0x06, DCDC1 3.0 V, ELDO2 1.8 V, DLDO3 2.8 V.
		 * DC1SW, ELDO2 and DLDO3 must already be enabled by vendor boot.
		 * No writes to PMIC settings in this guard. */
		if ((id & 0xf) != 6 || !(en1 & BIT(1)) ||
		    (en2 & (BIT(7)|BIT(5)|BIT(1))) != (BIT(7)|BIT(5)|BIT(1)) ||
		    (dcdc1 & 0x1f) != 14 || (eldo2 & 0x1f) != 11 ||
		    (dldo3 & 0x1f) != 21)
			return dev_err_probe(&rdev->dev, -EINVAL, "Gaminja: factory rail state differs; PMIC not bound\n");
	}
'''
assert s.count(old)==1
p.write_text(s.replace(old,guard+'\n'+old))
p=linux/'drivers/regulator/axp20x-regulator.c'
s=p.read_text()
old='\taxp20x_regulator_parse_dt(pdev);'
assert s.count(old)==1
p.write_text(s.replace(old,'\tif (!of_property_read_bool(pdev->dev.parent->of_node, "prugo,preserve-stock-rails"))\n\t'+old))
for filename in ('panel-sc3051-draft.c','panel-sc3051-port.c','sc3051-sequence.h'):
    (linux/'drivers/gpu/drm/panel'/filename).write_bytes((base/'kernel-draft'/filename).read_bytes())
with (linux/'drivers/gpu/drm/panel/Makefile').open('a') as f:
    f.write('\nobj-y += prugo-sc3051.o\nprugo-sc3051-y := panel-sc3051-draft.o panel-sc3051-port.o\n')
(linux/'drivers/input/joystick/prugo-gaminja.c').write_bytes((base/'firmware/prugo-gaminja-gamepad.c').read_bytes())
with (linux/'drivers/input/joystick/Makefile').open('a') as f:
    f.write('\nobj-y += prugo-gaminja.o\n')
print(dst)
