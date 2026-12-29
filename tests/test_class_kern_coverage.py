# Class based pair positioning, only glyphs of the coverage table start a pair

import sys
import os
import tempfile
import fontforge

KERN = (-50, 0, -50, 0, 0, 0, 0, 0)


def check(font):
    for name in ("uni062F", "uni0631"):
        pairs = [p[2:] for p in font[name].getPosSub("*")]
        assert pairs == [("uni0628",) + KERN], (name, pairs)

    # They are in class 0 as well, but not in the coverage table
    for name in (".notdef", "space", "A", "uni0628"):
        pairs = font[name].getPosSub("*")
        assert pairs == (), (name, pairs)


font = fontforge.open(sys.argv[1])
check(font)

with tempfile.TemporaryDirectory() as tmpdir:
    path = os.path.join(tmpdir, "result.ttf")
    font.generate(path)
    font.close()

    font = fontforge.open(path)
    check(font)
    font.close()
