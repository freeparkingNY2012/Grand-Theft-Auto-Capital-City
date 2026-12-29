#!/usr/bin/env python3
"""Step 3.5.1: draw every pack's buildings and roads, coloured by src.

Usage: python3 tools/pack/preview.py out/preview/pilot_packs.png
Reads out/packs/pilot/*.dcp1 with the Python reader. Standard library
only, including a minimal PNG writer. Buildings are filled by src
(OSM blue, PROC orange, anything else grey); roads are grey lines.
Pack grid lines are drawn in light grey.
"""

import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dcp1  # noqa: E402

W, H = 1200, 640
BG = (245, 245, 240)
GRID = (200, 200, 200)
ROAD = (110, 110, 110)
SRC_COLORS = {"OSM": (70, 110, 200), "PROC": (230, 130, 40)}


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels):
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(raw, 6))
           + _chunk(b"IEND", b""))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)


def main():
    if len(sys.argv) != 2:
        print("usage: python3 tools/pack/preview.py <out.png>")
        return 2
    pack_dir = Path(__file__).resolve().parent.parent.parent / "out" / "packs" / "pilot"
    packs = sorted(pack_dir.glob("*.dcp1"))
    if not packs:
        print("preview FAIL: no packs in out/packs/pilot (run compile first)")
        return 1
    records, bounds_list = [], []
    west = min(float("inf"), *(b["west"] for b in
                 [dcp1.read_pack_with_header(str(p))[0]["bounds"] for p in packs]))
    east = max(b["east"] for b in
               [dcp1.read_pack_with_header(str(p))[0]["bounds"] for p in packs])
    south = min(b["south"] for b in
                [dcp1.read_pack_with_header(str(p))[0]["bounds"] for p in packs])
    north = max(b["north"] for b in
                [dcp1.read_pack_with_header(str(p))[0]["bounds"] for p in packs])
    for p in packs:
        header, recs = dcp1.read_pack_with_header(str(p))
        bounds_list.append(header["bounds"])
        records.extend(recs)

    def xy(lon, lat):
        x = int((lon - west) / (east - west) * (W - 1))
        y = H - 1 - int((lat - south) / (north - south) * (H - 1))
        return x, y

    pixels = [[BG] * W for _ in range(H)]

    def plot(x, y, color):
        if 0 <= x < W and 0 <= y < H:
            pixels[y][x] = color

    def line(p0, p1, color, thick=1):
        dx, dy = abs(p1[0] - p0[0]), -abs(p1[1] - p0[1])
        sx = 1 if p0[0] < p1[0] else -1
        sy = 1 if p0[1] < p1[1] else -1
        err, x, y = dx + dy, p0[0], p0[1]
        while True:
            for ox in range(thick):
                for oy in range(thick):
                    plot(x + ox, y + oy, color)
            if x == p1[0] and y == p1[1]:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    for b in bounds_list:
        x0, y1 = xy(b["west"], b["north"])
        x1, y0 = xy(b["east"], b["south"])
        for x in range(x0, x1 + 1):
            plot(x, y0, GRID)
            plot(x, y1, GRID)
        for y in range(y0, y1 + 1):
            plot(x0, y, GRID)
            plot(x1, y, GRID)

    for rec in records:
        if rec["type"] == "building":
            ring = [xy(lon, lat) for lon, lat in rec["ring"]]
            color = SRC_COLORS.get(rec["src"], (150, 150, 150))
            ys = [p[1] for p in ring]
            for y in range(min(ys), max(ys) + 1):
                xs = []
                for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
                    if y0 == y1:
                        continue
                    if min(y0, y1) <= y < max(y0, y1) or (y == max(y0, y1) and y == ys[-1]):
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
                xs.sort()
                for xa, xb in zip(xs[::2], xs[1::2]):
                    for x in range(int(xa), int(xb) + 1):
                        plot(x, y, color)
    for rec in records:
        if rec["type"] == "road":
            pts = [xy(lon, lat) for lon, lat in rec["nodes"]]
            for a, b in zip(pts, pts[1:]):
                line(a, b, ROAD, thick=2)

    write_png(sys.argv[1], pixels)
    print(f"preview: {len(records)} records from {len(packs)} packs -> {sys.argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
