#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG and print its height stats (step 5.2.4).

Reads the DEMR1 file from tools/terrain/extract_dem.py (default
data/clean/pilot_dem.json) with tools/terrain/dem.py, maps valid heights to
grey (lowest = black, highest = white; no-data = mid-dark grey 40), and writes
an 8-bit grayscale PNG with the Python standard library only.

Usage:
    python3 tools/terrain/plot_dem.py out/preview/pilot_elevation.png
    python3 tools/terrain/plot_dem.py --input data/clean/pilot_dem.json out/preview/pilot_elevation.png

Prints min, max and mean height in metres over valid samples, so the DONE line
can quote them.
"""

from __future__ import annotations

import argparse
import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dem  # noqa: E402

DEFAULT_INPUT = ROOT / "data/clean/pilot_dem.json"
NODATA_GREY = 40


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_grey_png(path, width: int, height: int, pixels) -> None:
    """Write an 8-bit grayscale PNG. `pixels[y][x]` is 0..255, y = 0 at the top."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter type None
        raw.extend(row)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png)


def masked(d: dict) -> list[list]:
    """Samples as metres with None where the source had no data (nodata or non-finite)."""
    nodata = float(d["header"]["nodata"])
    return [[None if (v == nodata or not math.isfinite(v)) else v for v in row] for row in d["samples"]]


def stats(grid) -> tuple[float, float, float, int]:
    """(min, max, mean, valid count) over the valid heights in metres."""
    valid = [v for row in grid for v in row if v is not None]
    if not valid:
        raise ValueError("no valid heights in the DEM")
    return min(valid), max(valid), sum(valid) / len(valid), len(valid)


def render(grid) -> list[list[int]]:
    """Grey levels, north at the top of the image (grid row 0 is the south edge)."""
    low, high, _mean, _n = stats(grid)
    span = (high - low) or 1.0
    image = []
    for row in reversed(grid):
        line = []
        for v in row:
            if v is None:
                line.append(NODATA_GREY)
            else:
                line.append(int(round((v - low) / span * 255)))
        image.append(line)
    return image


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", help="PNG path to write, e.g. out/preview/pilot_elevation.png")
    ap.add_argument("--input", default=str(DEFAULT_INPUT))
    args = ap.parse_args(argv)

    source = Path(args.input)
    if not source.exists():
        print(f"plot_dem: {source} is missing; run tools/terrain/extract_dem.py first", file=sys.stderr)
        return 1
    grid = masked(dem.load_dem(source))
    low, high, mean, valid = stats(grid)
    image = render(grid)
    write_grey_png(args.out, len(grid[0]), len(grid), image)
    print(
        "plot_dem: %dx%d px, %d valid samples, min_m=%.2f max_m=%.2f mean_m=%.2f -> %s"
        % (len(grid[0]), len(grid), valid, low, high, mean, args.out)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
