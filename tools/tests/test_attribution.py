"""D-057 step E: the OSM credit is set in code and wired into both scenes."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


class AttributionTest(unittest.TestCase):
    def test_credit_text_and_wiring(self):
        src = (ROOT / "game/world/streaming/attribution.gd").read_text(encoding="utf-8")
        self.assertIn('"© OpenStreetMap contributors"', src)
        self.assertIn("CanvasLayer.new()", src)
        for script in ("game/scripts/pilot_streamed.gd", "game/scripts/main.gd"):
            text = (ROOT / script).read_text(encoding="utf-8")
            self.assertIn('preload("res://world/streaming/attribution.gd")', text, script)
            self.assertIn("Attribution.add_to(self)", text, script)


if __name__ == "__main__":
    unittest.main()
