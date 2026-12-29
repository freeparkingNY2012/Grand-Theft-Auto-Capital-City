#!/usr/bin/env python3
"""Compile heights into DTM1 tiles (step 5.3.1).

Usage: python3 tools/terrain/compile.py --pilot
Reads the clipped DEM (data/clean/pilot_dem.json, DEMR1 from step 5.2.2)
and cuts it into the tiles of config/terrain_grid.csv, writing
out/terrain/pilot/<tile_id>.dtm through tools/terrain/dem.py ->
tools/terrain/dtm.py. Prints the tile count and the height range of the
valid samples (metres). Works on any DEMR1 clip: the runner's real
pilot DEM, or a labelled synthetic fixture (D-016) where no DEM exists yet.
Tile UTM bounds (bounds_mm) are the enclosing EPSG:32618 rectangle of the
tile's four corners, via tools/fuse/utm.py.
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

DEM_PATH = ROOT / "data" / "clean" / "pilot_dem.json"
GRID_PATH = ROOT / "config" / "terrain_grid.csv"
OUT_DIR = ROOT / "out" / "terrain" / "pilot"


def tile_bounds_mm(tile_bounds: dict) -> dict:
    """Enclosing UTM rectangle (mm) of the tile's four corners."""
    corners = [(tile_bounds["west"], tile_bounds["south"]),
               (tile_bounds["west"], tile_bounds["north"]),
               (tile_bounds["east"], tile_bounds["south"]),
               (tile_bounds["east"], tile_bounds["north"])]
    pts = [utm.to_utm18n_mm(float(lon), float(lat)) for lon, lat in corners]
    return {"west": min(p[0] for p in pts), "south": min(p[1] for p in pts),
            "east": max(p[0] for p in pts), "north": max(p[1] for p in pts)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="compile the pilot DEM tiles")
    ap.add_argument("--input", default=str(DEM_PATH))
    ap.add_argument("--grid", default=str(GRID_PATH))
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    args = ap.parse_args()
    if not Path(args.input).is_file():
        print(f"compile: no clipped DEM at {args.input} "
              f"(step 5.2.2 extract_dem.py writes it on the runner)", file=sys.stderr)
        return 2
    with open(args.grid, newline="", encoding="utf-8") as fh:
        grid = list(csv.DictReader(fh))
    loaded = dem.load_dem(args.input)
    nodata = float(loaded["header"].get("nodata", -9999.0))
    vals = [v for row in loaded["samples"] for v in row
            if v != nodata and math.isfinite(v)]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for row in grid:
        bounds = {k: float(row[k]) for k in ("west", "south", "east", "north")}
        dem.write_dem_tile(out_dir / f"{row['tile_id']}.dtm", loaded, row["tile_id"],
                           bounds, tile_bounds_mm(bounds))
        written += 1
    label = "synthetic fixture" if loaded["header"].get("source") == "synthetic-test-D016" else "DEM"
    print(f"compile: {written} tiles written to {args.out_dir} [{label}]")
    if vals:
        print(f"compile: height range {min(vals):.2f}..{max(vals):.2f} m "
              f"({len(vals)} valid source samples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
