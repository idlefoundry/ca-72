"""Draw the Exchange Switchboard elevations without opening a GUI or building CA-72."""
import argparse
import itertools
import json
import math
import re
import tomllib
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from inventory import ROOT, SHIFT

WIDTH, HEIGHT, COLLAPSED = 3108, 1920, 1186
IVORY, BRASS, SAGE = "#f2e4ca", "#d2b17b", "#adb79e"
AMBER = "#ff7028"  # strip::worn::ORANGE
MANIFEST = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
INDEX = {c["id"]: c for c in MANIFEST}
DEFS = """
<defs>
  <linearGradient id="wood" x2="0" y2="1">
    <stop stop-color="#9c7145"/><stop offset=".13" stop-color="#634025"/>
    <stop offset=".45" stop-color="#795331"/><stop offset=".9" stop-color="#523721"/>
    <stop offset="1" stop-color="#372619"/>
  </linearGradient>
  <pattern id="grain" width="384" height="41" patternUnits="userSpaceOnUse">
    <path d="M0 5 Q90 -2 165 5 T384 5 M0 14 Q40 20 120 14 T230 14 T384 14 M0 24 Q76 18 155 24 T384 24 M0 35 Q86 40 170 35 T384 35" fill="none" stroke="#2c170d" opacity=".24" stroke-width="1.7"/>
    <path d="M12 10 l54 -1 m38 16 l34 -1 m88 7 l87 -2 M35 37 l67 -2" fill="none" stroke="#dfad75" opacity=".32" stroke-width="1.5"/>
  </pattern>
  <linearGradient id="brass" x2=".13" y2="1">
    <stop stop-color="#d2b17b"/><stop offset=".28" stop-color="#a68350"/>
    <stop offset=".74" stop-color="#85653c"/><stop offset="1" stop-color="#ba985f"/>
  </linearGradient>
  <linearGradient id="body" x2=".12" y2="1">
    <stop stop-color="#4e473c"/><stop offset=".32" stop-color="#39342b"/>
    <stop offset="1" stop-color="#25231e"/>
  </linearGradient>
  <radialGradient id="wash" cx=".31" cy=".1" r=".86">
    <stop stop-color="#e8ba70" stop-opacity=".15"/><stop offset="1" stop-color="#e8ba70" stop-opacity="0"/>
  </radialGradient>
  <marker id="audio" viewBox="0 0 12 12" markerWidth="14" markerHeight="14" markerUnits="userSpaceOnUse" refX="11" refY="6" orient="auto">
    <path d="M0 0 L12 6 L0 12 Z" fill="#d2b17b"/>
  </marker>
  <marker id="control" viewBox="0 0 12 12" markerWidth="14" markerHeight="14" markerUnits="userSpaceOnUse" refX="11" refY="6" orient="auto">
    <path d="M0 0 L12 6 L0 12 Z" fill="#adb79e"/>
  </marker>
</defs>"""

FONT = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
GLYPHS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()


@lru_cache
def outline(word):
    fragments, boxes = [], []
    x = 0
    for character in word:
        glyph = GLYPHS[CMAP[ord(character)]]
        bounds, paths = BoundsPen(GLYPHS), SVGPathPen(GLYPHS)
        glyph.draw(bounds)
        glyph.draw(paths)
        if bounds.bounds:
            l, t, r, b = bounds.bounds
            boxes.append((x + l, t, x + r, b))
            fragments.append(f'<path transform="translate({x} 0)" d="{paths.getCommands()}"/>')
        x += glyph.width + 16
    return "".join(fragments), (min(b[0] for b in boxes), min(b[1] for b in boxes),
                                 max(b[2] for b in boxes), max(b[3] for b in boxes))


CAP = outline("H")[1][3]


class Drawing:
    def __init__(self, title, height=HEIGHT):
        self.title, self.height = title, height
        self.svg = []
        self.captions = []
        self.caption_index = 0
        self.bodies = {}
        self.static_plate = False

    def add(self, xml):
        self.svg.append(xml)

    def rect(self, x, y, w, h, fill, radius=0, stroke="none", line=1):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius:g}" fill="{fill}" stroke="{stroke}" stroke-width="{line:g}"/>')

    def circle(self, x, y, r, fill, stroke="none", line=1):
        self.add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="{line:g}"/>')

    def route(self, path, control=False, arrow=False, width=3):
        color = SAGE if control else BRASS
        marker = "control" if control else "audio"
        style = ' stroke-dasharray="9 7"' if control else ""
        if arrow:
            style += f' marker-end="url(#{marker})"'
        self.add(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}"{style}/>')

    def text(self, value, x, y, cap=23, color=IVORY, max_width=None, align="center"):
        paths, (left, bottom, right, top) = outline(value)
        sy = cap / CAP
        sx = sy * .88
        if max_width and (right - left) * sx > max_width:
            sx = max_width / (right - left)
        width = (right - left) * sx
        l = x if align == "left" else x - width / 2
        t = y - (top - bottom) * sy / 2
        css_id = f"ink-{self.caption_index}"
        self.caption_index += 1
        self.captions.append((value, (l, t, l + width, t + (top - bottom) * sy), cap, css_id))
        self.add(f'<g id="{css_id}" aria-label="{escape(value, {chr(34): "&quot;"})}" transform="translate({l-left*sx:.6f} {y+(top+bottom)*sy/2:.6f}) scale({sx:.7f} {-sy:.7f})" fill="{color}">{paths}</g>')

    def write(self, path):
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{self.height}" viewBox="0 0 {WIDTH} {self.height}">\n<title>{escape(self.title)}</title>\n{DEFS}\n' +
                        "\n".join(self.svg) + "\n</svg>\n")


def screw(d, x, y):
    d.circle(x, y, 11, "#21160d")
    d.circle(x, y, 8, "url(#brass)")
    d.add(f'<path d="M{x-4} {y+3} l8 -6" stroke="#38291b" stroke-width="2"/>')


def deck(d):
    d.rect(0, 0, WIDTH, d.height, "#171410")
    d.rect(8, 8, WIDTH - 16, d.height - 16, "url(#wood)", 31)
    d.rect(8, 8, WIDTH - 16, d.height - 16, "url(#grain)", 31)
    d.rect(46, 119, 3016, d.height - 151, "#24211d", 14, "#161310", 5)
    d.rect(48, 120, 3012, d.height - 155, "url(#wash)", 10)
    for x in (29, 3079):
        for y in (64, 1043):
            screw(d, x, y)
    d.rect(1105, 24, 898, 83, "#2b231b", 9, "#a68350", 2)
    d.text("CA-72   EXCHANGE SWITCHBOARD", 1554, 66, 35, IVORY, 804)


