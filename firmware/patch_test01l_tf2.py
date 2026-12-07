#!/usr/bin/env python3
"""TF2: advertise the fixed conventional SD voltage range without changing PMIC."""
import sys
from pathlib import Path
root = Path(sys.argv[1])
p = root / "arch/arm/boot/dts/allwinner/sun8i-a33-prugo-gaminja-test01.dts"
s = p.read_text()
old = '    cd-gpios = <&pio 4 1 GPIO_ACTIVE_LOW>;'
assert s.count(old) == 1
s = s.replace(old, old + '\n    voltage-ranges = <3000 3300>;')
p.write_text(s)
p = root / "drivers/mmc/host/sunxi-mmc.c"
s = p.read_text()
old = '''	ret = mmc_of_parse(mmc);
	if (ret)
		goto error_free_dma;'''
assert s.count(old) == 1
s = s.replace(old, old + '''

	/* Gaminja TF2 has no controllable regulator in the stock FEX.
	 * Without vmmc the host otherwise advertises an empty OCR mask.
	 * The DT range describes conventional SD signalling; no rail writes. */
	if (!mmc->ocr_avail &&
	    of_machine_is_compatible("prugo,gaminja-sc3051-draft")) {
		ret = mmc_of_parse_voltage(mmc, &mmc->ocr_avail);
		if (ret < 0)
			goto error_free_dma;
		dev_info(&pdev->dev, "Gaminja TF2 OCR mask %08x\\n",
			 mmc->ocr_avail);
	}''')
p.write_text(s)
print("TEST01L: TF2 OCR range advertised without PMIC changes")
