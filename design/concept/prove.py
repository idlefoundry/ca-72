"""Draw the source-only Bauhaus placement studies and replay their static checks."""

import argparse
import csv
import hashlib
from html import escape
from itertools import combinations
import math
from pathlib import Path
import re
import subprocess
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
WIDTH, FULL, COMPACT = 3108, 1775, 1041
OUT_WIDTH = 1380
INK, WHITE, BIRCH, GLASS = "#1a1916", "#f6efdc", "#e8d9b7", "#211c18"
BLUE, YELLOW, RED, AMBER = "#2453a3", "#f0c84a", "#c13f32", "#ff8c3a"
CONDITIONAL = {"osc2_timed", "osc3_timed", *(f"osc{n}_shape_mod" for n in (1, 2, 3))}
STUDY_ONLY = CONDITIONAL | {"phones"}

# Coordinates use the stock drawing origin. Entries are in circuit and physical row order.
UPPER = [
    ("tune", "TUNE", 145, 386), ("glide", "GLIDE", 324, 386),
    ("mod_mix", "MODULATION MIX", 145, 609), ("osc_mod", "OSC MOD", 324, 609),
    ("osc1_range", "RANGE", 535, 365), ("osc1_waveform", "WAVEFORM", 1025, 365),
    ("osc2_range", "RANGE", 535, 565), ("osc2_frequency", "FREQUENCY", 780, 565),
    ("osc2_waveform", "WAVEFORM", 1025, 565),
    ("osc3_range", "RANGE", 535, 765), ("osc3_control", "OSC 3 KBD", 656, 765),
    ("osc3_frequency", "FREQUENCY", 780, 765), ("osc3_waveform", "WAVEFORM", 1025, 765),
    ("osc1_shape_mod", "MOD", 1025, 458),
    ("osc2_timed", "TIMED", 535, 658), ("osc2_shape_mod", "MOD", 1025, 658),
    ("osc3_timed", "TIMED", 535, 858), ("osc3_shape_mod", "MOD", 1025, 858),
    ("osc1_volume", "", 1230, 350), ("osc1_on", "", 1408, 350),
    ("osc2_volume", "", 1230, 477), ("osc2_on", "", 1408, 477),
    ("osc3_volume", "", 1230, 604), ("osc3_on", "", 1408, 604),
    ("noise_volume", "", 1230, 731), ("noise_on", "", 1408, 731),
    ("ext_volume", "", 1230, 858), ("ext_on", "", 1408, 858),
    ("noise_type", "WHITE / PINK", 1620, 727), ("overload", "OVERLOAD", 1638, 359),
    ("cutoff", "CUTOFF", 1890, 350), ("emphasis", "EMPHASIS", 2093, 350),
    ("contour_amount", "CONTOUR", 2300, 350),
    ("filter_mode", "FILTER MODE", 1825, 530), ("filter_poles", "FILTER POLES", 1990, 530),
    ("filter_mod", "FILTER MOD", 2160, 530), ("keyboard_control_1", "KEYBOARD 1", 2320, 530),
    ("keyboard_control_2", "KEYBOARD 2", 2480, 530),
    ("filter_attack", "ATTACK", 1825, 754), ("filter_decay", "DECAY", 2000, 754),
    ("filter_sustain", "SUSTAIN", 2175, 754),
    ("loudness_attack", "ATTACK", 2395, 754), ("loudness_decay", "DECAY", 2570, 754),
    ("loudness_sustain", "SUSTAIN", 2745, 754),
    ("volume", "VOLUME", 2680, 350), ("main_output", "MAIN OUTPUT", 2886, 350),
    ("feedback", "FEEDBACK", 2680, 530), ("a440", "A-440", 2886, 530),
    ("phones", "PHONES", 2972, 745),
    ("quality", "QUALITY", 2575, 73), ("quality_indicator", "", 2754, 66),
    ("power", "POWER", 2922, 70), ("power_lamp", "", 3025, 70),
]


def read(path):
    return path.read_text()


def git(*args, directory=ROOT):
    return subprocess.check_output(["git", "-C", str(directory), *args], text=True)


def area(c):
    x0, y0, x1, y1 = c["hit"]
    return x0, y0, x1 - x0, y1 - y0


def rect(x, y, w, h, fill, border="none", radius=0, stroke=2):
    return (f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
            f'rx="{radius}" fill="{fill}" stroke="{border}" stroke-width="{stroke}"/>')


