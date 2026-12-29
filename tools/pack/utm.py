"""WGS84 lon/lat -> UTM zone 18N (EPSG:32618) metres. Standard series (Snyder 1987).

Pure Python, no pyproj (not installed in the sandbox). Accurate to well under a
metre across the 75 km region box. Used by tools/pack/grid.py.
"""
import math

A = 6378137.0
F = 1 / 298.257223563
K0 = 0.9996
LON0_DEG = -75.0  # central meridian of zone 18


def lonlat_to_utm18n(lon: float, lat: float):
    e2 = F * (2 - F)
    ep2 = e2 / (1 - e2)
    phi = math.radians(lat)
    lam = math.radians(lon)
    lam0 = math.radians(LON0_DEG)
    n = A / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    a = (lam - lam0) * math.cos(phi)
    m = A * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    x = K0 * n * (a + (1 - t + c) * a ** 3 / 6
                  + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * a ** 5 / 120) + 500000.0
    y = K0 * (m + n * math.tan(phi) * (a * a / 2
                                       + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
                                       + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * a ** 6 / 720))
    return x, y
