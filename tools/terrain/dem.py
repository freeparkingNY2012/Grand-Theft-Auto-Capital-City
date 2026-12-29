#!/usr/bin/env python3
"""Read the clipped elevation DEM and resample it onto DTM1 tile posts (5.2.3).

The DEM source in config/sources.yaml (`usgs_dem`) is a GeoTIFF in
EPSG:4269 lon/lat degrees, heights in metres. This module reads that
GeoTIFF with the standard library only — a deliberately small TIFF subset:

- little- or big-endian, one IFD, one sample per pixel, chunky planar;
- uncompressed (Compression tag 1) strip or tile images;
- 16/32-bit unsigned int, signed int, or float32 samples;
- georeferencing from ModelPixelScaleTag (33550) + ModelTiepointTag
  (33922), GDAL_NODATA (42113) when present.

A compressed (e.g. Deflate/LZW) GeoTIFF is refused with a clear error: the
standard library has no LZW decoder, and step 5.2.2's runner extractor must
then emit either an uncompressed TIFF or a plain grid. That refusal is the
recorded decoder gap for this step; nothing is guessed.

Sample-centre convention: pixel (col, row) has its sample at
west_corner + (col + 0.5) * pixel_width (east) and
north_corner - (row + 0.5) * pixel_height (lat), where the corners come
from the tiepoint. Bilinear interpolation renormalises over the valid
(non-nodata) corners; a point whose four corners are all nodata, or that
falls outside the sample-centre extent, returns None.

DTM1 output follows docs/tech/TERRAIN.md: samples[row][col], row 0 south,
decimetres int16, nodata -32768.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "terrain"))
sys.path.insert(0, str(ROOT / "tools" / "fuse"))

import dtm  # noqa: E402
import utm  # noqa: E402

NODATA_DM = -32768

_TYPE_SIZES = {1: 1, 2: 1, 3: 2, 6: 1, 7: 1, 8: 2, 9: 4, 11: 4, 12: 8, 4: 4, 5: 8}
_TYPE_FORMATS = {1: "B", 3: "H", 4: "I", 6: "b", 8: "h", 9: "i", 11: "f", 12: "d"}


class DemError(ValueError):
    """The DEM file is outside the supported subset or unreadable."""


class DemGrid:
    """A lon/lat elevation grid read from a GeoTIFF."""

    def __init__(self, width, height, values, west_corner, north_corner,
                 pixel_width, pixel_height, nodata):
        self.width = width
        self.height = height
        self.values = values  # rows north->south, each a list of floats/None-free numbers
        self.west_corner = west_corner
        self.north_corner = north_corner
        self.pixel_width = pixel_width
        self.pixel_height = pixel_height
        self.nodata = nodata  # float or None

    def _valid(self, value) -> bool:
        return self.nodata is None or value != self.nodata

    def elevation_at(self, lon: float, lat: float):
        """Bilinear elevation in metres at lon/lat, or None (nodata/outside)."""
        gx = (lon - self.west_corner) / self.pixel_width - 0.5
        gy = (self.north_corner - lat) / self.pixel_height - 0.5
        if gx < 0.0 or gy < 0.0 or gx > self.width - 1 or gy > self.height - 1:
            return None
        x0 = int(gx)
        y0 = int(gy)
        x1 = min(x0 + 1, self.width - 1)
        y1 = min(y0 + 1, self.height - 1)
        fx = gx - x0
        fy = gy - y0
        total = 0.0
        weight_sum = 0.0
        for (xx, yy, w) in (
            (x0, y0, (1.0 - fx) * (1.0 - fy)),
            (x1, y0, fx * (1.0 - fy)),
            (x0, y1, (1.0 - fx) * fy),
            (x1, y1, fx * fy),
        ):
            if w == 0.0:
                continue
            value = float(self.values[yy][xx])
            if not self._valid(value):
                continue
            total += value * w
            weight_sum += w
        if weight_sum == 0.0:
            return None
        return total / weight_sum


def _decode_ifd(raw: bytes, offset: int, endian: str) -> dict:
    if offset + 2 > len(raw):
        raise DemError("TIFF IFD offset runs past the file")
    (count,) = struct.unpack_from(endian + "H", raw, offset)
    tags = {}
    pos = offset + 2
    for _ in range(count):
        if pos + 12 > len(raw):
            raise DemError("TIFF IFD entry runs past the file")
        tag, typ, num = struct.unpack_from(endian + "HHI", raw, pos)
        raw_value = raw[pos + 8:pos + 12]
        size = _TYPE_SIZES.get(typ, 1) * num
        if size <= 4:
            blob = raw_value[:size]
        else:
            (value_offset,) = struct.unpack_from(endian + "I", raw, pos + 8)
            if value_offset + size > len(raw):
                raise DemError(f"TIFF tag {tag} value runs past the file")
            blob = raw[value_offset:value_offset + size]
        if typ == 2:  # ASCII
            tags[tag] = blob.decode("ascii", "replace").rstrip("\x00")
        elif typ in _TYPE_FORMATS:
            fmt = endian + str(num) + _TYPE_FORMATS[typ]
            values = struct.unpack(fmt, blob)
            tags[tag] = values[0] if num == 1 else list(values)
        else:
            tags[tag] = blob
        pos += 12
    return tags


def _sample_format(tags: dict, endian: str) -> str:
    bits = tags.get(258, 16)
    sample_format = tags.get(339, 1)
    bits_list = bits if isinstance(bits, list) else [bits]
    if len(set(bits_list)) != 1:
        raise DemError(f"mixed BitsPerSample {bits_list} not supported")
    fmt_map = {
        (16, 1): "H", (16, 2): "h",
        (32, 1): "I", (32, 2): "i", (32, 3): "f",
        (64, 3): "d",
    }
    key = (bits_list[0], sample_format if not isinstance(sample_format, list) else sample_format[0])
    if key not in fmt_map:
        raise DemError(f"sample type bits={key[0]} format={key[1]} not supported (stdlib subset)")
    return endian + fmt_map[key]


def read_geotiff(path) -> DemGrid:
    """Read an uncompressed single-band GeoTIFF into a DemGrid (lon/lat)."""
    raw = Path(path).read_bytes()
    if len(raw) < 8 or raw[:2] not in (b"II", b"MM"):
        raise DemError(f"{path}: not a TIFF file (bad byte order)")
    endian = "<" if raw[:2] == b"II" else ">"
    magic, ifd_offset = struct.unpack_from(endian + "HI", raw, 2)
    if magic != 42:
        raise DemError(f"{path}: not a classic TIFF (magic {magic}); BigTIFF is not supported")
    tags = _decode_ifd(raw, ifd_offset, endian)

    width = int(tags.get(256, 0))
    height = int(tags.get(257, 0))
    if width <= 0 or height <= 0:
        raise DemError(f"{path}: missing image dimensions")
    compression = int(tags.get(259, 1))
    if compression != 1:
        raise DemError(
            f"{path}: Compression tag {compression} is not supported by the stdlib "
            "reader; step 5.2.2 must emit an uncompressed TIFF or a plain grid"
        )
    if int(tags.get(277, 1)) != 1:
        raise DemError(f"{path}: SamplesPerPixel {tags.get(277)} != 1 not supported")
    if int(tags.get(284, 1)) != 1:
        raise DemError(f"{path}: PlanarConfig {tags.get(284)} != 1 (chunky) not supported")
    fmt = _sample_format(tags, endian)
    sample_size = struct.calcsize(fmt)

    values = [[0.0] * width for _ in range(height)]

    def put_block(block, out, first_row, first_col, block_w, block_h):
        flat = struct.unpack(endian + str(len(block) // sample_size) + fmt[1:], block)
        idx = 0
        for r in range(block_h):
            for c in range(block_w):
                rr, cc = first_row + r, first_col + c
                if 0 <= rr < height and 0 <= cc < width:
                    out[rr][cc] = flat[idx]
                idx += 1

    if 322 in tags and 323 in tags:  # tiled
        tile_w = int(tags[322])
        tile_h = int(tags[323])
        offsets = tags.get(324, [])
        counts = tags.get(325, [])
        offsets = offsets if isinstance(offsets, list) else [offsets]
        counts = counts if isinstance(counts, list) else [counts]
        tiles_across = (width + tile_w - 1) // tile_w
        for i, (off, cnt) in enumerate(zip(offsets, counts)):
            block = raw[int(off):int(off) + int(cnt)]
            put_block(block, values, (i // tiles_across) * tile_h,
                      (i % tiles_across) * tile_w, tile_w, tile_h)
    else:  # strips
        rows_per_strip = int(tags.get(278, height))
        offsets = tags.get(273, [])
        counts = tags.get(279, [])
        offsets = offsets if isinstance(offsets, list) else [offsets]
        counts = counts if isinstance(counts, list) else [counts]
        row = 0
        for off, cnt in zip(offsets, counts):
            block = raw[int(off):int(off) + int(cnt)]
            nrows = min(rows_per_strip, height - row)
            put_block(block, values, row, 0, width, nrows)
            row += nrows

    scale = tags.get(33550)
    tie = tags.get(33922)
    if scale is None or tie is None:
        raise DemError(f"{path}: GeoTIFF georeferencing tags (33550/33922) missing")
    scale = scale if isinstance(scale, list) else [scale]
    tie = tie if isinstance(tie, list) else [tie]
    if len(scale) < 2 or len(tie) < 6:
        raise DemError(f"{path}: malformed georeferencing tags")
    pixel_width = float(scale[0])
    pixel_height = float(scale[1])
    tie_i, tie_j, tie_x, tie_y = float(tie[0]), float(tie[1]), float(tie[3]), float(tie[4])
    west_corner = tie_x - tie_i * pixel_width
    north_corner = tie_y + tie_j * pixel_height

    nodata = None
    if 42113 in tags:
        try:
            nodata = float(str(tags[42113]).strip())
        except ValueError:
            nodata = None
    return DemGrid(width, height, values, west_corner, north_corner,
                   pixel_width, pixel_height, nodata)


def dem_to_tile_samples(grid: DemGrid, bounds_wgs84: dict, columns: int = 33, rows: int = 33):
    """Resample a DemGrid onto DTM1 posts over bounds_wgs84, decimetres.

    Returns samples[row][col], row 0 south, col 0 west; nodata posts are
    -32768, heights are clamped so a real sample never uses the nodata code.
    """
    west = float(bounds_wgs84["west"])
    east = float(bounds_wgs84["east"])
    south = float(bounds_wgs84["south"])
    north = float(bounds_wgs84["north"])
    samples = []
    for r in range(rows):
        lat = south if rows == 1 else south + (north - south) * r / (rows - 1)
        row = []
        for c in range(columns):
            lon = west if columns == 1 else west + (east - west) * c / (columns - 1)
            elev = grid.elevation_at(lon, lat)
            if elev is None:
                row.append(NODATA_DM)
            else:
                dm = int(round(elev * 10.0))
                dm = max(-32767, min(32767, dm))
                row.append(dm)
        samples.append(row)
    return samples


def write_dtm_tile_obj(grid, out_path, tile_id, bounds_wgs84, post_m,
                       columns: int = 33, rows: int = 33, source: str = "usgs_dem"):
    """Resample an already-read DemGrid into one DTM1 tile file.

    bounds_mm is the enclosing EPSG:32618 rectangle of the cell corners (the
    compile.py rule); callers pass post_m from the tile grid. Returns
    (header, samples_dm).
    """
    samples = dem_to_tile_samples(grid, bounds_wgs84, columns, rows)
    corners = [utm.to_utm18n_mm(lon, lat)
               for lon in (float(bounds_wgs84["west"]), float(bounds_wgs84["east"]))
               for lat in (float(bounds_wgs84["south"]), float(bounds_wgs84["north"]))]
    bounds_mm = {
        "west": min(c[0] for c in corners),
        "east": max(c[0] for c in corners),
        "south": min(c[1] for c in corners),
        "north": max(c[1] for c in corners),
    }
    header = dtm.write_tile(out_path, tile_id, samples, bounds_wgs84, bounds_mm,
                            post_m, source)
    return header, samples


def write_dtm_tile(tif_path, out_path, tile_id, bounds_wgs84, post_m,
                   columns: int = 33, rows: int = 33, source: str = "usgs_dem") -> dict:
    """Read a DEM GeoTIFF, resample one DTM1 tile over bounds_wgs84, write it.

    Returns the DTM1 header written.
    """
    grid = read_geotiff(tif_path)
    header, _samples = write_dtm_tile_obj(grid, out_path, tile_id, bounds_wgs84,
                                          post_m, columns, rows, source)
    return header


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tif")
    ap.add_argument("--tile-id", default="T_0_0")
    ap.add_argument("--west", type=float, required=True)
    ap.add_argument("--south", type=float, required=True)
    ap.add_argument("--east", type=float, required=True)
    ap.add_argument("--north", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--post-m", type=float, default=16.0)
    args = ap.parse_args(argv)
    bounds = {"west": args.west, "south": args.south, "east": args.east, "north": args.north}
    header = write_dtm_tile(args.tif, args.out, args.tile_id, bounds, args.post_m)
    print(f"dem: wrote {args.out} tile {header['tile_id']} "
          f"{header['columns']}x{header['rows']} post_m={header['post_m']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
