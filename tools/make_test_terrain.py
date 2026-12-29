#!/usr/bin/env python3
"""Write the deterministic DTM1 fixture tile used by TerrainTest (5.3.2).

Synthetic on purpose (D-016): a 33x33 ramp rising eastward with a gaussian
pit, in decimetres, source "PROC". Bounds are the real T_0_0 cell from
config/terrain_grid.csv so the GDScript reader's bounds_mm/post_m handling
is exercised against production-shaped values; the heights are not real
terrain. Written to out/terrain/test/, which is git-ignored, rebuilt on
demand like the DCP1 fixture pack.

Usage: python3 tools/make_test_terrain.py
"""

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dtm  # noqa: E402
import utm  # noqa: E402

OUT = ROOT / "out" / "terrain" / "test" / "T_0_0.dtm"
COLUMNS = ROWS = 33


def main() -> int:
    with open(ROOT / "config" / "terrain_grid.csv", newline="", encoding="utf-8") as fh:
        row = next(r for r in csv.DictReader(fh) if r["tile_id"] == "T_0_0")
    west, south = float(row["west"]), float(row["south"])
    east, north = float(row["east"]), float(row["north"])
    mid_lat = math.radians((south + north) / 2.0)
    width_m = math.radians(east - west) * 6371008.8 * math.cos(mid_lat)
    post_m = width_m / (COLUMNS - 1)

    samples = []
    for r in range(ROWS):
        line = []
        for c in range(COLUMNS):
            e_m = c * post_m
            n_m = r * post_m
            dx, dn = e_m - 0.4 * width_m, n_m - 0.4 * width_m
            height_m = e_m * 0.05 - 8.0 * math.exp(-(dx * dx + dn * dn) / (2 * 32 * 32))
            line.append(int(round(height_m * 10.0)))
        samples.append(line)

    bounds_wgs84 = {"west": west, "east": east, "south": south, "north": north}
    corners = [utm.to_utm18n_mm(lon, lat)
               for lon in (west, east) for lat in (south, north)]
    bounds_mm = {
        "west": min(c[0] for c in corners), "east": max(c[0] for c in corners),
        "south": min(c[1] for c in corners), "north": max(c[1] for c in corners),
    }
    header = dtm.write_tile(OUT, "T_0_0", samples, bounds_wgs84, bounds_mm,
                            post_m, source="PROC")
    flat = [v for line in samples for v in line]
    print(f"terrain fixture: {OUT} {COLUMNS}x{ROWS} post_m={post_m:.3f} "
          f"range_dm={min(flat)}..{max(flat)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
