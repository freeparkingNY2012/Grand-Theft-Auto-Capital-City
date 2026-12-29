#!/usr/bin/env python3
"""Fuse cleaned pilot GeoJSON into records with a src tag on every field.

Reads data/clean/roads.geojson and data/clean/buildings.geojson (outputs of
tools/data/extract_pilot.py), applies config/fusion.yaml, and writes
data/fused/roads.json and data/fused/buildings.json: one record per feature.

Output record shape (consumed by tools/pack/compile.py):
  road:     {"id": int, "geom": "lon,lat;...", <field>: value,
             "<field>_src": src, ...}
  building: {"id": int, "geom": "lon,lat;...", <field>: value,
             "<field>_src": src, ...}
Geometry is encoded as DCP1 `geom` strings (docs/tech/DCP1.md): a road's
LineString points, a building's first polygon ring (holes and extra
polygons of a MultiPolygon are dropped at this stage).

Fusion: the five fields in config/fusion.yaml are resolved by source
priority (first source with a value wins; here the clean data carries OSM
values, so OSM wins where present). `road_class` maps to the output field
`highway`. With no source value, the field's fallback applies: currently
only `height` produces a value (levels x 3.2 m, or a seeded random
height from the pack id when there are no levels — see _procedural_height);
other absent fields stay absent. Carried fields that fusion.yaml does not
govern (building kind, oneway, maxspeed) keep the extractor's src tag.

Run: python3 tools/fuse/run.py --pilot
     python3 tools/fuse/run.py --pilot --twice   (prints `identical`)
Exit 2 with a needs-data message when the clean GeoJSON files are absent.
"""

import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_rules import load_rules  # noqa: E402

LEVEL_HEIGHT_M = 3.2


def _num(text):
    """Leading number of a raw OSM tag value, e.g. '12.5' or '50' -> float."""
    if text is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(text))
    return float(m.group(0)) if m else None


def _geom_string(geometry):
    if not geometry:
        return ""
    coords = geometry.get("coordinates") or []
    gtype = geometry.get("type")
    if gtype == "LineString":
        ring = coords
    elif gtype == "Polygon" and coords:
        ring = coords[0]
    elif gtype == "MultiPolygon" and coords and coords[0]:
        ring = coords[0][0]
    else:
        return ""
    return ";".join(f"{lon},{lat}" for lon, lat in ring)


def _centroid(geom):
    pts = []
    for pair in geom.split(";"):
        if not pair:
            continue
        lon, lat = pair.split(",")
        pts.append((float(lon), float(lat)))
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def pack_id_for(lon, lat, grid_rows):
    for row in grid_rows:
        if row["west"] <= lon <= row["east"] and row["south"] <= lat <= row["north"]:
            return row["pack_id"]
    return "P_0_0"


