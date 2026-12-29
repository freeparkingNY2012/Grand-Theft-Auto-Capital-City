#!/usr/bin/env python3
"""Read the clipped DEM (DEMR1 JSON) into DTM1 tiles (step 5.2.3).

Input is `data/clean/pilot_dem.json` from `tools/terrain/extract_dem.py`:
base64 little-endian float32 metres, row-major south to north, with
`bounds_wgs84` snapped out to whole source pixels and `nodata` samples
marked by the header value. This reader is standard library only — the
GeoTIFF decoding already happened on the runner (decision D-044).

`resample_tile` bilinearly resamples the DEM onto a tile cell's
33 x 33 posts (docs/tech/TERRAIN.md), converts metres to decimetres,
and keeps nodata as -32768 (dtm.NODATA). Rules, stated once here:
sample indices are clamped to the DEM edge (a post just outside the
outermost sample centres takes the edge value), and a post is nodata
when any neighbour with non-zero bilinear weight is nodata.

Usage:
    python3 tools/terrain/dem.py --tile T_0_0
    python3 tools/terrain/dem.py --tile T_0_0 --dem data/clean/pilot_dem.json \\
        --grid config/terrain_grid.csv --out out/terrain/pilot/T_0_0.dtm
Exit 2 with a needs-data message when the DEM JSON is absent.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))
import dtm  # noqa: E402
from utm import to_utm18n_mm  # noqa: E402

DEFAULT_DEM = ROOT / "data" / "clean" / "pilot_dem.json"
DEFAULT_GRID = ROOT / "config" / "terrain_grid.csv"
TILE_COLUMNS = 33
TILE_ROWS = 33


def load_dem(path):
    """Load a DEMR1 JSON. Returns the header dict plus `samples[row][col]`
    in metres, row 0 south, nodata still marked with the header value."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != "DEMR1":
        raise ValueError(f"{path}: not a DEMR1 file (format {data.get('format')!r})")
    columns = int(data["columns"])
    rows = int(data["rows"])
    body = base64.b64decode(data["samples_b64"])
    if len(body) != columns * rows * 4:
        raise ValueError(f"{path}: sample body is {len(body)} bytes, header says {columns * rows * 4}")
    flat = struct.unpack(f"<{columns * rows}f", body)
    data = dict(data)
    data["samples"] = [list(flat[r * columns:(r + 1) * columns]) for r in range(rows)]
    return data


def _sample_at(dem, lon, lat):
    """Bilinear DEM height in metres at (lon, lat), or None for nodata."""
    bounds = dem["bounds_wgs84"]
    columns = int(dem["columns"])
    rows = int(dem["rows"])
    nodata = float(dem["nodata"])
    dx = float(dem["post_lon_deg"])
    dy = float(dem["post_lat_deg"])
    fx = (lon - (float(bounds["west"]) + 0.5 * dx)) / dx
    fy = (lat - (float(bounds["south"]) + 0.5 * dy)) / dy
    fx = min(max(fx, 0.0), columns - 1.0)
    fy = min(max(fy, 0.0), rows - 1.0)
    x0 = int(math.floor(fx))
    y0 = int(math.floor(fy))
    x1 = min(x0 + 1, columns - 1)
    y1 = min(y0 + 1, rows - 1)
    tx = fx - x0
    ty = fy - y0
    total = 0.0
    for (yy, wy) in ((y0, 1.0 - ty), (y1, ty)):
        for (xx, wx) in ((x0, 1.0 - tx), (x1, tx)):
            weight = wx * wy
            if weight == 0.0:
                continue
            value = dem["samples"][yy][xx]
            if value == nodata or not math.isfinite(value):
                return None
            total += weight * value
    return total


def resample_tile(dem, bounds_wgs84, columns=TILE_COLUMNS, rows=TILE_ROWS):
    """Resample one tile cell onto `columns` x `rows` posts.

    Returns dm samples[row][col], row 0 south, nodata as dtm.NODATA (-32768).
    """
    west = float(bounds_wgs84["west"])
    east = float(bounds_wgs84["east"])
    south = float(bounds_wgs84["south"])
    north = float(bounds_wgs84["north"])
    samples = []
    for row in range(rows):
        lat = south + (north - south) * (row / (rows - 1) if rows > 1 else 0.0)
        line = []
        for col in range(columns):
            lon = west + (east - west) * (col / (columns - 1) if columns > 1 else 0.0)
            height = _sample_at(dem, lon, lat)
            if height is None:
                line.append(dtm.NODATA)
            else:
                dm = int(round(height * 10.0))
                line.append(max(-32768, min(32767, dm)))
        samples.append(line)
    return samples


def bounds_mm(bounds_wgs84):
    west_mm, south_mm = to_utm18n_mm(float(bounds_wgs84["west"]), float(bounds_wgs84["south"]))
    east_mm, north_mm = to_utm18n_mm(float(bounds_wgs84["east"]), float(bounds_wgs84["north"]))
    return {"west": west_mm, "east": east_mm, "south": south_mm, "north": north_mm}


def write_dem_tile(dem, tile_id, bounds_wgs84, out_path, source="usgs_dem"):
    """Resample and write one DTM1 tile. Returns the written header."""
    samples = resample_tile(dem, bounds_wgs84)
    mm = bounds_mm(bounds_wgs84)
    post_m = (mm["east"] - mm["west"]) / 1000.0 / (TILE_COLUMNS - 1)
    return dtm.write_tile(
        out_path, tile_id, samples,
        bounds_wgs84=bounds_wgs84, bounds_mm=mm,
        post_m=post_m, source=source,
    )


def lookup_tile(grid_path, tile_id):
    with Path(grid_path).open(newline="") as fh:
        for row in csv.DictReader(fh):
            if row["tile_id"] == tile_id:
                return {k: float(row[k]) for k in ("west", "south", "east", "north")}
    raise ValueError(f"tile {tile_id!r} not in {grid_path}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tile", required=True, help="tile id from the terrain grid, e.g. T_0_0")
    ap.add_argument("--dem", default=str(DEFAULT_DEM))
    ap.add_argument("--grid", default=str(DEFAULT_GRID))
    ap.add_argument("--out", default=None, help="default out/terrain/pilot/<tile_id>.dtm")
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.exists():
        print(f"dem: no {dem_path}; build it first (step 5.2.2 on the runner)", file=sys.stderr)
        return 2
    dem = load_dem(dem_path)
    bounds = lookup_tile(args.grid, args.tile)
    out = Path(args.out) if args.out else ROOT / "out" / "terrain" / "pilot" / f"{args.tile}.dtm"
    header = write_dem_tile(dem, args.tile, bounds, out, source=str(dem.get("source", "usgs_dem")))
    valid = [v for row in resample_tile(dem, bounds) for v in row if v != dtm.NODATA]
    print(f"dem: wrote {out} tile={args.tile} valid={len(valid)} "
          f"min_dm={min(valid) if valid else None} max_dm={max(valid) if valid else None}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
