#!/usr/bin/env python3
"""Read the clipped pilot DEM (DEMR1 JSON) and resample it onto DTM1 posts.

Step 5.2.2 downloads the USGS GeoTIFF on a runner and clips it with
`tools/terrain/extract_dem.py`, which needs rasterio/numpy there (decision
D-044 on main). What lands here is dependency-free: one JSON object with a
header and `samples_b64` — little-endian float32 metres, rows south to
north, nodata -9999.0, bounds snapped to whole source pixels. This module
reads that with the standard library only, interpolates bilinearly, and
writes DTM1 tiles (docs/tech/TERRAIN.md): samples[row][col], row 0 south,
decimetres int16, nodata -32768.

Sample-centre convention: the DEMR1 bounds are the outer pixel edges, so
sample (col, row) has its centre at west + (col + 0.5) * post_lon_deg,
south + (row + 0.5) * post_lat_deg. Bilinear interpolation renormalises
over the valid (non-nodata, finite) corners; a point whose four corners
are all nodata, or outside the sample-centre extent, returns None.
"""

from __future__ import annotations

import base64
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dtm  # noqa: E402
import utm  # noqa: E402

NODATA_DM = -32768
DEMR1_NODATA_M = -9999.0


class DemError(ValueError):
    """The DEMR1 file is malformed or outside the supported shape."""


class DemReader:
    """A lon/lat elevation grid read from DEMR1 JSON (rows south->north)."""

    def __init__(self, columns, rows, values_s2n, bounds_wgs84,
                 post_lon_deg, post_lat_deg, nodata_m):
        self.columns = columns
        self.rows = rows
        self.values = values_s2n  # [row south..north][col], float metres
        self.west = float(bounds_wgs84["west"])
        self.east = float(bounds_wgs84["east"])
        self.south = float(bounds_wgs84["south"])
        self.north = float(bounds_wgs84["north"])
        self.post_lon_deg = float(post_lon_deg)
        self.post_lat_deg = float(post_lat_deg)
        self.nodata_m = float(nodata_m)
        self.header = None

    def _valid(self, value) -> bool:
        return math.isfinite(value) and value != self.nodata_m

    def elevation_at(self, lon: float, lat: float):
        """Bilinear elevation in metres at lon/lat, or None (nodata/outside)."""
        gx = (lon - self.west) / self.post_lon_deg - 0.5
        gy = (lat - self.south) / self.post_lat_deg - 0.5
        if gx < 0.0 or gy < 0.0 or gx > self.columns - 1 or gy > self.rows - 1:
            return None
        x0 = int(gx)
        y0 = int(gy)
        x1 = min(x0 + 1, self.columns - 1)
        y1 = min(y0 + 1, self.rows - 1)
        fx = gx - x0
        fy = gy - y0
        total = 0.0
        weight_sum = 0.0
        for (xx, yy, w) in (
            (x0, y0, (1.0 - fx) * (1.0 - fy)),
            (x1, y0, fx * (1.0 - fy)),
            (x0, y1, (1.0 - fx) * fy),
            (x1, y1, fx * fy),
        ):
            if w == 0.0:
                continue
            value = float(self.values[yy][xx])
            if not self._valid(value):
                continue
            total += value * w
            weight_sum += w
        if weight_sum == 0.0:
            return None
        return total / weight_sum


# Backwards-friendlyalias: earlier drafts named the grid DemGrid.
DemGrid = DemReader


