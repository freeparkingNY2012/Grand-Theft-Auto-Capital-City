#!/usr/bin/env python3
"""Read a rendered PNG and print what is in it as numbers, plus a coarse map.

Why this exists: it is the objective half of "look at the picture". A session
without a GPU or a display cannot open a frame, so CI runs this on every render
and prints the result into the job summary (and it fails the build when a frame
is degenerate: uniform, black, or empty).

Usage:
  frame_stats.py <in.png> [--ascii-cols N] [--check]

  --check   exit 1 when the frame looks degenerate (one colour, or nearly black)

Only 8-bit non-interlaced grey/RGB/RGBA PNGs are supported; that is what Godot
writes through tools/shot.sh.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import png_thumb  # noqa: E402  (the PNG reader lives there, standard library only)


def lum(r, g, b):
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def band_mean(rows, bpp, y0, y1, w):
    """Mean RGB over rows y0..y1 (exclusive)."""
    tot = [0, 0, 0]
    n = 0
    for y in range(y0, min(y1, len(rows))):
        row = rows[y]
        for x in range(w):
            o = x * bpp
            r, g, b = row[o], row[o + 1] if bpp > 1 else row[o], row[o + 2] if bpp > 2 else row[o]
            tot[0] += r
            tot[1] += g
            tot[2] += b
            n += 1
    return tuple(round(v / max(1, n), 1) for v in tot)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    path = argv[1]
    cols = 48
    check = False
    rest = argv[2:]
    for i, a in enumerate(rest):
        if a == '--ascii-cols' and i + 1 < len(rest):
            cols = int(rest[i + 1])
        if a == '--check':
            check = True

    w, h, ctype, bpp, rows = png_thumb._read_png(path)
    size = os.path.getsize(path)

    lo, hi, total, n = 255.0, 0.0, 0.0, 0
    colours = set()
    for y in range(0, h, max(1, h // 180)):
        row = rows[y]
        for x in range(0, w, max(1, w // 240)):
            o = x * bpp
            b = row[o] if ctype in (0, 4) else row[o + 2]
            g = row[o] if ctype in (0, 4) else row[o + 1]
            r = row[o]
            v = lum(r, g, b)
            lo = min(lo, v)
            hi = max(hi, v)
            total += v
            n += 1
            colours.add((r >> 2, g >> 2, b >> 2))

    mean = total / max(1, n)
    top = band_mean(rows, bpp, 0, h // 6, w)
    mid = band_mean(rows, bpp, h * 5 // 12, h * 7 // 12, w)
    bottom = band_mean(rows, bpp, h * 5 // 6, h, w)

    print(f'frame {path}: {w}x{h}, {size} bytes, colour type {ctype}')
    print(f'  luminance mean {mean:.1f}, min {lo:.0f}, max {hi:.0f}')
    print(f'  distinct colours (6-bit quantised) {len(colours)}')
    print(f'  top sixth    mean rgb {top}')
    print(f'  middle sixth mean rgb {mid}')
    print(f'  bottom sixth mean rgb {bottom}')

    # Coarse luminance map: one character per cell, dark to bright.
    ramp = ' .:-=+*#%@'
    print(f'  {cols}x{round(cols * h / w)} luminance map:')
    ch = max(1, cols * w // w)
    cell_w = max(1, w // cols)
    cell_h = max(1, h // max(1, round(cols * h / w)))
    for cy in range(0, h, cell_h):
        line = []
        for cx in range(0, w, cell_w):
            acc = 0.0
            cnt = 0
            for y in range(cy, min(h, cy + cell_h)):
                row = rows[y]
                for x in range(cx, min(w, cx + cell_w)):
                    o = x * bpp
                    b = row[o] if ctype in (0, 4) else row[o + 2]
                    g = row[o] if ctype in (0, 4) else row[o + 1]
                    r = row[o]
                    acc += lum(r, g, b)
                    cnt += 1
            line.append(ramp[min(len(ramp) - 1, int(acc / max(1, cnt) / 256 * len(ramp)))])
        print('  ' + ''.join(line))

    degenerate = []
    if len(colours) < 3:
        degenerate.append(f'only {len(colours)} distinct colour(s)')
    if mean < 5.0:
        degenerate.append(f'mean luminance {mean:.1f} is nearly black')
    if hi - lo < 4:
        degenerate.append(f'luminance range {hi - lo:.0f} is flat')
    if degenerate:
        print('  DEGENERATE: ' + '; '.join(degenerate))
        if check:
            return 1
    else:
        print('  the frame has structure: not uniform, not black')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
