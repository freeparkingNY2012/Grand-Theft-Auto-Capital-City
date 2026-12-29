#!/usr/bin/env python3
"""Draw the packs: every road and building, coloured by its src tag (step 3.5.1).

Usage: python3 tools/pack/preview.py out/preview/pilot_packs.png [--packs out/packs/pilot]
Default packs folder: out/packs/pilot. Colours: OSM dark grey, PROC orange, NONE light grey,
other tags blue. Roads are lines, buildings are filled footprints. Pure Python (tools/data/raster.py).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pack"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import dcp1  # noqa: E402
from raster import Canvas, write_png  # noqa: E402

CODE_NAME = {v: k for k, v in dcp1.SRC_CODES.items()}
COLOUR = {"OSM": (60, 60, 60), "PROC": (230, 120, 30), "NONE": (170, 170, 170)}
OTHER = (40, 110, 220)
BG = (246, 246, 242)
W = 1200


def parse_pts(s: str):
    out = []
    for part in s.split(";"):
        if part.strip():
            x, y = part.split()
            out.append((float(x), float(y)))
    return out


def main(argv) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--packs", type=Path, default=ROOT / "out" / "packs" / "pilot")
    a = ap.parse_args(argv)
    mpath = a.packs / "manifest.json"
    if not mpath.is_file():
        print("preview: no manifest.json in %s (run tools/pack/compile.py first)" % a.packs, file=sys.stderr)
        return 2
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    recs, bounds = [], []
    for e in manifest["packs"]:
        got = dcp1.read_pack(a.packs / e["file"])
        recs.append(got["records"])
        bounds.append(got["bounds"])
    west = min(b["west"] for b in bounds); east = max(b["east"] for b in bounds)
    south = min(b["south"] for b in bounds); north = max(b["north"] for b in bounds)
    scale = W / (east - west)
    H = int((north - south) * scale) + 1
    cv = Canvas(W, H, background=BG, scale=2)

    def px(x, y):
        # Canvas works in its own scaled pixels (cv.scale x the output size), so coordinates must be scaled too.
        return (x - west) * scale * cv.scale, (north - y) * scale * cv.scale

    counted = {"road": 0, "building": 0}
    for rec in recs:
        for b in rec["building"]:
            pts = [px(x, y) for x, y in parse_pts(b["footprint"])]
            col = COLOUR.get(CODE_NAME.get(b["src_height"], "NONE"), OTHER)
            cv.polygon(pts, col)
            counted["building"] += 1
        for r in rec["road"]:
            pts = [px(x, y) for x, y in parse_pts(r["centreline"])]
            col = COLOUR.get(CODE_NAME.get(r["src_width"], "NONE"), OTHER)
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                cv.line(x0, y0, x1, y1, col, 1)
            counted["road"] += 1
    a.out.parent.mkdir(parents=True, exist_ok=True)
    write_png(str(a.out), cv)
    print("preview: %d roads, %d buildings from %d packs -> %s" %
          (counted["road"], counted["building"], len(recs), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
