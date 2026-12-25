# Scaling a glyph must round its advance width and height to the nearest integer.
#
# Both are stored as integers, but the scaled values usually are not integers.
# They used to be truncated, which made many glyphs one unit too narrow: going
# from 2048 to 1000 units per em, a width of 569 became 277, although the exact
# value is 277.83.
#
# The em size, font.transform() and glyph.transform() all scale through the same
# function (FVTrans), so each of them is tested here.

import fontforge
import psMat

# (width at 2048 em, width at 1000 em)
CASES = [
    (569, 278),  # 277.83
    (1139, 556),  # 556.15
    (1366, 667),  # 666.99
    (2048, 1000),
    (0, 0),
]
SCALE = 1000 / 2048


def make_font():
    font = fontforge.font()
    font.em = 2048
    font.hasvmetrics = True
    for i, (before, _) in enumerate(CASES):
        glyph = font.createChar(ord("A") + i)
        glyph.width = before
        glyph.vwidth = before
    return font


def check(font, what):
    for i, (before, after) in enumerate(CASES):
        glyph = font[ord("A") + i]
        for attr in ("width", "vwidth"):
            value = getattr(glyph, attr)
            assert value == after, f"{what}: {attr} {before} became {value}, expected {after}"


# Changing the em size
font = make_font()
font.em = 1000
check(font, "font.em")

# Transforming the selected glyphs
font = make_font()
font.selection.all()
font.transform(psMat.scale(SCALE))
check(font, "font.transform")

# Transforming a single glyph
font = make_font()
for glyph in font.glyphs():
    glyph.transform(psMat.scale(SCALE))
check(font, "glyph.transform")

# A negative width rounds to the nearest integer too
font = make_font()
font["A"].width = -569
font.em = 1000
width = font["A"].width
assert width == -278, f"negative width: -569 became {width}, expected -278"

# A reference keeps the width of the glyph it takes its metrics from
font = make_font()
composite = font.createChar(ord("a"))
composite.addReference("A")
composite.useRefsMetrics("A")
composite.width = 569
font.em = 1000
base, width = font["A"].width, font["a"].width
assert base == 278, f"referenced glyph: width 569 became {base}, expected 278"
assert width == base, f"composite: width is {width}, expected {base} as in the glyph it references"
