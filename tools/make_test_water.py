#!/usr/bin/env python3
"""Write a small synthetic water GeoJSON file, labelled synthetic (D-016).

Why: the DC extract cannot be downloaded in the Arena sandbox (issue #4) and CI
never has it, so step 5.4.3's scene would have nothing to draw. This fixture is
the water counterpart of tools/make_test_terrain.py and tools/make_test_pack.py:
fixed coordinates inside the pilot box, byte-identical on every run, and marked
`synthetic: true` at collection level, on every feature, and by the tool name in
the output, so nothing can mistake it for map data.

Not the pilot extract. Never presented as such.

Usage:
    python3 tools/make_test_water.py --out out/clean_test/water.geojson
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "out" / "clean_test" / "water.geojson"

# The pilot box is west -77.0530, east -76.9990, south 38.8830, north 38.9010.
# The Tidal Basin really sits near -77.039, 38.882; these rings are inside the
# box so a projection can be checked, not to look like the real shoreline.
FEATURES = [
    # a closed way, the shape tools/data/extract_water.py writes for a way
    {"type": "Feature",
     "properties": {"natural": "water", "water": "basin", "name": "Test Basin",
                    "src": "PROC", "osm_id": 9001, "osm_type": "way", "synthetic": True},
     "geometry": {"type": "Polygon", "coordinates": [[
         [-77.0400, 38.8850], [-77.0350, 38.8850], [-77.0350, 38.8890],
         [-77.0400, 38.8890], [-77.0400, 38.8850],
     ]]}},
    # a multipolygon relation, two outer rings
    {"type": "Feature",
     "properties": {"natural": "water", "water": "river", "name": "Test Channel",
                    "src": "PROC", "osm_id": 9002, "osm_type": "relation", "synthetic": True},
     "geometry": {"type": "MultiPolygon", "coordinates": [
         [[[-77.0200, 38.8900], [-77.0100, 38.8900], [-77.0100, 38.8930],
           [-77.0200, 38.8930], [-77.0200, 38.8900]]],
         [[[-77.0100, 38.8930], [-77.0050, 38.8930], [-77.0050, 38.8950],
           [-77.0100, 38.8950], [-77.0100, 38.8930]]],
     ]}},
]


def document() -> dict:
    return {
        "type": "FeatureCollection",
        "generated_by": "tools/make_test_water.py",
        "synthetic": True,
        "note": "SYNTHETIC TEST DATA (D-016), not the pilot extract",
        "features": FEATURES,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = document()
    out.write_text(json.dumps(doc, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    rings = sum(len(f["geometry"]["coordinates"]) if f["geometry"]["type"] == "Polygon"
                else sum(len(p) for p in f["geometry"]["coordinates"]) for f in FEATURES)
    print(f"make_test_water: wrote {out} ({len(FEATURES)} features, {rings} rings) "
          f"[synthetic, D-016]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
