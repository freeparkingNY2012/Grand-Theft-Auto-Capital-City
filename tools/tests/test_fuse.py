"""Step 3.2.2: a building with no height gets a height from the fallback and src = PROC.

Run: python3 -m unittest tools/tests/test_fuse.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fuse"))

import fuse  # noqa: E402


class FuseTest(unittest.TestCase):
    def test_no_height_gets_fallback_and_proc(self):
        rec = fuse.fuse_building({"name": "Office"}, "P_0_0", "101")
        self.assertGreater(rec["height_cm"], 0)
        self.assertEqual(rec["src"], "PROC")
        self.assertEqual(rec["field_src"]["height_cm"], "PROC")

    def test_osm_height_is_kept_and_src_is_osm(self):
        rec = fuse.fuse_building({"height": "30", "building:levels": "9", "name": "Tower"}, "P_0_0", "102")
        self.assertEqual(rec["height_cm"], 3000)
        self.assertEqual(rec["field_src"]["height_cm"], "OSM")
        self.assertEqual(rec["src"], "OSM")

    def test_same_inputs_same_output(self):
        a = fuse.fuse_building({}, "P_1_1", "103")
        b = fuse.fuse_building({}, "P_1_1", "103")
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
