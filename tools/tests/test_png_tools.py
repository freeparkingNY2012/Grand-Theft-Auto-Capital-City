"""Tests for tools/png_thumb.py and tools/frame_stats.py.

Run: python3 -m unittest discover -s tools/tests -t . -v
CI runs the same command, so the channel that lets a session see a render
cannot rot silently.
"""
import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import png_thumb  # noqa: E402
import frame_stats  # noqa: E402


def write_scene(path, w=1280, h=720):
    """A stand-in frame: blue sky on top, green ground below, a red block."""
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            if h // 2 <= y <= h - 30 and w // 2 <= x <= w // 2 + 200:
                row += bytes((220, 60, 60))
            elif y < h // 2 - 60:
                row += bytes((60, 110, 190))
            else:
                row += bytes((80, 90, 75))
        rows.append(row)
    png_thumb._write_png(path, w, h, 2, rows)


def write_flat(path, rgb, w=320, h=180):
    png_thumb._write_png(path, w, h, 2, [bytes(rgb) * w for _ in range(h)])


class PngThumbTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def path(self, name):
        return os.path.join(self.tmp, name)

    def test_shrinks_and_keeps_colours(self):
        src, dst = self.path('scene.png'), self.path('thumb.png')
        write_scene(src)
        w2, h2, size, data = png_thumb.shrink(src, dst, 320)
        self.assertEqual((w2, h2), (320, 180))
        self.assertGreater(size, 0)
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        w, h, ctype, bpp, rows = png_thumb._read_png(dst)
        self.assertEqual((w, h, ctype), (320, 180, 2))

        def px(x, y):
            o = x * bpp
            return tuple(rows[y][o:o + 3])

        sky, block, ground = px(160, 20), px(187, 150), px(40, 175)
        self.assertEqual(sky[2], 190, sky)          # sky keeps its blue
        self.assertEqual(block[0], 220, block)      # the block keeps its red
        self.assertEqual(ground, (80, 90, 75))      # ground unchanged

    def test_roundtrip_is_byte_stable(self):
        src = self.path('scene.png')
        write_scene(src, 200, 100)
        a = png_thumb.shrink(src, self.path('a.png'), 100)
        b = png_thumb.shrink(src, self.path('b.png'), 100)
        self.assertEqual(a[3], b[3], 'same input must give the same bytes')

    def test_rejects_a_file_that_is_not_a_png(self):
        p = self.path('nope.png')
        with open(p, 'wb') as fh:
            fh.write(b'not a png at all')
        with self.assertRaises(SystemExit):
            png_thumb._read_png(p)


class FrameStatsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def path(self, name):
        return os.path.join(self.tmp, name)

    def run_stats(self, path, check=True):
        argv = ['frame_stats.py', path] + (['--check'] if check else [])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = frame_stats.main(argv)
        return code, buf.getvalue()

    def test_a_real_frame_has_structure(self):
        p = self.path('scene.png')
        write_scene(p, 640, 360)
        code, out = self.run_stats(p)
        self.assertEqual(code, 0, out)
        self.assertIn('the frame has structure', out)
        self.assertIn('distinct colours', out)

    def test_black_frame_is_degenerate(self):
        p = self.path('black.png')
        write_flat(p, (0, 0, 0))
        code, out = self.run_stats(p)
        self.assertEqual(code, 1, out)
        self.assertIn('DEGENERATE', out)

    def test_flat_frame_is_degenerate(self):
        p = self.path('flat.png')
        write_flat(p, (10, 20, 30))
        code, out = self.run_stats(p)
        self.assertEqual(code, 1, out)
        self.assertIn('DEGENERATE', out)

    def test_without_check_a_degenerate_frame_does_not_fail(self):
        p = self.path('flat.png')
        write_flat(p, (10, 20, 30))
        code, out = self.run_stats(p, check=False)
        self.assertEqual(code, 0, out)
        self.assertIn('DEGENERATE', out)


if __name__ == '__main__':
    unittest.main()
