#!/usr/bin/env python3
"""Fuse the cleaned features into pack records (steps 3.2.1, 3.3.1).

Input:  data/clean/roads.geojson and data/clean/buildings.geojson
        (tools/data/extract_pilot.py on the real extract, or
         tools/synthetic/clean_geojson.py for the labelled synthetic set, D-016)
Rules:  config/fusion.yaml - per field, the sources in order of trust and the
        procedural fallback when none of them has the value.
Output: data/fused/roads.json and data/fused/buildings.json

Every field carries the source that supplied it (`src`), so the pack can say
which values came from data and which were filled in. Coordinates are
reprojected from WGS84 to EPSG:32618 millimetres here (tools/fuse/utm.py), which
is where docs/ARCHITECTURE.md puts the reprojection.

Usage:
    python3 tools/fuse/run.py --pilot              # write data/fused/
    python3 tools/fuse/run.py --pilot --twice      # run twice, print "identical"
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import utm  # noqa: E402
from check_rules import load as load_rules  # noqa: E402  (same directory)

CLEAN_DIR = ROOT / "data" / "clean"
FUSED_DIR = ROOT / "data" / "fused"
RULES = ROOT / "config" / "fusion.yaml"
GRID = ROOT / "config" / "pack_grid.csv"

# Which tags a source can supply. A source with no tags (COUNTY, DEM, TIGER) is
# simply never available until that layer is downloaded; the rules still name it
# so the order is written down.
SOURCE_TAGS = {
    "height": {"OSM": ("height",)},
    "levels": {"OSM": ("building:levels",)},
    "lanes": {"OSM": ("lanes",)},
    "name": {"OSM": ("name",)},
    "road_class": {"OSM": ("highway",), "TIGER": ("mtfcc",)},
    "oneway": {"OSM": ("oneway",)},
    "maxspeed": {"OSM": ("maxspeed",)},
}

# Road-class defaults from config/fusion.yaml (fallback_rule text).
LANES_BY_CLASS = {
    "motorway": 4, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 2,
    "residential": 2, "unclassified": 2, "service": 1, "footway": 0,
    "pedestrian": 0, "cycleway": 0, "path": 0,
}
MAXSPEED_BY_CLASS = {
    "motorway": 105, "trunk": 100, "primary": 65, "secondary": 55, "tertiary": 48,
    "residential": 40, "unclassified": 40, "service": 30, "footway": 8,
    "pedestrian": 8, "cycleway": 8, "path": 8,
}
ONEWAY_BY_CLASS = {"motorway": 1, "trunk": 1}

LEVELHEIGHT_MM = 3200  # 3.2 m per level, from the D-011/D-016 fallback rules


# ------------------------------------------------------------------ parsing


def parse_length_mm(value):
    """'32', '32 m', '104 ft', '31.5' -> millimetres, or None."""
    if value is None:
        return None
    text = str(value).strip().lower().replace(",", ".")
    number = ""
    for ch in text:
        if ch.isdigit() or ch == ".":
            number += ch
        elif number:
            break
    if not number:
        return None
    try:
        amount = float(number)
    except ValueError:
        return None
    if "ft" in text or "feet" in text or "'" in text:
        return int(round(amount * 0.3048 * 1000))
    return int(round(amount * 1000))


def parse_int(value, first_only: bool = True):
    if value is None:
        return None
    text = str(value).replace(";", ",").split(",")[0].strip()
    try:
        return int(float(text))
    except ValueError:
        return None


def parse_oneway(value):
    """0 unknown, 1 one-way, 2 two-way (docs/tech/DCP1.md)."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("yes", "true", "1", "-1", "reverse"):
        return 1
    if text in ("no", "false", "0"):
        return 2
    return None


def parse_speed_kmh(value):
    if value is None:
        return None
    text = str(value).strip().lower()
    if "mph" in text:
        number = text.replace("mph", "").strip()
        try:
            return int(round(float(number) * 1.609344))
        except ValueError:
            return None
    if text in ("walk", "none", "signals"):
        return 8
    return parse_int(text)


# ------------------------------------------------------------------ geometry


def rings_of(geometry):
    kind = (geometry or {}).get("type")
    coords = (geometry or {}).get("coordinates") or []
    if kind == "Polygon":
        return [[tuple(p) for p in ring] for ring in coords]
    if kind == "MultiPolygon":
        return [[tuple(p) for p in ring] for polygon in coords for ring in polygon]
    return []


def largest_ring(rings):
    def area(ring):
        total = 0.0
        for i in range(len(ring) - 1):
            x0, y0 = ring[i]
            x1, y1 = ring[i + 1]
            total += x0 * y1 - x1 * y0
        return abs(total / 2)

    return max(rings, key=area) if rings else []


def centroid(points):
    if not points:
        return None
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


# ------------------------------------------------------------------ pack grid


UNASSIGNED = "UNASSIGNED"


def load_grid(path: Path):
    cells = []
    if not path.is_file():
        return cells
    lines = path.read_text(encoding="utf-8").strip().splitlines()[1:]
    for line in lines:
        pack_id, west, south, east, north = line.split(",")
        cells.append((pack_id, float(west), float(south), float(east), float(north)))
    return cells


