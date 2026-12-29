#!/usr/bin/env python3
"""Synthetic water fixture for the CI PilotStreamed shot (step 5.4.3).

Writes data/clean/water.geojson in the exact FeatureCollection shape that
tools/data/extract_water.py emits (WGS84 lon/lat, `src: "OSM"` on every
feature), with two SYNTHETIC polygons inside the pilot box (one convex
"lake", one concave "river" to exercise the ear-clipping triangulation in
game/world/water/water_mesh.gd). Not the OSM extract, never presented as map
data (D-016); the runner's real water.geojson feeds the same code path.

Usage: python3 tools/make_test_water.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402


def pilot_box() -> dict:
    pilot, _ = load_pilot(str(ROOT / "config" / "pilot.yaml"))
    b = pilot["bounds_wgs84"]
    return {"west": float(b["west"]), "east": float(b["east"]),
            "south": float(b["south"]), "north": float(b["north"])}


def main() -> int:
    box = pilot_box()
    # centre of the box, where the synthetic packs put their test features
    cx = (box["west"] + box["east"]) / 2.0
    cy = (box["south"] + box["north"]) / 2.0
    lake = [
        [cx - 0.0040, cy + 0.0015], [cx - 0.0015, cy + 0.0032], [cx + 0.0018, cy + 0.0028],
        [cx + 0.0042, cy + 0.0008], [cx + 0.0030, cy - 0.0018], [cx - 0.0008, cy - 0.0024],
        [cx - 0.0042, cy - 0.0010], [cx - 0.0040, cy + 0.0015],
    ]
    river = [
        [cx + 0.0080, cy + 0.0065], [cx + 0.0120, cy + 0.0030], [cx + 0.0070, cy + 0.0020],
        [cx + 0.0130, cy - 0.0025], [cx + 0.0060, cy - 0.0010], [cx + 0.0115, cy - 0.0055],
        [cx + 0.0055, cy - 0.0048], [cx + 0.0098, cy - 0.0090], [cx + 0.0045, cy - 0.0082],
        [cx + 0.0020, cy - 0.0045], [cx + 0.0058, cy - 0.0015], [cx + 0.0018, cy + 0.0032],
        [cx + 0.0080, cy + 0.0065],
    ]
    features = [
        {"type": "Feature",
         "properties": {"natural": "water", "water": "lake", "name": "SYNTHETIC lake",
                        "src": "OSM", "osm_id": 9001, "osm_type": "way"},
         "geometry": {"type": "Polygon", "coordinates": [lake]}},
        {"type": "Feature",
         "properties": {"natural": "water", "water": "river", "name": "SYNTHETIC river",
                        "src": "OSM", "osm_id": 9002, "osm_type": "way"},
         "geometry": {"type": "Polygon", "coordinates": [river]}},
    ]
    collection = {
        "type": "FeatureCollection",
        "note": "SYNTHETIC fixture for CI (D-016) - not the OSM extract, never presented as map data. WGS84 lon/lat (EPSG:4326).",
        "mode": "water",
        "synthetic": True,
        "box": box,
        "source": "tools/make_test_water.py",
        "features": features,
    }
    out = ROOT / "data" / "clean" / "water.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(collection, separators=(",", ":"), sort_keys=True))
    print(f"make_test_water: wrote {out} ({len(features)} synthetic polygons)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
