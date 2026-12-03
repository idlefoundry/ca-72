"""Measure the printed dial legends against their ticks and plate edges.

The Blender scene sets each caption in URW Gothic Demi at 1.52 x the drawing size and centres
its ink vertically, so these boxes follow the rendered lettering, not the smaller SVG proof.
Run directly to list every scale numeral that is too close to a tick or a plate edge.
"""

import math
from functools import lru_cache
from pathlib import Path

from layout import CONTROLS, dial_marks, legends, plate_shapes, radial, body_radius

FONT = Path(__file__).resolve().parents[2] / "third_party/urw-gothic/URWGothic-Demi.otf"
# hero.py sets Blender text size to 1.52 x the drawing size. Blender fits URW Gothic so one
# size unit is 0.7344 em (measured from evaluated text bounds in Blender 5.1).
EM = 1.52 * .7344
TICK_GAP = .6        # paper past a tick stroke; the stock 0-10 scales clear theirs by .68
EDGE_GAP = 4.0       # clear enamel between a numeral's ink and its plate edge
TEXT_GAP = 1.0       # paper between a numeral's ink and any other printed lettering


@lru_cache(maxsize=None)
def _glyphs(value):
    # Rasterise at 1000 px/em: ImageFont.getbbox reports the advance box, not the ink.
    from PIL import Image, ImageDraw, ImageFont
    face = ImageFont.truetype(str(FONT), 1000)
    origin = 500
    sheet = Image.new("L", (int(face.getlength(value)) + 2*origin, 2400))
    ImageDraw.Draw(sheet).text((origin, origin), value, font=face, fill=255)
    left, top, right, bottom = sheet.getbbox()
    return ((left - origin) / 1000, (right - origin) / 1000, face.getlength(value) / 1000,
            (bottom - top) / 1000)


def ink_box(x, y, value, size, align="middle"):
    """Ink rectangle (x0, y0, x1, y1) in drawing units for a Print.text call."""
    em = EM * size
    left, right, advance, height = _glyphs(str(value))
    start = {"middle": x - advance*em/2, "left": x, "right": x - advance*em}[align]
    return start + left*em, y - height*em/2, start + right*em, y + height*em/2


class Recorder:
    """Pen that keeps text boxes and stroked segments instead of drawing them."""

    def __init__(self):
        self.texts, self.strokes = [], []

    def text(self, x, y, value, size, *, title=False, align="middle", color=None):
        self.texts.append((str(value), ink_box(x, y, value, size, align)))

    def line(self, points, width, color=None):
        self.strokes.extend((a, b, width) for a, b in zip(points, points[1:]))

    def poly(self, points, color=None):
        pass

    def circle(self, x, y, r, color=None):
        pass


def _segment_box_distance(a, b, box):
    """Distance between segment ab and an axis-aligned box (0 when they touch)."""
    x0, y0, x1, y1 = box

    def point_box(px, py):
        dx = max(x0 - px, 0, px - x1)
        dy = max(y0 - py, 0, py - y1)
        return math.hypot(dx, dy)

    best = min(point_box(*a), point_box(*b))
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for c in corners:
        best = min(best, _point_segment(c, a, b))
    for p, q in zip(corners, corners[1:] + corners[:1]):
        if _intersects(a, b, p, q):
            return 0.0
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1:
        return 0.0
    return best


def _point_segment(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((p[0]-ax)*dx + (p[1]-ay)*dy) / (dx*dx + dy*dy)))
    return math.hypot(p[0] - ax - t*dx, p[1] - ay - t*dy)


def _intersects(p1, p2, p3, p4):
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    d1, d2 = cross(p3, p4, p1), cross(p3, p4, p2)
    d3, d4 = cross(p1, p2, p3), cross(p1, p2, p4)
    return d1*d2 < 0 and d3*d4 < 0


def _inside(point, polygon):
    x, y = point
    inside = False
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay)*(bx - ax)/(by - ay):
            inside = not inside
    return inside


def _edge_distance(box, polygon):
    x0, y0, x1, y1 = box
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if not all(_inside(c, polygon) for c in corners):
        return -1.0
    return min(_segment_box_distance(a, b, box) for a, b in zip(polygon, polygon[1:] + polygon[:1]))


def dial_ticks(c):
    """Every tick stroke of a knob or selector: (start, end, width)."""
    x, y = c["pos"]
    r = body_radius(c)
    return [(radial(x, y, a, r + 3), radial(x, y, a, r + (8 if major else 6)),
             1.35 if major else .95) for a, _, major in dial_marks(c)]


def scale_numerals(c):
    """Ink boxes of a dial's printed scale values (everything legends() prints but the caption)."""
    pen = Recorder()
    legends(pen, c)
    return [(value, box) for value, box in pen.texts if value != c["label"]]


def _box_gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def printed_text(controls=CONTROLS):
    """Every caption the upper face prints: (owner, value, box)."""
    from layout import artwork
    pen = Recorder()
    artwork(pen)
    texts = [("artwork", value, box) for value, box in pen.texts]
    for c in controls:
        pen = Recorder()
        legends(pen, c)
        texts += [(c["id"], value, box) for value, box in pen.texts]
    return texts


def problems(controls=CONTROLS):
    plates = dict(plate_shapes())
    ticks = {c["id"]: dial_ticks(c) for c in controls if c["kind"] in ("knob", "selector")}
    texts = printed_text(controls)
    found = []
    for c in controls:
        if c["kind"] != "knob" or c.get("dial") == "mix":
            continue
        for value, box in scale_numerals(c):
            edge = _edge_distance(box, plates[c["surface"]])
            if edge < EDGE_GAP:
                found.append((c["id"], value, "plate edge", round(edge, 2)))
            for other, strokes in ticks.items():
                for a, b, width in strokes:
                    gap = _segment_box_distance(a, b, box) - width/2
                    if gap < TICK_GAP:
                        found.append((c["id"], value, f"tick of {other}", round(gap, 2)))
                        break
            for owner, text, other in texts:
                if other != box and _box_gap(box, other) < TEXT_GAP:
                    found.append((c["id"], value, f"text {text!r} of {owner}",
                                  round(_box_gap(box, other), 2)))
    return found


if __name__ == "__main__":
    for row in problems():
        print(*row)
