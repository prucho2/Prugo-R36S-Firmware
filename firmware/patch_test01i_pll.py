#!/usr/bin/env python3
"""Fix measured 32-bit PLL-MIPI NKM arithmetic overflow on ARM.
Actual TEST01F: PLL_VIDEO=297 MHz, PLL_MIPI N=16,K=3,M=11.
Hardware 1296 MHz, CCF wraps product to 124645282 Hz.
Factory uses 64-bit arithmetic and K=2..4, chooses nearest rate.
Live replacement N=1,K=3,M=7 =>127.286 MHz reduced measured
VIDEO_VBLK IRQ from ~613/s to ~60.5/s. No other clocks changed.
"""
import sys
from pathlib import Path
root=Path(sys.argv[1])/'drivers/clk/sunxi-ng'
p=root/'ccu_nkm.c'
s=p.read_text()
changes=[
('#include <linux/io.h>','#include <linux/io.h>\n#include <linux/math64.h>'),
('unsigned long tmp_rate, tmp_parent;', 'u64 tmp_rate;\n\t\t\t\tunsigned long tmp_parent;'),
('tmp_parent = clk_hw_round_rate(parent_hw, rate * _m / (_n * _k));',
 'tmp_parent = clk_hw_round_rate(parent_hw,\n\t\t\t\t\tmin_t(u64, div_u64((u64)rate * _m, _n * _k), ULONG_MAX));'),
('tmp_rate = tmp_parent * _n * _k / _m;',
 'tmp_rate = div_u64((u64)tmp_parent * _n * _k, _m);\n\t\t\t\tif (tmp_rate > ULONG_MAX)\n\t\t\t\t\tcontinue;'),
('unsigned long tmp_rate;\n\n\t\t\t\ttmp_rate = parent * _n * _k / _m;',
 'u64 tmp_rate;\n\n\t\t\t\ttmp_rate = div_u64((u64)parent * _n * _k, _m);\n\t\t\t\tif (tmp_rate > ULONG_MAX)\n\t\t\t\t\tcontinue;'),
('unsigned long n, m, k, rate;', 'unsigned long n, m, k;\n\tu64 rate;'),
('rate = parent_rate * n  * k / m;', 'rate = div_u64((u64)parent_rate * n * k, m);'),
('rate /= nkm->fixed_post_div;\n\n\treturn rate;', 'rate = div_u64(rate, nkm->fixed_post_div);\n\n\treturn min_t(u64, rate, ULONG_MAX);'),
]
for old,new in changes:
    assert s.count(old)==1,old
    s=s.replace(old,new)
p.write_text(s)
p=root/'ccu-sun8i-a33.c'
s=p.read_text()
old='#include <linux/module.h>'
assert s.count(old)==1
s=s.replace(old,old+'\n#include <linux/of.h>')
old='\tret = devm_sunxi_ccu_probe(&pdev->dev, reg, &sun8i_a33_ccu_desc);'
assert s.count(old)==1
s=s.replace(old,'''	/* Factory SC3051 needs nearest rate, with BSP K >= 2. */
	if (of_machine_is_compatible("prugo,gaminja-sc3051-draft")) {
		pll_mipi_clk.k.min = 2;
		pll_mipi_clk.common.features |= CCU_FEATURE_CLOSEST_RATE;
	}
'''+old)
p.write_text(s)
print("TEST01I: 64-bit PLL arithmetic and stock MIPI selection")
