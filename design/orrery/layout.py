"""Shared 2400 × 1550 layout, ink and component footprints for the concept."""
from html import escape
from itertools import combinations
from math import atan2, cos, hypot, radians, sin
from pathlib import Path
import sys
import tomllib

DESIGN = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 2400, 1550
CENTER = (792, 710)
RADIUS = 642
SIDE = (1410, 65, 2355, 1352)
STRIP = (47, 1380, 2355, 1527)
LIP = (47, 58, 2355, 1527)
COLORS = {
    "ivory": "#efe1c5",
    "brass": "#d9b775",
    "dim": "#95a8ab",
    "muted": "#5e777c",
}
CONTROLS = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
BY_ID = {control["id"]: control for control in CONTROLS}
INK = []


def text(value, x, y, size=22, tone="ivory", font="bold"):
    INK.append(("text", value, x, y, size, tone, font))


def line(points, tone="brass", width=2):
    INK.append(("line", tuple(points), tone, width))


def arc(x, y, r, start=0, end=360, tone="brass", width=2):
    steps = max(8, int(abs(end - start) / 2))
    line([polar(x, y, r, start + (end - start) * i / steps)
          for i in range(steps + 1)], tone, width)


def polar(x, y, r, deg):
    angle = radians(deg)
    return x + r * sin(angle), y - r * cos(angle)


def curve(*points):
    """A start point followed by a sequence of cubic control points."""
    if (len(points) - 1) % 3:
        raise ValueError(points)
    result = [points[0]]
    for k in range(0, len(points) - 1, 3):
        a, b, c, d = points[k:k+4]
        for i in range(1, 25):
            t = i / 24
            u = 1 - t
            result.append(tuple(u**3 * a[j] + 3*u*u*t*b[j] + 3*u*t*t*c[j] + t**3*d[j]
                                for j in range(2)))
    return result


def route(points, *, arrow=True, signal=True, width=None):
    tone = "brass" if signal else "dim"
    if signal:
        line(points, tone, width or 4.0)
    else:
        # Even spacing along every straight or sampled curved segment.
        distance = 0.0
        for a, b in zip(points, points[1:]):
            length = hypot(b[0] - a[0], b[1] - a[1])
            cursor = 0.0
            while cursor < length:
                phase = distance % 20.0
                end = min(length, cursor + (10.0 - phase if phase < 10.0 else 20.0 - phase))
                if end <= cursor + 1e-7:
                    end = min(length, cursor + 1e-6)
                if phase < 10.0 - 1e-7:
                    line([tuple(a[j] + (b[j] - a[j]) * t / length for j in range(2))
                          for t in (cursor, end)], tone, width or 2.2)
                distance += end - cursor
                cursor = end
    if arrow:
        x, y = points[-1]
        a, b = points[-2]
        direction = atan2(y - b, x - a)
        line([(x - 16*cos(direction - .52), y - 16*sin(direction - .52)), (x, y),
              (x - 16*cos(direction + .52), y - 16*sin(direction + .52))], tone, width or 4)


# Concentric chapter rings and the dial divisions are quieter than the audio inlay.
for radius in (589, 608, 619):
    arc(*CENTER, radius, tone="muted", width=1)
for degree in range(0, 360, 3):
    line([polar(*CENTER, 617, degree), polar(*CENTER, 599 if degree % 15 == 0 else 611, degree)],
         "dim" if degree % 15 == 0 else "muted", 1.4)
for degree in range(0, 360, 30):
    if degree != 90:
        x, y = polar(*CENTER, 576, degree)
        text(str(degree), x, y, 13, "muted")

# Source groups orbit the upper circumference. Each arrow enters a level and switch pair.
for x, start, end in [(414, 533, 572), (792, 335, 375), (1180, 533, 572)]:
    route([(x, start), (x, end)])
for title, x, y in [("OSCILLATOR 1", 393, 375), ("OSCILLATOR 2", 792, 153),
                    ("OSCILLATOR 3", 1145, 277)]:
    text(title, x, y, 23 if title.endswith("3") else 30, "brass")
text("LEVEL", 733, 499, 19)
text("MIXER", 637, 406, 28, "brass")
text("MIX BUS", 585, 803, 19, "brass")

# One continuous brass curl. The shorter channel and aux branches join it at rivets.
bus = curve((792, 478), (711, 478), (547, 486), (577, 602),
            (518, 792), (551, 971), (721, 1015),
            (856, 1050), (1078, 997), (1047, 851),
            (1037, 804), (999, 791), (905, 781))
route(bus)
junctions = [min(bus, key=lambda p: hypot(p[0]-x, p[1]-y))
             for x, y in [(553, 702), (1037, 935), (567, 922), (676, 1000)]]
for points, junction in zip([
        ((459, 689), (472, 716), (508, 711)),
        ((1104, 688), (1131, 720), (1168, 891)),
        ((546, 882), (555, 897), (551, 924)),
        ((547, 1110), (579, 1125), (674, 1136), (689, 1109), (705, 1083), (702, 1039)),
], junctions):
    route(curve(*points, junction), arrow=False)
    arc(*junction, 6, tone="brass", width=3)

