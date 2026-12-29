#!/usr/bin/env python3
"""DEM reader (step 5.2.3). Standard library only.

Reads the clipped DEM written by ``tools/terrain/extract_dem.py`` (step 5.2.2)
and resamples it into a ``DTM1`` height tile: bilinear interpolation onto the
tile's 33 x 33 posts, metres to decimetres, nodata kept as ``-32768``.

The DEMR1 source is plain JSON plus base64 little-endian float32 metres, so the
whole reader is the Python standard library - the GeoTIFF decoder rasterio
needed for 5.2.2 is not used here (decision D-044).

The DEMR1 header (written by ``extract_dem.py``) carries:

    format, source, crs, unit, sample_type, byte_order, row_order,
    nodata (-9999.0 m), columns, rows, bounds_wgs84 (the snapped window,
    degrees), post_lon_deg, post_lat_deg (the source pixel spacing, degrees),
    post_m (mean real spacing in metres), and samples_b64 (the grid).

``samples_b64`` is ``columns * rows`` little-endian float32 metres, row-major,
row 0 at the south edge (the extractor flips the north-up raster to south-to-
north, the same order DTM1 uses). A value equal to ``nodata`` (or non-finite)
means "no data".

Public API:

    dem = decode_dem(path)                    # {"header": dict, "samples": [[float|None,...],...]}
    samples_dm = resample_tile(dem, bounds)   # [[int, ...], ...] decimetres, -32768 = nodata
    header = dem_to_tile(path, tile_id, bounds_wgs84, bounds_mm,
                         post_m, source, out_path)   # writes one .dtm, returns its header

Run:  python3 tools/terrain/dem.py --dem data/clean/pilot_dem.json \
          --grid config/terrain_grid.csv --tile-id T_3_1 \
          --out out/terrain/pilot/T_3_1.dtm
"""

from __future__ import annotations

import argparse
import array
import base64
import json
import math
import sys
from pathlib import Path

import dtm  # same directory (tools/terrain/)

FORMAT = "DEMR1"
NODATA_DM = dtm.NODATA  # -32768, the DTM1 nodata value
TILE_COLUMNS = 33
TILE_ROWS = 33

# Metre-per-degree constants, the same ones grid.py and extract_dem.py use, so
# the post_m the CLI writes matches the rest of the terrain tooling.
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def decode_dem(path) -> dict:
    """Read one DEMR1 JSON file.

    Returns ``{"header": dict, "samples": [[float | None, ...], ...]}`` where
    the samples are in metres, row-major south to north, and ``None`` marks a
    nodata or non-finite sample.
    """
    header = json.loads(Path(path).read_text(encoding="utf-8"))
    if header.get("format") != FORMAT:
        raise ValueError(f"{path}: not a {FORMAT} file (format is {header.get('format')!r})")
    columns = int(header["columns"])
    rows = int(header["rows"])
    nodata = float(header["nodata"])
    body = base64.b64decode(header["samples_b64"])

    # Little-endian float32, regardless of this machine's byte order.
    values = array.array("f")
    values.frombytes(body)
    if sys.byteorder == "big":
        values.byteswap()
    if len(values) != columns * rows:
        raise ValueError(
            f"{path}: {len(values)} samples decoded, header says {columns * rows}"
        )

    samples = []
    at = 0
    for _row in range(rows):
        row = []
        for _col in range(columns):
            value = float(values[at])
            at += 1
            if value == nodata or not math.isfinite(value):
                row.append(None)
            else:
                row.append(value)
        samples.append(row)
    return {"header": header, "samples": samples}