def circle(x, y, r, fill, border="none", stroke=2):
    return (f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" '
            f'stroke="{border}" stroke-width="{stroke}"/>')


def path(d, fill, stroke="none", width=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def group(body, label):
    return f"<g><title>{escape(label)}</title>{body}</g>"


class Proof:
    def __init__(self, title, height=FULL, top=0):
        self.title, self.height, self.top = title, height, top
        self.parts, self.glyphs, self.captions = [], {}, []

    def add(self, *parts):
        self.parts.extend(parts)

    def text(self, x, y, label, size=25, colour=INK, anchor="middle"):
        if not label:
            return
        advance, glyphs = 0, []
        for char in label:
            name = CMAP[ord(char)]
            if name not in self.glyphs:
                svg, bounds = SVGPathPen(FONT_GLYPHS), BoundsPen(FONT_GLYPHS)
                FONT_GLYPHS[name].draw(svg)
                FONT_GLYPHS[name].draw(bounds)
                self.glyphs[name] = svg.getCommands(), bounds.bounds
            _, bounds = self.glyphs[name]
            if bounds:
                glyphs.append((name, advance, bounds))
            advance += FONT_GLYPHS[name].width
        left = min(p + b[0] for _, p, b in glyphs)
        right = max(p + b[2] for _, p, b in glyphs)
        bottom = min(b[1] for _, _, b in glyphs)
        top = max(b[3] for _, _, b in glyphs)
        k = size / UPM
        tx = x - k * (left if anchor == "start" else (left + right) / 2)
        ty = y + k * (bottom + top) / 2
        self.captions.append((label, (tx + k*left, ty - k*top, tx + k*right, ty - k*bottom), k*CAP))
        uses = "".join(f'<use xlink:href="#{name}" x="{p}"/>' for name, p, _ in glyphs)
        self.add(f'<g aria-label="{escape(label)}" fill="{colour}" '
                 f'transform="translate({tx:.3f} {ty:.3f}) scale({k:.6f} {-k:.6f})">{uses}</g>')

    def matrix(self, x, y, label, pitch=5, left=False):
        points = [(6*i + col, row) for i, char in enumerate(label)
                  for row, bits in enumerate(DOTS[ord(char) - 32])
                  for col in range(5) if bits & (16 >> col)]
        x0 = min(px for px, _ in points)
        x1 = max(px for px, _ in points)
        y0 = min(py for _, py in points)
        y1 = max(py for _, py in points)
        tx = x - pitch * (x0 if left else (x0+x1)/2)
        ty = y - pitch * (y0+y1)/2
        rad = pitch * .36
        self.captions.append((label, (tx+pitch*x0-rad, ty+pitch*y0-rad,
                                       tx+pitch*x1+rad, ty+pitch*y1+rad), pitch*6+2*rad))
        self.add(group("".join(circle(tx+px*pitch, ty+py*pitch, rad, AMBER)
                               for px, py in points), label))

    def seven(self, c, label, cells=3):
        x, y, w, h = area(c)
        pitch, ch = 44, 84 * .64
        cw, t = pitch * .68, pitch * .19
        hx = t / 2 + 1.3
        short_y = (t / 2 + 1.2, ch / 2 + 1.2)
        short_h = ch / 2 - t / 2 - 2.4
        parts = {"a": (hx, 0, cw - 2*hx, t), "g": (hx, ch/2-t/2, cw - 2*hx, t),
                 "d": (hx, ch-t, cw - 2*hx, t), "f": (0, short_y[0], t, short_h),
                 "b": (cw-t, short_y[0], t, short_h), "e": (0, short_y[1], t, short_h),
                 "c": (cw-t, short_y[1], t, short_h)}
        for i, char in enumerate(label.rjust(cells)):
            cx = x + w - 12 - pitch*cells + (pitch-cw)/2 + pitch*i
            cy = y + (h-ch)/2
            segs = "".join(rect(*p, AMBER if k in SEGMENTS[char] else "#36271e",
                                radius=t/2) for k, p in parts.items())
            self.add(f'<g transform="translate({cx} {cy}) skewX(-7)">{segs}</g>')

    def save(self, out, name):
        gaps = []
        for (label, a, cap_a), (other, b, cap_b) in combinations(self.captions, 2):
            dx = max(b[0]-a[2], a[0]-b[2], 0)
            dy = max(b[1]-a[3], a[1]-b[3], 0)
            gaps.append((math.hypot(dx, dy) / max(cap_a, cap_b), label, other))
        gap, a, b = min(gaps)
        if gap < .5:
            raise ValueError(f"{name}: {a!r} / {b!r} gap {gap:.2f} cap heights")
        for label, (x0, y0, x1, y1), _ in self.captions:
            assert 0 <= x0 < x1 <= WIDTH and self.top <= y0 < y1 <= self.top+self.height, label
        print(f"{name}: {len(self.captions)} caption boxes, nearest gap {gap:.2f} cap heights ({a!r} / {b!r})")
        defs = "".join(f'<path id="{name}" d="{d}"/>' for name, (d, _) in sorted(self.glyphs.items()))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{OUT_WIDTH}" height="{round(self.height*OUT_WIDTH/WIDTH)}" '
               f'viewBox="0 {self.top} {WIDTH} {self.height}">\n'
               f'<title>{escape(self.title)}</title>\n<defs>{defs}</defs>\n' +
               "\n".join(self.parts) + "\n</svg>\n")
        (out / (name + ".svg")).write_text(svg)


