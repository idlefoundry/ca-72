"""Shared Stage 1 drawing. Run with Python for the flat proof, or import from Blender."""

import json
import math
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "design/manifest.json").read_text())
W, H = MANIFEST["width"], MANIFEST["height"]
CONTROLS = MANIFEST["controls"]
BY_ID = {c["id"]: c for c in CONTROLS}

INK = "#172e35"
PAPER = "#f0dfbc"
RAIL = "#273437"
IVORY = "#e3d6b1"
PLATES = {
    "header": "#d5c8a9", "utility": "#c8bfaa", "performance": "#c8bfaa",
    "oscillators": "#dfb16d", "mixer": "#d38b78", "filter": "#78afc0",
    "amplifier": "#a3bbb3", "output": "#85aab8",
}
CAPTIONS = {
    "performance": (124, "PERFORMANCE"),
    "oscillators": (365, "OSCILLATORS"),
    "mixer": (642, "MIXER"),
    "filter": (928, "LADDER FILTER"),
    "amplifier": (1195, "LOUDNESS AMP"),
    "output": (1393, "OUTPUT"),
}
JOINS = [(218, 303, 0), (512, 320, 32), (775, 337, 28),
         (1080, 299, 30), (1310, 285, -26), (1479, 303, 0)]
WAVES = [
    [(-1, .7), (0, -.7), (1, .7)],
    [(-1, .7), (.25, -.7), (.25, 0), (1, .7)],
    [(-1, .7), (1, -.7), (1, .7)],
    [(-1, .7), (-1, -.7), (0, -.7), (0, .7), (1, .7)],
    [(-1, .7), (-1, -.7), (.5, -.7), (.5, .7), (1, .7)],
    [(-1, .7), (-1, -.7), (-.5, -.7), (-.5, .7), (1, .7)],
]


def rectangle(x, y, w, h):
    return [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]


def seam(x, y, depth, gap):
    if not depth:
        return [(x + gap, 106), (x + gap, 612)]
    # The narrow stem and rounded head of a jigsaw joint in the stamped sheet.
    profile = [(0, -42), (.015, -36), (.12, -30), (.38, -28), (.61, -31),
               (.81, -29), (.95, -20), (1, -9), (1, 9), (.95, 20), (.81, 29),
               (.61, 31), (.38, 28), (.12, 30), (.015, 36), (0, 42)]
    return ([(x + gap, 106)]
            + [(x + dx*depth + gap, y + dy) for dx, dy in profile]
            + [(x + gap, 612)])


def plate_shapes():
    yield "header", rectangle(21, 20, 1458, 72)
    yield "performance", rectangle(21, 106, 191, 506)
    for name, left, right in zip(list(CAPTIONS)[1:], JOINS, JOINS[1:]):
        yield name, seam(*right, -2) + list(reversed(seam(*left, 2)))
    yield "utility", rectangle(21, 626, 1458, 99)


def dial_marks(c):
    if c["kind"] == "selector":
        angles = [-83.75, -50.25, -16.75, 16.75, 50.25, 83.75]
        return [(a, i, True) for i, a in enumerate(angles)]
    if c["dial"] == "time":
        labels = {-120: ".01", -90: ".2", -30: ".6", 30: "1", 67: "5", 108: "10"}
        angles = [-150, -120, -105, -90, -60, -30, 0, 30, 49, 67, 86, 108, 148]
        return [(a, labels.get(a, ""), a in labels) for a in angles]
    values = {
        "mix": {0: "OSC 3", 10: "NOISE"},
        "tune": {0: "−2", 5: "0", 10: "+2"},
        "cutoff": {0: "−4", 5: "0", 10: "+4"},
        "freq": {0: "−7", 10: "+7"},
        "ten": {0: "0", 5: "5", 10: "10"},
    }[c["dial"]]
    return [(-150 + 30*i, values.get(i, ""), i in values) for i in range(11)]


def radial(x, y, angle, r):
    a = math.radians(angle)
    return x + math.sin(a)*r, y - math.cos(a)*r


def body_radius(c):
    if c["kind"] == "selector":
        return 22
    if c["id"] in ("cutoff", "volume") or c.get("dial") == "freq":
        return 25
    return 20 if c["surface"] == "mixer" else 22


def switch_size(c):
    w, h = c["hit"]
    if c["id"] in ("noise_type", "bypass"):
        return min(w - 6, 23), h - 11
    return w - 9, h - 7


def arrow(pen, points, *, width=2, size=7):
    pen.line(points, width)
    x, y = points[-1]
    a, b = points[-2]
    d = math.hypot(x-a, y-b)
    u, v = (x-a)/d, (y-b)/d
    pen.poly([(x, y), (x-size*u+size*.55*v, y-size*v-size*.55*u),
              (x-size*u-size*.55*v, y-size*v+size*.55*u)])


def dotted(pen, x1, x2, y, step=9):
    for x in range(x1, x2, step):
        pen.line([(x, y), (min(x+4, x2), y)], 1.3)


