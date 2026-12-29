"""WGS84 <-> UTM zone 18N (EPSG:32618), standard-library only.

Transverse Mercator series (Snyder, "Map Projections: A Working Manual", 1987),
accurate to well under a millimetre within a few km of the central meridian.
Used by tools/pack/grid.py. Region of record: docs/DECISIONS.md D-003.
"""
import math

A = 6378137.0
F = 1.0 / 298.257223563
K0 = 0.9996
LON0 = math.radians(-75.0)  # central meridian of UTM zone 18
FE = 500000.0
E2 = F * (2 - F)
EP2 = E2 / (1 - E2)


def _m(phi: float) -> float:
    return A * ((1 - E2 / 4 - 3 * E2**2 / 64 - 5 * E2**3 / 256) * phi
                - (3 * E2 / 8 + 3 * E2**2 / 32 + 45 * E2**3 / 1024) * math.sin(2 * phi)
                + (15 * E2**2 / 256 + 45 * E2**3 / 1024) * math.sin(4 * phi)
                - (35 * E2**3 / 3072) * math.sin(6 * phi))


def to_utm(lon: float, lat: float) -> tuple[float, float]:
    """Degrees (lon, lat) -> metres (easting, northing) in UTM 18N."""
    phi = math.radians(lat)
    lam = math.radians(lon) - LON0
    n = A / math.sqrt(1 - E2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = EP2 * math.cos(phi) ** 2
    a = math.cos(phi) * lam
    x = FE + K0 * n * (a + (1 - t + c) * a**3 / 6
                       + (5 - 18 * t + t**2 + 72 * c - 58 * EP2) * a**5 / 120)
    y = K0 * (_m(phi) + n * math.tan(phi) * (a**2 / 2
              + (5 - t + 9 * c + 4 * c**2) * a**4 / 24
              + (61 - 58 * t + t**2 + 600 * c - 330 * EP2) * a**6 / 720))
    return x, y


def to_lonlat(x: float, y: float) -> tuple[float, float]:
    """Metres (easting, northing) in UTM 18N -> degrees (lon, lat)."""
    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))
    mu = (y / K0) / (A * (1 - E2 / 4 - 3 * E2**2 / 64 - 5 * E2**3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
            + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
            + (151 * e1**3 / 96) * math.sin(6 * mu)
            + (1097 * e1**4 / 512) * math.sin(8 * mu))
    n1 = A / math.sqrt(1 - E2 * math.sin(phi1) ** 2)
    t1 = math.tan(phi1) ** 2
    c1 = EP2 * math.cos(phi1) ** 2
    r1 = A * (1 - E2) / (1 - E2 * math.sin(phi1) ** 2) ** 1.5
    d = (x - FE) / (n1 * K0)
    phi = phi1 - (n1 * math.tan(phi1) / r1) * (
        d**2 / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * EP2) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * EP2 - 3 * c1**2) * d**6 / 720)
    lam = LON0 + (d - (1 + 2 * t1 + c1) * d**3 / 6
                  + (5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * EP2 + 24 * t1**2) * d**5 / 120
                  ) / math.cos(phi1)
    return math.degrees(lam), math.degrees(phi)
