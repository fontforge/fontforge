# FontForge Guidelines (Python 3)
#
# Copyright (c) 2026 Stefan Peev
# Based on original work Copyright (c) 2012 Daniele Capo
# (https://github.com)
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Description:
# Adds a "Guidelines" submenu under Tools in the FontForge Glyph window.
# Places per-glyph horizontal, vertical, italic/angled, two-point vector,
# midpoint, and contour-center guidelines on a non-exporting background
# layer named "glyph.guides".
#
# Installation:
# Place this file in your FontForge Python plugins folder:
#   - Linux/macOS: ~/.config/fontforge/python/
#   - Windows:     %APPDATA%\FontForge\python\
#   - Portable:    <FontForge_Folder>\share\fontforge\python\
from math import hypot, radians, tan
import fontforge

GUIDE_LAYER = "glyph.guides"


def selected_points(contour):
  return [p for p in contour if p.selected]


def ensure_guide_layer(font):
  if GUIDE_LAYER not in font.layers:
    is_quad = font.layers[font.activeLayer].is_quadratic
    font.layers.add(GUIDE_LAYER, is_quad, True)


def add_guides(glyph, direction):
  if direction not in ("h", "v", "hv", "i", "hi"):
    return False

  f = glyph.font
  ensure_guide_layer(f)

  active_layer = glyph.layers[glyph.activeLayer]
  guide_layer = glyph.layers[GUIDE_LAYER]

  angle = 0.0
  if direction in ("i", "hi"):
    angle = f.italicangle
    if angle == 0:
      val = fontforge.askString(
          "Italic / Angled Guideline",
          "Font Italic Angle is 0.\nEnter slant angle in degrees (e.g., 12 for"
          " right slant):",
      )
      if val is None:
        return False
      try:
        angle = -float(val)
      except ValueError:
        fontforge.postError("Bad Value", "Input was not a number")
        return False

  for c in active_layer:
    for p in selected_points(c):
      if direction in ("h", "hv", "hi"):
        guide = fontforge.contour()
        guide.moveTo(-2000, p.y)
        guide.lineTo(4000, p.y)
        guide_layer += guide
      if direction in ("v", "hv"):
        guide = fontforge.contour()
        guide.moveTo(p.x, -2000)
        guide.lineTo(p.x, 4000)
        guide_layer += guide
      if direction in ("i", "hi"):
        guide = fontforge.contour()
        y_bottom, y_top = -2000.0, 4000.0
        slope = tan(radians(-angle))
        x_bottom = p.x + (y_bottom - p.y) * slope
        x_top = p.x + (y_top - p.y) * slope
        guide.moveTo(x_bottom, y_bottom)
        guide.lineTo(x_top, y_top)
        guide_layer += guide

  glyph.layers[GUIDE_LAYER] = guide_layer
  glyph.layers[glyph.activeLayer] = active_layer
  return True


def add_two_point_guide(glyph):
  f = glyph.font
  active_layer = glyph.layers[glyph.activeLayer]

  pts = []
  for c in active_layer:
    pts.extend(selected_points(c))

  if len(pts) != 2:
    fontforge.postError(
        "Selection Error",
        f"Please select exactly 2 points (currently selected: {len(pts)}).",
    )
    return False

  p1, p2 = pts[0], pts[1]
  dx = p2.x - p1.x
  dy = p2.y - p1.y
  length = hypot(dx, dy)

  if length == 0:
    fontforge.postError("Selection Error", "The two selected points overlap.")
    return False

  ensure_guide_layer(f)
  guide_layer = glyph.layers[GUIDE_LAYER]

  ux = dx / length
  uy = dy / length
  span = 5000.0

  guide = fontforge.contour()
  guide.moveTo(p1.x - ux * span, p1.y - uy * span)
  guide.lineTo(p1.x + ux * span, p1.y + uy * span)
  guide_layer += guide

  glyph.layers[GUIDE_LAYER] = guide_layer
  glyph.layers[glyph.activeLayer] = active_layer
  return True


