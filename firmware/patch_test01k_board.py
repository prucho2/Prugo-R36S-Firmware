#!/usr/bin/env python3
"""Enable TF2 and full default brightness on Gaminja, retaining TEST01J timings."""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "arch/arm/boot/dts/allwinner/sun8i-a33-prugo-gaminja-test01.dts"
s = p.read_text()
old = """&mmc1 {
    bus-width = <4>;
    pinctrl-names = "default";
    pinctrl-0 = <&mmc1_pg_pins>;
    cd-gpios = <&pio 4 1 GPIO_ACTIVE_LOW>;
    status = "disabled";
};"""
new = """&mmc1 {
    bus-width = <4>;
    pinctrl-names = "default";
    pinctrl-0 = <&mmc1_pg_pins>;
    cd-gpios = <&pio 4 1 GPIO_ACTIVE_LOW>;
    no-1-8-v;
    max-frequency = <25000000>;
    status = "okay";
};"""
assert s.count(old) == 1
s = s.replace(old, new)
old = "default-brightness-level = <1>;"
assert s.count(old) == 1
s = s.replace(old, "default-brightness-level = <5>;")
p.write_text(s)
print("TEST01K: TF2 enabled using stock PE1 detect; default brightness 5/5")
