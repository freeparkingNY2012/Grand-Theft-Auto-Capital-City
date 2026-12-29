"""Pack index tests against the SYNTHETIC packs (D-016). Run: python3 -m unittest tools/tests/test_pack_index.py
Skips if out/packs/synthetic has not been compiled yet.
"""
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
import pack_index  # noqa: E402

FOLDER = os.path.join(ROOT, "out", "packs", "synthetic")


@unittest.skipUnless(os.path.isfile(os.path.join(FOLDER, "manifest.json")), "synthetic packs not compiled")
class PackIndexTest(unittest.TestCase):
    def setUp(self):
        self.idx = pack_index.PackIndex(FOLDER)

    def test_all_ten_packs_listed(self):
        self.assertEqual(len(self.idx.packs), 10)

    def test_point_inside_a_pack_returns_that_pack_first(self):
        pid, b = self.idx.packs[0]
        x, y = (b["west"] + b["east"]) / 2, (b["south"] + b["north"]) / 2
        self.assertEqual(self.idx.near(x, y, 0)[0], pid)

    def test_radius_zero_far_away_returns_nothing(self):
        self.assertEqual(self.idx.near(0.0, 0.0, 1000.0), [])

    def test_large_radius_returns_all(self):
        pid_all = self.idx.near(321926.565 + 2500, 4305796.248 + 1000, 1e9)
        self.assertEqual(len(pid_all), 10)


if __name__ == "__main__":
    unittest.main()
