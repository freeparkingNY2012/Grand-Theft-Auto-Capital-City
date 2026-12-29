#!/usr/bin/env python3
"""Compile the pilot DEM into DTM1 terrain tiles (5.3.1).

Cuts the DEM read by tools/terrain/dem.py over the tiles of
config/terrain_grid.csv and writes out/terrain/pilot/<tile_id>.dtm through
tools/terrain/dtm.py (format: docs/tech/TERRAIN.md). Per-tile post spacing
comes from the tile's own bounds: a 512 m tile is 16.0 m posts, the pilot's
468 m cells are 14.625 m — readers must use the header's post_m.

The input DEM defaults to the DEMR1 clip data/clean/pilot_dem.json
written by step 5.2.2 on a runner (decision D-044 on main). Prints
how many tiles it wrote and the height range over all valid posts.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dem  # noqa: E402
import utm  # noqa: E402

GRID_CSV = ROOT / "config" / "terrain_grid.csv"
DEFAULT_TIF = ROOT / "data" / "clean" / "pilot_dem.json"  # DEMR1 from extract_dem.py (5.2.2)
EARTH_R = 6371008.8


def read_grid(path):
    """[(tile_id, west, south, east, north), ...] from terrain_grid.csv."""
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for rec in csv.DictReader(handle):
            rows.append((rec["tile_id"], float(rec["west"]), float(rec["south"]),
                         float(rec["east"]), float(rec["north"])))
    if not rows:
        raise ValueError(f"{path}: no tiles in grid")
    return rows


def tile_post_m(west, south, east, north, columns):
    """Post spacing in metres for one grid cell (its west-east span/32)."""
    mid_lat = math.radians((south + north) / 2.0)
    width_m = math.radians(east - west) * EARTH_R * math.cos(mid_lat)
    return width_m / (columns - 1)


def compile_tiles(grid, tiles, out_dir, columns=33, rows=33, source="usgs_dem"):
    """Write one .dtm per tile row; returns (count, min_dm, max_dm)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lo = hi = None
    written = 0
    for tile_id, west, south, east, north in tiles:
        bounds = {"west": west, "south": south, "east": east, "north": north}
        post_m = dem.tile_post_m(bounds, columns, rows)
        corners = [utm.to_utm18n_mm(lon, lat) for lon in (west, east) for lat in (south, north)]
        bounds_mm = {"west": min(c[0] for c in corners), "east": max(c[0] for c in corners),
                     "south": min(c[1] for c in corners), "north": max(c[1] for c in corners)}
        dem.write_dem_tile(out / f"{tile_id}.dtm", grid, tile_id, bounds, bounds_mm,
                           post_m=post_m, source=source, columns=columns, rows=rows)
        samples = dem.tile_samples(grid, bounds, columns, rows)
        valid = [v for row in samples for v in row if v != -32768]
        if valid:
            lo = min(valid) if lo is None else min(lo, min(valid))
            hi = max(valid) if hi is None else max(hi, max(valid))
        written += 1
    return written, lo, hi


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="compile the pilot grid (default behaviour)")
    ap.add_argument("--tif", default=str(DEFAULT_TIF))
    ap.add_argument("--grid", default=str(GRID_CSV))
    ap.add_argument("--out-dir", default=str(ROOT / "out" / "terrain" / "pilot"))
    args = ap.parse_args(argv)

    tif = Path(args.tif)
    if not tif.exists():
        print(f"compile: DEM not found at {tif} (step 5.2.2 produces it on a runner)")
        return 2
    grid = dem.load_dem(tif)
    tiles = read_grid(args.grid)
    count, lo, hi = compile_tiles(grid, tiles, args.out_dir)
    lo_m = f"{lo / 10.0:.1f}" if lo is not None else "none"
    hi_m = f"{hi / 10.0:.1f}" if hi is not None else "none"
    print(f"compile: wrote {count} tiles to {args.out_dir}; height range {lo_m}..{hi_m} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
