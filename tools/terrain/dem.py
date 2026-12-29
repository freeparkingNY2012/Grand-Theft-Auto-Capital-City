#!/usr/bin/env python3
"""DEM reader: DEMR1 clip -> DTM1 height tiles (step 5.2.3). Standard library only.

Input is the DEMR1 JSON that `tools/terrain/extract_dem.py` writes on the
runner (step 5.2.2): little-endian float32 metres, row-major, south to north,
with the clipped window's `bounds_wgs84`, `columns`, `rows` and `nodata`
(-9999.0). Output is one DTM1 tile per grid cell (`docs/tech/TERRAIN.md`), on
a 33 x 33 post grid whose edge posts are shared with the neighbour tiles.

Rules, written here so the tests can check them:
- A post is a bilinear blend of the four nearest source samples. Source sample
  centres sit at the middle of each source pixel.
- Posts outside the source window's centres are clamped to the nearest edge
  sample, inside the window's extent. Posts outside the extent entirely are
  reported as nodata.
- If any sample that a post needs is nodata, the post is nodata (-32768). Heights
  are never invented to fill a gap; the gap is the honest answer.
- Heights are metres times 10, rounded half up, stored as int16 decimetres.
  A height that does not fit int16 raises, rather than being clipped.

CLI (one tile, or every cell in config/terrain_grid.csv):
    python3 tools/terrain/dem.py --dem data/clean/pilot_dem.json --tile T_0_0 \\
        --out out/terrain/T_0_0.dtm
    python3 tools/terrain/dem.py --dem data/clean/pilot_dem.json --all --out-dir out/terrain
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

import dtm  # noqa: E402  (tools/terrain/dtm.py, the DTM1 writer and reader)
from utm import to_utm18n_mm  # noqa: E402  (tools/fuse/utm.py, EPSG:32618 in mm)

FORMAT = "DEMR1"
POSTS = 33  # 512 m tile, 16 m posts, edges included
DEM_NODATA_M = -9999.0
NODATA_DM = dtm.NODATA  # -32768
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0
DEFAULT_GRID = ROOT / "config" / "terrain_grid.csv"


class Dem:
    """A decoded DEMR1 window. `values[row * columns + col]`, row 0 south."""

    def __init__(self, header: dict):
        if header.get("format") != FORMAT:
            raise ValueError(f"not a {FORMAT} file (format={header.get('format')!r})")
        self.header = header
        self.columns = int(header["columns"])
        self.rows = int(header["rows"])
        if self.columns < 2 or self.rows < 2:
            raise ValueError("a DEM window needs at least 2 x 2 samples")
        raw = base64.b64decode(header["samples_b64"], validate=True)
        expected = self.columns * self.rows * 4
        if len(raw) != expected:
            raise ValueError(f"samples are {len(raw)} bytes, header says {expected}")
        self.values = struct.unpack("<%df" % (self.columns * self.rows), raw)
        b = header["bounds_wgs84"]
        self.west = float(b["west"])
        self.east = float(b["east"])
        self.south = float(b["south"])
        self.north = float(b["north"])
        self.dlon = (self.east - self.west) / self.columns
        self.dlat = (self.north - self.south) / self.rows
        self.source = str(header.get("source", ""))
        self.source_sha256 = str(header.get("source_sha256", ""))

    def _is_nodata(self, value: float) -> bool:
        return (not math.isfinite(value)) or value == DEM_NODATA_M

    def height_m(self, lon: float, lat: float):
        """Bilinear height in metres at lon/lat, or None (nodata or outside the window)."""
        if not (self.west <= lon <= self.east and self.south <= lat <= self.north):
            return None
        fx = (lon - self.west) / self.dlon - 0.5
        fy = (lat - self.south) / self.dlat - 0.5
        fx = min(max(fx, 0.0), self.columns - 1.0)
        fy = min(max(fy, 0.0), self.rows - 1.0)
        c0 = min(int(math.floor(fx)), self.columns - 2)
        r0 = min(int(math.floor(fy)), self.rows - 2)
        tx = fx - c0
        ty = fy - r0
        corners = (
            (self.values[r0 * self.columns + c0], (1 - tx) * (1 - ty)),
            (self.values[r0 * self.columns + c0 + 1], tx * (1 - ty)),
            (self.values[(r0 + 1) * self.columns + c0], (1 - tx) * ty),
            (self.values[(r0 + 1) * self.columns + c0 + 1], tx * ty),
        )
        total = 0.0
        for value, weight in corners:
            if weight == 0.0:
                continue
            if self._is_nodata(value):
                return None
            total += value * weight
        return total


def load_dem(path) -> Dem:
    return Dem(json.loads(Path(path).read_text(encoding="utf-8")))


def _half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def resample_tile(dem: Dem, bounds_wgs84: dict, posts: int = POSTS) -> list:
    """DTM1 samples for one cell: rows of int decimetres, row 0 south, nodata -32768."""
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    rows = []
    for j in range(posts):
        lat = south + (north - south) * j / (posts - 1)
        row = []
        for i in range(posts):
            lon = west + (east - west) * i / (posts - 1)
            metres = dem.height_m(lon, lat)
            if metres is None:
                row.append(NODATA_DM)
                continue
            dm = _half_up(metres * 10.0)
            if not -32768 < dm <= 32767:
                raise ValueError(f"height {metres} m at ({lon}, {lat}) does not fit int16 decimetres")
            row.append(dm)
        rows.append(row)
    return rows


def post_spacing_m(bounds_wgs84: dict, posts: int = POSTS) -> float:
    """Mean real post spacing in metres for the cell (east-west and north-south averaged)."""
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    lat_mid = (south + north) / 2.0
    dx = (east - west) / (posts - 1) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    dy = (north - south) / (posts - 1) * M_PER_DEG_LAT
    return round((dx + dy) / 2.0, 3)


def bounds_mm(bounds_wgs84: dict) -> dict:
    """Bounding box of the cell's four corners in EPSG:32618 millimetres."""
    corners = [
        to_utm18n_mm(float(bounds_wgs84[lon_key]), float(bounds_wgs84[lat_key]))
        for lon_key in ("west", "east")
        for lat_key in ("south", "north")
    ]
    eastings = [c[0] for c in corners]
    northings = [c[1] for c in corners]
    return {"west": min(eastings), "east": max(eastings), "south": min(northings), "north": max(northings)}


