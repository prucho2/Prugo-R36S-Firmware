#!/usr/bin/env python3
"""Generate a narrowly scoped experimental DT; no VBUS supply or host mode."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
for old,new in [
    ('Prugo Gaminja SC3051 compile-only draft','Prugo Gaminja USB peripheral-only probe'),
    ('&usb_otg { status = "disabled"; };','&usb_otg { dr_mode = "peripheral"; status = "okay"; };'),
    ('&usbphy { status = "disabled"; };','&usbphy { status = "okay"; };'),
    ('pinctrl-0 = <&uart0_pb_pins>;\n    status = "disabled";','pinctrl-0 = <&uart0_pb_pins>;\n    status = "okay";')]:
    if s.count(old)!=1: raise ValueError('unexpected baseline: '+old)
    s=s.replace(old,new)
# Do not attach ID GPIO, regulator, or VBUS-supply. No other DT enablement.
Path(sys.argv[2]).write_text(s)
