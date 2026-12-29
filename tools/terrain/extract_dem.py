#!/usr/bin/env python3
"""Clip the downloaded DEM to the pilot box (backlog 5.2.2).

Reads the usgs_dem GeoTIFF tile (config/sources.yaml; downloaded on the
runner by .github/workflows/data-pilot.yml) with the reader core in
tools/data/elevation.py (TIFF LZW + TN3 predictor 3 capable), cuts out
the float32 window covering config/pilot.yaml's bounds_wgs84, and
writes it as a small uncompressed GeoTIFF (data/raw/usgs_dem_pilot.tif)
for tools/terrain/dem.py (5.2.3) to resample into DTM1 tiles.

Evidence: prints the clip's sample count and height range, and appends
the clipped file's sha256 plus a count line to sha256.txt — the file
the data-pilot report embeds verbatim in its body (the D-021 pattern),
so the runner's own report line proves the clip happened.

Usage: python3 tools/terrain/extract_dem.py [--dem PATH] [--out PATH]
       [--pilot config/pilot.yaml] [--sha-file sha256.txt]
"""

import argparse
import hashlib
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "terrain"))

import elevation  # noqa: E402
import grid as terrain_grid  # noqa: E402

DEFAULT_DEM = ROOT / "data" / "raw" / "USGS_13_n38w077.tif"
DEFAULT_OUT = ROOT / "data" / "raw" / "usgs_dem_pilot.tif"
EPS = 1e-9


def clip_window(dem, west, south, east, north):
    """Inclusive (c0, c1, r0, r1) pixel range whose centres lie in the box."""
    c0 = math.ceil((west - dem.tie_x) / dem.scale_x - 0.5 - EPS)
    c1 = math.floor((east - dem.tie_x) / dem.scale_x - 0.5 + EPS)
    r0 = math.ceil((dem.tie_y - north) / dem.scale_y - 0.5 - EPS)
    r1 = math.floor((dem.tie_y - south) / dem.scale_y - 0.5 + EPS)
    c0, c1 = max(c0, 0), min(c1, dem.width - 1)
    r0, r1 = max(r0, 0), min(r1, dem.height - 1)
    if c1 < c0 or r1 < r0:
        raise ValueError(
            f"clip window empty: box west={west} south={south} east={east} north={north} "
            f"against DEM {dem.width}x{dem.height} tie=({dem.tie_x},{dem.tie_y}) "
            f"scale=({dem.scale_x},{dem.scale_y})"
        )
    return c0, c1, r0, r1


def clip_grid(dem, west, south, east, north):
    """The DEM window covering the box, as a new DemGrid (float32 rows)."""
    c0, c1, r0, r1 = clip_window(dem, west, south, east, north)
    rows = []
    for r in range(r0, r1 + 1):
        src = dem.rows[r]
        rows.append(src[c0 : c1 + 1] if src.typecode == "f" else _to_f32(src[c0 : c1 + 1]))
    return elevation.DemGrid(
        c1 - c0 + 1,
        r1 - r0 + 1,
        rows,
        dem.tie_x + c0 * dem.scale_x,
        dem.tie_y - r0 * dem.scale_y,
        dem.scale_x,
        dem.scale_y,
        dem.nodata,
    )


def _to_f32(values):
    from array import array

    out = array("f")
    out.frombytes(struct.pack("<" + "f" * len(values), *values))
    if struct.pack("=f", 1.0) != struct.pack("<f", 1.0):
        out.byteswap()
    return out


