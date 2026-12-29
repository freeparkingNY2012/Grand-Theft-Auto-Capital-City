"""Step 3.2.2: a building with no height gets a fallback height, src PROC."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fuse"))
import run as fuse_run  # noqa: E402

GRID = [{"pack_id": "P_0_0", "west": "-78", "east": "-76",
         "south": "38", "north": "40"}]
RING = [[-77.0, 38.8], [-77.001, 38.8], [-77.001, 38.801], [-77.0, 38.801], [-77.0, 38.8]]


def building(props):
    return {"type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [RING]},
            "properties": props}


class TestFuseBuilding(unittest.TestCase):
    def test_no_height_no_levels_gets_proc_height(self):
        rec = fuse_run.fuse_building(building({"building": "yes"}), 1, GRID)
        self.assertGreater(rec["height_m"], 0)
        self.assertEqual(rec["fields_src"]["height_m"], "PROC")
        self.assertEqual(rec["src"], "PROC")

    def test_levels_give_height_times_3_2(self):
        rec = fuse_run.fuse_building(
            building({"building": "yes", "building:levels": 5}), 2, GRID)
        self.assertEqual(rec["height_m"], 16.0)
        self.assertEqual(rec["fields_src"]["height_m"], "PROC")
        self.assertEqual(rec["fields_src"]["levels"], "OSM")

    def test_height_from_osm(self):
        rec = fuse_run.fuse_building(
            building({"building": "yes", "height": 21.5}), 3, GRID)
        self.assertEqual(rec["height_m"], 21.5)
        self.assertEqual(rec["fields_src"]["height_m"], "OSM")


if __name__ == "__main__":
    unittest.main()
