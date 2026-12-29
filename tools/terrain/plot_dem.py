#!/usr/bin/env python3
"""Draw the pilot elevation as a grey PNG and print its min, max and mean (step 5.2.4).

Standard library only (the PNG is written with zlib and struct). Reads the
DEMR1 clip written by tools/terrain/extract_dem.py through tools/terrain/dem.py.
Nodata samples are drawn black and left out of the statistics.

Usage: python3 tools/terrain/plot_dem.py OUT.png [DEM.json]
       (DEM.json defaults to data/clean/pilot_dem.json, which exists on the
        data-pilot runner, not in the sandbox)
"""

import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dem  # noqa: E402

DEFAULT_DEM = ROOT / "data" / "clean" / "pilot_dem.json"
NODATA_M = -9999.0


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_grey_png(path, width: int, height: int, gray_rows) -> None:
    """gray_rows: height rows of width 0-255 ints, top row first."""
    raw = bytearray()
    for row in gray_rows:
        raw.append(0)  # filter type: none
        raw.extend(row)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)


def _valid(v: float, nodata: float) -> bool:
    return v != nodata and math.isfinite(v)


def elevation_stats(samples, nodata: float = NODATA_M):
    """(min, max, mean) of the valid heights in metres, and the valid count."""
    valid = [v for row in samples for v in row if _valid(v, nodata)]
    if not valid:
        raise ValueError("the DEM has no valid samples")
    return min(valid), max(valid), sum(valid) / len(valid), len(valid)


def plot(samples, out_path, nodata: float = NODATA_M) -> tuple:
    low, high, mean, count = elevation_stats(samples, nodata)
    span = (high - low) or 1.0
    rows = len(samples)
    cols = len(samples[0])
    # Draw north at the top: the samples run south to north.
    gray_rows = []
    for r in range(rows - 1, -1, -1):
        line = bytearray(cols)
        for c in range(cols):
            v = samples[r][c]
            line[c] = int(round((v - low) / span * 255)) if _valid(v, nodata) else 0
        gray_rows.append(line)
    write_grey_png(out_path, cols, rows, gray_rows)
    return low, high, mean, count


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    out_path = argv[0]
    dem_path = argv[1] if len(argv) > 1 else DEFAULT_DEM
    clip = dem.load_dem(dem_path)
    header = clip["header"]
    nodata = float(header.get("nodata", NODATA_M))
    low, high, mean, count = plot(clip["samples"], out_path, nodata)
    print(f"DEM {Path(dem_path).name}: {header['columns']} x {header['rows']} samples, {count} valid")
    print(f"min {low:.2f} m  max {high:.2f} m  mean {mean:.2f} m")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
