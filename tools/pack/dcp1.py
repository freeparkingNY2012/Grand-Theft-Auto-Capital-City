#!/usr/bin/env python3
"""DCP1 writer and reader (steps 2.3.1, 2.4.1), stdlib only.

Format: docs/tech/DCP1.md. write_pack(path, pack_id, records) takes fused
records (tools/fuse/run.py shape, with "kind" added by the caller or
inferred: roads have lanes, buildings have height_m) and writes a
deterministic pack. read_pack(path) returns the same records: coordinates
back to float degrees, height_cm back to height_m, src codes back to tag
strings. Synthetic records (D-016) exercise this exactly like real ones.
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1
SCALE = 10_000_000
SRC_CODES = {"OSM": 0, "COUNTY": 1, "TIGER": 2, "DEM": 3, "AERIAL": 4, "PROC": 5}
SRC_NAMES = {v: k for k, v in SRC_CODES.items()}


def _kind(rec: dict) -> str:
    if "kind" in rec:
        return rec["kind"]
    return "building" if "height_m" in rec else "road"


def _delta_coords(points: list) -> list[int]:
    out: list[int] = []
    px = py = 0
    first = True
    for lon, lat in points:
        x, y = round(lon * SCALE), round(lat * SCALE)
        if first:
            out += [x, y]
            first = False
        else:
            out += [x - px, y - py]
        px, py = x, y
    return out


def _undelta(flat: list[int]) -> list[list[float]]:
    pts, cx, cy = [], 0, 0
    for i in range(0, len(flat) - 1, 2):
        cx += flat[i]
        cy += flat[i + 1]
        pts.append([round(cx / SCALE, 7), round(cy / SCALE, 7)])
    return pts


def _points_of(rec: dict) -> list:
    geom = rec.get("geometry") or {}
    coords = geom.get("coordinates")
    if coords is None and "coordinates" in rec:
        return rec["coordinates"]
    if coords is None and "ring" in rec:
        return rec["ring"]
    if geom.get("type") == "LineString":
        return coords[0] if coords else []
    if geom.get("type") == "Polygon" and coords:
        return coords[0]
    # MultiPolygon / nested: flatten first ring/line
    node = coords
    while isinstance(node, list) and node and isinstance(node[0], list) \
            and node[0] and isinstance(node[0][0], list):
        node = node[0]
    return node or []


def write_pack(path, pack_id: str, records: list[dict], bounds: dict | None = None) -> Path:
    roads = [r for r in records if _kind(r) == "road"]
    buildings = [r for r in records if _kind(r) == "building"]
    body_obj = {
        "road_id": [str(r.get("id", "")) for r in roads],
        "road_lanes": [int(r.get("lanes", 2)) for r in roads],
        "road_lanes_src": [SRC_CODES.get(r.get("lanes_src", "PROC"), 5) for r in roads],
        "road_name": [str(r.get("name", "")) for r in roads],
        "road_name_src": [SRC_CODES.get(r.get("name_src", "PROC"), 5) for r in roads],
        "road_class": [str(r.get("road_class", "service")) for r in roads],
        "road_class_src": [SRC_CODES.get(r.get("road_class_src", "PROC"), 5) for r in roads],
        "road_coords_delta": [_delta_coords(_points_of(r)) for r in roads],
        "building_id": [str(r.get("id", "")) for r in buildings],
        "building_height_cm": [int(round(r.get("height_m", 0) * 100)) for r in buildings],
        "building_height_src": [SRC_CODES.get(r.get("height_src", "PROC"), 5) for r in buildings],
        "building_levels": [int(r.get("levels")) if r.get("levels") is not None else -1
                              for r in buildings],
        "building_levels_src": [SRC_CODES.get(r.get("levels_src", "PROC"), 5) for r in buildings],
        "building_name": [str(r.get("name", "")) for r in buildings],
        "building_name_src": [SRC_CODES.get(r.get("name_src", "PROC"), 5) for r in buildings],
        "building_ring_delta": [_delta_coords(_points_of(r)) for r in buildings],
    }
    body_plain = json.dumps(body_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    body = zlib.compress(body_plain, 9)
    header = {
        "pack_id": pack_id,
        "bounds": bounds or {},
        "schema_version": SCHEMA_VERSION,
        "counts": {"road": len(roads), "building": len(buildings)},
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    header_bytes = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")
    blob = MAGIC + struct.pack(">H", VERSION) + struct.pack(">I", len(header_bytes)) \
        + header_bytes + body
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    return out


def read_pack(path) -> dict:
    data = Path(path).read_bytes()
    if data[:4] != MAGIC:
        raise ValueError(f"not a DCP1 pack: {path}")
    version, header_len = struct.unpack(">H", data[4:6])[0], struct.unpack(">I", data[6:10])[0]
    header = json.loads(data[10:10 + header_len].decode("utf-8"))
    body = data[10 + header_len:]
    if hashlib.sha256(body).hexdigest() != header.get("body_sha256"):
        raise ValueError(f"DCP1 body sha256 mismatch: {path}")
    cols = json.loads(zlib.decompress(body).decode("utf-8"))
    records = []
    for i in range(header["counts"]["road"]):
        records.append({
            "kind": "road", "id": cols["road_id"][i],
            "lanes": cols["road_lanes"][i],
            "lanes_src": SRC_NAMES.get(cols["road_lanes_src"][i], "PROC"),
            "name": cols["road_name"][i],
            "name_src": SRC_NAMES.get(cols["road_name_src"][i], "PROC"),
            "road_class": cols["road_class"][i],
            "road_class_src": SRC_NAMES.get(cols["road_class_src"][i], "PROC"),
            "coordinates": _undelta(cols["road_coords_delta"][i]),
        })
    for i in range(header["counts"]["building"]):
        levels = cols["building_levels"][i]
        records.append({
            "kind": "building", "id": cols["building_id"][i],
            "height_m": cols["building_height_cm"][i] / 100.0,
            "height_src": SRC_NAMES.get(cols["building_height_src"][i], "PROC"),
            "levels": levels if levels >= 0 else None,
            "levels_src": SRC_NAMES.get(cols["building_levels_src"][i], "PROC"),
            "name": cols["building_name"][i],
            "name_src": SRC_NAMES.get(cols["building_name_src"][i], "PROC"),
            "ring": _undelta(cols["building_ring_delta"][i]),
        })
    return {"header": header, "version": version, "records": records}