def station(d, x0, x1, y0, y1, heading, color=BRASS, heading_offset=31):
    d.rect(x0, y0, x1 - x0, y1 - y0, "#211f1b", 11, "#7d653f", 2)
    d.text(heading, (x0 + x1) / 2, y0 + heading_offset, 24, color, x1 - x0 - 34)


def labelled_parts(d, ids, glyphs, samples=None):
    for control_id in ids:
        c = INDEX[control_id]
        if control_id != "phones":
            part(d, c, glyphs=glyphs, value=(samples or {}).get(control_id))


def blank_glass(d, x, y, w, h):
    d.rect(x - w / 2, y - h / 2, w, h, "url(#brass)", min(8, h / 4))
    d.rect(x - w / 2 + 5, y - h / 2 + 5, w - 10, h - 10, "#1b1610", min(5, h / 4))


def dot_matrix(d, value, x, y, w, h, glyphs):
    rows = [glyphs[ord(c) - 32] for c in value]
    pitch = min(5, (w - 20) / (6 * len(value) - 1), (h - 10) / 8)
    for i, bits in enumerate(rows):
        for row, mask in enumerate(bits):
            for col in range(5):
                if mask & (1 << (4 - col)):
                    d.circle(x + (i * 6 + col - (6 * len(value) - 2) / 2) * pitch,
                             y + (row - 3) * pitch, .36 * pitch, AMBER)


def seven_segments(d, value, x, y, w, h):
    # strip/worn.rs::seven and strip::{DIGIT_PITCH,DIGIT_HEIGHT}.
    mapping = dict(zip("0123456789-", ("abcdef", "bc", "abged", "abgcd", "fgbc",
                                       "afgcd", "afgedc", "abc", "abcdefg", "abcdfg", "g")))
    pitch = 44
    cw, ch, t = pitch * .68, 84 * .64, pitch * .19
    hx = t / 2 + 1.3
    y1, y2, y3, y4 = t / 2 + 1.2, ch / 2 - 1.2, ch / 2 + 1.2, ch - t / 2 - 1.2
    boxes = dict(a=(hx, 0, cw-2*hx, t), g=(hx, ch/2-t/2, cw-2*hx, t),
                 d=(hx, ch-t, cw-2*hx, t), f=(0, y1, t, y2-y1), b=(cw-t, y1, t, y2-y1),
                 e=(0, y3, t, y4-y3), c=(cw-t, y3, t, y4-y3))
    cells = max(1, int(round((w - 14) / pitch)))
    lit = []
    for char in value:
        if char == "." and lit:
            lit[-1] = (lit[-1][0], True)
        else:
            lit.append((char, False))
    for i, (char, decimal) in enumerate(([(None, False)] * cells + lit)[-cells:]):
        x0 = x + w / 2 - 12 - pitch * (cells - i) + (pitch - cw) / 2
        d.add(f'<g transform="translate({x0:g} {y-ch/2:g}) skewX(-7)">')
        for segment, (sx, sy, sw, sh) in boxes.items():
            d.rect(sx, sy, sw, sh, AMBER if segment in mapping.get(char, "") else "#2c2017", t / 2)
        d.circle(cw + t * .57, ch - t / 2, t * .34, AMBER if decimal else "#2c2017")
        d.add("</g>")


UPPER_LABEL = dict(
    osc1_range="RANGE", osc2_range="RANGE", osc3_range="RANGE",
    osc1_waveform="WAVEFORM", osc2_waveform="WAVEFORM", osc3_waveform="WAVEFORM",
    osc1_shape_mod="MOD", osc2_shape_mod="MOD", osc3_shape_mod="MOD", osc2_timed="TIMED",
    osc3_timed="TIMED", osc2_frequency="FREQUENCY", osc3_frequency="FREQUENCY",
    osc3_control="OSC 3 CONTROL", osc1_volume="OSC 1", osc2_volume="OSC 2", osc3_volume="OSC 3",
    osc1_on="ON", osc2_on="ON", osc3_on="ON", noise_on="ON", ext_on="ON",
    noise_volume="NOISE", ext_volume="EXTERNAL", feedback="FEEDBACK",
    noise_type="WHITE / PINK", cutoff="CUTOFF", emphasis="EMPHASIS",
    contour_amount="CONTOUR", filter_mode="MODE", filter_poles="POLES", filter_mod="FILTER MOD",
    keyboard_control_1="KEYBOARD 1", keyboard_control_2="KEYBOARD 2",
    filter_attack="ATTACK", filter_decay="DECAY", filter_sustain="SUSTAIN",
    loudness_attack="ATTACK", loudness_decay="DECAY", loudness_sustain="SUSTAIN",
    volume="VOLUME", main_output="MAIN OUTPUT", glide="GLIDE", osc_mod="OSC MOD",
    mod_mix="MOD MIX", quality="QUALITY", a440="A-440", power="POWER",
    power_lamp="", quality_indicator="", overload="OVERLOAD", phones="PHONES",
)
LABELS = {
    **UPPER_LABEL, "pitch_wheel": "PITCH", "mod_wheel": "MODULATION",
    "note_priority": "PRIORITY", "velocity_jack": "VELOCITY", "double": "DETUNE",
    "global.auto_gain.on": "AUTO",
    "global.drive": "", "global.level": "", "global.width": "", "global.inner": "",
    "global.detune": "", "global.voices": "", "global.entropy": "", "global.auto": "", "global.voice_field": "",
    "rail.prev": "‹", "rail.next": "›", "rail.star": "★", "rail.panel": "PANEL",
    "rail.settings": "SET", "presets.search": "", "octave_down": "−", "octave_up": "+",
    "keyboard_range": "", "standalone.tempo": "", "rail.name": "",
}


def label_for(c):
    control_id = c["id"]
    if control_id in LABELS:
        return LABELS[control_id]
    if control_id.startswith(("rail.", "global.")) and c["kind"] == "button":
        return c["label"]
    if control_id.startswith("lfo") and c["surface"] == "lfo":
        return control_id[5:].upper().replace("_", " ")
    if control_id.startswith("velocity_lamp.") or control_id.endswith((".readout", ".value", ".name")):
        return ""
    if re.fullmatch(r"lfo[1-4]\.scope", control_id):
        return ""
    if control_id.endswith(".menu"):
        return "›"
    if control_id.endswith(".jack"):
        return ""
    if re.fullmatch(r"macro[1-6]", control_id) or re.fullmatch(r"fx.slot[1-4].pin[1-4]", control_id):
        return ""
    return c["label"].split(" (")[0].upper()


