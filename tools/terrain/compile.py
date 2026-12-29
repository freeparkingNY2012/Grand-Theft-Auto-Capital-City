#!/usr/bin/env python3
"""Compile heights into DTM1 tiles (step 5.3.1).

Usage: python3 tools/terrain/compile.py --pilot
Reads the clipped DEM (data/clean/pilot_dem.json, DEMR1 from step 5.2.2)
and cuts it into the tiles of config/terrain_grid.csv, writing
out/terrain/pilot/<tile_id>.dtm through tools/terrain/dem.py ->
tools/terrain/dtm.py. Prints the tile count and the height range of the
valid samples (decimetres). Works on any DEMR1 clip: the runner's real
pilot DEM, or a labelled synthetic fixture (D-016) where no DEM exists yet.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dem  # noqa: E402
import dtm  # noqa: E402

DEM_PATH = ROOT / "data" / "clean" / "pilot_dem.json"
GRID_PATH = ROOT / "config" / "terrain_grid.csv"
OUT_DIR = ROOT / "out" / "terrain" / "pilot"


def main() -> int:
    ap = argparse.ArgumentParser(description=__json__ if False else __doc__)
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
    # Height range over valid source samples, in metres.
    nodata = float(loaded["header"].get("nodata", -9999.0))
    import math
    vals = [v for row in loaded["samples_m"] for v in row
            if v != nodata and math.isfinite(v)]
    written = 0
    for row in grid:
        bounds = {k: float(row[k]) for k in ("west", "south", "east", "north")}
        dem.dem_to_tile(args.input, row["tile_id"], bounds,
                        Path(args.out_dir) / f"{row['tile_id']}.dtm")
        written += 1
    label = "synthetic fixture" if loaded["header"].get("source") == "synthetic-test-D016" else "DEM"
    print(f"compile: {written} tiles written to {args.out_dir} [{label}]")
    if vals:
        print(f"compile: height range {min(vals):.2f}..{max(vals):.2f} m "
              f"({len(vals)} valid source samples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
