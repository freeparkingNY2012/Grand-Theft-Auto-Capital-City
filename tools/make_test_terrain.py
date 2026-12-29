#!/usr/bin/env python3
"""Write the deterministic DTM1 fixture tile used by TerrainTest (5.3.2).

Synthetic on purpose (D-016): a 33x33 ramp rising eastward with a gaussian
pit, in decimetres, source "PROC". Bounds are real grid cells from
config/terrain_grid.csv so the GDScript reader's bounds_mm/post_m handling
is exercised against production-shaped values; the heights are not real
terrain. The original T_0_0 fixture stays at out/terrain/test/T_0_0.dtm;
PilotStreamed gets a separate full synthetic grid at out/terrain/test/pilot/.
Everything is git-ignored and rebuilt on demand like the DCP1 fixture pack.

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
PILOT_OUT = ROOT / "out" / "terrain" / "test" / "pilot"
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
    write_pilot_fixtures()
    return 0


def write_pilot_fixtures() -> None:
    """Write a separate, deterministic DTM1 grid for PilotStreamed CI.

    The production directory is deliberately not touched. Heights use absolute
    UTM positions so neighbouring tiles form a continuous synthetic landscape;
    this is fixture data, not a substitute for the real pilot DEM.
    """
    with open(ROOT / "config" / "terrain_grid.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    prepared = []
    for row in rows:
        west, south = float(row["west"]), float(row["south"])
        east, north = float(row["east"]), float(row["north"])
        mid_lat = math.radians((south + north) / 2.0)
        width_m = math.radians(east - west) * 6371008.8 * math.cos(mid_lat)
        post_m = width_m / (COLUMNS - 1)
        bounds_wgs84 = {"west": west, "east": east, "south": south, "north": north}
        corners = [utm.to_utm18n_mm(lon, lat)
                   for lon in (west, east) for lat in (south, north)]
        bounds_mm = {
            "west": min(c[0] for c in corners), "east": max(c[0] for c in corners),
            "south": min(c[1] for c in corners), "north": max(c[1] for c in corners),
        }
        prepared.append((row["tile_id"], bounds_wgs84, bounds_mm, post_m))

    pilot_west = min(item[2]["west"] for item in prepared)
    pilot_south = min(item[2]["south"] for item in prepared)
    pilot_east = max(item[2]["east"] for item in prepared)
    pilot_north = max(item[2]["north"] for item in prepared)
    centre_e = ((pilot_east + pilot_west) * 0.5 - pilot_west) / 1000.0
    centre_n = ((pilot_north + pilot_south) * 0.5 - pilot_south) / 1000.0
    for tile_id, bounds_wgs84, bounds_mm, post_m in prepared:
        samples = []
        for r in range(ROWS):
            line = []
            north_m = (bounds_mm["south"] + (bounds_mm["north"] - bounds_mm["south"]) * r / (ROWS - 1) - pilot_south) / 1000.0
            for c in range(COLUMNS):
                east_m = (bounds_mm["west"] + (bounds_mm["east"] - bounds_mm["west"]) * c / (COLUMNS - 1) - pilot_west) / 1000.0
                dx, dn = east_m - centre_e, north_m - centre_n
                height_m = 4.0 + 0.012 * east_m + 0.008 * north_m
                height_m -= 3.0 * math.exp(-(dx * dx + dn * dn) / (2 * 180 * 180))
                line.append(int(round(height_m * 10.0)))
            samples.append(line)
        dtm.write_tile(PILOT_OUT / f"{tile_id}.dtm", tile_id, samples, bounds_wgs84,
                       bounds_mm, post_m, source="PROC")
    print(f"terrain fixture: {PILOT_OUT} {len(prepared)} tiles (synthetic, separate from out/terrain/pilot)")


if __name__ == "__main__":
    sys.exit(main())
