#!/usr/bin/env python3
"""Rebuild the Puebla Tile SVG studies from the synchronized planning input and CA-72 sources."""

import argparse
import csv
from functools import cache
from hashlib import sha256
from itertools import combinations
from math import cos, radians, sin
from pathlib import Path
import re
import tomllib
from xml.etree import ElementTree

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "crates/ca72-panel/src"
W, H, CUT = 3108, 1775, 1041
INK, IVORY, BLUE, BRASS, GLASS, AMBER = "#192c42", "#f4eada", "#204a83", "#a77b45", "#261e1a", "#ffc274"
GROUT, EDGE, DARK = "#c9b79d", "#e3d2b9", "#243849"


def source(name):
    return (PANEL / name).read_text()


def table(name, body):
    return re.search(rf"const {name}:.*?= \[(.*?)\n\s*\];", body, re.S)[1]


ART = source("art.rs")
STRIP = source("strip.rs")
PRESETS = source("presets.rs")
OFFICIAL = tomllib.loads((PANEL.parent / "packs/official/layout.toml").read_text())
RAILS = [
    re.findall(r'\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)', table(name, STRIP))
    for name in ("KEYS", "KEYS_FX")
]
SEGS = dict(re.findall(r"\('(.)', \"(.*?)\"\)", table("SEGS", source("strip/worn.rs"))))


@cache
def lettering(bold):
    face = TTFont(ROOT / "third_party/urw-gothic" / ("URWGothic-Demi.otf" if bold else "URWGothic-Book.otf"))
    return face.getGlyphSet(), face.getBestCmap(), face["head"].unitsPerEm


@cache
def outline(value, bold):
    glyphs, cmap, units = lettering(bold)
    left, low, right, high = float("inf"), float("inf"), -float("inf"), -float("inf")
    offset = 0
    paths = []
    for char in value:
        name = cmap.get(ord(char), cmap[ord("?")])
        glyph = glyphs[name]
        bounds = BoundsPen(glyphs)
        glyph.draw(bounds)
        if bounds.bounds:
            x0, y0, x1, y1 = bounds.bounds
            left, low = min(left, x0 + offset), min(low, y0)
            right, high = max(right, x1 + offset), max(high, y1)
            pen = SVGPathPen(glyphs)
            glyph.draw(pen)
            paths.append(f'<path transform="translate({offset} 0)" d="{pen.getCommands()}"/>')
        offset += glyph.width
    return "".join(paths), (left, low, right, high), units


def read_glyphs(path):
    data = path.read_text()
    rows = lambda s: [int(x, 16) for x in re.findall(r"0x[\da-fA-F]+", s)]
    glyphs = {chr(i + 32): rows(s) for i, s in enumerate(re.findall(r"\[([^\[\]]+)\]", table("ASCII", data)))}
    assert len(glyphs) == 95
    glyphs.update({c: rows(s) for c, s in re.findall(r"\('(.)', \[([^\]]+)\]\)", table("DESCENDING", data))})
    glyphs.update({chr(int(c, 16)): rows(s) for c, s in re.findall(r"\('\\u\{(\w+)\}', \[([^\]]+)\]\)", table("MORE", data))})
    glyphs.update({c: rows(re.search(rf"const {name}.*?= \[(.*?)\];", PRESETS)[1])
                   for c, name in zip("★☆▲▼", ("STAR", "HOLLOW", "UP", "DOWN"))})
    glyphs["▶"] = [0x10, 0x18, 0x1c, 0x1f, 0x1c, 0x18, 0x10]
    return glyphs


def box(c):
    x, y, r, b = c["hit"]
    return x, y, r - x, b - y


def move(c, x, y):
    ox, oy = c["pos"]
    l, t, w, h = box(c)
    return dict(c, pos=(x, y), hit=(l+x-ox, t+y-oy, l+x-ox+w, t+y-oy+h))


