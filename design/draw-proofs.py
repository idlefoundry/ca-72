#!/usr/bin/env python3
"""Draw and check the CA-72 Eastern Bloc concept SVGs. No compositor or Blender runs."""

import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
from html import escape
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
PANEL = ROOT / "crates/ca72-panel"
W, H, CUT = 3108, 1775, 1041
IVORY, SECONDARY, TRACE = "#f5f0df", "#d1dbd9", "#f0cb88"
STEEL, EDGE, DARK, GLASS, AMBER = "#50636d", "#2a353b", "#24211f", "#291c13", "#ffc479"
FIXTURES = {"power", "power_lamp", "overload", "quality_indicator", "phones"}
CONDITIONAL = {"osc2_timed", "osc3_timed", *(f"osc{i}_shape_mod" for i in range(1, 4))}
STAGES = [
    (38, 804, "OSCILLATORS & NOISE", "OSCILÁTORY A ŠUM"),
    (856, 514, "MIXER", "SUMÁTOR"),
    (1384, 621, "FILTER", "FILTR"),
    (2019, 419, "AMPLIFIER", "ZESILOVAČ"),
    (2452, 618, "OUTPUT", "VÝSTUP"),
]
# Each row contains one functional group. Coordinates are CA-72 drawing units.
UPPER = [
    (260, [(154, "osc1_range", "1 RANGE"), (549, "osc1_waveform", "1 WAVEFORM")]),
    (449, [(154, "osc2_range", "2 RANGE"), (349, "osc2_frequency", "2 FREQUENCY"),
           (549, "osc2_waveform", "2 WAVEFORM")]),
    (641, [(154, "osc3_range", "3 RANGE"), (349, "osc3_frequency", "3 FREQUENCY"),
           (549, "osc3_waveform", "3 WAVEFORM"), (735, "osc3_control", "OSC. 3 CTRL")]),
    (343, [(549, "osc1_shape_mod", "MOD")]),
    (533, [(154, "osc2_timed", "TIMED"), (549, "osc2_shape_mod", "MOD")]),
    (724, [(154, "osc3_timed", "TIMED"), (549, "osc3_shape_mod", "MOD")]),
    (825, [(276, "tune", "TUNE"), (442, "glide", "GLIDE"), (761, "osc_mod", "OSC MOD")]),
    (837, [(111, "noise_type", "NOISE TYPE"), (608, "mod_mix", "MOD MIX")]),
    (229, [(947, "osc1_volume", ""), (1108, "osc1_on", "")]),
    (380, [(947, "osc2_volume", "OSC 2"), (1108, "osc2_on", "ON")]),
    (531, [(947, "osc3_volume", "OSC 3"), (1108, "osc3_on", "ON")]),
    (682, [(947, "noise_volume", "NOISE"), (1108, "noise_on", "ON"),
           (1270, "feedback", "FEEDBACK")]),
    (833, [(947, "ext_volume", "EXT INPUT"), (1108, "ext_on", "ON"),
           (1270, "overload", "OVERLOAD")]),
    (270, [(1484, "cutoff", "CUTOFF"), (1693, "emphasis", "EMPHASIS"),
           (1902, "contour_amount", "CONTOUR AMT")]),
    (437, [(1484, "filter_mode", "FILTER MODE"), (1693, "filter_poles", "POLES"),
           (1902, "filter_mod", "FILTER MOD")]),
    (596, [(1693, "keyboard_control_1", "KEYBOARD 1"),
           (1902, "keyboard_control_2", "KEYBOARD 2")]),
    (824, [(1484, "filter_attack", "ATTACK"), (1693, "filter_decay", "DECAY"),
           (1902, "filter_sustain", "SUSTAIN")]),
    (282, [(2228, "loudness_attack", "ATTACK")]),
    (480, [(2228, "loudness_decay", "DECAY")]),
    (678, [(2228, "loudness_sustain", "SUSTAIN")]),
    (270, [(2561, "volume", "VOLUME"), (2759, "main_output", "MAIN OUTPUT"),
           (2950, "a440", "A-440")]),
    (447, [(2759, "phones", "PHONES")]),
    (758, [(2560, "quality", "QUALITY"), (2750, "quality_indicator", ""),
           (2910, "power", "POWER"), (3010, "power_lamp", "")]),
]


def src(name):
    return (PANEL / "src" / name).read_text()


def array(text, name):
    return re.search(rf"const {name}:.*?= \[(.*?)\n\s*\];", text, re.S)[1]


@cache
def face():
    font = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
    return font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm


@cache
def outline(value):
    glyphs, cmap, em = face()
    shapes, bounds = [], []
    advance = 0
    for letter in value:
        glyph = glyphs[cmap[ord(letter)]]
        path = SVGPathPen(glyphs)
        bbox = BoundsPen(glyphs)
        glyph.draw(path)
        glyph.draw(bbox)
        if bbox.bounds:
            x0, y0, x1, y1 = bbox.bounds
            bounds.append((advance + x0, y0, advance + x1, y1))
            shapes.append((ord(letter), advance, path.getCommands()))
        advance += glyph.width
    return shapes, em, (
        min(b[0] for b in bounds), min(b[1] for b in bounds),
        max(b[2] for b in bounds), max(b[3] for b in bounds),
    )


def box(x, y, w, h, fill, stroke="none", r=0):
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def line(path, ink=SECONDARY, weight=2, extra=""):
    return f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{weight}" {extra}/>'


def centre_box(x, y, w, h, fill, stroke="none", r=0):
    return box(x-w/2, y-h/2, w, h, fill, stroke, r)


