# Changing the weight of a glyph by zero must raise an exception.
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


def check_rejected(change_weight, *args):
    try:
        change_weight(0, *args)
    except ValueError as e:
        assert "cannot be zero" in str(e), (args, str(e))
    else:
        raise AssertionError("No exception for a change of zero", args)


for type_ in TYPES:
    for counter in COUNTERS:
        for overlap in (0, 1):
            args = (type_, 0, 0.9, counter, overlap)
            font, glyph = make_font()
            before = state(glyph)

            check_rejected(glyph.changeWeight, *args)
            check_rejected(font.changeWeight, *args)
            assert state(glyph) == before, ("The glyph was changed", args)

            # Any other value must still change the outline
            font.changeWeight(20, *args)
            assert state(glyph) != before, ("The glyph was not changed", args)
            font.close()
