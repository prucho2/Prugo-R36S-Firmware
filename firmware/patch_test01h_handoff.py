#!/usr/bin/env python3
"""Capture actual bootloader display handoff, before Linux enables MMU or clocks.
Board-specific instrumentation only; never writes MMIO. Capture only clocked,
out-of-reset display blocks. Data lives in the kernel image, not external RAM.
"""
import sys
from pathlib import Path
root=Path(sys.argv[1])
groups=[
 ("CCU",0x01c20000,[0x10,0x40,0x60,0x64,0x100,0x104,0x10c,0x118,0x168,0x2c0,0x2c4],None),
 ("TCON",0x01c0c000,[0x000,0x004,0x040,0x044,0x048,0x04c,0x050,0x054,0x058,0x060,0x088,0x08c,0x0f8,0x160,0x164,0x168,0x16c,0x1f0,0x200],(0x64,0x2c4,4)),
 ("DSI",0x01ca0000,[0x000,0x004,0x00c,0x010,0x014,0x018,0x01c,0x020,0x024,0x028,0x02c,0x030,0x034,0x038,0x03c,0x040,0x044,0x048,0x04c,0x054,0x060,0x078,0x07c,0x080,0x090,0x098,0x09c,0x0b0,0x0c0,0x0c8,0x0d0,0x0e0,0x0e8,0x2e0,0x2e4,0x2f0,0x2f4],(0x60,0x2c0,1)),
 ("DPHY",0x01ca1000,[0x00,0x04,0x10,0x14,0x18,0x1c,0x20,0x4c,0x50,0x54,0x58,0x5c],(0x60,0x2c0,1)),
 ("DEBE",0x01e60000,[0x800,0x804,0x808,0x80c,0x810,0x840,0x850,0x860,0x870,0x880,0x890,0x8a0,0x8b0],(0x64,0x2c4,12)),
]
addresses=[]
asm=["\t/* Exact stock U-Boot handoff snapshot, pre-MMU. */",
     "\tadr_l r3, prugo_boot_snapshot"]
for name,base,offsets,gate in groups:
    label=".Lprugo_skip_"+name
    if gate:
        a,b,bit=gate
        asm += [f"\tldr r4, =0x{0x01c20000+a:08x}",
                "\tldr r5, [r4]",f"\ttst r5, #{1<<bit}",f"\tbeq {label}",
                f"\tldr r4, =0x{0x01c20000+b:08x}",
                "\tldr r5, [r4]",f"\ttst r5, #{1<<bit}",f"\tbeq {label}"]
    asm += [f"\tldr r4, =0x{base:08x}"]
    for off in offsets:
        asm += [f"\tldr r5, [r4, #0x{off:x}]",f"\tstr r5, [r3, #{len(addresses)*4}]"]
        addresses.append(base+off)
    if gate: asm.append(label+":")
asm += ["\tdsb sy"]
head=root/'arch/arm/kernel/head.S'
s=head.read_text()
anchor="\tbl\t__vet_atags\n"
assert s.count(anchor)==1
# Insert after DT pointer validation, preserving r1/r2/r8/r9/r10 and SP.
s=s.replace(anchor,anchor+"\n".join(asm)+"\n")
anchor="\t.globl\tkernel_sec_start"
assert s.count(anchor)==1
s=s.replace(anchor,"\t.globl prugo_boot_snapshot\nprugo_boot_snapshot:\n"+f"\t.fill {len(addresses)}, 4, 0xffffffff\n"+anchor)
head.write_text(s)
c=root/'arch/arm/kernel/prugo-handoff.c'
c.write_text('''#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/types.h>
extern u32 prugo_boot_snapshot[];
static const u32 prugo_addresses[] __initconst = {
'''+''.join(f'    0x{a:08x},\n' for a in addresses)+'''};
static int __init prugo_handoff_report(void)
{
    unsigned int i;
    for (i=0; i<ARRAY_SIZE(prugo_addresses); i++)
        pr_info("PRUGO-HANDOFF %08x %08x\\n", prugo_addresses[i], prugo_boot_snapshot[i]);
    return 0;
}
early_initcall(prugo_handoff_report);
''')
with (root/'arch/arm/kernel/Makefile').open('a') as f:
    f.write('\nobj-y += prugo-handoff.o\n')
print(f"Captured {len(addresses)} bootloader display registers before Linux initialization")
