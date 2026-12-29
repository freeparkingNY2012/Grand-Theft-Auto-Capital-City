#!/usr/bin/env python3
"""Download the USGS 3DEP elevation tile and report what it holds (step 5.2.2).

The Arena sandbox cannot reach `prd-tnm.s3.amazonaws.com`, so the download runs
on a GitHub runner (D-012, D-021) and the numbers come back through the
`data-report-<run>` body. This tool is what the runner calls.

What it does, and what it deliberately does not:

- downloads the GeoTIFF named in `config/sources.yaml` under `usgs_dem`, records
  its size and sha256, and prints them so they can be pasted back;
- reads the TIFF's own directory with `struct` - size, sample type, compression,
  tile or strip layout, nodata, pixel scale, tie point, the CRS codes - because
  the next step (5.2.3) needs to know whether a standard-library reader is
  possible at all;
- works out which window of the DEM covers the pilot box and counts its sample
  posts. That count is a real answer to "how many posts are in the box" that
  needs no pixel decoder: it comes from the geotransform.

It does NOT decode pixel values. Every USGS 3DEP GeoTIFF published today is
compressed (LZW or Deflate, sometimes with a predictor), and LZW is not in the
standard library; decoding is step 5.2.3's problem, and this tool says which
compression it found so that step knows what it is up against.

Usage:
    python3 tools/terrain/extract_dem.py
    python3 tools/terrain/extract_dem.py --md reports/dem_clip.md
    python3 tools/terrain/extract_dem.py --url <other tile> --out data/raw/x.tif
"""

from __future__ import annotations

import argparse
import hashlib
import re
import struct
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

COMPRESSION = {
    1: "none (uncompressed)",
    5: "LZW - not in the standard library",
    6: "JPEG (old-style)",
    7: "JPEG",
    8: "Deflate (zlib) - readable with zlib",
    32773: "PackBits - readable, not implemented here",
    32946: "Deflate (zlib) - readable with zlib",
    50000: "Zstandard - not in the standard library",
}

TAG_WIDTH = 256
TAG_LENGTH = 257
TAG_BITS = 258
TAG_COMPRESSION = 259
TAG_STRIP_OFFSETS = 273
TAG_SAMPLES_PER_PIXEL = 277
TAG_ROWS_PER_STRIP = 278
TAG_STRIP_COUNTS = 279
TAG_TILE_WIDTH = 322
TAG_TILE_LENGTH = 323
TAG_TILE_OFFSETS = 324
TAG_TILE_COUNTS = 325
TAG_SAMPLE_FORMAT = 339
TAG_PIXEL_SCALE = 33550
TAG_TIEPOINT = 33922
TAG_TRANSFORM = 34264
TAG_GEOKEYS = 34735
TAG_NODATA = 42113

TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8}


def read_sources(path: Path) -> dict:
    """Pull `url` and `file` out of the usgs_dem entry without PyYAML.

    The runner may not have PyYAML, and this needs exactly two scalars. A real
    YAML library is used when one happens to be installed.
    """
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        entry = data["sources"]["usgs_dem"]
        return {"url": entry["url"], "file": entry["file"]}
    except Exception:
        pass
    block = text.split("usgs_dem:", 1)
    if len(block) != 2:
        raise SystemExit("extract_dem: config/sources.yaml has no usgs_dem entry")
    body = block[1]
    out = {}
    for key in ("url", "file"):
        match = re.search(rf"^\s+{key}:\s*(\S+)", body, re.MULTILINE)
        if not match:
            raise SystemExit(f"extract_dem: usgs_dem has no {key}")
        out[key] = match.group(1)
    return out