def artwork(pen):
    # Main signal bus and input branches. Keep ink clear of hardware and titles.
    for cx, caption in CAPTIONS.values():
        pen.text(cx, 134, caption, 19, title=True)
    pen.line([(33, 154), (201, 154)], 1.2)
    pen.line([(239, 154), (1459, 154)], 2)
    for x in [513, 775, 1080, 1310, 1459]:
        arrow(pen, [(x-17, 154), (x+7, 154)], width=1.7, size=9)
    for x in [247, 645, 928, 1195, 1393]:
        pen.circle(x, 154, 4.3)
    for y in [221, 370, 519]:
        pen.line([(238, y), (249, y)], 1.5)
        pen.circle(238, y, 2.5)
    pen.line([(238, 154), (238, 519)], 1.5)
    for i, y in enumerate([177, 325, 474], 1):
        pen.text(376, y, f"OSC {i}", 13, title=True)
    for y in [306, 455]:
        pen.line([(243, y), (505, y)], 1)
    # Mixer inputs feed a common trunk that meets the main bus.
    pen.line([(760, 154), (760, 530)], 1.5)
    for y in [218, 296, 374, 452, 530]:
        arrow(pen, [(751, y), (760, y)], width=1.25, size=4.2)
    pen.text(603, 546, "SIDECHAIN", 9, align="right")
    # Filter and amp contours, with legible area titles.
    for x1, x2, y, caption in [(807, 1048, 333, "FILTER CONTOUR"),
                                 (1104, 1287, 318, "LOUDNESS CONTOUR"),
                                 (807, 1048, 482, "FILTER CONTROL")]:
        pen.line([(x1, y), (x2, y)], 1.2)
        pen.text((x1+x2)/2, y+14, caption, 12, title=True)
    pen.line([(1125, 268), (1139, 268), (1168, 197), (1218, 231),
              (1247, 231), (1268, 268)], 2)
    for x, y in [(1139, 268), (1168, 197), (1218, 231), (1247, 231)]:
        pen.circle(x, y, 3.6)
    pen.text(1195, 289, "ATTACK • DECAY • SUSTAIN", 11)
    # The delayed return is intentionally separate from the forward route.
    pen.line([(1273, 548), (1286, 548), (1286, 598)], 1.5)
    dotted(pen, 616, 1286, 598)
    arrow(pen, [(616, 598), (616, 552)], width=1.4, size=7)
    pen.text(960, 582, "PHONES RETURN TO EXTERNAL INPUT", 10)
    pen.text(1393, 477, "PLAY", 11)
    # Header identity and cartographic key to the two printed routes.
    pen.text(373, 54, "LIGNE CLAIRE", 31, title=True, align="left")
    pen.text(644, 54, "EXPLORER", 21, title=True, align="left")
    pen.line([(369, 74), (753, 74)], 1.2)
    pen.line([(820, 34), (820, 77)], 1.2)
    arrow(pen, [(865, 46), (911, 46)], width=2.0, size=7)
    pen.text(925, 47, "AUDIO PATH", 13, align="left")
    dotted(pen, 865, 909, 67)
    pen.text(925, 67, "FEEDBACK", 13, align="left")
    pen.text(1410, 56, "IDLE FOUNDRY", 14, title=True)
    pen.text(48, 704, "VOICE & CHARACTER", 12, title=True, align="left")
    for x in [217, 706, 1064]:
        pen.line([(x, 642), (x, 708)], 1.1)


def legends(pen, c):
    x, y = c["pos"]
    kind, label = c["kind"], c["label"]
    if kind in ("selector", "knob"):
        r = body_radius(c)
        sel = kind == "selector"
        for a, tag, major in dial_marks(c):
            a0 = radial(x, y, a, r + 3)
            p1 = radial(x, y, a, r + (8 if major else 6))
            pen.line([a0, p1], 1.35 if major else .95)
            tx, ty = radial(x, y, a, r + (17 if sel else (12 if c["dial"] == "time" else 14)))
            if sel and c["id"].endswith("waveform"):
                pts = WAVES[tag]
                if tag == 1 and c["id"].startswith("osc3"):
                    pts = [(-1, .7), (-1, -.7), (1, .7)]
                pen.line([(tx + 4.8*px, ty + 3.7*py) for px, py in pts], 1)
            elif sel:
                pen.text(tx, ty, c["states"][tag], 8.5)
            elif tag:
                pen.text(tx, ty, tag, 8.4 if c["dial"] == "mix" else 9)
        if c["surface"] == "mixer":
            pen.text(603, y, label, 15, align="right")
        else:
            gap = 15 if sel else (19 if c.get("dial") == "freq" else 21)
            pen.text(x, y + r + gap, label, 12.5)
    elif kind == "rocker" and label:
        if c["id"] == "noise_type":
            pen.text(x-20, y-9, "W", 9)
            pen.text(x-20, y+9, "P", 9)
        else:
            _, h = switch_size(c)
            down = c["id"] in ("bypass", "osc3_control")
            pen.text(x, y + (1 if down else -1)*(h/2+15), label, 12)
    elif kind == "wheel":
        pen.text(x, y+59, label, 12)
    elif kind == "lamp" and label:
        pen.text(x-17, y, label, 11, align="right")
    elif kind == "jack" and label:
        pen.text(x, y+30, label, 11)
    elif kind in ("readout", "slider") and label:
        pen.text(x, y-27, label, 11)


