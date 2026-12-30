# A stroke of zero width is not drawn in SVG, so a shape which has one must be
# imported as if it had no stroke. It used to crash.
# See https://github.com/fontforge/fontforge/issues/5040

import fontforge

font = fontforge.font()
font.em = 1000

PATH = 'd="M100 100H700V700H100z"'
SQUARE = [(100, 100), (100, 700), (700, 100), (700, 700)]
GRADIENT = '<linearGradient id="g"><stop offset="0" stop-color="red"/></linearGradient>'


def import_svg(content):
    glyph = font.createChar(ord("A"), "A")
    glyph.clear()
    svg = '<svg xmlns="http://www.w3.org/2000/svg">{}</svg>'.format(content)
    glyph.importOutlines(bytes(svg, "utf-8"), type="svg")
    # The SVG y axis points down
    return [sorted((round(p.x), round(font.ascent - p.y)) for p in c)
            for c in glyph.foreground]


def check(content, expected):
    found = import_svg(content)
    if found != expected:
        raise ValueError("{}: found {}, expected {}".format(content, found, expected))


# Only the fill is left, which is black by default
for shape in ('<path {} stroke="red" stroke-width="0"/>',
              '<path {} stroke="red" style="stroke: rgb(129, 151, 57); stroke-width: 0px;"/>',
              '<g stroke-width="0"><path {} stroke="red"/></g>',
              '<path {} fill="blue" stroke="red" stroke-width="0"/>',
              GRADIENT + '<path {} stroke="url(#g)" stroke-width="0"/>'):
    check(shape.format(PATH), [SQUARE])

# Nothing is left
check('<path {} fill="none" stroke="red" stroke-width="0"/>'.format(PATH), [])

# Any other width is still drawn
stroke = '<path fill="none" stroke="red" {} d="M100 150H700"/>'
check(stroke.format('stroke-width="100"'), [[(100, 100), (100, 200), (700, 100), (700, 200)]])
if len(import_svg(stroke.format(''))) != 1:
    raise ValueError("The default stroke width is not drawn")

font.close()
