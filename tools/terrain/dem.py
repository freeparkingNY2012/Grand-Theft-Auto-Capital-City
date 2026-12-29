#!/usr/bin/env python3
"""Read the clipped DEM (DEMR1 JSON, step 5.2.2) into a DTM1 tile (step 5.2.3).

The clip written by `tools/terrain/extract_dem.py` is one JSON file: a header
plus `samples_b64`, base64 of little-endian float32 metres, row-major with row
0 at the SOUTH edge (the DTM1 order). This module reads that with the standard
library only and produces DTM1 sample grids, the same shape `tools/terrain/
dtm.py` writes.

    dem = load_dem("data/clean/pilot_dem.json")
    samples, valid = resample_tile(dem, bounds_wgs84, columns=33, rows=33)
    header = dtm.write_tile(path, tile_id, samples, bounds_wgs84, bounds_mm, post_m, "usgs_dem")

Bilinear resampling is used for a post that falls between source samples; a
post whose four neighbours include nodata becomes the DTM1 nodata value
(`-32768`), never a partly-invented height. Heights are converted from metres
to decimetres with `round()`, so a plain ramp gives exact integers.

Usage (one tile from the clip):
    python3 tools/terrain/dem.py --tile T_3_1 --grid config/terrain_grid.csv \
        --dem data/clean/pilot_dem.json --out out/terrain/pilot/T_3_1.dtm
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dtm  # noqa: E402
import utm  # noqa: E402

FORMAT = "DEMR1"
NODATA = dtm.NODATA  # -32768
DEFAULT_DEM = ROOT / "data/clean/pilot_dem.json"
DEFAULT_GRID = ROOT / "config/terrain_grid.csv"
DEFAULT_OUT = ROOT / "out/terrain/pilot"


def load_dem(path) -> dict:
    """Read a DEMR1 clip. Returns {"header": dict, "columns", "rows", "samples"}.

    `samples` is a flat list of floats in metres, row-major, row 0 south (the
    order `extract_dem.py` wrote). Raises ValueError on a format or length
    mismatch rather than returning a half-read grid.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != FORMAT:
        raise ValueError(f"{path}: format is {data.get('format')!r}, not {FORMAT!r}")
    columns = int(data["columns"])
    rows = int(data["rows"])
    if columns <= 0 or rows <= 0:
        raise ValueError(f"{path}: bad grid {columns}x{rows}")
    body = base64.b64decode(data["samples_b64"])
    if len(body) != columns * rows * 4:
        raise ValueError(
            f"{path}: samples_b64 decodes to {len(body)} bytes, expected {columns * rows * 4}")
    samples = list(struct.unpack(f"<{columns * rows}f", body))
    header = {k: v for k, v in data.items() if k != "samples_b64"}
    return {"header": header, "columns": columns, "rows": rows, "samples": samples}


def _sample_at(dem: dict, fcol: float, frow: float) -> float | None:
    """Bilinear value at fractional (col, row), or None if any corner is nodata.

    Fractional indices outside the grid are clamped, so a box edge exactly on
    the last column still reads a value; the clip already snapped out to whole
    pixels, so the tile posts lie inside the clip except for rounding.
    """
    columns = int(dem["columns"])
    rows = int(dem["rows"])
    samples = dem["samples"]
    nodata = dem["header"].get("nodata", -9999.0)
    # A post that lands on a source centre should read that sample alone, not
    # blend it with its neighbour: 1.0000000000003 must mean 1.0, not 1 + eps
    # (which would pull in a nodata neighbour and poison a good post).
    if abs(fcol - round(fcol)) < 1e-6:
        fcol = float(round(fcol))
    if abs(frow - round(frow)) < 1e-6:
        frow = float(round(frow))
    if fcol < -0.5 or frow < -0.5 or fcol > float(columns) - 0.5 or frow > float(rows) - 0.5:
        # clearly outside the clip: no invented heights at the edges
        return None
    fcol = min(max(fcol, 0.0), float(columns - 1))
    frow = min(max(frow, 0.0), float(rows - 1))
    c0 = int(math.floor(fcol))
    r0 = int(math.floor(frow))
    c1 = min(c0 + 1, columns - 1)
    r1 = min(r0 + 1, rows - 1)
    tx = fcol - c0
    ty = frow - r0
    corners = (
        (samples[r0 * columns + c0], (1 - tx) * (1 - ty)),
        (samples[r0 * columns + c1], tx * (1 - ty)),
        (samples[r1 * columns + c0], (1 - tx) * ty),
        (samples[r1 * columns + c1], tx * ty),
    )
    value = 0.0
    for sample, weight in corners:
        if sample == nodata or not math.isfinite(sample):
            return None
        value += sample * weight
    return value