def circle(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


class Drawing:
    def __init__(self, height=H, width=1380, view_width=W):
        self.height, self.width, self.view_width = height, width, view_width
        self.body, self.captions, self.glyphs = [], [], {}

    def add(self, *parts):
        self.body.extend(parts)

    def text(self, value, x, y, size=26, ink=IVORY, align="middle"):
        paths, em, (x0, y0, x1, y1) = outline(value)
        scale = size / em
        cap = outline("H")[2][3] * scale
        left = x - scale * ((x0+x1)/2 if align == "middle" else x0)
        baseline = y + scale*(y0+y1)/2
        letters = []
        for code, advance, shape in paths:
            self.glyphs[code] = shape
            letters.append(f'<use href="#u{code}" x="{advance}"/>')
        self.add(f'<g role="img" aria-label="{escape(value, quote=True)}" fill="{ink}" '
                 f'transform="translate({left:g} {baseline:g}) scale({scale:g} {-scale:g})">'
                 + "".join(letters) + "</g>")
        self.captions.append((value, cap, left+x0*scale, baseline-y1*scale,
                              left+x1*scale, baseline-y0*scale))

    def geometry(self):
        glyphs = "".join(f'<path id="u{code}" d="{shape}"/>' for code, shape in self.glyphs.items())
        return f"<defs>{glyphs}</defs>" + "".join(self.body)

    def save(self, path, title):
        for value, _, l, t, r, b in self.captions:
            assert 0 <= l < r <= self.view_width and 0 <= t < b <= self.height, (path, value)
        min_gap = float("inf")
        for (a, ca, l1, t1, r1, b1), (b, cb, l2, t2, r2, b2) in combinations(self.captions, 2):
            gap = max(l1-r2, l2-r1, 0)**2 + max(t1-b2, t2-b1, 0)**2
            assert gap**0.5 >= max(ca, cb)/2, (path.name, a, b, round(gap**0.5, 2))
            min_gap = min(min_gap, gap**0.5 / max(ca, cb))
        px_h = round(self.height*self.width/self.view_width)
        xml = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{px_h}" '
               f'viewBox="0 0 {self.view_width} {self.height}"><title>{escape(title)}</title>'
               + DEFS + self.geometry() + "</svg>\n")
        ElementTree.fromstring(xml)
        path.write_text(xml)
        gap = f", minimum caption gap {min_gap:.2f} cap" if len(self.captions) > 1 else ""
        print(f"{path.name} {self.width}x{px_h}, {len(self.captions)} checked outlines{gap}")


DEFS = """<defs>
<linearGradient id="steel" x2="0.96" y2="0.69">
<stop stop-color="#596d77"/><stop offset="1" stop-color="#44545e"/></linearGradient>
<linearGradient id="cap" x2="0.7" y2="1">
<stop stop-color="#514a43"/><stop offset=".28" stop-color="#332e2b"/><stop offset="1" stop-color="#1e1c1b"/></linearGradient>
<linearGradient id="key" x2="0" y2="1">
<stop stop-color="#c8c0aa"/><stop offset=".58" stop-color="#ebe2cd"/><stop offset="1" stop-color="#ddd3bb"/></linearGradient>
<pattern id="hammer" width="39" height="35" patternUnits="userSpaceOnUse">
<path d="M2 11Q0 6 7 5T18 11 11 18 2 11M24 26Q23 20 30 19T37 24 32 31 24 26"
fill="none" stroke="#c3d0cb" stroke-width="2" opacity=".095"/>
<path d="M1 12Q7 21 16 15M24 28Q29 34 36 27" fill="none" stroke="#273940" opacity=".23"/>
</pattern>
<marker id="arrow" viewBox="0 0 12 10" refX="11" refY="5" markerWidth="12" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto">
<path d="M0 0L12 5 0 10Z" fill="#f0cb88"/></marker></defs>"""


def cases(d, y, h):
    d.add(box(0, y, W, h, EDGE), box(16, y, W-32, h, "url(#steel)"),
          box(16, y, W-32, h, "url(#hammer)"))


def glass(x, y, w, h):
    return (centre_box(x, y, w+8, h+8, "#1a2327", "#819094", 6)
            + centre_box(x, y, w, h, GLASS, "#382d22", 4))


def button(d, x, y, w, h, value="", state="released", size=23):
    d.add(centre_box(x, y, w, h, "#151b1e", "#667982", 7))
    travel = 3 if state == "pressed" else 0
    d.add(centre_box(x, y+travel, w-10, h-10, "#5c472d" if state == "selected" else "url(#cap)",
                     "#211e1b", 5))
    if value:
        d.text(value, x, y+travel, size)


def part(d, kind, x, y, w, h, label="", conditional=False, angle=None):
    if kind in {"knob", "selector"}:
        r = min(w, h)*0.39
        for a in range(-140, 141, 28):
            t = radians(a-90)
            d.add(line(f"M{x+(r+11)*cos(t):g} {y+(r+11)*sin(t):g}"
                       f"L{x+(r+17)*cos(t):g} {y+(r+17)*sin(t):g}", SECONDARY, 1.8))
        if kind == "selector":
            contour = "M0 -1.11C.15 -.94 .42 -.59 .73 -.28C1.25 .23 .83 .95 0 .95S-1.25 .23 -.73 -.28C-.42 -.59 -.15 -.94 0 -1.11Z"
        else:
            contour = "M-.51 -.88L.51 -.88 .98 0 .51 .88 -.51 .88 -.98 0Z"
        rotation = f" rotate({angle})" if angle is not None else ""
        d.add(f'<g transform="translate({x:g} {y:g}){rotation} scale({r:g})">'
              f'<path d="{contour}" fill="url(#cap)" stroke="#171513" stroke-width=".06"/>')
        if angle is not None:
            d.add(line("M0 -.23V-.75", IVORY, .055))
        d.add("</g>")
    elif kind == "display":
        d.add(glass(x, y, w, h))
    elif kind == "lamp":
        r = min(w, h)*.3
        d.add(circle(x, y, r+4, "#171d21", "#899297"), circle(x, y, r, "#4c3727"),
              line(f"M{x-r*.5:g} {y-r*.35:g}q{r*.3:g} {-r*.35:g} {r*.75:g} {-r*.26:g}", "#896b4c", 2))
    elif kind == "jack":
        d.add(circle(x, y, min(w,h)*.34, "#697174", "#202426"),
              circle(x, y, min(w,h)*.22, "#161b1d"))
    elif kind == "wheel":
        d.add(centre_box(x, y, w*.72, h*.94, "#141b1e", "#8b999b", 8),
              centre_box(x, y, w*.56, h*.74, "url(#cap)", "#1e2223", 13))
        for i in range(-4, 5):
            d.add(line(f"M{x-w*.23:g} {y+i*h*.068:g}h{w*.46:g}", "#777069", 2))
    elif kind == "toggle":
        d.add(centre_box(x, y, w*.67, h*.85, DARK, "#859296", 7),
              circle(x, y, min(w,h)*.20, "#9aa3a0", "#444b50"))
    else:
        if conditional:
            d.add(centre_box(x, y, w, h, "#354750", "#7a8c91", 5))
        else:
            button(d, x, y, w, h)
    if label:
        if kind in {"button", "tab"}:
            d.text(label, x, y, min(23, w/4) if len(label) < 8 else 19)
        else:
            d.text(label, x, y-(h/2+18), 23)