class Svg:
    def __init__(self):
        self.parts = []
        self.fill = INK

    def poly(self, points, color=None):
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(f'<polygon points="{coords}" fill="{color or self.fill}"/>')

    def line(self, points, width, color=None):
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color or self.fill}" '
                          f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')

    def text(self, x, y, value, size, *, title=False, align="middle", color=None):
        anchor = {"middle": "middle", "left": "start", "right": "end"}[align]
        transform = f' transform="translate({x} {y}) skewX(-9) translate({-x} {-y})"' if title else ""
        weight = 700 if title else 600
        self.parts.append(f'<text x="{x:.2f}" y="{y+size*.35:.2f}" text-anchor="{anchor}" '
                          f'font-size="{size}" font-weight="{weight}" fill="{color or self.fill}"'
                          f'{transform}>{escape(str(value))}</text>')

    def circle(self, x, y, r, color=None):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color or self.fill}"/>')

    def write(self, path, height):
        header = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
                  f'viewBox="0 0 {W} {height}" font-family="TeX Gyre Adventor, DejaVu Sans, sans-serif">')
        path.write_text(header + "\n" + "\n".join(self.parts) + "\n</svg>\n")


def svg_fixture(pen, c):
    x, y = c["pos"]
    kind, value = c["kind"], c["sample"]
    if kind in ("knob", "selector"):
        radius = body_radius(c)
        pen.circle(x, y, radius, RAIL)
        pen.circle(x, y, radius-4, IVORY)
        angle = -150 + value*300
        if kind == "selector":
            angle = dial_marks(c)[round(value*5)][0]
        pen.line([radial(x,y,angle,radius-12), radial(x,y,angle,radius-2)], 3)
    elif kind in ("rocker", "button", "wheel", "slider", "readout", "badge"):
        if kind == "rocker":
            w, h = switch_size(c)
        else:
            w, h = {"button": (26,25), "wheel": (45,91), "slider": (183,10),
                    "readout": (55,28), "badge": (280,57)}[kind]
        if c["id"] == "voice_capacity":
            w = 201
        pen.poly(rectangle(x-w/2,y-h/2,w,h))
        if kind == "rocker":
            if h > w:
                pen.poly(rectangle(x-w/2+2,y-h/2+2 if value else y+1,w-4,h/2-3), IVORY)
            else:
                pen.poly(rectangle(x+1 if value else x-w/2+2,y-h/2+2,w/2-3,h-4), IVORY)
        elif kind == "wheel":
            for v in range(-32,33,8):
                pen.line([(x-19,y+v),(x+19,y+v)], 2.5, "#8b8c7b")
        elif kind == "slider":
            pen.poly(rectangle(x + (value-.5)*166 - 7,y-10,14,20), IVORY)
        elif kind in ("button", "badge", "readout"):
            txt = c["label"] if kind != "readout" else value
            pen.text(x,y,txt,36 if kind == "badge" else 15,title=kind=="badge",color=PAPER)
    elif kind in ("lamp","jack"):
        pen.circle(x,y,11)
        pen.circle(x,y,6.6,("#d28b3e" if value else "#574239") if kind=="lamp" else "#0a171a")
    elif kind == "grip":
        for d in [0,6,12]:
            pen.line([(x+d-9,y+7), (x+10,y+d-12)], 1.7)


def proof(out):
    pen = Svg()
    pen.poly(rectangle(0,0,W,H), RAIL)
    for name, poly in plate_shapes():
        pen.poly(poly, PLATES[name])
    artwork(pen)
    for c in CONTROLS:
        legends(pen, c)
        svg_fixture(pen, c)
    pen.poly(rectangle(0,H,W,90), "#e7e1d2")
    pen.text(22, H+25, "EDITOR STATES", 15, title=True, align="left")
    previews = [(372, "nameplate", {"label": "Model DEEZ"}),
                (645, "voice_capacity", {"sample": "Expect dropouts"}),
                (846, "power_lamp", {"sample": 0}),
                (1131, "value_tip", {"label": "CUTOFF FREQUENCY: −0.50"})]
    for x, id, overrides in previews:
        c = BY_ID[id] | overrides | {"pos": [x, H+48]}
        if id == "value_tip":
            pen.poly(rectangle(x-128,H+32,256,33))
            pen.text(x,H+48,c["label"],14,color=PAPER)
        else:
            svg_fixture(pen, c)
        pen.text(x, H+79, {"nameplate":"REVERSE OF BADGE","voice_capacity":"CAPACITY WARNING",
                          "power_lamp":"POWER OFF","value_tip":"PARAMETER READOUT"}[id], 10)
    pen.write(out, H+90)


if __name__ == "__main__":
    proof(Path(sys.argv[1]))
