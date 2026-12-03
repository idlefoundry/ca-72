"""Shared Stage 1 drawing. Run with Python for the flat proof, or import from Blender."""

import math
import sys
from html import escape
from pathlib import Path

from placement import ROOT, H, W, RAIL_TOP, upper_controls

CONTROLS = upper_controls()
BY_ID = {c["id"]: c for c in CONTROLS}

INK = "#172e35"
PAPER = "#f0dfbc"
RAIL = "#273437"
IVORY = "#e3d6b1"
ENAMEL = "#beb19a"
PLATES = dict.fromkeys(("header","utility","performance","oscillators","mixer","filter","amplifier","output"), ENAMEL)
ACCENTS = ("#8d5022", "#a04030", "#205a71", "#24484b", "#24484b")
CAPTIONS = {
    "performance": (124, "PERFORMANCE"),
    "oscillators": (365, "OSCILLATORS"),
    "mixer": (642, "MIXER"),
    "filter": (928, "LADDER FILTER"),
    "amplifier": (1195, "LOUDNESS AMP"),
    "output": (1393, "OUTPUT"),
}
JOINS = [(218, 303, 0), (512, 320, 32), (775, 337, 28),
         (1080, 299, 30), (1318, 285, -26), (1479, 303, 0)]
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
        return [(x + gap, 106), (x + gap, 644)]
    # The narrow stem and rounded head of a jigsaw joint in the stamped sheet.
    profile = [(0, -42), (.015, -36), (.12, -30), (.38, -28), (.61, -31),
               (.81, -29), (.95, -20), (1, -9), (1, 9), (.95, 20), (.81, 29),
               (.61, 31), (.38, 28), (.12, 30), (.015, 36), (0, 42)]
    return ([(x + gap, 106)]
            + [(x + dx*depth + gap, y + dy) for dx, dy in profile]
            + [(x + gap, 644)])


def plate_shapes():
    yield "header", rectangle(21, 20, 1458, 72)
    yield "performance", rectangle(21, 106, 191, 538)
    for name, left, right in zip(list(CAPTIONS)[1:], JOINS, JOINS[1:]):
        yield name, seam(*right, -2) + list(reversed(seam(*left, 2)))
    yield "utility", rectangle(21, RAIL_TOP, 1458, 90)


def dial_marks(c):
    if c["kind"] == "selector":
        angles = [-83.75 + 167.5*i/(len(c["states"])-1) for i in range(len(c["states"]))]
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


# URW Gothic Demi digit ink in em: (left, right, advance, top, bottom) from the cap line.
# The time-scale numerals are placed from these boxes; clearance.py checks them against the font.
DEMI_DIGITS = {
    ".": (.072, .205, .28, .611, .739), "0": (.03, .525, .56, -.013, .752),
    "1": (.153, .379, .56, 0, .739), "2": (.034, .52, .56, -.013, .739),
    "3": (.015, .518, .56, -.013, .752), "4": (0, .53, .56, 0, .739),
    "5": (.012, .52, .56, 0, .752), "6": (.021, .533, .56, 0, .752),
    "7": (.065, .5, .56, 0, .739), "8": (.031, .523, .56, -.013, .752),
    "9": (.022, .532, .56, -.013, .739),
}
TEXT_EM = 1.52 * .7344     # rendered ink per drawing size: hero.py's 1.52 x Blender's 0.7344 em
TICK_END = 8               # a major tick reaches r + 8
SCALE_GAP = 2.0            # from the tick axis: about 1.3 of paper past the stroke edge


def numeral_ink(value, size):
    """Ink box of a centred numeral relative to its anchor, as Blender sets it."""
    em, pen, boxes = TEXT_EM*size, -sum(DEMI_DIGITS[ch][2] for ch in value)/2, []
    for ch in value:
        left, right, advance, top, bottom = DEMI_DIGITS[ch]
        boxes.append((pen + left, pen + right, top, bottom))
        pen += advance
    height = max(b[3] for b in boxes) - min(b[2] for b in boxes)
    return (min(b[0] for b in boxes)*em, -height*em/2, max(b[1] for b in boxes)*em, height*em/2)


