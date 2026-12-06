import importlib.util, io, json, tarfile, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'board/gaminja'
spec=importlib.util.spec_from_file_location('adapt_rootfs',P/'adapt_rootfs.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
policy=json.loads((P/'board-policy.json').read_text())
class BoardPolicyTests(unittest.TestCase):
    def test_hardware_profile_consistency(self):
        f=json.loads((ROOT/policy['board_sources'][0]).read_text())['sections']
        l=json.loads((ROOT/policy['board_sources'][1]).read_text())
        self.assertEqual(policy['panel']['controller'],f['lcd0_para']['lcd_driver_name'])
        self.assertEqual(policy['input']['digital_gpio_count'],f['gpiokey_para']['key_cnt'])
        self.assertEqual(policy['input']['channels'],list(map(int,f['joypad']['amux-channel-mapping'].split())))
        self.assertEqual(policy['panel']['observed_avdd_uv'],l['pmic']['regulators']['dldo3'][0])
        self.assertEqual(policy['panel']['observed_iovcc_uv'],l['pmic']['regulators']['eldo2'][0])
        self.assertFalse(policy['staging']['flashable'])
        self.assertIsNone(policy['power']['exact_variant'])
        self.assertFalse(policy['power']['allow_voltage_changes'])
        panel=policy['panel']
        lcd=f['lcd0_para']
        self.assertEqual(panel['expected_switch_uv'],l['pmic']['regulators']['dcdc1'][0])
        self.assertEqual(panel['wire_format'],'RGB888')
        self.assertFalse(panel['enabled'])
        self.assertFalse(panel['dsi_host_supply_candidate']['board_wiring_verified'])
        bl=panel['backlight_candidate']
        self.assertEqual(bl['pwm_channel'],lcd['lcd_pwm_ch'])
        self.assertEqual(bl['frequency_hz'],lcd['lcd_pwm_freq'])
        self.assertEqual(bl['period_ns'],1000000000//lcd['lcd_pwm_freq'])
        self.assertFalse(bl['enabled'])
        self.assertFalse(bl['board_wiring_verified'])
    def test_staging_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'rootfs.tar';dst=Path(tmp)/'gaminja.tar'
            files={'etc/shadow':'root:root:1:0:99999:7:::\nplayer:password:1:0:99999:7:::\n',
                   'etc/fstab':'/dev/mmcblk0p1 / ext4 defaults 0 1\nproc /proc proc defaults 0 0\n',
                   'etc/inittab':'ttyGS0::respawn:/sbin/getty\n::sysinit:/etc/init.d/rcS\n',
                   'etc/os-release':'NAME=goodluckOS\n',
                   'usr/bin/puppy':'test binary placeholder',
                   'etc/udev/rules.d/90-external-card.rules':'RUN+=unsafe-rw-mount',
                   'etc/profile.d/sdl_controller.sh':'GA36 mapping',
                   'etc/init.d/S32battery-care':'charger-write'}
            with tarfile.open(src,'w') as t:
                for path,data in files.items():
                    m=tarfile.TarInfo(path);m.mode=0o755;m.size=len(data.encode())
                    t.addfile(m,io.BytesIO(data.encode()))
            a.adapt(src,dst,policy)
            with tarfile.open(dst) as t:
                names=t.getnames()
                for path in ('etc/udev/rules.d/90-external-card.rules','etc/profile.d/sdl_controller.sh','etc/init.d/S32battery-care'):
                    self.assertNotIn(path,names)
                    self.assertEqual(t.getmember(a.PREFIX+path).mode&0o111,0)
                self.assertIn(a.MARKER,names)
                self.assertIn('root:!:',t.extractfile('etc/shadow').read().decode())
                self.assertIn('player:!:',t.extractfile('etc/shadow').read().decode())
                self.assertNotIn('mmcblk',t.extractfile('etc/fstab').read().decode())
                self.assertNotIn('ttyGS0',t.extractfile('etc/inittab').read().decode())
                self.assertEqual(t.extractfile('usr/bin/puppy').read(),b'test binary placeholder')