def stored_control(c, y_offset=SHIFT):
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    return x, y + y_offset, r - l, b - t


def part(d, c, glyphs, value=None, state="neutral", at=None, caption=None):
    control_id, kind = c["id"], c["kind"]
    x, y, w, h = stored_control(c) if at is None else at
    label = label_for(c) if caption is None else caption
    start = len(d.svg)
    captions_start = len(d.captions)
    if kind in ("knob", "selector"):
        mixer_bank = control_id in ("osc1_volume", "osc2_volume", "osc3_volume", "noise_volume", "ext_volume")
        r = min(w, h) * (.30 if mixer_bank else .34)
        for n in range(11 if kind == "knob" else 6):
            total = 10 if kind == "knob" else 5
            a = math.radians(-144 + 288 * n / total)
            xx, yy = x + math.sin(a) * (r + 9), y - math.cos(a) * (r + 9)
            d.circle(xx, yy, 2.6, "#a08966")
        d.circle(x + 2.4, y + 4, r + 2, "#15120e")
        d.circle(x, y, r, "url(#brass)", "#57452f", 2)
        d.circle(x, y, r - 6, "url(#body)", "#241f17", 1.5)
        for n in range(24):
            a = math.tau * n / 24
            d.circle(x + math.sin(a) * (r - 8), y + math.cos(a) * (r - 8), 2.2, "#241f17")
        if state == "live":
            d.add(f'<path d="M{x-16} {y-24} l8 12" stroke="{IVORY}" stroke-width="4"/>')
        if label:
            d.text(label, x, y + r + 23, 21, max_width=182)
        # Include the tick extent above the next dial when checking caption clearances.
        bound = (x-r-12, y-r-12, x+r+12, y+r+6)
    elif kind in ("button", "tab", "switch", "toggle"):
        physical_w = min(w * .87, 156) if kind != "toggle" else min(w, 70)
        physical_h = h * (.82 if kind in ("button", "tab") else .65)
        if control_id == "noise_type":
            physical_h = 61
        if control_id == "osc3_control":
            physical_h = 68
        d.rect(x - physical_w/2, y - physical_h/2, physical_w, physical_h, "url(#brass)", 7)
        cap_y = y + (3 if state == "pressed" else 0)
        d.rect(x - physical_w/2 + 5, cap_y - physical_h/2 + 5, physical_w - 10,
               physical_h - 10 - (3 if state == "pressed" else 0),
               "#61472b" if state == "selected" else "url(#body)", 5)
        if kind == "toggle":
            d.circle(x, y, 16, "#211b14", "#82674d", 2)
            travel = -24 if state == "live" else -10
            horizontal = control_id == "note_priority" or c["surface"] == "lfo"
            lever = f"M{x+7} {y} H{x+travel}" if horizontal else f"M{x} {y+7} V{y+travel}"
            d.add(f'<path d="{lever}" stroke="#b5a788" stroke-width="13" stroke-linecap="round"/>')
        if label in ("★", "‹", "›"):
            if label == "★":
                pts = [(x + math.sin(i * math.pi / 5) * (13 if i % 2 == 0 else 5),
                        y - math.cos(i * math.pi / 5) * (13 if i % 2 == 0 else 5)) for i in range(10)]
                d.add('<polygon fill="' + IVORY + '" points="' + ' '.join(f'{a:g},{b:g}' for a,b in pts) + '"/>')
            else:
                direction = -1 if label == "‹" else 1
                d.add(f'<path d="M{x-7*direction} {y-10} l{13*direction} 10 l{-13*direction} 10" fill="none" stroke="{IVORY}" stroke-width="4"/>')
        elif label and control_id == "osc3_control":
            d.text(label, x + 111, y, 20, max_width=148)
        elif label and control_id == "note_priority":
            d.text(label, 126, y, 20, max_width=123)
        elif label and (kind == "toggle" or control_id in ("noise_type", "power")):
            d.text(label, x, y + physical_h/2 + 21, 20, max_width=174)
        elif label:
            size = min(20, (physical_h - 9) * .75)
            d.text(label, x, cap_y, size, max_width=physical_w - 15)
        bound = (x-physical_w/2, y-physical_h/2, x+physical_w/2, y+physical_h/2+3)
    elif kind in ("lamp", "jack"):
        if control_id == "quality_indicator":
            blank_glass(d, x, y, 97, 72)
            bound = (x-48.5, y-36, x+48.5, y+36)
        elif control_id in ("overload", "power_lamp"):
            width, height = w * .68, h * .55
            d.rect(x-width/2, y-height/2, width, height, "url(#brass)", 5)
            d.rect(x-width/2+5, y-height/2+5, width-10, height-10, "#291d17", 3)
            d.rect(x-width/2+8, y-3, width-16, height/2-6,
                   "#c28463" if state == "live" else "#60412e", 2)
            if label:
                d.text(label, x, y+height/2+21, 18, max_width=140)
            bound = (x-width/2, y-height/2, x+width/2, y+height/2)
        else:
            r = min(w, h) * .35
            d.circle(x, y, r, "url(#brass)")
            d.circle(x, y, r * .73, "#382c24")
            if kind == "jack":
                d.circle(x, y, r * .45, "#100e0c")
            else:
                d.circle(x, y, r * .56, "#895437" if state == "live" else "#38271e")
            bound = (x-r, y-r, x+r, y+r)
            if label:
                dx = 86 if control_id == "velocity_jack" else 0
                d.text(label, x + dx, y if dx else y + r + 21, 18, max_width=140)
    elif kind in ("display", "field", "row"):
        if control_id == "rail.name":
            w, h = w - 16, 56
        elif control_id == "standalone.tempo":
            w, h = w - 2, h - 2
        else:
            w, h = w - 8, h - 6
        blank_glass(d, x, y, w, h)
        if value:
            if c["surface"] in ("global", "arp", "exp") and value[0] in "-.0123456789":
                seven_segments(d, value, x, y, w, h)
            else:
                dot_matrix(d, value, x, y, w, h, glyphs)
        if label:
            d.text(label, x, y - h/2 - 19, 18, max_width=max(120, w))
        bound = (x-w/2, y-h/2, x+w/2, y+h/2)
    elif kind == "wheel":
        w, h = w * .69, h * .86
        d.rect(x-w/2, y-h/2, w, h, "url(#brass)", 19)
        d.rect(x-w/2+6, y-h/2+6, w-12, h-12, "url(#body)", 14, "#1a1713", 2)
        for yy in range(-6, 7):
            d.rect(x-w/2+13, y + yy * h/15, w-26, 3.5, "#766959", 1.5)
        if label:
            d.text(label, x, y+h/2+22, 18, max_width=145)
        bound = (x-w/2, y-h/2, x+w/2, y+h/2)
    else:
        raise ValueError((control_id, kind))
    if d.static_plate:
        # Engraved legends stay with the substrate. Caps, glass contents, live parts,
        # shafts, keys, pointers, lenses and routes are composited in the preview.
        engraved = kind in ("knob", "selector", "wheel", "toggle", "lamp", "jack") or (
            control_id in ("osc3_control", "noise_type", "power"))
        ink = [item for item in d.svg[start:] if item.startswith('<g id="ink-')] if engraved else []
        del d.svg[start:]
        if not engraved:
            del d.captions[captions_start:]
        l, t, r, b = bound
        if kind in ("knob", "selector", "lamp", "jack"):
            d.circle(x, y, min(r-l, b-t)*.28, "#17130f", "#6c5435", 2)
        else:
            d.rect(l, t, r-l, b-t, "#191611", 6, "#6c5435", 2)
        d.svg.extend(ink)
    d.bodies[control_id] = bound