def write_tiff_float(path, grid, rows_per_strip=64):
    """Write a minimal little-endian uncompressed float32 GeoTIFF that
    tools/data/elevation.py's reader can read back. North-up, scale +
    tiepoint georeferencing, optional GDAL_NODATA tag."""
    en = "<"
    width, height = grid.width, grid.height
    strips = []
    for s in range(0, height, rows_per_strip):
        blob = bytearray()
        for row in grid.rows[s : s + rows_per_strip]:
            blob += struct.pack(en + "f" * len(row), *row)
        strips.append(bytes(blob))

    entries = [
        (256, 4, [width]),
        (257, 4, [height]),
        (258, 3, [32]),
        (259, 3, [1]),
        (262, 3, [1]),
        (273, 4, [0] * len(strips)),  # filled below
        (277, 3, [1]),
        (278, 3, [rows_per_strip]),
        (279, 4, [len(b) for b in strips]),
        (284, 3, [1]),
        (317, 3, [1]),
        (33550, 12, [grid.scale_x, grid.scale_y, 0.0]),
        (33922, 12, [0.0, 0.0, 0.0, grid.tie_x, grid.tie_y, 0.0]),
        (339, 3, [3]),
    ]
    if grid.nodata is not None:
        entries.append((42113, 2, (repr(grid.nodata) + "\x00").encode("ascii")))
    entries.sort(key=lambda e: e[0])

    fmt = {2: "s", 3: "H", 4: "I", 12: "d"}
    ifd_size = 2 + 12 * len(entries) + 4
    ext_off = 8 + ifd_size
    encoded = []
    for tag, typ, vals in entries:
        if typ == 2:
            blob, count = vals, len(vals)
        else:
            blob = struct.pack(en + fmt[typ] * len(vals), *vals)
            count = len(vals)
        encoded.append([tag, typ, count, blob])
    ext_positions = []
    ext_size = 0
    for item in encoded:
        if len(item[3]) > 4:
            ext_positions.append(ext_size)
            ext_size += len(item[3]) + (len(item[3]) % 2)
        else:
            ext_positions.append(None)
    strip_start = ext_off + ext_size
    strip_offsets = []
    pos = strip_start
    for b in strips:
        strip_offsets.append(pos)
        pos += len(b)
    for item in encoded:
        if item[0] == 273:
            item[3] = struct.pack(en + "I" * len(strips), *strip_offsets)

    out = bytearray()
    out += b"II" + struct.pack(en + "HI", 42, 8)
    out += struct.pack(en + "H", len(entries))
    for item, p in zip(encoded, ext_positions):
        blob = item[3]
        if p is None:
            field = blob + b"\x00" * (4 - len(blob))
        else:
            field = struct.pack(en + "I", ext_off + p)
        out += struct.pack(en + "HHI", item[0], item[1], item[2]) + field
    out += struct.pack(en + "I", 0)
    assert len(out) == ext_off
    ext = bytearray()
    for item, p in zip(encoded, ext_positions):
        if p is not None:
            assert len(ext) == p
            ext += item[3]
            ext += b"\x00" * (len(item[3]) % 2)
    out += ext
    assert len(out) == strip_start
    for b in strips:
        out += b
    Path(path).write_bytes(bytes(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Clip the usgs_dem DEM to the pilot box (5.2.2).")
    ap.add_argument("--dem", default=str(DEFAULT_DEM), help="source DEM GeoTIFF")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="clipped GeoTIFF to write")
    ap.add_argument("--pilot", default=str(ROOT / "config" / "pilot.yaml"), help="pilot box YAML")
    ap.add_argument(
        "--sha-file",
        default="sha256.txt",
        help="append evidence lines here ('' to skip)",
    )
    args = ap.parse_args(argv)

    dem_path = Path(args.dem)
    if not dem_path.is_file():
        print(
            f"extract_dem: DEM not found at {dem_path}: the runner download step in "
            ".github/workflows/data-pilot.yml fetches it (usgs_dem in config/sources.yaml)",
            file=sys.stderr,
        )
        return 2
    west, east, south, north = terrain_grid.read_bounds(Path(args.pilot))
    dem = elevation.read_tiff_float(dem_path)
    info = getattr(dem, "tiff_info", {})
    clipped = clip_grid(dem, west, south, east, north)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_tiff_float(out_path, clipped)

    values = []
    nodata_count = 0
    for row in clipped.rows:
        for v in row:
            if v != v or (clipped.nodata is not None and v == clipped.nodata):
                nodata_count += 1
            else:
                values.append(float(v))
    if not values:
        print("extract_dem: clip contains no valid samples", file=sys.stderr)
        return 1
    count = len(values)
    print(
        f"extract_dem: clipped {count} samples ({clipped.width}x{clipped.height} px) "
        f"from {dem_path.name} (compression={info.get('compression')} "
        f"predictor={info.get('predictor')} bits={info.get('bits')}) -> {out_path}"
    )
    print(
        f"extract_dem: pilot range min {min(values):.2f} m max {max(values):.2f} m "
        f"mean {sum(values) / count:.2f} m nodata {nodata_count}"
    )
    if args.sha_file:
        digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
        with open(args.sha_file, "a", encoding="utf-8") as fh:
            fh.write(f"{digest}  {out_path}\n")
            fh.write(f"extract_dem samples {count} ({clipped.width}x{clipped.height}) {out_path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