def material_body(c, show_pointer=False):
    x, y = c["pos"]
    x0, y0, w, h = area(c)
    k = c["kind"]
    if k in ("knob", "selector"):
        r = w/2 - 10
        step = 30 if k == "selector" else 37.5
        ticks = []
        for angle in range(0, 9 if k == "knob" else 11):
            phi = math.radians(-150 + angle*step)
            dx, dy = math.sin(phi), -math.cos(phi)
            ticks.append(path(f"M{x+dx*(r-1):.2f} {y+dy*(r-1):.2f}"
                              f"L{x+dx*(r+8):.2f} {y+dy*(r+8):.2f}", "none", INK, 2))
        disk = circle(x, y, r-6, "#302e29", INK, 3) + circle(x, y, r-17, "#4a4840", "#646057")
        pointer = circle(x, y-r+12, 3.6, WHITE) if show_pointer else ""
        return "".join(ticks) + disk + pointer
    if k == "toggle":
        return circle(x, y, min(w,h)*.27, "#a5a6a0", INK) + circle(x, y, 8, "#faf7e6", INK)
    if k == "lamp":
        if c["id"] == "quality_indicator":
            return rect(x0+4, y0+7, w-8, h-14, GLASS, "#685f4e", 8)
        r = min(w,h)*.34
        return circle(x, y, r+4, "#3a332a") + circle(x, y, r, "#593a26", "#74634e")
    if k == "jack":
        return circle(x, y, w*.36, "#a3a5a0", INK) + circle(x, y, w*.22, INK)
    if k == "display" or k == "field":
        return rect(x0, y0, w, h, GLASS, "#625845", 6)
    if k == "wheel":
        ribs = "".join(path(f"M{x0+14} {yy}H{x0+w-14}", "none", "#60594c", 4)
                       for yy in range(round(y0+18), round(y0+h-10), 18))
        return rect(x0, y0, w, h, "#302c25", INK, 20) + ribs
    return rect(x0+5, y0+5, w-10, h-10, "#38352d", INK, 6)


