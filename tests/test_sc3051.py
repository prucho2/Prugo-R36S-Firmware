import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from extract_sc3051 import parse_table, unpack_kernel

def record(command, count, payload=b''):
    return struct.pack('<II64s', command, count, payload)

class PanelTests(unittest.TestCase):
    def test_dcs_and_delays(self):
        raw = record(0xff, 1, b'\x30') + record(0x11, 0) + record(1, 120) + record(0x29, 0) + record(1, 20) + record(2, 0)
        self.assertEqual(parse_table(raw), [
            {'dcs':[255,48]}, {'dcs':[17]}, {'delay_ms':120}, {'dcs':[41]}, {'delay_ms':20}])
    def test_missing_end(self):
        with self.assertRaises(ValueError):
            parse_table(record(0xff,1,b'\x30'))
    def test_truncation(self):
        with self.assertRaises(ValueError):
            parse_table(record(2,0)[:-1])
    def test_bad_count(self):
        with self.assertRaises(ValueError):
            parse_table(record(0xff,65)+record(2,0))
    def test_bad_delay(self):
        with self.assertRaises(ValueError):
            parse_table(record(1,1001)+record(2,0))
    def test_early_end(self):
        with self.assertRaises(ValueError):
            parse_table(record(2,0)+record(2,0))
    def test_unknown_kernel(self):
        with self.assertRaises(ValueError):
            unpack_kernel(bytes(4096))
