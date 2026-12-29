#!/usr/bin/env python3
"""Check that every `must_contain` point in config/pilot.yaml is inside its box.

Reads config/pilot.yaml. Parses it with PyYAML when that module is installed;
otherwise falls back to a small stdlib parser for the exact shape of this file
(a `bounds_wgs84:` block of four numbers and a `must_contain:` list of
`{ name: ..., lon: ..., lat: ... }` maps). No third-party module is required,
so the check runs in CI and in a bare sandbox.

Exit 0 and print "pilot box OK" when every landmark is inside the box.
Exit 1 and print what is wrong otherwise.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "config" / "pilot.yaml"

BOUND_KEYS = ("west", "east", "south", "north")


def _strip_comment(line: str) -> str:
    out = []
    in_quote = False
    for ch in line:
        if ch == '"':
            in_quote = not in_quote
        if ch == "#" and not in_quote:
            break
        out.append(ch)
    return "".join(out).rstrip()


def parse_fallback(text: str):
    """Parse the small subset of YAML that config/pilot.yaml uses."""
    data = {"bounds_wgs84": {}, "must_contain": []}
    section = None
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if not line.strip():
            continue
        stripped = line.strip()
        if not line.startswith((" ", "\t", "-")):
            section = stripped.rstrip(":") if stripped.endswith(":") else None
            continue
        if section == "bounds_wgs84":
            m = re.match(r"^([a-z_]+):\s*(-?\d+(?:\.\d+)?)\s*$", stripped)
            if m:
                data["bounds_wgs84"][m.group(1)] = float(m.group(2))
        elif section == "must_contain" and stripped.startswith("-"):
            item = {}
            body = stripped.lstrip("- ").strip().strip("{}")
            for key, value in re.findall(r"([a-z_]+):\s*(\"[^\"]*\"|'[^']*'|[^,}]+)", body):
                value = value.strip().strip("\"'")
                item[key] = value
            if item:
                data["must_contain"].append(item)
    return data


def load_pilot(path: Path):
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError:
        return parse_fallback(text), "stdlib fallback parser"
    doc = yaml.safe_load(text)
    return doc, "PyYAML"


def main() -> int:
    if not PILOT.is_file():
        print(f"missing file: {PILOT}")
        return 1
    doc, parser = load_pilot(PILOT)
    if not isinstance(doc, dict):
        print("config/pilot.yaml did not parse into a mapping")
        return 1

    bounds = doc.get("bounds_wgs84") or {}
    missing = [k for k in BOUND_KEYS if k not in bounds]
    if missing:
        print(f"bounds_wgs84 is missing: {', '.join(missing)}")
        return 1
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    if not (west < east and south < north):
        print(f"bounds_wgs84 is not a box: west={west} east={east} south={south} north={north}")
        return 1

    points = doc.get("must_contain") or []
    if not points:
        print("must_contain is empty; the box is not checked against anything")
        return 1

    bad = []
    for point in points:
        name = point.get("name", "?")
        try:
            lon = float(point["lon"])
            lat = float(point["lat"])
        except (KeyError, TypeError, ValueError):
            bad.append(f"{name}: missing lon/lat")
            continue
        if not (west <= lon <= east and south <= lat <= north):
            bad.append(f"{name}: lon={lon} lat={lat} is outside the box")

    if bad:
        print("pilot box FAILS:")
        for line in bad:
            print("  " + line)
        return 1

    name = doc.get("name", "unnamed")
    print(
        f"{name}: {len(points)} landmarks inside "
        f"west={west} east={east} south={south} north={north} (parsed with {parser})"
    )
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