def upper(proof, controls):
    proof.add(rect(0, 0, WIDTH, proof.height, "#4f4f45"),
              rect(18, 17, 3072, proof.height-34, BIRCH, "#8d928e", 31, 17),
              rect(25, 24, 3058, proof.height-48, "none", "#ecede5", 24, 4),
              rect(45, 123, 3018, 112, "#f3e5c7"),
              rect(48, 280, 379, 623, "#f4e7cb"),
              rect(442, 280, 672, 623, "#dddbc9"),
              rect(1130, 280, 573, 623, "#f4e7cb"),
              rect(1719, 280, 828, 336, "#f2de9f"),
              rect(1729, 635, 542, 231, "#ead0b6"),
              rect(2300, 635, 542, 231, "#ead0b6"),
              rect(2560, 280, 501, 336, "#f4e7cb"))
    proof.text(61, 66, "CA-72", 69, anchor="start")
    proof.text(303, 66, "BAUHAUS PRIMITIVES", 34, anchor="start")
    proof.add(path("M448 197 H3027", "none", INK, 11),
              path("M3011 180 L3040 197 3011 214 Z", INK),
              circle(771, 197, 40, BLUE, INK, 4),
              path("M1385 157 L1431 197 1385 237 1339 197 Z", "#f7eed9", INK, 4),
              path("M2110 153 L2160 229 2060 229 Z", YELLOW, INK, 4),
              rect(2456, 166, 99, 62, "#f7eed9", INK, 5, 4),
              circle(2850, 197, 32, INK), circle(2850, 197, 19, WHITE),
              path("M2175 635 H2554 V237 H2158", "none", "#765747", 2.5),
              path("M2570 635 H2573 V210 H2556", "none", "#765747", 2.5),
              path("M2608 197 V624 H2286 V899 H1620 V858 H1591", "none", "#604c40", 3),
              path("M1598 851 L1584 858 1598 865 Z", "#604c40"),
              rect(1749, 645, 27, 27, RED), rect(2321, 645, 27, 27, RED))
    for x, word in [(205,"CONTROLLERS"), (771,"OSCILLATORS"), (1385,"MIXER"), (2110,"FILTER"),
                    (2505,"AMP"), (2850,"OUTPUT")]:
        proof.text(x, 251 if word == "MIXER" else 256, word, 31)
    for x, y, word in [(1999,658,"FILTER CONTOUR"), (2571,658,"LOUDNESS CONTOUR"),
                        (1230,280,"VOLUME"), (1408,284,"ON"), (2000,883,"VOICE FEEDBACK RETURN")]:
        proof.text(x, y, word, 24)
    for i, y in enumerate((350,477,604,731,858)):
        word = ("OSC 1", "OSC 2", "OSC 3", "NOISE", "EXT IN")[i]
        proof.text(1500, y, word, 27, anchor="start")
    for y, n in ((365,1),(565,2),(765,3)):
        proof.add(rect(447, y-77, 38, 32, BLUE, radius=5))
        proof.text(466, y-61, str(n), 26, WHITE)
    for id_, label, x, y in UPPER:
        if id_ in STUDY_ONLY:
            # The held-out state study isolates these source-supported parts.
            continue
        c = controls[id_]
        _, _, _, h = area(c)
        proof.add(group(material_body(c), id_))
        if id_ == "quality":
            proof.text(x-106, y, label, 26)
        elif id_ == "power":
            proof.text(2855, y, label, 22)
        elif id_ == "osc3_control":
            proof.text(x, y+124, label, 19)
        elif id_ == "overload":
            proof.text(x, y+52, label, 23)
        elif id_ == "noise_type":
            proof.text(x, y-72, label, 21)
        else:
            proof.text(x, y+h/2+16, label, 24)


def sign(x, y, name, ink):
    return "".join(circle(x+(col-2)*5, y+(row-3)*5, 1.8, ink)
                   for row, bits in enumerate(SIGNS[name])
                   for col in range(5) if bits & (16 >> col))


def rail(proof, controls, effects=False, demo=False, open_=False):
    proof.add(rect(37, 926, 3034, 107, "#baa475", "#71634b", 9))
    for c in controls.values():
        if c["surface"] != "rail" or c["id"] == "rail.fx" and not effects:
            continue
        key = c["id"].split(".")[1]
        x, y = c["pos"]
        if key == "name":
            proof.add(material_body(c))
            if demo:
                proof.matrix(312, y, "INIT PATCH", left=True)
            arrow = "UP" if open_ else "DOWN"
            proof.add(sign(c["hit"][2]-26, y, arrow, AMBER if demo else "#58422e"))
            continue
        x0, y0, w, h = area(c)
        proof.add(rect(x0, y0, w, h, "#302b23", "#71634b", 6))
        if key == "star":
            proof.add(sign(x, y, "STAR", "#8a6745"))
        elif key in {"prev", "next"}:
            direction = 1 if key == "next" else -1
            proof.add(path(f"M{x-6*direction} {y-11}L{x+7*direction} {y}L{x-6*direction} {y+11}",
                           "none", WHITE, 4))
        else:
            proof.text(x, y, "SET" if key == "settings" else key.upper(), 20, WHITE)


