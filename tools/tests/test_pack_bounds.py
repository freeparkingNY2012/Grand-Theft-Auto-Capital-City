#!/usr/bin/env python3
"""Regression test for the manifest bounds in tools/pack/compile.py (step 4.1.1).

CI run 52601464237 failed PackIndexTest with "no pack contains the centre of
the grid": bounds_mm was built from only the SW and NE corners, and the
projected degree cells leave gaps of tens of metres between neighbours in
EPSG:32618 millimetres, so the grid centre fell 89 mm outside the nearest
pack. bounds_mm is now the bounding box of all four projected corners.

Run: python3 -m unittest tools.tests.test_pack_bounds
"""

import csv
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import utm  # noqa: E402

_spec = importlib.util.spec_from_file_location("pack_compile", ROOT / "tools" / "pack" / "compile.py")
pack_compile = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pack_compile)


def grid_rows():
    with (ROOT / "config" / "pack_grid.csv").open(newline="") as fh:
        rows = []
        for raw in csv.DictReader(fh):
            rows.append({
                "pack_id": raw["pack_id"],
                "west": float(raw["west"]), "south": float(raw["south"]),
                "east": float(raw["east"]), "north": float(raw["north"]),
            })
    return rows


def contains(bounds, point):
    return bounds[0] <= point[0] <= bounds[2] and bounds[1] <= point[1] <= bounds[3]


class BoundsTest(unittest.TestCase):
    def test_all_four_corners_inside(self):
        for row in grid_rows():
            bounds = pack_compile.bounds_mm_for(row)
            for lon, lat in ((row["west"], row["south"]), (row["east"], row["south"]),
                             (row["west"], row["north"]), (row["east"], row["north"])):
                self.assertTrue(contains(bounds, utm.to_utm18n_mm(lon, lat)),
                                f"{row['pack_id']} corner {(lon, lat)} outside {bounds}")

    def test_neighbours_do_not_gap(self):
        bounds = {r["pack_id"]: pack_compile.bounds_mm_for(r) for r in grid_rows()}
        for col in range(3):
            for row in range(2):
                west = bounds[f"P_{col}_{row}"]
                east = bounds[f"P_{col + 1}_{row}"]
                self.assertGreaterEqual(west[2], east[0], f"x gap between P_{col}_{row} and P_{col + 1}_{row}")
        for col in range(4):
            south = bounds[f"P_{col}_0"]
            north = bounds[f"P_{col}_1"]
            self.assertGreaterEqual(south[3], north[1], f"y gap in column {col}")

    def test_grid_centre_is_inside_a_pack(self):
        # The exact expectation PackIndexTest made on CI run 52601464237.
        bounds = [pack_compile.bounds_mm_for(r) for r in grid_rows()]
        centre = (
            (min(b[0] for b in bounds) + max(b[2] for b in bounds)) // 2,
            (min(b[1] for b in bounds) + max(b[3] for b in bounds)) // 2,
        )
        self.assertTrue(any(contains(b, centre) for b in bounds),
                        f"grid centre {centre} is outside every pack")


if __name__ == "__main__":
    unittest.main()
