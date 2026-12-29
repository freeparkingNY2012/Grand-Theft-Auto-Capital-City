#!/usr/bin/env python3
"""DEM reader: clipped DEMR1 JSON to DTM1 tile samples (step 5.2.3).

Reads the file that tools/terrain/extract_dem.py writes (format DEMR1: a JSON
header line plus base64 little-endian float32 metres, rows south to north) with
the Python standard library only. Decision D-044 keeps the GeoTIFF decoder on
the runner; this reader needs no decoder.

For one tile it bilinearly resamples the DEM onto the 33 x 33 DTM1 posts that
cover the tile's bounds (edges included), converts metres to decimetres and
keeps no-data as -32768. A post whose four neighbouring source pixels are not
all valid is no-data, so a hole in the source never becomes a made-up height.

    dem = load_dem("data/clean/pilot_dem.json")
    samples = resample_tile(dem, tile_bounds_wgs84)   # samples[row][col], row 0 south
    dtm.write_tile(path, tile_id, samples, bounds_wgs84, bounds_mm, post_m)

Run: python3 -m unittest tools/tests/test_dem.py
"""

from __future__ import annotations

import base64
import json
import math
import struct
from pathlib import Path

FORMAT = "DEMR1"
POSTS = 33  # samples per side of a DTM1 tile
NODATA_DM = -32768
INT16_MIN = -32768
INT16_MAX = 32767


def load_dem(path) -> dict:
    """Read a DEMR1 file. Returns {"header": dict, "rows": [[float|None, ...], ...]}.

    rows[r][c] is metres, r = 0 at the south edge, and None where the source
    had no data.
    """
    text = Path(path).read_text(encoding="utf-8")
    header = json.loads(text.splitlines()[0])
    if header.get("format") != FORMAT:
        raise ValueError(f"not a {FORMAT} file: format={header.get('format')!r}")
    if header.get("byte_order") != "little" or header.get("sample_type") != "float32":
        raise ValueError("DEMR1 must be little-endian float32")
    if header.get("row_order") != "south_to_north":
        raise ValueError("DEMR1 rows must run south to north")

    columns, rows = int(header["columns"]), int(header["rows"])
    body = base64.b64decode(header["samples_b64"])
    if len(body) != columns * rows * 4:
        raise ValueError(f"DEMR1 body is {len(body)} bytes, expected {columns * rows * 4}")

    nodata = float(header["nodata"])
    values = struct.unpack("<%df" % (columns * rows), body)
    grid = []
    for r in range(rows):
        line = []
        for c in range(columns):
            v = values[r * columns + c]
            line.append(None if (v == nodata or not math.isfinite(v)) else float(v))
        grid.append(line)
    return {"header": header, "rows": grid}


def _pixel_size(dem: dict) -> tuple[float, float]:
    """Degrees per source pixel (dx east, dy north) from the snapped bounds."""
    b = dem["header"]["bounds_wgs84"]
    dx = (float(b["east"]) - float(b["west"])) / int(dem["header"]["columns"])
    dy = (float(b["north"]) - float(b["south"])) / int(dem["header"]["rows"])
    return dx, dy


def sample_bilinear(dem: dict, lon: float, lat: float):
    """Height in metres at (lon, lat), or None if off the DEM or any neighbour is no-data.

    Source pixel (c, r) has its centre at west + (c + 0.5) dx and south + (r + 0.5) dy.
    """
    b = dem["header"]["bounds_wgs84"]
    west, south = float(b["west"]), float(b["south"])
    dx, dy = _pixel_size(dem)
    columns = int(dem["header"]["columns"])
    rows = int(dem["header"]["rows"])

    fx = (lon - west) / dx - 0.5
    fy = (lat - south) / dy - 0.5
    # Allow the outermost half pixel: a post exactly on the DEM edge still samples.
    if fx < -0.5 - 1e-9 or fy < -0.5 - 1e-9 or fx > columns - 0.5 + 1e-9 or fy > rows - 0.5 + 1e-9:
        return None
    fx = min(max(fx, 0.0), columns - 1.0)
    fy = min(max(fy, 0.0), rows - 1.0)

    c0, r0 = int(math.floor(fx)), int(math.floor(fy))
    c1, r1 = min(c0 + 1, columns - 1), min(r0 + 1, rows - 1)
    tx, ty = fx - c0, fy - r0

    corners = [
        dem["rows"][r0][c0], dem["rows"][r0][c1],
        dem["rows"][r1][c0], dem["rows"][r1][c1],
    ]
    if any(v is None for v in corners):
        return None
    south_row = corners[0] * (1 - tx) + corners[1] * tx
    north_row = corners[2] * (1 - tx) + corners[3] * tx
    return south_row * (1 - ty) + north_row * ty


def metres_to_decimetres(metres) -> int:
    """Round metres to the int16 decimetre sample; None becomes the no-data value."""
    if metres is None:
        return NODATA_DM
    value = int(round(metres * 10.0))
    return max(INT16_MIN + 1, min(INT16_MAX, value))


def resample_tile(dem: dict, bounds_wgs84: dict, posts: int = POSTS) -> list:
    """33 x 33 DTM1 samples over the tile, in decimetres, samples[row][col].

    Posts run evenly from the tile's west and south edges to its east and north
    edges, so neighbouring tiles share their edge posts (docs/tech/TERRAIN.md).
    """
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    step = posts - 1
    out = []
    for row in range(posts):
        lat = south + (north - south) * row / step
        line = []
        for col in range(posts):
            lon = west + (east - west) * col / step
            line.append(metres_to_decimetres(sample_bilinear(dem, lon, lat)))
        out.append(line)
    return out
