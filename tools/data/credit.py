#!/usr/bin/env python3
"""OSM (ODbL) credit for every picture and text export (D-057 step E).

The on-screen credit is "© OpenStreetMap contributors" in game/world/streaming/
attribution.gd. The exports need the same credit, written in ASCII because the
pictures are drawn with tools/data/raster.py, which has no font. The credit is
drawn with a 5x7 bitmap font that covers only the characters in CREDIT_TEXT.

Used by tools/data/plot_pilot.py, tools/pack/preview.py, tools/data/make_report.py
and tools/pack/compile.py (manifest field "attribution").
"""

from __future__ import annotations

# "(c)" stands for the copyright sign, which the bitmap font does not have.
CREDIT_TEXT = "(c) OpenStreetMap contributors, ODbL 1.0"
CREDIT_URL = "https://www.openstreetmap.org/copyright"

# 5x7 glyphs: '#' is an ink pixel. Only the characters in CREDIT_TEXT are needed.
_GLYPHS = {
    " ": ["     "] * 7,
    "(": ["   # ", "  #  ", "#    ", "#    ", "#    ", "  #  ", "   # "],
    ")": [" #   ", "  #  ", "    #", "    #", "    #", "  #  ", " #   "],
    ",": ["     ", "     ", "     ", "     ", "  ## ", "   # ", "  #  "],
    ".": ["     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "],
    "0": [" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "D": ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
    "L": ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
    "M": ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
    "O": [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "a": ["     ", "     ", " ### ", "    #", " ####", "#   #", " ####"],
    "b": ["#    ", "#    ", "#### ", "#   #", "#   #", "#   #", "#### "],
    "c": ["     ", "     ", " ### ", "#   #", "#    ", "#   #", " ### "],
    "d": ["    #", "    #", " ####", "#   #", "#   #", "#   #", " ####"],
    "e": ["     ", "     ", " ### ", "#   #", "#####", "#    ", " ### "],
    "i": ["  #  ", "     ", " ##  ", "  #  ", "  #  ", "  #  ", " ### "],
    "l": [" ##  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
    "m": ["     ", "     ", "## # ", "# # #", "# # #", "# # #", "# # #"],
    "n": ["     ", "     ", "#### ", "#   #", "#   #", "#   #", "#   #"],
    "o": ["     ", "     ", " ### ", "#   #", "#   #", "#   #", " ### "],
    "p": ["     ", "     ", "#### ", "#   #", "#### ", "#    ", "#    "],
    "r": ["     ", "     ", "# ## ", "##  #", "#    ", "#    ", "#    "],
    "s": ["     ", "     ", " ####", "#    ", " ### ", "    #", "#### "],
    "t": [" #   ", " #   ", "#### ", " #   ", " #   ", " #  #", "  ## "],
    "u": ["     ", "     ", "#   #", "#   #", "#   #", "#   #", " ####"],
}

_MISSING = set(CREDIT_TEXT) - set(_GLYPHS)
assert not _MISSING, f"credit font lacks: {sorted(_MISSING)}"


def credit_size(scale: int = 1) -> tuple[int, int]:
    """Width and height in canvas pixels of the credit line at this supersampling."""
    px = 2 * max(1, int(scale))
    return len(CREDIT_TEXT) * 6 * px, 7 * px


def draw_credit(canvas, ink, paper, margin: int = 6) -> None:
    """Draw CREDIT_TEXT in the bottom-left corner of a raster.Canvas.

    A strip in `paper` sits under the text, so it reads on any background.
    `ink` and `paper` are RGB tuples. Coordinates are canvas pixels (already
    supersampled), so the text keeps the same size in the final picture.
    """
    px = 2 * canvas.scale
    text_w, text_h = credit_size(canvas.scale)
    pad = margin * canvas.scale
    x0 = pad
    y0 = canvas.height - text_h - pad
    canvas.fill_rect(x0 - pad, y0 - pad, x0 + text_w + pad, canvas.height, paper)
    x = x0
    for ch in CREDIT_TEXT:
        rows = _GLYPHS[ch]
        for gy, row in enumerate(rows):
            for gx, cell in enumerate(row):
                if cell == "#":
                    for dy in range(px):
                        for dx in range(px):
                            canvas.set(x + gx * px + dx, y0 + gy * px + dy, ink)
        x += 6 * px


def credit_text_block() -> list[str]:
    """The credit as lines for a Markdown release body."""
    return [
        "Map data: " + CREDIT_TEXT + ". Source: " + CREDIT_URL + ".",
    ]
