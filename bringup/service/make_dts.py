#!/usr/bin/env python3
"""Service DT based exclusively on proven Gaminja USB probe and local FEX."""
import sys
import subprocess
from pathlib import Path
probe=Path(__file__).resolve().parents[1]/'usb/make_dts.py'
subprocess.run([sys.executable,str(probe),sys.argv[1],sys.argv[2]],check=True)
out=Path(sys.argv[2]);s=out.read_text()
s=s.replace('Prugo Gaminja USB peripheral-only probe','Prugo Gaminja service')
old='''&mmc0 {
    bus-width = <4>;
    cd-gpios = <&pio 4 2 GPIO_ACTIVE_LOW>;
    status = "disabled";
};'''
new='''&mmc0 {
    bus-width = <4>;
    cd-gpios = <&pio 4 2 GPIO_ACTIVE_LOW>;
    vmmc-supply = <&stock_sd_3v>;
    no-1-8-v;
    max-frequency = <25000000>;
    status = "okay";
};'''
if s.count(old)!=1: raise ValueError('unexpected MMC0 baseline')
s=s.replace(old,new)
s += '''
/ {
    /* Model already enabled stock DCDC1 rail, observed 3.0 V.
     * No GPIO, PMIC bus or regulator programming. */
    stock_sd_3v: stock-sd-3v {
        compatible = "regulator-fixed";
        regulator-name = "stock-sd-3v";
        regulator-min-microvolt = <3000000>;
        regulator-max-microvolt = <3000000>;
        regulator-always-on;
        regulator-boot-on;
    };
};
/* GPU reports missing regulator in Probe 01. No GPU activity until reviewed. */
&mali { status = "disabled"; };
'''
out.write_text(s)