class Drawing:
    def __init__(self, title, height=H, top=0):
        self.title, self.height, self.top = title, height, top
        self.parts = []
        self.labels = []
        self.defs = {}
        self.scope = "base"

    def put(self, svg):
        self.parts.append(svg)

    def rect(self, x, y, w, h, fill, stroke="none", radius=0, sw=2):
        self.put(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def circle(self, x, y, r, fill, stroke="none", sw=2):
        self.put(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def path(self, d, stroke=BLUE, sw=5, fill="none", extra=""):
        self.put(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round" {extra}/>')

    def label(self, value, x, y, size=28, fill=INK, align="middle", bold=True):
        if not value:
            return
        paths, (l, b, r, t), units = outline(value, bold)
        scale = size / units
        tx = x - (l if align == "left" else r if align == "right" else (l+r)/2) * scale
        ty = y + (t+b)*scale/2
        self.labels.append((self.scope, value, tx + l*scale, ty - t*scale, tx + r*scale, ty - b*scale, (t-b)*scale))
        key = "t" + sha256(paths.encode()).hexdigest()[:16]
        self.defs[key] = paths
        self.put(f'<use aria-label="{escape(value)}" href="#{key}" transform="translate({tx:g} {ty:g}) scale({scale:g} {-scale:g})" fill="{fill}"/>')

    def dots(self, value, x, y, pitch=4.0, align="left"):
        pixels = [(i*6+k, j) for i, c in enumerate(value)
                  for j, row in enumerate(GLYPHS[c])
                  for k in range(5) if row & (16 >> k)]
        if not pixels:
            return
        if align == "middle":
            x -= (min(i for i, _ in pixels) + max(i for i, _ in pixels))*pitch/2
            y -= (min(j for _, j in pixels) + max(j for _, j in pixels))*pitch/2
        self.put(f'<g aria-label="{escape(value)}" fill="{AMBER}">')
        r = pitch*.35
        dots = [f'M{x+i*pitch-r:.2f} {y+j*pitch:.2f}a{r:g} {r:g} 0 1 0 {2*r:g} 0a{r:g} {r:g} 0 1 0 {-2*r:g} 0'
                for i,j in pixels]
        self.put(f'<path d="{" ".join(dots)}"/>')
        self.put("</g>")

    def seven(self, window, value="", cells=3):
        x, y, w, h = window
        pitch, ch = 44, 84*.64
        cw, t = pitch*.68, pitch*.19
        x0, y0 = x+w-12-pitch*cells+(pitch-cw)/2, y+(h-ch)/2
        hx = t/2+1.3
        y1, y2, y3, y4 = t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
        insets = {
            "a": (hx, 0, cw-2*hx, t), "g": (hx, ch/2-t/2, cw-2*hx, t),
            "d": (hx, ch-t, cw-2*hx, t), "f": (0, y1, t, y2-y1),
            "b": (cw-t, y1, t, y2-y1), "e": (0, y3, t, y4-y3),
            "c": (cw-t, y3, t, y4-y3),
        }
        digits = re.findall(r"[0-9OFNEt_ -]\.?|\.", value)
        for i, digit in enumerate(([" "] * cells + digits)[-cells:]):
            self.put(f'<g transform="translate({x0+i*pitch:g} {y0:g}) skewX(-7)">')
            for k, (rx, ry, rw, rh) in insets.items():
                self.rect(rx, ry, rw, rh, AMBER if k in SEGS[digit[0]] else "#3c2c21", radius=t/2)
            self.circle(cw+4.5, ch-3, t*.55, AMBER if digit.endswith(".") else "#3c2c21")
            self.put("</g>")

    def glass(self, window):
        x, y, w, h = window
        self.rect(x, y, w, h, GLASS, BRASS, 7, 3)

    def cap(self, window, label, size=27, pressed=False):
        x, y, w, h = window
        self.rect(x, y, w, h, DARK, BRASS, 6)
        self.rect(x+4, y+(7 if pressed else 4), w-8, h-(10 if pressed else 8), "#334c63" if pressed else BLUE, radius=4)
        self.label(label, x+w/2, y+h/2+(2 if pressed else 0), size, IVORY)

    def tile(self, x, y, w, h):
        self.rect(x, y, w, h, EDGE, "#b5a086", 10)
        self.rect(x+4, y+4, w-8, h-8, IVORY, "#fff8ea", 8)

    def save(self, folder, name, width=1380):
        file = folder / (name+".svg")
        height = round(width/W*self.height)
        title = escape(self.title)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
               f'viewBox="0 {self.top} {W} {self.height}" role="img" aria-label="{title}">\n'
               f'<title>{title}</title>\n<defs>\n'
               + "\n".join(f'<g id="{key}">{paths}</g>' for key, paths in self.defs.items())
               + "\n</defs>\n" + "\n".join(self.parts) + "\n</svg>\n")
        ElementTree.fromstring(svg)
        file.write_text(svg)
        issues = []
        for a, b in combinations(self.labels, 2):
            sa, ta, x0, y0, x1, y1, ch = a
            sb, tb, u0, v0, u1, v1, dh = b
            if sa != sb:
                continue
            gap = (max(u0-x1, x0-u1, 0)**2 + max(v0-y1, y0-v1, 0)**2)**.5
            if gap + .01 < min(ch, dh)/2:
                issues.append(f"{sa}: {ta!r}, {tb!r} gap {gap:.1f}u")
        for _, caption, x0, y0, x1, y1, _ in self.labels:
            if x0 < 0 or x1 > W or y0 < self.top or y1 > self.top+self.height:
                issues.append(f"clipped: {caption!r} ({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f})")
        LOG.append(f"{file.name}: {width}×{height}, {len(self.labels)} outline captions, {len(issues)} spacing/bounds findings")
        LOG.extend("  "+issue for issue in issues)


def escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def tick(d, x, y, a, r0=50, r1=60):
    s, c = sin(radians(a)), cos(radians(a))
    d.path(f"M{x+s*r0:g} {y-c*r0:g} L{x+s*r1:g} {y-c*r1:g}", INK, 3)


def dial_marks(d, c):
    x, y = c["pos"]
    cid = c["id"]
    if c["kind"] == "selector":
        mode = cid == "filter_mode"
        waves = cid.endswith("_waveform") and cid.startswith("osc")
        labels = (["LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH"] if mode else
                  ["1", "2", "3", "4"] if cid == "filter_poles" else
                  ["LO", "32'", "16'", "8'", "4'", "2'"] if cid.endswith("_range") else
                  ["TRIANGLE", "REVERSE" if cid.startswith("osc3") else "SHARK", "SAWTOOTH", "SQUARE", "WIDE", "NARROW"] if waves else [])
        angles = [-50.25, -16.75, 16.75, 50.25] if len(labels) == 4 else [-83.75, -50.25, -16.75, 16.75, 50.25, 83.75]
        for i, a in enumerate(angles):
            tick(d, x, y, a, 52, 62)
            if labels:
                lx, ly = x + sin(radians(a))*91, y - cos(radians(a))*91
                if mode or waves:
                    path = re.search(rf'const {labels[i]}: &str = "(.*?)";', ART)[1]
                    d.path(path, INK, 2.7, extra=f'transform="translate({lx:g} {ly:g})"')
                else:
                    d.label(labels[i], lx, ly, 22)
    else:
        radius = 60 if cid in ("osc2_frequency", "osc3_frequency") else 50
        for a in range(-150, 151, 30):
            tick(d, x, y, a, radius, radius+9)


def control(d, c, label="", *, dial=True, example=""):
    x, y = c["pos"]
    l, t, w, h = box(c)
    kind, cid = c["kind"], c["id"]
    d.put(f'<g data-control="{cid}" data-hit="{l:g},{t:g},{w:g},{h:g}"><title>{escape(c["label"])}</title>')
    if kind in ("knob", "selector"):
        if dial:
            dial_marks(d, c)
        r = 44 if w < 140 else 51
        if kind == "selector":
            d.circle(x, y, r+3, BRASS, INK)
            d.rect(x-17, y-39, 34, 78, DARK, INK, 10)
        else:
            d.circle(x, y, r, DARK, INK)
            d.circle(x, y, r*.76, "#344a5a", "#506574")
        d.path(f"M{x:g} {y-r+9:g} v12", IVORY, 4, extra='data-layer="runtime-pointer"')
    elif kind in ("switch", "toggle"):
        d.rect(l+4, t+4, w-8, h-8, BRASS, INK, 6)
        if kind == "toggle":
            if w > h:
                d.rect(x-w*.28, y-9, w*.56, 18, DARK, INK, 7)
            else:
                d.rect(x-9, y-h*.28, 18, h*.56, DARK, INK, 7)
        else:
            d.rect(l+9, t+9, w-18, h-18, DARK, "#647480", 5)
    elif kind in ("button", "tab", "row"):
        d.cap((l, t, w, h), label, 22 if h <= 44 else 27)
        label = ""
    elif kind == "jack":
        d.circle(x, y, min(w,h)*.38, BRASS, INK)
        d.circle(x, y, min(w,h)*.19, GLASS)
    elif kind == "lamp":
        if cid == "quality_indicator":
            d.glass((l, t, w, h))
        else:
            d.circle(x, y, min(w,h)*.42, BRASS, INK)
            d.circle(x, y, min(w,h)*.28, "#513525")
    elif kind == "wheel":
        d.rect(l, t+12, w, h-24, INK, BRASS, 16, 4)
        d.rect(l+12, t+38, w-24, h-76, DARK, "#506574", 12)
        for dy in range(-64, 65, 16):
            d.path(f"M{x-30:g} {y+dy:g} h60", "#5c6876", 3)
    elif kind in ("display", "field"):
        d.glass((l, t, w, h))
        if h == 84:
            d.seven((l,t,w,h), example, 4 if w == 198 else 3)
        elif example:
            d.dots(example, x, y, 4.2, "middle")
    elif kind in ("white_key", "black_key"):
        black = kind == "black_key"
        d.rect(l, t, w, h, DARK if black else "#fff8e8", INK if black else EDGE, 4)
        d.path(f"M{l+4:g} {t+h-10:g} h{w-8:g}", "#172631" if black else "#e3d2b9", 5)
    elif kind == "grip":
        for i in (15, 24, 33):
            d.path(f"M{x-i/2:g} {y+i/2:g} l{i:g} {-i:g}", BLUE, 3)
    if cid == "quality":
        for value, xx, yy in (("ULTRA",x,y-63),("HI",x-49,y),("LO",x,y+66)):
            d.label(value,xx,yy,22)
    if label:
        labels = label.split("|")
        cy = t - 22 if kind in ("wheel", "jack") else t+h+17
        if cid == "quality":
            cy += 40
        if cid.endswith("_range") and kind == "selector":
            cy -= 13
        for i, line in enumerate(labels):
            d.label(line, x, cy+32*i, 25)
    d.put("</g>")


UPPER_LABELS = {
    "tune": "TUNE", "glide": "GLIDE", "osc_mod": "OSCILLATOR MODULATION", "mod_mix": "MODULATION MIX",
    "osc3_control": "OSC. 3 CONTROL", "filter_mode": "FILTER MODE", "filter_poles": "POLES",
    "filter_mod": "FILTER MODULATION", "cutoff": "CUTOFF FREQUENCY", "contour_amount": "AMOUNT OF CONTOUR",
    "keyboard_control_1": "KEYBOARD|CONTROL 1", "keyboard_control_2": "KEYBOARD|CONTROL 2",
    "volume": "VOLUME", "main_output": "MAIN OUTPUT", "noise_type": "",
    "noise_volume": "NOISE VOLUME", "ext_volume": "EXTERNAL INPUT VOLUME", "feedback": "FEEDBACK",
    "quality": "QUALITY", "quality_indicator": "", "power_lamp": "", "power": "POWER",
}
for n in range(1, 4):
    for suffix, label in (("range","RANGE"), ("waveform","WAVEFORM"), ("frequency","FREQUENCY"),
                          ("on","ON"), ("volume","VOLUME"), ("timed","TIMED"), ("shape_mod","MOD")):
        UPPER_LABELS[f"osc{n}_{suffix}"] = label
for stage in ("filter", "loudness"):
    for name, words in (("attack", "ATTACK TIME"), ("decay", "DECAY TIME"), ("sustain", "SUSTAIN LEVEL")):
        UPPER_LABELS[f"{stage}_{name}"] = words
UPPER_LABELS.update(noise_on="ON", ext_on="ON")


def upper_places():
    positions = dict(
        cutoff=(1556, 300), emphasis=(1786, 300), contour_amount=(2010, 300),
        filter_mode=(1609, 513), filter_poles=(1820, 513), filter_mod=(2010, 534),
        keyboard_control_1=(1754, 622), keyboard_control_2=(1994, 622),
        filter_attack=(1556, 800), filter_decay=(1786, 800), filter_sustain=(2010, 800),
        loudness_attack=(2234, 697), loudness_decay=(2470, 697), loudness_sustain=(2352, 835),
        volume=(2695, 300), main_output=(2890, 300), phones=(2938, 530), a440=(2240, 495),
        ext_volume=(969, 713), ext_on=(1192, 713), overload=(1390, 773),
        noise_volume=(969, 581), noise_on=(1192, 581), noise_type=(720, 802),
        osc3_control=(423, 811), feedback=(1268, 813),
        tune=(121, 818), glide=(267, 818), mod_mix=(944, 844), osc_mod=(517, 786),
        quality=(2695, 788), quality_indicator=(2848, 788), power=(3010, 788), power_lamp=(3010, 657),
    )
    for n, y in enumerate((266, 450, 634), 1):
        for suffix, x in (("range", 137), ("frequency", 408), ("waveform", 663)):
            positions[f"osc{n}_{suffix}"] = (x, y)
        positions[f"osc{n}_timed"] = (137, y+87)
        positions[f"osc{n}_shape_mod"] = (663, y+87)
        positions[f"osc{n}_volume"] = (969, 194+129*(n-1))
        positions[f"osc{n}_on"] = (1192, 194+129*(n-1))
    official_controls = {c["param"]: c for c in OFFICIAL["control"]}
    placed = {}
    for entry in GROUPS["upper"]:
        cid = entry["id"]
        x,y = positions[cid]
        c = move(entry,x,y)
        if c["kind"] == "switch" and cid in official_controls:
            w,h = official_controls[cid]["size"]
            c["hit"] = (x-w/2-4,y-h/2-4,x+w/2+4,y+h/2+4)
        if cid == "quality":
            c["hit"] = (x-58,y-64,x+28,y+64)
        placed[cid] = c
    return placed


def rail(d, standalone):
    d.tile(15, 925, 3078, CUT-925)
    labels = dict(Macro="MACRO", Star="", Prev="", Next="", Save="SAVE...", Panel="PANEL",
                  Global="GLOBAL", Keyboard="KEYS", Lfo="LFO", Arp="ARP", Fx="FX", Mpe="EXP", Settings="")
    for sx, sw, key in RAILS[standalone]:
        x, w = float(sx), float(sw)
        d.put(f'<g data-control="rail.{key.lower()}"><title>{key}</title>')
        d.cap((x-w/2, 949, w, 62), labels[key], 23)
        if key == "Star":
            d.dots("☆", x, 980, 4.6, "middle")
        if key in ("Prev", "Next"):
            a = -1 if key == "Prev" else 1
            d.path(f"M{x+7*a:g} 970 l{-14*a:g} 10 l{14*a:g} 10", IVORY, 4, fill=IVORY)
        if key == "Settings":
            d.circle(x, 980, 14, "none", IVORY, 5)
            for i in range(8):
                tick(d, x, 980, 45*i, 15, 21)
        d.put("</g>")
    d.glass((262, 955, 1582 if standalone else 1682, 50))


def upper(d, standalone, sample=False):
    d.rect(0, 0, W, CUT, GROUT)
    d.tile(15, 12, 3078, 108)
    for l, r in zip((15, 825, 1450, 2125, 2580), (825, 1450, 2125, 2580, 3093)):
        d.tile(l+2, 124, r-l-4, 798)
    d.path("M28 105 H3080 M28 911 H3080", "#376aa5", 3)
    d.path("M28 146 V187 M3080 146 V187 M28 870 V910 M3080 870 V910", BLUE, 5)
    for x in range(33, 3075, 47):
        d.path(f"M{x} 104 q9 -11 18 0 q-9 3 -18 0 Z", BLUE, 1, BLUE)
    for x, y, r in OFFICIAL["fixtures"]["screws"]:
        d.circle(x, y+130, r+3, BRASS, INK)
        d.path(f"M{x-4:g} {y+130:g} h8", INK, 2)
    plate_x, plate_y = OFFICIAL["fixtures"]["plate"]
    d.rect(plate_x, plate_y+130, 261, 82, DARK, BRASS, 10, 5)
    d.label("CA-72", plate_x+130.5, plate_y+155, 43, IVORY)
    d.label("IDLE FOUNDRY", plate_x+130.5, plate_y+190, 20, IVORY)
    if standalone:
        tempo_x, tempo_y = W-plate_x-261+6, plate_y+136
        d.glass((tempo_x, tempo_y, 249, 70))
        if sample:
            d.dots("120 BPM", tempo_x+124.5, tempo_y+35, 5, "middle")
        for i, label in enumerate(("", "MIDI", "PANIC")):
            x = tempo_x+249+6+14+i*100
            d.cap((x, tempo_y+4, 86, 62), label, 21)
            if not label:
                d.rect(x+20, tempo_y+23, 46, 23, "none", IVORY, 2)
                d.path(f"M{x+27} {tempo_y+30} h32 m-32 7 h32 m-26 5 h20", IVORY, 2)
    for name, x in (("OSCILLATOR BANK", 408), ("MIXER", 1052), ("LADDER FILTER", 1786),
                    ("LOUDNESS VCA", 2352), ("OUTPUT", 2820)):
        d.label(name, x, 147, 30)
    # The audio strokes emerge from the source tile and join after the mixer channels.
    d.put('<g data-layer="static-signal-diagram">')
    d.path("M813 233 H876 V194 H893 M813 417 H861 V323 H893 M813 601 H846 V452 H893", BLUE, 7)
    for y in (194,323,452,581,713):
        d.path(f"M1044 {y} H1119 M1258 {y} H1400", BLUE, 8)
        d.circle(1400, y, 9, BLUE)
    d.path("M746 802 H805 V581 H893 M835 713 H893 M1400 194 V713", BLUE, 8)
    # The cobalt stroke passes beneath the mode dial, leaving its detent legends clear.
    d.path("M1400 449 H1480 C1504 449 1513 591 1609 591 S1714 449 1750 449 H3065", BLUE, 12)
    for x in (2125,2580):
        d.path(f"M{x-25} 449 h36 l-10 -8 m10 8 l-10 8", BLUE, 5)
    d.path("M3048 435 l17 14 -17 14", BLUE, 6)
    # Break the brush at the grout. The paint approaches both tile shoulders on the same axis.
    for x, y in ((825,233),(825,417),(825,601),(825,581),(1450,449),(2125,449),(2580,449)):
        d.path(f"M{x} {y-9} v18", GROUT, 2.5)
    d.label("NOISE", 871, 558, 24)
    d.label("EXT IN", 871, 690, 24)
    d.label("INPUT PREAMP", 1341, 691, 24)
    d.label("DRIVE", 1457, 422, 24)
    d.path("M2520 449 V899 H1386 V813 H1339 M1201 813 H1100 V897 H854 V713", BLUE, 5,
           extra='stroke-dasharray="12 9"')
    d.path("M846 726 l8 -13 8 13 M2240 460 V449", BLUE, 4)
    d.circle(2520,449,9,BLUE)
    d.circle(854,713,8,BLUE)
    d.label("MOD WHEEL BUS", 774, 908, 22, align="right")
    d.path("M737 634 H775 V856 M749 802 H775 V876 H869 M1019 844 H1050 V878 H1432 V609 H2010 V567 M869 876 H586 V786",
           "#376aa5", 3, extra='stroke-dasharray="4 9"')
    d.put("</g>")
    for y, n in zip((266,450,634), range(1,4)):
        d.label(f"OSCILLATOR {n}", (405,405,590)[n-1], (179,358,567)[n-1], 26)
    d.label("FILTER CONTOUR", 1640, 738, 29)
    d.label("LOUDNESS CONTOUR", 2352, 602, 28)
    d.label("WHITE", 721, 739, 21)
    d.label("PINK", 721, 871, 21)
    d.label("OSC. 3", 864, 824, 22)
    d.label("NOISE", 1022, 824, 22)
    for cid, c in UPPER.items():
        if cid == "phones" or (cid.endswith(("_timed", "_shape_mod"))):
            continue
        control(d, c, UPPER_LABELS.get(cid, c["label"]), dial=True)
    rail(d, standalone)
    if d.height == CUT:
        grip(d, CUT)


def grip(d, bottom):
    control(d, dict(id="resize_grip", label="DRAG TO RESIZE", kind="grip",
                    hit=(W-(44 if bottom == CUT else 90),bottom-(44 if bottom == CUT else 60),W,bottom),
                    pos=(W-25,bottom-25)))


def lower_background(d, bounds=(370,CUT,2723,H-CUT-6)):
    x, y, w, h = bounds
    d.rect(0, CUT, W, H-CUT, GROUT)
    d.tile(15, CUT+3, 349, H-CUT-9)
    d.tile(x, y+3, w, h-3)
    grip(d, H)


def lower(d, page, left="wheels", sample=False):
    lower_background(d)
    for c in sorted(GROUPS[left], key=lambda c: c["pos"][1]):
        cid = c["id"]
        label = {"note_priority":"NOTE PRIORITY", "velocity_lamp.1":""}.get(cid,c["label"])
        if cid.startswith("velocity_lamp") or cid == "velocity_jack" or left == "macro":
            label = ""
        control(d, c, label, example=(f"MACRO {cid[5]}" if sample and cid.endswith(".name") else ""))
    if left == "wheels":
        d.label("VELOCITY", 89, 1384, 24)
        d.label("LOW    LAST    HIGH", 155, 1067, 22)
    if page == "global":
        for l, r, x, label in ((370,976,673,"VOICES"), (976,2370,1673,"STEREO"), (2370,3093,2721,"OUTPUT")):
            d.tile(l+3,CUT+4,r-l-7,H-CUT-11)
            d.label(label,x,1068,32)
        for x, label in ((673,"VOICE MODE"), (1418,"MODE"), (1928,"PLACEMENT"), (2730,"AUTO GAIN")):
            d.label(label,x,1102,21)
    elif page == "keys":
        d.rect(404,1107,2644,631,DARK,BRASS,12)
    elif page == "lfo":
        for n in range(4):
            x = 370+n*677.5
            d.tile(x+3, CUT+4, 671.5,H-CUT-11)
            d.label(f"LFO {n+1}", x+338.75,1725,29)
    elif page == "exp":
        for x, y, s in ((820,1084,"PRESSURE"),(2038,1084,"TIMBRE"),(1650,1431,"VELOCITY")):
            d.label(s,x+280,y,32)
    else:
        raise ValueError(page)
    order = {"white_key": 0, "black_key": 1}
    for c in sorted(GROUPS[page], key=lambda c: order.get(c["kind"], 2)):
        cid, label, kind = c["id"], c["label"], c["kind"]
        label = re.sub(r"^LFO \d ", "", label)
        label = {
            "octave_down":"−","octave_up":"+","keyboard_range":"","double":"DETUNE",
            "global.voice_field":"","exp.input":"INPUT","exp.last":"LAST NOTE",
            "exp.response":"RESPONSE","exp.modulates":"MODULATES",
            "velocity_floor":"FLOOR","velocity_curve":"CURVE",
            "pressure_mod":"MODULATION","pressure_filter":"CUTOFF","timbre_mod":"MODULATION","timbre_filter":"CUTOFF",
        }.get(cid,label)
        if page == "lfo":
            label = label.split(" (")[0]
            if cid.endswith("_level"):
                label = ""
        if kind.endswith("_key") or kind == "display" and cid not in ("exp.input","exp.last","exp.response","exp.modulates"):
            label = ""
        dval = ""
        if sample:
            dval = {"global.voices":"4", "global.width":"75", "global.inner":"25", "global.detune":"12.5",
                    "global.drive":"6", "global.level":"-3", "global.entropy":"12", "global.auto":"ON",
                    "keyboard_range":"F2 - C6", "exp.input":"MPE", "exp.last":"C4  64", "exp.modulates":"CONTOURS",
                    "velocity_curve.readout":"25", "velocity_floor.readout":"40"}.get(cid, "")
            if cid.endswith(".modulates"):
                dval = "MODULATES"
        if page == "lfo" and cid.endswith("_mode"):
            x,y = c["pos"]
            d.label("FREE  RETRIG  ENV",x-3,y-53,21)
            label = ""
        if page == "lfo" and cid.endswith("_polarity"):
            label = "UNI"
        if cid != "global.auto" or not sample:
            control(d, c, label, example=dval)
        else:
            control(d, c, "", example="ON")
        if sample and cid.endswith(".scope"):
            x,y,w,h = box(c)
            d.path(f"M{x+16:g} {y+h/2:g} h{w-32:g}", "#5c4939", 2)
            d.path(f"M{x+20:g} {y+h/2:g} q{w*.23:g} -100 {w*.455:g} 0 t{w*.455:g} 0", AMBER, 4)
        if sample and cid == "exp.response":
            x,y,w,h = box(c)
            d.path(f"M{x+32:g} {y+h-30:g} Q{x+w*.38:g} {y+h-35:g} {x+w-32:g} {y+28:g}", AMBER, 5)
        if sample and cid == "global.voice_field":
            x,y,w,h = box(c)
            d.path(f"M{x+28:g} {y+h/2:g} h{w-56:g}", "#5c4939", 3)
            for fraction in (.17,.37,.63,.83):
                d.circle(x+w*fraction,y+h/2,9,AMBER)


def arp(d):
    d.scope = "arp"
    d.tile(372, CUT, 2708, 265)
    for x, label in ((555,"ARP"),(1114,"DIRECTION"),(1716,"RATE"),(2099,"OCTAVES"),(2482,"GATE"),(2865,"SWING")):
        d.label(label, x, 1101, 30)
    for c in GROUPS["arp"]:
        control(d, c, c["label"] if c["kind"] == "button" else "", dial=False,
                example={"arp_rate.readout":"16t","arp_octaves.readout":"2",
                         "arp_gate.readout":"50","arp_swing.readout":"0"}.get(c["id"],""))


def presets(d, state):
    d.scope = "presets"
    d.tile(15, CUT, 3078, H-CUT)
    displays = [(63,51,687,47,4.5),(63,110,687,597,4),
                (814,51,1476,656,4),(2354,244,678,463,4)]
    for x, y, w, h, pitch in displays:
        d.glass((x,CUT+y,w,h))

    def text(i, col, row, value):
        x, y, w, h, pitch = displays[i]
        startx = x+(w%pitch)/2+pitch/2
        starty = y+(h%pitch)/2+pitch/2
        d.dots(value, startx+pitch*col, CUT+starty+pitch*row, pitch)

    for x, name in ((63,"FIND"),(814,"PRESETS"),(2354,"PRESET")):
        d.label(name, x, CUT+31, 28, align="left")
    for c in GROUPS["presets"]:
        if c["kind"] == "button" and c["id"] != "presets.update":
            control(d,c,c["label"])
    if state != "midi":
        text(0,2,1,"SEARCH")
        for row, tag in enumerate(("Bass","Lead","Pad","Keys","Motion")):
            text(1,3,1+9*row,tag)
        col = 2
        for name in ("ALL","FACTORY","MINE","FAVORITES"):
            text(2,col,1,name)
            col += 6*(len(name)+3)
        for i, (mark, star, name, author, tags) in enumerate((
            ("▶","★","Puebla Lead","YOURS","Lead"),(" ","☆","Init","","Keys"),
            (" ","☆","Soft Brass","","Pad"),(" ","☆","Window Light","EDITED","Motion"),
        )):
            for column, value in ((0,mark),(2,star),(4,name),(26,author),(33,tags)):
                text(2,2+6*column,11+9*i,value)
        text(2,356,38,"▼")
    if state == "browse":
        for line, content in ((0,"Puebla Lead"),(1,"YOURS  ★"),(2,"Lead"),(8,"4 PRESETS"),(10,"[ CHECK FOR UPDATES ]")):
            text(3,3,2+10*line,content)
    elif state == "midi":
        for i,(name,cc,actions) in enumerate((("CUTOFF FREQUENCY","CC 74","[ LEARN ] [ REMOVE ]"),
                                             ("OUTPUT VOLUME","-","[ CANCEL ]"),
                                             ("MODULATION WHEEL","CC 1","RESERVED"))):
            text(2,2,11+9*i,name)
            text(2,170,11+9*i,cc)
            text(2,206,11+9*i,actions)
        text(3,3,2,"MIDI LEARN")
        for i, line in enumerate(("UP, DOWN: CHOOSE","ENTER: LEARN","DELETE: REMOVE","ESC: CANCEL")):
            text(3,3,22+10*i,line)
    else:
        rows = {
            "save": ("SAVE THE SOUND AS", "NAME: Puebla Lead_", "TAGS: Lead", "ENTER: SAVE  ESC: CANCEL"),
            "rename": ("RENAME IT", "Puebla Lead_", "", "ENTER: RENAME  ESC: KEEP"),
            "tags": ("ITS TAGS, COMMAS BETWEEN", "Lead, Keys_", "", "ENTER: SET  ESC: KEEP"),
            "delete": ("DELETE INIT?", "", "RESTORE BRINGS IT BACK", "ENTER: DELETE  ESC: KEEP"),
        }[state]
        slots = (0,2,3,8) if state == "save" else (0,2,2,8) if state == "delete" else (0,2,4,8)
        for n, value in zip(slots,rows):
            text(3,3,2+10*n,value)


def fx(d, state):
    d.scope = "fx"
    pins = state == "pins"
    d.tile(372, CUT, 2708, 370 if pins else 170)
    for c in GROUPS["fx"]:
        cid = c["id"]
        if c["kind"] == "display":
            text = ("Example Delay", "+ ADD EFFECT", "+ ADD EFFECT", "+ ADD EFFECT")[int(cid[7])-1]
            control(d,c,example=text)
        else:
            control(d,c,c["label"])
    if pins:
        for c in GROUPS["fx_pins"]:
            if not c["id"].startswith("fx.slot1"):
                continue
            c = dict(c)
            label = ""
            if c["kind"] == "knob":
                label = ("MIX","TIME","FEEDBACK","TONE")[int(c["id"][-1])-1]
            if c["kind"] == "button":
                label = "▼"
            control(d,c,label,dial=False,example="50%" if c["kind"] == "field" else "")
    if state == "fault":
        d.rect(403,1099,392,44,GLASS,radius=6)
        d.dots("NOT RESPONDING",599,1121,4,"middle")
        menu(d,430,1147,750,"EXAMPLE DELAY",
             [["TRY AGAIN","LOAD WITHOUT ITS SETTINGS","PARAMETERS…","REPLACE…","REMOVE"]],27)
    if state in ("effects","parameters"):
        x, y, w, h = 379.875, 1211, 1480, 540
        d.tile(x,y,w,h)
        d.glass((x+20,y+20,w-40,h-40))
        rows = (["CHOOSE EFFECT FOR SLOT 1", "FIND:", "> Example Delay", "  Example Reverb"]
                if state == "effects" else
                ["PARAMETERS", "FIND:", "> Mix", "  Time", "  Feedback", "  Tone"])
        for i, row in enumerate(rows):
            d.dots(row,x+30,y+37+i*40,4)
        if state == "effects":
            for col, word in ((34,"NAME"),(40,"MAKER"),(47,"TYPE"),(53,"RECENT")):
                d.dots(word,x+30+24*col,y+77,4)
            for i, form in enumerate(("CLAP","VST3")):
                d.dots("Example Audio",x+30+24*27,y+117+i*40,4)
                d.dots(form,x+30+24*53,y+117+i*40,4)
        else:
            d.dots("ALL    PINNED",x+30+24*39,y+77,4)


def menu(d, x, y, w, title, columns, size=30, row_h=42):
    d.scope = title
    rows = max(map(len, columns))
    h = 66 + row_h*rows
    d.rect(x,y,w,h,INK,BRASS,10,4)
    d.label(title,x+22,y+28,34,AMBER,"left")
    d.path(f"M{x+20} {y+54} h{w-40}", BRASS, 2)
    for i, column in enumerate(columns):
        left = x+22+i*(w-44)/len(columns)
        for j, value in enumerate(column):
            heading = value.startswith("#")
            d.label(value.removeprefix("#"),left+(0 if heading else 14),y+77+j*row_h,
                    size, AMBER if heading else IVORY,"left",heading)


def settings(d, mode):
    if mode == "plugin":
        menu(d, 1705, 1017, 1350, "SETTINGS · CA-72", [
            ["#LOOK","REALISTIC","CLASSIC","#LETTERING","STANDARD","LARGE",
             "#TICKS & TITLES","STANDARD","QUIET"],
            ["#FREQUENCY DIALS","SEMITONES","HARDWARE","#WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON"],
            ["#MOD WHEEL SOURCE","CHOOSE SOURCE…","#MPE","INPUT & TIMBRE…"],
        ])
    elif mode == "standalone":
        menu(d, 1525, 1017, 1530, "SETTINGS · CA-72", [
            ["#LOOK","REALISTIC","CLASSIC","#LETTERING","STANDARD","LARGE","#TICKS & TITLES","STANDARD","QUIET"],
            ["#FREQUENCY DIALS","SEMITONES","HARDWARE","#WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON"],
            ["#MOD WHEEL SOURCE","CHOOSE SOURCE…","#MPE","INPUT & TIMBRE…","#STANDALONE","AUDIO & MIDI…"],
            ["#AGENTS","ALLOW","OFF","COPY SETUP: CLAUDE CODE","COPY SETUP: JSON FOR OTHER APPS"],
        ], 23)
    elif mode == "compact":
        menu(d, 1715, 675, 1340, "SETTINGS · CA-72", [
            ["#LOOK","REALISTIC","CLASSIC","#LETTERING","STANDARD","LARGE","#TICKS & TITLES"],
            ["STANDARD","QUIET","#FREQUENCY DIALS","SEMITONES","HARDWARE","#WINDOW","SIZE…"],
            ["WHAT'S NEW…","HOVER CABLES: ON","#MOD WHEEL SOURCE","CHOOSE SOURCE…","#MPE","INPUT & TIMBRE…"],
        ])


def audio_midi(d, popup=False, changed=False):
    d.scope = "audio-midi"
    d.rect(0,0,W,H,"#16192388")
    d.rect(360,155,2380,1480,INK,BRASS,12,6)
    d.label("AUDIO & MIDI",425,245,49,IVORY,"left")
    rows = (("OUTPUT DEVICE","Example Output"),("OUTPUT CHANNELS","1 + 2"),("EXTERNAL INPUT","Disabled"),
            ("INPUT CHANNELS","Input is disabled"),("SAMPLE RATE","48000 Hz"),
            ("BUFFER REQUEST","128 frames"),("MIDI INPUTS","Automatic"),
            ("MIDI CHANNEL","ALL"),("TEMPO","120 BPM (the arpeggiator's; applied at once)"))
    for i,(label,value) in enumerate(rows):
        y = 390+90*i
        d.rect(395,y,2310,78,"#142031",radius=8)
        d.label(label,425,y+39,30,IVORY,"left")
        d.label(value,920,y+39,33,IVORY,"left",False)
        d.path(f"M2628 {y+31} h24 l-12 16 z", AMBER, 0, AMBER)
    d.label("RUNNING   48000 Hz · actual callback 128 frames · buffer duration 2.67 ms",
            415,1250,33,AMBER,"left")
    d.label("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
            415,1385,27,IVORY,"left",False)
    d.cap((405,1510,285,75),"REFRESH",30)
    d.cap((2030,1510,305,75),"CANCEL",30)
    d.cap((2375,1510,315,75),"APPLY" if changed else "DONE",30)
    if popup:
        menu(d, 895, 840, 1810, "SAMPLE RATE", [["DEVICE DEFAULT","44100 Hz","48000 Hz","96000 Hz"]],row_h=64)


def whats_new(d):
    d.scope = "release-notes"
    d.rect(0,0,W,H,"#16192388")
    d.rect(360,155,2380,1480,INK,BRASS,12,6)
    d.label("WHAT'S NEW",434,246,54,IVORY,"left")
    d.rect(400,336,2268,1060,"#142031",radius=8)
    d.label("CA-72",450,400,39,AMBER,"left")
    d.label("Release notes appear here when the installed version has notes.",450,476,39,IVORY,"left",False)
    d.rect(2692,335,10,1060,"#111927")
    d.rect(2692,550,10,250,BRASS, radius=3)
    d.cap((2375,1472,315,75),"CLOSE",32)


def context_proof(d, state):
    if state == "oscillator":
        menu(d, 673, 454, 465, "OSCILLATOR-2 WAVEFORM",
             [["#WAVEFORM MODE","STEPPED","CONTINUOUS","#MIDI","MIDI LEARN"]],24)
    elif state == "lfo":
        menu(d, 510, 1370, 540, "LFO 1 WAVEFORM",
             [["#WAVEFORM MODE","STEPPED","CONTINUOUS","REVERSE","#MIDI","MIDI LEARN"]],25)
    elif state == "macro":
        menu(d, 120, 1091, 440, "MACRO 1", [["RENAME…","#COLOR","AMBER","BLUE"]],25)
    elif state == "lfo-edges":
        menu(d, 602, 1150, 440, "LFO 1", [["#COLOR","AMBER","BLUE","#EDGES","SOFT","SHARP"]],25)
    elif state == "glide":
        menu(d, 275, 760, 600, "GLIDE", [["#GLIDE RANGE","NORMAL","×5","#MIDI","MIDI LEARN"]],25)
    elif state == "mpe":
        menu(d, 2220, 1023, 835, "MPE", [
            ["#MPE INPUT","AUTO","LOWER ZONE","OFF"],
            ["#TIMBRE REST","CENTERED ON 64","FROM 0","FROM THE NOTE'S START"],
        ])
    elif state == "wheel":
        menu(d, 151, 1472, 580, "PITCH", [["#MIDI BEND RANGE","MIDI LEARN"]],25)
    elif state == "quality":
        menu(d, 2320, 726, 720, "QUALITY: SET PER PLUGIN INSTANCE",
             [["SHOW ITS INDICATOR","HIDE ITS INDICATOR","NOT LEARNED BY MIDI LEARN","MIDI ASSIGNMENTS…"]],25)
    elif state == "fx":
        menu(d, 430, 1147, 565, "EXAMPLE DELAY", [["PARAMETERS…","REPLACE…","REMOVE"]],27)
    elif state == "pin":
        menu(d, 527, 1241, 470, "MIX", [["REPLACE…","UNPIN"]],27)
    elif state == "size":
        menu(d, 2435, 1017, 620, "SIZE", [["75%","100%","125%","150%","200%","FIT TO SCREEN"]])
    elif state == "wheel-source":
        menu(d, 2260, 1017, 795, "MOD WHEEL SOURCE · ALL CHANNELS", [[
            "CC 1 · MODULATION WHEEL","CC 2 · BREATH","CC 4 · FOOT","CC 11 · EXPRESSION",
            "CC 74 · TIMBRE / MPE Y","CHANNEL AFTERTOUCH","POLYPHONIC AFTERTOUCH · MAX HELD","OTHER…",
        ]],26)
    else:
        raise ValueError(state)


def mod_overlay(d, entry=False):
    d.scope = "modulation overlay"
    x, y = UPPER["cutoff"]["pos"]
    if entry:
        d.rect(x-90,y+103,180,53,GLASS,BRASS,6)
        d.label("4.00",x,y+128,30,AMBER)
    else:
        d.path("M643 1612 C726 1440 1529 782 1534 346", "#197a78", 7)
        d.path(f"M{x-56} {y+24} A61 61 0 0 1 {x+25} {y-56}", "#197a78", 6)
        d.circle(x+25,y-56,7,"#197a78",INK)
        size, skirt = 22, 62
        w,h = 6.8*size,8.4*size
        bx,by = x-w/2,y+skirt+18
        d.rect(bx,by,w,h,INK,BRASS,8)
        d.circle(x,by+3.9*size,1.9*size,"#197a78",BRASS)
        d.label("LFO 1",x,by+151,26,IVORY)


def studies(d):
    d.tile(15,10,3078,d.height-20)
    d.label("Conditional hardware and layered states",60,54,46,align="left")
    d.label("Separate drawings for source-supported states at stock scale",60,111,30,align="left",bold=False)
    d.label("OSCILLATOR 2 · RANGE AT LO · CONTINUOUS WAVEFORM",430,195,30)
    for cid, x, y in (("osc2_range",155,338),("osc2_frequency",430,338),("osc2_waveform",710,338),
                      ("osc2_timed",155,462),("osc2_shape_mod",710,462)):
        c = move(UPPER[cid],x,y)
        control(d,c,UPPER_LABELS[cid])
    d.label("RELEASED", 1135, 195, 31)
    d.label("DEPRESSED", 1405, 195, 31)
    for x, pressed in ((1135,False),(1405,True)):
        d.rect(x-64,230,128,204,DARK,BRASS,5)
        d.rect(x-49,239+(7 if pressed else 0),98,169+(9 if pressed else 0),
               "#fff8e8",EDGE,4)
        d.path(f"M{x-46} {403+(16 if pressed else 0)} h92", "#c6b99e",4)
        d.rect(x-24,236+(4 if pressed else 0),48,115+(6 if pressed else 0),DARK,INK,4)
        d.path(f"M{x-21} {345+(10 if pressed else 0)} h42", "#172631",4)
        d.cap((x-75,466,150,60),"ON",28,pressed)
    d.label("QUALITY OPENING · LIVE LO / HI / ULTRA ART",2115,195,29)
    for x,label in ((1875,"LO"),(2115,"HI"),(2355,"ULTRA")):
        d.glass((x-58,267,116,96))
        d.dots(label,x,315,4.6,"middle")
        d.label({"LO":"HAMSTER","HI":"AMBER LAMP","ULTRA":"TESLA COIL"}[label],x,412,26)
    d.label("SHUTTER CLOSED",1960,508,28)
    d.rect(1902,551,116,96,DARK,BRASS,8)
    d.label("PHONES · DORMANT",2750,195,28)
    control(d, move(UPPER["phones"],2750,312))
    d.label("FILTER MODE · DETENTS",2380,524,29)
    for i,(name, legend) in enumerate((("LO","LOWPASS"),("BAND","BANDPASS"),
                                      ("STEEP HIGH","HIGHPASS"),("NOTCH","NOTCH"))):
        x = 2310+i*190
        path = re.search(rf'const {legend}: &str = "(.*?)";', ART)[1]
        d.path(path,INK,2.7,extra=f'transform="translate({x} 576) scale(1.75)"')
        d.label(name,x,628,25)

    d.label("SOURCE DISPLAY GLYPHS",430,532,30)
    d.glass((202,567,198,84))
    d.seven((202,567,198,84),"-12.5",4)
    d.glass((449,579,230,60))
    d.dots("F2 - C6",564,610,4.6,"middle")


def placement(folder):
    src = {c["param"]: (c["at"][0],c["at"][1]+130) for c in OFFICIAL["control"]}
    fixtures = OFFICIAL["fixtures"]
    for cid, key in (("power","power"),("power_lamp","lamp"),("overload","overload"),
                     ("quality_indicator","ultra"),("phones","phones")):
        x,y,*_ = fixtures[key]
        src[cid] = (x,y+130)
    assert src.keys() == UPPER.keys(), (src.keys()-UPPER.keys(),UPPER.keys()-src.keys())
    with (folder/"upper-placement.csv").open("w",newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(("id","official_x","official_y","puebla_x","puebla_y","delta_x","delta_y","flight_director_x","flight_director_y"))
        for c in sorted(GROUPS["upper"],key=lambda c:c["id"]):
            cid = c["id"]
            a,b = src[cid]
            x,y = UPPER[cid]["pos"]
            out.writerow((cid,a,b,x,y,x-a,y-b,*c["pos"]))
    d = Drawing("Official and Puebla Tile placement on a shared coordinate scale", 2025)
    d.rect(0,0,W,2025,IVORY)
    d.label("CA-72 official upper placement",45,45,39,align="left")
    d.label("Puebla Tile upper placement",45,1070,39,align="left")
    for i,(title,coords) in enumerate((("official",src),("puebla",{k:c["pos"] for k,c in UPPER.items()}))):
        dy = 80+i*1025
        d.scope = title
        d.rect(15,dy,W-30,925, EDGE,BRASS,10)
        for j,(k,(x,y)) in enumerate(sorted(coords.items())):
            d.circle(x,y+dy,15,BLUE)
            d.put(f'<g aria-label="{escape(k)}">')
            d.label(str(j+1),x,y+dy,17,IVORY)
            d.put("</g>")
    d.save(folder,"placement-upper")
    sizes = {c["id"]: box(c)[2:] for c in GROUPS["upper"]}
    assert all(0 <= c["hit"][0] <= c["pos"][0] <= c["hit"][2] <= W
               and 130 <= c["hit"][1] <= c["pos"][1] <= c["hit"][3] <= 925 for c in UPPER.values())
    # Verify rectangular envelopes for the currently visible upper hardware only.
    active = [c for c in UPPER.values()
              if c["id"] != "phones" and not c["id"].endswith(("_timed","_shape_mod"))]
    for a,b in combinations(active,2):
        x0,y0,x1,y1 = a["hit"]
        u0,v0,u1,v1 = b["hit"]
        assert min(x1,u1) <= max(x0,u0) or min(y1,v1) <= max(y0,v0), (a["id"],b["id"])
    LOG.append(f"Neutral upper layout: {len(active)} visible hardware envelopes, no pairwise overlaps.")
    # The original rockers and QUALITY use their source hit dimensions.
    retained = sum(box(c)[2:] == sizes[cid] for cid,c in UPPER.items())
    LOG.append(f"Upper body/hit envelopes: {len(UPPER)} in face bounds; {retained} exactly match snapshot sizes.")
    LOG.append(f"Official upper placement IDs: {len(src)}; Puebla IDs: {len(UPPER)}; missing 0, extra 0 (static 2D only).")


def frame(title, page="global", *, standalone=False, left="wheels", compact=False, sample=False):
    d = Drawing(title,CUT if compact else H)
    upper(d,standalone,sample)
    if sample:
        d.dots("Puebla Lead",290,966,4.6)
    if not compact:
        lower(d,page,left,sample)
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--plugin-kit-glyphs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    data = tomllib.loads(args.inventory.read_text())
    global GROUPS, GLYPHS, UPPER
    GROUPS = {}
    for c in data["controls"]:
        GROUPS.setdefault(c["surface"], []).append(c)
    for label,path in (("Flight Director planning snapshot",args.inventory),
                       ("locked plugin-kit glyph source",args.plugin_kit_glyphs),
                       ("official layout",PANEL.parent/"packs/official/layout.toml")):
        LOG.append(f"{label} SHA-256 {sha256(path.read_bytes()).hexdigest()}")
    keys = [c["kind"] for c in GROUPS["keys"]]
    assert (keys.count("white_key"),keys.count("black_key")) == (26,18)
    assert tuple(map(len,RAILS)) == (12,13)
    LOG.append("Planning keyboard: 26 white + 18 black. Source rails: 12 plug-in + 13 standalone buttons.")
    GLYPHS = read_glyphs(args.plugin_kit_glyphs)
    UPPER = upper_places()
    placement(args.out)
    ordinary = frame("Expanded plug-in · GLOBAL")
    ordinary.save(args.out,"layout-default")
    ordinary.save(args.out,"layout-default-3840-vector",3840)
    normal = ElementTree.parse(args.out/"layout-default.svg").getroot()
    large = ElementTree.parse(args.out/"layout-default-3840-vector.svg").getroot()
    for attr in ("width","height"):
        normal.attrib.pop(attr)
        large.attrib.pop(attr)
    assert ElementTree.tostring(normal) == ElementTree.tostring(large)
    LOG.append("Expanded default and 3840-wide vector have identical viewBox, geometry and layers.")
    frame("Compact plug-in",compact=True).save(args.out,"layout-compact")
    frame("Compact standalone",standalone=True,compact=True,sample=True).save(args.out,"layout-compact-standalone")
    for page in ("global","keys","lfo","exp"):
        frame(f"Expanded plug-in · {page.upper()} proof",page,sample=True).save(args.out,f"layout-{page}")
    frame("MACRO replaces the wheels while the GLOBAL page remains",left="macro",sample=True).save(args.out,"layout-macro")
    d = frame("ARP overlays the right lower bay", "keys",sample=True)
    arp(d)
    d.save(args.out,"overlay-arp")
    for state in ("browse","midi","save","rename","tags","delete"):
        d = Drawing(f"Preset drawer · {state}")
        upper(d, False)
        presets(d,state)
        grip(d,H)
        d.save(args.out,f"overlay-presets-{state}")
    for state in ("chain","pins","effects","parameters","fault"):
        d = frame(f"Standalone FX · {state}", "keys",standalone=True)
        fx(d,state)
        d.save(args.out,f"overlay-fx-{state}")
    for mode in ("plugin","standalone","compact"):
        d = frame(f"Settings menu · {mode}",standalone=mode=="standalone",compact=mode=="compact")
        settings(d,mode)
        d.save(args.out,f"overlay-settings-{mode}")
    for state in ("oscillator","lfo","lfo-edges","macro","glide","mpe","wheel","quality","fx","pin","size","wheel-source"):
        active_fx = state in ("fx","pin")
        d = frame(f"Context · {state}","lfo" if state.startswith("lfo") else "global",
                  standalone=active_fx or state=="wheel",left="macro" if state=="macro" else "wheels")
        if active_fx:
            fx(d,"pins" if state=="pin" else "chain")
        context_proof(d,state)
        d.save(args.out,f"overlay-menu-{state}")
    for state in ("parameters","entry"):
        d = frame(f"Live editing · {state}", "lfo",sample=True)
        mod_overlay(d,state=="entry")
        d.save(args.out,f"overlay-{state}")
    for suffix,popup,changed in (("",False,False),("-choice",True,False),("-apply",False,True)):
        d = frame("Standalone audio and MIDI settings",standalone=True)
        audio_midi(d,popup,changed)
        d.save(args.out,"overlay-audio-midi"+suffix)
    d = frame("Release notes modal")
    whats_new(d)
    d.save(args.out,"overlay-release-notes")
    d = frame("Standalone real-time status near the TEMPO corner",standalone=True,sample=True)
    d.scope = "real-time notice"
    d.rect(890,32,1555,65,INK,BRASS,6)
    d.label("AUDIO NOT REAL-TIME: MAY DROP OUT",919,64,31,AMBER,"left")
    d.save(args.out,"overlay-realtime-notice")
    d = Drawing("Standalone error window study · 720 px native", 803)
    d.tile(15,15,3078,773)
    d.label("CA-72 could not finish", 139,175,112,align="left")
    d.label("Example error message",139,351,78,align="left",bold=False)
    d.cap((2383,553,587,164),"CLOSE",73)
    d.save(args.out,"overlay-standalone-error",720)
    d = Drawing("Conditional fixtures and state geometry studies",710)
    studies(d)
    d.save(args.out,"study-states")
    (args.out/"source-replay.log").write_text("\n".join(LOG)+"\n")
    findings = [line for line in LOG if line.startswith("  ")]
    print(f"{sum('.svg:' in line for line in LOG)} SVG proofs; {len(findings)} caption spacing/bounds findings.")
    return bool(findings)


LOG = []
if __name__ == "__main__":
    raise SystemExit(main())
