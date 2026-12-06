import hashlib
import re
import unittest
from pathlib import Path

class PanelHeaderTests(unittest.TestCase):
    def test_exact_normalized_factory_sequence(self):
        src = (Path(__file__).resolve().parents[1] / 'kernel-draft/sc3051-sequence.h').read_text()
        packed = bytearray()
        count = 0
        delays = []
        for line in src.splitlines():
            m = re.search(r'\.len = (\d+), \.data = \{ (.*?) \}', line)
            if m:
                data = bytes(int(v.strip(), 16) for v in m[2].split(','))
                self.assertEqual(len(data), int(m[1]))
                self.assertIn(len(data), (1, 2))
                packed.extend([0, len(data), *data])
                count += 1
            else:
                m = re.search(r'\.delay_ms = (\d+)', line)
                if m:
                    delay = int(m[1])
                    packed.extend([1, delay])
                    delays.append(delay)
        self.assertEqual(count, 155)
        self.assertEqual(delays, [120,20])
        self.assertEqual(hashlib.sha256(packed).hexdigest(), '070d736793b5a1cc17cef84cda1c660114bfd827ebec9c6b6d470b1d860af3e5')
