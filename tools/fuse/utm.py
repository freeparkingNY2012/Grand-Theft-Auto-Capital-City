#!/usr/bin/env python3
"""WGS84 lon/lat to UTM 18N (EPSG:32618) and back, standard library only.

D-003 fixes the data CRS at EPSG:32618. pyproj is not installed in the sandbox
and PEP 668 blocks a plain `pip install --user`, so the projection is written
here with the transverse Mercator series from Snyder, "Map Projections: A
Working Manual" (USGS PP 1395), equations 8-9 and 8-10, on the WGS84 ellipsoid
with k0 = 0.9996 and the central meridian at -75 degrees.

Accuracy of that series is a few millimetres inside a UTM zone, which is far
tighter than the 1 km packs need. `tools/tests/test_utm.py` checks the
invariants: the central meridian maps to easting exactly 500 000, the equator
maps to northing 0, a round trip returns the input to better than 1e-9 degrees,
and a 1 km step agrees with the haversine distance to better than 0.1%.
"""

from __future__ import annotations

import math

# WGS84
A = 6378137.0
F = 1.0 / 298.257223563
K0 = 0.9996
LON0 = math.radians(-75.0)  # UTM zone 18
FALSE_EASTING = 500000.0
FALSE_NORTHING = 0.0

E2 = 2 * F - F * F
EP2 = E2 / (1 - E2)

# Meridional arc coefficients (Snyder 3-21)
_E4 = E2 * E2
_E6 = _E4 * E2
_M0 = A * (1 - E2 / 4 - 3 * _E4 / 64 - 5 * _E6 / 256)
_M2 = A * (3 * E2 / 8 + 3 * _E4 / 32 + 45 * _E6 / 1024)
_M4 = A * (15 * _E4 / 256 + 45 * _E6 / 1024)
_M6 = A * (35 * _E6 / 3072)


def _meridional_arc(phi: float) -> float:
    return _M0 * phi - _M2 * math.sin(2 * phi) + _M4 * math.sin(4 * phi) - _M6 * math.sin(6 * phi)


def to_utm18n(lon: float, lat: float) -> tuple[float, float]:
    """Return (easting, northing) in metres for a WGS84 lon/lat in degrees."""
    phi = math.radians(lat)
    lam = math.radians(lon)
    sin_phi, cos_phi = math.sin(phi), math.cos(phi)
    tan_phi = math.tan(phi)

    n = A / math.sqrt(1 - E2 * sin_phi * sin_phi)
    t = tan_phi * tan_phi
    c = EP2 * cos_phi * cos_phi
    a = cos_phi * (lam - LON0)

    easting = FALSE_EASTING + K0 * n * (
        a
        + (1 - t + c) * a ** 3 / 6
        + (5 - 18 * t + t * t + 72 * c - 58 * EP2) * a ** 5 / 120
    )
    northing = FALSE_NORTHING + K0 * (
        _meridional_arc(phi)
        + n * tan_phi * (
            a ** 2 / 2
            + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
            + (61 - 58 * t + t * t + 600 * c - 330 * EP2) * a ** 6 / 720
        )
    )
    return easting, northing


def to_wgs84(easting: float, northing: float) -> tuple[float, float]:
    """Inverse of to_utm18n: return (lon, lat) in degrees."""
    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))
    # northing carries the grid scale factor, so remove it before the arc series
    mu = (northing - FALSE_NORTHING) / (K0 * A * (1 - E2 / 4 - 3 * _E4 / 64 - 5 * _E6 / 256))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
        + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
        + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
        + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    )

    sin_phi1, cos_phi1, tan_phi1 = math.sin(phi1), math.cos(phi1), math.tan(phi1)
    c1 = EP2 * cos_phi1 * cos_phi1
    t1 = tan_phi1 * tan_phi1
    n1 = A / math.sqrt(1 - E2 * sin_phi1 * sin_phi1)
    r1 = A * (1 - E2) / (1 - E2 * sin_phi1 * sin_phi1) ** 1.5
    d = (easting - FALSE_EASTING) / (n1 * K0)

    lat = phi1 - (n1 * tan_phi1 / r1) * (
        d ** 2 / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * EP2) * d ** 4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * EP2 - 3 * c1 * c1) * d ** 6 / 720
    )
    lon = LON0 + (
        d
        - (1 + 2 * t1 + c1) * d ** 3 / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * EP2 + 24 * t1 * t1) * d ** 5 / 120
    ) / cos_phi1
    return math.degrees(lon), math.degrees(lat)


def to_utm18n_mm(lon: float, lat: float) -> tuple[int, int]:
    """Metres to millimetres, rounded, for the DCP1 coordinate columns."""
    easting, northing = to_utm18n(lon, lat)
    return int(round(easting * 1000)), int(round(northing * 1000))


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Great-circle distance in metres; used to sanity-check the projection."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))
