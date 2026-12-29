#!/usr/bin/env python3
"""SRTM .hgt DEM reader (step 5.2.3). Standard library only.

SRTMGL1 tiles are 1201x1201 big-endian int16 heights in metres, row 0 at
the tile's north edge, column 0 at its west edge; -32768 is nodata.
Tile file names look like N38W078.hgt (south-west corner 38N, 78W).

Elevation lookup is bilinear in lon/lat across tile edges (a point near a
border samples the neighbouring tile). Where a bilinear corner is nodata,
the nearest non-nodata corner wins; where all four are nodata the result
is None. Points outside every loaded tile return None.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

NODATA = -32768
SIZE = 1201
TILE_RE = re.compile(r"^([NS])(\d{2})([EW])(\d{3})\.hgt$")


def tile_sw(name: str):
    """(lat_south, lon_west) degrees for a tile file name, or None."""
    m = TILE_RE.match(Path(name).name)
    if not m:
        return None
    lat = int(m.group(2)) * (1 if m.group(1) == "N" else -1)
    lon = int(m.group(4)) * (-1 if m.group(3) == "W" else 1)
    return float(lat), float(lon)


class HgtTile:
    def __init__(self, path):
        self.path = Path(path)
        sw = tile_sw(self.path.name)
        if sw is None:
            raise ValueError(f"{self.path.name}: not an SRTM tile name (N38W078.hgt)")
        self.lat_s, self.lon_w = sw
        raw = self.path.read_bytes()
        expected = SIZE * SIZE * 2
        if len(raw) != expected:
            raise ValueError(f"{self.path.name}: {len(raw)} bytes, expected {expected}")
        self.heights = struct.unpack(f">{SIZE * SIZE}h", raw)

    def at(self, lon: float, lat: float):
        """Bilinear height inside this tile, or None outside/nodata."""
        fx = (lon - self.lon_w) * (SIZE - 1)
        fy = (self.lat_s + 1.0 - lat) * (SIZE - 1)
        if not (0.0 <= fx <= SIZE - 1 and 0.0 <= fy <= SIZE - 1):
            return None
        c0 = int(fx); r0 = int(fy)
        c1 = min(c0 + 1, SIZE - 1); r1 = min(r0 + 1, SIZE - 1)
        tx = fx - c0; ty = fy - r0
        corners = [
            (self.heights[r0 * SIZE + c0], (1 - tx) * (1 - ty)),
            (self.heights[r0 * SIZE + c1], tx * (1 - ty)),
            (self.heights[r1 * SIZE + c0], (1 - tx) * ty),
            (self.heights[r1 * SIZE + c1], tx * ty),
        ]
        valid = [(h, w) for h, w in corners if h != NODATA]
        if not valid:
            return None
        if len(valid) == len(corners):
            return sum(h * w for h, w in valid)
        return float(max(valid, key=lambda hw: hw[1])[0])


class Dem:
    """A set of loaded tiles with cross-tile bilinear lookup."""

    def __init__(self, tiles):
        self.tiles = tiles  # {(lat_s, lon_w): HgtTile}

    @classmethod
    def from_dir(cls, directory):
        tiles = {}
        for path in sorted(Path(directory).glob("*.hgt")):
            tile = HgtTile(path)
            tiles[(tile.lat_s, tile.lon_w)] = tile
        return cls(tiles)

    def elevation(self, lon: float, lat: float):
        # Direct tile first; then let a neighbour tile answer when the
        # point sits on its west/north edge shared with this tile.
        import math

        key = (float(math.floor(lat)), float(math.floor(lon)))
        candidates = [key, (key[0], key[1] - 1), (key[0], key[1] + 1),
                      (key[0] - 1, key[1]), (key[0] + 1, key[1])]
        for k in candidates:
            tile = self.tiles.get(k)
            if tile is not None:
                h = tile.at(lon, lat)
                if h is not None:
                    return h
        return None
