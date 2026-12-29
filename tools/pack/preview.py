#!/usr/bin/env python3
"""Draw compiled packs coloured by src tag (step 3.5.1).

Usage: python3 tools/pack/preview.py out/preview/pilot_packs.png [packs-dir]

Reads every *.dcp in the packs dir (default out/packs/pilot) with the
Python DCP1 reader, draws buildings filled by src_height colour and roads
as lines by src_highway colour, and writes a stdlib-only PNG. Pack cells
with no records stay blank, which is how empty synthetic packs show up.
"""
from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
import dcp1  # noqa: E402

W, H = 1000, 600
SRC_COLORS = {
    "OSM": (70, 110, 200), "TIGER": (70, 180, 120), "COUNTY": (180, 90, 200),
    "DEM": (200, 180, 80), "AERIAL": (220, 130, 60), "PROC": (230, 120, 40),
}
GREY = (120, 120, 120)
WHITE = (255, 255, 255)


def write_png(path, pixels):
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    raw = b"".join(b"\x00" + b"".join(bytes(p) for p in row) for row in pixels)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: preview.py <out.png> [packs-dir]", file=sys.stderr)
        return 2
    packs_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "out/packs/pilot"
    packs = sorted(packs_dir.glob("*.dcp"))
    if not packs:
        print(f"preview: no .dcp packs in {packs_dir}", file=sys.stderr)
        return 2
    docs = [dcp1.read_pack(p) for p in packs]
    pts = [pt for d in docs for t in ("road", "building")
           for r in d.get(t, []) for pt in r.get("xy", [])]
    if not pts:
        print("preview: packs hold no geometry", file=sys.stderr)
        return 2
    minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
    spanx = max(maxx - minx, 1); spany = max(maxy - miny, 1)

    def px(x, y):
        return (int((x - minx) / spanx * (W - 1)),
                int((maxy - y) / spany * (H - 1)))

    img = [[WHITE] * W for _ in range(H)]

    def line(a, b, color):
        x1, y1 = a; x2, y2 = b
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        sx, sy = (1 if x2 > x1 else -1, 1 if y2 > y1 else -1)
        err, x, y = dx - dy, x1, y1
        while True:
            if 0 <= x < W and 0 <= y < H:
                img[y][x] = color
            if x == x2 and y == y2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy; x += sx
            if e2 < dx:
                err += dx; y += sy

    counts = {}
    for d in docs:
        for r in d.get("building", []):
            color = SRC_COLORS.get(r.get("src_height", "PROC"), GREY)
            poly = [px(x, y) for x, y in r.get("xy", [])]
            if len(poly) >= 3:
                for y in range(min(q[1] for q in poly), max(q[1] for q in poly) + 1):
                    xs = []
                    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
                        if y1 != y2 and min(y1, y2) <= y <= max(y1, y2):
                            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
                    xs.sort()
                    for xa, xb in zip(xs[0::2], xs[1::2]):
                        for x in range(int(xa), int(xb) + 1):
                            if 0 <= x < W and 0 <= y < H:
                                img[y][x] = color
            counts[r.get("src_height", "PROC")] = counts.get(r.get("src_height", "PROC"), 0) + 1
        for r in d.get("road", []):
            color = SRC_COLORS.get(r.get("src_highway", "PROC"), GREY)
            poly = [px(x, y) for x, y in r.get("xy", [])]
            for a, b in zip(poly, poly[1:]):
                line(a, b, color)
    write_png(sys.argv[1], img)
    print(f"preview: wrote {sys.argv[1]} from {len(packs)} packs; src counts {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
