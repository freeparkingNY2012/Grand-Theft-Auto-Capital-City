#!/usr/bin/env python3
"""DCP1 binary pack writer (and reader in 2.4.1) using Python stdlib only."""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Any

MAGIC = b"DCP1"
VERSION = 1
SCHEMA_VERSION = 1


def _pack_int_col(values: list[int], fmt: str) -> bytes:
    """Delta-code integers and pack with struct format ('<q' for int64, '<i' for int32)."""
    out = bytearray()
    prev = 0
    for v in values:
        iv = int(v)
        delta = iv - prev
        out.extend(struct.pack(fmt, delta))
        prev = iv
    return bytes(out)


def _pack_float_col(values: list[float]) -> bytes:
    out = bytearray()
    for v in values:
        out.extend(struct.pack("<f", float(v)))
    return bytes(out)


def _pack_str_col(values: list[str]) -> bytes:
    out = bytearray()
    for v in values:
        b = str(v).encode("utf-8")
        out.extend(struct.pack("<H", len(b)))
        out.extend(b)
    return bytes(out)


def _pack_geom_col(arrays: list[list[list[float]] | list[tuple[float, float]]]) -> bytes:
    out = bytearray()
    for pts in arrays:
        out.extend(struct.pack("<I", len(pts)))
        for pt in pts:
            out.extend(struct.pack("<ff", float(pt[0]), float(pt[1])))
    return bytes(out)