def parse_tiff(path: Path) -> dict:
    """Read the first IFD of a TIFF and return the tags this tool needs."""
    raw = path.read_bytes()
    if len(raw) < 8:
        raise SystemExit("extract_dem: file is too short to be a TIFF")
    if raw[:2] == b"II":
        endian = "<"
    elif raw[:2] == b"MM":
        endian = ">"
    else:
        raise SystemExit("extract_dem: not a TIFF (no II or MM marker)")
    magic = struct.unpack(endian + "H", raw[2:4])[0]
    if magic == 42:
        ifd_offset = struct.unpack(endian + "I", raw[4:8])[0]
    elif magic == 43:  # BigTIFF
        raise SystemExit("extract_dem: BigTIFF is not handled (this tool reads classic TIFF only)")
    else:
        raise SystemExit(f"extract_dem: unknown TIFF magic {magic}")

    count = struct.unpack(endian + "H", raw[ifd_offset:ifd_offset + 2])[0]
    tags = {}
    for i in range(count):
        entry = ifd_offset + 2 + i * 12
        tag, kind, n = struct.unpack(endian + "HHI", raw[entry:entry + 8])
        size = TYPE_SIZES.get(kind, 1) * n
        payload = raw[entry + 8:entry + 12] if size <= 4 else raw[
            struct.unpack(endian + "I", raw[entry + 8:entry + 12])[0]:][:size]
        fmt = {1: "B", 3: "H", 4: "I", 5: "I", 11: "f", 12: "d"}.get(kind)
        if fmt is None:
            tags[tag] = payload.decode("ascii", "replace").strip("\x00")
            continue
        if kind == 5:  # rational: pairs of uint32
            values = struct.unpack(endian + "I" * (2 * n), payload[:4 * 2 * n])
            tags[tag] = tuple(values[k] / values[k + 1] for k in range(0, len(values), 2) if values[k + 1])
        else:
            tags[tag] = struct.unpack(endian + fmt * n, payload[:TYPE_SIZES[kind] * n if kind != 2 else n])
    return {
        "endian": "little" if endian == "<" else "big",
        "width": int((tags.get(TAG_WIDTH) or (0,))[0]),
        "length": int((tags.get(TAG_LENGTH) or (0,))[0]),
        "bits": tuple(tags.get(TAG_BITS) or ()),
        "compression": int((tags.get(TAG_COMPRESSION) or (1,))[0]),
        "samples": int((tags.get(TAG_SAMPLES_PER_PIXEL) or (1,))[0]),
        "sample_format": int((tags.get(TAG_SAMPLE_FORMAT) or (1,))[0]),
        "rows_per_strip": int((tags.get(TAG_ROWS_PER_STRIP) or (0,))[0]) or None,
        "strips": len(tags.get(TAG_STRIP_OFFSETS) or ()),
        "tile": (int((tags.get(TAG_TILE_WIDTH) or (0,))[0]),
                 int((tags.get(TAG_TILE_LENGTH) or (0,))[0])),
        "tiles": len(tags.get(TAG_TILE_OFFSETS) or ()),
        "pixel_scale": tuple(tags.get(TAG_PIXEL_SCALE) or ()),
        "tiepoint": tuple(tags.get(TAG_TIEPOINT) or ()),
        "transform": tuple(tags.get(TAG_TRANSFORM) or ()),
        "geokeys": tuple(tags.get(TAG_GEOKEYS) or ()),
        "nodata": tags.get(TAG_NODATA),
    }


def geokeys(info: dict) -> list:
    """Turn the GeoKey directory into readable lines (key id -> short value)."""
    keys = info.get("geokeys") or ()
    if len(keys) < 4:
        return []
    out = []
    for i in range(keys[3]):
        base = 4 + i * 4
        if base + 3 >= len(keys):
            break
        key, location, _count, value = keys[base:base + 4]
        if location == 0:  # the value is inline
            out.append(f"{key}={value}")
        else:  # the value lives in another tag; report where, not what
            out.append(f"{key}=see tag {location}")
    return out


