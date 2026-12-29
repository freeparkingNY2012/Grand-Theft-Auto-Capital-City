#!/usr/bin/env python3
"""Synthetic elevation relief for the D-016 test set (backlog 5.2.3).

Deterministic height (millimetres) as a pure function of EPSG:32618
millimetre coordinates: gentle swells plus a low basin dip in the
south-west of the pilot box (a Tidal-Basin stand-in). No RNG, no I/O:
the same (x_mm, y_mm) always gives the same height on every machine.

Labelled synthetic per D-016: real heights come from the dc_dem DEM
(tools/data/elevation.py without --synthetic), sampled on a runner.
"""

import math

# Basin centre in EPSG:32618 millimetres (south-west pilot box) and radius.
_BASIN_X = 323_200_000.0
_BASIN_Y = 4_306_000_000.0
_BASIN_R2 = 550_000.0**2


def height_mm(x_mm: int, y_mm: int) -> int:
    """Synthetic ground height in millimetres at UTM 18N millimetres."""
    x = float(x_mm)
    y = float(y_mm)
    h_m = 16.0
    h_m += 7.0 * math.sin(x / 700_000.0) * math.cos(y / 900_000.0)
    h_m += 3.0 * math.sin((x + y) / 350_000.0)
    h_m += 1.5 * math.cos((x - y) / 520_000.0)
    dx = x - _BASIN_X
    dy = y - _BASIN_Y
    h_m -= 9.0 * math.exp(-(dx * dx + dy * dy) / _BASIN_R2)
    if h_m < 0.5:
        h_m = 0.5
    return int(round(h_m * 1000.0))
