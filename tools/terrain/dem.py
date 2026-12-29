#!/usr/bin/env python3
"""Read the clipped DEM (DEMR1) into DTM1 tile samples (step 5.2.3).

The runner clip (step 5.2.2, tools/terrain/extract_dem.py) writes plain JSON:
little-endian float32 heights in metres, base64 in `samples_b64`, rows stored
south to north, `nodata` marking holes, and `bounds_wgs84` snapped out to
whole source pixels. This reader is standard library only: it decodes that
JSON, bilinearly resamples it onto one DTM1 tile's posts (33 x 33 by default,
docs/tech/TERRAIN.md), and converts metres to decimetres. A post whose
bilinear stencil touches nodata, or that falls outside the DEM sample centres,
comes out as DTM1 nodata (-32768).

    dem     = load_dem("data/clean/pilot_dem.json")
    samples = tile_samples(dem, bounds_wgs84)          # [[dm, ...], ...], row 0 south
    header  = write_dem_tile(path, dem, "T_3_1", bounds_wgs84, bounds_mm, post_m)

The GeoTIFF-to-DEMR1 decode needs rasterio on the runner (decision D-044);
everything from DEMR1 onward is stdlib, so the resample is testable here on a
small fixture.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dtm  # noqa: E402

DEM_FORMAT = "DEMR1"
DEFAULT_COLUMNS = 33
DEFAULT_ROWS = 33
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def load_dem(path):
    """Load one DEMR1 JSON clip. Returns {"header": dict, "samples": [[m, ...]]}.

    Samples are float metres, row 0 at the south edge, as written by
    extract_dem.py. Raises ValueError on anything that is not a well-formed
    DEMR1 little-endian float32 clip.
    """
    header = json.loads(Path(path).read_text(encoding="utf-8"))
    if header.get("format") != DEM_FORMAT:
        raise ValueError(f"{path}: not a {DEM_FORMAT} clip (format={header.get('format')!r})")
    if header.get("sample_type") != "float32":
        raise ValueError(f"{path}: sample_type {header.get('sample_type')!r} is not float32")
    if header.get("byte_order") != "little":
        raise ValueError(f"{path}: byte_order {header.get('byte_order')!r} is not little")
    if header.get("row_order") != "south_to_north":
        raise ValueError(f"{path}: row_order {header.get('row_order')!r} is not south_to_north")
    columns = int(header.get("columns", 0))
    rows = int(header.get("rows", 0))
    if columns <= 0 or rows <= 0:
        raise ValueError(f"{path}: columns/rows must be positive, got {columns}x{rows}")
    bounds = header.get("bounds_wgs84") or {}
    for key in ("west", "east", "south", "north"):
        if key not in bounds:
            raise ValueError(f"{path}: bounds_wgs84 is missing {key!r}")
    body = base64.b64decode(header.get("samples_b64", ""), validate=True)
    expected = columns * rows * 4
    if len(body) != expected:
        raise ValueError(
            f"{path}: samples_b64 decodes to {len(body)} bytes, {columns}x{rows} float32 needs {expected}"
        )
    flat = struct.unpack(f"<{columns * rows}f", body)
    samples = [list(flat[r * columns:(r + 1) * columns]) for r in range(rows)]
    return {"header": header, "samples": samples}


def _axis(u: float, count: int):
    """Bilinear stencil on one axis: (index0, index1, fraction) for count samples."""
    if count == 1:
        return 0, 0, 0.0
    u = min(max(u, 0.0), count - 1.0)
    i0 = min(int(math.floor(u)), count - 2)
    return i0, i0 + 1, u - i0


def _valid(value: float, nodata: float) -> bool:
    return value != nodata and math.isfinite(value)


def _to_dm(metres: float) -> int:
    """Metres to decimetres, round half away from zero, clamped inside int16.

    The clamp stops at 32767 so a valid sample can never collide with the
    DTM1 nodata value -32768.
    """
    dm = int(math.floor(abs(metres) * 10.0 + 0.5))
    if metres < 0:
        dm = -dm
    return max(-32767, min(32767, dm))


def bilinear_at(dem: dict, lon: float, lat: float):
    """Bilinear height in metres at (lon, lat), or None where there is no data.

    DEM samples are raster cells: sample (col, row) sits at the centre of its
    cell, west + (col + 0.5) * post_lon_deg, south + (row + 0.5) * post_lat_deg
    (row 0 south, the DEMR1 order). A point outside the outermost centres, or
    whose four stencil cells include a nodata/non-finite sample, is no data.
    """
    header = dem["header"]
    samples = dem["samples"]
    bounds = header["bounds_wgs84"]
    columns = len(samples[0]) if samples else 0
    rows = len(samples)
    if columns == 0 or rows == 0:
        return None
    post_lon = float(header.get("post_lon_deg") or (bounds["east"] - bounds["west"]) / columns)
    post_lat = float(header.get("post_lat_deg") or (bounds["north"] - bounds["south"]) / rows)
    if post_lon <= 0.0 or post_lat <= 0.0:
        raise ValueError("DEM post spacing must be positive")
    nodata = float(header.get("nodata", -9999.0))

    u = (lon - (bounds["west"] + 0.5 * post_lon)) / post_lon
    v = (lat - (bounds["south"] + 0.5 * post_lat)) / post_lat
    eps = 1e-9
    if u < -eps or v < -eps or u > columns - 1 + eps or v > rows - 1 + eps:
        return None
    c0, c1, fu = _axis(u, columns)
    r0, r1, fv = _axis(v, rows)
    corners = (
        (samples[r0][c0], (1.0 - fu) * (1.0 - fv)),
        (samples[r0][c1], fu * (1.0 - fv)),
        (samples[r1][c0], (1.0 - fu) * fv),
        (samples[r1][c1], fu * fv),
    )
    # Only corners that actually contribute may veto the post: at an exact
    # sample centre the other three corners carry zero weight.
    if any(weight > 0.0 and not _valid(value, nodata) for value, weight in corners):
        return None
    return sum(float(value) * weight for value, weight in corners)


def tile_post_m(bounds_wgs84: dict, columns: int, rows: int) -> float:
    """Mean real post spacing (m) of a tile cell: east-west and north-south averaged."""
    lat_mid = (float(bounds_wgs84["south"]) + float(bounds_wgs84["north"])) / 2.0
    width_m = (bounds_wgs84["east"] - bounds_wgs84["west"]) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    height_m = (bounds_wgs84["north"] - bounds_wgs84["south"]) * M_PER_DEG_LAT
    spacings = []
    if columns > 1:
        spacings.append(width_m / (columns - 1))
    if rows > 1:
        spacings.append(height_m / (rows - 1))
    return sum(spacings) / len(spacings) if spacings else 0.0


def tile_samples(dem: dict, bounds_wgs84: dict, columns: int = DEFAULT_COLUMNS, rows: int = DEFAULT_ROWS):
    """Resample the DEM onto one tile's posts. Returns [[dm, ...], ...], row 0 south.

    Posts sit on the tile bounds edges inclusive (docs/tech/TERRAIN.md), so
    neighbouring tiles share edge posts. No-data posts come out -32768.
    """
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    if not (west < east and south < north):
        raise ValueError(f"tile bounds are not a box: {bounds_wgs84}")
    if columns < 1 or rows < 1:
        raise ValueError(f"a tile needs at least one post, got {columns}x{rows}")
    out = []
    for r in range(rows):
        lat = south if rows == 1 else south + (north - south) * (r / (rows - 1))
        row = []
        for c in range(columns):
            lon = west if columns == 1 else west + (east - west) * (c / (columns - 1))
            metres = bilinear_at(dem, lon, lat)
            row.append(dtm.NODATA if metres is None else _to_dm(metres))
        out.append(row)
    return out


def write_dem_tile(path, dem: dict, tile_id: str, bounds_wgs84: dict, bounds_mm=None,
                   post_m: float = None, source: str = None,
                   columns: int = DEFAULT_COLUMNS, rows: int = DEFAULT_ROWS) -> dict:
    """Resample `dem` onto one DTM1 tile and write it with dtm.write_tile.

    Returns the DTM1 header. `source` defaults to the DEM clip's own source
    (usgs_dem), so the tile records where its heights came from.
    """
    samples = tile_samples(dem, bounds_wgs84, columns, rows)
    if post_m is None:
        post_m = tile_post_m(bounds_wgs84, columns, rows)
    if source is None:
        source = str(dem["header"].get("source", "usgs_dem"))
    return dtm.write_tile(path, tile_id, samples, bounds_wgs84, bounds_mm, post_m, source)


def _tile_bounds(grid_path: Path, tile_id: str) -> dict:
    with grid_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["tile_id"] == tile_id:
                return {k: float(row[k]) for k in ("west", "south", "east", "north")}
    raise SystemExit(f"tile {tile_id!r} is not in {grid_path}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dem", default="data/clean/pilot_dem.json", help="DEMR1 clip from extract_dem.py")
    ap.add_argument("--tile", required=True, help="tile id in the grid, e.g. T_3_1")
    ap.add_argument("--grid", default="config/terrain_grid.csv")
    ap.add_argument("--out", required=True, help="DTM1 file to write")
    ap.add_argument("--bounds-mm", default=None,
                    help="EPSG:32618 bounds as west,east,south,north millimetres (5.3.1 supplies these)")
    ap.add_argument("--columns", type=int, default=DEFAULT_COLUMNS)
    ap.add_argument("--rows", type=int, default=DEFAULT_ROWS)
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(f"dem: no clipped DEM at {dem_path} (step 5.2.2 writes it on the runner)", file=sys.stderr)
        return 2
    dem = load_dem(dem_path)
    bounds = _tile_bounds(Path(args.grid), args.tile)
    bounds_mm = None
    if args.bounds_mm:
        west, east, south, north = (int(v) for v in args.bounds_mm.split(","))
        bounds_mm = {"west": west, "east": east, "south": south, "north": north}
    header = write_dem_tile(Path(args.out), dem, args.tile, bounds, bounds_mm,
                            columns=args.columns, rows=args.rows)
    print(
        f"dem: tile {args.tile} -> {args.out} ({header['columns']}x{header['rows']} posts, "
        f"post_m={header['post_m']}, source={header['source']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