def pack_for(cells, lon: float, lat: float) -> str:
    for pack_id, west, south, east, north in cells:
        if west <= lon < east and south <= lat < north:
            return pack_id
    if cells:  # the last cell's east/north edges are inclusive
        pack_id, west, south, east, north = cells[-1]
        if west <= lon <= east and south <= lat <= north:
            return pack_id
    return UNASSIGNED


# ------------------------------------------------------------------ fusion


def source_value(props: dict, field: str, order):
    """Return (value, source) for the first source in the order that has it."""
    tags_by_source = SOURCE_TAGS.get(field, {})
    for source in order:
        for tag in tags_by_source.get(str(source), ()):
            if tag in props and str(props[tag]).strip() != "":
                return props[tag], str(source)
    return None, None


def fuse_road(feature, rules, cells):
    props = feature.get("properties") or {}
    data_src = str(props.get("src") or "PROC")
    coords = ((feature.get("geometry") or {}).get("coordinates") or [])
    if len(coords) < 2:
        return None, "road with fewer than two points"
    centre = centroid([(c[0], c[1]) for c in coords])
    pack_id = pack_for(cells, centre[0], centre[1])
    fields = rules.get("fields", {})

    def order(name):
        return (fields.get(name) or {}).get("order") or []

    road_class, src_class = source_value(props, "road_class", order("road_class"))
    road_class = str(road_class).strip().lower() if road_class else None
    if road_class is None:
        road_class = "residential"
        src_class = "PROC"

    name, src_name = source_value(props, "name", order("name"))
    name = str(name) if name is not None else ""
    if name == "":
        src_name = "PROC"

    lanes, src_lanes = source_value(props, "lanes", order("lanes"))
    lanes = parse_int(lanes)
    if lanes is None:
        lanes = LANES_BY_CLASS.get(road_class, 2)
        src_lanes = "PROC"
    else:
        src_lanes = data_src

    oneway, src_oneway = source_value(props, "oneway", order("oneway"))
    oneway = parse_oneway(oneway)
    if oneway is None:
        oneway = ONEWAY_BY_CLASS.get(road_class, 2)
        src_oneway = "PROC"
    else:
        src_oneway = data_src

    speed, src_speed = source_value(props, "maxspeed", order("maxspeed"))
    speed = parse_speed_kmh(speed)
    if speed is None:
        speed = MAXSPEED_BY_CLASS.get(road_class, 40)
        src_speed = "PROC"
    else:
        src_speed = data_src

    return {
        "osm_id": int(props.get("osm_id") or 0),
        "pack_id": pack_id,
        "synthetic": bool(props.get("synthetic")),
        "xy_mm": [list(utm.to_utm18n_mm(lon, lat)) for lon, lat in coords],
        "centroid": [round(centre[0], 7), round(centre[1], 7)],
        "highway": road_class,
        "name": name,
        "lanes": lanes,
        "oneway": oneway,
        "maxspeed_kmh": speed,
        "src_highway": data_src if src_class != "PROC" else "PROC",
        "src_name": data_src if src_name != "PROC" else "PROC",
        "src_lanes": src_lanes,
        "src_oneway": src_oneway,
        "src_maxspeed": src_speed,
    }, None


def seeded_height_mm(pack_id: str, osm_id: int) -> int:
    """6-40 m from a seed of pack id + feature id (3.3.1)."""
    digest = hashlib.sha256(f"{pack_id}:{osm_id}".encode("utf-8")).digest()
    span = 40_000 - 6_000
    return 6_000 + int.from_bytes(digest[:4], "big") % (span + 1)


def fuse_building(feature, rules, cells):
    props = feature.get("properties") or {}
    data_src = str(props.get("src") or "PROC")
    ring = largest_ring(rings_of(feature.get("geometry")))
    if len(ring) < 4:
        return None, "building without a closed ring"
    if ring[0] == ring[-1]:
        ring = ring[:-1]
    centre = centroid(ring)
    pack_id = pack_for(cells, centre[0], centre[1])
    fields = rules.get("fields", {})

    def order(name):
        return (fields.get(name) or {}).get("order") or []

    levels, src_levels = source_value(props, "levels", order("levels"))
    levels = parse_int(levels)
    if levels is not None:
        src_levels = data_src
    else:
        levels = 0
        src_levels = "PROC"

    height_mm, src_height = source_value(props, "height", order("height"))
    height_mm = parse_length_mm(height_mm)
    if height_mm is not None:
        src_height = data_src
    elif levels:
        height_mm = levels * LEVELHEIGHT_MM
        src_height = "PROC"
    else:
        height_mm = seeded_height_mm(pack_id, int(props.get("osm_id") or 0))
        src_height = "PROC"

    if not levels and height_mm:
        levels = max(1, int(round(height_mm / LEVELHEIGHT_MM)))
        src_levels = "PROC"

    name, src_name = source_value(props, "name", order("name"))
    name = str(name) if name is not None else ""
    # A value that came from a tag carries the dataset's provenance: OSM for a
    # real extract, PROC for the synthetic set (D-016). Never "OSM" on synthetic
    # data, so a pack cannot claim OSM provenance it does not have.
    src_name = data_src if name else "PROC"

    return {
        "osm_id": int(props.get("osm_id") or 0),
        "pack_id": pack_id,
        "synthetic": bool(props.get("synthetic")),
        "xy_mm": [list(utm.to_utm18n_mm(lon, lat)) for lon, lat in ring],
        "centroid": [round(centre[0], 7), round(centre[1], 7)],
        "height_mm": int(height_mm),
        "levels": int(levels),
        "name": name,
        "src_height": src_height,
        "src_levels": src_levels,
        "src_name": src_name,
    }, None