def wheels(proof, controls):
    proof.add(rect(42, 1050, 311, 699, "#ccba91", "#948363", 9))
    for c in controls.values():
        if c["surface"] != "wheels":
            continue
        proof.add(group(material_body(c), c["id"]))
        name = {"note_priority":"PRIORITY","retrigger":"RETRIGGER", "glide_on":"GLIDE",
                "decay_on":"DECAY","pitch_wheel":"PITCH","mod_wheel":"MOD","velocity_jack":"VELOCITY"}
        if c["id"] in name:
            x, y = c["pos"]
            if c["kind"] == "wheel":
                proof.text(x, 1738, name[c["id"]], 22)
            elif c["kind"] == "jack":
                proof.text(166, y-22, name[c["id"]], 21)
            else:
                proof.text(64, y, name[c["id"]], 21, anchor="start")


def key_part(c, controls):
    x, y, w, h = area(c)
    if c["kind"] == "black_key":
        return rect(x, y, w, h, "#2c2924", "#141410", 4)
    index = int(c["id"].split(".")[1])
    prev, nxt = (controls.get(f"key.{n}") for n in (index-1, index+1))
    left = prev["hit"][2]+3 if prev and prev["kind"] == "black_key" else x
    right = nxt["hit"][0]-3 if nxt and nxt["kind"] == "black_key" else x+w
    notch = y+h*.66+5
    return path(f"M{left} {y}H{right}V{notch}H{x+w}V{y+h}H{x}V{notch}H{left}Z", WHITE, "#a3906c")


def keyboard(proof, controls):
    proof.add(rect(371, 1045, 2694, 704, "#f0e3c3", "#998764", 9),
              rect(406, 1113, 2640, 624, INK, "#74684f", 4))
    for key in ("octave_down", "keyboard_range", "octave_up"):
        c = controls[key]
        proof.add(material_body(c))
        if key != "keyboard_range":
            proof.text(*c["pos"], "+" if key.endswith("up") else "-", 29, WHITE)
    for kind in ("white_key", "black_key"):
        for c in controls.values():
            if c["kind"] == kind:
                proof.add(group(key_part(c, controls), c["id"]))


def grip(proof, compact=False):
    bottom = COMPACT if compact else FULL
    for offset in (0, 10, 20):
        proof.add(path(f"M{3092-offset} {bottom-28}l-13 13", "none", INK, 2.5))


def lower_sample(proof, controls):
    proof.add(rect(0, 925, WIDTH, FULL-925, BIRCH), rect(19, 925, 3070, 833, "none", "#a4a79e", 20, 12))
    rail(proof, controls, effects=True, demo=True)
    wheels(proof, controls)
    for x, w, label in ((371,605,"VOICES"), (984,1379,"STEREO"), (2372,690,"OUTPUT")):
        proof.add(rect(x, 1049, w, 701, "#f2e8d0", "#a18e6a", 8))
        proof.text(x+28, 1083, label, 29, anchor="start")
    values = {"voices":"6", "entropy":"0", "width":"42", "inner":"17", "detune":"8",
              "drive":"24", "level":"78", "auto":"OFF"}
    for c in controls.values():
        if c["surface"] != "global":
            continue
        x,y = c["pos"]
        name = c["id"].split(".")[-1]
        proof.add(group(material_body(c), c["id"]))
        if c["kind"] == "tab":
            proof.text(x, y, c["label"], 23, WHITE)
        if c["kind"] == "knob":
            proof.text(x, y+90, c["label"], 25)
        if c["kind"] == "display" and name in values:
            proof.seven(c, values[name])
    grip(proof)


def drawer(proof, controls):
    proof.add(rect(43, 1048, 3022, 700, "#cab88f", "#7b694a", 11),
              rect(63, 1162, 2220, 559, GLASS, "#887554", 9),
              rect(2330, 1048, 735, 700, "#f1e6cb", "#9e8a62", 10))
    for c in controls.values():
        if c["surface"] != "presets":
            continue
        x, y = c["pos"]
        x0, y0, w, h = area(c)
        if c["kind"] == "field":
            proof.add(rect(x0,y0,w,h,GLASS,"#87765a",6))
            proof.matrix(x0+25,y,"SEARCH",pitch=4,left=True)
        else:
            proof.add(rect(x0,y0,w,h,"#342e23","#87765a",6))
            proof.text(x,y,c["label"],21,WHITE)
    for n, title in enumerate(("INIT PATCH", "BIRCH BASS", "SQUARE LEAD", "FILTER STUDY")):
        y = 1211+n*84
        proof.add(rect(85,y-31,2171,62,"#513e24" if n == 0 else "#2e251c",radius=4))
        proof.matrix(110,y,title,left=True)
    proof.text(2360, 1350, "PRESET DETAILS", 30, anchor="start")
    proof.add(rect(2360,1380,675,86, GLASS, "#827250",6))
    proof.matrix(2390,1423,"INIT PATCH",left=True)
    grip(proof)