def grip(d):
    small = d.height == COLLAPSED
    for i in range(3):
        x, y = (3096 if small else 3086) - i * 10, d.height - 11
        d.add(f'<path d="M{x} {y-23+i*7} l{-23+i*7} {23-i*7}" stroke="{BRASS}" stroke-width="2"/>')


def upper(d, glyphs, standalone=False):
    for x0, x1, title in (
        (66, 794, "OSCILLATORS"), (806, 1354, "MIXER"), (1366, 2028, "FILTER"),
        (2040, 2534, "AMPLIFIER"), (2546, 3038, "OUTPUT"),
    ):
        station(d, x0, x1, 139, 835, title)
    station(d, 66, 1300, 853, 1033, "PERFORMANCE", heading_offset=24)
    station(d, 1320, 2224, 853, 1033, "MODULATION ROUTING", SAGE)
    station(d, 2244, 3038, 853, 1033, "STATUS & POWER")
    for left, right in ((780, 821), (1341, 1381), (2014, 2054), (2520, 2560)):
        d.route(f"M{left} 170 H{right}", arrow=True, width=4)
    for i, y in enumerate((272, 463, 654), 1):
        d.text(f"{i}", 104, y, 32, BRASS)
        d.route(f"M741 {y} H772 V{242 + (i-1)*124} H886", arrow=True, width=2.5)
        if i > 1:
            d.route(f"M92 {y - 59} H739", width=1)
    d.route("M1172 242 H1178 V738 H1172", width=2)
    for y in (366, 490, 614, 738):
        d.route(f"M1172 {y} H1178", width=2)
    d.route("M1178 242 V214 H1343", arrow=True, width=2.5)
    d.route("M2106 323 L2173 275 L2270 308 H2455", control=True, width=2)
    d.text("LOUDNESS CONTOUR", 2287, 238, 21, SAGE)
    d.text("FILTER CONTOUR", 1697, 663, 19, SAGE)
    d.route("M1412 663 H1588 M1806 663 H1982", control=True, width=1)
    # Feedback is the voice output fed back into the external input preamp.
    d.route("M2663 500 H2612 V831 H1338 V738 H1307", arrow=True, width=2.2)
    d.text("VOICE FEEDBACK RETURN", 2180, 804, 18, BRASS)
    d.text("VOICE OUT", 2689, 500, 18, BRASS, align="left")
    d.route("M2808 500 H3000 V797", arrow=True, width=3.5)
    d.route("M2700 449 V471 H2915 V408", arrow=True, width=2.5)
    d.text("TO FX / AUDIO OUT" if standalone else "TO HOST AUDIO OUT", 2866, 784, 17, BRASS, 220)
    d.route("M1390 960 H1448 V933 H1727", control=True, arrow=True)
    d.route("M1390 960 H1448 V989 H1727", control=True, arrow=True)
    d.text("KEYS / EXPRESSION", 1850, 933, 19, SAGE)
    d.text("LFO / MACRO", 1850, 989, 19, SAGE)
    d.route("M2022 933 H2130 V960 M2022 989 H2130 V960 M2130 960 H2194 V867 H2034 V260", control=True, arrow=True)
    d.route("M1773 1060 V1029", control=True, arrow=True)
    d.route("M3000 797 H3048 V1060", arrow=True)
    labelled_parts(d, [c["id"] for c in MANIFEST if c["surface"] == "upper"], glyphs)
    d.text("ULTRA", 2467, 918, 16, BRASS, 98)
    d.text("HI", 2467, 949, 16, BRASS)
    d.text("LO", 2467, 980, 16, BRASS)
    if standalone:
        labelled_parts(d, ("standalone.tempo", "standalone.typing", "standalone.midi",
                           "standalone.panic"), glyphs, {"standalone.tempo": "120 BPM"})
        d.text("TEMPO", 111, 68, 22, IVORY, 115)


RAIL_HOST_X = {
    "prev": 2008, "next": 2108, "save": 2252, "panel": 2394, "global": 2503,
    "keys": 2612, "lfo": 2712, "arp": 2812,
}


def rail(d, glyphs, page, standalone, sample=True):
    d.rect(47, 1070, 3014, 105, "#3e2c20", 6, "#18130e", 2)
    d.route("M59 1073 H3049", width=2)
    for c in (entry for entry in MANIFEST if entry["surface"] == "rail"):
        key = c["id"].split(".")[1]
        if key == "fx" and not standalone:
            continue
        x, y, w, h = stored_control(c)
        if not standalone:
            if key == "name":
                x, w = x + 50, w + 100
            else:
                x = RAIL_HOST_X.get(key, x)
        part(d, c, glyphs, value="NIGHT OPERATOR" if key == "name" and sample else None,
             state="selected" if key == page and sample else "neutral", at=(x, y, w, h))


def keyboard(d):
    index = {int(c["id"].split(".")[1]): c for c in MANIFEST if c["id"].startswith("key.")}

    def paint(i, key):
        l, t, r, b = key["hit"]
        t, b = t + SHIFT, b + SHIFT
        if key["kind"] == "black_key":
            d.rect(l, t, r-l, b-t, "#302821", 4, "#17130f", 2)
            d.rect(l+4, t+5, r-l-8, b-t-13, "url(#body)", 3)
        else:
            before, after = index.get(i-1), index.get(i+1)
            ll = before["hit"][2] + 3 if before and before["kind"] == "black_key" else l
            rr = after["hit"][0] - 3 if after and after["kind"] == "black_key" else r
            notch = t + (b-t) * .66 + 5
            pts = ((ll,t), (rr,t), (rr,notch), (r,notch), (r,b), (l,b), (l,notch), (ll,notch))
            d.add('<polygon fill="#dfcfab" points="' + " ".join(f"{x:g},{y:g}" for x,y in pts) + '"/>')
            d.rect(l+2, b-24, r-l-4, 20, "#c5b48e", 3)

    for kind in ("white_key", "black_key"):
        for i, c in index.items():
            if c["kind"] == kind:
                paint(i, c)