def add_two_point_midpoint_guide(glyph):
  f = glyph.font
  active_layer = glyph.layers[glyph.activeLayer]

  pts = []
  for c in active_layer:
    pts.extend(selected_points(c))

  if len(pts) != 2:
    fontforge.postError(
        "Selection Error",
        f"Please select exactly 2 points (currently selected: {len(pts)}).",
    )
    return False

  p1, p2 = pts[0], pts[1]
  mx = (p1.x + p2.x) / 2.0
  my = (p1.y + p2.y) / 2.0

  choice = fontforge.ask(
      "Midpoint Between 2 Points",
      f"Midpoint is at ({mx:.1f}, {my:.1f}).\nWhich guide would you like to"
      " draw?",
      ("Vertical", "Horizontal", "Both", "Cancel"),
  )

  if choice in (3, -1):
    return False

  ensure_guide_layer(f)
  guide_layer = glyph.layers[GUIDE_LAYER]

  if choice in (1, 2):  # Horizontal or Both
    guide = fontforge.contour()
    guide.moveTo(-2000, my)
    guide.lineTo(4000, my)
    guide_layer += guide

  if choice in (0, 2):  # Vertical or Both
    guide = fontforge.contour()
    guide.moveTo(mx, -2000)
    guide.lineTo(mx, 4000)
    guide_layer += guide

  glyph.layers[GUIDE_LAYER] = guide_layer
  glyph.layers[glyph.activeLayer] = active_layer
  return True


def add_contour_center_guide(glyph):
  f = glyph.font
  active_layer = glyph.layers[glyph.activeLayer]

  sel_contours = [c for c in active_layer if any(p.selected for p in c)]

  if not sel_contours:
    fontforge.postError(
        "Selection Error",
        "Please select at least one point on the target contour.",
    )
    return False

  xmin, ymin, xmax, ymax = sel_contours[0].boundingBox()
  for c in sel_contours[1:]:
    c_xmin, c_ymin, c_xmax, c_ymax = c.boundingBox()
    xmin = min(xmin, c_xmin)
    ymin = min(ymin, c_ymin)
    xmax = max(xmax, c_xmax)
    ymax = max(ymax, c_ymax)

  cx = (xmin + xmax) / 2.0
  cy = (ymin + ymax) / 2.0

  choice = fontforge.ask(
      "Contour Center Guide",
      f"Contour center is at ({cx:.1f}, {cy:.1f}).\nWhich guide would you"
      " like to draw?",
      ("Vertical", "Horizontal", "Both", "Cancel"),
  )

  if choice in (3, -1):
    return False

  ensure_guide_layer(f)
  guide_layer = glyph.layers[GUIDE_LAYER]

  if choice in (1, 2):  # Horizontal or Both
    guide = fontforge.contour()
    guide.moveTo(-2000, cy)
    guide.lineTo(4000, cy)
    guide_layer += guide

  if choice in (0, 2):  # Vertical or Both
    guide = fontforge.contour()
    guide.moveTo(cx, -2000)
    guide.lineTo(cx, 4000)
    guide_layer += guide

  glyph.layers[GUIDE_LAYER] = guide_layer
  glyph.layers[glyph.activeLayer] = active_layer
  return True


def delete_last_guide(glyph):
  f = glyph.font
  if GUIDE_LAYER in f.layers:
    contours = list(glyph.layers[GUIDE_LAYER])
    if contours:
      new_layer = fontforge.layer()
      for c in contours[:-1]:
        new_layer += c
      glyph.layers[GUIDE_LAYER] = new_layer
      glyph.layers[glyph.activeLayer] = glyph.layers[glyph.activeLayer]
  return True


def clear_glyph_guides(glyph):
  f = glyph.font
  if GUIDE_LAYER in f.layers:
    glyph.layers[GUIDE_LAYER] = fontforge.layer()
    glyph.layers[glyph.activeLayer] = glyph.layers[glyph.activeLayer]
  return True


def clear_all_guides(glyph):
  f = glyph.font
  if GUIDE_LAYER in f.layers:
    for g in f.glyphs():
      g.layers[GUIDE_LAYER] = fontforge.layer()
    glyph.layers[glyph.activeLayer] = glyph.layers[glyph.activeLayer]
  return True


if fontforge.hasUserInterface():
  fontforge.registerMenuItem(
      lambda r, g: add_guides(g, "h"),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Horizontal guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_guides(g, "v"),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Vertical guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_guides(g, "hv"),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Hor/Vert guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_guides(g, "i"),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Italic guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_guides(g, "hi"),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Hor/Italic guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_two_point_guide(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Guide through 2 points",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_two_point_midpoint_guide(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Midpoint between 2 points...",
  )
  fontforge.registerMenuItem(
      lambda r, g: add_contour_center_guide(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Contour center guide...",
  )
  fontforge.registerMenuItem(
      lambda r, g: delete_last_guide(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Delete last guide",
  )
  fontforge.registerMenuItem(
      lambda r, g: clear_glyph_guides(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Clear glyph guidelines",
  )
  fontforge.registerMenuItem(
      lambda r, g: clear_all_guides(g),
      None,
      None,
      "Glyph",
      None,
      "Guidelines",
      "Clear guidelines in ALL glyphs",
  )
