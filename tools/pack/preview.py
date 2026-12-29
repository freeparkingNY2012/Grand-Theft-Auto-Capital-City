#!/usr/bin/env python3
"""Draw packs as a picture (step 3.5.1): roads and buildings, coloured by src tag.

Usage: python3 tools/pack/preview.py OUT.png [PACK_DIR]
PACK_DIR defaults to out/packs/pilot. If that folder has no packs, the synthetic packs
from tools/make_test_pack.py are drawn instead, and the output says SYNTHETIC. The picture
then does not show real map data.

Colours: grey roads, OSM buildings dark blue, PROC buildings orange.
Uses tools/data/raster.py (standard library only).
"""

from __future__ import annotations

import glob
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))
sys.path.insert(0, os.path.join(ROOT, "tools", "data"))

import dcp1  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

GREY = (150, 150, 150)
OSM_BLD = (40, 70, 130)
PROC_BLD = (230, 130, 40)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: preview.py OUT.png [PACK_DIR]", file=sys.stderr)
        return 2
    out_png = sys.argv[1]
    pack_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out", "packs", "pilot")
    label = "PILOT"
    files = sorted(glob.glob(os.path.join(pack_dir, "*.dcp1")))
    if not files:
        pack_dir = os.path.join(ROOT, "out", "packs", "synthetic")
        if not glob.glob(os.path.join(pack_dir, "*.dcp1")):
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_pack.py")], check=True)
        files = sorted(glob.glob(os.path.join(pack_dir, "*.dcp1")))
        label = "SYNTHETIC"

    packs = [dcp1.read_pack(f) for f in files]
    xs = [x / 100 for p in packs for r in p["road"] + p["building"] for x, _ in r["points"]]
    ys = [y / 100 for p in packs for r in p["road"] + p["building"] for _, y in r["points"]]
    if not xs:
        print("preview: no features to draw", file=sys.stderr)
        return 1
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    span = max(x1 - x0, y1 - y0) or 1.0
    size = 800
    canvas = Canvas(size, size, background=(245, 245, 240), scale=2)

    def px(x: float, y: float) -> tuple[float, float]:
        return ((x / 100 - x0) / span * (size - 20) + 10, (size - 10) - (y / 100 - y0) / span * (size - 20))

    for p in packs:
        for r in p["road"]:
            pts = [px(x, y) for x, y in r["points"]]
            for a, b in zip(pts, pts[1:]):
                canvas.line(a[0], a[1], b[0], b[1], GREY, width=2)
        for r in p["building"]:
            pts = [px(x, y) for x, y in r["points"]]
            if len(pts) >= 3:
                canvas.polygon(pts, OSM_BLD if r["src"] == "OSM" else PROC_BLD)

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    write_png(out_png, canvas)
    print(f"preview: {label} packs={len(packs)} features drawn -> {os.path.relpath(out_png, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