def read_features(path: Path):
    if not path.is_file():
        return None, f"missing {path}"
    with path.open(encoding="utf-8") as fh:
        doc = json.load(fh)
    return doc.get("features") or [], None


def fuse(clean_dir: Path, out_dir: Path, rules: dict, grid_path: Path):
    cells = load_grid(grid_path)
    report = {"pack_grid": grid_path.name, "packs": len(cells), "roads": {}, "buildings": {}}
    skipped = []
    for mode, fuse_one in (("roads", fuse_road), ("buildings", fuse_building)):
        features, error = read_features(clean_dir / f"{mode}.geojson")
        if error:
            return None, error
        records = []
        for feature in features:
            record, why = fuse_one(feature, rules, cells)
            if record is None:
                skipped.append(f"{mode}:{why}")
                continue
            records.append(record)
        records.sort(key=lambda r: (r["pack_id"], r["osm_id"]))
        synthetic = all(r.get("synthetic") for r in records) and bool(records)
        out_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_by": "tools/fuse/run.py",
            "synthetic": synthetic,
            "note": "SYNTHETIC TEST DATA (D-016), not the pilot extract" if synthetic else "fused from data/clean",
            "count": len(records),
            "records": records,
        }
        with (out_dir / f"{mode}.json").open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, sort_keys=True, indent=1)
            fh.write("\n")
        report[mode] = {
            "features": len(features),
            "records": len(records),
            "synthetic": synthetic,
            "src_counts": _count_src(records),
            # Issue #73: pack_for() returns UNASSIGNED for a feature whose
            # centroid is outside every cell, and tools/pack/compile.py writes
            # only the packs named in the grid, so these records are dropped
            # there. Count them here so the loss is a number, not a silence.
            "unassigned": sum(1 for r in records if r.get("pack_id") == UNASSIGNED),
        }
    report["unassigned"] = {"roads": report["roads"]["unassigned"],
                            "buildings": report["buildings"]["unassigned"]}
    report["skipped"] = skipped
    return report, None


def _count_src(records):
    counts: dict = {}
    for record in records:
        for key, value in record.items():
            if key.startswith("src_"):
                counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", action="store_true", help="use the pilot paths")
    ap.add_argument("--clean-dir", default=str(CLEAN_DIR))
    ap.add_argument("--out-dir", default=str(FUSED_DIR))
    ap.add_argument("--rules", default=str(RULES))
    ap.add_argument("--grid", default=str(GRID))
    ap.add_argument("--twice", action="store_true", help="run twice and compare the output")
    args = ap.parse_args(argv)

    rules = load_rules(Path(args.rules))
    if not rules.get("fields"):
        print(f"run: {args.rules} has no fields; is the file there?", file=sys.stderr)
        return 2

    report, error = fuse(Path(args.clean_dir), Path(args.out_dir), rules, Path(args.grid))
    if error:
        print(f"run: {error}", file=sys.stderr)
        print("run: synthetic data is written by tools/synthetic/clean_geojson.py (D-016)", file=sys.stderr)
        return 2

    for mode in ("roads", "buildings"):
        info = report[mode]
        print(f"run: {mode}: {info['records']} records from {info['features']} features "
              f"(src counts {info['src_counts']})" + (" [synthetic]" if info["synthetic"] else ""))
    for line in report["skipped"]:
        print(f"run: skipped {line}")
    print(f"run: unassigned: {report['unassigned']['roads']} roads, "
          f"{report['unassigned']['buildings']} buildings whose centroid is outside every cell of "
          f"{Path(args.grid).name} (tools/pack/compile.py drops these; issue #73)")
    print(f"run: wrote {Path(args.out_dir)}/roads.json and buildings.json")

    if args.twice:
        out = Path(args.out_dir)
        first_bytes = ((out / "roads.json").read_bytes(), (out / "buildings.json").read_bytes())
        _second_report, error2 = fuse(Path(args.clean_dir), out, rules, Path(args.grid))
        if error2:
            print(f"run: second pass failed: {error2}", file=sys.stderr)
            return 1
        second_bytes = ((out / "roads.json").read_bytes(), (out / "buildings.json").read_bytes())
        if first_bytes == second_bytes:
            print("identical")
            return 0
        print("NOT identical: two runs on the same input gave different bytes", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
