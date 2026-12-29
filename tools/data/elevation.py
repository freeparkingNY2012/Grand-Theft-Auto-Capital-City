#!/usr/bin/env python3
"""Sample elevation onto the pilot packs (backlog 5.2.3).

Modes:
  --synthetic   heights from tools/synthetic/elevation_grid.py (D-016).
                Runs offline, stdlib only; this is the checked path.
  (default)     heights from the usgs_dem GeoTIFF (config/sources.yaml,
                data/raw/USGS_13_n39w078.tif; override with --dem).
                The TIFF reader below is a minimal pinned reader
                (single-band float, strips or tiles, compression none/LZW/
                deflate, predictor 1/2/3). LZW and predictor 3 are
                verified against libtiff-compatible fixtures
                (tifffile/imagecodecs-produced files pinned in
                tools/tests/test_elevation.py). The real tile uses
                LZW (compression 5) — found by data-pilot run
                52609544613 (data-report-48) — but the first successful
                read of the real tile is TILED (no strip offsets; found by data-pilot
                run for 5.2.2, data-report-99). The first successful
                read of a real tile happened on data-pilot run#122
                (data-report-122, tile n39w078: extract_dem PASS,
                112710 samples clipped) — the reader is verified
                against the real tile. A wild height range still
                fails loudly instead of writing garbage.

Grid: one sample every 128 m (the tile size in docs/ARCHITECTURE.md)
over each pack's bounds, edge samples included at east/north. Pack
bounds come from config/pack_grid.csv (lon/lat) converted to EPSG:32618
millimetres. Output per pack: data/fused/elevation/<pack_id>.json
(git-ignored): {"pack_id", "bounds_mm": [west, south, east, north],
"spacing_m": 128, "nx", "ny", "heights_mm": rows south->north}.

Run: python3 tools/data/elevation.py --synthetic
"""

import argparse
import csv
import json
import math
import struct
import sys
import zlib
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "synthetic"))

SPACING_MM = 128_000

# --- EPSG:32618 transverse Mercator (standard series, metres) ---

_A = 6378137.0
_F = 1.0 / 298.257223563
_K0 = 0.9996
_LON0 = math.radians(-75.0)
_E2 = _F * (2.0 - _F)
_EP2 = _E2 / (1.0 - _E2)


def lonlat_to_mm(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    """Forward transverse Mercator: (lon, lat) degrees -> UTM 18N millimetres."""
    phi = math.radians(lat_deg)
    lam = math.radians(lon_deg)
    sinp = math.sin(phi)
    cosp = math.cos(phi)
    tanp = math.tan(phi)
    n = _A / math.sqrt(1.0 - _E2 * sinp * sinp)
    t = tanp * tanp
    c = _EP2 * cosp * cosp
    a = (lam - _LON0) * cosp
    m = _A * (
        (1 - _E2 / 4 - 3 * _E2**2 / 64 - 5 * _E2**3 / 256) * phi
        - (3 * _E2 / 8 + 3 * _E2**2 / 32 + 45 * _E2**3 / 1024) * math.sin(2 * phi)
        + (15 * _E2**2 / 256 + 45 * _E2**3 / 1024) * math.sin(4 * phi)
        - (35 * _E2**3 / 3072) * math.sin(6 * phi)
    )
    x = _K0 * n * (a + (1 - t + c) * a**3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * _EP2) * a**5 / 120) + 500_000.0
    y = _K0 * (m + n * tanp * (a * a / 2 + (5 - t + 9 * c + 4 * c * c) * a**4 / 24 + (61 - 58 * t + t * t + 600 * c - 330 * _EP2) * a**6 / 720))
    return x * 1000.0, y * 1000.0  # metres -> millimetres


