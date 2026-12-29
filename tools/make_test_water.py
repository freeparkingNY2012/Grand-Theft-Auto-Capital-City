#!/usr/bin/env python3
"""Write the deterministic synthetic water GeoJSON used by PilotStreamed's
5.4.3 check. Synthetic on purpose (D-016): one river-band polygon along the
south edge of the pilot box and one square pond polygon with a hole, in the
extract_water.py FeatureCollection shape (WGS84 lon/lat). The real file is
data/clean/water.geojson from the runner (step 5.4.2); this fixture only
proves the game-side reader/draw path.

Usage: python3 tools/make_test_water.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "clean" / "water.geojson"


def main() -> int:
    river = [
        [-77.053, 38.883], [-77.000, 38.883], [-77.000, 38.8845],
        [-77.020, 38.8855], [-77.053, 38.885], [-77.053, 38.883],
    ]
    pond_outer = [
        [-77.030, 38.892], [-77.026, 38.892], [-77.026, 38.895],
        [-77.030, 38.895], [-77.030, 38.892],
    ]
    pond_hole = [
        [-77.029, 38.893], [-77.027, 38.893], [-77.027, 38.894],
        [-77.029, 38.894], [-77.029, 38.893],
    ]
    collection = {
        "type": "FeatureCollection",
        "note": "synthetic fixture (D-016), shape mirrors tools/data/extract_water.py",
        "mode": "water",
        "features": [
            {"type": "Feature", "properties": {"name": "fixture river"},
             "geometry": {"type": "Polygon", "coordinates": [river]}},
            {"type": "Feature", "properties": {"name": "fixture pond"},
             "geometry": {"type": "Polygon", "coordinates": [pond_outer, pond_hole]}},
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(collection), encoding="utf-8")
    print(f"water fixture: {OUT} features=2 (1 river polygon, 1 pond polygon with 1 hole)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