def _bilinear(samples, fx, fy, columns, rows):
    """Bilinear value at fractional pixel (fx, fy), or None if any corner is nodata.

    ``fx`` and ``fy`` are fractional pixel coordinates with (0, 0) at the
    south-west corner of the DEM grid, measured in source pixels from the
    DEM's west/south edge. The value of pixel ``(col, row)`` is taken to sit at
    the pixel's *centre*, i.e. at fractional coordinate ``(col, row)``; the four
    corners used are ``floor(fx), floor(fy)`` and the next pixel in each
    direction. A point outside ``[0, columns-1] x [0, rows-1]`` is clamped to
    the edge pixel by the caller, so a target on the DEM's east/north boundary
    still reads its last pixel rather than going to nodata.
    """
    col0 = int(math.floor(fx))
    row0 = int(math.floor(fy))
    col1 = min(col0 + 1, columns - 1)
    row1 = min(row0 + 1, rows - 1)
    wx = fx - col0
    wy = fy - row0

    v00 = samples[row0][col0]
    v01 = samples[row0][col1]
    v10 = samples[row1][col0]
    v11 = samples[row1][col1]
    if v00 is None or v01 is None or v10 is None or v11 is None:
        return None
    top = v00 * (1.0 - wx) + v01 * wx
    bottom = v10 * (1.0 - wx) + v11 * wx
    return top * (1.0 - wy) + bottom * wy


def resample_tile(dem: dict, bounds_wgs84, columns: int = TILE_COLUMNS,
                  rows: int = TILE_ROWS) -> list:
    """Bilinear-resample a decoded DEM onto a ``columns`` x ``rows`` post grid.

    ``bounds_wgs84`` is ``{"west", "east", "south", "north"}`` in degrees - the
    tile's cell. Post ``(col, row)`` sits at fraction ``col/(columns-1)``
    across the cell and ``row/(rows-1)`` up it, edges included, so neighbouring
    tiles share edge posts (docs/tech/TERRAIN.md).

    Each post is mapped to fractional source pixels with the **pixel-centre**
    convention: pixel ``(c, r)`` holds the height at the centre of its cell,
    at longitude ``dem.west + (c + 0.5) * post_lon_deg`` and latitude
    ``dem.south + (r + 0.5) * post_lat_deg``. So the fractional coordinate
    relative to pixel centres is ``(lon - dem.west) / post_lon - 0.5`` (and the
    same for latitude). A post outside the DEM's pixel-edge extent, or over a
    nodata corner, becomes nodata; a post on the boundary is clamped to the
    edge pixel.

    Returns a row-major list of rows of int16 decimetres, ``NODATA_DM`` for no
    data. Metres are multiplied by 10 and rounded; valid heights are clamped to
    the int16 range that is not nodata so they cannot collide with it.
    """
    header = dem["header"]
    samples = dem["samples"]
    dem_columns = int(header["columns"])
    dem_rows = int(header["rows"])
    dem_bounds = header["bounds_wgs84"]
    d_west = float(dem_bounds["west"])
    d_east = float(dem_bounds["east"])
    d_south = float(dem_bounds["south"])
    d_north = float(dem_bounds["north"])
    post_lon = float(header["post_lon_deg"])
    post_lat = float(header["post_lat_deg"])

    west = float(bounds_wgs84["west"])
    east = float(bounds_wgs84["east"])
    south = float(bounds_wgs84["south"])
    north = float(bounds_wgs84["north"])

    out = []
    span_lon = east - west
    span_lat = north - south
    for row in range(rows):
        if rows > 1:
            lat = south + span_lat * row / (rows - 1)
        else:
            lat = south
        row_out = []
        for col in range(columns):
            if columns > 1:
                lon = west + span_lon * col / (columns - 1)
            else:
                lon = west
            # Outside the DEM's pixel-edge extent -> no data. The half-pixel
            # margins on either side are the clamp zone for edge posts.
            if lon < d_west or lon > d_east or lat < d_south or lat > d_north:
                row_out.append(NODATA_DM)
                continue
            fx = (lon - d_west) / post_lon - 0.5
            fy = (lat - d_south) / post_lat - 0.5
            fx = min(max(fx, 0.0), dem_columns - 1)
            fy = min(max(fy, 0.0), dem_rows - 1)
            value = _bilinear(samples, fx, fy, dem_columns, dem_rows)
            if value is None:
                row_out.append(NODATA_DM)
                continue
            dm = int(round(value * 10.0))
            if dm < -32767:
                dm = -32767
            elif dm > 32767:
                dm = 32767
            row_out.append(dm)
        out.append(row_out)
    return out