def load_grid(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as fh:
        return [
            {k: (v if k == "pack_id" else float(v)) for k, v in row.items()}
            for row in csv.DictReader(fh)
        ]


def _resolve(rules, field, candidates):
    """candidates: {src: value}. First source in priority order with a value wins."""
    entry = rules.get(field, {})
    for src in entry.get("sources", []):
        if src in candidates and candidates[src] is not None:
            return candidates[src], src
    return None, None


def _procedural_height(record, pack_id):
    """Procedural building height (step 3.3.1), deterministic.

    With levels: levels x 3.2 m. Without levels: a seeded random height in
    [3.0, 15.0] m, seeded from "<pack_id>:<building id>" so the same building
    in the same pack always gets the same height across runs/machines.
    """
    levels = record.get("levels")
    if levels is not None:
        return round(int(levels) * LEVEL_HEIGHT_M, 2)
    seed = f"{pack_id or 'P_0_0'}:{record.get('id', 0)}"
    return round(random.Random(seed).uniform(3.0, 15.0), 2)


def fuse_road(feature, rules):
    props = feature.get("properties", {})
    record = {"id": int(props.get("osm_id", 0)), "geom": _geom_string(feature.get("geometry"))}
    extractor_src = props.get("src", "OSM")
    candidates = {
        "name": ({"OSM": props.get("name")} if props.get("name") else {}),
        "road_class": ({"OSM": props.get("highway")} if props.get("highway") else {}),
        "lanes": ({"OSM": int(_num(props.get("lanes")))} if _num(props.get("lanes")) is not None else {}),
    }
    out_field = {"name": "name", "road_class": "highway", "lanes": "lanes"}
    for field, cand in candidates.items():
        value, src = _resolve(rules, field, cand)
        if value is not None:
            record[out_field[field]] = value
            record[f"{out_field[field]}_src"] = src
    if props.get("oneway") in ("yes", "1", "true"):
        record["oneway"] = 1
        record["oneway_src"] = extractor_src
    elif props.get("oneway") in ("no", "0", "false"):
        record["oneway"] = 0
        record["oneway_src"] = extractor_src
    maxspeed = _num(props.get("maxspeed"))
    if maxspeed is not None:
        record["maxspeed"] = int(maxspeed)
        record["maxspeed_src"] = extractor_src
    return record


def fuse_building(feature, rules, grid_rows=(), grid_pack_hint=None):
    props = feature.get("properties", {})
    record = {"id": int(props.get("osm_id", 0)), "geom": _geom_string(feature.get("geometry"))}
    extractor_src = props.get("src", "OSM")
    levels_num = _num(props.get("building:levels"))
    candidates = {
        "name": ({"OSM": props.get("name")} if props.get("name") else {}),
        "height": ({"OSM": _num(props.get("height"))} if _num(props.get("height")) is not None else {}),
        "levels": ({"OSM": int(levels_num)} if levels_num is not None else {}),
    }
    for field, cand in candidates.items():
        value, src = _resolve(rules, field, cand)
        if value is not None:
            record[field] = value
            record[f"{field}_src"] = src
    if props.get("building"):
        record["building"] = props["building"]
        record["building_src"] = extractor_src
    if "height" not in record:
        procedural = _procedural_height(record, grid_pack_hint)
        if procedural is not None:
            record["height"] = procedural
            record["height_src"] = "PROC"
    return record


def fuse_all(clean_dir, rules, grid_rows):
    fused = {}
    for mode in ("roads", "buildings"):
        path = Path(clean_dir) / f"{mode}.geojson"
        if not path.exists():
            print(f"fuse: no {path}; build it first (steps 1.3.2/1.3.3)", file=sys.stderr)
            return None, 2
        features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        if mode == "roads":
            fused["roads"] = [fuse_road(f, rules) for f in features]
        else:
            records = []
            for f in features:
                geom = _geom_string(f.get("geometry"))
                centre = _centroid(geom)
                pack_id = pack_id_for(centre[0], centre[1], grid_rows) if centre else "P_0_0"
                records.append(fuse_building(f, rules, grid_rows, pack_id))
            fused["buildings"] = records
    return fused, 0


def render(fused):
    return {
        "roads.json": json.dumps(fused["roads"], indent=1, sort_keys=True) + "\n",
        "buildings.json": json.dumps(fused["buildings"], indent=1, sort_keys=True) + "\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="fuse the pilot clean data (default paths)")
    parser.add_argument("--twice", action="store_true", help="fuse twice and print identical if byte-identical")
    parser.add_argument("--clean-dir", default=str(ROOT / "data" / "clean"))
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "fused"))
    parser.add_argument("--fusion", default=str(ROOT / "config" / "fusion.yaml"))
    parser.add_argument("--grid", default=str(ROOT / "config" / "pack_grid.csv"))
    args = parser.parse_args()

    rules = load_rules(args.fusion)
    grid_rows = load_grid(args.grid)
    fused, code = fuse_all(args.clean_dir, rules, grid_rows)
    if fused is None:
        return code
    rendered = render(fused)
    if args.twice:
        fused2, code2 = fuse_all(args.clean_dir, rules, grid_rows)
        if fused2 is None or render(fused2) != rendered:
            print("different")
            return 1
        print("identical")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, text in rendered.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    print(f"fused {len(fused['roads'])} roads, {len(fused['buildings'])} buildings -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
