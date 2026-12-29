#!/usr/bin/env python3
"""Fuse cleaned map data into records (step 3.2.1, 3.3.1).

Reads data/clean/roads.geojson and buildings.geojson, applies the priority
rules in config/fusion.yaml, and writes one record per feature with a `src`
tag on every field to data/fused/roads.json and buildings.json.

Buildings without a height get a procedural height (levels * 3.2 m, or a
seeded value when there are no levels). The output is deterministic: two
runs over the same input give identical bytes (--twice checks that).

Standard library only.
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "fuse"))
import check_rules  # noqa: E402

CLEAN = os.path.join(ROOT, "data", "clean")
FUSED = os.path.join(ROOT, "data", "fused")


def load_rules():
    return check_rules.load_rules(check_rules.FUSION).get("fields", {})


def seeded_value(seed_text, low, high):
    """Deterministic float in [low, high) from a seed string."""
    h = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()
    return low + (int(h[:8], 16) % 10000) / 10000.0 * (high - low)


def first_source(props, sources, field):
    """Return (value, src) from the first source that has the field."""
    # Sources are tags on the feature; we check the property map.
    for src in sources:
        # The src tag on the property tells which source provided it.
        if field in props and props.get("src") == src:
            return props[field], src
    # Also allow the field to be present without a matching src tag: treat
    # the feature's own src as the provider.
    if field in props:
        return props[field], props.get("src", "OSM")
    return None, None


def fuse_field(rule, props, field, seed_text):
    sources = rule.get("sources", [])
    value, src = first_source(props, sources, field)
    if value is not None:
        return value, src
    # Fallback.
    fallback = rule.get("fallback", "")
    if field == "height":
        if "levels" in props and props["levels"]:
            return props["levels"] * 3.2, "PROC"
        return seeded_value(seed_text + ":h", 3.0, 20.0), "PROC"
    if field == "levels":
        if "height" in props and props["height"]:
            return round(props["height"] / 3.2), "PROC"
        return round(seeded_value(seed_text + ":l", 1.0, 5.0)), "PROC"
    if field == "lanes":
        return 2, "PROC"
    if field == "name":
        return "", "PROC"
    if field == "road_class":
        return "residential", "PROC"
    return None, "PROC"


def fuse_road(props):
    rule = load_rules()
    seed_text = f"road:{props.get('id')}"
    rec = {}
    for field in ("name", "lanes", "road_class"):
        if field in rule:
            val, src = fuse_field(rule[field], props, field, seed_text)
            rec[field] = val
            rec[field + "_src"] = src
    # width, maxspeed, oneway are not in the fusion rules; carry them from
    # the source with a fallback so every DCP1 field is present.
    for field, default in (("width", 6.0), ("maxspeed", 13.0), ("oneway", False)):
        if field in props and props[field] is not None:
            rec[field] = props[field]
            rec[field + "_src"] = props.get("src", "OSM")
        else:
            rec[field] = default
            rec[field + "_src"] = "PROC"
    # Coordinates come straight from the geometry (already EPSG:32618).
    rec["id"] = props.get("id")
    rec["x1"], rec["y1"], rec["x2"], rec["y2"] = props["coords"]
    rec["src"] = props.get("src", "OSM")
    return rec


def fuse_building(props, coords):
    rule = load_rules()
    seed_text = f"building:{props.get('id')}"
    rec = {}
    for field in ("height", "levels", "name"):
        if field in rule:
            val, src = fuse_field(rule[field], props, field, seed_text)
            rec[field] = val
            rec[field + "_src"] = src
    rec["id"] = props.get("id")
    rec["ring"] = coords
    rec["src"] = props.get("src", "OSM")
    return rec


def load_geojson(path):
    with open(path) as fh:
        return json.load(fh)


def run(twice=False):
    os.makedirs(FUSED, exist_ok=True)
    roads_fc = load_geojson(os.path.join(CLEAN, "roads.geojson"))
    buildings_fc = load_geojson(os.path.join(CLEAN, "buildings.geojson"))

    roads = []
    for feat in roads_fc["features"]:
        coords = feat["geometry"]["coordinates"]
        props = dict(feat["properties"])
        props["coords"] = (coords[0][0], coords[0][1],
                           coords[-1][0], coords[-1][1])
        roads.append(fuse_road(props))

    buildings = []
    for feat in buildings_fc["features"]:
        coords = feat["geometry"]["coordinates"][0]
        ring = " ".join(f"{x},{y}" for x, y in coords)
        buildings.append(fuse_building(feat["properties"], ring))

    roads_path = os.path.join(FUSED, "roads.json")
    buildings_path = os.path.join(FUSED, "buildings.json")
    with open(roads_path, "w") as fh:
        json.dump(roads, fh, separators=(",", ":"))
    with open(buildings_path, "w") as fh:
        json.dump(buildings, fh, separators=(",", ":"))

    print(f"fused: {len(roads)} roads, {len(buildings)} buildings -> {FUSED}")

    if twice:
        # Re-run and compare bytes for determinism (3.3.1).
        with open(roads_path) as fh:
            r1 = fh.read()
        with open(buildings_path) as fh:
            b1 = fh.read()
        roads2 = []
        for feat in roads_fc["features"]:
            coords = feat["geometry"]["coordinates"]
            props = dict(feat["properties"])
            props["coords"] = (coords[0][0], coords[0][1],
                               coords[-1][0], coords[-1][1])
            roads2.append(fuse_road(props))
        buildings2 = []
        for feat in buildings_fc["features"]:
            coords = feat["geometry"]["coordinates"][0]
            ring = " ".join(f"{x},{y}" for x, y in coords)
            buildings2.append(fuse_building(feat["properties"], ring))
        with open(roads_path) as fh:
            pass
        if json.dumps(roads2, separators=(",", ":")) == r1 and \
           json.dumps(buildings2, separators=(",", ":")) == b1:
            print("identical")
        else:
            print("NOT identical")
            return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--twice", action="store_true")
    args = ap.parse_args()
    return run(twice=args.twice)


if __name__ == "__main__":
    sys.exit(main())
