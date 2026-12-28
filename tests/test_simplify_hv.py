# Simplify must not demote HV curve points to plain curve points (#5266)
# and recategorizes the points it touched by geometry, HV included

import math
import fontforge

HV, CURVE = fontforge.splineHVCurve, fontforge.splineCurve

def circle(extrema_type):
    """Circle of radius 500 drawn with 8 cubic arcs. The 4 extrema get
    extrema_type, the 4 redundant points in between are plain curve points."""
    c = fontforge.contour()
    r, cx, cy = 500, 500, 500
    k = 4 / 3 * math.tan(math.pi / 16) * r
    def pt(a, d=0, sign=1):
        x = cx + r * math.cos(a) - sign * d * math.sin(a)
        y = cy + r * math.sin(a) + sign * d * math.cos(a)
        return round(x), round(y)
    c.moveTo(*pt(-math.pi / 2))
    for i in range(8):
        a0 = -math.pi / 2 + i * math.pi / 4
        a1 = a0 + math.pi / 4
        c.cubicTo(pt(a0, k), pt(a1, k, -1), pt(a1))
    c.closed = True
    for p in c:
        if p.on_curve:
            on_axis = p.x == cx or p.y == cy
            p.type = extrema_type if on_axis else CURVE
    layer = fontforge.layer()
    layer += c
    return layer

def on_curve_types(glyph):
    return sorted((p.x, p.y, p.type)
                  for c in glyph.foreground for p in c if p.on_curve)

font = fontforge.font()

# HV extrema stay HV after Simplify removes the points between them
g = font.createChar(ord("o"))
g.setLayer(circle(HV), 1, ("select_none",))
before = on_curve_types(g)
assert len(before) == 8 and sum(t == HV for _, _, t in before) == 4, before
g.simplify()
after = on_curve_types(g)
assert len(after) == 4, after
assert all(t == HV for _, _, t in after), after

# The same through font.simplify(), which goes through the same code
g = font.createChar(ord("O"))
g.setLayer(circle(HV), 1, ("select_none",))
font.selection.select(ord("O"))
font.simplify()
after = on_curve_types(g)
assert len(after) == 4 and all(t == HV for _, _, t in after), after

# Simplify gives each point its best type: plain curve points whose
# handles are horizontal/vertical are promoted to HV
g = font.createChar(ord("c"))
g.setLayer(circle(CURVE), 1, ("select_none",))
g.simplify()
after = on_curve_types(g)
assert len(after) == 4 and all(t == HV for _, _, t in after), after