def study(proof, controls):
    proof.add(rect(0, 0, WIDTH, proof.height, BIRCH))
    proof.text(60, 56, "2D STUDY / PHYSICAL PARTS & CONDITIONAL FIXTURES", 37, anchor="start")
    parts = [
        ("tune","POT"), ("osc1_range","SELECTOR"), ("main_output","ROCKER"), ("quality","TOGGLE"),
        ("power","POWER"), ("power_lamp","LAMP"), ("quality_indicator","QUALITY WINDOW"),
        ("pitch_wheel","WHEEL"), ("velocity_jack","ROUTING JACK"), ("phones","PHONES / DORMANT"),
    ]
    for n, (id_, label) in enumerate(parts):
        x = 168 + 305*n
        c = controls[id_]
        cx, cy = c["pos"]
        proof.add(f'<g transform="translate({x-cx} {221-cy})">{material_body(c, True)}</g>')
        proof.text(x,384,label,23)
    for n, (label, front) in enumerate((("RELEASED", 477), ("DEPRESSED", 510))):
        x = 106 + n*590
        proof.add(path(f"M{x} 481 L{x+425} {front} V{front+28} L{x} 510 Z", WHITE, INK, 3),
                  circle(x+17, 494, 7, INK),
                  path(f"M{x-20} 560 H{x+462}", "none", "#817459", 4))
        proof.text(x+212, 605, label, 28)
    for x, label in ((1500,"TIMED"), (1735,"MOD")):
        proof.add(rect(x-55,478,110,36,"#38352d",INK,6))
        proof.text(x,496,label,20,WHITE)
    proof.text(1616, 558, "TIMED AT LO / MOD IN CONTINUOUS MODE", 23)
    proof.add(rect(1459, 588, 314, 49, GLASS, "#685f4e", 7))
    proof.matrix(1616, 612, "F2 - C6")
    proof.add(rect(2080,458,917,148,"none","#a5895a",19,10),
              rect(2096,474,885,116,"#d6c29a","#ede9d5",13,2))
    proof.text(2538,532,"CHROME TUBE / PAINTED BIRCH",31)


def local_param_ids():
    def body(source, name):
        return re.search(rf"pub struct {name} \{{(.*?)\n\}}", source, re.S)[1]

    def ids(text):
        return re.findall(r'#\[id = "([^"]+)"\]', text)

    source = body(read(PLUGIN / "src/params.rs"), "Ca72Params")
    lfo = read(PLUGIN / "src/lfo.rs")
    nested = re.findall(r'#\[nested\(id_prefix = "([^"]+)",[^\n]*\)\]\s*pub \w+: crate::lfo::(\w+)', source)
    return ids(source) + [f"{prefix}_{id_}" for prefix, kind in nested for id_ in ids(body(lfo, kind))]


def source_rail(mode, controls):
    source = read(PANEL / "src/strip.rs")
    block = re.search(rf"const {mode}: .*? = \[(.*?)\];", source, re.S)[1]
    name = re.search(rf"const NAME{'_FX' if mode == 'KEYS_FX' else ''}: .*? = .*?, ([0-9.]+), 50\.0\);", source)[1]
    rail = {}
    labels = {"Name":"name", "Keyboard":"keys", "Mpe":"exp", "Fx":"fx"}
    for x, w, word in re.findall(r"\(([0-9.]+), ([0-9.]+), BarTarget::(\w+)\)", block):
        x,w = float(x),float(w)
        id_ = "rail." + labels.get(word,word.lower())
        c = dict(controls[id_], pos=[x,980], hit=[x-w/2,949,x+w/2,1011])
        rail[id_] = c
    rail["rail.name"] = dict(controls["rail.name"], pos=[262+float(name)/2,980],
                            hit=[262,955,262+float(name),1005])
    assert set(rail) == {c["id"] for c in controls.values()
                         if c["surface"] == "rail" and (mode == "KEYS_FX" or c["id"] != "rail.fx")}
    return rail


