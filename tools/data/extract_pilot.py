#!/usr/bin/env python3
"""Extract the roads or the buildings of the pilot box from an OSM extract.

Usage:
    python3 tools/data/extract_pilot.py roads
    python3 tools/data/extract_pilot.py buildings
    python3 tools/data/extract_pilot.py roads --input data/raw/x.osm.pbf --box config/pilot.yaml --out data/clean/roads.geojson

Output: a GeoJSON FeatureCollection in WGS84 lon/lat (EPSG:4326).
Reprojection to EPSG:32618 happens in the pack pipeline (phase 2/3), not here;
this file is also a debug view that lines up with web map tools.

Coordinates are kept as they are in OSM. A feature is kept when at least one of
its nodes is inside the pilot box; geometry is not clipped, so a road that
starts inside and leaves the box keeps its outside part. That keeps junctions
continuous and keeps the phase-3 pack writer able to cut the geometry itself.

Provenance: every feature carries `src: "OSM"` and the OSM id/type it came from.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402  (same directory layout as tools/)

# "highway" must stay first: it is what identifies a road way (first_pass()).
# schema 2 (docs/tech/DCP2.md, step 6.1.3) adds the tags Phase 6 draws from.
ROAD_KEYS = ("highway", "name", "lanes", "oneway", "maxspeed",
             "bridge", "tunnel", "layer", "surface", "width",
             "sidewalk", "sidewalk:left", "sidewalk:right")
BUILDING_KEYS = ("building", "height", "building:levels", "name")

DEFAULT_INPUT = ROOT / "data/raw/district-of-columbia-latest.osm.pbf"
DEFAULT_BOX = ROOT / "config/pilot.yaml"


class Box:
    def __init__(self, bounds: dict):
        self.west = float(bounds["west"])
        self.east = float(bounds["east"])
        self.south = float(bounds["south"])
        self.north = float(bounds["north"])

    def contains(self, lon: float, lat: float) -> bool:
        return self.west <= lon <= self.east and self.south <= lat <= self.north

    def any_inside(self, coords) -> bool:
        return any(self.contains(lon, lat) for lon, lat in coords)


def _ring(coords):
    """Return coords as a closed ring (GeoJSON polygons repeat the first point)."""
    if len(coords) < 3:
        return None
    if coords[0] != coords[-1]:
        coords = list(coords) + [coords[0]]
    return [list(c) for c in coords]


def _assemble_rings(way_coords):
    """Chain member ways end to end into rings. Returns a list of rings."""
    segments = [list(c) for c in way_coords if len(c) >= 2]
    rings = []
    while segments:
        ring = segments.pop(0)
        changed = True
        while changed and ring[0] != ring[-1]:
            changed = False
            for i, seg in enumerate(segments):
                if seg[0] == ring[-1]:
                    ring.extend(seg[1:])
                    segments.pop(i)
                    changed = True
                    break
                if seg[-1] == ring[-1]:
                    ring.extend(reversed(seg[:-1]))
                    segments.pop(i)
                    changed = True
                    break
                if seg[-1] == ring[0]:
                    ring = seg[:-1] + ring
                    segments.pop(i)
                    changed = True
                    break
                if seg[0] == ring[0]:
                    ring = list(reversed(seg[1:])) + ring
                    segments.pop(i)
                    changed = True
                    break
        if len(ring) >= 4 and ring[0] == ring[-1]:
            rings.append(ring)
    return rings


def build_features(path: str, box: Box, mode: str):
    """Read the extract and return (features, stats). Needs pyosmium.

    Two passes for buildings. Multipolygon relations come after their member
    ways in an OSM file, and the member ways of a building ring are usually
    open (the ring only closes when the pieces are chained), so the first pass
    collects the relation and its member ids and the second pass reads the
    coordinates of exactly those ways. Re-reading the file is cheaper than
    holding every way in memory.
    """
    import osmium

    keys = ROAD_KEYS if mode == "roads" else BUILDING_KEYS
    features: list[dict] = []
    relations: list[tuple[int, dict, list[int]]] = []
    stats = {"ways_seen": 0, "ways_kept": 0, "ways_outside": 0,
             "relations_seen": 0, "relations_kept": 0, "relations_outside": 0,
             "rings_dropped": 0}

    class FirstPass(osmium.SimpleHandler):
        def way(self, w):
            stats["ways_seen"] += 1
            tags = {k: v for k, v in w.tags}
            if keys[0] not in tags:
                return
            coords = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(coords) < 2 or not box.any_inside(coords):
                stats["ways_outside"] += 1
                return
            props = {k: tags.get(k) for k in keys if k in tags}
            props.update({"src": "OSM", "osm_id": w.id, "osm_type": "way"})
            if mode == "roads":
                geometry = {"type": "LineString", "coordinates": [list(c) for c in coords]}
            else:
                ring = _ring(coords)
                if ring is None:
                    return
                geometry = {"type": "Polygon", "coordinates": [ring]}
            features.append({"type": "Feature", "properties": props, "geometry": geometry})
            stats["ways_kept"] += 1

        def relation(self, r):
            if mode != "buildings":
                return
            stats["relations_seen"] += 1
            tags = {k: v for k, v in r.tags}
            if "building" not in tags:
                return
            outers = [m.ref for m in r.members if m.type == "w" and m.role in ("outer", "")]
            if outers:
                relations.append((r.id, tags, outers))

    FirstPass().apply_file(path, locations=True)

    if mode == "buildings" and relations:
        member_ids = {way for _, _, outers in relations for way in outers}
        member_coords: dict[int, list] = {}

        class SecondPass(osmium.SimpleHandler):
            def way(self, w):
                if w.id in member_ids:
                    coords = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
                    if len(coords) >= 2:
                        member_coords[w.id] = coords

        SecondPass().apply_file(path, locations=True)

        for rel_id, tags, outers in relations:
            rings = _assemble_rings([member_coords[way] for way in outers if way in member_coords])
            if not rings:
                stats["rings_dropped"] += 1
                continue
            if not any(box.any_inside(ring) for ring in rings):
                stats["relations_outside"] += 1
                continue
            props = {k: tags.get(k) for k in BUILDING_KEYS if k in tags}
            props.update({"src": "OSM", "osm_id": rel_id, "osm_type": "relation"})
            if len(rings) == 1:
                geometry = {"type": "Polygon", "coordinates": [rings[0]]}
            else:
                geometry = {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}
            features.append({"type": "Feature", "properties": props, "geometry": geometry})
            stats["relations_kept"] += 1

        # A footprint drawn once as a relation must not also appear as its outline ways.
        outline_ids = {f["properties"]["osm_id"] for f in features
                       if f["properties"].get("osm_type") == "relation"}
        if outline_ids:
            kept = []
            for feature in features:
                props = feature["properties"]
                if (props.get("osm_type") == "way" and props.get("osm_id") in member_ids
                        and props.get("building")):
                    stats["ways_kept"] -= 1
                    continue
                kept.append(feature)
            features = kept
    return features, stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("roads", "buildings"))
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--box", default=str(DEFAULT_BOX))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    out = Path(args.out) if args.out else ROOT / f"data/clean/{args.mode}.geojson"
    if not Path(args.input).is_file():
        print(f"extract_pilot: no extract at {args.input}\n"
              f"extract_pilot: run the download first (step 1.2.2). In the Arena sandbox that host "
              f"is unreachable, so .github/workflows/data-pilot.yml does it on a runner.", file=sys.stderr)
        return 2

    pilot, parser_name = load_pilot(args.box)
    box = Box(pilot["bounds_wgs84"])
    print(f"extract_pilot: box {args.box} ({parser_name}) "
          f"west {box.west} east {box.east} south {box.south} north {box.north}")
    print(f"extract_pilot: reading {args.input} ({Path(args.input).stat().st_size} bytes)")

    features, stats = build_features(args.input, box, args.mode)

    out.parent.mkdir(parents=True, exist_ok=True)
    collection = {
        "type": "FeatureCollection",
        "note": "WGS84 lon/lat (EPSG:4326). Reprojected to EPSG:32618 in the pack pipeline.",
        "mode": args.mode,
        "box": {"west": box.west, "east": box.east, "south": box.south, "north": box.north},
        "source": Path(args.input).name,
        "features": features,
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(collection, fh, sort_keys=True)
        fh.write("\n")

    print("extract_pilot: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
    print(f"extract_pilot: wrote {out} ({len(features)} {args.mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
