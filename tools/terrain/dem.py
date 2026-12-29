#!/usr/bin/env python3
"""DEM reader: clipped DEM -> one DTM1 tile (step 5.2.3).

Input is the DEMR1 JSON written by tools/terrain/extract_dem.py (step 5.2.2,
runner-side rasterio clip): base64 little-endian float32 metres, rows
south-to-north, `nodata` marks missing samples. This module is standard
library only — the GeoTIFF decoding lives in extract_dem.py (D-044), as
step 5.2.3 prescribes.

    dem     = load_dem("data/clean/pilot_dem.json")   # {header, samples_m}
    samples = resample_tile(dem, tile_bounds)         # 33x33 dm ints, -32768 = nodata
    header  = dem_to_tile(dem_path, "T_0_0", tile_bounds, out_path)

Resampling: bilinear over pixel centres in lon/lat. A destination post
whose four neighbours include a nodata/non-finite sample becomes nodata
(no invented heights). Posts outside the source grid clamp to its edge.
Heights convert metres -> decimetres (round(m * 10)); the DTM1 nodata
value -32768 is reserved for missing data (valid heights are clamped to
the rest of the int16 range).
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
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dtm  # noqa: E402

POSTS = 33
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def load_dem(path) -> dict:
    """Read a DEMR1 JSON clip. Returns {"header": dict, "samples_m": [[float]]}
    with samples_m[row][col], row 0 at the south edge."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("format") != "DEMR1":
        raise ValueError(f"not a DEMR1 clip (format={doc.get('format')!r}): {path}")
    if doc.get("sample_type") != "float32" or doc.get("byte_order") != "little":
        raise ValueError(
            f"unsupported DEMR1 encoding sample_type={doc.get('sample_type')!r} "
            f"byte_order={doc.get('byte_order')!r} (expected float32/little)")
    columns, rows = int(doc["columns"]), int(doc["rows"])
    raw = base64.b64decode(doc["samples_b64"])
    if len(raw) != columns * rows * 4:
        raise ValueError(f"DEMR1 body is {len(raw)} bytes, header says {columns}x{rows} float32")
    flat = struct.unpack(f"<{columns * rows}f", raw)
    samples = [list(flat[r * columns:(r + 1) * columns]) for r in range(rows)]
    return {"header": doc, "samples_m": samples}


def _is_nodata(value: float, nodata: float) -> bool:
    return value == nodata or not math.isfinite(value)


def _bilinear(samples, nodata, fx: float, fy: float):
    """Bilinear sample at fractional pixel-centre coords (fx=col, fy=row
    south->north). Returns None when a neighbour with non-zero weight is
    nodata."""
    rows, columns = len(samples), len(samples[0])
    fx = min(max(fx, 0.0), columns - 1.0)
    fy = min(max(fy, 0.0), rows - 1.0)
    x0, y0 = int(math.floor(fx)), int(math.floor(fy))
    x1, y1 = min(x0 + 1, columns - 1), min(y0 + 1, rows - 1)
    vals = [samples[y0][x0], samples[y0][x1], samples[y1][x0], samples[y1][x1]]
    tx, ty = fx - x0, fy - y0
    weights = [(1 - tx) * (1 - ty), tx * (1 - ty), (1 - tx) * ty, tx * ty]
    # A nodata neighbour with zero weight contributes nothing and must not
    # poison the post (exact pixel-centre hits land here).
    if any(w > 0 and _is_nodata(v, nodata) for v, w in zip(vals, weights)):
        return None
    return sum(v * w for v, w in zip(vals, weights))