def scale_anchor(x, y, angle, r, value, size):
    """Anchor that sets a numeral's ink just past its tick, on the tick's ray."""
    x0, y0, x1, y1 = numeral_ink(value, size)
    a = math.radians(angle)
    reach = abs(math.sin(a))*(x1 - x0)/2 + abs(math.cos(a))*(y1 - y0)/2
    cx, cy = radial(x, y, angle, r + TICK_END + SCALE_GAP + reach)
    return cx - (x0 + x1)/2, cy


def body_radius(c):
    if "radius" in c:
        return c["radius"]
    if c["kind"] == "selector":
        return 22
    if c["id"] in ("cutoff", "volume") or c.get("dial") == "freq":
        return 25
    return 20 if c["surface"] == "mixer" else 22


def switch_size(c):
    w, h = c["hit"]
    if c["id"] in ("noise_type", "power"):
        return min(w - 6, 23), h - 11
    return w - 9, h - 7


def arrow(pen, points, *, width=2, size=7, color=None):
    pen.line(points, width, color)
    x, y = points[-1]
    a, b = points[-2]
    d = math.hypot(x-a, y-b)
    u, v = (x-a)/d, (y-b)/d
    pen.poly([(x, y), (x-size*u+size*.55*v, y-size*v-size*.55*u),
              (x-size*u-size*.55*v, y-size*v+size*.55*u)], color)


def dotted(pen, x1, x2, y, step=9):
    for x in range(x1, x2, step):
        pen.line([(x, y), (min(x+4, x2), y)], 1.3)