def upper(d, source, standalone=False, annotations=False):
    cases(d, 0, 925)
    d.add(box(16, 11, W-32, 67, "#333f45"), line("M17 79H3091", "#8d9c9e", 2))
    d.text("IDLE FOUNDRY", 924, 43, 28, SECONDARY, "left")
    d.text("CA-72", 2730, 43, 51)
    for x in (41, 3067):
        d.add(circle(x, 44, 11, "#a2aaa5", "#222727"), line(f"M{x-6:g} 44h12", "#282d30", 3))
    if standalone:
        d.add(glass(405, 44, 249, 70))
        for x, title in ((593, "TYPE"), (693, "MIDI"), (793, "PANIC")):
            button(d, x, 44, 86, 62, title, size=20)
    for x, w, en, cz in STAGES:
        d.add(box(x, 91, w, 817, "none", "#a5b2b3", 9), box(x+2, 93, w-4, 77, "#34454f"))
        d.text(en, x+20, 109, 31, align="left")
        d.text(cz, x+20, 146, 22, SECONDARY, "left")
    d.add(line("M49 166H3054", TRACE, 3, 'marker-end="url(#arrow)"'))
    for boundary in (849, 1377, 2012, 2445):
        d.add(line(f"M{boundary-28} 166H{boundary}", TRACE, 3, 'marker-end="url(#arrow)"'))
    # The border below oscillator 3 separates voice sources from performance controls.
    d.add(line("M196 753H823M196 753V893", SECONDARY),
          line("M862 751H1356", SECONDARY),
          line("M1401 701H1988M2037 749H2420M2469 604H3050", SECONDARY))
    d.text("PERFORMANCE", 210, 770, 16, SECONDARY, "left")
    d.text("FILTER CONTOUR", 1693, 710, 25)
    d.text("LOUDNESS CONTOUR", 2228, 794, 25)
    d.text("SYSTEM", 2478, 632, 25, SECONDARY, "left")
    d.text("OSC 1", 1200, 217, 23, align="left")
    d.text("ON", 1200, 249, 23, align="left")
    if standalone:
        d.text("FX AFTER SYNTH", 2760, 338, 24, SECONDARY)
    d.add(line("M1270 747H1189V833H1173", SECONDARY, 2, 'stroke-dasharray="6 5"'))
    for y, row in UPPER:
        for x, key, label in row:
            c = source[key]
            w, h = upper_size(c)
            if key == "phones":
                if annotations:
                    d.add(centre_box(x, y, w, h, "none", "#eed58e"))
                    d.text("PHONES · DORMANT", x, y-52, 22)
                continue
            if key == "quality_indicator":
                d.add(glass(x, y, w, h))
                continue
            if key == "noise_type":
                kind = "switch"
            else:
                kind = c["kind"]
            d.add(f'<g data-id="{key}">')
            part(d, kind, x, y, w, h, label, conditional=key in CONDITIONAL)
            if annotations:
                d.add(centre_box(x, y, w, h, "none", "#eed58e"))
            d.add("</g>")


def upper_size(c):
    l, t, r, b = c["hit"]
    if c["id"] == "quality":
        return 116, 128   # Includes the full asymmetric three-position legend target.
    if c["id"] in CONDITIONAL:
        return 112, 40   # Includes room for the source note sign or shape value.
    return r-l, b-t


def rail(d, standalone=False, active=None, example=None, top=925):
    y = top + 55
    d.add(box(0, top, W, 116, "#313e45"),
          line(f"M16 {top+2}H3092M16 {top+114}H3092", "#8b9b9f", 2))
    names = {"Keyboard": "KEYS", "Mpe": "EXP", "Lfo": "LFO", "Fx": "FX",
             "Star": "", "Prev": "", "Next": "", "Settings": "SET"}
    table = array(src("strip.rs"), "KEYS_FX" if standalone else "KEYS")
    buttons = re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", table)
    assert len(buttons) == (13 if standalone else 12)
    for x, w, name in buttons:
        button(d, float(x), y, float(w), 62, names.get(name, name.upper()),
               "selected" if name == active else "released", size=20)
        if name == "Star" and example:
            dots(d, "☆", float(x)-9, y, 4.5)
        if name in {"Prev", "Next"}:
            cx = float(x)
            direction = 1 if name == "Next" else -1
            d.add(line(f"M{cx-direction*8:g} {y-13}l{direction*15} 13 {-direction*15} 13", IVORY, 4))
    width = 1582 if standalone else 1682
    d.add(glass(262+width/2, y, width, 50))
    if example:
        dots(d, example, 312, y, 4.5)


def grip(d, y):
    d.add(line(f"M3072 {y-10}l20 -20M3084 {y-10}l8 -8M3061 {y-10}l31 -31", "#bfc9c5", 3))