def resample_tile(dem: dict, bounds_wgs84: dict, columns: int = 33, rows: int = 33):
    """Resample the DEM onto a `columns x rows` post grid over `bounds_wgs84`.

    Returns (samples, valid): samples[row][col] as ints in decimetres (row 0
    south, col 0 west), and how many posts got a real height. A post outside
    the DEM's own bounds or on nodata samples is `-32768`.
    """
    bounds = dem["header"].get("bounds_wgs84") or {}
    dw = float(bounds.get("west", 0.0))
    de = float(bounds.get("east", 0.0))
    ds = float(bounds.get("south", 0.0))
    dn = float(bounds.get("north", 0.0))
    src_cols = int(dem["columns"])
    src_rows = int(dem["rows"])
    span_w = de - dw
    span_n = dn - ds
    if span_w <= 0 or span_n <= 0:
        raise ValueError("the DEM header has no usable bounds_wgs84")
    # The clip's bounds are pixel EDGES and its samples are pixel CENTRES, so
    # column k sits at dw + (k + 0.5) * step and the fractional index of a
    # longitude is (lon - dw) / step - 0.5.
    step_lon = span_w / src_cols
    step_lat = span_n / src_rows
    tile_w = float(bounds_wgs84["west"])
    tile_e = float(bounds_wgs84["east"])
    tile_s = float(bounds_wgs84["south"])
    tile_n = float(bounds_wgs84["north"])
    post_lon = (tile_e - tile_w) / max(1, columns - 1)
    post_lat = (tile_n - tile_s) / max(1, rows - 1)
    samples = []
    valid = 0
    for row in range(rows):
        lat = tile_s + row * post_lat
        frow = (lat - ds) / step_lat - 0.5
        out_row = []
        for col in range(columns):
            lon = tile_w + col * post_lon
            fcol = (lon - dw) / step_lon - 0.5
            height = _sample_at(dem, fcol, frow)
            if height is None:
                out_row.append(NODATA)
            else:
                out_row.append(int(round(height * 10.0)))
                valid += 1
        samples.append(out_row)
    return samples, valid


def bounds_mm_for(bounds_wgs84: dict) -> dict:
    """EPSG:32618 millimetre bounding box of the tile, four corners projected."""
    corners = [
        utm.to_utm18n_mm(float(bounds_wgs84["west"]), float(bounds_wgs84["south"])),
        utm.to_utm18n_mm(float(bounds_wgs84["east"]), float(bounds_wgs84["south"])),
        utm.to_utm18n_mm(float(bounds_wgs84["west"]), float(bounds_wgs84["north"])),
        utm.to_utm18n_mm(float(bounds_wgs84["east"]), float(bounds_wgs84["north"])),
    ]
    return {
        "west": min(x for x, _ in corners),
        "east": max(x for x, _ in corners),
        "south": min(y for _, y in corners),
        "north": max(y for _, y in corners),
    }


def read_grid(path) -> dict:
    """config/terrain_grid.csv -> {tile_id: {"west", "east", "south", "north"}}."""
    grid = {}
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].startswith("tile_id"):
        raise ValueError(f"{path}: no tile_id header row")
    for line in lines[1:]:
        if not line.strip():
            continue
        tile_id, west, south, east, north = line.split(",")[:5]
        grid[tile_id] = {"west": float(west), "south": float(south),
                         "east": float(east), "north": float(north)}
    return grid