# The output leaves the filter along the radius. It continues below the loudness contour.
route([(916, 710), (1445, 710)])
route([(1456, 710), (1815, 710)])
route([(1826, 710), (2268, 710)])
text("VCA", 1560, 676, 33, "brass")
text("OUTPUT", 2045, 676, 33, "brass")
text("FILTER", 792, 650, 29, "brass")
text("LOUDNESS CONTOUR", 1682, 478, 25, "brass")
text("FILTER CONTOUR", 826, 1090, 25, "brass")
route([(1682, 638), (1682, 695)], signal=False)
route(curve((1997, 620), (1977, 652), (1828, 610), (1770, 695)), signal=False)
route(curve((953, 1105), (975, 1068), (1000, 1044), (1020, 1019)), signal=False, arrow=False)
# Cross the bus at a gap in the dashed control-voltage line.
route(curve((1028, 972), (1053, 947), (1016, 912), (935, 900)), signal=False)
for x in (661, 792, 923):
    route(curve((x, 584), (x, 605), (x, 616), (792 + (x-792)*.73, 625)), signal=False)

# The internal feedback control returns the per-voice VCA output into External Input.
route(curve((1762, 725), (1774, 829), (1728, 925), (1987, 988)), signal=False)
route(curve((2058, 1061), (2058, 1156), (2180, 1286), (1924, 1305),
            (1512, 1335), (917, 1293), (527, 1257),
            (299, 1236), (248, 1082), (351, 971)), signal=False)
text("INTERNAL RETURN", 1188, 1290, 18, "dim")
text("EXTERNAL INPUT", 402, 806, 25, "brass")
text("NOISE", 408, 981, 25, "brass")
text("TUNING & MODULATION", 1759, 302, 23, "brass")
text("PERFORMANCE", 1663, 984, 23, "brass")
text("Brass Orrery", 1840, 150, 64, "brass", "title")
text("POWER", 2214, 166, 22)

# Keep the switch and readout groups visually distinct without adding a second face material.
for y in (277, 448, 941):
    line([(1454, y), (2307, y)], "muted", 1.7)
for x in (1043, 1700):
    line([(x, 1408), (x, 1497)], "muted", 1.6)
text("VOICES", 363, 1457, 22, font="stock")
text("POLY", 173, 1457, 22, font="stock")
for x, label in [(1259, "ANALOG"), (1893, "SPREAD")]:
    text(label, x, 1418, 22, font="stock")
for x in (1564, 2198):
    text("OFF", x, 1457, 20, "dim", "stock")
text("MONO", 271, 1457, 19, "ivory", "stock")
text("CA-72", 1840, 224, 42, "ivory", "title")

DETENTS = (-83.75, -50.25, -16.75, 16.75, 50.25, 83.75)
SHAPES = [
    ((-8, 5), (0, -5), (8, 5)),
    ((-8, 5), (1, -5), (1, 0), (8, 5)),
    ((-8, 5), (8, -5), (8, 5)),
    ((-8, 5), (-8, -5), (0, -5), (0, 5), (8, 5)),
    ((-8, 5), (-8, -5), (-3, -5), (-3, 5), (8, 5)),
    ((-8, 5), (-8, -5), (-5, -5), (-5, 5), (8, 5)),
]
LEGEND_HITS = []
for control in CONTROLS:
    x, y = control["pos"]
    w, h = control["hit"]
    id, kind = control["id"], control["kind"]
    if kind == "selector":
        text(control["label"], x, y + 55, 21)
        for k, a in enumerate(DETENTS):
            line([polar(x, y, 45, a), polar(x, y, 51, a)], "dim")
            lx, ly = polar(x, y, 68, a)
            LEGEND_HITS.append((f"{id}.detent.{k}", lx, ly, 25.2, 19.6))
            if id.endswith("_range"):
                text(control["states"][k], lx, ly, 15)
            else:
                shape = SHAPES[k]
                if id == "osc3_waveform" and k == 1:
                    shape = ((-8, 5), (-8, -5), (8, 5))
                line([(lx + u, ly + v) for u, v in shape], "ivory", 2.2)
    elif kind == "knob":
        for n in range(11):
            a = -142 + n*28.4
            r = w/2 + 2
            line([polar(x, y, r, a), polar(x, y, r + (5 if n % 5 == 0 else 2), a)],
                 "dim", 1.8)
        if id != "osc2_volume":
            text(control["label"], x, y + w/2 + 16, 22 if id != "cutoff" else 21)
    elif kind == "switch" and control["surface"] != "strip" and id != "power":
        caption_y = y + h/2 + 17
        if id in ("osc3_control", "filter_mod", "keyboard_control_1", "keyboard_control_2"):
            caption_y = y - h/2 - 16
        text(control["label"], x, caption_y, 17 if id.startswith(("filter_", "keyboard_", "noise_")) else 21)
    elif kind == "wheel":
        text(control["label"], x, y + h/2 + 24, 18)
    elif kind == "socket" or id == "overload":
        text(control["label"], x, y + h/2 + 16, 19, "dim")
    elif kind in ("display", "button"):
        text(control["label"], x, y, 19 if id == "realtime_status" else 25,
             "dim" if id == "realtime_status" else "ivory", "stock")


