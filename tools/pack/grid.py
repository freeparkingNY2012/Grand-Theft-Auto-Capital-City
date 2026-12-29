#!/usr/bin/env python3
"""Split config/pilot.yaml bounds into a 4x2 grid of 1 km-scale pack cells."""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT_YAML = ROOT / "config" / "pilot.yaml"
OUT_CSV = ROOT / "config" / "pack_grid.csv"

COLS = 4
ROWS = 2


def parse_bounds(path: Path) -> tuple[float, float, float, float]:
    text = path.read_text(encoding="utf-8")
    bounds: dict[str, float] = {}
    for key in ("west", "east", "south", "north"):
        m = re.search(rf"^\s*{key}:\s*([-+]?\d+(?:\.\d+)?)\s*$", text, re.MULTILINE)
        if not m:
            raise ValueError(f"Missing {key} in {path}")
        bounds[key] = float(m.group(1))
    return bounds["west"], bounds["south"], bounds["east"], bounds["north"]


def main() -> int:
    west, south, east, north = parse_bounds(PILOT_YAML)
    dx = (east - west) / COLS
    dy = (north - south) / ROWS

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["pack_id", "west", "south", "east", "north"])
        for row in range(ROWS):
            s = south + row * dy
            n = south + (row + 1) * dy if row + 1 < ROWS else north
            for col in range(COLS):
                w = west + col * dx
                e = west + (col + 1) * dx if col + 1 < COLS else east
                writer.writerow([f"P_{col}_{row}", f"{w:.6f}", f"{s:.6f}", f"{e:.6f}", f"{n:.6f}"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