def compare(out, snapshot, ids, controls, source_upper, theme_upper):
    tables = read(PANEL / "src/controls.rs")
    panel_list = re.search(r"pub const CONTROLS: \[Control; 117\] = \[(.*?)\n\];", tables, re.S)[1]
    lfo_columns = re.search(r"const LFO_COLUMNS: .*? = \[(.*?)\n\];", tables, re.S)[1]
    direct = re.findall(r'^    \w+\(\s*"([^"]+)"|^        param: "([^"]+)"', panel_list, re.M)
    columns = [re.findall(r'"([a-z0-9_]+)"', column)
               for column in re.findall(r"lfo_column\(\s*\d+,\s*\[([^]]+)\]", lfo_columns)]
    refs = re.findall(r"LFO_COLUMNS\[(\d)\]\[(\d)\]", panel_list)
    panel_ids = [a or b for a,b in direct] + [columns[int(n)][int(k)] for n,k in refs]
    assert len(panel_ids) == len(set(panel_ids)) == 117
    assert not set(panel_ids) - set(controls)
    assert len(ids) == len(set(ids)) == 158
    params = [p for c in controls.values() for p in c["param"]]
    assert len(params) == len(set(params)) == 155
    assert set(ids) == set(params) | set(snapshot["excluded"])
    assert not set(params) & set(snapshot["excluded"])
    assert len(controls) == len(snapshot["controls"]) == 449
    assert len(set(c["element"] for c in controls.values())) == len(controls)
    assert sum(c["kind"].endswith("_key") for c in controls.values()) == 44
    assert len(theme_upper) == len(UPPER) == len(source_upper) == 53
    assert set(theme_upper) == set(source_upper)
    for aid,bid in combinations(theme_upper,2):
        a,b = (theme_upper[i]["hit"] for i in (aid,bid))
        assert max(a[0],b[0]) >= min(a[2],b[2]) or max(a[1],b[1]) >= min(a[3],b[3]), (aid,bid)
    for id_, c in theme_upper.items():
        assert area(source_upper[id_])[2:] == area(c)[2:], id_
        x0,y0,x1,y1 = c["hit"]
        assert 31 < x0 < x1 < WIDTH-31 and 5 < y0 < y1 <= 925, id_
    print(f"Static parameter scan: {len(ids)} IDs, {len(params)} snapshot bindings, "
          f"{len(snapshot['excluded'])} exclusions, 0 missing / duplicate bindings.")
    print(f"Snapshot: {len(controls)} IDs, {sum(not c['param'] for c in controls.values())} without a parameter.")
    print(f"Panel source scan: all {len(panel_ids)} CONTROLS IDs in the snapshot.")
    print(f"Stock layout: {len(source_upper)-5} upper controls plus five fixture anchors.")
    print("All 53 proposed upper anchor boxes fit without overlap at source planning dimensions.")
    with (out/"placement.tsv").open("w", newline="") as dest:
        writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
        writer.writerow(["id","source_x","source_y","draft_x","draft_y","dx","dy","width","height","proof"])
        for id_, c in theme_upper.items():
            sx,sy = source_upper[id_]["pos"]
            x,y = c["pos"]
            _,_,w,h = area(c)
            fmt = lambda n: f"{n:.3f}".rstrip("0").rstrip(".")
            writer.writerow([id_, *map(fmt,(sx,sy,x,y,x-sx,y-sy,w,h)),
                             "separate state study" if id_ in STUDY_ONLY else "upper"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("plugin_kit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw = args.inventory.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == "939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f"
    snapshot = tomllib.loads(raw.decode())
    controls = {c["id"]: c for c in snapshot["controls"]}
    print(f"Source commit {git('rev-parse','HEAD').strip()}")
    print(f"Inventory SHA-256 {digest}")
    rev = re.search(r'name = "plugin-kit-materials".*?rev=([0-9a-f]{40})', read(ROOT/"Cargo.lock"), re.S)[1]
    glyphs = git("show", f"{rev}:crates/plugin-kit-materials/src/lib.rs", directory=args.plugin_kit)
    ascii_table = re.search(r"const ASCII: .*? = \[(.*?)\n    \];", glyphs, re.S)[1]
    global DOTS, SEGMENTS, SIGNS
    DOTS = [[int(n,16) for n in re.findall(r"0x[0-9a-fA-F]+", line)]
            for line in ascii_table.splitlines() if "[" in line]
    assert len(DOTS) == 95 and all(len(rows) == 7 for rows in DOTS)
    presets = read(PANEL / "src/presets.rs")
    SIGNS = {name: [int(n, 16) for n in re.findall(r"0x[0-9a-f]+", rows)]
             for name, rows in re.findall(r"const (STAR|UP|DOWN): \[u8; 7\] = \[([^]]+)\]", presets)}
    assert SIGNS.keys() == {"STAR", "UP", "DOWN"}
    worn = read(PANEL/"src/strip/worn.rs")
    SEGMENTS = dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", worn))
    print(f"Glyph sources: plugin-kit-materials {rev} ASCII matrix; CA-72 strip/worn.rs seven segments.")
    stock = tomllib.loads(read(PANEL/"packs/official/layout.toml"))
    source_upper, theme_upper = {}, {}
    fixture_ids = {"power", "power_lamp", "overload", "quality_indicator", "phones"}
    assert {c["param"] for c in stock["control"]} | fixture_ids == {id_ for id_, *_ in UPPER}
    assert {"power", "lamp", "overload", "ultra", "phones"} <= stock["fixtures"].keys()
    for id_, _, x, y in UPPER:
        theme = controls[id_]
        pos = theme["pos"]
        source_bounds = [n-pos[j%2] for j,n in enumerate(theme["hit"])]
        if id_ in fixture_ids:
            key = {"power_lamp":"lamp", "quality_indicator":"ultra"}.get(id_,id_)
            sx,sy = stock["fixtures"][key][:2]
            if id_ == "phones":
                rad = stock["fixtures"][key][2]
                source_bounds = [-rad, -rad, rad, rad]
        else:
            entry = next(c for c in stock["control"] if c["param"] == id_)
            sx,sy = entry["at"]
            if theme["kind"] in ("knob","selector"):
                r = 73 if entry.get("big") else 62 if theme["kind"] == "knob" else 60
                source_bounds = [-r,-r,r,r]
            elif theme["kind"] == "switch":
                w,h = entry["size"]
                source_bounds = [-w/2-4,-h/2-4,w/2+4,h/2+4]
            elif theme["kind"] == "toggle":
                # Renderer baseline and the larger direct hit area both need to fit.
                source_bounds = [-58,-64,28,64]
        sy += 130
        shifted = lambda cx,cy: [n+(cx,cy)[j%2] for j,n in enumerate(source_bounds)]
        source_upper[id_] = dict(theme,pos=[sx,sy],hit=shifted(sx,sy))
        theme_upper[id_] = dict(theme,pos=[x,y],hit=shifted(x,y))
    compare(args.output, snapshot, local_param_ids(), controls, source_upper, theme_upper)
    fx_rail = source_rail("KEYS_FX",controls)
    assert all(c["hit"] == controls[id_]["hit"] for id_,c in fx_rail.items())
    with (args.output/"placement.tsv").open("a") as dest:
        dest.write("# Rail, keyboard and GLOBAL retain source anchors in the draft. Overlay coordinates are a sample projection.\n")
    frames = {**controls, **theme_upper, **source_rail("KEYS",controls)}
    full = Proof("CA-72 Bauhaus Primitives · 2D expanded layout · neutral hardware")
    upper(full, frames)
    rail(full, frames)
    wheels(full, frames)
    keyboard(full, frames)
    grip(full)
    full.save(args.output,"full-default")
    compact = Proof("CA-72 Bauhaus Primitives · 2D collapsed plug-in", COMPACT)
    upper(compact, frames)
    rail(compact, frames)
    grip(compact, compact=True)
    compact.save(args.output,"compact")
    lower = Proof("CA-72 Bauhaus Primitives · 2D lower rail and GLOBAL · sample live layer", FULL-925,925)
    lower_sample(lower, {**controls, **fx_rail})
    lower.save(args.output,"lower-rail")
    overlay = Proof("CA-72 Bauhaus Primitives · 2D preset drawer overlay · sample live layer")
    upper(overlay, frames)
    rail(overlay, frames, demo=True, open_=True)
    drawer(overlay, frames)
    overlay.save(args.output,"overlay")
    parts = Proof("CA-72 Bauhaus Primitives · 2D study · physical parts and conditional fixtures", 651)
    study(parts, frames)
    parts.save(args.output,"parts-study")
    print("Pending: Params::param_map replay, Arrangement check, scene/export/render/interaction tests, and critic.")


FONT = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
FONT_GLYPHS, CMAP, UPM = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm
CAP = FONT["OS/2"].sCapHeight

if __name__ == "__main__":
    main()