def window_for_box(info: dict, box: dict) -> dict:
    """Pixel window covering the box, from the geotransform (no reprojection)."""
    scale = info.get("pixel_scale") or ()
    tie = info.get("tiepoint") or ()
    if len(scale) < 2 or len(tie) < 6:
        return {"ok": False, "why": "no ModelPixelScaleTag or ModelTiepointTag"}
    scale_x, scale_y = float(scale[0]), float(scale[1])
    lon0, lat0 = float(tie[3]), float(tie[4])  # raster x,y of the tie point is tie[0],tie[1]
    col0, row0 = float(tie[0]), float(tie[1])
    # north-up raster: lon grows with column, lat falls with row
    def col_of(lon: float) -> float:
        return col0 + (lon - lon0) / scale_x

    def row_of(lat: float) -> float:
        return row0 + (lat0 - lat) / scale_y

    left = max(0.0, col_of(box["west"]))
    right = min(float(info["width"]), col_of(box["east"]))
    top = max(0.0, row_of(box["north"]))
    bottom = min(float(info["length"]), row_of(box["south"]))
    if right <= left or bottom <= top:
        return {"ok": False, "why": "the box falls outside the tile",
                "cols": [left, right], "rows": [top, bottom]}
    # round to a micrometre of a pixel before truncating, or float noise turns a
    # box that ends exactly on a post boundary into one post fewer
    left_r, right_r = round(left, 6), round(right, 6)
    top_r, bottom_r = round(top, 6), round(bottom, 6)
    cols = int(right_r) - int(left_r)
    rows = int(bottom_r) - int(top_r)
    # A box that crosses the tile edge is clipped, not stretched: say so, because
    # the samples it loses live in the neighbouring tile.
    tile_west, tile_east = lon0, lon0 + info["width"] * scale_x
    tile_north, tile_south = lat0, lat0 - info["length"] * scale_y
    beyond = []
    if box["west"] < tile_west:
        beyond.append(f"west by {(tile_west - box['west']) * 3600:.1f} arc-seconds")
    if box["east"] > tile_east:
        beyond.append(f"east by {(box['east'] - tile_east) * 3600:.1f} arc-seconds")
    if box["north"] > tile_north:
        beyond.append(f"north by {(box['north'] - tile_north) * 3600:.1f} arc-seconds")
    if box["south"] < tile_south:
        beyond.append(f"south by {(tile_south - box['south']) * 3600:.1f} arc-seconds")
    return {"ok": True, "cols": [int(left_r), int(right_r)], "rows": [int(top_r), int(bottom_r)],
            "samples": cols * rows, "scale": [scale_x, scale_y],
            "lon0": lon0, "lat0": lat0, "beyond": beyond,
            "clipped": bool(beyond)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--md", default=None)
    parser.add_argument("--box", default=str(ROOT / "config/pilot.yaml"))
    parser.add_argument("--sources", default=str(ROOT / "config/sources.yaml"))
    args = parser.parse_args()

    entry = read_sources(Path(args.sources))
    url = args.url or entry["url"]
    out = Path(args.out or entry["file"])
    out.parent.mkdir(parents=True, exist_ok=True)

    print(f"dem: url {url}")
    if not out.is_file():
        request = urllib.request.Request(url, headers={"User-Agent": "capital-city-data-pilot"})
        with urllib.request.urlopen(request, timeout=180) as response, open(out, "wb") as fh:
            while True:
                chunk = response.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
    data = out.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    print(f"dem: bytes {len(data)} {out}")
    print(f"dem: sha256 {digest} {out}")

    info = parse_tiff(out)
    comp = COMPRESSION.get(info["compression"], f"tag value {info['compression']}")
    print(f"dem: tiff {info['width']} x {info['length']} pixels, {info['endian']}-endian")
    print(f"dem: bits {info['bits']}, sample format {info['sample_format']}, "
          f"samples per pixel {info['samples']}")
    print(f"dem: compression {info['compression']} ({comp})")
    if info["tile"][0]:
        print(f"dem: tiled {info['tile'][0]} x {info['tile'][1]}, {info['tiles']} tiles")
    else:
        print(f"dem: strips of {info['rows_per_strip']} rows, {info['strips']} strips")
    print(f"dem: nodata {info['nodata']}")
    print(f"dem: pixel scale {info['pixel_scale']}")
    print(f"dem: tie point {info['tiepoint']}")
    keys = geokeys(info)
    if keys:
        print("dem: geokeys " + " ".join(keys[:8]))

    sys.path.insert(0, str(ROOT / "tools"))
    try:
        from check_pilot import load_pilot  # type: ignore
        pilot, _parser = load_pilot(str(args.box))  # returns (data, parser name)
        box = pilot["bounds_wgs84"]
        box = {k: float(box[k]) for k in ("west", "east", "south", "north")}
    except Exception as exc:  # the box is a convenience, not the point
        print(f"dem: could not read the pilot box ({exc}); no window computed")
        box = None

    window = window_for_box(info, box) if box else {"ok": False, "why": "no box"}
    if window.get("ok"):
        print(f"dem: pilot box covers columns {window['cols'][0]}..{window['cols'][1]} "
              f"rows {window['rows'][0]}..{window['rows'][1]}")
        print(f"dem: samples inside the pilot box: {window['samples']}")
        if window.get("beyond"):
            print("dem: the box leaves this tile " + ", ".join(window["beyond"])
                  + " - those samples are in the neighbouring tile")
        print(f"dem: ground sample distance {window['scale'][0] * 3600:.2f} arc-seconds")
    else:
        print(f"dem: no window: {window.get('why')}")
        print("dem: samples inside the pilot box: 0")

    if args.md:
        rows = [
            "# DEM tile, step 5.2.2",
            "",
            "Written by `tools/terrain/extract_dem.py` on the runner that could reach",
            "`prd-tnm.s3.amazonaws.com`. Pixel values are not decoded here: this is the",
            "tile's own directory, its digest, and the window that covers the pilot box.",
            "",
            f"- url: `{url}`",
            f"- file: `{out}`",
            f"- bytes: {len(data)}",
            f"- sha256: `{digest}`",
            f"- size: {info['width']} x {info['length']} pixels, {info['endian']}-endian",
            f"- samples: {info['bits']} bits, format {info['sample_format']}, "
            f"{info['samples']} per pixel",
            f"- compression: {info['compression']} ({comp})",
            f"- layout: " + (f"tiled {info['tile'][0]} x {info['tile'][1]}, {info['tiles']} tiles"
                             if info["tile"][0] else
                             f"strips of {info['rows_per_strip']} rows, {info['strips']} strips"),
            f"- nodata: {info['nodata']}",
            f"- pixel scale: {info['pixel_scale']}",
            f"- tie point: {info['tiepoint']}",
            f"- geokeys: {' '.join(keys[:10]) if keys else 'none'}",
        ]
        if window.get("ok"):
            rows += [
                f"- pilot box window: columns {window['cols'][0]}..{window['cols'][1]}, "
                f"rows {window['rows'][0]}..{window['rows'][1]}",
                f"- samples inside the pilot box: {window['samples']}",
                ("- the box leaves this tile: " + ", ".join(window["beyond"])
                 if window.get("beyond") else "- the box is entirely inside this tile"),
                f"- ground sample distance: {window['scale'][0] * 3600:.2f} arc-seconds",
            ]
        else:
            rows += [f"- pilot box window: none ({window.get('why')})",
                     "- samples inside the pilot box: 0"]
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text("\n".join(rows) + "\n", encoding="utf-8")
        print(f"dem: wrote {args.md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
