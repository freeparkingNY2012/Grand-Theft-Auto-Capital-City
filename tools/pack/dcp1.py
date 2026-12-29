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
