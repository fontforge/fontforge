# Import SVG <rect> elements with rounded corners and check that the corners
# are quarters of an ellipse with the radii required by the SVG specification.

import fontforge

X, Y, W, H = 100, 50, 400, 200


def import_rect(attributes):
    font = fontforge.font()
    glyph = font.createChar(ord("A"), "A")
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><rect x="{}" y="{}" width="{}" height="{}" {}/></svg>'.format(
        X, Y, W, H, attributes)
    glyph.importOutlines(bytes(svg, "utf-8"), type="svg")
    if len(glyph.foreground) != 1:
        raise ValueError("{}: expected one contour, got {}".format(attributes, len(glyph.foreground)))
    # The SVG y axis points down
    points = [(p.x, font.ascent - p.y, p.on_curve) for p in glyph.foreground[0]]
    font.close()
    return points


def check(attributes, rx, ry):
    points = import_rect(attributes)
    on_curve = [p for p in points if p[2]]

    if rx == 0 or ry == 0:
        expected = {(X, Y), (X + W, Y), (X + W, Y + H), (X, Y + H)}
    else:
        # A set, since two of these coincide when a straight side has no length
        expected = {(x, y) for x in (X + rx, X + W - rx) for y in (Y, Y + H)}
        expected |= {(x, y) for x in (X, X + W) for y in (Y + ry, Y + H - ry)}

    found = [(round(x, 3), round(y, 3)) for x, y, _ in on_curve]
    if sorted(found) != sorted(expected):
        raise ValueError("{}: points {} differ from expected {}".format(
            attributes, sorted(found), sorted(expected)))

    # The middle of each corner has to be on the ellipse
    corners = 0
    for i, start in enumerate(points):
        c1, c2, end = [points[(i + n) % len(points)] for n in (1, 2, 3)]
        if not start[2] or c1[2]:
            continue
        corners += 1
        mid = [(start[n] + 3 * c1[n] + 3 * c2[n] + end[n]) / 8 for n in (0, 1)]
        cx = X + rx if mid[0] < X + W / 2 else X + W - rx
        cy = Y + ry if mid[1] < Y + H / 2 else Y + H - ry
        distance = (((mid[0] - cx) / rx) ** 2 + ((mid[1] - cy) / ry) ** 2) ** 0.5
        if abs(distance - 1) > 0.001:
            raise ValueError("{}: corner at {} is not on the ellipse, relative distance {}".format(
                attributes, mid, distance))
    if corners != (4 if rx and ry else 0):
        raise ValueError("{}: found {} rounded corners".format(attributes, corners))


check('', 0, 0)
check('rx="40" ry="40"', 40, 40)
check('rx="80" ry="30"', 80, 30)
# A missing radius takes the value of the other one
check('rx="40"', 40, 40)
check('ry="40"', 40, 40)
check('rx="auto" ry="40"', 40, 40)
# No rounding if one of them is zero
check('rx="0" ry="40"', 0, 0)
check('rx="40" ry="0"', 0, 0)
# Radii are limited to half of the side
check('rx="100"', 100, 100)
check('rx="500"', 200, 100)
check('rx="200" ry="50"', 200, 50)
