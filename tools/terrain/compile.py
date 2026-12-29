#!/usr/bin/env python3
"""Compile heights into DTM1 tiles (step 5.3.1).

Reads the clipped DEM written by tools/terrain/extract_dem.py (step 5.2.2, the
DEMR1 JSON: base64 little-endian float32 metres, rows south to north) and cuts
it into the tiles listed in config/terrain_grid.csv. For each tile it builds a
33 x 33 grid of posts across the tile's WGS84 bounds, bilinear-resamples the
DEM at each post, converts metres to decimetres, and writes one DTM1 file per
tile through tools/terrain/dtm.py into out/terrain/pilot/<tile_id>.dtm.

Standard library only. The bilinear resample lives here so this step does not
depend on tools/terrain/dem.py (step 5.2.3); once that reader is on main this
file can be refactored to reuse it, but the logic is intentionally self-contained
and tested here.

Usage:
    python3 tools/terrain/compile.py --pilot
    python3 tools/terrain/compile.py --pilot --input data/clean/pilot_dem.json
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import dtm  # noqa: E402
from utm import to_utm18n  # noqa: E402

DEFAULT_INPUT = ROOT / "data/clean/pilot_dem.json"
DEFAULT_GRID = ROOT / "config/terrain_grid.csv"
DEFAULT_OUT = ROOT / "out/terrain/pilot"
DTM_POST_M = 16.0
DTM_COLS = 33
DTM_ROWS = 33
DEM_NODATA = -9999.0
DTM_NODATA = -32768


def load_dem(path: Path) -> dict:
    """Load a DEMR1 JSON file. Returns {header, grid} where grid is rows of
    floats, south to north, columns x rows."""
    with open(path, encoding="utf-8") as fh:
        header = json.load(fh)
    if header.get("format") != "DEMR1":
        raise SystemExit(f"compile: {path} is not a DEMR1 file")
    columns = int(header["columns"])
    rows = int(header["rows"])
    raw = base64.b64decode(header["samples_b64"])
    expected = columns * rows * 4
    if len(raw) != expected:
        raise SystemExit(f"compile: body {len(raw)} bytes, expected {expected}")
    values = list(struct.unpack("<%df" % (columns * rows), raw))
    grid = [values[r * columns:(r + 1) * columns] for r in range(rows)]
    return {"header": header, "grid": grid, "columns": columns, "rows": rows}


def bilinear(grid, columns, rows, x: float, y: float) -> float:
    """Bilinear sample of the DEM grid at fractional (x, y).

    x in [0, columns-1], y in [0, rows-1] (y=0 is south). Returns the metre
    height, or DEM_NODATA when outside the grid or on a nodata neighbour.
    """
    if x < 0 or y < 0 or x > columns - 1 or y > rows - 1:
        return DEM_NODATA
    x0 = int(x)
    y0 = int(y)
    x1 = min(x0 + 1, columns - 1)
    y1 = min(y0 + 1, rows - 1)
    fx = x - x0
    fy = y - y0
    v00 = grid[y0][x0]
    v10 = grid[y0][x1]
    v01 = grid[y1][x0]
    v11 = grid[y1][x1]
    if (v00 == DEM_NODATA or v10 == DEM_NODATA
            or v01 == DEM_NODATA or v11 == DEM_NODATA):
        return DEM_NODATA
    return (v00 * (1 - fx) * (1 - fy) + v10 * fx * (1 - fy)
            + v01 * (1 - fx) * fy + v11 * fx * fy)


def tile_samples(dem, tile) -> list[list[int]]:
    """Build the 33x33 decimetre sample grid for one tile."""
    grid = dem["grid"]
    columns = dem["columns"]
    rows = dem["rows"]
    b = dem["header"]["bounds_wgs84"]
    west, east = float(b["west"]), float(b["east"])
    south, north = float(b["south"]), float(b["north"])
    tw, te = float(tile["west"]), float(tile["east"])
    ts, tn = float(tile["south"]), float(tile["north"])

    out_rows: list[list[int]] = []
    for k in range(DTM_ROWS):
        # Post row k spans south..north; y_deg at post k.
        y_deg = ts + (tn - ts) * k / (DTM_ROWS - 1)
        row_vals: list[int] = []
        for j in range(DTM_COLS):
            x_deg = tw + (te - tw) * j / (DTM_COLS - 1)
            # Convert degrees to DEM grid coords.
            if east == west or north == south:
                row_vals.append(DTM_NODATA)
                continue
            gx = (x_deg - west) / (east - west) * (columns - 1)
            gy = (y_deg - south) / (north - south) * (rows - 1)
            h_m = bilinear(grid, columns, rows, gx, gy)
            if h_m == DEM_NODATA:
                row_vals.append(DTM_NODATA)
            else:
                dm = int(round(h_m * 10.0))
                dm = max(DTM_NODATA, min(32767, dm))
                row_vals.append(dm)
        out_rows.append(row_vals)
    return out_rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="compile the pilot box")
    ap.add_argument("--input", default=str(DEFAULT_INPUT))
    ap.add_argument("--grid", default=str(DEFAULT_GRID))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    if not args.pilot:
        ap.error("this step compiles the pilot box; pass --pilot")

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"compile: no DEM at {in_path}", file=sys.stderr)
        return 2
    dem = load_dem(in_path)

    with open(args.grid, encoding="utf-8") as fh:
        tiles = [row for row in csv.DictReader(fh)]
    if not tiles:
        print(f"compile: no tiles in {args.grid}", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    all_low = None
    all_high = None
    for tile in tiles:
        samples = tile_samples(dem, tile)
        tile_id = tile["tile_id"]
        b = tile
        # bounds_mm: the tile's WGS84 corners in UTM 18N millimetres.
        e_w, n_s = to_utm18n(float(b["west"]), float(b["south"]))
        e_e, n_n = to_utm18n(float(b["east"]), float(b["north"]))
        bounds_mm = {
            "west": int(round(e_w * 1000)), "east": int(round(e_e * 1000)),
            "south": int(round(n_s * 1000)), "north": int(round(n_n * 1000)),
        }
        bounds_wgs84 = {k: float(b[k]) for k in ("west", "east", "south", "north")}
        header = dtm.write_tile(
            str(out_dir / f"{tile_id}.dtm"), tile_id, samples,
            bounds_wgs84=bounds_wgs84, bounds_mm=bounds_mm,
            post_m=DTM_POST_M, source="usgs_dem",
        )
        written += 1
        for row in samples:
            for v in row:
                if v != DTM_NODATA:
                    all_low = v if all_low is None else min(all_low, v)
                    all_high = v if all_high is None else max(all_high, v)

    low_m = all_low / 10.0 if all_low is not None else None
    high_m = all_high / 10.0 if all_high is not None else None
    print(
        "compile: wrote %d DTM1 tiles -> %s (heights %.2f..%.2f m, source %s)"
        % (written, out_dir, low_m if low_m is not None else 0.0,
           high_m if high_m is not None else 0.0, dem["header"].get("source", "?"))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
