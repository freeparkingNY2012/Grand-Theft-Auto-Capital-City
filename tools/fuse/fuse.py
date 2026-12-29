"""Fusion core (steps 3.2.2 and 3.3.1): fill a building's height and levels from its tags, or procedurally.

Rules are in config/fusion.yaml. Tags: OSM = taken from OpenStreetMap; PROC = filled by the
procedural fallback. A record's `src` is OSM when every field came from OSM, else PROC.

Deterministic: the procedural height is seeded from sha256(pack_id + building id), never
from Python's hash(), which changes between processes.
"""

from __future__ import annotations

import hashlib
import random

LEVEL_CM = 320  # 3.2 m per level, as in config/fusion.yaml
DEFAULT_LEVELS = 2


def _seed(pack_id: str, building_id: str) -> int:
    digest = hashlib.sha256(f"{pack_id}|{building_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _to_int(value) -> int | None:
    try:
        return int(float(str(value).strip().split()[0]))
    except (TypeError, ValueError, IndexError):
        return None


def fuse_building(raw_tags: dict, pack_id: str, building_id: str) -> dict:
    """Return the fused fields for one building, each with its own source tag.

    raw_tags: OSM tags as strings, e.g. {"height": "12", "building:levels": "3", "name": "X"}.
    """
    field_src: dict[str, str] = {}

    height = _to_int(raw_tags.get("height"))  # OSM height is in metres
    levels = _to_int(raw_tags.get("building:levels"))

    if height is not None and height > 0:
        height_cm = height * 100
        field_src["height_cm"] = "OSM"
    elif levels is not None and levels > 0:
        height_cm = levels * LEVEL_CM
        field_src["height_cm"] = "OSM"
    else:
        height_cm = None  # decided below, after levels

    if levels is not None and levels > 0:
        field_src["levels"] = "OSM"
        levels_out = levels
    elif height_cm is not None:
        levels_out = max(1, round(height_cm / LEVEL_CM))
        field_src["levels"] = "PROC"
    else:
        levels_out = DEFAULT_LEVELS
        field_src["levels"] = "PROC"

    if height_cm is None:
        rng = random.Random(_seed(pack_id, building_id))
        # seeded height from the levels, with a little variation, bounded to 600-4000 cm
        height_cm = min(4000, max(600, levels_out * LEVEL_CM + rng.randint(-160, 160)))
        field_src["height_cm"] = "PROC"

    name = raw_tags.get("name", "") or ""
    field_src["name"] = "OSM"  # a missing name is not filled; it stays ""

    record_src = "PROC" if "PROC" in field_src.values() else "OSM"
    return {
        "id": building_id,
        "name": name,
        "height_cm": int(height_cm),
        "levels": int(levels_out),
        "src": record_src,
        "field_src": field_src,
    }