def artwork(pen):
    # Main signal bus and input branches. Keep ink clear of hardware and titles.
    for i, (cx, caption) in enumerate(CAPTIONS.values()):
        pen.text(cx, 134, caption, 19, title=True, color=ACCENTS[i-1] if i else None)
    pen.line([(33, 154), (201, 154)], 1.2)
    for a, b, tint in zip([239,512,775,1080,1318], [512,775,1080,1318,1459], ACCENTS):
        pen.line([(a,154), (b,154)], 2.6, tint)
        arrow(pen, [(b-17,154),(b+7,154)], width=2, size=9, color=tint)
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
    pen.circle(760,154,3.4,ACCENTS[1])
    for y in [218, 296, 374, 452, 530]:
        arrow(pen, [(751, y), (760, y)], width=1.25, size=4.2)
    pen.text(603, 546, "SIDECHAIN", 9, align="right")
    # Filter and amp contours, with legible area titles.
    for x1, x2, y, caption in [(807, 1048, 367, "FILTER CONTOUR"),
                                 (1116, 1290, 318, "LOUDNESS CONTOUR"),
                                 (807, 1048, 482, "FILTER CONTROL")]:
        pen.line([(x1, y), (x2, y)], 1.2)
        pen.text((x1+x2)/2, y+14, caption, 12, title=True)
    pen.line([(1125, 268), (1139, 268), (1168, 197), (1218, 231),
              (1247, 231), (1268, 268)], 2)
    for x, y in [(1139, 268), (1168, 197), (1218, 231), (1247, 231)]:
        pen.circle(x, y, 3.6)
    pen.text(1199, 289, "ATTACK • DECAY • SUSTAIN", 11)
    # The delayed return is intentionally separate from the forward route.
    pen.line([(1273, 548), (1286, 548), (1286, 606)], 1.5)
    dotted(pen, 616, 1286, 606)
    arrow(pen, [(616, 606), (616, 552)], width=1.4, size=7)
    pen.text(960, 582, "PHONES RETURN TO EXTERNAL INPUT", 10)
    # Header identity and cartographic key to the two printed routes.
    pen.text(373, 54, "LIGNE CLAIRE", 31, title=True, align="left")
    pen.text(644, 54, "EXPLORER", 21, title=True, align="left")
    pen.line([(369, 74), (753, 74)], 1.2)
    pen.line([(820, 34), (820, 77)], 1.2)
    arrow(pen, [(865, 46), (911, 46)], width=2.0, size=7)
    pen.text(925, 47, "AUDIO PATH", 13, align="left")
    dotted(pen, 865, 909, 67)
    pen.text(925, 67, "FEEDBACK", 13, align="left")
    # Baked ink illustration: flat land bands bounded with the same contour as the bus.
    landscape = [
        ([(1120,73),(1150,68),(1181,39),(1202,39),(1221,57),(1245,58),
          (1261,50),(1280,66),(1328,73),(1328,79),(1120,79)],"#d5a167"),
        ([(1131,74),(1165,69),(1190,56),(1205,56),(1226,70),(1252,66),
          (1264,60),(1287,72),(1326,75),(1326,79),(1131,79)],"#b56a59"),
    ]
    for silhouette, fill in landscape:
        pen.poly(silhouette,fill)
        pen.line(silhouette+[silhouette[0]],1.3)
    pen.circle(1293,42,8,"#6f9dad")
    pen.line([(1286,46),(1292,41),(1299,39)],1.2)
    for i in range(9):
        px=1188+i*12
        py=36 - 10*math.sin(i/8*math.pi)
        pen.line([(px,py),(px+4,py-.75)],1.1,ACCENTS[2])
    pen.text(126,488,"VELOCITY",11)
    pen.text(1410, 56, "IDLE FOUNDRY", 14, title=True)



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
            elif tag and c["dial"] == "time":
                pen.text(*scale_anchor(x, y, a, r, tag, 9), tag, 9)
            elif tag:
                pen.text(tx, ty, tag, 8.4 if c["dial"] == "mix" else 9)
        if c["surface"] == "mixer":
            pen.text(603, y, label, 15, align="right")
        else:
            gap = 15 if sel else (19 if c.get("dial") == "freq" else 21)
            pen.text(x, y + r + gap, label, 12.5)
    elif c["id"] == "note_priority":
        pen.text(x,y-26,"PRIORITY",11)
        pen.text(x,y-13,"LAST",8)
        pen.text(x-29,y+15,"LOW",8)
        pen.text(x+29,y+15,"HIGH",8)
    elif c["id"] == "quality":
        pen.text(x+10,y-31,"QUALITY",12)
        for dy,state in [(-14,"ULTRA"),(0,"HI"),(14,"LO")]:
            pen.text(x+15,y+dy,state,9,align="left")
    elif kind in ("rocker","toggle") and label:
        if c["id"] == "noise_type":
            pen.text(x-20, y-9, "W", 9)
            pen.text(x-20, y+9, "P", 9)
        else:
            _, h = switch_size(c)
            down = c["id"] in ("power", "osc3_control")
            pen.text(x, y + (1 if down else -1)*(h/2+15), label, 12)
            if c["id"] in ("glide_on","decay_on","retrigger"):
                pen.text(x+30,y,"ON",8.5)
    elif kind == "wheel":
        pen.text(x, y+59, label, 12)
    elif kind == "lamp" and label and c["id"] != "quality_indicator":
        pen.text(x-17, y, label, 11, align="right")
    elif kind == "jack" and label:
        pen.text(x, y+30, label, 11)
    elif kind in ("readout", "slider") and label and not c.get("rail"):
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
                  f'viewBox="0 0 {W} {height}" font-family="URW Gothic, DejaVu Sans, sans-serif">')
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
            angle = dial_marks(c)[round(value*(len(c["states"])-1))][0]
        pen.line([radial(x,y,angle,radius-12), radial(x,y,angle,radius-2)], 3)
    elif kind in ("rocker", "toggle", "button", "wheel", "slider", "readout", "badge"):
        if kind == "rocker":
            w, h = switch_size(c)
        else:
            w, h = {"button": (26,25), "wheel": (45,91), "slider": (183,10),
                    "readout": (55,28), "badge": (280,57), "toggle": (33,22)}[kind]
        if c.get("rail") or kind == "button" or (c.get("page") and kind == "readout"):
            w,h = c["hit"][0]-4, c["hit"][1]-4
        if kind == "toggle":
            w,h = c["hit"]

        pen.poly(rectangle(x-w/2,y-h/2,w,h))
        if kind == "rocker":
            if h > w:
                pen.poly(rectangle(x-w/2+2,y-h/2+2 if value else y+1,w-4,h/2-3), IVORY)
            else:
                pen.poly(rectangle(x+1 if value else x-w/2+2,y-h/2+2,w/2-3,h-4), IVORY)
        elif kind == "toggle":
            pen.circle(x,y,7,IVORY)
        elif kind == "wheel":
            for v in range(-32,33,8):
                pen.line([(x-19,y+v),(x+19,y+v)], 2.5, "#8b8c7b")
        elif kind == "slider":
            pen.poly(rectangle(x + (value-.5)*166 - 7,y-10,14,20), IVORY)
        elif kind in ("button", "badge", "readout"):
            txt = c["label"] if kind != "readout" else value
            pen.text(x,y,txt,36 if kind == "badge" else (9 if w<55 else 15),title=kind=="badge",color=PAPER)
    elif kind in ("lamp","jack"):
        pen.circle(x,y,c.get("radius",11))
        pen.circle(x,y,c.get("radius",11)*.6,("#d28b3e" if value else "#574239") if kind=="lamp" else "#0a171a")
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
    pen.poly(rectangle(0,H,W,106), "#e7e1d2")
    pen.text(22, H+25, "EDITOR STATES", 15, title=True, align="left")
    previews = [(372, "nameplate", {"label": "Model DEEZ"}),
                (846, "power_lamp", {"sample": 0}),
                (1131, "value_tip", {"label": "CUTOFF FREQUENCY: −0.50"})]
    for x, id, overrides in previews:
        c = BY_ID.get(id, {}) | overrides | {"pos": [x, H+48]}
        if id == "value_tip":
            pen.poly(rectangle(x-128,H+32,256,33))
            pen.text(x,H+48,c["label"],14,color=PAPER)
        else:
            svg_fixture(pen, c)
        pen.text(x, H+90, {"nameplate":"REVERSE OF BADGE","voice_capacity":"CAPACITY WARNING",
                          "power_lamp":"POWER OFF","value_tip":"PARAMETER READOUT"}[id], 10)
    pen.write(out, H+106)


