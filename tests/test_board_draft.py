import json,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class BoardDraftTests(unittest.TestCase):
    def test_gpio_map(self):
        profile=json.loads((ROOT/'hardware/gaminja-sc3051.json').read_text())
        s=profile['sections']['gpiokey_para']
        src=(ROOT/'kernel-draft/sun8i-a33-prugo-gaminja-draft.dts').read_text()
        found=re.findall(r'linux,code = <(\d+)>;\s+gpios = <&pio (\d+) (\d+) GPIO_ACTIVE_LOW>;\s+debounce-interval = <(\d+)>;',src)
        expected=[(s[f'key{i}_code'],s[f'key{i}_io']['bank']-1,s[f'key{i}_io']['pin'],s[f'key{i}_debounce_interval']) for i in range(s['key_cnt'])]
        self.assertEqual([tuple(map(int,x)) for x in found],expected)
    def test_no_peripherals_enabled(self):
        src=(ROOT/'kernel-draft/sun8i-a33-prugo-gaminja-draft.dts').read_text()
        self.assertNotIn('status = "okay"',src)
        self.assertNotIn('regulator-always-on',src)
    def test_adc_mapping(self):
        profile=json.loads((ROOT/'hardware/gaminja-sc3051.json').read_text())
        self.assertEqual(profile['sections']['joypad']['amux-chip'],1)
        self.assertEqual(profile['sections']['joypad']['amux-channel-mapping'],'0 2 3 1')
        src=(ROOT/'kernel-draft/py32-draft.c').read_text()
        self.assertIn('{ 0, 2, 3, 1 }',src)
        self.assertIn('0x2e',src)
        self.assertNotIn('module_i2c_driver(',src)

    def test_sc3051_candidate_stays_disabled(self):
        src=(ROOT/'kernel-draft/sun8i-a33-prugo-gaminja-draft.dts').read_text()
        profile=json.loads((ROOT/'hardware/gaminja-sc3051.json').read_text())['sections']['lcd0_para']
        node=src.split('panel@0 {',1)[1].split('};',1)[0]
        self.assertIn('compatible = "prugo,gaminja-sc3051-experimental";',node)
        self.assertEqual(profile['lcd_dsi_format'],0)
        self.assertEqual(profile['lcd_dsi_if'],0)
        self.assertIn('prugo,dsi-pixel-bits = <24>;',node)
        self.assertIn('prugo,dsi-video-mode = <1>;',node)
        gpio=profile['lcd_gpio_0']
        self.assertIn(f'reset-gpios = <&pio {gpio["bank"]-1} {gpio["pin"]} GPIO_ACTIVE_LOW>;',node)
        self.assertIn('status = "disabled";',node)
        self.assertNotIn('prugo,board-reviewed;',node)
        self.assertNotIn('-supply =',node)

    def test_power_candidates_fail_closed(self):
        src=(ROOT/'kernel-draft/sun8i-a33-prugo-gaminja-draft.dts').read_text()
        node=src.split('panel_backlight: backlight {',1)[1].split('};',1)[0]
        self.assertIn('pwms = <&pwm 0 20000 0>;',node)
        self.assertIn('status = "disabled";',node)
        self.assertNotIn('power-supply',node)
        driver=(ROOT/'kernel-draft/panel-sc3051-port.c').read_text()
        self.assertIn('expected_uv[] = {3000000, 1800000, 2800000}',driver)
        self.assertLess(driver.index('regulator_get_voltage(p->rails[i])'),driver.index('devm_gpiod_get'))
        self.assertNotIn('regulator_set_voltage(',driver)