def lower(d, glyphs, page, macro=False, sample=True):
    d.rect(47, 1193, 317, 691, "#211f1b", 8, "#7d653f", 2)
    d.text("MACRO" if macro else "WHEELS", 125, 1207 if macro else 1222, 22, BRASS, 140)
    d.rect(379, 1193, 2682, 688, "#26231d", 8, "#7d653f", 2)
    left = "macro" if macro else "wheels"
    if not macro:
        # The velocity lamps are one indicator bank with ten independently driven drops.
        d.route("M91 1271 V1502", control=True, width=1)
    if page == "lfo":
        for i in range(4):
            x = 378 + i * 663
            d.rect(x + 8, 1197, 652, 678, "#2a2620", 8, "#775e3b", 2)
            d.text(f"LFO {i+1}", x + 548, 1237, 24, BRASS)
    if page == "global":
        for l, r, caption in ((394, 1024, "VOICE MODE"), (1034, 2369, "STEREO FIELD"),
                               (2379, 3048, "OUTPUT TRIM")):
            station(d, l, r, 1197, 1875, caption)
    if page == "arp":
        # The representative ARP drawer covers the first 265 units of remembered KEYS.
        keyboard(d)
        d.rect(379, 1186, 2682, 265, "#2e261d", 8, "#9a784c", 3)
        d.text("ARPEGGIATOR", 599, 1228, 22, BRASS)
        d.text("DIRECTION", 1120, 1228, 20, SAGE)
    if page == "exp":
        for l, r, top, title in ((390,1930,1200,"PRESSURE"), (1940,3050,1200,"TIMBRE"),
                                 (1940,3050,1570,"VELOCITY")):
            d.rect(l, top, r-l, 300, "#2a2620", 8, "#775e3b", 2)
            d.text(title, l + 160, top + 39, 24, BRASS)
    if page == "fx":
        # Four serial slots, as laid out by strip::fx::middle. One illustrative
        # populated slot reuses the same pin geometry as the available empty slots.
        centres = []
        for i in range(1, 5):
            left = INDEX[f"fx.slot{i}.name"]["hit"][0] - 8
            right = INDEX[f"fx.slot{i}.on"]["hit"][2] + 8
            d.rect(left, 1199, right-left, 383, "#2a2620", 8, "#775e3b", 2)
            d.text(f"FX {i}", left + 43, 1220, 23, BRASS)
            centres.append((left+right)/2)
        d.route("M3048 1060 V1169 H382 V1515 H2932 V1578 H2997", arrow=True, width=2.5)
        d.text("AUDIO OUT", 2907, 1606, 20, BRASS)
        for position in centres:
            d.route(f"M{position-22} 1515 H{position+22}", arrow=True)
    if page == "keys":
        keyboard(d)
    ids = [c["id"] for c in MANIFEST if c["surface"] in (page, left) and
           not c["id"].startswith("key.")]
    if page == "fx":
        ids += [c["id"] for c in MANIFEST if c["surface"] == "fx_pins"]
    samples = {
        "keyboard_range": "F2 - C6", "global.voices": "4", "global.entropy": "12",
        "global.drive": "-3.2", "global.level": "-6", "global.width": "36",
        "global.inner": "0", "global.detune": "8", "arp_rate.readout": "16",
        "arp_gate.readout": "65", "arp_swing.readout": "0", "arp_octaves.readout": "2",
        "exp.input": "PRESSURE", "exp.last": "C4", "exp.modulates": "CUTOFF",
    }
    samples.update({c["id"]: "0" for c in MANIFEST if c["surface"] == "exp" and c["id"].endswith(".readout")})
    if macro:
        samples.update({f"macro{i}.name": f"MACRO {i}" for i in range(1, 7)})
    if page == "fx":
        samples.update({f"fx.slot{i}.name": "ROOM FILTER" if i == 1 else "EMPTY" for i in range(1, 5)})
        for i, name in enumerate(("MIX", "DAMPING", "SIZE", "PRE DELAY"), 1):
            samples[f"fx.slot1.pin{i}.value"] = name
    labelled_parts(d, ids, glyphs, samples if sample else {})
    if page == "lfo" and sample:
        for i in range(4):
            x, y, _, _ = stored_control(INDEX[f"lfo{i+1}.scope"])
            d.route(f"M{x-165} {y} c45 -55 65 -55 110 0 s65 55 110 0 s65 -55 110 0",
                    control=True, width=3)
    if page == "exp" and sample:
        x, y, _, _ = stored_control(INDEX["exp.response"])
        d.route(f"M{x-180} {y+47} Q{x+75} {y+43} {x+180} {y-51}", control=True)
    if page == "global" and sample:
        x, y, _, _ = stored_control(INDEX["global.voice_field"])
        for a in (-342, -110, 110, 342):
            d.circle(x+a, y, 8, AMBER)


def instrument(page, glyphs, *, standalone=False, collapsed=False, macro=False, sample=True,
               static_plate=False):
    d = Drawing("Exchange Switchboard • " + page.upper(), COLLAPSED if collapsed else HEIGHT)
    d.static_plate = static_plate
    deck(d)
    upper(d, glyphs, standalone)
    rail(d, glyphs, "macro" if macro else page, standalone, sample)
    if not collapsed:
        lower(d, glyphs, page, macro, sample)
    grip(d)
    return d


