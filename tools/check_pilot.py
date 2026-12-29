#!/usr/bin/env python3
"""Check that every must_contain point in config/pilot.yaml is inside the box.

pyyaml is not installed in this environment, so the four box numbers are
written directly into this script (as the step allows); the must_contain
points are still read from config/pilot.yaml.
"""
import re
import sys

BOX = {
    "west": -77.0530,
    "east": -76.9990,
    "south": 38.8830,
    "north": 38.9010,
}

PILOT = "config/pilot.yaml"


def main():
    with open(PILOT) as fh:
        text = fh.read()

    points = re.findall(
        r"-\s*\{\s*name:\s*(\S+),\s*lon:\s*(-?[\d.]+),\s*lat:\s*(-?[\d.]+)\s*\}",
        text,
    )
    if not points:
        print("pilot box ERROR: no must_contain points found in", PILOT)
        return 1

    for name, lon, lat in points:
        lon, lat = float(lon), float(lat)
        if not (BOX["west"] <= lon <= BOX["east"]):
            print(f"pilot box ERROR: {name} lon {lon} outside [{BOX['west']}, {BOX['east']}]")
            return 1
        if not (BOX["south"] <= lat <= BOX["north"]):
            print(f"pilot box ERROR: {name} lat {lat} outside [{BOX['south']}, {BOX['north']}]")
            return 1

    print(f"pilot box OK ({len(points)} landmark(s) inside the box)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
