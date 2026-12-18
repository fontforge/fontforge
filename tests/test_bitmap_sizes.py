"""Test the font.bitmapSizes setter and font.regenBitmaps() (issue #5029)"""
import fontforge

font = fontforge.font()
glyph = font.createChar(65)
pen = glyph.glyphPen()
pen.moveTo((100, 0))
pen.lineTo((100, 700))
pen.lineTo((400, 700))
pen.lineTo((400, 0))
pen.closePath()
pen = None
glyph.width = 500

# A plain tuple of ints, as documented
font.bitmapSizes = (8, 10, 12)
assert font.bitmapSizes == (8, 10, 12), font.bitmapSizes

# A list is accepted too
font.bitmapSizes = [8, 16]
assert font.bitmapSizes == (8, 16), font.bitmapSizes

# Sizes wrapped in 1-tuples, as older scripts did
font.bitmapSizes = ((12,), (14,))
assert font.bitmapSizes == (12, 14), font.bitmapSizes

# Grey scale strike: (bitmap_depth<<16)|pixelsize
grey = (8 << 16) | 12
font.bitmapSizes = (grey, 16)
assert font.bitmapSizes == (grey, 16), font.bitmapSizes

# Removing all strikes
font.bitmapSizes = ()
assert font.bitmapSizes == (), font.bitmapSizes

# Invalid values raise a proper exception and leave the strikes untouched
font.bitmapSizes = (8, 16)
for bad, exc in (((8, "x"), TypeError), ((8, 1.5), TypeError), (8, TypeError),
                 ((8, 0), ValueError), ((-1,), ValueError), ((8, 2**40), (ValueError, OverflowError)),
                 ((8, 2**70), OverflowError)):
    try:
        font.bitmapSizes = bad
    except exc:
        pass
    else:
        raise AssertionError("%r did not raise %s" % (bad, exc))
    assert font.bitmapSizes == (8, 16), font.bitmapSizes

# regenBitmaps() takes a tuple as documented, or the sizes as arguments
font.regenBitmaps((8, 16))
font.regenBitmaps([8])
font.regenBitmaps(8, 16)
font.regenBitmaps(((8,), (16,)))
try:
    font.regenBitmaps(("x",))
except TypeError:
    pass
else:
    raise AssertionError("regenBitmaps(('x',)) did not raise TypeError")
assert font.bitmapSizes == (8, 16), font.bitmapSizes