FONT = {}
SEGS = {}


def load_displays(glyph_path):
    table = array(glyph_path.read_text(), "ASCII")
    for i, r in enumerate(re.findall(r"^\s*\[([^\]]+)\]", table, re.M)):
        FONT[chr(32+i)] = [int(n, 16) for n in r.split(",")]
    assert len(FONT) == 95
    hollow = re.search(r"const HOLLOW: .*?= \[([^\]]+)\];", src("presets.rs"))[1]
    FONT["☆"] = [int(n, 16) for n in hollow.split(",")]
    SEGS.update(re.findall(r"\('(.)', \"(.*?)\"\)", array(src("strip/worn.rs"), "SEGS")))
    assert len(SEGS) == 18


def dots(d, value, x, y, pitch):
    d.add(f'<g role="img" aria-label="{escape(value, quote=True)}">')
    for i, c in enumerate(value):
        for j, row in enumerate(FONT[c]):
            for n in range(5):
                if row & (16 >> n):
                    d.add(circle(x+(i*6+n)*pitch, y+(j-3)*pitch, pitch*.31, AMBER))
    d.add("</g>")


def seven(d, value, x, y, cells):
    # Geometry and segment memberships from strip/worn.rs::seven.
    pitch, ch, t = 44.0, 84*.64, 44*.19
    cw = pitch*.68
    hx = t/2+1.3
    y1, y2, y3, y4 = t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
    rects = [(hx, 0, cw-2*hx, t), (cw-t, y1, t, y2-y1), (cw-t, y3, t, y4-y3),
             (hx, ch-t, cw-2*hx, t), (0, y3, t, y4-y3), (0, y1, t, y2-y1),
             (hx, ch/2-t/2, cw-2*hx, t)]
    for i, digit in enumerate(value.rjust(cells)):
        cx = x+(i-(cells-1)/2)*pitch-cw/2
        d.add(f'<g transform="translate({cx:g} {y-ch/2:g}) skewX(-7)">')
        for segment, rect in zip("abcdefg", rects):
            d.add(box(*rect, AMBER if segment in SEGS[digit] else "#41281a", r=1))
        d.add("</g>")


def cabinet(source, width=1380, compact=False, standalone=False, active=None, example=None):
    d = Drawing(CUT if compact else H, width)
    upper(d, source, standalone)
    rail(d, standalone, active, example)
    if compact:
        grip(d, 1039)
    else:
        cases(d, CUT, H-CUT)
        grip(d, 1773)
    return d


SHORT = {
    "note_priority": "NOTE PRIORITY", "mod_wheel": "MOD", "pitch_wheel": "PITCH",
    "velocity_jack": "", "decay_on": "DECAY", "glide_on": "GLIDE",
    "pressure_mod": "PRESSURE MOD", "timbre_mod": "TIMBRE MOD",
    "global.placement.center": "CENTER", "global.placement.even": "EVEN",
    "arp.up_down": "UP/DOWN",
}


