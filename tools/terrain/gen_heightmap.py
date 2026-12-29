#!/usr/bin/env python3
"""Generate deterministic per-pack terrain heightmaps (33x33 samples per 1 km pack)."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACK_GRID = ROOT / "config" / "pack_grid.csv"
OUT_DIR = ROOT / "out" / "terrain" / "pilot"
GRID_SIZE = 33


def generate_pack_heights(pack_id: str, row_idx: int, col_idx: int) -> list[list[float]]:
    """Return a GRID_SIZE x GRID_SIZE elevation grid in metres.

    South edge (row_idx == 0, y == 0) is river level (0.0 m), rising gently
    northward up to ~12 m across the pilot box.
    """
    heights: list[list[float]] = []
    for gy in range(GRID_SIZE):
        ny = (row_idx + gy / (GRID_SIZE - 1)) / 2.0
        row_vals: list[float] = []
        for gx in range(GRID_SIZE):
            nx = (col_idx + gx / (GRID_SIZE - 1)) / 4.0
            # River level along the very south edge; gentle rise north of the Mall
            if row_idx == 0 and gy <= 2:
                h = 0.0
            else:
                h = round(max(0.0, 10.0 * ny + 1.5 * math.sin(nx * math.pi)), 3)
            row_vals.append(h)
        heights.append(row_vals)
    return heights


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate per-pack terrain heightmaps.")
    parser.add_argument("--synthetic", action="store_true", help="Generate synthetic pilot heightmaps")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with PACK_GRID.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pack_id = row["pack_id"]
            parts = pack_id.split("_")
            col_idx = int(parts[1]) if len(parts) >= 3 else 0
            row_idx = int(parts[2]) if len(parts) >= 3 else 0
            heights = generate_pack_heights(pack_id, row_idx, col_idx)
            payload = {
                "pack_id": pack_id,
                "grid_size": GRID_SIZE,
                "heights": heights,
            }
            out_path = OUT_DIR / f"{pack_id}.json"
            out_path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
