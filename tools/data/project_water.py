#!/usr/bin/env python3
"""Project the WGS84 water polygons to EPSG:32618 millimetres (step 5.4.3).

The water extractor (tools/data/extract_water.py) writes WGS84 lon/lat, the
same shape as the roads/buildings extract; the pack pipeline projects those
to EPSG:32618 with tools/fuse/utm.py on the runner. The Godot water meshes
need the same treatment, so this tool reads the water.geojson FeatureCollection
and writes water_mm.geojson with every coordinate replaced by
[x_mm, y_mm] EPSG:32618 millimetres (out/ is git-ignored; pass --out to change).

Usage:
    python3 tools/data/project_water.py [--in data/clean/water.geojson] [--out data/clean/water_mm.geojson]

Geometry types: Polygon and MultiPolygon are kept (outer rings only, the
extractor emits no interior rings); anything else is skipped and counted.
The output keeps properties untouched and records crs/unit in the top-level
note so a reader can tell it from its WGS84 parent. Standard library only,
like tools/fuse/utm.py it relies on.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import utm  # noqa: E402

DEFAULT_IN = ROOT / "data" / "clean" / "water.geojson"
DEFAULT_OUT = ROOT / "data" / "clean" / "water_mm.geojson"


def _project_ring(ring: list) -> list:
    out = []
    for p in ring:
        if not isinstance(p, (list, tuple)) or len(p) < 2:
            continue
        x_mm, y_mm = utm.to_utm18n_mm(float(p[0]), float(p[1]))
        out.append([int(x_mm), int(y_mm)])
    return out


def project_features(features: list) -> tuple[list, dict]:
    kept: list[dict] = []
    stats = {"polygons": 0, "multipolygons": 0, "skipped_geometry": 0, "rings": 0}
    for feature in features:
        geometry = feature.get("geometry") or {}
        gtype = geometry.get("type")
        props = feature.get("properties") or {}
        if gtype == "Polygon":
            rings = [_project_ring(r) for r in (geometry.get("coordinates") or [])]
            rings = [r for r in rings if len(r) >= 4]
            if not rings:
                stats["skipped_geometry"] += 1
                continue
            stats["polygons"] += 1
        elif gtype == "MultiPolygon":
            parts = []
            for part in geometry.get("coordinates") or []:
                rings = [_project_ring(r) for r in part]
                rings = [r for r in rings if len(r) >= 4]
                if rings:
                    parts.append(rings)
            if not parts:
                stats["skipped_geometry"] += 1
                continue
            stats["multipolygons"] += 1
        else:
            stats["skipped_geometry"] += 1
            continue
        if gtype == "Polygon":
            coords = rings
        else:
            coords = parts
        stats["rings"] += len(coords) if gtype == "Polygon" else sum(len(p) for p in coords)
        kept.append({"type": "Feature", "properties": props,
                     "geometry": {"type": gtype, "coordinates": coords}})
    return kept, stats


def project_collection(collection: dict) -> tuple[dict, dict]:
    kept, stats = project_features(collection.get("features") or [])
    out = {
        "type": "FeatureCollection",
        "note": "EPSG:32618 millimetres (projected by tools/data/project_water.py from WGS84)",
        "crs": "EPSG:32618",
        "unit": "mm",
        "box": collection.get("box"),
        "source": collection.get("source"),
        "features": kept,
    }
    return out, stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="src", default=str(DEFAULT_IN))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    src_path = Path(args.src)
    if not src_path.is_file():
        print(f"project_water: no water file at {src_path}", file=sys.stderr)
        return 2
    collection = json.loads(src_path.read_text())
    out, stats = project_collection(collection)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True))
    print(f"project_water: {len(out['features'])} features "
          f"(polygons={stats['polygons']} multipolygons={stats['multipolygons']} "
          f"skipped_geometry={stats['skipped_geometry']} rings={stats['rings']}) -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
