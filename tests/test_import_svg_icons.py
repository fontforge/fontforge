# Import SVG files the way icon sets write them, and check the outlines.

import os
import tempfile

import fontforge

font = fontforge.font()
font.em = 1000


def import_svg(content, attributes=''):
    glyph = font.createChar(ord("A"), "A")
    glyph.clear()
    svg = '<svg xmlns="http://www.w3.org/2000/svg" {}>{}</svg>'.format(attributes, content)
    glyph.importOutlines(bytes(svg, "utf-8"), type="svg")
    return glyph


def check(name, glyph, contours):
    if not all(c.closed for c in glyph.foreground):
        raise ValueError("{}: found an open contour".format(name))
    # The SVG y axis points down
    found = sorted(sorted((round(p.x), round(font.ascent - p.y)) for p in c)
                   for c in glyph.foreground)
    if found != sorted(sorted(c) for c in contours):
        raise ValueError("{}: contours {} differ from expected {}".format(name, found, contours))


def check_hole(name, glyph):
    if len({c.isClockwise() for c in glyph.foreground}) != 2:
        raise ValueError("{}: the inner contour is not a hole".format(name))


outer = [(100, 100), (700, 100), (700, 700), (100, 700)]
inner = [(200, 200), (600, 200), (600, 600), (200, 600)]

# A filled contour is closed, whether "z" is given, the last point is the
# first one, or neither. Contours are filled with holes in all cases.
for end in ('z', 'V200', ''):
    glyph = import_svg('<path d="M100 100V700H700V100zM200 200H600V600H200{}"/>'.format(end))
    check('end "{}"'.format(end), glyph, [outer, inner])
    check_hole('end "{}"'.format(end), glyph)

glyph = import_svg('<polyline points="100,100 700,100 700,700 100,700"/>')
check('polyline', glyph, [outer])

# An open contour stays open for its stroke
glyph = import_svg('<path fill="none" stroke="#000" stroke-width="100" d="M100 150H700"/>')
check('stroke', glyph, [[(100, 100), (700, 100), (700, 200), (100, 200)]])

# A stroke of zero width is not drawn, only the fill is left. It used to crash.
path = 'd="M100 100H700V700H100z"'
gradient = '<linearGradient id="g"><stop offset="0" stop-color="red"/></linearGradient>'
for shape in ('<path {} stroke="red" stroke-width="0"/>',
              '<path {} style="stroke: rgb(129, 151, 57); stroke-width: 0px;"/>',
              '<g stroke-width="0"><path {} stroke="red"/></g>',
              '<path {} fill="blue" stroke="red" stroke-width="0"/>',
              gradient + '<path {} stroke="url(#g)" stroke-width="0"/>'):
    check(shape, import_svg(shape.format(path)), [outer])
glyph = import_svg('<path {} fill="none" stroke="red" stroke-width="0"/>'.format(path))
check('stroke of zero width without fill', glyph, [])

# A shape without fill and stroke is not visible
square = '<path d="M100 100H700V700H100z"/>'
for invisible in ('<path stroke="none" d="M0 0h1000v1000H0z" fill="none"/>',
                  '<path d="M0 0h1000v1000H0z" fill="none"/>',
                  '<path d="M0 0h1000v1000H0z" style="fill:none"/>',
                  '<g fill="none"><path d="M0 0h1000v1000H0z"/></g>',
                  '<path d="M0 0h1000v1000H0z" display="none"/>',
                  '<path d="M0 0h1000v1000H0z" style="display : none"/>',
                  '<g style="display:none"><path d="M0 0h1000v1000H0z" display="inline"/></g>',
                  '<style>.a{fill:none}</style><path class="a" d="M0 0h1000v1000H0z"/>',
                  '<path class="b a" d="M0 0h1000v1000H0z"/><style>.a{display:none}</style>'):
    check(invisible, import_svg(invisible + square), [outer])
glyph = import_svg('<g fill="none"><path fill="#000" d="M100 100H700V700H100z"/></g>')
check('fill in a group without fill', glyph, [outer])

# Style sheets. The colors of the shapes are not imported, so check with those
# which are left out.
big = 'd="M0 0h1000v1000H0z"'
for sheet, attributes, visible in (
        ('path{fill:none}', '', False),
        ('* { fill : none ; }', '', False),
        ('.x, .a, #y {\n\tfill: none;\n}', 'class="a"', False),
        ('.a.b{fill:none}', 'class="b a"', False),
        ('.a.b{fill:none}', 'class="a"', True),
        ('.a{fill:none}', 'class="ab"', True),
        ('path#i.a{fill:none}', 'id="i" class="a"', False),
        ('g#i{fill:none}', 'id="i"', True),
        ('/* .a{} */ .a{/* } */fill:none}', 'class="a"', False),
        ('<![CDATA[.a{fill:none}]]>', 'class="a"', False),
        ('@import "x.css"; @media print{.a{fill:red}} .a{fill:none}', 'class="a"', False),
        # What is not supported is ignored
        ('@media print{.a{fill:none}}', 'class="a"', True),
        ('g .a, .a:hover, :is(.b,.a,.c), [x="y,.a,z"]{fill:none}', 'class="a"', True),
        # An attribute, a tag, a class, an id, the style of the element
        ('.a{fill:none}', 'class="a" fill="red"', False),
        ('.a{fill:none} path{fill:red}', 'class="a"', False),
        ('.a{fill:red} .a{fill:none}', 'class="a"', False),
        ('.a{fill:none} .a{fill:red}', 'class="a"', True),
        ('#i{fill:none} path.a{fill:red}', 'id="i" class="a"', False),
        ('#i{fill:none}', 'id="i" style="fill:red"', True),
        ('.a{display:none}', 'class="a" style="display:inline"', True),
        # Not closed
        ('.a{fill:none', 'class="a"', False),
        ('.a{fill:none} /* b', 'class="a"', False),
        ('.a', 'class="a"', True)):
    name = '{} for {}'.format(sheet, attributes)
    glyph = import_svg('<style>{}</style><path {} {}/>'.format(sheet, attributes, big) +
                       '<path style="fill:#000" d="M100 100H700V700H100z"/>')
    check(name, glyph, [outer] + ([[(0, 0), (1000, 0), (1000, 1000), (0, 1000)]] if visible else []))

glyph = import_svg('<style>.a{fill:none;stroke:#000;stroke-width:100px}</style>'
                   '<g class="a"><path d="M100 150H700"/></g>')
check('stroke of a class', glyph, [[(100, 100), (700, 100), (700, 200), (100, 200)]])

# The view box may start above or below 0
for y, em in ((-960, 960), (64, 896), (0, 24)):
    scale = em / 1000
    points = ' '.join('{},{}'.format(px * scale, py * scale + y) for px, py in outer)
    glyph = import_svg('<polygon points="{}"/>'.format(points), 'viewBox="0 {} {} {}"'.format(y, em, em))
    check('viewBox at {}'.format(y), glyph, [outer])

# An exported glyph is imported again where it was
glyph = import_svg('<path d="M0 100H700V700H0z"/>')
with tempfile.TemporaryDirectory() as temp_dir:
    path = os.path.join(temp_dir, "A.svg")
    glyph.export(path)
    glyph.clear()
    glyph.importOutlines(path)
check('export', glyph, [[(0, 100), (700, 100), (700, 700), (0, 700)]])

font.close()