def lower_control(d, c, live):
    key = c["id"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    w, h = r-l, b-t
    kind = c["kind"]
    name = SHORT.get(key, c["label"])
    if kind == "display":
        if key.endswith(".name") or key == "keyboard_range":
            d.add(glass(x, y, w, h))
            if live:
                dots(d, "F2  C6" if key == "keyboard_range" else "MACRO " + key[5], x-w/2+12, y, 3)
        elif h == 84:
            d.add(glass(x, y, w, h))
            if live:
                seven(d, "0" if w > 156 else "10", x, y, 4 if w > 156 else 3)
        else:
            d.add(glass(x, y, w, h))
            if (key.endswith(".scope") or key == "exp.response") and live:
                d.add(line(f"M{x-w*.42:g} {y+h*.29:g}q{w*.21:g} {-h*.58:g} {w*.42:g} 0"
                           f"t{w*.42:g} 0", AMBER, 3))
    elif key.startswith("velocity_lamp"):
        d.add(centre_box(x, y, w, h, "#463023", "#77746a", 2))
    else:
        if key.startswith("lfo"):
            name = re.sub(r"^LFO [1-4] ", "", name).split(" (")[0]
        if key == "double":
            name = "DETUNE"
        if key == "note_priority":
            w, h = 124, 92
        if key in {"pitch_wheel", "mod_wheel"}:
            x += -4 if key == "pitch_wheel" else 4
            w, h = 126, 276.5
        part(d, kind, x, y, w, h, name)


def lower_panel(d, inventory, page, live=False, macros=False, heading=True):
    left = "macro" if macros else "wheels"
    d.add(box(36, 1055, 324, 690, "none", "#9ba9a9", 7),
          box(378, 1055, 2694, 690, "none", "#9ba9a9", 7))
    if not macros:
        d.text("PERFORMANCE", 57, 1083, 19, SECONDARY, "left")
        d.text("VELOCITY", 65, 1389, 20, SECONDARY, "left")
    if heading and page not in {"keys", "lfo"}:
        d.text({"global": "VOICE & GAIN", "exp": "EXPRESSION"}[page], 400, 1081, 24, SECONDARY, "left")
    for c in inventory:
        if c["surface"] in {left, page} and not c["id"].startswith("key."):
            lower_control(d, c, live)
    if page == "keys":
        keyboard(d)
    if page == "lfo":
        for n in range(1, 5):
            x = 381 + (n-1)*675
            d.add(line(f"M{x} 1057V1743", "#83979b"))
            d.text(f"LFO {n}", x+22, 1081, 22, SECONDARY, "left")


def keyboard(d):
    x0, y0, x1, y1 = (414, 1122, 3038, 1728)
    pitch = (x1-x0)/26
    notch = y0+(y1-y0)*.66+5
    sharps = {1: -.12, 3: .12, 6: -.15, 8: 0, 10: .15}
    keys = []
    x = x0
    for note in range(41, 85):
        step = note % 12
        if step in sharps:
            centre = x-1+sharps[step]*pitch
            keys.append((note, centre-pitch*.25, centre+pitch*.25))
        else:
            keys.append((note, x, x+pitch-2))
            x += pitch
    assert len([k for k in keys if k[0]%12 in sharps]) == 18
    d.add(box(x0-12, y0-12, x1-x0+24, y1-y0+24, "#252a2d", "#b9b8aa", 4))
    for i, (note, l, r) in enumerate(keys):
        if note%12 in sharps:
            continue
        sl = keys[i-1][2]+3 if i > 0 and keys[i-1][0]%12 in sharps else l
        sr = keys[i+1][1]-3 if i < 43 and keys[i+1][0]%12 in sharps else r
        d.add(f'<path d="M{sl:g} {y0}H{sr:g}V{notch:g}H{r:g}V{y1}H{l:g}'
              f'V{notch:g}H{sl:g}Z" fill="url(#key)" stroke="#4e4b43" stroke-width="2"/>')
    for note, l, r in keys:
        if note%12 in sharps:
            d.add(box(l, y0, r-l, notch-y0-5, "url(#cap)", "#131516", 2))
    print("Keyboard geometry drawn from source at MIDI 41: 26 natural and 18 accidental keys")


def replace_bay(d, y, height, left=16, right=3092):
    d.captions = [c for c in d.captions if c[5] <= y or c[3] >= y+height
                  or c[4] <= left or c[2] >= right]
    d.add(box(left, y, right-left, height, "#465a63", "#879a9d", 5),
          box(left, y, right-left, height, "url(#hammer)"))


def preset_drawer(d, state):
    replace_bay(d, CUT, H-CUT)
    for x, name in [(63, "FIND"), (814, "PRESETS"), (2354, "PRESET")]:
        d.text(name, x, CUT+31, 27, align="left")
    for x, y, w, h in [(63, 51, 687, 47), (63, 110, 687, 597), (814, 51, 1476, 656),
                       (2354, 244, 678, 463)]:
        d.add(glass(x+w/2, CUT+y+h/2, w, h))
    for i, name in enumerate(["ALL", "FACTORY", "MINE", "FAVORITES"]):
        button(d, 930+i*261, CUT+83, 208, 44, name, "selected" if i == 0 else "released")
    for i, name in enumerate(["RENAME", "TAGS", "DELETE", "REVERT", "SAVE AS", "RESTORE",
                              "MIDI LEARN", "CLOSE", "INIT"]):
        if name == "INIT":
            button(d, 2965, CUT+31, 136, 45, name, size=23)
        else:
            button(d, 2422+(i%4)*181, CUT+(99,197)[i//4], 164, 61, name, size=23)
    dots(d, "BASS", 92, CUT+74, 4.5)
    for i, value in enumerate(["BASS", "LEAD", "PAD", "KEYS", "PERCUSSION"]):
        dots(d, value, 98, CUT+147+i*52, 4)
    if state == "midi":
        left = ["MIDI ASSIGNMENTS", "CUTOFF                   CC 74", "MOD WHEEL                CC 01",
                "ENTER: LEARN   DELETE: REMOVE   ESC: CANCEL"]
        right = ["MIDI LEARN", "MOVE A CONTROLLER", "ESC: CANCEL"]
    else:
        left = ["NAME                     ORIGIN            TAGS", "> LOW CURRENT            MINE              BASS",
                "  BIKE COIL              FACTORY           BASS", "  BENCH PULSE            MINE              BASS"]
        right = {
            "browse": ["LOW CURRENT", "YOUR PRESET", "BASS"],
            "save": ["SAVE AS", "NAME: LOW CURRENT", "TAGS: BASS", "ENTER: SAVE  ESC: KEEP"],
            "rename": ["RENAME IT", "LOW CURRENT", "ENTER: RENAME  ESC: KEEP"],
            "tags": ["ITS TAGS, COMMAS BETWEEN", "BASS, LEAD", "ENTER: SAVE  ESC: KEEP"],
            "delete": ["DELETE LOW CURRENT?", "RESTORE BRINGS IT BACK", "ENTER: DELETE  ESC: KEEP"],
        }[state]
    for x, y, values in [(845, CUT+144, left), (2386, CUT+277, right)]:
        for i, value in enumerate(values):
            dots(d, value, x, y+i*51, 4)


def fx_drawer(d, state):
    occupied = state not in {"chain", "effects"}
    depth = 370 if occupied else 170
    replace_bay(d, CUT, depth, 373, 3080)
    for i in range(4):
        cx = 600+625.75*i
        d.text(f"SLOT {i+1}", cx, 1070, 23)
        d.add(glass(cx, 1121, 400, 50))
        name = ({0: "BENCH DELAY", 1: "+ ADD EFFECT"} if occupied else {0: "+ ADD EFFECT"}).get(i)
        if name:
            dots(d, name, cx-174, 1121, 4)
        if i == 0 and occupied:
            button(d, cx+295, 1121, 150, 60, "ON",
                   "released" if state == "fault" else "selected")
        if state == "pins" and i == 0:
            for k, caption in enumerate(["TIME", "WIDTH", "FEEDBACK", "MIX"]):
                x = cx-128.75+142.5*k
                d.add(glass(x, 1237, 134, 40))
                dots(d, caption[:7], x-61, 1237, 2.8)
                part(d, "knob", x, 1329, 114, 114, angle=34)
    button(d, 2980, 1121, 150, 60, "LOCK")
    if state == "fault":
        dots(d, "NOT RESPONDING", 426, 1184, 4)
    if state in {"effects", "parameters", "fault"}:
        x, y, w, h = (380, CUT+170, 1480, 540)
        replace_bay(d, y, h, x, x+w)
        d.add(glass(x+w/2, y+h/2, w-34, h-34))
        values = {
            "effects": ["ADD EFFECT", "FIND                   NAME  MAKER  TYPE  RECENT",
                        "> BENCH DELAY          DELAY", "  STUDIO ECHO          DELAY"],
            "parameters": ["PARAMETERS", "FIND                   ALL  PINNED",
                           "> TIME                 240 MS      PIN",
                           "  FEEDBACK             22          PIN"],
            "fault": ["BENCH DELAY", "NOT RESPONDING", "TRY AGAIN", "REPLACE...", "REMOVE"],
        }[state]
        for i, value in enumerate(values):
            dots(d, value, x+44, y+57+i*57, 4)


def panel_overlay(d, x, y, w, title, rows, row_h=49, step_values=()):
    h = len(rows)*row_h+88
    # One physical overlay owns the covered captions.
    replace_bay(d, y, h, x, x+w)
    d.add(box(x, y, w, h, "#242c32", "#b4a38a", 9),
          line(f"M{x+19:g} {y+65:g}H{x+w-19:g}", "#87928e", 2))
    d.text(title, x+27, y+33, 27, TRACE, "left")
    for i, label in enumerate(rows):
        cy = y+84+row_h*(i+.5)
        d.add(box(x+15, cy-row_h/2+3, w-30, row_h-6, "#303a40", r=4))
        d.text(label, x+31, cy, 23, align="left")
        if step_values:
            d.text(step_values[i], x+w*.51, cy, 23, SECONDARY, "left")


def studies(d):
    d.add(box(0, 0, W, d.height, EDGE), box(22, 22, W-44, d.height-44, "url(#steel)"),
          box(22, 22, W-44, d.height-44, "url(#hammer)"))
    d.text("PARTS AND TRAVEL STUDY", 62, 70, 44, align="left")
    d.text("ORTHOGRAPHIC DRAWING · SOURCE STATES", 62, 119, 24, SECONDARY, "left")
    for x, label, kind, w, h in [
        (186, "HEX POT", "knob", 146, 146), (524, "CHICKENHEAD", "selector", 146, 146),
        (862, "ROCKER", "switch", 120, 62), (1200, "LEVER", "toggle", 112, 128),
        (1538, "WHEEL", "wheel", 110, 211), (1876, "ROUTING JACK", "jack", 70, 70),
        (2214, "DARK LAMP", "lamp", 87, 87), (2552, "POWER", "switch", 52, 128),
        (2890, "PHONES · DORMANT", "jack", 68, 68),
    ]:
        part(d, kind, x, 288, w, h, angle=25 if kind in {"knob", "selector"} else None)
        d.text(label, x, 437)
    for x, label, fill, depth, length in [
        (186, "WHITE · RELEASED", "url(#key)", 0, 220),
        (524, "WHITE · DOWN", "url(#key)", 10, 220),
        (862, "BLACK · RELEASED", "url(#cap)", 0, 160),
        (1200, "BLACK · DOWN", "url(#cap)", 8, 160),
    ]:
        d.add(box(x-62, 526, 124, 240, "#26343a", "#879694", 5),
              box(x-48, 535+depth, 96, length-depth*2, fill, "#141b20", 3))
        d.text(label, x, 804, 23)
    button(d, 1538, 603, 126, 62, "TIMED", "pressed")
    button(d, 1538, 686, 126, 62, "TIMED")
    d.text("KEYCAP TRAVEL", 1538, 804, 23)
    d.add(glass(1876, 650, 300, 72), glass(2214, 650, 160, 84), glass(2552, 650, 185, 115))
    dots(d, "LOW CURRENT", 1750, 650, 4.3)
    seven(d, "120", 2214, 650, 3)
    d.text("DOT MATRIX", 1876, 804, 23)
    d.text("SEVEN SEGMENT", 2214, 804, 23)
    d.text("QUALITY APERTURE", 2552, 804, 23)
    d.add(circle(2890, 650, 31, "#939b96", "#232a2d"), line("M2874 650h32", "#24292c", 5))
    d.text("SLOTTED FASTENER", 2890, 804, 23)
    d.add(line("M186 895h120m56 -13v26m169 -13h159", TRACE, 4, 'marker-end="url(#arrow)"'))
    d.text("SILKSCREEN ARROW", 854, 895, 23)
    d.text("QUALITY MOTION, LAMP DRIVE AND KEY HINGES REQUIRE PHYSICAL STUDIES",
           1788, 895, 25, SECONDARY)


MENU_STUDIES = {
    "settings": (2158, 1052, 920, "SETTINGS",
                 ["LOOK · REALISTIC / CLASSIC", "LETTERING · STANDARD / LARGE",
                  "TICKS & TITLES · STANDARD / QUIET", "FREQUENCY DIALS · SEMITONES / HARDWARE",
                  "SIZE…", "WHAT’S NEW…", "HOVER CABLES: ON", "MOD WHEEL SOURCE…", "INPUT & TIMBRE…"]),
    "settings-compact": (2158, 420, 920, "SETTINGS",
                         ["REALISTIC", "CLASSIC", "STANDARD LETTERING", "LARGE LETTERING",
                          "SIZE…", "WHAT’S NEW…", "HOVER CABLES: ON", "CHOOSE SOURCE…", "INPUT & TIMBRE…"]),
    "settings-standalone": (2158, 1052, 920, "SETTINGS",
                            ["REALISTIC / CLASSIC", "LETTERING", "TICKS & TITLES", "SIZE…",
                             "WHAT’S NEW…", "HOVER CABLES: ON", "INPUT & TIMBRE…",
                             "AUDIO & MIDI…", "AGENTS · ALLOW / OFF", "SETUP…"]),
    "size": (2480, 1044, 595, "SIZE", ["75%", "100%", "125%", "150%", "200%", "FIT TO SCREEN"]),
    "wheel": (168, 1222, 695, "PITCH / MOD WHEEL", ["BEND RANGE…", "MIDI LEARN…",
              "MIDI ASSIGNMENTS…", "CANCEL MIDI LEARN"]),
    "wheel-source": (2264, 1060, 806, "MOD WHEEL SOURCE", ["CHOOSE SOURCE…", "DEFAULT / CC 1",
                     "CHOOSE CONTROLLER…", "CANCEL MIDI LEARN"]),
    "mpe": (2264, 1060, 806, "MPE INPUT & TIMBRE", ["MPE INPUT", "AUTO", "LOWER ZONE", "OFF",
             "TIMBRE REST · LOW / CENTER"]),
    "oscillator": (635, 286, 743, "OSCILLATOR 1 WAVEFORM", ["STEPPED", "CONTINUOUS",
                    "MIDI LEARN…", "MIDI ASSIGNMENTS…"]),
    "lfo": (475, 1394, 698, "LFO 1 WAVEFORM", ["STEPPED", "CONTINUOUS", "REVERSE", "MIDI LEARN…"]),
    "lfo-routing": (741, 1328, 738, "LFO 1", ["ASSIGN TO…", "COLOUR…", "EDGES…", "REMOVE ALL"]),
    "macro": (270, 1281, 730, "MACRO 1", ["RENAME…", "COLOUR…", "ASSIGN TO…", "REMOVE ALL"]),
    "glide": (490, 577, 637, "GLIDE", ["RANGE…", "MIDI LEARN…", "MIDI ASSIGNMENTS…"]),
    "quality": (1966, 506, 680, "QUALITY", ["LO", "HI", "ULTRA", "SHUTTER"]),
    "fx-slot": (478, 1121, 742, "BENCH DELAY", ["OPEN", "PARAMETERS…", "REPLACE…", "REMOVE"]),
    "fx-pin": (488, 1276, 742, "TIME", ["VALUE…", "REPIN…", "UNPIN", "MIDI LEARN…"]),
    "entry": (1515, 276, 673, "CUTOFF FREQUENCY", ["2000 HZ", "ENTER TO SET · ESC TO CANCEL"]),
    "release-notes": (667, 549, 1765, "WHAT’S NEW", ["CA-72", "RELEASE NOTES", "SCROLL TO READ", "CLOSE"]),
    "realtime": (1410, 810, 1510, "AUDIO PRIORITY", ["AUDIO IS RUNNING WITHOUT REAL-TIME PRIORITY", "CLOSE"]),
}


def audio_midi(d, state):
    d.add(box(0, 0, W, H, "#111415", "none"))
    d.captions.clear()
    rows = ["OUTPUT DEVICE", "OUTPUT CHANNELS", "EXTERNAL INPUT", "INPUT CHANNELS",
            "SAMPLE RATE", "BUFFER REQUEST", "MIDI INPUTS", "MIDI CHANNEL", "TEMPO"]
    values = ["SYSTEM DEFAULT", "1 / 2", "DISABLED", "INPUT IS DISABLED", "DEVICE DEFAULT",
              "128 FRAMES", "AUTOMATIC", "ALL", "120 BPM"]
    panel_overlay(d, 360, 155, 2380, "AUDIO & MIDI", rows, 126, values)
    if state == "choice":
        panel_overlay(d, 1580, 790, 980, "SAMPLE RATE", ["DEVICE DEFAULT", "44100 HZ", "48000 HZ", "96000 HZ"])
    button(d, 2227, 1454, 260, 65, "CANCEL")
    button(d, 2528, 1454, 260, 65, "APPLY" if state == "apply" else "DONE")
    if state == "apply":
        d.text("CHECKING AUDIO SETTINGS", 419, 1454, 23, SECONDARY, "left")


def modulation_overlay(d):
    d.add(line("M102 1263C243 1605 1341 1495 1484 270", "#141b19", 13),
          line("M102 1263C243 1605 1341 1495 1484 270", "#e1a864", 7),
          circle(1484, 270, 74, "none", "#ffc479"))
    panel_overlay(d, 1554, 301, 710, "MACRO 1 → CUTOFF",
                  ["DEPTH      +25%", "REMOVE", "REMOVE ALL"])


def source_comparison(inventory, output):
    official_path = PANEL / "packs/official/layout.toml"
    official = tomllib.loads(official_path.read_text())
    old = {c["param"]: (c["at"][0], c["at"][1]+130) for c in official["control"]}
    f = official["fixtures"]
    for key, k in [("power", "power"), ("power_lamp", "lamp"), ("overload", "overload"),
                   ("quality_indicator", "ultra"), ("phones", "phones")]:
        old[key] = f[k][0], f[k][1]+130
    proposed = {key: (x,y) for y, row in UPPER for x, key, label in row}
    assert len(proposed) == sum(len(row) for _, row in UPPER)
    source_ids = {c["id"] for c in inventory if c["surface"] == "upper"}
    assert old.keys() == proposed.keys() == source_ids, (old.keys()^proposed.keys(), source_ids^proposed.keys())
    print(f"Official layout SHA-256 {sha256(official_path.read_bytes()).hexdigest()}")
    print(f"Upper layout static source comparison: {len(old)-len(FIXTURES)} layout controls + "
          f"{len(FIXTURES)} fixtures, 0 missing, 0 extra, 0 duplicate")
    print("Source comparison excludes live Params::param_map(), manifest elements and renderer hit testing.")
    hits = []
    with (output / "upper-placement.tsv").open("w") as file:
        print("id\tstock_x\tstock_y\ttheme_x\ttheme_y\tplanned_hit_w\tplanned_hit_h", file=file)
        source = {c["id"]: c for c in inventory}
        for key, (x,y) in proposed.items():
            w, h = upper_size(source[key])
            l, t, r, b = x-w/2, y-h/2, x+w/2, y+h/2
            assert 16 <= l < r <= W-16 and 91 <= t < b <= 908, key
            hits.append((key,l,t,r,b))
            print(key, *old[key], x, y, w, h, sep="\t", file=file)
        for (a,l,t,r,b),(aa,ll,tt,rr,bb) in combinations(hits, 2):
            assert not (min(r,rr) > max(l,ll) and min(b,bb) > max(t,tt)), (a, aa)
    print("53 proposed upper core envelopes in bounds with zero positive-area overlap")
    counts = Counter(c["surface"] for c in inventory)
    print(f"{len(inventory)} synchronized planning placements across {len(counts)} inventory groups")
    for name, n in sorted(counts.items()):
        print(f"  {name}: {n}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--glyph-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    def save(d, stem, title):
        d.save(args.output / (stem + ".svg"), title)

    inventory = tomllib.loads(args.inventory.read_text())["controls"]
    assert len({c["id"] for c in inventory}) == len(inventory)
    source = {c["id"]: c for c in inventory}
    load_displays(args.glyph_source)
    print(f"Planning input SHA-256 {sha256(args.inventory.read_bytes()).hexdigest()}")
    print(f"Locked plugin-kit glyph source SHA-256 {sha256(args.glyph_source.read_bytes()).hexdigest()}")
    source_comparison(inventory, args.output)

    default = cabinet(source)
    lower_panel(default, inventory, "global")
    save(default, "default", "CA-72 Eastern Bloc Lab Instrument / hosted full, neutral")
    native_width = cabinet(source, width=3840)
    lower_panel(native_width, inventory, "global")
    assert native_width.geometry() == default.geometry()
    print("Default and 3840-wide vector drawing have identical geometry and layers")
    save(native_width, "default-3840-vector", "CA-72 fully expanded placement at 3840-wide vector scale")
    min_width = cabinet(source, width=860)
    lower_panel(min_width, inventory, "global")
    assert min_width.geometry() == default.geometry()
    save(min_width, "minimum-width", "CA-72 hosted full at the source minimum width")
    save(cabinet(source, compact=True), "compact", "CA-72 hosted compact")
    save(cabinet(source, compact=True, standalone=True), "compact-standalone", "CA-72 standalone compact")
    d = Drawing(610)
    cases(d, 0, d.height)
    d.text("HOSTED RAIL · 12 KEYS", 49, 63, 33, align="left")
    rail(d, example="LOW CURRENT", top=100)
    d.text("PRESET NAME AND DRAWER", 262, 247, 25, SECONDARY, "left")
    d.text("PAGE KEYS", 2400, 247, 25, SECONDARY, "left")
    d.text("EFFECTS RAIL · 13 KEYS", 49, 337, 33, align="left")
    rail(d, standalone=True, active="Fx", example="LOW CURRENT", top=374)
    d.text("NAME GLASS SHORTENS FOR FX", 262, 522, 25, SECONDARY, "left")
    d.text("FX IS INSERTED BEFORE EXP", 2490, 522, 25, SECONDARY, "left")
    save(d, "lower-rail-study", "CA-72 stock-width hosted and effects rail variants")
    overlay = Drawing(925)
    upper(overlay, source, annotations=True)
    save(overlay, "upper-envelope-study", "CA-72 upper control-envelope placement study")
    for page, active in [("global", "Global"), ("keys", "Keyboard"), ("lfo", "Lfo"),
                         ("macro", "Macro"), ("exp", "Mpe")]:
        d = cabinet(source, active=active, example="LOW CURRENT")
        lower_panel(d, inventory, "global" if page == "macro" else page, True, page == "macro")
        save(d, f"lower-{page}", f"CA-72 {page.upper()} and preset rail state study")
    d = cabinet(source, active="Arp")
    lower_panel(d, inventory, "keys")
    replace_bay(d, CUT, 265, 373, 3080)
    for c in inventory:
        if c["surface"] == "arp":
            lower_control(d, c, True)
    save(d, "overlay-arp", "CA-72 ARP drawer over KEYS with the performance bay alongside")
    for state in ["browse", "save", "rename", "tags", "delete", "midi"]:
        d = cabinet(source, example="LOW CURRENT")
        preset_drawer(d, state)
        save(d, f"overlay-presets-{state}", f"CA-72 Presets / {state}")
    for state in ["chain", "pins", "effects", "parameters", "fault"]:
        d = cabinet(source, standalone=True, active="Fx", example="LOW CURRENT")
        lower_panel(d, inventory, "global")
        fx_drawer(d, state)
        save(d, f"overlay-fx-{state}", f"CA-72 standalone FX / {state}")
    for key, (x,y,w,title,rows) in MENU_STUDIES.items():
        compact = key == "settings-compact"
        d = cabinet(source, compact=compact, standalone=key in {"settings-standalone", "wheel", "fx-slot", "fx-pin"},
                    example="LOW CURRENT")
        if not compact:
            lower_panel(d, inventory, ("lfo" if key.startswith("lfo") else "global"), macros=key == "macro")
        if key.startswith("fx-"):
            fx_drawer(d, "pins")
        panel_overlay(d, x, y, w, title, rows)
        save(d, f"overlay-{key}", f"CA-72 menu and notice study / {title}")
    for state in ["clean", "choice", "apply"]:
        d = cabinet(source, standalone=True)
        audio_midi(d, state)
        save(d, f"overlay-audio-midi-{state}", f"CA-72 standalone Audio & MIDI / {state}")
    d = Drawing(800, 720)
    panel_overlay(d, 70, 60, 2968, "CA-72 COULD NOT START", ["THE AUDIO DEVICE COULD NOT BE OPENED", "CLOSE"], 180)
    save(d, "standalone-error", "CA-72 standalone startup error window")
    d = cabinet(source, active="Macro")
    lower_panel(d, inventory, "global", macros=True)
    modulation_overlay(d)
    save(d, "overlay-modulation", "CA-72 modulation cable, target ring and depth entry")
    d = Drawing(965)
    studies(d)
    save(d, "parts-and-travel", "CA-72 vector study of parts, source glyphs and key travel")


if __name__ == "__main__":
    main()
