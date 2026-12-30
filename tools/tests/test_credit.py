"""D-057 step E (export credit): the OSM/ODbL credit is drawn in every picture,
written in the release body, and recorded in the pack manifest.

Pace, LS-E PR. Stdlib only.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "data"))

import credit  # noqa: E402
from raster import Canvas  # noqa: E402

REPORT = ROOT / "tools" / "data" / "make_report.py"


class GlyphTest(unittest.TestCase):
    def test_every_glyph_is_5_by_7(self):
        for ch, rows in credit._GLYPHS.items():
            self.assertEqual(len(rows), 7, ch)
            for row in rows:
                self.assertEqual(len(row), 5, (ch, row))

    def test_credit_text_has_no_missing_glyph(self):
        self.assertFalse(set(credit.CREDIT_TEXT) - set(credit._GLYPHS))


class DrawCreditTest(unittest.TestCase):
    def test_credit_is_drawn_bottom_left_on_both_backgrounds(self):
        for scale in (1, 2):
            for paper, ink in (((246, 246, 242), (40, 40, 40)),
                               ((26, 28, 32), (220, 220, 224))):
                canvas = Canvas(400, 200, paper, scale=scale)
                credit.draw_credit(canvas, ink=ink, paper=paper)
                text_w, text_h = credit.credit_size(scale)
                ink_pixels = []
                for y in range(canvas.height):
                    for x in range(canvas.width):
                        i = 3 * (y * canvas.width + x)
                        if tuple(canvas.pixels[i:i + 3]) == ink:
                            ink_pixels.append((x, y))
                self.assertGreater(len(ink_pixels), 100, (scale, paper))
                # all ink sits in the bottom-left corner
                self.assertTrue(all(x < text_w + 10 * scale for x, _ in ink_pixels))
                self.assertTrue(all(y >= canvas.height - text_h - 10 * scale
                                    for _, y in ink_pixels))

    def test_text_width_fits_the_smallest_picture(self):
        # pack preview is 900 px wide at scale 1 (before the 2x supersample)
        text_w, _ = credit.credit_size(2)
        self.assertLess(text_w, 900 * 2)


class ExportWiringTest(unittest.TestCase):
    def test_plot_and_preview_draw_the_credit(self):
        for rel in ("tools/data/plot_pilot.py", "tools/pack/preview.py"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("from credit import draw_credit", text, rel)
            self.assertIn("draw_credit(canvas", text, rel)

    def test_manifest_records_attribution(self):
        text = (ROOT / "tools" / "pack" / "compile.py").read_text(encoding="utf-8")
        self.assertIn('"attribution": {"text": CREDIT_TEXT, "url": CREDIT_URL}', text)

    def test_release_body_carries_the_credit(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            logs = base / "logs"
            logs.mkdir()
            (logs / "summary.txt").write_text("PASS pack_preview\n")
            (logs / "pack_preview.log").write_text("preview: 0 packs\n")
            args = [sys.executable, str(REPORT), "--logs", str(logs),
                    "--data", str(base / "clean"), "--sha", str(base / "sha256.txt"),
                    "--out", str(base / "body.md"), "--manifest", str(base / "absent.json")]
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            body = (base / "body.md").read_text(encoding="utf-8")
            self.assertIn(credit.CREDIT_TEXT, body)
            self.assertIn(credit.CREDIT_URL, body)


if __name__ == "__main__":
    unittest.main()
