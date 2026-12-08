"""Verify the shipped Windows icon has the DPI-specific frames it advertises."""
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[2]

class WindowsIconTests(unittest.TestCase):
    def test_windows_ico_sizes(self):
        data = (ROOT / "src/nim_studio/assets/NIMicon-windows.ico").read_bytes()
        reserved, image_type, count = struct.unpack_from("<HHH", data)
        self.assertEqual((reserved, image_type), (0, 1))
        expected = {(n, n) for n in (16,20,24,32,40,48,64,96,128,256)}
        sizes = set()
        for i in range(count):
            w, h, _, _, _, bits, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16*i)
            sizes.add((w or 256, h or 256))
            self.assertEqual(bits, 32)
            self.assertGreater(length, 0)
            self.assertGreaterEqual(offset, 6 + 16*count)
            self.assertLessEqual(offset+length, len(data))
        self.assertEqual(sizes, expected)

if __name__=="__main__":
    unittest.main()