MODAL_TITLES = {
    "preset_edit": "PRESET EDIT", "midi_list": "MIDI ASSIGNMENTS",
    "settings": "SETTINGS", "settings_submenu": "SETTINGS CHOICES",
    "parameter_menu": "CONTROL OPTIONS", "lfo_menu": "LFO WAVEFORM OPTIONS",
    "notices": "NOTICES & RELEASE NOTES", "fx_browser": "STANDALONE FX BROWSER",
    "preset_list": "PRESET BROWSER", "modulation_overlay": "MODULATION ASSIGNMENTS",
}
SAMPLE_COPY = {
    "preset_edit.save_name": "NIGHT OPERATOR", "preset_edit.save_tags": "BASS, MONO",
    "preset_edit.delete_message": "DELETE NIGHT OPERATOR?", "preset_edit.edit_field": "NIGHT OPERATOR",
    "preset_edit.status": "PRESET SAVED",
    "notices.realtime": "AUDIO THREAD STATUS", "notices.release_notes": "RELEASE NOTES",
    "notices.update": "UPDATE AVAILABLE", "notices.settings_status": "SETTINGS APPLIED",
    "notices.standalone_error": "AUDIO DEVICE UNAVAILABLE",
    "midi_list.controller_value": "CC 74", "midi_list.row": "CUTOFF",
    "midi_list.reserved": "RESERVED CC", "midi_list.status": "MOVE A MIDI CONTROLLER",
    "modulation_overlay.routing_cable": "ROUTING CABLE", "modulation_overlay.assignment_ring": "ASSIGNMENT RING",
    "modulation_overlay.source": "SOURCE: MACRO 2", "modulation_overlay.target": "TARGET: CUTOFF",
    "modulation_overlay.depth": "DEPTH: +25%", "modulation_overlay.tooltip": "CUTOFF: MACRO 2",
    "modulation_overlay.entry_status": "INVALID VALUE",
    "preset_list.preset_name": "NIGHT OPERATOR", "preset_list.preset_tags": "BASS, MONO",
    "preset_list.tag_chip": "BASS", "preset_list.row": "PRESET ROW", "preset_list.update_status": "UP TO DATE",
    "fx_browser.effect_row": "FILTER EFFECT", "fx_browser.parameter_row": "MIX",
    "fx_browser.value": "0.50", "fx_browser.confirmation": "REPLACE EFFECT?",
    "fx_browser.status": "SCAN COMPLETE",
}


def drawer(d, glyphs):
    d.rect(47, 1186, 3014, 694, "#1b1916", 8, "#85673f", 3)
    d.rect(60, 1193, 2988, 242, "#30271e", 6)
    for c in (entry for entry in MANIFEST if entry["surface"] == "presets"):
        name = c["id"].split(".")[-1]
        if name == "search":
            part(d, c, glyphs, "BASS", caption="")
        else:
            c = {**c, "kind": "button"}
            part(d, c, glyphs, state="selected" if name == "all" else "neutral")
    # Dynamic templates repeat for the current list and tags. The overlay audit sheet
    # records each template once, alongside this representative list presentation.
    for i, (name, tags) in enumerate((("NIGHT OPERATOR", "BASS / MONO"),
                                       ("LOW TRUNK", "BASS"),
                                       ("SWITCHING ROOM", "LEAD / POLY"),
                                       ("LINE TONE", "KEYS"))):
        y = 1448 + i * 77
        d.rect(76, y, 2957, 67, "#493825" if i == 0 else "#28241e", 5)
        for value, x, w in ((name, 535, 760), (tags, 1462, 520)):
            dot_matrix(d, value, x, y + 34, w, 51, glyphs)
        d.circle(2790, y + 33, 12, BRASS if i == 0 else "#6d5840")
    d.text("PRESETS", 204, 1430, 22, BRASS)


