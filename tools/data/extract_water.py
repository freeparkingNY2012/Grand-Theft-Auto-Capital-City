#!/usr/bin/env python3
"""Extract the water polygons of the pilot box from an OSM extract (step 5.4.2).

Usage:
    python3 tools/data/extract_water.py
    python3 tools/data/extract_water.py --input data/raw/x.osm.pbf --box config/pilot.yaml --out data/clean/water.geojson

Output: a GeoJSON FeatureCollection in WGS84 lon/lat (EPSG:4326), written to
data/clean/water.geojson by default — the same shape as the roads/buildings
output of tools/data/extract_pilot.py, with `src: "OSM"` and the OSM id/type
on every feature.

Kept: ways tagged natural=water whose ring is closed, and multipolygon
relations tagged natural=water (their outer member ways chained into rings,
the same two-pass assembly extract_pilot.py uses for buildings). A feature
is kept when at least one ring point is inside the pilot box; geometry is
not clipped. Open ways tagged natural=water are dropped and counted: a
water area in OSM is a closed ring or a relation, and closing an open line
by guesswork would invent area. A member way of a kept relation is never
also drawn as its own way feature.

The DC extract cannot be downloaded in the Arena sandbox (issue #4), so on a
runner .github/workflows/data-pilot.yml runs this after the buildings step
and the counts come back in the data report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

from check_pilot import load_pilot  # noqa: E402
from extract_pilot import Box, _assemble_rings  # noqa: E402 (same folder)

WATER_KEYS = ("natural", "water", "name")

DEFAULT_INPUT = ROOT / "data/raw/district-of-columbia-latest.osm.pbf"
DEFAULT_BOX = ROOT / "config/pilot.yaml"


def _is_water(tags: dict) -> bool:
    return tags.get("natural") == "water"


def build_features(path: str, box: Box):
    """Read the extract and return (features, stats). Needs pyosmium.

    Two passes like extract_pilot.py buildings: multipolygon relations come
    after their member ways, and the outer rings only close once the member
    ways are chained, so the second pass reads exactly those ways.
    """
    import osmium

    features: list[dict] = []
    relations: list[tuple[int, dict, list[int]]] = []
    stats = {"ways_seen": 0, "ways_kept": 0, "ways_outside": 0,
             "relations_seen": 0, "relations_kept": 0, "relations_outside": 0,
             "rings_dropped": 0}

    class FirstPass(osmium.SimpleHandler):
        def way(self, w):
            stats["ways_seen"] += 1
            tags = {k: v for k, v in w.tags}
            if not _is_water(tags):
                return
            coords = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(coords) < 2 or not box.any_inside(coords):
                stats["ways_outside"] += 1
                return
            if len(coords) < 4 or coords[0] != coords[-1]:
                stats["rings_dropped"] += 1
                return
            props = {k: tags.get(k) for k in WATER_KEYS if k in tags}
            props.update({"src": "OSM", "osm_id": w.id, "osm_type": "way"})
            ring = [list(c) for c in coords]
            features.append({"type": "Feature", "properties": props,
                             "geometry": {"type": "Polygon", "coordinates": [ring]}})
            stats["ways_kept"] += 1

        def relation(self, r):
            stats["relations_seen"] += 1
            tags = {k: v for k, v in r.tags}
            if not _is_water(tags):
                return
            outers = [m.ref for m in r.members if m.type == "w" and m.role in ("outer", "")]
            if outers:
                relations.append((r.id, tags, outers))

    FirstPass().apply_file(path, locations=True)

    if relations:
        member_ids = {way for _, _, outers in relations for way in outers}
        member_coords: dict[int, list] = {}

        class SecondPass(osmium.SimpleHandler):
            def way(self, w):
                if w.id in member_ids:
                    coords = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
                    if len(coords) >= 2:
                        member_coords[w.id] = coords

        SecondPass().apply_file(path, locations=True)

        kept_member_ids: set[int] = set()
        for rel_id, tags, outers in relations:
            rings = _assemble_rings([member_coords[way] for way in outers if way in member_coords])
            if not rings:
                stats["rings_dropped"] += 1
                continue
            if not any(box.any_inside(ring) for ring in rings):
                stats["relations_outside"] += 1
                continue
            props = {k: tags.get(k) for k in WATER_KEYS if k in tags}
            props.update({"src": "OSM", "osm_id": rel_id, "osm_type": "relation"})
            if len(rings) == 1:
                geometry = {"type": "Polygon", "coordinates": [rings[0]]}
            else:
                geometry = {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}
            features.append({"type": "Feature", "properties": props, "geometry": geometry})
            stats["relations_kept"] += 1
            kept_member_ids.update(outers)

        # A water body drawn as a relation must not also appear as its outline ways.
        if kept_member_ids:
            kept = []
            for feature in features:
                props = feature["properties"]
                if (props.get("osm_type") == "way" and props.get("osm_id") in kept_member_ids
                        and _is_water(props)):
                    stats["ways_kept"] -= 1
                    continue
                kept.append(feature)
            features = kept

    return features, stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--box", default=str(DEFAULT_BOX))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    out = Path(args.out) if args.out else ROOT / "data/clean/water.geojson"
    if not Path(args.input).is_file():
        print(f"extract_water: no extract at {args.input}\n"
              f"extract_water: run the download first (step 1.2.2). In the Arena sandbox that host "
              f"is unreachable, so .github/workflows/data-pilot.yml does it on a runner.",
              file=sys.stderr)
        return 2

    pilot, parser_name = load_pilot(args.box)
    box = Box(pilot["bounds_wgs84"])
    print(f"extract_water: box {args.box} ({parser_name}) "
          f"west {box.west} east {box.east} south {box.south} north {box.north}")
    print(f"extract_water: reading {args.input} ({Path(args.input).stat().st_size} bytes)")

    features, stats = build_features(args.input, box)

    out.parent.mkdir(parents=True, exist_ok=True)
    collection = {
        "type": "FeatureCollection",
        "note": "WGS84 lon/lat (EPSG:4326). Reprojected to EPSG:32618 in the pack pipeline.",
        "mode": "water",
        "box": {"west": box.west, "east": box.east, "south": box.south, "north": box.north},
        "source": Path(args.input).name,
        "features": features,
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(collection, fh, sort_keys=True)
        fh.write("\n")

    print("extract_water: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
    print(f"extract_water: wrote {out} ({len(features)} water)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
