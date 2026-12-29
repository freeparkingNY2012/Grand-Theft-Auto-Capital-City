#!/usr/bin/env python3
"""Make synthetic test records for the offline compiler (D-016).

Usage: python3 tools/make_test_pack.py
Writes data/clean/roads.geojson and data/clean/buildings.geojson: small
DETERMINISTIC SYNTHETIC records inside the pilot box (seeded RNG), spread
over all 8 pack cells. This is synthetic test data, not the pilot extract
and not DCP1 (D-016); it exists only to exercise tools/fuse and tools/pack
in environments that cannot reach the real data. Real cleaned data comes
from the data-pilot runner (D-017) and will overwrite these files.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402

SEED = 20261229
COLS, ROWS = 4, 2


def make_records(bounds: dict) -> tuple[list, list]:
    rng = random.Random(SEED)
    west, east = bounds["west"], bounds["east"]
    south, north = bounds["south"], bounds["north"]
    roads, buildings = [], []
    bid = 0
    for r in range(ROWS):
        for c in range(COLS):
            cw, ce = west + (east - west) * c / COLS, west + (east - west) * (c + 1) / COLS
            cs, cn = south + (north - south) * r / ROWS, south + (north - south) * (r + 1) / ROWS
            # one road across the cell, sometimes with lanes/name
            y = cs + (cn - cs) * 0.5
            road_props = {"osm_id": f"syn-road-{c}-{r}", "highway": "primary"}
            if rng.random() < 0.5:
                road_props["lanes"] = str(rng.choice([2, 3, 4]))
            if rng.random() < 0.5:
                road_props["name"] = f"Synthetic Ave {c}-{r}"
            roads.append({"type": "Feature", "properties": road_props,
                          "geometry": {"type": "LineString",
                                       "coordinates": [[cw + 0.001, y], [ce - 0.001, y]]}})
            # three buildings per cell: mix of height / levels / neither
            for k in range(3):
                bid += 1
                bw, bh = 0.0012, 0.0010
                x = cw + (ce - cw) * (0.2 + 0.25 * k)
                yy = cs + (cn - cs) * (0.25 + 0.2 * ((k + r) % 3))
                ring = [[x, yy], [x + bw, yy], [x + bw, yy + bh],
                        [x, yy + bh], [x, yy]]
                props = {"osm_id": f"syn-building-{bid}"}
                mode = bid % 3
                if mode == 0:
                    props["height"] = f"{rng.uniform(8, 40):.1f}"
                elif mode == 1:
                    props["building:levels"] = str(rng.randint(2, 12))
                if rng.random() < 0.3:
                    props["name"] = f"Synthetic Hall {bid}"
                buildings.append({"type": "Feature", "properties": props,
                                  "geometry": {"type": "Polygon",
                                               "coordinates": [ring]}})
    return roads, buildings


def main() -> int:
    pilot, _how = load_pilot(str(ROOT / "config" / "pilot.yaml"))
    roads, buildings = make_records(pilot["bounds_wgs84"])
    out = ROOT / "data" / "clean"
    out.mkdir(parents=True, exist_ok=True)
    for name, feats in (("roads.geojson", roads), ("buildings.geojson", buildings)):
        payload = {"type": "FeatureCollection", "features": feats,
                   "synthetic": "D-016 test data, not the pilot extract"}
        (out / name).write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n",
                                encoding="utf-8")
    print(f"synthetic test data: {len(roads)} roads, {len(buildings)} buildings -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