def catalogue(d, glyphs, controls, left=455, top=448, columns=3, tile_width=714, pitch=126):
    for i, c in enumerate(controls):
        x = left + (i % columns) * (tile_width + 24)
        y = top + (i // columns) * pitch
        w, h = stored_control(c)[2:]
        assert tile_width >= w and pitch >= h, (c["id"], w, h)
        d.rect(x, y, tile_width, pitch - 12, "#2d2821", 5, "#4c3b28")
        title = c["label"].split(" (")[0].replace("_", " ").upper()
        d.text(title, x + 25, y + (pitch - 12) / 2, 22, IVORY,
               max_width=tile_width * .44, align="left")
        copy = SAMPLE_COPY.get(c["id"], "AVAILABLE")
        if c["kind"] == "tab":
            part(d, c, glyphs, at=(x + tile_width * .72, y + (pitch - 12) / 2, w, h),
                 caption=title, state="neutral")
        else:
            blank_glass(d, x + tile_width * .73, y + (pitch - 12) / 2, tile_width * .43, 67)
            dot_matrix(d, copy, x + tile_width * .73, y + (pitch - 12) / 2,
                       tile_width * .43, 67, glyphs)


def modal(glyphs, surface, *, standalone=False):
    d = instrument("global", glyphs, standalone=standalone)
    # Leave an unobscured strip of the actual themed desk at the top and a dark scrim
    # everywhere else. This sheet depicts each representative overlay in isolation.
    d.add(f'<rect y="130" width="{WIDTH}" height="{d.height-130}" fill="#110e0b" opacity=".92"/>')
    d.captions = [c for c in d.captions if c[1][3] < 130]
    d.bodies = {}
    d.rect(386, 289, 2336, 1370, "#211d17", 15, "#a68350", 4)
    d.rect(404, 306, 2300, 115, "#3c2e21", 9)
    d.text(MODAL_TITLES[surface], 455, 363, 33, BRASS, align="left")
    standalone_only = {"settings.audio_midi", "notices.standalone_error", "notices.standalone_error_close"}
    controls = [c for c in MANIFEST if c["surface"] == surface and
                (standalone or c["id"] not in standalone_only)]
    catalogue(d, glyphs, controls)
    return d


def audio_settings(glyphs, state):
    d = instrument("global", glyphs, standalone=True)
    d.add(f'<rect y="130" width="{WIDTH}" height="{d.height-130}" fill="#110e0b" opacity=".92"/>')
    d.captions = [c for c in d.captions if c[1][3] < 130]
    d.bodies = {}
    d.rect(360, 155 + SHIFT, 2380, 1480, "#211d17", 14, "#a68350", 4)
    d.rect(381, 176 + SHIFT, 2338, 163, "#392c20", 10)
    d.text("AUDIO & MIDI", 422, 228 + SHIFT, 38, BRASS, align="left")
    d.text("AUDIO BACKEND: ALSA", 422, 293 + SHIFT, 24, align="left")
    rows = {
        "output_device": "SYSTEM DEFAULT",
        "output_channels": "1 / 2",
        "external_input": "DISABLED",
        "input_channels": "1 / 1",
        "sample_rate": "DEVICE DEFAULT",
        "buffer_size": "256 FRAMES",
        "midi_inputs": "AUTOMATIC",
        "midi_channel": "ALL",
        "tempo": "120 BPM",
    }
    for control_id, value in rows.items():
        c = INDEX[f"standalone_settings.{control_id}"]
        x, y, w, _ = stored_control(c)
        d.rect(x - w / 2 + 35, y - 39, w - 70, 78, "#29241d", 5)
        d.text(label_for(c), 426, y, 22, IVORY, 435, "left")
        blank_glass(d, 1457, y, 1074, 59)
        dot_matrix(d, value, 1457, y, 1050, 59, glyphs)
        d.add(f'<path d="M2610 {y-6} h24 l-12 15 Z" fill="{BRASS}"/>')
    d.text("TEMPO APPLIES IMMEDIATELY TO THE ARPEGGIATOR", 425, 1420, 21,
           SAGE, align="left")
    d.text("AUDIO DEVICE UNAVAILABLE" if state == "error" else "AUDIO RUNNING",
           425, 1530, 24, BRASS, align="left")
    for control_id in ("refresh", "cancel", "apply_done"):
        c = INDEX[f"standalone_settings.{control_id}"]
        part(d, c, glyphs, caption={"refresh": "REFRESH", "cancel": "CANCEL",
             "apply_done": "APPLY" if state == "error" else "DONE"}[control_id])
    if state == "choices":
        d.rect(916, 628, 1194, 330, "#1c1914", 8, BRASS, 3)
        for i, label in enumerate(("SYSTEM DEFAULT", "INTERFACE 1", "INTERFACE 2")):
            d.rect(936, 648+i*90, 1154, 74, "#403222" if i == 0 else "#28231b", 5)
            dot_matrix(d, label, 1500, 685+i*90, 900, 74, glyphs)
    return d


def modulation(glyphs):
    d = instrument("global", glyphs, macro=True)
    x, y, _, _ = stored_control(INDEX["macro2.jack"])
    tx, ty, _, _ = stored_control(INDEX["cutoff"])
    path = f"M{x} {y} C{x} {y+90} 370 {y+115} 375 {y+5} " \
           f"C390 1110 410 1060 590 1043 H1288 Q1320 1043 1320 1009 V318 Q1320 {ty} 1361 {ty} H{tx-64}"
    # The cloth braid is a representative assignment overlay, created by the source drag.
    d.add(f'<path d="{path}" fill="none" stroke="#1c1010" stroke-width="14"/>')
    d.add(f'<path d="{path}" fill="none" stroke="#b67168" stroke-width="9"/>')
    d.add(f'<path d="{path}" fill="none" stroke="#edaca4" stroke-width="3" stroke-dasharray="2 6"/>')
    d.circle(x, y, 12, "url(#brass)", "#583f2c", 3)
    d.circle(tx, ty, 55, "none", "#edaca4", 3)
    d.rect(1538, 184, 262, 47, "#392b24", 5, "#b67168", 2)
    d.text("MACRO 2 · +25%", 1669, 207, 19, max_width=234)
    return d


def part_sheet(glyphs, dormant=False):
    d = Drawing("Exchange Switchboard • " + ("PHONES fixture" if dormant else "Parts and state study"), 1060)
    d.rect(0, 0, WIDTH, d.height, "#211f1b")
    d.rect(0, 0, WIDTH, d.height, "url(#wash)")
    d.text("SOURCE-INACTIVE FIXTURE" if dormant else "EXCHANGE SWITCHBOARD  /  PARTS & STATE STUDY",
           1554, 70, 36, BRASS)
    if dormant:
        part(d, INDEX["phones"], glyphs, at=(1554, 447, 130, 130), caption="")
        d.text("PHONES", 1554, 558, 31, BRASS)
        d.text("DORMANT OUTLET · DRAWN DIM IN THE SOURCE", 1554, 627, 22)
        return d
    parts = (
        ("cutoff", "CONTINUOUS POT", (146,146), "live"),
        ("osc2_range", "DETENT SELECTOR", (138,138), "live"),
        ("osc1_on", "ROCKER RELEASED", (190,99), "neutral"),
        ("osc1_on", "ROCKER DEPRESSED", (190,99), "pressed"),
        ("quality", "THREE-POSITION TOGGLE", (97,126), "neutral"),
        ("rail.global", "HINGED KEY RELEASED", (186,96), "neutral"),
        ("rail.global", "HINGED KEY DEPRESSED", (186,96), "pressed"),
        ("macro1.jack", "MODULATION JACK", (104,104), "neutral"),
        ("overload", "LAMP / DROP APERTURE", (113,113), "live"),
        ("power_lamp", "LAMP UNLIT", (113,113), "neutral"),
        ("pitch_wheel", "NOTCHED WHEEL", (103,178), "neutral"),
        ("quality_indicator", "QUALITY APERTURE", (116,96), "neutral"),
        ("rail.name", "DOT-MATRIX GLASS", (346,96), "neutral"),
        ("pressure_mod.readout", "SEVEN-SEGMENT GLASS", (198,84), "neutral"),
    )
    for i, (control_id, label, (w, h), state) in enumerate(parts):
        x, y = 228 + (i % 7) * 442, 235 + (i // 7) * 311
        c = INDEX[control_id]
        part(d, c, glyphs, at=(x, y, w, h), state=state, caption="",
             value="OPERATOR" if control_id == "rail.name" else "-3.2" if control_id.endswith("readout") else None)
        d.text(label, x, y+120, 23, BRASS, 390)
    for i, (black, pressed) in enumerate(itertools.product((False, True), repeat=2)):
        x, y = 220 + i * 445, 812
        fill = "url(#body)" if black else "#dfcfab"
        front = "#231f19" if black else "#c5b48e"
        depth = 22 if not pressed else 8
        d.rect(x-41, y-77, 82, 154, "#181410", 5)
        d.rect(x-35, y-72, 70, 145, fill, 5)
        d.rect(x-35, y+73-depth, 70, depth, front, 3)
        d.text(f"{'BLACK' if black else 'WHITE'} KEY {'DEPRESSED' if pressed else 'RELEASED'}",
               x, y+112, 22, BRASS, 398)
    d.add('<path d="M2090 774 C2090 932 2310 931 2310 774" fill="none" stroke="#160f0a" stroke-width="27"/>')
    d.add('<path d="M2090 774 C2090 932 2310 931 2310 774" fill="none" stroke="#a76f5c" stroke-width="19"/>')
    d.add('<path d="M2090 774 C2090 932 2310 931 2310 774" fill="none" stroke="#e4a77c" stroke-width="6" stroke-dasharray="3 7"/>')
    d.rect(2181, 889, 39, 65, "#696051", 13, BRASS, 2)
    d.text("CLOTH CORD / COUNTERWEIGHT", 2200, 998, 22, BRASS, 404)
    d.text("SEPARATE MECHANICAL STUDY", 2200, 1031, 16, SAGE, 404)
    screw(d, 2790, 817)
    d.text("FLUSH SCREW / RESIZE CUTS", 2790, 924, 22, BRASS)
    grip(d)
    return d


def caption_margins(d):
    """Distances use the exact font outlines, scaled to the proof's raster pixel grid."""
    minimum = math.inf
    violations = []
    scale = 1380 / WIDTH
    for (name, a, ca, _), (other, b, cb, _) in itertools.combinations(d.captions, 2):
        dx = max(a[0]-b[2], b[0]-a[2], 0)
        dy = max(a[1]-b[3], b[1]-a[3], 0)
        gap = math.hypot(dx, dy)
        needed = min(ca, cb) / 2
        minimum = min(minimum, gap / min(ca, cb))
        if gap < needed:
            violations.append((name, other, round(gap*scale, 2), round(needed*scale, 2)))
    return minimum, violations



def check_body_clearance(d):
    """Verify that engraved captions are outside visible hardware silhouettes."""
    minimum = math.inf
    for control_id, body in d.bodies.items():
        for label, box, _, _ in d.captions:
            dx = max(body[0]-box[2], box[0]-body[2])
            dy = max(body[1]-box[3], box[1]-body[3])
            contained = (body[0] <= box[0] < box[2] <= body[2]
                         and body[1] <= box[1] < box[3] <= body[3])
            if contained and INDEX[control_id]["kind"] in ("switch", "toggle", "tab", "button", "row"):
                continue  # A centred caption printed on a cap travels with that cap.
            assert dx >= 0 or dy >= 0, (d.title, control_id, label, dx, dy)
            minimum = min(minimum, math.hypot(max(0, dx), max(0, dy)))
    return minimum * 1380 / WIDTH


def geometry_check():
    """Check source-scaled nominal hits on simultaneously active hardware surfaces."""
    layers = [
        ("upper",), ("standalone",), ("rail",), ("wheels", "global", "window"),
        ("wheels", "keys", "window"), ("wheels", "lfo", "window"), ("macro", "global", "window"),
        ("wheels", "exp", "window"), ("wheels", "arp", "window"), ("wheels", "fx", "fx_pins", "window"),
        ("presets",),
    ]
    minimum_gap = math.inf
    for surfaces in layers:
        controls = [c for c in MANIFEST if c["surface"] in surfaces]
        for c in controls:
            x, y = c["pos"]
            l, t, r, b = c["hit"]
            assert 0 <= l < x < r <= WIDTH and 0 <= t+SHIFT < y+SHIFT < b+SHIFT <= HEIGHT, c
        for c, other in itertools.combinations(controls, 2):
            if c["id"].startswith("key.") and other["id"].startswith("key."):
                continue  # key shapes in keyboard(), precedence in keyboard::hit
            a, b = c["hit"], other["hit"]
            dx = max(a[0]-b[2], b[0]-a[2])
            dy = max(a[1]-b[3], b[1]-a[3])
            assert dx >= -1e-8 or dy >= -1e-8, (surfaces, c["id"], other["id"])
            minimum_gap = min(minimum_gap, math.hypot(max(0, dx), max(0, dy)))
    return len(layers), minimum_gap * 1380 / WIDTH


def build_sheets(glyphs):
    sheets = {
        "host-global": instrument("global", glyphs),
        "host-compact": instrument("panel", glyphs, collapsed=True),
        "standalone-global": instrument("global", glyphs, standalone=True),
        "standalone-compact": instrument("panel", glyphs, standalone=True, collapsed=True),
        "neutral-global": instrument("global", glyphs, sample=False),
        "static-plate": instrument("global", glyphs, sample=False, static_plate=True),
        "host-keys": instrument("keys", glyphs),
        "host-lfo": instrument("lfo", glyphs),
        "host-macro": instrument("global", glyphs, macro=True),
        "host-exp": instrument("exp", glyphs),
        "host-arp": instrument("arp", glyphs),
        "standalone-fx": instrument("fx", glyphs, standalone=True),
        "routing-example": modulation(glyphs),
        "parts-study": part_sheet(glyphs),
        "dormant-phones": part_sheet(glyphs, dormant=True),
    }
    presets = instrument("global", glyphs)
    presets.svg = []
    presets.captions = []
    presets.bodies = {}
    deck(presets)
    upper(presets, glyphs)
    rail(presets, glyphs, "name", False)
    drawer(presets, glyphs)
    grip(presets)
    sheets["host-presets"] = presets
    for surface in MODAL_TITLES:
        standalone = surface == "fx_browser"
        sheets[surface.replace("_", "-")] = modal(glyphs, surface, standalone=standalone)
    for surface in ("settings", "notices"):
        sheets[f"standalone-{surface}"] = modal(glyphs, surface, standalone=True)
    for state in ("open", "choices", "error"):
        sheets[f"standalone-audio-midi-{state}"] = audio_settings(glyphs, state)
    return sheets


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--plugin-kit-source", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    # The proofs use ASCII only. Read the exact plugin-kit payload at Cargo.lock's rev.
    source = args.plugin_kit_source.read_text()
    table = source.split("const ASCII: [[u8; 7]; 95] = [", 1)[1].split("\n    ];", 1)[0]
    glyphs = [[int(x, 16) for x in re.findall(r"0x[0-9A-F]+", line.split("//")[0])]
              for line in table.splitlines() if "[" in line]
    assert len(glyphs) == 95 and all(len(row) == 7 for row in glyphs)
    layers, minimum_hit_gap = geometry_check()
    print(f"{layers} hardware combinations. Closest bounding targets {minimum_hit_gap:.2f} px apart at 1380 px.")
    sheets = build_sheets(glyphs)
    problems = []
    caption_map = {}
    for name, sheet in sheets.items():
        sheet.write(args.output / f"{name}.svg")
        caption_map[name] = sheet.captions
        gap, violations = caption_margins(sheet)
        print(f"{name:30s} {len(sheet.captions):3d} captions minimum {gap:.3f} cap heights")
        problems.extend((name, *item) for item in violations)
        if name not in ("parts-study", "dormant-phones") and sheet.bodies:
            print(f"  hardware-to-caption gap: {check_body_clearance(sheet):.2f} px at 1380 px")
    (args.output / "caption-map.json").write_text(json.dumps(caption_map, indent=2) + "\n")
    for problem in problems:
        print("CAPTION", *problem)
    if problems:
        raise SystemExit(f"{len(problems)} caption clearance issues")


if __name__ == "__main__":
    main()
