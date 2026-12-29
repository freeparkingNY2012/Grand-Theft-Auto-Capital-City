"""Tests for tools/pack/grid.py (step 2.2.1, decision D-026)."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import grid  # noqa: E402


def landmarks():
    text = open(os.path.join(ROOT, "config", "pilot.yaml"), encoding="utf-8").read()
    out = []
    for m in re.finditer(r"\{\s*name:\s*(\w+),\s*lon:\s*(-?[0-9.]+),\s*lat:\s*(-?[0-9.]+)\s*\}", text):
        out.append((m.group(1), float(m.group(2)), float(m.group(3))))
    return out


class PackGridTest(unittest.TestCase):
    def setUp(self):
        self.bounds = grid.read_bounds()
        self.cells = grid.make_grid(self.bounds)

    def test_eight_packs_in_four_columns_and_two_rows(self):
        self.assertEqual(len(self.cells), 8)
        self.assertEqual(sorted({c[0] for c in self.cells})[0], "P_0_0")
        cols = {int(c[0].split("_")[1]) for c in self.cells}
        rows = {int(c[0].split("_")[2]) for c in self.cells}
        self.assertEqual((len(cols), len(rows)), (4, 2))

    def test_every_cell_is_one_kilometre_square(self):
        for _, w, s, e, n in self.cells:
            self.assertAlmostEqual(e - w, 1000.0, places=2)
            self.assertAlmostEqual(n - s, 1000.0, places=2)

    def test_every_landmark_lies_in_a_pack(self):
        points = landmarks()
        self.assertEqual(len(points), 4)
        for name, lon, lat in points:
            e, n = grid.utm18(lat, lon)
            inside = [c[0] for c in self.cells if c[1] <= e <= c[3] and c[2] <= n <= c[4]]
            self.assertTrue(inside, "%s is not in any pack" % name)

    def test_coverage_gap_is_as_recorded_in_D027(self):
        # D-027: the grid leaves strips outside the box (about 172 m west, 556 m east, 102 m north).
        xmin, ymin, xmax, ymax = grid.projected_box(self.bounds)
        west_edge = min(c[1] for c in self.cells)
        east_edge = max(c[3] for c in self.cells)
        north_edge = max(c[4] for c in self.cells)
        self.assertTrue(150 < west_edge - xmin < 200, west_edge - xmin)
        self.assertTrue(500 < xmax - east_edge < 600, xmax - east_edge)
        self.assertTrue(90 < ymax - north_edge < 110, ymax - north_edge)

if __name__ == "__main__":
    unittest.main()
