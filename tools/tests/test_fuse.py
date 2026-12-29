import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fuse"))
import run as fuse_run  # noqa: E402


class TestFuse(unittest.TestCase):
    def test_building_no_height_gets_proc_fallback(self):
        # A building with no height and no levels: the fallback must supply a
        # height and tag it src = PROC.
        props = {"id": 1, "name": "NoHeight", "src": "OSM"}
        rec = fuse_run.fuse_building(props, "0,0 10,0 10,10 0,10")
        self.assertIn("height", rec)
        self.assertIsInstance(rec["height"], float)
        self.assertGreater(rec["height"], 0.0)
        self.assertEqual(rec["height_src"], "PROC")

    def test_building_with_height_keeps_source(self):
        props = {"id": 2, "name": "HasHeight", "height": 12.0,
                 "building:levels": 3, "src": "OSM"}
        rec = fuse_run.fuse_building(props, "0,0 10,0 10,10 0,10")
        self.assertEqual(rec["height"], 12.0)
        self.assertEqual(rec["height_src"], "OSM")


if __name__ == "__main__":
    unittest.main()
