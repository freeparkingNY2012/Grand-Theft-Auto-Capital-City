#!/usr/bin/env python3
"""Project the water polygons of data/clean/water.geojson into UTM 18N millimetres.

Why this exists (step 5.4.3): the game draws what the packs and side files give
it in EPSG:32618 millimetres, because a streamed chunk needs metres relative to
the floating origin, not degrees. `tools/data/extract_water.py` (step 5.4.2)
writes WGS84 lon/lat GeoJSON for the runner. This tool turns that into the small
JSON the scene reads: one record per ring, coordinates already in millimetres.

The projection is the same one the pack pipeline uses, `tools/fuse/utm.py`
(transverse Mercator, Snyder 8-9/8-10), so the water and the roads land on the
same metres.

Input:  data/clean/water.geojson            (from tools/data/extract_water.py)
        a fixture written by tools/make_test_water.py for a synthetic run
Output: out/water/<name>.json               records: osm_id, osm_type, kind,
                                            name, xy_mm [[x, y], ...]

Height: an OSM water area carries no surface height in our clean output (the
extract keeps natural/water/name only), so every record is drawn at 0 m — sea
level — and the game decides what to do about a water body above or below it.
That is stated here and in the step log rather than guessed per feature.

Holes: a ring list with more than one ring keeps every ring as its own record,
so an island inside a lake is drawn as water too until holes are subtracted
(they are not, and the hole count is printed). Same limitation
`tools/data/extract_water.py` records for building rings.

Standard library only, like every other tool here.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import utm  # noqa: E402

DEFAULT_INPUT = ROOT / "data" / "clean" / "water.geojson"
DEFAULT_OUT = ROOT / "out" / "water" / "pilot.json"


def rings_of(geometry: dict) -> list[tuple[list, int, int]]:
    """Every ring in a Polygon or MultiPolygon as (ring, polygon_index, ring_index).

    ring_index 0 is an outer ring; anything higher is a hole in that polygon.
    A MultiPolygon's second polygon is a second *outer* ring, not a hole, which
    is why the polygon index is kept: the first version of this file counted it
    as a hole and printed the wrong number.
    """
    kind = (geometry or {}).get("type")
    coords = (geometry or {}).get("coordinates") or []
    rings: list[tuple[list, int, int]] = []
    if kind == "Polygon":
        rings = [(list(ring), 0, index) for index, ring in enumerate(coords)]
    elif kind == "MultiPolygon":
        rings = [(list(ring), polygon_index, ring_index)
                 for polygon_index, polygon in enumerate(coords)
                 for ring_index, ring in enumerate(polygon)]
    return rings


def project_document(doc: dict) -> tuple[dict, dict]:
    """Return (projected document, stats). Pure: no file or network access."""
    features = doc.get("features") or []
    records: list[dict] = []
    stats = {"features": len(features), "polygons": 0, "rings": 0, "holes": 0,
             "rings_dropped": 0, "points": 0}
    for feature in features:
        props = feature.get("properties") or {}
        rings = rings_of(feature.get("geometry") or {})
        if not rings:
            stats["rings_dropped"] += 1
            continue
        stats["polygons"] += 1
        for ring, _polygon_index, ring_index in rings:
            if len(ring) < 3:
                stats["rings_dropped"] += 1
                continue
            points = []
            for point in ring:
                lon, lat = float(point[0]), float(point[1])
                x_mm, y_mm = utm.to_utm18n_mm(lon, lat)
                points.append([x_mm, y_mm])
            # a closed GeoJSON ring repeats its first point; the mesh wraps
            # around instead of duplicating the vertex
            if len(points) > 1 and points[0] == points[-1]:
                points.pop()
            if len(points) < 3:
                stats["rings_dropped"] += 1
                continue
            if ring_index > 0:
                stats["holes"] += 1
            stats["rings"] += 1
            stats["points"] += len(points)
            records.append({
                "osm_id": int(props.get("osm_id") or 0),
                "osm_type": str(props.get("osm_type") or ""),
                "kind": str(props.get("water") or props.get("natural") or "water"),
                "name": str(props.get("name") or ""),
                "ring_index": ring_index,
                "level_mm": 0,
                "xy_mm": points,
            })
    out = {
        "generated_by": "tools/water/project.py",
        "crs": "EPSG:32618",
        "unit": "millimetre",
        "source": str(doc.get("source") or ""),
        "synthetic": bool(doc.get("synthetic", False)),
        "note": "rings in UTM 18N millimetres; every water surface at 0 m (level_mm 0)",
        "count": len(records),
        "stats": stats,
        "records": records,
    }
    return out, stats


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--pilot", action="store_true", help="use the pilot paths")
    args = parser.parse_args(argv)

    source = Path(args.input)
    out_path = Path(args.out)
    if args.pilot:
        source, out_path = DEFAULT_INPUT, DEFAULT_OUT

    if not source.is_file():
        print(f"project: no water polygons at {source} "
              f"(run tools/data/extract_water.py on the runner, or tools/make_test_water.py)",
              file=sys.stderr)
        return 2

    try:
        doc = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"project: {source} is not readable JSON: {error}", file=sys.stderr)
        return 2

    projected, stats = project_document(doc)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(projected, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    synthetic = " [synthetic data, D-016]" if projected["synthetic"] else ""
    print(f"project: {stats['features']} features -> {stats['rings']} rings, {stats['points']} points "
          f"({stats['holes']} hole ring(s) kept as water, {stats['rings_dropped']} ring(s) dropped){synthetic}")
    print(f"project: wrote {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
