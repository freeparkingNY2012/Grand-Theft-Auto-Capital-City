#!/usr/bin/env python3
"""Describe a PNG in text: size, brightness, colour spread, and a coarse ASCII map.

Why this exists: the agent sandbox cannot download CI artifacts or release assets
(both redirect to a host the sandbox cannot reach), so a rendered PNG cannot be
opened there. This turns the same PNG into text that can be read anywhere, so a
render can be described from evidence instead of from hope.

Stdlib only. Supports 8-bit greyscale/RGB/RGBA, non-interlaced PNGs, which is what
Godot's Image.save_png writes.

Usage: python3 tools/png_stats.py <file.png> [--cols 78] [--rows 24]
"""
from __future__ import annotations

import argparse
import struct
import sys
import zlib

RAMP = " .:-=+*#%@"


def _read_chunks(data: bytes) -> tuple[int, int, int, bytes]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos = 8
    width = height = bit_depth = colour_type = 0
    interlace = 0
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        ctype = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, colour_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", body
            )
        elif ctype == b"IDAT":
            idat += body
        elif ctype == b"IEND":
            break
    if bit_depth != 8:
        raise ValueError(f"only 8-bit PNGs are supported, this one is {bit_depth}-bit")
    if interlace != 0:
        raise ValueError("interlaced PNGs are not supported")
    return width, height, colour_type, bytes(idat)


def _unfilter(raw: bytes, width: int, height: int, bpp: int) -> list[bytearray]:
    stride = width * bpp
    out: list[bytearray] = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos : pos + stride])
        pos += stride
        if ftype == 0:
            pass
        elif ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise ValueError(f"bad PNG filter type {ftype}")
        out.append(line)
        prev = line
    return out


def pixels(path: str) -> tuple[int, int, list[list[tuple[int, int, int]]]]:
    """Return (width, height, rows of RGB tuples)."""
    with open(path, "rb") as fh:
        data = fh.read()
    width, height, colour_type, idat = _read_chunks(data)
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(colour_type)
    if channels is None:
        raise ValueError(f"unsupported PNG colour type {colour_type}")
    lines = _unfilter(zlib.decompress(idat), width, height, channels)
    rows: list[list[tuple[int, int, int]]] = []
    for line in lines:
        row: list[tuple[int, int, int]] = []
        for x in range(width):
            px = line[x * channels : (x + 1) * channels]
            if channels in (1, 2):
                g = px[0]
                row.append((g, g, g))
            else:
                row.append((px[0], px[1], px[2]))
        rows.append(row)
    return width, height, rows


def describe(path: str, cols: int = 78, rows: int = 24) -> str:
    width, height, px = pixels(path)
    n = width * height
    lum_sum = 0
    colours: set[tuple[int, int, int]] = set()
    low = 255.0
    high = 0.0
    reds = greens = blues = 0
    for row in px:
        for r, g, b in row:
            lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
            lum_sum += lum
            low = min(low, lum)
            high = max(high, lum)
            reds += r
            greens += g
            blues += b
            if len(colours) < 4096:
                colours.add((r, g, b))
    avg = lum_sum / n
    lines = [
        f"file: {path}",
        f"size: {width}x{height} px",
        f"avg luminance: {avg:.1f} / 255  (min {low:.0f}, max {high:.0f})",
        f"avg colour: rgb({reds // n}, {greens // n}, {blues // n})",
        f"distinct colours (capped at 4096): {len(colours)}",
        "top-left is the first row; each character is one block of the picture,",
        f"from dark '{RAMP[0]}' to bright '{RAMP[-1]}':",
    ]
    step_x = max(1, width // cols)
    step_y = max(1, height // rows)
    for y in range(0, height - step_y + 1, step_y):
        line = []
        for x in range(0, width - step_x + 1, step_x):
            block = [
                px[yy][xx] for yy in range(y, min(y + step_y, height)) for xx in range(x, min(x + step_x, width))
            ]
            lum = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in block) / len(block)
            line.append(RAMP[min(len(RAMP) - 1, int(lum / 255.0 * len(RAMP)))])
        lines.append("".join(line))
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Describe a PNG in text.")
    ap.add_argument("png", nargs="+")
    ap.add_argument("--cols", type=int, default=78)
    ap.add_argument("--rows", type=int, default=24)
    args = ap.parse_args(argv)
    for path in args.png:
        print(describe(path, args.cols, args.rows))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