def mm_to_lonlat(x_mm: float, y_mm: float) -> tuple[float, float]:
    """Inverse transverse Mercator: UTM 18N millimetres -> (lon, lat) degrees."""
    x = x_mm / 1000.0 - 500_000.0
    m = (y_mm / 1000.0) / _K0
    mu = m / (_A * (1 - _E2 / 4 - 3 * _E2**2 / 64 - 5 * _E2**3 / 256))
    e1 = (1 - math.sqrt(1 - _E2)) / (1 + math.sqrt(1 - _E2))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
        + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
        + (151 * e1**3 / 96) * math.sin(6 * mu)
        + (1097 * e1**4 / 512) * math.sin(8 * mu)
    )
    sin1 = math.sin(phi1)
    cos1 = math.cos(phi1)
    tan1 = math.tan(phi1)
    n1 = _A / math.sqrt(1 - _E2 * sin1 * sin1)
    r1 = _A * (1 - _E2) / (1 - _E2 * sin1 * sin1) ** 1.5
    t1 = tan1 * tan1
    c1 = _EP2 * cos1 * cos1
    d = x / (n1 * _K0)
    phi = phi1 - (n1 * tan1 / r1) * (
        d * d / 2
        - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * _EP2) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * _EP2 - 3 * c1 * c1) * d**6 / 720
    )
    lam = _LON0 + (
        d
        - (1 + 2 * t1 + c1) * d**3 / 6
        + (5 - 2 * c1 + 28 * t1 - 8 * c1 * c1 + 8 * _EP2 + 24 * t1 * t1) * d**5 / 120
    ) / cos1
    return math.degrees(lam), math.degrees(phi)


# --- Minimal float GeoTIFF reader (single band, north-up) ---

_TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 12: 8}
_TYPE_FMT = {3: "H", 4: "I", 12: "d"}


class DemGrid:
    """A north-up single-band DEM with its georeferencing."""

    def __init__(self, width, height, rows, tie_x, tie_y, scale_x, scale_y, nodata=None):
        self.width = width
        self.height = height
        self.rows = rows  # list of array('f'/'d'), row 0 northernmost
        self.tie_x = tie_x  # lon of raster (0,0) corner
        self.tie_y = tie_y  # lat of raster (0,0) corner
        self.scale_x = scale_x  # degrees per pixel, positive
        self.scale_y = scale_y  # degrees per pixel, positive (lat decreases per row)
        self.nodata = nodata

    def _valid(self, v: float) -> bool:
        if v != v:  # NaN
            return False
        return self.nodata is None or v != self.nodata

    def sample(self, lon_deg: float, lat_deg: float) -> float:
        """Bilinear sample at (lon, lat); nodata corners fall back to the
        nearest valid corner. Raises ValueError outside the grid."""
        cf = (lon_deg - self.tie_x) / self.scale_x - 0.5
        rf = (self.tie_y - lat_deg) / self.scale_y - 0.5
        if cf < -0.5 or rf < -0.5 or cf > self.width - 0.5 or rf > self.height - 0.5:
            raise ValueError(f"point ({lon_deg}, {lat_deg}) outside DEM")
        c0 = max(0, min(int(math.floor(cf)), self.width - 1))
        r0 = max(0, min(int(math.floor(rf)), self.height - 1))
        c1 = min(c0 + 1, self.width - 1)
        r1 = min(r0 + 1, self.height - 1)
        fr = rf - r0
        fc = cf - c0
        corners = [
            ((1 - fr) * (1 - fc), float(self.rows[r0][c0])),
            ((1 - fr) * fc, float(self.rows[r0][c1])),
            (fr * (1 - fc), float(self.rows[r1][c0])),
            (fr * fc, float(self.rows[r1][c1])),
        ]
        if all(self._valid(v) for _, v in corners):
            total = sum(w for w, _ in corners)
            if total <= 0:
                return corners[0][1]
            return sum(w * v for w, v in corners) / total
        valid = [(w, v) for w, v in corners if self._valid(v)]
        if not valid:
            raise ValueError(f"no valid DEM value at ({lon_deg}, {lat_deg})")
        valid.sort(key=lambda wv: -wv[0])
        return valid[0][1]


def _undo_predictor3(row: bytes, bps_bytes: int, width: int) -> bytes:
    """Undo TIFF predictor 3 (TN3) for one row.

    The row is stored as byte planes (most-significant byte of every
    sample first), the planes concatenated, and the whole concatenated
    stream delta-coded with stride 1. Returns big-endian sample bytes.
    Verified against libtiff-compatible fixtures (tifffile/imagecodecs).
    """
    acc = 0
    dec = bytearray(len(row))
    for i, b in enumerate(row):
        acc = (acc + b) & 0xFF
        dec[i] = acc
    out = bytearray(len(row))
    for c in range(width):
        base = c * bps_bytes
        for b in range(bps_bytes):
            out[base + b] = dec[b * width + c]
    return bytes(out)


