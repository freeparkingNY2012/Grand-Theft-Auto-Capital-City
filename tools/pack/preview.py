#!/usr/bin/env python3
"""Draw the compiled pilot packs (step 3.5.1).

Reads every DCP1 pack in out/packs/pilot/, draws each pack's buildings as
filled shapes and roads as lines, coloured by the record's src tag, and saves
one PNG. Uses the dependency-free raster canvas from tools/data/raster.py so
it runs on a bare python3 (no Pillow).

Synthetic data (D-016): the packs were compiled from synthetic fused records
because the real DC extract is unavailable in this sandbox.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
sys.path.insert(0, os.path.join(ROOT, "tools", "data"))
import dcp1  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

PILOT_DIR = os.path.join(ROOT, "out", "packs", "pilot")

BACKGROUND = (246, 246, 242)
SRC_COLOURS = {
    "OSM": (90, 120, 180),
    "TIGER": (180, 90, 90),
    "COUNTY": (90, 150, 90),
    "AERIAL": (150, 100, 160),
    "DEM": (140, 140, 90),
    "PROC": (170, 170, 170),
}


def colour_for(src):
    return SRC_COLOURS.get(src, (160, 160, 160))


def parse_ring(ring_str):
    """Parse a building ring "x,y x,y ..." into a list of (x, y) floats."""
    pts = []
    for tok in ring_str.split():
        xs, ys = tok.split(",")
        pts.append((float(xs), float(ys)))
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_path")
    args = ap.parse_args()

    packs = sorted(f for f in os.listdir(PILOT_DIR) if f.endswith(".pack"))
    if not packs:
        print(f"no packs in {PILOT_DIR}")
        return 1

    # Compute a common bounds across all packs for a single canvas.
    min_e = min_n = float("inf")
    max_e = max_n = float("-inf")
    all_records = {}
    for name in packs:
        hdr, recs = dcp1.read_pack(os.path.join(PILOT_DIR, name))
        b = hdr.get("bounds", {})
        min_e = min(min_e, b.get("west", 0))
        max_e = max(max_e, b.get("east", 0))
        min_n = min(min_n, b.get("south", 0))
        max_n = max(max_n, b.get("north", 0))
        all_records[name] = recs

    span_e = max_e - min_e
    span_n = max_n - min_n
    margin = 40
    scale = 2
    width = int(span_e) + 2 * margin
    height = int(span_n) + 2 * margin

    canvas = Canvas(width, height, background=BACKGROUND, scale=scale)

    def to_px(x, y):
        px = int((x - min_e) + margin)
        py = int((max_n - y) + margin)  # flip y so north is up
        return px * scale, py * scale

    for name, recs in all_records.items():
        # Roads as lines.
        for road in recs.get("road", []):
            col = colour_for(road.get("src", "OSM"))
            ax, ay = to_px(road["x1"], road["y1"])
            bx, by = to_px(road["x2"], road["y2"])
            canvas.line(ax, ay, bx, by, col, width=2)
        # Buildings as filled polygons.
        for bld in recs.get("building", []):
            col = colour_for(bld.get("src", "OSM"))
            pts = [to_px(x, y) for x, y in parse_ring(bld["ring"])]
            canvas.polygon(pts, col)

    write_png(args.out_path, canvas)
    print(f"drew {len(packs)} packs -> {args.out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
