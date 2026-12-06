import json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from inspect_gaminja import inspect
from audit_boot import audit

class ProfileTests(unittest.TestCase):
    def test_profile(self):
        p=json.loads((ROOT/'hardware/gaminja-sc3051.json').read_text())
        s=p['sections']
        self.assertEqual(p['layout'],'TFGPT001')
        self.assertEqual(p['fex_offset'],0x1392000)
        self.assertEqual(p['section_count'],84)
        self.assertEqual(s['lcd0_para']['lcd_driver_name'],'sc3051')
        self.assertEqual(s['power_sply']['dldo3_vol'],2800)
        self.assertEqual(s['power_sply']['eldo2_vol'],1800)
        self.assertEqual(s['lcd0_para']['lcd_dsi_lane'],4)
        self.assertEqual(s['mmc0_para']['sdc_det']['pin'],2)
        self.assertEqual(s['mmc1_para']['sdc_det']['pin'],1)
    def test_unknown_layout_rejected(self):
        with self.assertRaises(ValueError): inspect(bytes(4096))
    def test_boot_rejects_invalid_header(self):
        with self.assertRaises(ValueError): audit(bytes(4096))
    def test_truncated_fex(self):
        b=bytearray(4096)
        b[512:520]=b'TFGPT001'
        with self.assertRaises(ValueError): inspect(b)

if __name__=='__main__': unittest.main()