def write_cell_tile(dem: Dem, tile_id: str, bounds_wgs84: dict, out_path) -> dict:
    """Resample one grid cell and write it as a DTM1 file. Returns the header written."""
    samples = resample_tile(dem, bounds_wgs84)
    extra = {}
    if dem.source_sha256:
        extra["dem_sha256"] = dem.source_sha256
    return dtm.write_tile(
        out_path,
        tile_id,
        samples,
        bounds_wgs84=bounds_wgs84,
        bounds_mm=bounds_mm(bounds_wgs84),
        post_m=post_spacing_m(bounds_wgs84),
        source=dem.source or "usgs_dem",
        extra_header=extra or None,
    )


def read_grid(path=DEFAULT_GRID) -> dict:
    """tile_id -> {west, south, east, north} from config/terrain_grid.csv."""
    cells = {}
    with Path(path).open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cells[row["tile_id"]] = {k: float(row[k]) for k in ("west", "south", "east", "north")}
    return cells


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dem", required=True, help="DEMR1 JSON from extract_dem.py")
    ap.add_argument("--grid", default=str(DEFAULT_GRID))
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--tile", help="one tile id, e.g. T_0_0")
    group.add_argument("--all", action="store_true", help="every cell in the grid")
    ap.add_argument("--out", help="output file for --tile")
    ap.add_argument("--out-dir", help="output directory for --all")
    args = ap.parse_args(argv)

    dem = load_dem(args.dem)
    cells = read_grid(args.grid)
    if args.tile:
        if args.tile not in cells:
            raise SystemExit(f"tile {args.tile} is not in {args.grid}")
        if not args.out:
            raise SystemExit("--tile needs --out")
        header = write_cell_tile(dem, args.tile, cells[args.tile], args.out)
        print(f"dem: {args.tile} written to {args.out} (post_m={header['post_m']})")
        return 0
    if not args.out_dir:
        raise SystemExit("--all needs --out-dir")
    out_dir = Path(args.out_dir)
    for tile_id in sorted(cells):
        write_cell_tile(dem, tile_id, cells[tile_id], out_dir / f"{tile_id}.dtm")
    print(f"dem: {len(cells)} tiles written to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
