#!/usr/bin/env python3
"""Pack index (step 4.1.1, Python reference): which packs are near a point.

Reads manifest.json (written by tools/pack/compile.py) and returns pack ids whose
bounds lie within a radius of a point (metres, EPSG:32618), nearest first.
The Godot version is game/world/streaming/pack_index.gd (same rule).

Usage: python3 tools/pack/pack_index.py out/packs/synthetic 400000 4300000 1000
"""
import json
import math
import sys
from pathlib import Path


class PackIndex:
    def __init__(self, folder):
        manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
        self.packs = [(p["pack_id"], p["bounds"]) for p in manifest["packs"]]

    @staticmethod
    def distance_to_box(x, y, b):
        dx = max(b["west"] - x, 0.0, x - b["east"])
        dy = max(b["south"] - y, 0.0, y - b["north"])
        return math.hypot(dx, dy)

    def near(self, x, y, radius):
        hits = [(self.distance_to_box(x, y, b), pid) for pid, b in self.packs]
        return [pid for d, pid in sorted(hits) if d <= radius]


def main(argv) -> int:
    idx = PackIndex(argv[0])
    x, y, r = float(argv[1]), float(argv[2]), float(argv[3])
    print(" ".join(idx.near(x, y, r)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