def post_spacing_m(bounds_wgs84: dict, columns: int, rows: int) -> float:
    """Real post spacing in metres for a tile's bounds (mean of the two axes)."""
    lat_mid = (float(bounds_wgs84["south"]) + float(bounds_wgs84["north"])) / 2.0
    dlon = (float(bounds_wgs84["east"]) - float(bounds_wgs84["west"])) / max(1, columns - 1)
    dlat = (float(bounds_wgs84["north"]) - float(bounds_wgs84["south"])) / max(1, rows - 1)
    east_west = dlon * 111320.0 * math.cos(math.radians(lat_mid))
    north_south = dlat * 110574.0
    return round((east_west + north_south) / 2.0, 3)


def make_tile(dem: dict, tile_id: str, bounds_wgs84: dict, columns: int = 33, rows: int = 33) -> dict:
    """Build the samples and header fields for one DTM1 tile from a DEMR1 clip."""
    samples, valid = resample_tile(dem, bounds_wgs84, columns, rows)
    header = {
        "tile_id": tile_id,
        "bounds_wgs84": {k: float(bounds_wgs84[k]) for k in ("west", "east", "south", "north")},
        "bounds_mm": bounds_mm_for(bounds_wgs84),
        "post_m": post_spacing_m(bounds_wgs84, columns, rows),
        "source": str(dem["header"].get("source", "usgs_dem")),
        "samples": samples,
        "valid": valid,
        "columns": columns,
        "rows": rows,
    }
    return header


def write_tile_from_dem(dem: dict, tile_id: str, bounds_wgs84: dict, path,
                        columns: int = 33, rows: int = 33) -> dict:
    """Resample one tile and write it as a DTM1 file. Returns the written header."""
    tile = make_tile(dem, tile_id, bounds_wgs84, columns, rows)
    written = dtm.write_tile(
        path, tile_id, tile["samples"], tile["bounds_wgs84"], tile["bounds_mm"],
        tile["post_m"], tile["source"],
        extra_header={"dem_source_sha256": dem["header"].get("source_sha256", "")},
    )
    return {"written": written, "valid": tile["valid"], "columns": columns, "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dem", default=str(DEFAULT_DEM))
    ap.add_argument("--grid", default=str(DEFAULT_GRID))
    ap.add_argument("--tile", default=None, help="tile id to write (default: every tile in the grid)")
    ap.add_argument("--out", default=None, help="output .dtm path (with --tile) or directory")
    ap.add_argument("--columns", type=int, default=33)
    ap.add_argument("--rows", type=int, default=33)
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(f"dem: no clipped DEM at {dem_path} (run tools/terrain/extract_dem.py on the runner first)",
              file=sys.stderr)
        return 2
    dem = load_dem(dem_path)
    grid = read_grid(args.grid)

    if args.tile:
        if args.tile not in grid:
            print(f"dem: tile {args.tile} is not in {args.grid}", file=sys.stderr)
            return 2
        out = Path(args.out) if args.out else DEFAULT_OUT / f"{args.tile}.dtm"
        if out.suffix != ".dtm":
            out = out / f"{args.tile}.dtm"
        result = write_tile_from_dem(dem, args.tile, grid[args.tile], out, args.columns, args.rows)
        written = result["written"]
        heights = [v for row in dtm.read_tile(out)["samples"] for v in row if v != NODATA]
        low = f"{min(heights) / 10.0:.1f}" if heights else "n/a"
        high = f"{max(heights) / 10.0:.1f}" if heights else "n/a"
        print(f"dem: wrote {out} ({written['columns']}x{written['rows']}, valid {result['valid']} posts, "
              f"post_m {written['post_m']}, heights {low}..{high} m)")
        return 0

    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    total_valid = 0
    for tile_id in sorted(grid):
        path = out_dir / f"{tile_id}.dtm"
        result = write_tile_from_dem(dem, tile_id, grid[tile_id], path, args.columns, args.rows)
        total_valid += result["valid"]
        print(f"dem: {tile_id} -> {path} (valid {result['valid']} of {args.columns * args.rows} posts)")
    print(f"dem: wrote {len(grid)} tiles to {out_dir}, {total_valid} valid posts in total")
    return 0


if __name__ == "__main__":
    sys.exit(main())
