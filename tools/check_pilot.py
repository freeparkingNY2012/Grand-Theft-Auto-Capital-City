#!/usr/bin/env python3
"""Check that every must_contain landmark in config/pilot.yaml lies inside
the pilot box. Prints "pilot box OK" and exits 0 when all points are inside.

Uses PyYAML when installed. PyYAML is not part of the standard library and
is not installed system-wide in the sandbox (PEP 668), so the fallback
below writes the four bound numbers and the landmark coordinates from
config/pilot.yaml directly into this script, as step 1.1.3 allows.
"""

# Fallback values copied from config/pilot.yaml (step 1.1.2).
FALLBACK_BOUNDS = {"west": -77.0530, "east": -76.9990, "south": 38.8830, "north": 38.9010}
FALLBACK_POINTS = [
    {"name": "lincoln_memorial", "lon": -77.0502, "lat": 38.8893},
    {"name": "capitol", "lon": -77.0091, "lat": 38.8899},
    {"name": "white_house", "lon": -77.0365, "lat": 38.8977},
    {"name": "union_station", "lon": -77.0063, "lat": 38.8973},
]


def load_pilot(path="config/pilot.yaml"):
    try:
        import yaml  # type: ignore
    except ImportError:
        return FALLBACK_BOUNDS, FALLBACK_POINTS
    with open(path) as f:
        data = yaml.safe_load(f)
    return data["bounds_wgs84"], data["must_contain"]


def main():
    bounds, points = load_pilot()
    failures = []
    for p in points:
        if not (bounds["west"] <= p["lon"] <= bounds["east"]
                and bounds["south"] <= p["lat"] <= bounds["north"]):
            failures.append(p["name"])
    if failures:
        print("pilot box FAIL: outside:", ", ".join(failures))
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