def page_proofs(folder):
    from pages import BAY, RENDER, page_controls, page_ink, page_name, trace_points

    folder.mkdir(parents=True, exist_ok=True)
    for page, controls in page_controls().items():
        pen = Svg()
        attached = page in RENDER
        if attached:
            pen.poly(rectangle(0,0,W,H+BAY),RAIL)
            for name,outline in plate_shapes():
                pen.poly(outline,PLATES[name])
            artwork(pen)
            for c in CONTROLS:
                legends(pen,c)
                svg_fixture(pen,c)
            pen.parts.append(f'<g transform="translate(0,{H})">')
            pen.poly(rectangle(21,8,W-42,BAY-16),ENAMEL)
            page_ink(pen,page,controls)
        else:
            pen.poly(rectangle(0,0,W,H),RAIL)
            pen.poly(rectangle(31,32,W-62,H-64),ENAMEL)
            pen.text(58,78,page_name(page),29,title=True,align="left")
            pen.line([(56,110),(W-56,110)],1.6,ACCENTS[2])
        for c in controls:
            x,y = c["pos"]
            w,h = c["hit"]
            kind = c["kind"]
            if kind in ("white_key","black_key"):
                poly = c.get("polygon", rectangle(x-w/2+1,y-h/2,w-2,h))
                pen.poly(poly,INK if kind=="black_key" else IVORY)
                continue
            if kind in ("knob","selector"):
                r = body_radius(c)
                pen.circle(x,y,r,INK)
                pen.circle(x,y,r-3,IVORY)
                pen.line([(x,y-r+5),(x,y-r+10)],1.7)
                pen.text(x,y+r+14,c["label"],9)
                continue
            if kind=="readout" and not c["sample"]:
                h=min(h,86)
                pen.poly(rectangle(x-w/2,y-h/2,w,h),INK)
                pen.line(trace_points(x,y,w,h,c["id"]=="exp.response"),1.2,PAPER)
                pen.text(x,y-h/2-7,c["label"],8)
                continue
            svg_fixture(pen,c)
        if attached:
            pen.parts.append("</g>")
        pen.write(folder/f"{page}.svg",H+BAY if attached else H)


if __name__ == "__main__":
    proof(Path(sys.argv[1]))
    if len(sys.argv)>2:
        page_proofs(Path(sys.argv[2]))