def _split_records(records: dict[str, Any] | list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if isinstance(records, dict):
        return list(records.get("roads", [])), list(records.get("buildings", []))
    roads: list[dict[str, Any]] = []
    buildings: list[dict[str, Any]] = []
    for rec in records:
        rtype = rec.get("type")
        if rtype == "road":
            roads.append(rec)
        elif rtype == "building":
            buildings.append(rec)
        else:
            raise ValueError(f"Unknown record type: {rtype!r}")
    return roads, buildings


def _encode_body(roads: list[dict[str, Any]], buildings: list[dict[str, Any]]) -> bytes:
    buf = bytearray()
    # Road columns
    buf.extend(_pack_int_col([r.get("id", 0) for r in roads], "<q"))
    buf.extend(_pack_str_col([r.get("highway", "") for r in roads]))
    buf.extend(_pack_str_col([r.get("name", "") for r in roads]))
    buf.extend(_pack_int_col([r.get("lanes", 0) for r in roads], "<i"))
    buf.extend(_pack_int_col([r.get("oneway", 0) for r in roads], "<i"))
    buf.extend(_pack_float_col([r.get("maxspeed", 0.0) for r in roads]))
    buf.extend(_pack_geom_col([r.get("points", []) for r in roads]))
    buf.extend(_pack_str_col([r.get("src", "PROC") for r in roads]))

    # Building columns
    buf.extend(_pack_int_col([b.get("id", 0) for b in buildings], "<q"))
    buf.extend(_pack_str_col([b.get("building", "") for b in buildings]))
    buf.extend(_pack_str_col([b.get("name", "") for b in buildings]))
    buf.extend(_pack_float_col([b.get("height", 0.0) for b in buildings]))
    buf.extend(_pack_int_col([b.get("levels", 0) for b in buildings], "<i"))
    buf.extend(_pack_geom_col([b.get("footprint", []) for b in buildings]))
    buf.extend(_pack_str_col([b.get("src", "PROC") for b in buildings]))
    return bytes(buf)


def write_pack(
    path: str | Path,
    pack_id: str,
    records: dict[str, Any] | list[dict[str, Any]],
    bounds: dict[str, float] | None = None,
) -> Path:
    roads, buildings = _split_records(records)
    raw_body = _encode_body(roads, buildings)
    body_sha256 = hashlib.sha256(raw_body).hexdigest()
    compressed_body = zlib.compress(raw_body, level=6)

    header_obj = {
        "pack_id": pack_id,
        "bounds": bounds or {"west": 0.0, "south": 0.0, "east": 0.0, "north": 0.0},
        "counts": {"roads": len(roads), "buildings": len(buildings)},
        "schema_version": SCHEMA_VERSION,
        "body_sha256": body_sha256,
    }
    header_bytes = json.dumps(header_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")

    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<II", VERSION, len(header_bytes)))
        f.write(header_bytes)
        f.write(compressed_body)
    return out_path


def _unpack_int_col(data: bytes, offset: int, count: int, fmt: str) -> tuple[list[int], int]:
    size = struct.calcsize(fmt)
    vals: list[int] = []
    prev = 0
    for _ in range(count):
        (delta,) = struct.unpack_from(fmt, data, offset)
        offset += size
        prev += delta
        vals.append(prev)
    return vals, offset


def _unpack_float_col(data: bytes, offset: int, count: int) -> tuple[list[float], int]:
    vals: list[float] = []
    for _ in range(count):
        (v,) = struct.unpack_from("<f", data, offset)
        offset += 4
        vals.append(v)
    return vals, offset


def _unpack_str_col(data: bytes, offset: int, count: int) -> tuple[list[str], int]:
    vals: list[str] = []
    for _ in range(count):
        (slen,) = struct.unpack_from("<H", data, offset)
        offset += 2
        vals.append(data[offset : offset + slen].decode("utf-8"))
        offset += slen
    return vals, offset


def _unpack_geom_col(data: bytes, offset: int, count: int) -> tuple[list[list[list[float]]], int]:
    vals: list[list[list[float]]] = []
    for _ in range(count):
        (npts,) = struct.unpack_from("<I", data, offset)
        offset += 4
        pts: list[list[float]] = []
        for _ in range(npts):
            x, y = struct.unpack_from("<ff", data, offset)
            offset += 8
            pts.append([x, y])
        vals.append(pts)
    return vals, offset


def read_pack(path: str | Path) -> dict[str, Any]:
    raw = Path(path).read_bytes()
    if len(raw) < 12 or raw[:4] != MAGIC:
        raise ValueError("Invalid DCP1 magic")
    version, header_len = struct.unpack_from("<II", raw, 4)
    if version != VERSION:
        raise ValueError(f"Unsupported DCP1 version: {version}")
    header_end = 12 + header_len
    header = json.loads(raw[12:header_end].decode("utf-8"))
    raw_body = zlib.decompress(raw[header_end:])
    actual_sha = hashlib.sha256(raw_body).hexdigest()
    if actual_sha != header["body_sha256"]:
        raise ValueError("DCP1 body sha256 mismatch")

    n_roads = int(header["counts"]["roads"])
    n_buildings = int(header["counts"]["buildings"])
    off = 0

    r_ids, off = _unpack_int_col(raw_body, off, n_roads, "<q")
    r_hwy, off = _unpack_str_col(raw_body, off, n_roads)
    r_name, off = _unpack_str_col(raw_body, off, n_roads)
    r_lanes, off = _unpack_int_col(raw_body, off, n_roads, "<i")
    r_oneway, off = _unpack_int_col(raw_body, off, n_roads, "<i")
    r_maxspeed, off = _unpack_float_col(raw_body, off, n_roads)
    r_points, off = _unpack_geom_col(raw_body, off, n_roads)
    r_src, off = _unpack_str_col(raw_body, off, n_roads)

    roads = [
        {
            "id": r_ids[i],
            "highway": r_hwy[i],
            "name": r_name[i],
            "lanes": r_lanes[i],
            "oneway": r_oneway[i],
            "maxspeed": r_maxspeed[i],
            "points": r_points[i],
            "src": r_src[i],
        }
        for i in range(n_roads)
    ]

    b_ids, off = _unpack_int_col(raw_body, off, n_buildings, "<q")
    b_type, off = _unpack_str_col(raw_body, off, n_buildings)
    b_name, off = _unpack_str_col(raw_body, off, n_buildings)
    b_height, off = _unpack_float_col(raw_body, off, n_buildings)
    b_levels, off = _unpack_int_col(raw_body, off, n_buildings, "<i")
    b_footprint, off = _unpack_geom_col(raw_body, off, n_buildings)
    b_src, off = _unpack_str_col(raw_body, off, n_buildings)

    buildings = [
        {
            "id": b_ids[i],
            "building": b_type[i],
            "name": b_name[i],
            "height": b_height[i],
            "levels": b_levels[i],
            "footprint": b_footprint[i],
            "src": b_src[i],
        }
        for i in range(n_buildings)
    ]

    return {
        "header": header,
        "roads": roads,
        "buildings": buildings,
    }
