#!/usr/bin/env python3
"""SRTM .hgt DEM reader using Python stdlib (struct) only."""

from __future__ import annotations

import math
import struct
from pathlib import Path

NODATA = -32768
SRTM_SIZE = 1201


def tile_name(lat: float, lon: float) -> str:
    lat_i = math.floor(lat)
    lon_i = math.floor(lon)
    ns = "N" if lat_i >= 0 else "S"
    ew = "E" if lon_i >= 0 else "W"
    return f"{ns}{abs(lat_i):02d}{ew}{abs(lon_i):03d}.hgt"


class HgtTile:
    def __init__(self, path: str | Path, size: int = SRTM_SIZE) -> None:
        self.path = Path(path)
        raw = self.path.read_bytes()
        expected = size * size * 2
        if len(raw) != expected:
            raise ValueError(f"Expected {expected} bytes for {size}x{size} HGT, got {len(raw)}")
        self.size = size
        self.data = struct.unpack(f">{size * size}h", raw)

    def get_sample(self, row: int, col: int) -> int:
        row = max(0, min(self.size - 1, row))
        col = max(0, min(self.size - 1, col))
        return self.data[row * self.size + col]

    def elevation(self, lat_frac: float, lon_frac: float) -> float | None:
        """Bilinear interpolation in [0, 1] x [0, 1] within the tile."""
        n = self.size - 1
        r = (1.0 - max(0.0, min(1.0, lat_frac))) * n
        c = max(0.0, min(1.0, lon_frac)) * n

        r0 = int(math.floor(r))
        c0 = int(math.floor(c))
        r1 = min(n, r0 + 1)
        c1 = min(n, c0 + 1)

        dr = r - r0
        dc = c - c0

        v00 = self.get_sample(r0, c0)
        if dr == 0.0 and dc == 0.0:
            return None if v00 == NODATA else float(v00)
        v01 = self.get_sample(r0, c1)
        v10 = self.get_sample(r1, c0)
        v11 = self.get_sample(r1, c1)

        if NODATA in (v00, v01, v10, v11):
            valid = [v for v in (v00, v01, v10, v11) if v != NODATA]
            if not valid:
                return None
            return sum(valid) / len(valid)

        top = v00 * (1.0 - dc) + v01 * dc
        bot = v10 * (1.0 - dc) + v11 * dc
        return top * (1.0 - dr) + bot * dr


class DemReader:
    def __init__(self, srtm_dir: str | Path, size: int = SRTM_SIZE) -> None:
        self.srtm_dir = Path(srtm_dir)
        self.size = size
        self._cache: dict[str, HgtTile] = {}

    def _load_tile(self, name: str) -> HgtTile | None:
        if name not in self._cache:
            p = self.srtm_dir / name
            if not p.exists():
                return None
            self._cache[name] = HgtTile(p, size=self.size)
        return self._cache[name]

    def elevation(self, lon: float, lat: float) -> float | None:
        name = tile_name(lat, lon)
        tile = self._load_tile(name)
        if tile is None:
            return None
        lat_frac = lat - math.floor(lat)
        lon_frac = lon - math.floor(lon)
        return tile.elevation(lat_frac, lon_frac)
