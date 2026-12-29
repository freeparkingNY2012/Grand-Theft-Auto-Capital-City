#!/usr/bin/env python3
"""Make SYNTHETIC DCP1 packs for the pipeline to run on (D-016). Never pilot data.

Usage: python3 tools/make_test_pack.py [OUTDIR]     (default out/packs/synthetic)

One pack per row of config/pack_grid.csv (if present, else one pack at the origin).
Each pack holds a few roads and buildings placed by a seed taken from the pack id, so
the output is the same every run. Every pack id starts with SYN_ and every building
is named SYNTHETIC, so nothing made here can be mistaken for real map data.
"""

from __future__ import annotations

import csv
import hashlib
import os
import random
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "pack"))

import dcp1  # noqa: E402

GRID = os.path.join(ROOT, "config", "pack_grid.csv")


def _grid_rows() -> list[dict]:
    if not os.path.exists(GRID):
        return [{"pack_id": "P_0_0", "west": 0.0, "south": 0.0, "east": 1000.0, "north": 1000.0}]
    with open(GRID, encoding="utf-8", newline="") as fh:
        return [{**r, **{k: float(r[k]) for k in ("west", "south", "east", "north")}} for r in csv.DictReader(fh)]


def synthetic_records(row: dict) -> dict:
    seed = int.from_bytes(hashlib.sha256(row["pack_id"].encode()).digest()[:8], "big")
    rng = random.Random(seed)
    w, s, e, n = row["west"], row["south"], row["east"], row["north"]
    roads = []
    for i in range(3):
        y = s + (n - s) * (i + 1) / 4
        pts = [(w + 50, y + rng.uniform(-20, 20)), (e - 50, y + rng.uniform(-20, 20))]
        roads.append({"id": i + 1, "name": "SYNTHETIC road", "highway": "residential", "lanes": 2,
                      "oneway": 0, "maxspeed_kmh": 30, "src": "PROC", "points": pts})
    buildings = []
    for j in range(6):
        cx = rng.uniform(w + 80, e - 80)
        cy = rng.uniform(s + 80, n - 80)
        half = rng.uniform(15, 35)
        fp = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
        buildings.append({"id": 1000 + j, "name": "SYNTHETIC", "building": "yes",
                          "height_cm": rng.randint(600, 4000), "levels": rng.randint(1, 8),
                          "src": "PROC", "points": fp})
    return {"road": roads, "building": buildings}


def main() -> int:
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "packs", "synthetic")
    os.makedirs(outdir, exist_ok=True)
    rows = _grid_rows()
    for row in rows:
        pack_id = "SYN_" + row["pack_id"]
        bounds = {"west": row["west"], "south": row["south"], "east": row["east"], "north": row["north"]}
        dcp1.write_pack(os.path.join(outdir, pack_id + ".dcp1"), pack_id, synthetic_records(row), bounds)
    print(f"SYNTHETIC packs written: {len(rows)} -> {os.path.relpath(outdir, ROOT)} (not pilot data)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
