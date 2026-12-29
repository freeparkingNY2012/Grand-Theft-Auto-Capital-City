#!/usr/bin/env python3
"""Generate a synthetic DEMR1 covering the pilot box (test fixture for 5.3.1).

The real pilot DEM is runner-produced (step 5.2.2) and not in the sandbox; this
writes a synthetic DEMR1 JSON with a believable DC-like elevation ramp so the
compile step can be exercised locally. Standard library only.
"""
import base64
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEST, EAST, SOUTH, NORTH = -77.0530, -76.9990, 38.8830, 38.9010
COLS, ROWS = 440, 220
NODATA = -9999.0

vals = []
for r in range(ROWS):
    for c in range(COLS):
        h = 60.0 * (r / (ROWS - 1)) + 3.0 * math.sin(2 * math.pi * c / COLS)
        if 100 < c < 130 and 80 < r < 110:
            h = NODATA
        vals.append(h)

body = struct.pack("<%df" % len(vals), *vals)
header = {
    "format": "DEMR1", "source": "usgs_dem", "source_file": "synthetic_pilot.tif",
    "source_sha256": "deadbeef", "source_bytes": 12345, "crs": "EPSG:4269",
    "unit": "m", "vertical_datum": "NAVD88", "sample_type": "float32",
    "byte_order": "little", "row_order": "south_to_north", "nodata": NODATA,
    "columns": COLS, "rows": ROWS,
    "bounds_wgs84": {"west": WEST, "east": EAST, "south": SOUTH, "north": NORTH},
    "box_wgs84": {"west": WEST, "east": EAST, "south": SOUTH, "north": NORTH},
    "post_lon_deg": (EAST - WEST) / COLS, "post_lat_deg": (NORTH - SOUTH) / ROWS,
    "post_m": 9.13, "valid_samples": COLS * ROWS - 900,
    "min_m": 0.0, "max_m": 60.0, "mean_m": 30.0,
    "samples_b64": base64.b64encode(body).decode("ascii"),
}
out = ROOT / "data/clean/pilot_dem.json"
out.write_text(json.dumps(header, sort_keys=True, separators=(",", ":")), encoding="utf-8")
print(f"wrote synthetic pilot DEMR1: {COLS} x {ROWS} = {COLS*ROWS} samples -> {out}")