def _undo_predictor2(row: bytes, en: str, typecode: str) -> bytes:
    """Undo TIFF predictor 2: cumulative sum on the sample bit patterns
    (uint32/uint64 view of the floats), in file byte order."""
    fmt = "I" if typecode == "f" else "Q"
    mask = (1 << (32 if fmt == "I" else 64)) - 1
    vals = list(struct.unpack(en + fmt * (len(row) // struct.calcsize(fmt)), row))
    for i in range(1, len(vals)):
        vals[i] = (vals[i] + vals[i - 1]) & mask
    return struct.pack(en + fmt * len(vals), *vals)


def _lzw_decode(data: bytes) -> bytes:
    """Decode one TIFF LZW (compression 5) strip.

    MSB-first codes; ClearCode 256, EOI 257; the code length grows
    early (when the next free entry reaches (1 << bits) - 1, the TIFF
    convention); the table holds at most 4096 entries until the next
    clear code. Verified against libtiff-compatible fixtures.
    """
    out = bytearray()
    table = [bytes((i,)) for i in range(256)] + [b"", b""]
    nbits = 9
    next_code = 258
    prev = None
    acc = 0
    acc_bits = 0
    pos = 0
    end = len(data)
    while True:
        while acc_bits < nbits:
            if pos >= end:
                return bytes(out)
            acc = (acc << 8) | data[pos]
            pos += 1
            acc_bits += 8
        acc_bits -= nbits
        code = (acc >> acc_bits) & ((1 << nbits) - 1)
        acc &= (1 << acc_bits) - 1
        if code == 257:  # EOI
            break
        if code == 256:  # ClearCode
            table = [bytes((i,)) for i in range(256)] + [b"", b""]
            nbits = 9
            next_code = 258
            prev = None
            continue
        if prev is None:
            entry = table[code]
            out += entry
            prev = entry
            continue
        elif code < next_code:
            entry = table[code]
        elif code == next_code:
            entry = prev + prev[:1]
        else:
            raise ValueError(f"LZW: bad code {code} (table has {next_code} entries)")
        out += entry
        if next_code < 4096:
            table.append(prev + entry[:1])
            next_code += 1
            if nbits < 12 and next_code == (1 << nbits) - 1:
                nbits += 1
        prev = entry
    return bytes(out)


def _decompress(raw: bytes, compression: int) -> bytes:
    if compression == 5:
        return _lzw_decode(raw)
    if compression == 8:
        return zlib.decompress(raw)
    if compression == 32946:
        return zlib.decompress(raw, -15)
    return raw


def _row_to_array(chunk: bytes, predictor: int, en: str, typecode: str,
                  bps_bytes: int, width: int):
    """One stored row -> array('f'/'d') of `width` samples."""
    if predictor == 3:
        chunk = _undo_predictor3(chunk, bps_bytes, width)
        vals = array(typecode)
        vals.frombytes(chunk)
        if struct.pack("=f", 1.0) != struct.pack(">f", 1.0):
            vals.byteswap()
    elif predictor == 2:
        chunk = _undo_predictor2(chunk, en, typecode)
        vals = array(typecode)
        vals.frombytes(chunk)
        if struct.pack("=f", 1.0) != struct.pack(en + "f", 1.0):
            vals.byteswap()
    else:
        vals = array(typecode)
        vals.frombytes(chunk)
        if struct.pack("=f", 1.0) != struct.pack(en + "f", 1.0):
            vals.byteswap()
    return vals


def read_tiff_float(path) -> DemGrid:
    """Read a single-band float GeoTIFF (north-up, scale+tiepoint).

    Supports compression 1/8/32946, predictor 1/3, 32/64-bit IEEE float.
    Anything else raises ValueError naming the tag values."""
    data = Path(path).read_bytes()
    if data[:2] == b"II":
        en = "<"
    elif data[:2] == b"MM":
        en = ">"
    else:
        raise ValueError(f"{path}: not a TIFF (bad byte-order mark)")
    magic, ifd_off = struct.unpack_from(en + "HI", data, 2)
    if magic != 42:
        raise ValueError(f"{path}: not a TIFF (magic {magic})")
    (count,) = struct.unpack_from(en + "H", data, ifd_off)
    tags = {}
    for i in range(count):
        tag, typ, num = struct.unpack_from(en + "HHI", data, ifd_off + 2 + 12 * i)
        raw4 = data[ifd_off + 2 + 12 * i + 8 : ifd_off + 2 + 12 * i + 12]
        size = _TYPE_SIZES[typ] * num
        blob = raw4[:size] if size <= 4 else data[struct.unpack(en + "I", raw4)[0] :][:size]
        if typ == 2:
            tags[tag] = blob.decode("ascii", "replace")
        elif typ in _TYPE_FMT:
            tags[tag] = struct.unpack(en + _TYPE_FMT[typ] * num, blob)
        else:
            tags[tag] = blob

    def need(tag):
        if tag not in tags:
            raise ValueError(f"{path}: TIFF missing required tag {tag}")
        return tags[tag]

    width = int(need(256)[0])
    height = int(need(257)[0])
    bits = need(258)
    if len(set(bits)) != 1 or bits[0] not in (32, 64):
        raise ValueError(f"{path}: unsupported BitsPerSample {bits} (want single-band 32/64)")
    fmt = need(339)[0] if 339 in tags else 1
    if fmt != 3:
        raise ValueError(f"{path}: unsupported SampleFormat {fmt} (want 3 = IEEE float)")
    compression = int(need(259)[0])
    if compression not in (1, 5, 8, 32946):
        raise ValueError(f"{path}: unsupported Compression {compression} (want 1, 5, 8 or 32946)")
    spp = int(need(277)[0])
    if spp != 1:
        raise ValueError(f"{path}: unsupported SamplesPerPixel {spp} (want 1)")
    if int(tags.get(284, (1,))[0]) != 1:
        raise ValueError(f"{path}: unsupported PlanarConfiguration (want 1 = chunky)")
    predictor = int(tags.get(317, (1,))[0])
    if predictor not in (1, 2, 3):
        raise ValueError(f"{path}: unsupported Predictor {predictor} (want 1, 2 or 3)")
    if 34264 in tags:
        raise ValueError(f"{path}: ModelTransformationTag present (rotated DEM not supported)")
    scale = need(33550)
    tie = need(33922)
    if len(scale) < 2 or len(tie) < 6:
        raise ValueError(f"{path}: bad pixel scale / tiepoint")
    scale_x, scale_y = float(scale[0]), float(scale[1])
    tie_x, tie_y = float(tie[3]), float(tie[4])

    nodata = None
    if 42113 in tags:
        try:
            nodata = float(str(tags[42113]).strip("\x00").strip())
        except ValueError:
            nodata = None

    bps_bytes = bits[0] // 8
    typecode = "f" if bits[0] == 32 else "d"
    if 324 in tags:  # tiled layout (the real usgs_dem tile; data-report-99)
        tile_w = int(need(322)[0])
        tile_h = int(need(323)[0])
        offsets = need(324)
        counts = need(325)
        across = (width + tile_w - 1) // tile_w
        down = (height + tile_h - 1) // tile_h
        if len(offsets) != across * down or len(counts) != across * down:
            raise ValueError(
                f"{path}: tile grid {across}x{down} wants {across * down} tiles, "
                f"tags carry {len(offsets)} offsets / {len(counts)} byte counts"
            )
        rows = [array(typecode, bytes(width * bps_bytes)) for _ in range(height)]
        tile_info = {"layout": "tiled", "tile_w": tile_w, "tile_h": tile_h, "tiles": len(offsets)}
        for ty in range(down):
            for tx in range(across):
                idx = ty * across + tx
                raw = _decompress(data[offsets[idx] : offsets[idx] + counts[idx]], compression)
                row_bytes = tile_w * bps_bytes
                if len(raw) < tile_h * row_bytes:
                    raise ValueError(f"{path}: tile {idx} truncated ({len(raw)} bytes decoded)")
                for tr in range(tile_h):
                    gr = ty * tile_h + tr
                    if gr >= height:
                        break
                    chunk = raw[tr * row_bytes : (tr + 1) * row_bytes]
                    vals = _row_to_array(chunk, predictor, en, typecode, bps_bytes, tile_w)
                    c0 = tx * tile_w
                    rows[gr][c0 : c0 + tile_w] = vals[: min(tile_w, width - c0)]
    else:  # stripped layout
        rows_per_strip = int(tags.get(278, (height,))[0]) or height
        offsets = need(273)
        counts = need(279)
        if len(counts) != len(offsets):
            raise ValueError(f"{path}: {len(offsets)} strip offsets but {len(counts)} byte counts")
        rows = []
        for s, (off, cnt) in enumerate(zip(offsets, counts)):
            raw = _decompress(data[off : off + cnt], compression)
            nrows = min(rows_per_strip, height - len(rows))
            row_bytes = width * bps_bytes
            if len(raw) < nrows * row_bytes:
                raise ValueError(
                    f"{path}: strip {s} truncated ({len(raw)} bytes, want {nrows * row_bytes})"
                )
            for r in range(nrows):
                chunk = raw[r * row_bytes : (r + 1) * row_bytes]
                rows.append(_row_to_array(chunk, predictor, en, typecode, bps_bytes, width))
        tile_info = {"layout": "strips", "rows_per_strip": rows_per_strip, "strips": len(offsets)}
    if len(rows) != height:
        raise ValueError(f"{path}: decoded {len(rows)} rows, TIFF says {height}")
    grid = DemGrid(width, height, rows, tie_x, tie_y, scale_x, scale_y, nodata)
    grid.tiff_info = {
        "compression": compression,
        "predictor": predictor,
        "bits": bits[0],
        **tile_info,
    }
    return grid


# --- Pack grids ---


def pack_bounds_mm(grid_csv: Path):
    """(pack_id, [west, south, east, north] mm) per row of the pack grid."""
    out = []
    with open(grid_csv, newline="") as f:
        for row in csv.DictReader(f):
            corners = [
                lonlat_to_mm(float(row["west"]), float(row["south"])),
                lonlat_to_mm(float(row["east"]), float(row["south"])),
                lonlat_to_mm(float(row["west"]), float(row["north"])),
                lonlat_to_mm(float(row["east"]), float(row["north"])),
            ]
            xs = [c[0] for c in corners]
            ys = [c[1] for c in corners]
            bounds = [int(round(min(xs))), int(round(min(ys))), int(round(max(xs))), int(round(max(ys)))]
            out.append((row["pack_id"], bounds))
    return out


def _axis(lo: int, hi: int) -> list[int]:
    xs = list(range(lo, hi + 1, SPACING_MM))
    if xs[-1] != hi:
        xs.append(hi)
    return xs


def grid_axes(bounds_mm):
    """Sample coordinates (xs, ys) for a pack's elevation grid."""
    west, south, east, north = bounds_mm
    return _axis(west, east), _axis(south, north)


def build_pack_grid(bounds_mm, height_at) -> dict:
    """heights_mm rows south->north for one pack; height_at(x_mm, y_mm)->mm."""
    west, south, east, north = bounds_mm
    xs, ys = grid_axes(bounds_mm)
    rows = [[int(height_at(x, y)) for x in xs] for y in ys]
    return {
        "bounds_mm": [west, south, east, north],
        "spacing_m": SPACING_MM // 1000,
        "nx": len(xs),
        "ny": len(ys),
        "heights_mm": rows,
    }


def elevation_records(doc):
    """One pack's elevation JSON -> (DCP1 elevation records, header grid).

    Records are row-major from the south-west corner (osm_id = sample
    index); src_elev is PROC for the synthetic grid, DEM for real data.
    """
    source = doc.get("source")
    if source == "synthetic":
        src = "PROC"
    elif source == "dem":
        src = "DEM"
    else:
        raise ValueError(
            f"elevation grid {doc.get('pack_id')}: unknown source {source!r} "
            "(want 'synthetic' or 'dem'; regenerate with tools/data/elevation.py)"
        )
    xs, ys = grid_axes(doc["bounds_mm"])
    if len(xs) != doc["nx"] or len(ys) != doc["ny"]:
        raise ValueError(
            f"elevation grid {doc.get('pack_id')}: bounds_mm {doc['bounds_mm']} do not "
            f"match nx/ny {doc['nx']}x{doc['ny']} (regenerate with tools/data/elevation.py)"
        )
    records = []
    index = 0
    for r, y in enumerate(ys):
        for c, x in enumerate(xs):
            records.append({
                "osm_id": index,
                "xy": [(x, y)],
                "elev_mm": int(doc["heights_mm"][r][c]),
                "src_elev": src,
            })
            index += 1
    header_grid = {"spacing_mm": SPACING_MM, "nx": doc["nx"], "ny": doc["ny"]}
    return records, header_grid


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--synthetic", action="store_true", help="D-016 synthetic relief (offline)")
    ap.add_argument("--dem", default="data/raw/USGS_13_n39w078.tif", help="DEM GeoTIFF path (real mode)")
    ap.add_argument("--grid", default="config/pack_grid.csv")
    ap.add_argument("--out", default="data/fused/elevation")
    args = ap.parse_args()

    packs = pack_bounds_mm(Path(args.grid))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    if args.synthetic:
        import elevation_grid

        height_at = elevation_grid.height_mm
        source = "synthetic (D-016)"
    else:
        dem_path = Path(args.dem)
        if not dem_path.is_file():
            ap.error(
                f"DEM not found at {dem_path}: real-mode sampling needs the usgs_dem file "
                "downloaded by .github/workflows/data-pilot.yml (backlog 5.2.2); "
                "use --synthetic for the offline D-016 path"
            )
        dem = read_tiff_float(dem_path)
        info = getattr(dem, "tiff_info", {})
        if info:
            layout = info.get("layout", "?")
            if layout == "tiled":
                layout_txt = f"tiled {info.get('tile_w')}x{info.get('tile_h')} tiles={info.get('tiles')}"
            else:
                layout_txt = f"strips={info.get('strips')} rows_per_strip={info.get('rows_per_strip')}"
            print(
                f"elevation: TIFF compression={info['compression']} predictor={info['predictor']} "
                f"bits={info['bits']} {layout_txt}"
            )

        def height_at(x_mm, y_mm):
            lon, lat = mm_to_lonlat(x_mm, y_mm)
            return int(round(dem.sample(lon, lat) * 1000.0))

        source = f"real DEM {dem_path.name}"

    stat_min = None
    stat_max = None
    stat_sum = 0
    stat_count = 0
    for pack_id, bounds in packs:
        grid = build_pack_grid(bounds, height_at)
        grid["source"] = "synthetic" if args.synthetic else "dem"
        if not args.synthetic:
            flat = [h for row in grid["heights_mm"] for h in row]
            if min(flat) < -500_000 or max(flat) > 9_000_000:
                raise ValueError(
                    f"{pack_id}: heights {min(flat)}..{max(flat)} mm outside plausible "
                    "range; refusing to write (reader mismatch against the real tile?)"
                )
        flat_all = [h for row in grid["heights_mm"] for h in row]
        stat_sum += sum(flat_all)
        stat_count += len(flat_all)
        stat_min = min(flat_all) if stat_min is None else min(stat_min, min(flat_all))
        stat_max = max(flat_all) if stat_max is None else max(stat_max, max(flat_all))
        grid["pack_id"] = pack_id
        text = json.dumps(grid, sort_keys=True, indent=2) + "\n"
        (outdir / f"{pack_id}.json").write_text(text)
        total += grid["nx"] * grid["ny"]
    print(f"elevation: {len(packs)} packs, {total} samples ({source})")
    if stat_count:
        print(
            f"elevation: sample range min {stat_min / 1000:.2f} m max {stat_max / 1000:.2f} m "
            f"mean {stat_sum / stat_count / 1000:.2f} m"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
