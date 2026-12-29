#!/usr/bin/env python3
"""Compile the pilot DEM into DTM1 tiles (step 5.3.1).

Reads data/clean/pilot_dem.json (DEMR1 from the runner, step 5.2.2)
through tools/terrain/dem.py, cuts it into the tiles of
config/terrain_grid.csv, and writes out/terrain/pilot/<tile_id>.dtm
through tools/terrain/dtm.py. Prints the tile count and the height
range over the written samples.

Usage: python3 tools/terrain/compile.py --pilot
Exit 2 with a needs-data message when the DEM JSON is absent.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dem  # noqa: E402
import dtm  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="compile the pilot tiles (default paths)")
    ap.add_argument("--dem", default=str(dem.DEFAULT_DEM))
    ap.add_argument("--grid", default=str(dem.DEFAULT_GRID))
    ap.add_argument("--out-dir", default=str(ROOT / "out" / "terrain" / "pilot"))
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.exists():
        print(f"compile: no {dem_path}; build it first (step 5.2.2 on the runner)", file=sys.stderr)
        return 2
    dem_data = dem.load_dem(dem_path)
    source = str(dem_data.get("source", "usgs_dem"))
    out_dir = Path(args.out_dir)
    written = 0
    low = high = None
    nodata_count = 0
    with Path(args.grid).open(newline="") as fh:
        for row in csv.DictReader(fh):
            bounds = {k: float(row[k]) for k in ("west", "south", "east", "north")}
            header = dem.write_dem_tile(dem_data, row["tile_id"], bounds,
                                        out_dir / f"{row['tile_id']}.dtm", source=source)
            written += 1
            tile = dtm.read_tile(out_dir / f"{row['tile_id']}.dtm")
            for line in tile["samples"]:
                for value in line:
                    if value == dtm.NODATA:
                        nodata_count += 1
                    else:
                        low = value if low is None else min(low, value)
                        high = value if high is None else max(high, value)
    range_m = (low / 10.0, high / 10.0) if low is not None else (None, None)
    print(f"compiled {written} DTM1 tiles -> {out_dir} height_m={range_m[0]}..{range_m[1]} nodata={nodata_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
