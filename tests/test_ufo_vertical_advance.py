# A UFO glyph's <advance> must carry the vertical advance in its height
# attribute. The horizontal advance used to be written there instead, so the
# vertical metrics of a font were lost when it was saved as UFO.

import os
import tempfile
import xml.etree.ElementTree as ET

import fontforge

WIDTH = 600
VWIDTH = 900

font = fontforge.font()
font.hasvmetrics = True
glyph = font.createChar(ord("A"))
glyph.width = WIDTH
glyph.vwidth = VWIDTH

with tempfile.TemporaryDirectory() as tmpdir:
    for name in ("vmetrics.ufo2", "vmetrics.ufo3"):
        path = os.path.join(tmpdir, name)
        font.generate(path)

        advance = ET.parse(os.path.join(path, "glyphs", "A_.glif")).find("advance")
        width = advance.get("width")
        height = advance.get("height")
        assert width == str(WIDTH), f"{name}: advance width is {width}, expected {WIDTH}"
        assert height == str(VWIDTH), f"{name}: advance height is {height}, expected {VWIDTH}"

        reopened = fontforge.open(path)
        vwidth = reopened["A"].vwidth
        reopened.close()
        assert vwidth == VWIDTH, f"{name}: vwidth after reopening is {vwidth}, expected {VWIDTH}"
