#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG and print min/max/mean (5.2.4).

Input is either the clipped DEM GeoTIFF (default: the `usgs_dem` file in
config/sources.yaml, data/raw/USGS_13_n39w078.tif, downloaded by step
5.2.2 on a runner) read through tools/terrain/dem.py, or a directory of
compiled DTM1 tiles (--tiles) placed by their T_<col>_<row> ids. Heights
are stretched linearly to grey between the data min and max; nodata posts
draw magenta so holes are obvious at a glance. Standard library only; the
PNG writer is tools/data/raster.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dem  # noqa: E402
import dtm  # noqa: E402
import raster  # noqa: E402

DEFAULT_TIF = "data/raw/USGS_13_n39w078.tif"
NODATA_COLOUR = (255, 0, 255)


def grid_stats(values):
    """(min, max, mean, count) over the non-nodata cells, or None if empty."""
    flat = [float(v) for row in values for v in row if v is not None]
    if not flat:
        return None
    return min(flat), max(flat), sum(flat) / len(flat), len(flat)


def draw_elevation(values, nodata_values, out_path):
    """Write values (rows north->south) as a greyscale PNG. Returns stats."""
    stats = grid_stats(
        [[None if v in nodata_values else v for v in row] for row in values]
    )
    if stats is None:
        raise ValueError("no valid elevation samples to draw")
    lo, hi, mean, _count = stats
    height = len(values)
    width = len(values[0]) if height else 0
    canvas = raster.Canvas(width, height)
    span = (hi - lo) or 1.0
    for y, row in enumerate(values):
        for x, value in enumerate(row):
            if value in nodata_values:
                canvas.set(x, y, NODATA_COLOUR)
            else:
                grey = int(round((float(value) - lo) * 255.0 / span))
                canvas.set(x, y, (grey, grey, grey))
    raster.write_png(out_path, canvas)
    return stats


def tif_values(grid):
    """DemGrid -> (values, nodata set); nodata becomes None-free sentinel use."""
    nodata = {grid.nodata} if grid.nodata is not None else set()
    return grid.values, nodata


def tile_values(tiles_dir):
    """Assemble DTM1 tiles in a directory into one north->south dm grid."""
    by_id = {}
    for path in sorted(Path(tiles_dir).glob("*.dtm")):
        tile = dtm.read_tile(path)
        header = tile["header"]
        col_s, row_s = header["tile_id"].split("_")[1:3]
        by_id[(int(col_s), int(row_s))] = tile["samples"]
    if not by_id:
        raise ValueError(f"no .dtm tiles in {tiles_dir}")
    cols = max(c for c, _ in by_id) + 1
    rows = max(r for _, r in by_id) + 1
    tile_cols = len(by_id[(0, 0)][0])
    tile_rows = len(by_id[(0, 0)])
    nodata = dtm.NODATA
    values = []
    for tile_row in range(rows - 1, -1, -1):  # PNG top row = north
        samples = by_id.get((0, tile_row))
        for r in range(tile_rows - 1, -1, -1):  # DTM1 row 0 is south
            line = []
            for tile_col in range(cols):
                tile_samples = by_id.get((tile_col, tile_row))
                if tile_samples is None:
                    line.extend([nodata] * tile_cols)
                else:
                    line.extend(tile_samples[r])
            values.append(line)
    return values, {nodata}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", help="PNG to write, e.g. out/preview/pilot_elevation.png")
    ap.add_argument("--tif", default=None, help=f"DEM GeoTIFF (default {DEFAULT_TIF})")
    ap.add_argument("--tiles", default=None, help="directory of compiled .dtm tiles instead")
    args = ap.parse_args(argv)

    if args.tiles:
        values, nodata = tile_values(args.tiles)
        unit = "dm"
    else:
        grid = dem.read_geotiff(args.tif or DEFAULT_TIF)
        values, nodata = tif_values(grid)
        unit = "m"
    lo, hi, mean, count = draw_elevation(values, nodata, args.out)
    print(f"elevation: min={lo:.2f} max={hi:.2f} mean={mean:.2f} {unit} "
          f"samples={count} picture={args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