def verify_layout():
    """Check all face footprints and selector subtargets at one common scale."""
    hits = [(c["id"], *c["pos"], *c["hit"]) for c in CONTROLS if c["surface"] != "overlay"]
    hits += LEGEND_HITS
    by_name = {hit[0]: hit for hit in hits}
    for name, x, y, w, h in hits:
        assert w > 0 and h > 0, name
        for px in (x-w/2, x+w/2):
            for py in (y-h/2, y+h/2):
                assert (hypot(px-CENTER[0], py-CENTER[1]) <= RADIUS or
                        SIDE[0] <= px <= SIDE[2] and SIDE[1] <= py <= SIDE[3] or
                        STRIP[0] <= px <= STRIP[2] and STRIP[1] <= py <= STRIP[3]), name
    for (a, x, y, w, h), (b, u, v, p, q) in combinations(hits, 2):
        if a.startswith(b + ".detent.") or b.startswith(a + ".detent."):
            # A selector's active shape is round. Compare that circle to its own legend.
            dial, mark = (by_name[b], by_name[a]) if ".detent." in a else (by_name[a], by_name[b])
            _, cx, cy, diameter, _ = dial
            _, lx, ly, lw, lh = mark
            assert hypot(max(0, abs(cx-lx)-lw/2), max(0, abs(cy-ly)-lh/2)) >= diameter/2, (a, b)
        else:
            assert abs(x-u) >= (w+p)/2 or abs(y-v) >= (h+q)/2, (a, b)
    print(f"Layout bounds and clearances passed for {len(hits)} face footprints, including {len(LEGEND_HITS)} selector legends.")


def proof(path, overlay=False):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">']

    def rect(x, y, w, h, fill, radius=0, stroke="none"):
        svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{fill}" '
                   f'rx="{radius}" stroke="{stroke}" stroke-width="2"/>')

    def circle(x, y, r, fill, stroke):
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def print_text(value, x, y, size, tone, font):
        family = "DejaVu Serif" if font == "title" else "DejaVu Sans"
        weight = "bold" if font == "bold" else "normal"
        svg.append(f'<text x="{x}" y="{y + size*.34}" font-family="{family}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{COLORS[tone]}" text-anchor="middle">{escape(value)}</text>')

    def plate(bounds, fill, radius=20):
        x0, y0, x1, y1 = bounds
        rect((x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0, fill, radius, "#886e47")

    rect(WIDTH/2, HEIGHT/2, WIDTH, HEIGHT, "#10171b")
    plate(LIP, "#131f26", 55)
    plate(SIDE, "#243744", 32)
    plate(STRIP, "#243744", 18)
    circle(*CENTER, RADIUS, "#243744", "#ae8950")
    circle(792, 724, 123, "#172729", "#ae8950")
    circle(792, 724, 106, "#1f343c", "#71949a")
    for c in CONTROLS:
        x, y = c["pos"]
        w, h = c["hit"]
        kind = c["kind"]
        if kind in ("knob", "selector", "lamp", "socket"):
            circle(x, y, w*.43, "#b59562" if kind in ("knob", "selector") else "#5b4933", "#dbc296")
            circle(x, y, w*.30, "#1d2b32" if kind != "lamp" else "#b97134", "#796142")
            if kind in ("knob", "selector"):
                rect(x+8, y-w*.22, 3, w*.15, "#efe1c5", 1)
        elif kind == "slider":
            rect(x, y, w-30, 10, "#19252a", 4, "#886e47")
            circle(x-(w-30)/2+10, y, 14, "#9f8055", "#dbc296")
        elif kind in ("switch", "button", "wheel", "badge", "grip"):
            rect(x, y, w, h, "#18282f", 9, "#887454")
            if kind == "switch" and c["surface"] != "strip":
                rect(x, y, w-14, h-11, "#7e6a50", 5)
            if kind == "wheel":
                for offset in range(-63, 64, 14):
                    rect(x, y+offset, w*.73, 4, "#7e6a50", 1)
            if kind == "grip":
                for d in (7, 15, 23):
                    svg.append(f'<path d="M {x+18-d} {y+18} l {d} {-d}" stroke="#ae8950" stroke-width="3"/>')
    for mark in INK:
        if mark[0] == "text":
            if overlay and mark[1] == "CA-72":
                print_text("Model DEEZ", *mark[2:])
            else:
                print_text(*mark[1:])
        else:
            points, tone, width = mark[1:]
            coordinates = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
            svg.append(f'<polyline points="{coordinates}" fill="none" stroke="{COLORS[tone]}" '
                       f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
    if overlay:
        c = BY_ID["value_tip"]
        rect(*c["pos"], *c["hit"], "#121f26", 6, "#ae8950")
        print_text(c["label"], *c["pos"], 22, "ivory", "stock")
    svg.append("</svg>")
    path.write_text("\n".join(svg))


if __name__ == "__main__":
    verify_layout()
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    proof(output / "layout-proof.svg")
    proof(output / "layout-state-study.svg", overlay=True)
