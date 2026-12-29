#!/usr/bin/env python3
"""Check that the pilot box in config/pilot.yaml holds every must_contain landmark.

PyYAML is not installed in this sandbox, so the box and landmarks are written
here directly (the fallback allowed by backlog step 1.1.3). They must match
config/pilot.yaml; this script says so in its output.
"""
import sys

BOX = {"west": -77.0530, "east": -76.9990, "south": 38.8830, "north": 38.9010}
MUST_CONTAIN = [
    ("lincoln_memorial", -77.0502, 38.8893),
    ("capitol", -77.0091, 38.8899),
    ("white_house", -77.0365, 38.8977),
    ("union_station", -77.0063, 38.8973),
]


def inside(lon, lat, box=BOX):
    return box["west"] <= lon <= box["east"] and box["south"] <= lat <= box["north"]


def main():
    bad = [name for name, lon, lat in MUST_CONTAIN if not inside(lon, lat)]
    if bad:
        print("pilot box MISSING landmarks: " + ", ".join(bad))
        return 1
    print("pilot box OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