def read_demr1(path) -> DemReader:
    """Read a DEMR1 JSON file (tools/terrain/extract_dem.py output)."""
    try:
        header = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DemError(f"{path}: cannot read DEMR1 JSON ({exc})") from exc
    if not isinstance(header, dict) or header.get("format") != "DEMR1":
        raise DemError(f"{path}: not a DEMR1 file (format={header.get('format') if isinstance(header, dict) else type(header)})")
    try:
        columns = int(header["columns"])
        rows = int(header["rows"])
        bounds = header["bounds_wgs84"]
        post_lon = float(header["post_lon_deg"])
        post_lat = float(header["post_lat_deg"])
        nodata_m = float(header.get("nodata", DEMR1_NODATA_M))
        raw = base64.b64decode(header["samples_b64"], validate=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise DemError(f"{path}: DEMR1 header incomplete ({exc})") from exc
    expected = columns * rows * 4
    if len(raw) != expected:
        raise DemError(f"{path}: samples decode to {len(raw)} bytes, header says {columns}x{rows} float32 = {expected}")
    flat = struct.unpack("<" + "f" * (columns * rows), raw)
    values = [list(flat[r * columns:(r + 1) * columns]) for r in range(rows)]
    grid = DemReader(columns, rows, values, bounds, post_lon, post_lat, nodata_m)
    grid.header = header
    return grid


def dem_to_tile_samples(grid: DemReader, bounds_wgs84: dict, columns: int = 33, rows: int = 33):
    """Resample a DEM onto DTM1 posts over bounds_wgs84, decimetres.

    Returns samples[row][col], row 0 south, col 0 west; nodata posts are
    -32768, heights are clamped so a real sample never uses the nodata code.
    """
    west = float(bounds_wgs84["west"])
    east = float(bounds_wgs84["east"])
    south = float(bounds_wgs84["south"])
    north = float(bounds_wgs84["north"])
    samples = []
    for r in range(rows):
        lat = south if rows == 1 else south + (north - south) * r / (rows - 1)
        row = []
        for c in range(columns):
            lon = west if columns == 1 else west + (east - west) * c / (columns - 1)
            elev = grid.elevation_at(lon, lat)
            if elev is None:
                row.append(NODATA_DM)
            else:
                dm = int(round(elev * 10.0))
                dm = max(-32767, min(32767, dm))
                row.append(dm)
        samples.append(row)
    return samples


def _bounds_mm(bounds_wgs84: dict) -> dict:
    corners = [utm.to_utm18n_mm(lon, lat)
               for lon in (float(bounds_wgs84["west"]), float(bounds_wgs84["east"]))
               for lat in (float(bounds_wgs84["south"]), float(bounds_wgs84["north"]))]
    return {
        "west": min(c[0] for c in corners),
        "east": max(c[0] for c in corners),
        "south": min(c[1] for c in corners),
        "north": max(c[1] for c in corners),
    }


def write_dtm_tile_obj(grid, out_path, tile_id, bounds_wgs84, post_m,
                       columns: int = 33, rows: int = 33, source: str = "usgs_dem"):
    """Resample an already-read DEM into one DTM1 tile file.

    bounds_mm is the enclosing EPSG:32618 rectangle of the cell corners (the
    compile.py rule); callers pass post_m from the tile grid. Returns
    (header, samples_dm).
    """
    samples = dem_to_tile_samples(grid, bounds_wgs84, columns, rows)
    header = dtm.write_tile(out_path, tile_id, samples, bounds_wgs84,
                            _bounds_mm(bounds_wgs84), post_m, source)
    return header, samples


def write_dtm_tile(dem_path, out_path, tile_id, bounds_wgs84, post_m,
                   columns: int = 33, rows: int = 33, source: str = "usgs_dem") -> dict:
    """Read a DEMR1 file, resample one DTM1 tile over bounds_wgs84, write it.

    Returns the DTM1 header written.
    """
    grid = read_demr1(dem_path)
    header, _samples = write_dtm_tile_obj(grid, out_path, tile_id, bounds_wgs84,
                                          post_m, columns, rows, source)
    return header


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dem", help="DEMR1 JSON from extract_dem.py")
    ap.add_argument("--tile-id", default="T_0_0")
    ap.add_argument("--west", type=float, required=True)
    ap.add_argument("--south", type=float, required=True)
    ap.add_argument("--east", type=float, required=True)
    ap.add_argument("--north", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-m", type=float, default=16.0)
    args = ap.parse_args(argv)
    bounds = {"west": args.west, "south": args.south, "east": args.east, "north": args.north}
    header = write_dtm_tile(args.dem, args.out, args.tile_id, bounds, args.post_m)
    print(f"dem: wrote {args.out} tile {header['tile_id']} "
          f"{header['columns']}x{header['rows']} post_m={header['post_m']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
