# Changing the weight of a glyph by zero must leave it as it is.
#
# It used to crash, because the outline was stroked with a pen of zero width.
# See https://github.com/fontforge/fontforge/issues/5232

import fontforge

TYPES = ("LCG", "CJK", "auto", "custom")
COUNTERS = ("squish", "retain", "auto")


def make_font():
    font = fontforge.font()
    glyph = font.createChar(ord("H"))
    pen = glyph.glyphPen()
    pen.moveTo((100, 0))
    pen.lineTo((100, 700))
    pen.lineTo((200, 700))
    pen.lineTo((200, 0))
    pen.closePath()
    pen = None
    glyph.width = 300
    font.selection.select(glyph)
    return font, glyph


def state(glyph):
    return glyph.width, [[(p.x, p.y, p.on_curve) for p in c] for c in glyph.foreground]


for type_ in TYPES:
    for counter in COUNTERS:
        for overlap in (0, 1):
            args = (type_, 0, 0.9, counter, overlap)
            font, glyph = make_font()
            before = state(glyph)

            glyph.changeWeight(0, *args)
            assert state(glyph) == before, ("glyph", args)

            font.changeWeight(0, *args)
            assert state(glyph) == before, ("font", args)

            # Any other value must still change the outline
            font.changeWeight(20, *args)
            assert state(glyph) != before, ("font, 20", args)
            font.close()
