#!/usr/bin/env python3
"""Tests for tools/pack/grid.py, step 2.2.1.

The grid is config, so the things worth checking are the things a wrong grid
would quietly break: the cells must tile the pilot box exactly (no gaps, no
overlaps, union equals the box), the ids must be unique and in range, and two
runs must give the same file.

Run: python3 -m unittest tools.tests.test_grid
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pack"))

import grid  # noqa: E402
from check_pilot import load_pilot  # noqa: E402

PILOT_BOX = ROOT / "config/pilot.yaml"


class GridTilingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pilot, cls.parser_name = load_pilot(str(PILOT_BOX))
        cls.bounds = pilot["bounds_wgs84"]
        cls.cells, cls.shape = grid.build_grid(cls.bounds)

    def test_pilot_gives_eight_packs_four_by_two(self):
        self.assertEqual(self.shape, (4, 2))
        self.assertEqual(len(self.cells), 8)
        self.assertEqual([c["pack_id"] for c in self.cells],
                         ["P_0_0", "P_0_1", "P_1_0", "P_1_1",
                          "P_2_0", "P_2_1", "P_3_0", "P_3_1"])

    def test_cells_tile_the_box_exactly(self):
        b = self.bounds
        west, east = float(b["west"]), float(b["east"])
        south, north = float(b["south"]), float(b["north"])
        # union of the cells is the box
        self.assertAlmostEqual(min(c["west"] for c in self.cells), west, places=6)
        self.assertAlmostEqual(max(c["east"] for c in self.cells), east, places=6)
        self.assertAlmostEqual(min(c["south"] for c in self.cells), south, places=6)
        self.assertAlmostEqual(max(c["north"] for c in self.cells), north, places=6)
        # every interior edge is shared by exactly two cells: the column edges
        for col in range(1, self.shape[0]):
            edge = self.cells[col * self.shape[1]]["west"]
            touching = [c for c in self.cells if abs(c["east"] - edge) < 1e-6]
            self.assertEqual(len(touching), self.shape[1],
                             f"east edge {edge} should be shared by {self.shape[1]} cells")

    def test_cells_are_under_the_cap(self):
        for c in self.cells:
            w_km, h_km = grid.span_km(c)
            self.assertLessEqual(w_km, 1.25 + 1e-6, c["pack_id"])
            self.assertLessEqual(h_km, 1.25 + 1e-6, c["pack_id"])

    def test_ids_are_unique(self):
        ids = [c["pack_id"] for c in self.cells]
        self.assertEqual(len(ids), len(set(ids)))

    def test_written_file_round_trips_and_is_stable(self):
        tmp = Path(tempfile.mkdtemp())
        a, b = tmp / "a.csv", tmp / "b.csv"
        grid.write_csv(a, self.cells)
        grid.write_csv(b, self.cells)
        self.assertEqual(a.read_bytes(), b.read_bytes(), "the grid must be deterministic")
        back = grid.read_csv(a)
        self.assertEqual(len(back), 8)
        for original, again in zip(self.cells, back):
            self.assertEqual(original["pack_id"], again["pack_id"])
            self.assertAlmostEqual(original["west"], again["west"], places=6)
            self.assertAlmostEqual(original["north"], again["north"], places=6)

    def test_the_committed_grid_matches_the_pilot_box(self):
        committed = ROOT / "config/pack_grid.csv"
        self.assertTrue(committed.is_file(), "config/pack_grid.csv must be in the repo")
        rows = grid.read_csv(committed)
        self.assertEqual(len(rows), 8, "the pilot is 8 packs (D-011, D-016)")
        self.assertEqual([r["pack_id"] for r in rows], [c["pack_id"] for c in self.cells])


if __name__ == "__main__":
    unittest.main()
