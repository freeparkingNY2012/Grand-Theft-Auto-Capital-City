#!/usr/bin/env python3
"""Clip the DEM GeoTIFF to the pilot box (step 5.2.2).

The `usgs_dem` source in config/sources.yaml is a GeoTIFF (deflate pixel
sections in a tiled layout). The Python standard library has no GeoTIFF
decoder, so this runner-side clip needs `rasterio` (a pip install in
.github/workflows/data-pilot.yml, the same way osmium is installed for the OSM
step). The dependency is confined to this file; what it writes is plain JSON
plus base64 little-endian float32 metres, which `tools/terrain/dem.py`
(step 5.2.3) reads with the standard library only. Decision D-044 records why.

Usage:
    python3 tools/terrain/extract_dem.py \
        --input data/raw/USGS_13_n39w078.tif \
        --out data/clean/pilot_dem.json \
        --box config/pilot.yaml

The window is snapped out to whole source pixels so the resample in 5.2.3 has
the true pixel edges. Rows are stored south to north, the same order as DTM1.
Prints the source sha256, the window, the sample count and the height range.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from check_pilot import load_pilot  # noqa: E402  (tools/ layout, like tools/data/extract_pilot.py)

DEFAULT_INPUT = ROOT / "data/raw/USGS_13_n39w078.tif"
DEFAULT_OUT = ROOT / "data/clean/pilot_dem.json"
DEFAULT_BOX = ROOT / "config/pilot.yaml"

FORMAT = "DEMR1"
SOURCE = "usgs_dem"
NODATA_M = -9999.0
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON_AT_EQUATOR = 111320.0


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def window_for_box(bounds: dict, transform, width: int, height: int):
    """Snap the box out to whole source pixels.

    bounds: {"west", "east", "south", "north"} in degrees (EPSG:4269/4326).
    transform: the six affine numbers (a, b, c, d, e, f) with
    x = a*col + b*row + c and y = d*col + e*row + f. Only a north-up raster
    (b == 0, d == 0, a > 0, e < 0) is accepted; the USGS 3DEP tiles are.

    Returns (col_off, row_off, columns, rows, snapped bounds dict), all ints
    clamped to the raster. Raises ValueError when the box misses the raster.
    """
    a, b, c, d, e, f = (float(v) for v in transform)
    if b != 0.0 or d != 0.0 or a <= 0.0 or e >= 0.0:
        raise ValueError(f"only a north-up raster is supported, got transform {transform}")
    west, east = float(bounds["west"]), float(bounds["east"])
    south, north = float(bounds["south"]), float(bounds["north"])
    # The epsilon keeps an edge that sits exactly on a pixel boundary from
    # snapping out by one pixel through floating-point rounding.
    eps = 1e-9
    col_off = max(0, math.floor((west - c) / a + eps))
    col_end = min(int(width), math.ceil((east - c) / a - eps))
    row_off = max(0, math.floor((f - north) / (-e) + eps))
    row_end = min(int(height), math.ceil((f - south) / (-e) - eps))
    columns = col_end - col_off
    rows = row_end - row_off
    if columns <= 0 or rows <= 0:
        raise ValueError(
            f"the box {bounds} does not overlap the raster "
            f"(cols {col_off}..{col_end} of {width}, rows {row_off}..{row_end} of {height})"
        )
    snapped = {
        "west": c + a * col_off,
        "east": c + a * col_end,
        "south": f + e * row_end,
        "north": f + e * row_off,
    }
    return col_off, row_off, columns, rows, snapped


def post_spacing_m(post_lon_deg: float, post_lat_deg: float, lat_mid: float) -> float:
    """Mean real post spacing in metres at the box's mid latitude."""
    east_west = post_lon_deg * M_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat_mid))
    north_south = post_lat_deg * M_PER_DEG_LAT
    return (east_west + north_south) / 2.0


def summarise(values):
    """(count, min, max, mean) over the samples that are real heights.

    `values` is any iterable of floats; NODATA_M and non-finite values are
    skipped. Returns (0, None, None, None) when nothing is valid.
    """
    count = 0
    total = 0.0
    low = None
    high = None
    for value in values:
        value = float(value)
        if value == NODATA_M or not math.isfinite(value):
            continue
        count += 1
        total += value
        low = value if low is None else min(low, value)
        high = value if high is None else max(high, value)
    if count == 0:
        return 0, None, None, None
    return count, round(low, 2), round(high, 2), round(total / count, 2)


