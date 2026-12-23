# FontForge Fit Curve (Python 3)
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
# Adds a "Fit curve" command under Tools in the FontForge Glyph window.
# Adjusts the handle tension ("squareness" or roundness) of selected Cubic
# Bézier curve segments by percentage without altering their tangent angles.
#
# Installation:
# Place this file in your FontForge Python plugins folder:
#   - Linux/macOS: ~/.config/fontforge/python/
#   - Windows:     %APPDATA%\FontForge\python\
#   - Portable:    <FontForge_Folder>\share\fontforge\python\
from math import sqrt
import fontforge


def point_to_vec(p):
  return (p.x, p.y)


def vec_sub(v1, v2):
  return (v1[0] - v2[0], v1[1] - v2[1])


def len_vector(v):
  return sqrt(v[0] ** 2 + v[1] ** 2)


def normalize(v):
  l = len_vector(v)
  return (v[0] / l, v[1] / l) if l != 0 else (0, 0)


def accumulate_segments(points, segments=()):
  if len(points) > 1:
    current_point = points[0]
    next_point = points[1]
    if next_point.on_curve:
      return accumulate_segments(
          points[1:], segments + (("line", current_point, next_point),)
      )
    elif len(points) > 3:
      cp1 = next_point
      cp2 = points[2]
      end_point = points[3]
      return accumulate_segments(
          points[3:],
          segments + (("curve", current_point, end_point, cp1, cp2),),
      )
  return segments


def segments(contour):
  points = list(contour)
  if contour.closed and points:
    points.append(points[0])
  return accumulate_segments(points)


def start_point(segment):
  return segment[1]


def end_point(segment):
  return segment[2]


def cp_1(segment):
  return segment[3]


def cp_2(segment):
  return segment[4]


def is_line_seg(segment):
  return segment[0] == "line"


def is_curve_seg(segment):
  return segment[0] == "curve"


def is_selected(segment):
  return start_point(segment).selected and end_point(segment).selected


def selected_segments(contour):
  return [s for s in segments(contour) if is_selected(s)]


def fit_curve():
  def parallel(v1, v2):
    v1 = normalize(v1)
    v2 = normalize(v2)
    return abs(v1[0] * v2[1] - v1[1] * v2[0]) < 0.0001

  def handles_vec(segment):
    v1 = vec_sub(
        point_to_vec(cp_1(segment)), point_to_vec(start_point(segment))
    )
    v2 = vec_sub(point_to_vec(cp_2(segment)), point_to_vec(end_point(segment)))
    return (v1, v2)

  def converge(segment):
    if is_line_seg(segment):
      return False
    v1, v2 = handles_vec(segment)
    if parallel(v1, v2):
      return False
    return True

  def intersection(x1, y1, x2, y2, v1, v2):
    if v1[0] == 0.0:
      if v2[1] == 0.0:
        return (x1, y2)
      m = v2[0] / v2[1]
      return (x1, y2 + (x1 - x2) / m)
    if v1[1] == 0.0:
      if v2[0] == 0.0:
        return (x2, y1)
      m = v2[0] / v2[1]
      return (x2 + (y1 - y2) * m, y1)
    if v2[0] == 0.0 or v2[1] == 0.0:
      return intersection(x2, y2, x1, y1, v2, v1)
    m1 = v1[0] / v1[1]
    m2 = v2[0] / v2[1]
    y = (x2 - x1 + y1 * m1 - y2 * m2) / (m1 - m2)
    x = (y - y1) * m1 + x1
    return (x, y)

  def convergence(segment):
    x1, y1 = point_to_vec(start_point(segment))
    x2, y2 = point_to_vec(end_point(segment))
    v1, v2 = handles_vec(segment)
    return intersection(x1, y1, x2, y2, v1, v2)

  def fit_segment(segment, v):
    if converge(segment):
      x1, y1 = point_to_vec(start_point(segment))
      x2, y2 = point_to_vec(end_point(segment))
      cp1 = cp_1(segment)
      cp2 = cp_2(segment)
      if v == 0.0:
        cp1.x, cp1.y = x1, y1
        cp2.x, cp2.y = x2, y2
      else:
        cx, cy = convergence(segment)
        cp1.x = x1 + (cx - x1) * v
        cp1.y = y1 + (cy - y1) * v
        cp2.x = x2 + (cx - x2) * v
        cp2.y = y2 + (cy - y2) * v

  def ask_user_fit():
    value = fontforge.askString(
        "Fit Curve",
        "Enter a number\n(0 = curve becomes a line, 100 = control points"
        " converge)",
    )
    return float(value) / 100.0 if value is not None else None

  def fit_selected_segments(registerobject, glyph):
    l = glyph.layers[glyph.activeLayer]
    selection = [selected_segments(c) for c in l]
    try:
      v = ask_user_fit()
    except ValueError:
      fontforge.postError("Bad Value", "Input was not a number")
      return
    if v is None:
      return
    for contour in selection:
      for s in filter(is_curve_seg, contour):
        fit_segment(s, v)
    glyph.layers[glyph.activeLayer] = l
    print("done")

  return fit_selected_segments


if fontforge.hasUserInterface():
  fontforge.registerMenuItem(
      fit_curve(), None, None, "Glyph", None, "Fit curve"
  )
