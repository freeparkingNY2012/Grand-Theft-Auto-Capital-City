#!/usr/bin/env python3
"""DEM reader (step 5.2.3): read the clipped DEM (format DEMR1, written by
tools/terrain/extract_dem.py) and resample it onto DTM1 posts.

Standard library only. The clip itself needs rasterio and runs on the data
runner (D-044); this module only reads the JSON it writes.

    dem  = read_dem("data/clean/pilot_dem.json")
    tile = to_dtm_samples(dem, bounds_wgs84, n=33)   # rows of int decimetres
    # then dtm.write_tile(path, tile_id, tile, bounds_wgs84, bounds_mm, post_m, source)

Rules, as specified in docs/tech/TERRAIN.md and the step text:
- bilinear resample onto an n x n grid of posts spanning the given box
  (default 33 x 33);
- metres become decimetres, rounded to the nearest integer;
- nodata is kept as -32768 (dtm.NODATA). A post is nodata when it lies outside
  the DEM, or when any of the four DEM samples it needs is nodata (-9999 m in
  the file, or not finite).
"""

from __future__ import annotations

import base64
import json
import math
import struct
from pathlib import Path

FORMAT = "DEMR1"
NODATA_DTM = -32768
NODATA_M = -9999.0


def read_dem(path) -> dict:
    """Read a DEMR1 file. Returns the header with "samples" added: a list of
    rows, south to north, each row a list of floats in metres (NODATA_M kept)."""
    header = json.loads(Path(path).read_text(encoding="utf-8"))
    if header.get("format") != FORMAT:
        raise ValueError(f"not a {FORMAT} file: format={header.get('format')!r}")
    if header.get("sample_type") != "float32" or header.get("byte_order") != "little":
        raise ValueError("DEMR1 samples must be little-endian float32")
    if header.get("row_order") != "south_to_north":
        raise ValueError("DEMR1 rows must run south to north")
    cols = int(header["columns"])
    rows = int(header["rows"])
    raw = base64.b64decode(header["samples_b64"])
    if len(raw) != cols * rows * 4:
        raise ValueError(f"sample bytes {len(raw)} do not match {cols} x {rows} float32")
    flat = struct.unpack("<%df" % (cols * rows), raw)
    header["samples"] = [list(flat[r * cols:(r + 1) * cols]) for r in range(rows)]
    return header


def _is_valid(v: float) -> bool:
    return math.isfinite(v) and v != NODATA_M


def _bilinear(dem: dict, lon: float, lat: float):
    """Height in metres at (lon, lat), or None when outside or nodata."""
    b = dem["bounds_wgs84"]
    cols = int(dem["columns"])
    rows = int(dem["rows"])
    # The header bounds are the pixel extent; samples are pixel centres, so
    # the outer half pixel is still inside the DEM and clamps to the edge sample.
    ex = (lon - b["west"]) / (b["east"] - b["west"]) * cols
    ey = (lat - b["south"]) / (b["north"] - b["south"]) * rows
    if ex < -1e-9 or ey < -1e-9 or ex > cols + 1e-9 or ey > rows + 1e-9:
        return None
    fx = min(max(ex - 0.5, 0.0), cols - 1.0)
    fy = min(max(ey - 0.5, 0.0), rows - 1.0)
    x0 = min(int(math.floor(fx)), cols - 2) if cols > 1 else 0
    y0 = min(int(math.floor(fy)), rows - 2) if rows > 1 else 0
    tx = fx - x0
    ty = fy - y0
    s = dem["samples"]
    x1 = min(x0 + 1, cols - 1)
    y1 = min(y0 + 1, rows - 1)
    corners = [s[y0][x0], s[y0][x1], s[y1][x0], s[y1][x1]]
    if not all(_is_valid(v) for v in corners):
        return None
    top = corners[0] * (1 - tx) + corners[1] * tx
    bottom = corners[2] * (1 - tx) + corners[3] * tx
    return top * (1 - ty) + bottom * ty


def to_dtm_samples(dem: dict, bounds_wgs84: dict, n: int = 33) -> list[list[int]]:
    """Resample the DEM onto n x n posts spanning bounds_wgs84, in decimetres.
    Row 0 is the south edge, column 0 the west edge (the DTM1 convention)."""
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    out: list[list[int]] = []
    for j in range(n):
        lat = south + (north - south) * j / (n - 1)
        row = []
        for i in range(n):
            lon = west + (east - west) * i / (n - 1)
            h = _bilinear(dem, lon, lat)
            row.append(NODATA_DTM if h is None else int(round(h * 10.0)))
        out.append(row)
    return out
