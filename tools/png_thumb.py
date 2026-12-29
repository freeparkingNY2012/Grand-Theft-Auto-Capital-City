#!/usr/bin/env python3
"""Shrink a PNG and print it as base64, using only the standard library.

Why this exists: a session with no GPU and no access to GitHub's log/artifact
hosts still has to be able to look at a rendered frame. The one channel such a
session has is `api.github.com`, and the one text field big enough to carry a
picture is a CI job summary (the check run's `output.summary`, ~64 KB). So CI
runs every preview frame through this script and pastes the base64 into the job
summary; the session fetches it with
`gh api /repos/<owner>/<repo>/commits/<sha>/check-runs` and decodes it back to a
PNG.

Usage:
  png_thumb.py <in.png> <out.png> [--width N] [--max-b64 N]

  --width     target width in pixels (default 320; height follows the aspect)
  --max-b64   shrink further (halving the width) until the base64 output is at
              most this many characters (default 20000)

Prints the base64 of the shrunk PNG to stdout, and a one-line report to stderr.
Supported input: 8-bit non-interlaced PNG, greyscale, RGB or RGBA.
"""
import sys
import zlib
import struct
import base64


def _read_png(path):
    with open(path, 'rb') as fh:
        data = fh.read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit(f'{path}: not a PNG')
    pos = 8
    idat = b''
    w = h = depth = ctype = interlace = None
    while pos < len(data):
        (length,) = struct.unpack('>I', data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b'IHDR':
            w, h, depth, ctype, _comp, _filt, interlace = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT':
            idat += body
        elif kind == b'IEND':
            break
    if w is None:
        raise SystemExit(f'{path}: no IHDR')
    if depth != 8 or interlace != 0 or ctype not in (0, 2, 4, 6):
        raise SystemExit(f'{path}: unsupported PNG (depth={depth} colour={ctype} interlace={interlace}); '
                         'only 8-bit non-interlaced grey/RGB/RGBA')
    bpp = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows = []
    prev = bytearray(stride)
    i = 0
    for _y in range(h):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 0:
            pass
        elif f == 1:  # Sub
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 0xFF
        elif f == 2:  # Up
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif f == 3:  # Average
            for x in range(stride):
                left = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif f == 4:  # Paeth
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 0xFF
        else:
            raise SystemExit(f'{path}: bad filter type {f} on row {_y}')
        rows.append(line)
        prev = line
    return w, h, ctype, bpp, rows


def _write_png(path, w, h, ctype, rows):
    raw = b''.join(b'\x00' + bytes(r) for r in rows)

    def chunk(kind, body):
        return (struct.pack('>I', len(body)) + kind + body
                + struct.pack('>I', zlib.crc32(kind + body) & 0xFFFFFFFF))

    out = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as fh:
        fh.write(out)
    return out


def shrink(src, dst, width):
    w, h, ctype, bpp, rows = _read_png(src)
    tw = max(1, min(width, w))
    th = max(1, round(h * tw / w))
    out_rows = []
    for ty in range(th):
        sy = min(h - 1, ty * h // th)
        srcrow = rows[sy]
        row = bytearray()
        for tx in range(tw):
            sx = min(w - 1, tx * w // tw)
            row += srcrow[sx * bpp:(sx + 1) * bpp]
        out_rows.append(row)
    data = _write_png(dst, tw, th, ctype, out_rows)
    return tw, th, len(data), data


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    src, dst = argv[1], argv[2]
    width = 320
    max_b64 = 20000
    rest = argv[3:]
    for i, a in enumerate(rest):
        if a == '--width' and i + 1 < len(rest):
            width = int(rest[i + 1])
        if a == '--max-b64' and i + 1 < len(rest):
            max_b64 = int(rest[i + 1])
    w2, h2, size, data = shrink(src, dst, width)
    while len(base64.b64encode(data)) > max_b64 and w2 > 8:
        w2, h2, size, data = shrink(dst, dst, max(8, w2 // 2))
    b64 = base64.b64encode(data).decode('ascii')
    print(b64)
    print(f'thumb {src} -> {dst} {w2}x{h2} {size} bytes, base64 {len(b64)} chars', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv)