def extract(input_path: Path, box: dict, out_path: Path, source_sha256: str | None = None) -> dict:
    """Clip the GeoTIFF to the box and write the DEMR1 JSON. Returns the header dict."""
    try:
        import numpy  # noqa: PLC0415 - only present where rasterio is
        import rasterio  # noqa: PLC0415
        from rasterio.windows import Window  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - the runner installs rasterio
        raise SystemExit(
            "extract_dem needs rasterio and numpy (a GeoTIFF decoder the standard library "
            f"does not have; decision D-044), install failed: {exc}"
        )

    bounds = {k: float(box[k]) for k in ("west", "east", "south", "north")}
    with rasterio.open(input_path) as src:
        transform = tuple(src.transform)[:6]
        col_off, row_off, columns, rows, snapped = window_for_box(
            bounds, transform, src.width, src.height)
        data = src.read(1, window=Window(col_off, row_off, columns, rows))
        source_nodata = src.nodata
        crs = str(src.crs) if src.crs else "EPSG:4269"

    # Normalise to little-endian float32 metres with NODATA_M where invalid,
    # north-up rows flipped to south-to-north (the DTM1 order).
    array = numpy.asarray(data, dtype=numpy.float32)[::-1]
    if source_nodata is not None:
        array = numpy.where(array == numpy.float32(source_nodata), numpy.float32(NODATA_M), array)
    array = numpy.where(numpy.isfinite(array), array, numpy.float32(NODATA_M)).astype("<f4")
    body = array.tobytes()

    valid, low, high, mean = summarise(array.ravel())
    a, _b, _c, _d, e, _f = transform
    lat_mid = (bounds["south"] + bounds["north"]) / 2.0
    header = {
        "format": FORMAT,
        "source": SOURCE,
        "source_file": str(input_path.relative_to(ROOT)) if input_path.is_relative_to(ROOT) else str(input_path),
        "source_sha256": source_sha256 or sha256_of(input_path),
        "source_bytes": input_path.stat().st_size,
        "crs": crs,
        "unit": "m",
        "vertical_datum": "NAVD88",
        "sample_type": "float32",
        "byte_order": "little",
        "row_order": "south_to_north",
        "nodata": NODATA_M,
        "columns": columns,
        "rows": rows,
        "bounds_wgs84": snapped,
        "box_wgs84": bounds,
        "post_lon_deg": a,
        "post_lat_deg": -e,
        "post_m": round(post_spacing_m(a, -e, lat_mid), 3),
        "valid_samples": valid,
        "min_m": low,
        "max_m": high,
        "mean_m": mean,
        "samples_b64": base64.b64encode(body).decode("ascii"),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    return header


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(DEFAULT_INPUT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--box", default=str(DEFAULT_BOX))
    ap.add_argument("--sha256", default=None, help="source digest, when the caller already hashed the file")
    args = ap.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"extract_dem: no DEM at {input_path}", file=sys.stderr)
        return 2
    box, _parser = load_pilot(args.box)
    bounds = box.get("bounds_wgs84")
    if not bounds:
        print(f"extract_dem: no bounds_wgs84 in {args.box}", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    header = extract(input_path, bounds, out_path, args.sha256)
    samples = int(header["columns"]) * int(header["rows"])
    print(
        "dem: clipped %dx%d = %d samples (%d valid) at post_m=%s from %s"
        % (header["columns"], header["rows"], samples, header["valid_samples"],
           header["post_m"], header["source_file"])
    )
    print(
        "dem: heights min_m=%s max_m=%s mean_m=%s (nodata %s skipped)"
        % (header["min_m"], header["max_m"], header["mean_m"], header["nodata"])
    )
    print(
        "dem: source_sha256=%s source_bytes=%d"
        % (header["source_sha256"], header["source_bytes"])
    )
    print(
        "dem: wrote %s (%d bytes, %s)"
        % (out_path, out_path.stat().st_size, header["format"])
    )
    print("dem: samples=%d sha256=%s" % (samples, header["source_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
