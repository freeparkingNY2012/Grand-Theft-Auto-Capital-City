#!/usr/bin/env python3
"""Clip elevation tiles to the pilot box (step 5.2.2).

Reads AWS Terrain Tiles terrarium PNGs (source `dc_dem` in
config/sources.yaml) from data/raw/terrain_tiles/<zoom>/<x>/<y>.png,
decodes elevation in metres as red*256 + green + blue/256 - 32768,
keeps the pixels whose centres fall inside the pilot box
(config/pilot.yaml), and writes data/clean/dem.json:

  {"src": "DEM", "zoom": 15, "spacing_m": <approx metres per pixel>,
   "west": .., "south": .., "east": .., "north": .. (pixel-centre extent),
   "cols": .., "rows": .., "heights": [row-major, north row first],
   "tiles": {"<x>/<y>": "<sha256 of the tile file>", ...}}

Rows run north to south, columns west to east, so heights[row*cols+col]
is the elevation at (west + col*spacing, north - row*spacing) in the
Web Mercator pixel grid of the tiles. PNG decoding is stdlib-only
(zlib + filter undo); interlaced PNGs are refused with a clear message.

Run: python3 tools/data/dem_pilot.py --pilot
Exit 2 with a needs-data message listing every missing tile.
"""

import argparse
import hashlib
import json
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TILE_PX = 256


# ---------------------------------------------------------------- PNG decode

def read_png_rgb(path):
    """Decode an 8-bit RGB/RGBA PNG to (width, height, bytearray RGB)."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    pos = 8
    idat = bytearray()
    width = height = colour_type = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, colour_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk)
            if depth != 8:
                raise ValueError(f"{path}: unsupported bit depth {depth}")
            if interlace != 0:
                raise ValueError(f"{path}: interlaced PNG not supported")
            if colour_type not in (2, 6):
                raise ValueError(f"{path}: unsupported colour type {colour_type}")
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    if width is None:
        raise ValueError(f"{path}: no IHDR chunk")
    channels = 3 if colour_type == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    out = bytearray(width * height * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ftype = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(channels, stride):
                row[i] = (row[i] + row[i - channels]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = row[i - channels] if i >= channels else 0
                row[i] = (row[i] + ((left + prev[i]) // 2)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - c - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pred) & 0xFF
        elif ftype != 0:
            raise ValueError(f"{path}: unknown PNG filter {ftype}")
        for x in range(width):
            src = x * channels
            dst = (y * width + x) * 3
            out[dst:dst + 3] = row[src:src + 3]
        prev = row
    return width, height, out


# ---------------------------------------------------------------- tile maths

def lon_to_tile_x(lon, zoom):
    return (lon + 180.0) / 360.0 * (2 ** zoom)


def lat_to_tile_y(lat, zoom):
    lat_rad = math.radians(lat)
    return (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * (2 ** zoom)


def pixel_lon(gx, zoom):
    return (gx + 0.5) / (TILE_PX * 2 ** zoom) * 360.0 - 180.0


def pixel_lat(gy, zoom):
    n = TILE_PX * 2 ** zoom
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (gy + 0.5) / n))))


def tiles_for_box(box, zoom):
    x0 = int(math.floor(lon_to_tile_x(box["west"], zoom)))
    x1 = int(math.floor(lon_to_tile_x(box["east"], zoom)))
    y0 = int(math.floor(lat_to_tile_y(box["north"], zoom)))
    y1 = int(math.floor(lat_to_tile_y(box["south"], zoom)))
    return [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]


def load_box(path):
    text = Path(path).read_text(encoding="utf-8")
    box = {}
    for key in ("west", "east", "south", "north"):
        m = re.search(rf"^\s*{key}:\s*(-?[\d.]+)", text, re.MULTILINE)
        if not m:
            raise ValueError(f"pilot box key {key!r} not found in {path}")
        box[key] = float(m.group(1))
    return box


# ---------------------------------------------------------------- main path

def build_grid(box, raw_dir, zoom):
    """Return (grid dict, missing tile paths)."""
    tiles = tiles_for_box(box, zoom)
    missing = []
    decoded = {}
    hashes = {}
    for tx, ty in tiles:
        path = Path(raw_dir) / str(zoom) / str(tx) / f"{ty}.png"
        if not path.exists():
            missing.append(path)
            continue
        hashes[f"{tx}/{ty}"] = hashlib.sha256(path.read_bytes()).hexdigest()
        decoded[(tx, ty)] = read_png_rgb(path)
    if missing:
        return None, missing

    gx0 = int(math.floor(lon_to_tile_x(box["west"], zoom) * TILE_PX))
    gx1 = int(math.floor(lon_to_tile_x(box["east"], zoom) * TILE_PX))
    gy0 = int(math.floor(lat_to_tile_y(box["north"], zoom) * TILE_PX))
    gy1 = int(math.floor(lat_to_tile_y(box["south"], zoom) * TILE_PX))
    cols_gx = [gx for gx in range(gx0, gx1 + 1) if box["west"] <= pixel_lon(gx, zoom) <= box["east"]]
    rows_gy = [gy for gy in range(gy0, gy1 + 1) if box["south"] <= pixel_lat(gy, zoom) <= box["north"]]
    if not cols_gx or not rows_gy:
        return None, []

    heights = []
    for gy in rows_gy:
        ty, py = divmod(gy, TILE_PX)
        for gx in cols_gx:
            tx, px = divmod(gx, TILE_PX)
            _w, _h, rgb = decoded[(tx, ty)]
            off = (py * TILE_PX + px) * 3
            r, g, b = rgb[off], rgb[off + 1], rgb[off + 2]
            heights.append(round(r * 256 + g + b / 256.0 - 32768.0, 3))

    west, east = pixel_lon(cols_gx[0], zoom), pixel_lon(cols_gx[-1], zoom)
    north, south = pixel_lat(rows_gy[0], zoom), pixel_lat(rows_gy[-1], zoom)
    spacing_m = (east - west) / max(len(cols_gx) - 1, 1) * 111320.0 * math.cos(math.radians(box["south"]))
    grid = {
        "src": "DEM",
        "zoom": zoom,
        "spacing_m": round(spacing_m, 3),
        "west": round(west, 6),
        "south": round(south, 6),
        "east": round(east, 6),
        "north": round(north, 6),
        "cols": len(cols_gx),
        "rows": len(rows_gy),
        "heights": heights,
        "tiles": hashes,
    }
    return grid, []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="clip the pilot box (default paths)")
    parser.add_argument("--raw-dir", default=str(ROOT / "data" / "raw" / "terrain_tiles"))
    parser.add_argument("--out", default=str(ROOT / "data" / "clean" / "dem.json"))
    parser.add_argument("--config", default=str(ROOT / "config" / "pilot.yaml"))
    parser.add_argument("--zoom", type=int, default=15)
    args = parser.parse_args()

    box = load_box(args.config)
    grid, missing = build_grid(box, args.raw_dir, args.zoom)
    if missing:
        listed = "\n".join(f"  {p}" for p in missing)
        print(f"dem: no elevation tile(s) for the pilot box at zoom {args.zoom}; "
              f"download them first (source dc_dem in config/sources.yaml, runner step 5.2.1):\n{listed}",
              file=sys.stderr)
        return 2
    if grid is None:
        print("dem: no tile pixels fall inside the pilot box", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(grid) + "\n", encoding="utf-8")
    print(f"dem: {grid['cols']}x{grid['rows']} grid -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
