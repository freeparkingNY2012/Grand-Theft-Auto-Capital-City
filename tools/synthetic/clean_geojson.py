#!/usr/bin/env python3
"""Write clearly-labelled synthetic clean data for the unlblocked pipeline steps.

This is D-016: the pilot extract cannot be downloaded in the Arena sandbox
(issue #4), so the fusion and packing code is exercised on small, fixed,
hand-written features instead. They are not map data and must never be
presented as such:

- every feature carries `"synthetic": true` and `"src": "PROC"`,
- the collection says so in `note` and `synthetic`,
- the output goes to `data/clean/`, which is git-ignored, and is rebuilt on
  demand.

The schema is exactly what tools/data/extract_pilot.py writes (WGS84 lon/lat,
`src`, `osm_id`, `osm_type`, plus the OSM tags the fusion rules read), so
tools/fuse/run.py cannot tell the difference in shape - only in the labels.

Usage: python3 tools/synthetic/clean_geojson.py [--out data/clean]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NOTE = "SYNTHETIC TEST DATA (D-016). Hand-written features for pipeline tests, not the pilot extract."

# Places roughly around the Mall so the features land inside the pilot box.
ROADS = [
    {
        "properties": {
            "highway": "residential",
            "name": "Synthetic Ave NW",
            "lanes": "2",
            "oneway": "yes",
            "maxspeed": "25 mph",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900001,
            "osm_type": "way",
        },
        "coordinates": [
            [-77.0450, 38.8890],
            [-77.0350, 38.8890],
            [-77.0250, 38.8900],
        ],
    },
    {
        "properties": {
            "highway": "footway",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900002,
            "osm_type": "way",
        },
        "coordinates": [
            [-77.0400, 38.8870],
            [-77.0400, 38.8930],
        ],
    },
    {
        "properties": {
            "highway": "primary",
            "name": "Synthetic Blvd NW",
            "lanes": "4",
            "oneway": "no",
            "maxspeed": "30 mph",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900003,
            "osm_type": "way",
        },
        "coordinates": [
            [-77.0300, 38.8850],
            [-77.0300, 38.8950],
            [-77.0200, 38.8980],
        ],
    },
]

BUILDINGS = [
    {
        # height and levels both present: the data wins over the fallback
        "properties": {
            "building": "yes",
            "height": "32",
            "building:levels": "10",
            "name": "Synthetic Building A",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900101,
            "osm_type": "way",
        },
        "ring": [
            [-77.0440, 38.8880],
            [-77.0430, 38.8880],
            [-77.0430, 38.8888],
            [-77.0440, 38.8888],
            [-77.0440, 38.8880],
        ],
    },
    {
        # levels only: the height must come from levels x 3.2 m (3.3.1)
        "properties": {
            "building": "yes",
            "building:levels": "4",
            "name": "Synthetic Building B",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900102,
            "osm_type": "way",
        },
        "ring": [
            [-77.0340, 38.8870],
            [-77.0330, 38.8870],
            [-77.0330, 38.8878],
            [-77.0340, 38.8878],
            [-77.0340, 38.8870],
        ],
    },
    {
        # nothing: height must come from the seeded procedural fallback
        "properties": {
            "building": "yes",
            "src": "PROC",
            "synthetic": True,
            "osm_id": 900103,
            "osm_type": "way",
        },
        "ring": [
            [-77.0240, 38.8940],
            [-77.0230, 38.8940],
            [-77.0230, 38.8948],
            [-77.0240, 38.8940],
        ],
    },
]


def collection(mode: str, features: list) -> dict:
    return {
        "type": "FeatureCollection",
        "note": NOTE,
        "synthetic": True,
        "mode": mode,
        "box": {"west": -77.0530, "east": -76.9990, "south": 38.8830, "north": 38.9010},
        "source": "tools/synthetic/clean_geojson.py",
        "features": features,
    }


# Synthetic water (step 5.4.3): a river band along the south of the box
# (Potomac-like) and a basin blob, both only outer rings, as
# tools/data/extract_water.py writes them for ways/relations.
WATER = [
    {
        "properties": {"natural": "water", "water": "river", "name": "Synthetic River (D-016)",
                       "src": "PROC", "synthetic": True, "osm_id": 900101, "osm_type": "way"},
        "ring": [
            [-77.0530, 38.8845], [-77.0200, 38.8855], [-77.0000, 38.8870],
            [-77.0000, 38.8895], [-77.0200, 38.8880], [-77.0530, 38.8870],
            [-77.0530, 38.8845],
        ],
    },
    {
        "properties": {"natural": "water", "water": "pond", "name": "Synthetic Basin (D-016)",
                       "src": "PROC", "synthetic": True, "osm_id": 900102, "osm_type": "way"},
        "ring": [
            [-77.0300, 38.8930], [-77.0260, 38.8930], [-77.0250, 38.8960],
            [-77.0280, 38.8975], [-77.0310, 38.8960], [-77.0300, 38.8930],
        ],
    },
]


def build(mode: str) -> dict:
    if mode == "roads":
        features = [
            {
                "type": "Feature",
                "properties": dict(road["properties"]),
                "geometry": {"type": "LineString", "coordinates": [list(c) for c in road["coordinates"]]},
            }
            for road in ROADS
        ]
    elif mode == "water":
        features = [
            {
                "type": "Feature",
                "properties": dict(poly["properties"]),
                "geometry": {"type": "Polygon", "coordinates": [[list(c) for c in poly["ring"]]]},
            }
            for poly in WATER
        ]
    else:
        features = [
            {
                "type": "Feature",
                "properties": dict(building["properties"]),
                "geometry": {"type": "Polygon", "coordinates": [[list(c) for c in building["ring"]]]},
            }
            for building in BUILDINGS
        ]
    return collection(mode, features)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "data" / "clean"))
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("roads", "buildings", "water"):
        path = out / f"{mode}.geojson"
        with path.open("w", encoding="utf-8") as fh:
            json.dump(build(mode), fh, sort_keys=True)
            fh.write("\n")
        print(f"wrote {path} ({len(build(mode)['features'])} synthetic {mode})")
    print("labelled synthetic: D-016; not the pilot extract")
    return 0


if __name__ == "__main__":
    sys.exit(main())
