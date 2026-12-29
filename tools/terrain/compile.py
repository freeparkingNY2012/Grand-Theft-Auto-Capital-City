#!/usr/bin/env python3
"""Compile the pilot DEM into DTM1 height tiles (step 5.3.1).

Reads the DEMR1 clip written on the runner by tools/terrain/extract_dem.py,
cuts it into the tiles of config/terrain_grid.csv, and writes one
out/terrain/pilot/<tile_id>.dtm per tile through tools/terrain/dem.py (which
uses tools/terrain/dtm.py). Each tile's EPSG:32618 bounds in millimetres come
from tools/fuse/utm.py, so a tile can be placed without its neighbours.

Standard library only.

Usage:
    python3 tools/terrain/compile.py --pilot
    python3 tools/terrain/compile.py --dem data/clean/pilot_dem.json \
        --grid config/terrain_grid.csv --out-dir out/terrain/pilot

Prints how many tiles it wrote and the min/max height over all valid posts
(metres). Exit 2 if the DEM clip is missing; the clip only exists on the
data runner (see docs/STATUS.md).
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fuse"))

import dem  # noqa: E402
import dtm  # noqa: E402
from utm import to_utm18n_mm  # noqa: E402

PILOT_DEM = "data/clean/pilot_dem.json"
PILOT_GRID = "config/terrain_grid.csv"
PILOT_OUT = "out/terrain/pilot"


def read_grid(path: Path):
    """Yield (tile_id, bounds_wgs84) for every row of the terrain grid CSV."""
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            bounds = {k: float(row[k]) for k in ("west", "south", "east", "north")}
            yield row["tile_id"], bounds


def bounds_mm(bounds: dict) -> dict:
    """WGS84 box corners -> EPSG:32618 millimetres (west/east/south/north)."""
    west_e, south_n = to_utm18n_mm(bounds["west"], bounds["south"])
    east_e, north_n = to_utm18n_mm(bounds["east"], bounds["north"])
    return {
        "west": min(west_e, east_e),
        "east": max(west_e, east_e),
        "south": min(south_n, north_n),
        "north": max(south_n, north_n),
    }


def compile_tiles(dem_path: Path, grid_path: Path, out_dir: Path) -> tuple[int, float, float]:
    loaded = dem.load_dem(dem_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    lo = None
    hi = None
    for tile_id, bounds in read_grid(grid_path):
        out = out_dir / f"{tile_id}.dtm"
        dem.write_dem_tile(out, loaded, tile_id, bounds, bounds_mm(bounds))
        tile = dtm.read_tile(out)
        for row in tile["samples"]:
            for v in row:
                if v == dtm.NODATA:
                    continue
                lo = v if lo is None else min(lo, v)
                hi = v if hi is None else max(hi, v)
        count += 1
    if lo is None:
        raise SystemExit("compile: every post in every tile is nodata")
    return count, lo / 10.0, hi / 10.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pilot", action="store_true", help="use the pilot DEM, grid and output paths")
    ap.add_argument("--dem", default=PILOT_DEM)
    ap.add_argument("--grid", default=PILOT_GRID)
    ap.add_argument("--out-dir", default=PILOT_OUT)
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(f"compile: no clipped DEM at {dem_path} (step 5.2.2 writes it on the runner)", file=sys.stderr)
        return 2
    count, lo, hi = compile_tiles(dem_path, Path(args.grid), Path(args.out_dir))
    print(f"compile: wrote {count} DTM1 tiles to {args.out_dir}; height range {lo:.1f} m .. {hi:.1f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
