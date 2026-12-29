#!/usr/bin/env python3
"""A tiny dependency-free raster canvas that writes PNG files.

Why not Pillow: the sandbox's system python3 has no image library and pip is
blocked by PEP 668, and the data workflow should not need an extra install just
to draw a map. zlib and struct are in the standard library, so this module works
anywhere `python3` runs, which is what the phase-1 checks assume.

Draw at `scale` times the final size, then call `downscaled_png()`: averaging
2x2 blocks is a cheap way to get edges that are not jagged.
"""

from __future__ import annotations

import struct
import zlib


class Canvas:
    def __init__(self, width: int, height: int, background=(255, 255, 255), scale: int = 1):
        if width <= 0 or height <= 0:
            raise ValueError("canvas needs a positive size")
        self.scale = max(1, int(scale))
        self.width = width * self.scale
        self.height = height * self.scale
        self.pixels = bytearray(background * (self.width * self.height))

    # --- pixels -----------------------------------------------------------
    def set(self, x: int, y: int, colour) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            i = 3 * (y * self.width + x)
            self.pixels[i] = colour[0]
            self.pixels[i + 1] = colour[1]
            self.pixels[i + 2] = colour[2]

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, colour) -> None:
        x0, x1 = sorted((max(0, x0), min(self.width, x1)))
        y0, y1 = sorted((max(0, y0), min(self.height, y1)))
        row = bytes(colour) * max(0, x1 - x0)
        for y in range(y0, y1):
            start = 3 * (y * self.width + x0)
            self.pixels[start:start + len(row)] = row

    # --- shapes -----------------------------------------------------------
    def line(self, x0: float, y0: float, x1: float, y1: float, colour, width: int = 1) -> None:
        """Integer Bresenham line, widened to `width` pixels."""
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = max(0, width // 2)
        while True:
            if width <= 1:
                self.set(x0, y0, colour)
            else:
                self.fill_rect(x0 - half, y0 - half, x0 - half + width, y0 - half + width, colour)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def polygon(self, points, colour) -> None:
        """Scanline-fill a polygon (even-odd rule). Points are (x, y) floats."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y_start = max(0, int(min(ys)))
        y_end = min(self.height - 1, int(max(ys)) + 1)
        edges = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
        for y in range(y_start, y_end + 1):
            centre = y + 0.5
            crossings = []
            for x0, y0, x1, y1 in edges:
                if (y0 <= centre < y1) or (y1 <= centre < y0):
                    t = (centre - y0) / (y1 - y0)
                    crossings.append(x0 + t * (x1 - x0))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                xa = int(round(crossings[i]))
                xb = int(round(crossings[i + 1]))
                if xb <= xa:
                    continue
                self.fill_rect(xa, y, xb, y + 1, colour)

    # --- output -----------------------------------------------------------
    def _downscale(self) -> tuple[int, int, bytearray]:
        scale = self.scale
        if scale == 1:
            return self.width, self.height, self.pixels
        out_w, out_h = self.width // scale, self.height // scale
        out = bytearray(out_w * out_h * 3)
        block = scale * scale
        src = self.pixels
        for y in range(out_h):
            for x in range(out_w):
                r = g = b = 0
                for dy in range(scale):
                    row = 3 * ((y * scale + dy) * self.width + x * scale)
                    for dx in range(scale):
                        i = row + 3 * dx
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                i = 3 * (y * out_w + x)
                out[i] = r // block
                out[i + 1] = g // block
                out[i + 2] = b // block
        return out_w, out_h, out

    def downscaled_png(self) -> bytes:
        width, height, pixels = self._downscale()
        raw = bytearray()
        stride = width * 3
        for y in range(height):
            raw.append(0)  # filter type 0 (none)
            raw += pixels[y * stride:(y + 1) * stride]

        def chunk(kind: bytes, data: bytes) -> bytes:
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit truecolour
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", header)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


def write_png(path, canvas: Canvas) -> None:
    data = canvas.downscaled_png()
    with open(path, "wb") as fh:
        fh.write(data)