def tile_post_m(bounds_wgs84, columns: int = TILE_COLUMNS) -> float:
    """Real post spacing in metres for a tile cell, the DTM1 ``post_m`` value.

    The mean of the cell's west-east and north-south lengths in metres, divided
    by the number of intervals (``columns - 1``). Matches the constants and the
    convention in ``tools/terrain/grid.py``.
    """
    west, east = float(bounds_wgs84["west"]), float(bounds_wgs84["east"])
    south, north = float(bounds_wgs84["south"]), float(bounds_wgs84["north"])
    lat_mid = (south + north) / 2.0
    width_m = (east - west) * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    height_m = (north - south) * M_PER_DEG_LAT
    return (width_m + height_m) / 2.0 / (columns - 1)


def dem_to_tile(dem_path, tile_id: str, bounds_wgs84, bounds_mm, post_m: float,
                source: str, out_path, columns: int = TILE_COLUMNS,
                rows: int = TILE_ROWS) -> dict:
    """Read a DEMR1 file, resample it onto one tile, and write a DTM1 file.

    Returns the DTM1 header that was written (``dtm.write_tile``'s return).
    """
    dem = decode_dem(dem_path)
    samples_dm = resample_tile(dem, bounds_wgs84, columns, rows)
    return dtm.write_tile(out_path, tile_id, samples_dm, bounds_wgs84, bounds_mm,
                          float(post_m), source)


def read_grid(path) -> dict:
    """Read config/terrain_grid.csv into ``{tile_id: {west, south, east, north}}``."""
    grid = {}
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    header = lines[0].strip().split(",")
    for line in lines[1:]:
        if not line.strip():
            continue
        parts = line.strip().split(",")
        row = dict(zip(header, parts))
        grid[row["tile_id"]] = {k: float(row[k]) for k in ("west", "south", "east", "north")}
    return grid


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dem", required=True, help="path to a DEMR1 JSON (data/clean/pilot_dem.json)")
    ap.add_argument("--grid", required=True, help="path to config/terrain_grid.csv")
    ap.add_argument("--tile-id", required=True, help="tile id to build, e.g. T_3_1")
    ap.add_argument("--out", required=True, help="path to write the .dtm tile")
    ap.add_argument("--source", default="usgs_dem", help="DTM1 source label (default usgs_dem)")
    ap.add_argument("--bounds-mm", default=None,
                    help="optional JSON {west,east,south,north} in EPSG:32618 mm for the header")
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(f"dem: no DEM at {dem_path}", file=sys.stderr)
        return 2
    bounds = read_grid(args.grid).get(args.tile_id)
    if bounds is None:
        print(f"dem: no tile {args.tile_id} in {args.grid}", file=sys.stderr)
        return 2
    bounds_mm = json.loads(args.bounds_mm) if args.bounds_mm else {
        "west": 0, "east": 0, "south": 0, "north": 0
    }

    header = dem_to_tile(
        dem_path, args.tile_id, bounds, bounds_mm,
        tile_post_m(bounds), args.source, args.out,
    )
    dem = decode_dem(dem_path)
    valid = sum(
        1 for row in dem["samples"] for v in row if v is not None
    )
    print(
        "dem: tile %s from %s -> %s (%dx%d, post_m=%.3f, source %s)"
        % (args.tile_id, dem_path, args.out, header["columns"], header["rows"],
           header["post_m"], args.source)
    )
    print(
        "dem: DEM %dx%d, %d valid samples; header nodata=%d, unit=%s"
        % (int(dem["header"]["columns"]), int(dem["header"]["rows"]), valid,
           header["nodata"], header["unit"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