def resample_tile(dem: dict, tile_bounds: dict, posts: int = POSTS) -> list[list[int]]:
    """Resample a loaded DEM to a tile's posts x posts grid of dm ints."""
    header, samples = dem["header"], dem["samples_m"]
    nodata = float(header.get("nodata", -9999.0))
    b = header["bounds_wgs84"]
    west, east = float(b["west"]), float(b["east"])
    south, north = float(b["south"]), float(b["north"])
    columns, rows = len(samples[0]), len(samples)
    dx = (east - west) / columns
    dy = (north - south) / rows
    tw, ts = float(tile_bounds["west"]), float(tile_bounds["south"])
    tw_step = (float(tile_bounds["east"]) - tw) / (posts - 1)
    ts_step = (float(tile_bounds["north"]) - ts) / (posts - 1)
    out = []
    for r in range(posts):
        lat = ts + r * ts_step
        fy = (lat - south) / dy - 0.5
        row = []
        for c in range(posts):
            lon = tw + c * tw_step
            fx = (lon - west) / dx - 0.5
            value = _bilinear(samples, nodata, fx, fy)
            if value is None:
                row.append(dtm.NODATA)
            else:
                row.append(max(-32767, min(32767, round(value * 10))))
        out.append(row)
    return out


def tile_post_m(tile_bounds: dict, posts: int = POSTS) -> float:
    tw, te = float(tile_bounds["west"]), float(tile_bounds["east"])
    ts, tn = float(tile_bounds["south"]), float(tile_bounds["north"])
    lat_mid = (ts + tn) / 2.0
    ew = (te - tw) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid)) / (posts - 1)
    ns = (tn - ts) * M_PER_DEG_LAT / (posts - 1)
    return round((ew + ns) / 2.0, 3)


def tile_bounds_mm(tile_bounds: dict) -> dict:
    """Enclosing UTM rectangle (mm) of the tile's four corners."""
    import utm  # noqa: PLC0415

    corners = [(tile_bounds["west"], tile_bounds["south"]),
               (tile_bounds["west"], tile_bounds["north"]),
               (tile_bounds["east"], tile_bounds["south"]),
               (tile_bounds["east"], tile_bounds["north"])]
    pts = [utm.to_utm18n_mm(float(lon), float(lat)) for lon, lat in corners]
    return {"west": min(p[0] for p in pts), "south": min(p[1] for p in pts),
            "east": max(p[0] for p in pts), "north": max(p[1] for p in pts)}


def dem_to_tile(dem_path, tile_id: str, tile_bounds: dict, out_path) -> dict:
    """Read a DEMR1 clip, resample to one tile, write it via dtm.write_tile.
    Returns the DTM1 header written."""
    dem = load_dem(dem_path)
    samples = resample_tile(dem, tile_bounds)
    return dtm.write_tile(
        out_path, tile_id, samples,
        bounds_wgs84={k: float(tile_bounds[k]) for k in ("west", "south", "east", "north")},
        bounds_mm=tile_bounds_mm(tile_bounds),
        post_m=tile_post_m(tile_bounds),
        source=str(dem["header"].get("source", "usgs_dem")))


def _tile_from_grid(grid_path: Path, tile_id: str) -> dict:
    with open(grid_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["tile_id"] == tile_id:
                return {k: float(row[k]) for k in ("west", "south", "east", "north")}
    raise SystemExit(f"dem: tile {tile_id} not in {grid_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(ROOT / "data" / "clean" / "pilot_dem.json"))
    ap.add_argument("--tile-id", required=True)
    ap.add_argument("--grid", default=str(ROOT / "config" / "terrain_grid.csv"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if not Path(args.input).is_file():
        print(f"dem: no clipped DEM at {args.input} "
              f"(step 5.2.2 extract_dem.py writes it on the runner)", file=sys.stderr)
        return 2
    bounds = _tile_from_grid(Path(args.grid), args.tile_id)
    header = dem_to_tile(args.input, args.tile_id, bounds, args.out)
    valid = sum(1 for row in resample_tile(load_dem(args.input), bounds)
                for v in row if v != dtm.NODATA)
    print(f"dem: tile {args.tile_id} -> {args.out} "
          f"({header['columns']}x{header['rows']}, {valid} valid posts, post_m={header['post_m']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
