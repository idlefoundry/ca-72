"""Draw Pierced Brass Tray’s source-size elevation and condition/state studies."""
import argparse
import base64
from functools import lru_cache
from itertools import combinations
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import cairo

from source import (
    ART, AUDIO_ROWS, BAY, DEFAULT, DRAWER, EDITOR, H, PANEL, W,
    around, centre, load, rail_positions, rect, write_manifest,
)

INK = "#f4dbab"
YELLOW = "#d5ab66"
COPPER = "#f9b866"
PATINA = "#92c0ae"
GLASS = "#101e1b"
AMBER = "#ffb45c"
LIGHT = "#f4d18a"
DEFS = """
<linearGradient id="hull" x2="28%" y2="100%">
  <stop stop-color="#205454"/><stop offset=".56" stop-color="#123b3c"/><stop offset="1" stop-color="#0d282a"/>
</linearGradient>
<linearGradient id="stock-cap" x2="100%" y2="100%">
  <stop stop-color="#f7f7f2"/><stop offset=".45" stop-color="#c4c5c1"/><stop offset="1" stop-color="#77786f"/>
</linearGradient>
<linearGradient id="bronze" x2="17%" y2="100%">
  <stop stop-color="#bc955d"/><stop offset=".42" stop-color="#a98147"/><stop offset="1" stop-color="#553c21"/>
</linearGradient>
<linearGradient id="yellow" x2="0%" y2="100%">
  <stop stop-color="#d3ad71"/><stop offset="1" stop-color="#aa7d43"/>
</linearGradient>
<linearGradient id="phenolic" x2="25%" y2="100%">
  <stop stop-color="#3b4940"/><stop offset=".52" stop-color="#27352f"/><stop offset="1" stop-color="#182521"/>
</linearGradient>
<linearGradient id="glass" x2="19%" y2="100%">
  <stop stop-color="#283c36"/><stop offset=".62" stop-color="#101f1d"/><stop offset="1" stop-color="#0b1414"/>
</linearGradient>
<linearGradient id="ivory" x2="0%" y2="100%">
  <stop stop-color="#d4c8a5"/><stop offset=".88" stop-color="#e8dfc5"/><stop offset="1" stop-color="#a88f69"/>
</linearGradient>
<radialGradient id="rivet" cx=".36" cy=".31" r=".67">
  <stop stop-color="#bd9569"/><stop offset=".6" stop-color="#785237"/><stop offset="1" stop-color="#30231b"/>
</radialGradient>
<pattern id="grain" patternUnits="userSpaceOnUse" width="109" height="19">
  <path d="M0 1h71m9 0h29M8 6h58m4 4h34M11 15h68m6 2h24"
        stroke="#f7dba1" opacity=".18" stroke-width=".7"/>
  <path d="M0 4h30m5 8h62M13 18h40" stroke="#302419" opacity=".18" stroke-width=".8"/>
</pattern>
<radialGradient id="jewel-off" cx=".36" cy=".3" r=".68">
  <stop stop-color="#764c34"/><stop offset=".31" stop-color="#4a2819"/><stop offset="1" stop-color="#241410"/>
</radialGradient>
<radialGradient id="jewel-on" cx=".44" cy=".43" r=".69">
  <stop stop-color="#ffe6aa"/><stop offset=".5" stop-color="#f9b866"/><stop offset="1" stop-color="#642619"/>
</radialGradient>
<pattern id="phosphor" patternUnits="userSpaceOnUse" width="8" height="6">
  <path d="M0 0H8" stroke="#558776" stroke-opacity=".22" stroke-width="1"/>
</pattern>
<marker id="downstream" markerWidth="5" markerHeight="5" refX="4.2" refY="2.5" orient="auto">
  <path d="M0 0 5 2.5 0 5 1.5 2.5z" fill="#f9b866"/>
</marker>
"""

LABELS = {
    "osc1_on": "OSC 1 ON", "osc2_on": "OSC 2 ON", "osc3_on": "OSC 3 ON",
    "osc1_volume": "OSC 1 LEVEL", "osc2_volume": "OSC 2 LEVEL", "osc3_volume": "OSC 3 LEVEL",
    "ext_on": "EXT ON", "ext_volume": "EXT LEVEL", "osc3_control": "OSC 3 CTRL",
    "osc_mod": "OSC MOD", "mod_mix": "MOD MIX", "filter_mod": "FILTER MOD",
    "filter_mode": "MODE", "filter_poles": "POLES", "cutoff": "CUTOFF",
    "contour_amount": "CONTOUR", "keyboard_control_1": "KEY CTRL 1", "keyboard_control_2": "KEY CTRL 2",
    "noise_type": "TYPE", "noise_on": "NOISE ON", "noise_volume": "NOISE LEVEL", "feedback": "FEEDBACK",
    "main_output": "MAIN ON", "volume": "VOLUME", "power_lamp": "ON",
    "quality_indicator": "", "arp.up_down": "UP/DOWN", "keyboard_range": "",
    "note_priority": "PRIORITY", "mod_wheel": "MOD", "double": "DETUNE",
    "rail.settings": "SETUP", "rail.star": "", "rail.prev": "", "rail.next": "",
    "octave_down": "−", "octave_up": "+", "standalone.typing": "",
    "velocity_jack": "", "pressure_mod": "MOD AMOUNT", "timbre_mod": "MOD AMOUNT",
}


@lru_cache(maxsize=None)
def glyph_path(text, size, family="URW Gothic"):
    c = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if family == "URW Gothic" else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    c.text_path(text)
    bounds = c.path_extents()
    letters = ["M", "L", "C", "Z"]
    path = " ".join(letters[op] + " ".join(f"{v:.4f}" for v in points)
                    for op, points in c.copy_path())
    return bounds, path


@lru_cache(maxsize=None)
def asset(path):
    return "data:image/png;base64," + base64.b64encode((PANEL / "assets" / path).read_bytes()).decode()


class Drawing:
    def __init__(self, height=H):
        self.height = height
        self.layers = []
        self.captions = []

    def add(self, svg):
        self.layers.append(svg)

    def box(self, bounds, fill, edge="none", radius=0, weight=2):
        x, y, r, b = bounds
        self.add(f'<rect x="{x}" y="{y}" width="{r-x}" height="{b-y}" rx="{radius}" '
                 f'fill="{fill}" stroke="{edge}" stroke-width="{weight}"/>')

    def circle(self, x, y, r, fill, edge="none", weight=2):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{edge}" stroke-width="{weight}"/>')

    def path(self, path, stroke, weight=2, fill="none", extra=""):
        self.add(f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}" '
                 f'stroke-linejoin="round" stroke-linecap="round" {extra}/>')

    def text(self, x, y, text, size=24, color=INK, left=False, max_width=None):
        if not text:
            return
        (l, t, r, b), path = glyph_path(text, size)
        if max_width is not None and r - l > max_width:
            return self.text(x, y, text, size * max_width / (r - l) * .999, color, left)
        ox, oy = x - (l if left else (l + r) / 2), y - (t + b) / 2
        self.add(f'<path d="{path}" transform="translate({ox} {oy})" aria-label="{escape(text, {chr(34): "&quot;"})}" fill="{color}"/>')
        self.captions.append((text, [ox + l, oy + t, ox + r, oy + b]))

    def image(self, file, bounds, opacity=1):
        x, y, r, b = bounds
        self.add(f'<image href="{asset(file)}" x="{x}" y="{y}" width="{r-x}" height="{b-y}" opacity="{opacity}"/>')

    def save(self, output, name):
        # The source logical viewport rounds its height. Both outputs keep the same outlines.
        body = f"<defs>{DEFS}</defs>\n" + "\n".join(self.layers) + "\n</svg>\n"
        for size, label in ((DEFAULT, "default"), (3840, "4k-placement")):
            head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" '
                    f'height="{round(size * self.height / W)}" viewBox="0 0 {W:g} {self.height:g}">\n')
            path = output / f"{name}-{label}.svg"
            path.write_text(head + body)
            ET.parse(path)
        (output / f"{name}-legend.tsv").write_text(
            "legend\tx0\ty0\tx1\ty1\tdefault_ink_px\t4k_ink_px\n" +
            "".join(
                f"{text}\t" + "\t".join(f"{v:.4f}" for v in bounds) +
                f"\t{(bounds[3]-bounds[1])*DEFAULT/W:.3f}\t{(bounds[3]-bounds[1])*3840/W:.3f}\n"
                for text, bounds in self.captions)
        )
        # Measure Euclidean ink-box clearance against the larger neighbour's cap height.
        nearest = (math.inf, "", "")
        for (a, (l, t, r, b)), (other, (ll, tt, rr, bb)) in combinations(self.captions, 2):
            dx, dy = max(l - rr, ll - r, 0), max(t - bb, tt - b, 0)
            ratio = math.hypot(dx, dy) / max(b - t, bb - tt)
            nearest = min(nearest, (ratio, a, other))
        minimum_ink = min((b - t for _, (_, t, _, b) in self.captions), default=0) * DEFAULT / W
        print(f"{name}: {len(self.captions)} engraved captions, minimum ink {minimum_ink:.2f} px at {DEFAULT}, "
              f"gap {nearest[0]:.2f} caps ({nearest[1]} / {nearest[2]})")
        return nearest


def rivet(d, x, y, radius=8):
    d.circle(x, y, radius + 3, "#38574b")
    d.circle(x, y, radius, "url(#rivet)", "#392b22")
    d.path(f"M{x-radius*.42} {y+1}l{radius*.84} -2", "#37251d", 1.5)


def glass(d, bounds):
    l, t, r, b = bounds
    d.box([l - 4, t - 4, r + 4, b + 4], "url(#bronze)", "#322820", 10)
    d.box(bounds, "url(#glass)", "#141410", 7)
    d.box(bounds, "url(#phosphor)", radius=7)


def aperture(d, x, y, radius, lit=False):
    points = []
    for index in range(12):
        angle = math.pi * index / 6
        distance = radius * (1 if index % 2 == 0 else .48)
        points.append(f"{x + math.sin(angle) * distance:.3f},{y - math.cos(angle) * distance:.3f}")
    shape = "M" + " ".join(points) + "Z"
    d.path(shape, "#d1ab72", 1.3, "#302419")
    if lit:
        d.circle(x, y, radius*.42, "#f9b866")


def hull(d):
    d.box([0, 0, W, d.height], "#171e1c")
    d.box([9, 5, W-9, d.height-5], "url(#bronze)", "#633f23", 18, 3)
    d.box([22, 15, W-22, d.height-15], "url(#hull)", "#cca86d", 12, 3)
    d.box([23, 16, W-23, 124], "url(#bronze)", "#bd9158", 9, 1)
    d.box([23, 16, W-23, 124], "url(#grain)", radius=9)
    d.box([23, 927, W-23, 1024], "#132b2b", "#b88d51", 10, 3)
    for x in (42, W-42):
        for y in (41, 895, 982, int(d.height)-30):
            rivet(d, x, y, 7)
    d.text(W/2, 62, "PIERCED BRASS TRAY", 54, "#302419")
    d.box([2578, 25, 2839, 104], "#302419", "#e2c28a", 8)
    d.text(2708.5, 50, "CA-72", 34)
    d.text(2708.5, 85, "IDLE FOUNDRY", 17, YELLOW)


def section(d, l, r, label, y=151):
    d.box([l, y-20, r, y+20], "url(#yellow)", "#634424", 6)
    d.box([l, y-20, r, y+20], "url(#grain)", radius=6)
    d.text((l+r)/2, y, label, 26, "#26190f", max_width=r-l-32)


def bridge(d, path, stars=(), *, lit=False, returning=False, modulation=False):
    accent = "#7ea397" if modulation else "#c08f54" if returning else "#e8c18a"
    d.path(path, "#302419", 14 if not modulation else 9)
    d.path(path, accent, 5 if not modulation else 3,
           extra='stroke-dasharray="8 5"' if returning else "")
    if lit and not returning and not modulation:
        d.path(path, "#ffe1a3", 2)
    for x, y in stars:
        aperture(d, x, y, 13 if not modulation else 10, lit and not returning)


def routes(d, lit=False):
    # Flush brass lands delimit the bays. Stars and slots occupy the lands between them.
    for l,t,r,b in ((51,212,444,840),(518,211,1104,839),(1118,211,1819,839),
                    (1834,211,2557,618),(1992,651,2557,839),(2572,211,3070,839)):
        d.box([l,t,r,b], "#123b3c", "#957144", 12, 2)
    section(d, 61, 382, "PERFORMANCE")
    section(d, 525, 1077, "OSCILLATOR BANK")
    section(d, 1154, 1792, "MIXER")
    section(d, 1851, 2542, "LADDER FILTER")
    section(d, 2600, 2943, "MAIN OUTPUT")
    section(d, 2148, 2365, "LOUDNESS / VCA", 851)
    bridge(d, "M1077 151H1154", [(1115,151)], lit=lit)
    bridge(d, "M1792 151H1851", [(1821,151)], lit=lit)
    bridge(d, "M2038 610H1984V832Q1984 851 2003 851H2148",
           [(2038,610)]+[(1984,y) for y in (658,742,817)]+[(x,851) for x in (2041,2106)], lit=lit)
    bridge(d, "M2365 851H2540Q2570 851 2570 821V151H2600",
           [(2482,851)]+[(2570,y) for y in (811,715,550,385,229,151)],lit=lit)
    for y in (300, 507, 713):
        bridge(d, f"M1104 {y}H1143", [(1123,y)], lit=lit)
    for x, y in ((1150,151),(1847,151),(2144,851),(2596,151)):
        d.path(f"M{x} {y}l-11 -6v12Z", "none", 0, "#f4dbab")
    bridge(d, "M2400 851V882H1504Q1488 882 1488 866V410H1517",
           [(x,882) for x in (1618,1775,1932,2089,2246)], returning=True)
    d.path("M1517 410l-12 -6v12Z", "none", 0, "#e8c18a")
    d.text(1930, 906, "VOICE RETURN TO EXT", 21, "#e1b987")
    d.text(1642, 231, "EXT / NOISE", 21, YELLOW)
    # Behind the performance/oscillator seam. No socket or user action at these apertures.
    bridge(d, "M502 399H510V837H1469M1507 837H1827V593H1847",
           [(510,y) for y in (457,580,670,772)]+[(x,837) for x in (660,865,1070,1275,1660)]
           +[(1827,712),(1827,593)], modulation=True)
    bridge(d, "M394 610H510", [(442,610)], modulation=True)
    d.text(482, 817, "MOD", 19, PATINA)


def caption(row):
    rid, kind, label = (row[k] for k in ("id", "kind", "label"))
    if rid in LABELS:
        return LABELS[rid]
    if rid.startswith("osc") and kind in ("selector", "button", "knob"):
        return label.split(" ", 1)[1]
    if rid.startswith(("filter_", "loudness_")) and kind == "knob":
        return label.split()[2]
    if rid.endswith(".scope"):
        return ""
    if row["surface"] == "lfo":
        return f"LFO {rid[3]}" if rid.endswith("_on") else re.sub(r"^LFO [1-4] ", "", label).split(" (")[0]
    if rid.startswith("velocity_lamp.") or rid.endswith(".readout"):
        return ""
    if row["surface"] in ("macro", "fx_pins") or rid.startswith("global.") and kind == "display":
        return ""
    return label.split(" (")[0].upper()


def knob(d, x, y, r, angle=None, selector=False):
    d.circle(x, y+3, r+2, "#231a14")
    d.circle(x, y, r, "url(#phenolic)", "#1b1713")
    for i in range(24):
        theta = i * math.tau / 24
        sx, sy = math.cos(theta), math.sin(theta)
        d.path(f"M{x+sx*(r-5)} {y+sy*(r-5)}L{x+sx*(r-1)} {y+sy*(r-1)}", "#9c815e", 1.5)
    d.circle(x, y, r*.70, "url(#bronze)", "#70543b", 2)
    if selector:
        d.box(around(x, y, r*.48, r*1.26), "url(#phenolic)", "#9d8058", r*.11)
    if angle is not None:
        theta = math.radians(angle)
        d.circle(x + math.sin(theta)*r*.78, y - math.cos(theta)*r*.78, 4, LIGHT)


def button(d, x, y, w, h, label="", state="released"):
    d.box(around(x, y, w, h), "#211a15", "#795a41", 8)
    inset = 7 if state == "pressed" else 4
    d.box(around(x, y + (2 if state == "pressed" else -1), w - inset*2, h - inset*2),
          "url(#yellow)" if state == "selected" else "url(#phenolic)", "#a07a53", 6)
    d.text(x, y + (2 if state == "pressed" else -1), label, min(24, h*.53),
           "#24190e" if state == "selected" else INK, max_width=w-12)


def jack(d, x, y, r, dormant=False, nut=False):
    if dormant:
        # Source art::jack: cap, dark internal ring and hole, dimmed together.
        d.add('<g opacity=".5">')
        if nut:
            points = " ".join(f"{x+(r+6)*math.sin(a*math.pi/180)},{y-(r+6)*math.cos(a*math.pi/180)}"
                              for a in range(30, 360, 60))
            d.add(f'<polygon points="{points}" fill="url(#stock-cap)" stroke="#77786f" stroke-width="1.5"/>')
        d.add('<g opacity=".5">')
        d.circle(x+3, y+4, r+1, "#000000")
        d.add("</g>")
        d.circle(x, y, r, "url(#stock-cap)", "#77786f", 1.5)
        d.circle(x, y, r*.66, "none", "#77786f", 3)
        d.circle(x, y, r*.36, "#050404")
        d.add("</g>")
    else:
        d.circle(x, y, r, "url(#bronze)", "#241c16")
        d.circle(x, y, r*.75, "#3f5143", "#aa8764")
        d.circle(x, y, r*.48, "#13130f", "#745438")


def mark(d, x, y, label, size=22):
    d.text(x, y, label, size, INK)


def control(d, row, state="neutral", *, legend=True):
    rid, kind = row["id"], row["kind"]
    x, y = row["pos"]
    l, t, r, b = row["hit"]
    w, h = r-l, b-t
    label = caption(row) if legend else ""
    if kind in ("knob", "selector"):
        radius = min(w, h)/2 - 8
        knob(d, x, y, radius, 21 if state == "live" else None, kind == "selector")
        if rid.startswith("osc") and kind == "selector":
            if rid.startswith("osc1"):
                mark(d, x, y-113, label, 22)
        elif rid == "filter_mode":
            mark(d, 1982, y+50, label, 20)
        else:
            mark(d, x, t-13 if kind == "knob" else y-113, label, 22)
    elif kind == "jack":
        dormant = rid in ("phones", "glide_jack", "decay_jack")
        nut = rid in ("glide_jack", "decay_jack")
        jack(d, x, y, 22 if nut else 34 if dormant else min(w,h)/2 - 9, dormant, nut)
        mark(d, x, b+15, label if row["surface"] != "lfo" and not nut else "")
    elif kind == "switch":
        d.box(around(x, y, w-2, h-2), "#211a16", "#977352", 9)
        d.box(around(x, y, w-17, h-17), "url(#yellow)" if state != "inert" else "#726752", "#65492f", 7)
        if rid in {"power", "noise_type", "osc3_control"}:
            d.path(f"M{x-w*.3} {y}h{w*.6}", "#6e512f", 3)
        else:
            d.path(f"M{x} {y-h*.27}v{h*.54}", "#6e512f", 3)
        if rid == "osc3_control" and legend:
            mark(d, x-33, y+74, label)
        else:
            mark(d, x, t-14, label)
        if rid == "noise_type" and legend:
            mark(d, x-10, b+13, "WHITE / PINK", 18)
    elif kind == "toggle":
        d.circle(x, y, 23, "url(#bronze)", "#252017", 3)
        travels = {"LO": (2, 16), "HI": (3, -5), "ULTRA": (5, -19)}
        dx, dy = travels.get(state, (5, -14)) if rid == "quality" else (5, -14)
        d.path(f"M{x} {y}L{x+dx} {y+dy}", "#d1aa7c", 12)
        d.circle(x+dx, y+dy, 7, "#f1cf9f")
        if rid == "quality" and legend:
            mark(d, x, y-50, "ULTRA", 19)
            mark(d, x-39, y, "HI", 19)
            mark(d, x, y+52, "LO", 19)
        elif row["surface"] == "lfo" and rid.endswith("_mode"):
            mark(d, x, y-68, "MODE", 21)
            mark(d, x, y-40, "RETRIG", 18)
            mark(d, x-70, y, "FREE", 18)
            mark(d, x+66, y, "ENV", 18)
        elif rid == "note_priority" and legend:
            mark(d, x, y-39, "LAST", 18)
            mark(d, x-59, y+22, "LOW", 18)
            mark(d, x+61, y+22, "HIGH", 18)
        else:
            mark(d, x, t-10, label, 20)
    elif kind in ("button", "tab"):
        if rid in {"osc2_timed", "osc3_timed", *(f"osc{i}_shape_mod" for i in (1,2,3))}:
            button(d, x, y, 60, 24, "", state)
            if rid.endswith("timed"):
                (l, t, r, b), path = glyph_path(chr(0x1d15f), 1000, "FreeSerif")
                assert 400 < b-t < 1100 and 120 < r-l < 450, "Use the shipped FreeSerif quarter-note outline"
                k = 7 / 200
                d.add(f'<path d="{path}" transform="translate({x+39-k*l} {y-k*(t+b)/2}) '
                      f'scale({k})" fill="{INK}" stroke="{INK}" stroke-width="{.45/k}"/>')
            else:
                d.text(x+39, y, "MOD", 18, INK, left=True)
        elif row["surface"] == "lfo" and rid.endswith(("_on", "_mono", "_timed", "_polarity")):
            button(d, x, y, 60, 25, "", state)
            d.text(x+39, y, label, 18, INK, left=True)
        elif rid == "standalone.typing":
            button(d, x, y, w-8, h-12, "", state)
            d.box(around(x,y,36,20),"none",INK,3)
            for yy in (y-4, y+2):
                for xx in range(round(x-12), round(x+14), 6):
                    d.circle(xx, yy, 1.5, INK)
        else:
            button(d, x, y, w - min(8,w*.1), h - min(8,h*.1),
                   label if not rid.startswith("octave_") else "", state)
            if rid.startswith("octave_"):
                d.path(f"M{x-10} {y}h20", INK, 3)
                if rid == "octave_up":
                    d.path(f"M{x} {y-10}v20", INK, 3)
            if rid == "rail.star":
                points = " ".join(
                    f"{x+sz*math.sin(i*math.pi/5)},{y-sz*math.cos(i*math.pi/5)}"
                    for i in range(10) for sz in (15 if i%2==0 else 6,)
                )
                d.add(f'<polygon points="{points}" fill="none" stroke="{INK}" stroke-width="2.3"/>')
            if rid in ("rail.prev", "rail.next"):
                flip = -1 if rid.endswith("prev") else 1
                d.path(f"M{x-flip*4} {y-8}l{flip*8} 8l{-flip*8} 8", INK, 3)
    elif kind == "lamp":
        if rid == "quality_indicator":
            d.circle(x, y, 57, "url(#bronze)", "#33291f")
            d.circle(x, y, 47, "url(#glass)", "#858365")
            if state == "LO":
                d.image("worn/hamster-wheel.png", around(x,y,80,80))
                d.image("worn/hamster-asleep.png", around(x,y+10,52,36))
            elif state in ("HI", "ULTRA"):
                d.image("worn/ultra-lens-on.png" if state == "HI" else "worn/tesla-lens-on.png",
                        around(x,y,86,86))
        elif rid.startswith("velocity_lamp"):
            d.box(row["hit"], "#49251b" if state == "neutral" else "#ff7028", "#261912", 2)
        else:
            d.circle(x, y, min(w,h)*.42, "url(#bronze)", "#2d271e")
            d.circle(x, y, min(w,h)*.30, "url(#jewel-off)" if state == "neutral" else "url(#jewel-on)", "#815136")
            mark(d, x, t-12, label, 19)
    elif kind in ("display", "field"):
        glass(d, row["hit"])
        if label and rid not in ("rail.name", "standalone.tempo"):
            mark(d, x, t-12, label, 20)
    elif kind == "wheel":
        d.box(around(x,y,88,241), "#211b15", "#927050", 20)
        d.box(around(x,y,74,172), "url(#phenolic)", "#4c4030", 14)
        for i in range(-6,7):
            d.path(f"M{x-30} {y+i*12}h60", "#898066", 3)
        mark(d, x, b+11, label)
    elif kind == "grip":
        for i in range(1, 5):
            d.path(f"M{r-7-i*8} {b-7}l{i*8} {-i*8}", "#d1b182", 3)


WAVE_PATHS = dict(re.findall(r'const ([A-Z_0-9]+): &str = "(M [^"]+)";', ART))


def detents(d, row, continuous=False):
    rid = row["id"]
    x, y = row["pos"]
    if rid.endswith("_range"):
        words = ["LO", "32'", "16'", "8'", "4'", "2'"]
    elif rid == "filter_poles":
        words = ["", "1", "2", "3", "4", ""]
    elif rid == "filter_mode":
        words = ["", "LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH", ""]
    else:
        osc3 = rid.startswith("osc3")
        second = "REVERSE_SHARK" if osc3 and continuous else "REVERSE" if osc3 else "SHARK"
        words = ["TRIANGLE",second,"REVERSE" if osc3 and continuous else "SAWTOOTH",
                 "SQUARE","WIDE","NARROW"]
    for a, word in zip((-83.75, -50.25, -16.75, 16.75, 50.25, 83.75), words):
        if not word:
            continue
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        d.path(f"M{x+62*s} {y-62*c}l{8*s} {-8*c}", LIGHT, 2.5)
        px, py = x+88*s, y-88*c
        if word in WAVE_PATHS:
            d.add(f'<g transform="translate({px} {py}) scale(.77)">')
            d.path(WAVE_PATHS[word], INK, 2.5)
            d.add("</g>")
        else:
            mark(d, px, py, word, 18)


def dot_font(source):
    body = source.split("const ASCII:")[1].split("\n    ];")[0]
    rows = [tuple(int(n, 16) for n in re.findall(r"0x[0-9A-Fa-f]+", line))
            for line in body.splitlines()[1:] if line.lstrip().startswith("[0x")]
    assert len(rows) == 95 and all(len(glyph) == 7 for glyph in rows)
    font = {chr(32 + i): dots for i, dots in enumerate(rows)}
    presets = (PANEL / "src/presets.rs").read_text()
    for char, name in (("★", "STAR"), ("☆", "HOLLOW"), ("▲", "UP"), ("▼", "DOWN")):
        mask = re.search(rf"const {name}: \[u8; 7\] = \[([^]]+)\];", presets)[1]
        font[char] = tuple(int(number, 16) for number in mask.split(", "))
    font["▶"] = (0x10, 0x18, 0x1c, 0x1f, 0x1c, 0x18, 0x10)
    font["▁"] = (0, 0, 0, 0, 0, 0, 0, 0, 0x1f)
    return font


def dot_sign(d, name, x, y, color):
    source = (PANEL / "src/presets.rs").read_text()
    mask = re.search(rf"const {name}: \[u8; 7\] = \[([^]]+)\];", source)[1]
    for j, bits in enumerate(int(n,16) for n in mask.split(", ")):
        for k in range(5):
            if bits & (16 >> k):
                d.circle(x+(k-2)*5,y+(j-3)*5,1.8,color)


def dots(d, font, text, x, y, step, *, left=False, color=AMBER):
    cells = [(i * 6 + k, j) for i, char in enumerate(text)
             for j, mask in enumerate(font[char]) for k in range(5) if mask & (16 >> k)]
    if not cells:
        return
    cols, rows = zip(*cells)
    start = x if left else x - (min(cols) + max(cols))*step/2
    top = y - (3 if left else (min(rows) + max(rows))/2)*step
    for col, row in cells:
        d.circle(start + col*step, top + row*step, step*.345, color)


def seven(d, bounds, text="", cells=3):
    source = (PANEL / "src/strip/worn.rs").read_text().split("const SEGS:")[1].split("\n    ];")[0]
    codes = dict(re.findall(r"\('([^']+)', \"([a-g]*)\"\)", source))
    assert len(codes) == 18
    pitch = 44.0
    w, h, t = pitch*.68, 84*.64, pitch*.19
    hx = t/2+1.3
    y1, y2, y3, y4 = t/2+1.2, h/2-1.2, h/2+1.2, h-t/2-1.2
    seg = {"a": [hx,0,w-hx,t], "g": [hx,h/2-t/2,w-hx,h/2+t/2], "d": [hx,h-t,w-hx,h],
           "f": [0,y1,t,y2], "b": [w-t,y1,w,y2], "e": [0,y3,t,y4], "c": [w-t,y3,w,y4]}
    shown = re.findall(r"[^.]\.?", text)
    shown = ([" "] * cells + shown)[-cells:]
    for i, pair in enumerate(shown):
        x = bounds[2] - 12 - pitch*(cells-i) + (pitch-w)/2
        y = (bounds[1]+bounds[3]-h)/2
        d.add(f'<g transform="translate({x} {y}) skewX(-7)">')
        for key, shape in seg.items():
            d.box(shape, AMBER if key in codes[pair[0]] else "#342b1d", radius=t/2)
        d.circle(w+4.5, h-3, t*.55, AMBER if pair.endswith(".") else "#342b1d")
        d.add("</g>")


def visible(d, row):
    # Keep caption checks scoped to what the current view exposes. Modal plates cover prior ink.
    l, t, r, b = row
    d.captions = [(name, ink) for name, ink in d.captions
                  if ink[2] <= l or ink[0] >= r or ink[3] <= t or ink[1] >= b]


def helm(rows, font, *, compact=False, standalone=False, effects=False, page="", conditional=False,
         quality="neutral", all_parts=True, values=True, browser=False, external=False):
    d = Drawing(BAY if compact else H)
    hull(d)
    routes(d, lit=values)
    for row in rows.values():
        rid = row["id"]
        if row["surface"] == "upper" and all_parts:
            if row["geometry"] == "conditional" and not conditional:
                continue
            if rid in ("quality_indicator", "quality"):
                state = quality
            elif rid == "osc3_control" and conditional or rid == "feedback" and not external:
                state = "inert"
            elif rid in ("osc2_timed", "osc3_timed") or rid == "ext_on" and external:
                state = "selected"
            elif row["kind"] == "knob" and values:
                state = "live"
            else:
                state = "neutral"
            if state == "inert":
                d.add('<g opacity=".54">')
            control(d, row, state)
            if state == "inert":
                d.add("</g>")
            if row["kind"] == "selector":
                detents(d, row, conditional)
    # The fixed dormant aperture belongs to the static plate in a native pack.
    if not all_parts:
        control(d, rows["phones"])
    for rid, hit in rail_positions(effects).items():
        rail = rows[rid] | {"hit": hit, "pos": centre(hit)}
        if rid == "rail.name":
            bounds = [hit[0], hit[1]+12, hit[2], hit[3]-12]
            glass(d, bounds)
            if values:
                dots(d, font, "INIT", bounds[0]+54, rail["pos"][1]-2, 5, left=True)
                dot_sign(d, "STAR", bounds[0]+28, rail["pos"][1]-2, "#58391f")
                dot_sign(d, "UP" if browser else "DOWN", bounds[2]-32, rail["pos"][1]-2, AMBER)
        elif all_parts:
            control(d, rail, "selected" if rid == f"rail.{page}" else "neutral")
    if standalone:
        for rid in ("tempo", "typing", "midi", "panic"):
            row = rows[f"standalone.{rid}"]
            if rid == "tempo":
                l,t,r,b = row["hit"]
                glass(d, [l+6,t+6,r-6,b-6])
                if values:
                    dots(d, font, "120 BPM", *row["pos"], 5)
            else:
                control(d, row)
    grip = [W-44, BAY-44, W, BAY] if compact else rows["resize_grip"]["hit"]
    if all_parts:
        control(d, rows["resize_grip"] | {"pos": centre(grip), "hit": grip})
    return d


def source_keys(d, rows, pressed=()):
    keys = [rows[f"key.{n}"] for n in range(1,45)]
    d.box([402,1110,3050,1740], "#262119", "#a88356", 9, 3)
    for index, row in enumerate(keys):
        l,t,r,b = row["hit"]
        if row["kind"] == "black_key":
            continue
        above = keys[index-1] if index > 0 else None
        below = keys[index+1] if index+1 < len(keys) else None
        sl = above["hit"][2]+3 if above and above["kind"] == "black_key" else l
        sr = below["hit"][0]-3 if below and below["kind"] == "black_key" else r
        n = t+(b-t)*.66+5
        z = 6 if row["id"] in pressed else 0
        outline = f"M{sl} {t}H{sr}V{n}H{r}V{b-z}H{l}V{n}H{sl}Z"
        d.path(outline, "#604b37", 1.2, "url(#ivory)")
    for row in keys:
        if row["kind"] == "black_key":
            l,t,r,b = row["hit"]
            d.box([l,t,r,b-(7 if row["id"] in pressed else 0)], "url(#phenolic)", "#181613", 5)
            d.box([l+4,t+8,r-4,b-(19 if row["id"] in pressed else 12)], "url(#phenolic)", "#514537", 4)


def deck(d, rows, font, page="global", *, macros=False, pressed=(), live=False, pins=False,
         drawer=False, pin_offer=False, static=False):
    if not drawer:
        d.box([28,BAY,369,H-14], "#133335", "#98754f", 11)
        d.box([375,BAY,3080,H-14], "#164244", "#98754f", 11)
        for x in (39, 353, 385, 3067):
            rivet(d, x, H-27, 5)
    if static:
        if not macros:
            for name in ("glide_jack", "decay_jack"):
                control(d, rows[name])
        return
    cells = sorted(rows.values(), key=lambda row: (row["surface"], row["pos"][1], row["pos"][0]))
    for row in cells:
        rid, surface = row["id"], row["surface"]
        if (not drawer and surface == ("macro" if macros else "wheels")
                or surface == page or surface == "fx_pins" and pins):
            if row["kind"] in ("white_key", "black_key"):
                continue
            if pin_offer and surface == "fx_pins" and rid not in ("fx.slot1.pin1.value", "fx.slot1.pin1.menu"):
                continue
            if rid.endswith(".menu") and surface == "fx_pins" and not pin_offer:
                continue
            state = "inert" if rid in ("voices", "double") and page == "global" else (
                "selected" if live and rid in ("global.voice_mode.mono", "global.stereo_mode.scatter",
                                               "global.placement.even") else "neutral")
            if state == "inert":
                d.add('<g opacity=".54">')
            control(d, row, state)
            if state == "inert":
                d.add("</g>")
            if rid.startswith("global.") and row["kind"] == "display" and rid != "global.voice_field":
                seven(d, row["hit"], "0.0" if live and rid not in ("global.voices", "global.detune", "global.auto") else "")
            if rid.endswith(".readout") and surface in ("arp","exp"):
                seven(d, row["hit"], "16t" if live and rid == "arp_rate.readout" else
                      "0.0" if live else "", 4 if surface == "exp" else 3)
            if live and row["kind"] in ("display","field"):
                if rid == "keyboard_range":
                    dots(d, font, "F2 - C6", *row["pos"], 4)
                elif rid.startswith(("lfo","exp.")) and rid.endswith((".modulates",".last",".input")):
                    dots(d, font, "CUTOFF" if rid.endswith(".modulates") else "NONE", *row["pos"], 4)
                elif surface == "macro":
                    dots(d, font, f"MACRO {rid[5]}", *row["pos"], 3.25)
                elif surface == "fx" and rid.endswith(".name"):
                    dots(d, font, "EMPTY" if not pins or pin_offer and ".slot1." not in rid else "ECHO", *row["pos"], 5)
                elif surface == "fx_pins" and rid.endswith(".value"):
                    label = "+ PIN" if pin_offer else ("TIME","RATE","MIX","GAIN")[int(rid[-7])-1]
                    dots(d,font,label,*row["pos"],2.25)
            if rid.endswith(".menu") and surface == "fx_pins":
                x,y = row["pos"]
                d.path(f"M{x-4} {y-4}l4 7 4 -7z", YELLOW, 1, YELLOW)
    if not macros and not drawer:
        mark(d, 243, 1415, "VELOCITY", 20)
    if page == "keys":
        source_keys(d, rows, pressed)
    elif page == "global":
        for x in (976,2370):
            d.path(f"M{x} 1066V1730", "#916c47", 3)
        for x, word in ((673,"VOICES"), (1673,"STEREO"), (2730,"OUTPUT")):
            section(d, x-99, x+99, word, 1715)
        for x, title in ((673,"MODE"), (1418,"VOICES PLAYED AS"), (1928,"PLACEMENT"), (2641,"AUTO GAIN")):
            mark(d,x,1096,title,24)
        if live:
            d.circle(1673,1601,12,"#e28d4b")
    elif page == "lfo":
        for i in range(1,5):
            detents(d, rows[f"lfo{i}_waveform"])
            x,y = rows[f"lfo{i}_level"]["pos"]
            mark(d, x, y-44, "OUT", 19)
            row = rows[f"lfo{i}.scope"]
            l,t,r,b = row["hit"]
            for j in range(1,5):
                d.path(f"M{l+15+j*70} {t+16}V{b-15}", "#315b46")
            if i == 1 and live:
                d.path(f"M{l+25} {(t+b)/2}q45 -80 95 0t95 0t95 0t90 0", "#b4cf86", 3)
    elif page == "exp" and live:
        l,t,r,b = rows["exp.response"]["hit"]
        d.path(f"M{l+12} {b-12}Q{l+120} {t+50} {r-12} {t+12}", "#e99950", 3)


def drawer_windows():
    windows = {}
    pattern = (r"const (SEARCH|TAGS|LIST|STATUS): Display = Display \{\s*x: ([\d.]+),\s*"
               r"y: ([\d.]+),\s*w: ([\d.]+),\s*h: ([^,]+),\s*pitch: ([\d.]+)")
    for label, x, y, w, h, pitch in re.findall(pattern, DRAWER):
        ht = H-BAY-27-float(h.split()[-1]) if h.startswith("FOOT") else float(h)
        windows[label] = (rect(float(x), BAY+float(y), float(w), ht), float(pitch))
    assert set(windows) == {"SEARCH", "TAGS", "LIST", "STATUS"}
    return windows


def preset_drawer(d, rows, font, mode):
    visible(d, [22,BAY,W-22,H])
    d.box([22,BAY,W-22,H-9], "url(#hull)", "#a68054", 9)
    windows = drawer_windows()
    for title, (bounds, _) in windows.items():
        glass(d, bounds)
        if title != "TAGS":
            mark(d, bounds[0]+80, BAY+27, {"SEARCH":"FIND", "LIST":"PRESETS", "STATUS":"PRESET"}[title], 24)
    for rid, row in rows.items():
        if row["surface"] == "presets" and row["kind"] == "button" and rid != "presets.update":
            control(d, row)
    def row(label, value, line=0, column=2, color=AMBER):
        (l,t,r,b), p = windows[label]
        y = t + ((1 if label == "SEARCH" else 11 if label == "LIST" and line > 0 else 1)
                 + 9 * max(0,line-1)+3.5)*p
        dots(d, font, value, l+column*p, y, p, left=True, color=color)
    row("SEARCH", "FIND PRESETS" if mode != "midi" else "MIDI LEARN")
    row("LIST", "ALL   FACTORY   MINE   FAVORITES")
    row("TAGS", "BASS               KEYS", line=1)
    row("TAGS", "LEAD               PAD", line=2)
    if mode == "midi":
        row("LIST", "CUTOFF FREQUENCY              CH 1 CC 74   REMOVE", 1)
        row("LIST", "MAIN OUTPUT VOLUME             LEARN", 2)
        row("LIST", "OSCILLATOR-1 RANGE             LEARN", 3)
    else:
        row("LIST", "▶ ☆ INIT                  FACTORY", 1)
        row("LIST", "  ★ BASS                  FACTORY  BASS", 2, color="#d28d57")
        row("LIST", "    LONG PULSE              YOURS    LEAD", 3, color="#d28d57")
        if mode == "edit":
            row("STATUS", "SAVE AS:")
            row("STATUS", "NAME  LONG PULSE▁", 2)
            row("STATUS", "TAGS  LEAD", 3)
            row("STATUS", "ENTER SAVES   ESC CANCELS", 4)
        else:
            row("STATUS", "INIT")
            row("STATUS", "FACTORY PRESET", 2)


def panel(d, bounds, title, *, clear_under=True):
    if clear_under:
        visible(d, bounds)
    d.box(bounds, "#173637", "#877454", 13, 4)
    d.text(bounds[0]+37, bounds[1]+41, title, 36, LIGHT, left=True)


def audio_midi(d, rows, page=None, error=False, warning=False):
    d.captions.clear()
    d.add(f'<rect width="{W}" height="{H}" fill="#08090b" opacity=".72"/>')
    panel(d, [360,155,2740,1635], "AUDIO & MIDI")
    # Source Dialog::svg attachment, row dimensions and baseline positions.
    values = ("System default (Built-in Audio)", "1 / 2", "DISABLED", "Input is disabled",
              "Device default", "256 frames", "Automatic (first available; 1 detected)", "ALL",
              "120 BPM (the arpeggiator's; applied at once)")
    d.text(415,297,"ALSA · Click a value to choose",31,PATINA,left=True)
    for rid, value in zip(AUDIO_ROWS, values):
        row = rows[f"standalone_settings.{rid}"]
        _,t,_,b = row["hit"]
        d.box([395,t,2705,b-12], "#102628", "#3c4b3d", 7)
        title = "BUFFER REQUEST" if rid == "buffer_size" else row["label"]
        d.text(425,t+41,title,30,INK,left=True)
        d.text(920,t+41,value,33,INK,left=True,max_width=1620)
        d.path(f"M2628 {t+31}h24l-12 16z", YELLOW, 2, YELLOW)
    priority = " · ordinary priority" if warning else ""
    d.text(415,1239,"RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms" + priority,
           34,LIGHT,left=True)
    if error:
        d.text(415,1307,"Output device unavailable",26,YELLOW,left=True)
    if warning:
        warning_y = 1343 if error else 1307
        d.text(415,warning_y,"Audio threads are running at ordinary priority.",23,YELLOW,left=True)
        d.text(415,warning_y+34,"Allow real-time priority to reduce the chance of dropouts.",23,YELLOW,left=True)
    d.text(415,1413 if error and warning else 1381 if warning else 1375,
           "External input is adapted to the output clock. Changing settings briefly interrupts sound.",
           23 if error else 27,PATINA,left=True)
    for label in ("refresh","cancel","apply_done"):
        row = rows[f"standalone_settings.{label}"]
        l,t,r,b = row["hit"]
        button(d,*row["pos"],r-l,b-t,{"apply_done":"APPLY" if error else "DONE"}.get(label,row["label"]),
               "selected" if label == "refresh" and page is None else "released")
    if page is not None:
        top = rows["standalone_settings.menu_choice"]["hit"][1]
        l, _, r, b = rows["standalone_settings.menu_next"]["hit"]
        l = rows["standalone_settings.menu_choice"]["hit"][0]
        visible(d, [l,top,r,b])
        d.box([l,top,r,b], "#173235","#b18c60",8,4)
        # No native invocation. This is a reachable MIDI Channel state with highlighted row 10
        # after one PageDown. move_by adjusts top to 1, leaving ten visible choices.
        choices = ["ALL", *map(str, range(1,17))]
        for i,label in enumerate(choices[page:page+10]):
            y = top+i*64
            if i == (0 if page == 0 else 9):
                d.box([l+4,y,r-4,y+64], "#3f4b39")
            if label == "ALL":
                d.path(f"M{l+28} {y+31}l11 11 22 -25", YELLOW, 5)
            d.text(l+85,y+32,label,32,INK,left=True)
        boundary = (l + r) / 2
        d.path(f"M{boundary} {b-63}v53", "#8f7046", 2)
        d.text((l+boundary)/2,b-31,"↑ Previous page",27,PATINA)
        d.text((boundary+r)/2,b-31,"Next page ↓",27,PATINA)


def ultra_note(d, splits):
    source = EDITOR.split("fn ultra_note_lines(splits: bool)")[1].split("    lines\n}")[0]
    first, variants = source.split("    if splits {")
    multi, one = variants.split("    } else {")
    one, last = one.split("    }\n    lines.extend")
    lines = re.findall(r'"([A-Z][^"]*)"', first+(multi if splits else one)+last)
    size = 12 * W / DEFAULT
    widths = [glyph_path(line,size)[0] for line in lines]
    w = max(r-l for l,_,r,_ in widths) + size*1.2
    h = size*(1.5*len(lines)+.3)
    right, top = 3023-83, 222-52
    bounds = [right-w, top, right, top+h]
    visible(d, bounds)
    d.box(bounds, "#173235", "#cdab75", 8, 3.4)
    for i, line in enumerate(lines):
        d.text(right-w/2, top+size*(.96+i*1.5), line, size, LIGHT if i == 0 else INK)


def menu(d, title, columns, anchor=(3055,1017), compact=False):
    # Runtime uses learn::Menu::in_columns and ::placed with measured font advances.
    # These panels show a concrete set of visible groups at a plausible measured size.
    size, row_h = 25, 53
    widths = [max(280, max(glyph_path(word,size)[0][2] for word in col)+90) for col in columns]
    w, h = sum(widths), (max(map(len,columns))+1)*row_h+14
    x = max(15, min(anchor[0]-w, W-15-w))
    y = anchor[1] if not compact and anchor[1]+h < H-10 else anchor[1]-h
    y = min(y, d.height-h-14)
    panel(d, [x,y,x+w,y+h], title)
    for width, col in zip(widths, columns):
        for i, word in enumerate(col):
            yy = y+(i+1.55)*row_h
            if word.startswith("+"):
                d.box([x+12,yy-21,x+width-12,yy+21], "#544d31",radius=6)
            d.text(x+32,yy,word.lstrip("+#"),size,LIGHT if word.startswith("#") else INK,left=True)
        x += width


def fx_browser(d, rows, font, parameter=False):
    # Source fx::list_rect, anchored beneath the open slot.
    slot_left = rows["fx.slot1.name"]["hit"][0] + 6
    left = max(380, min(slot_left-20, 3080-8-1480))
    top = BAY + 170
    bounds = rect(left,top,1480,540)
    visible(d,bounds)
    d.box(bounds,"url(#bronze)","#a28257",10)
    glass(d,[left+20,top+20,left+1460,top+520])
    text = (
        "SLOT 1  ECHO  -  PARAMETERS",
        "FIND:                         ALL          PINNED",
        "DELAY TIME                360 MS             PIN",
        "FEEDBACK                   40 %              PIN",
        "MIX                        30 %              PIN",
    ) if parameter else (
        "SLOT 1  -  CHOOSE AN EFFECT",
        "FIND:                             NAME  MAKER  TYPE  RECENT",
        "ECHO                    EXAMPLE         DELAY      CLAP",
        "ROOM                    EXAMPLE         REVERB     CLAP",
    )
    for i,line in enumerate(text):
        dots(d,font,line,left+30,top+50+i*40,4,left=True)


def studies(rows, font):
    d = Drawing(1420)
    d.box([0,0,W,d.height],"url(#hull)")
    d.text(W/2,60,"PIERCED BRASS TRAY · HARDWARE",48,LIGHT)
    items = (
        ("SMALL POT","cutoff"), ("LARGE POT","osc2_frequency"), ("SELECTOR","filter_mode"),
        ("ROCKER","osc1_on"), ("VERTICAL ROCKER","noise_type"), ("POWER ROCKER","power"),
        ("3-WAY TOGGLE","quality"), ("HORIZONTAL TOGGLE","note_priority"), ("RAIL KEY","rail.global"),
        ("MOMENTARY KEY","osc2_timed"), ("WHEEL","pitch_wheel"), ("ACTIVE JACK","velocity_jack"),
        ("PHONES · INERT","phones"), ("GLIDE JACK · INERT","glide_jack"),
        ("VELOCITY CELL","velocity_lamp.1"), ("AMBER JEWEL","power_lamp"),
        ("QUALITY · LO","quality_indicator"), ("QUALITY · HI","quality_indicator"),
        ("QUALITY · ULTRA","quality_indicator"), ("RESIZE GRIP","resize_grip"),
    )
    for i,(label,rid) in enumerate(items):
        x,y = 198+(i%8)*385, 225+(i//8)*340
        d.box(around(x,y+18,358,300),"#153233","#896446",12)
        row = rows[rid]
        l,t,r,b = row["hit"]
        state = label.split()[-1] if rid == "quality_indicator" else "live"
        control(d,row | {"pos":[x,y],"hit":around(x,y,r-l,b-t)},state,legend=False)
        d.text(x,y+147,label,26,INK)
    for x, label, fill, angle in (
        (1740,"NATURAL RELEASED","url(#ivory)",0),(2100,"NATURAL DEPRESSED","url(#ivory)",-4),
        (2460,"SHARP RELEASED","url(#phenolic)",0),(2820,"SHARP DEPRESSED","url(#phenolic)",-4),
    ):
        y = 947
        d.box(around(x,y+12,334,172), "#173537","#967451",10)
        d.path(f"M{x-143} {y+43}h286", "#8f6a48", 2)
        d.add(f'<g transform="rotate({angle} {x+118} {y+8})">')
        d.path(f"M{x-132} {y-3}H{x+124}v22H{x-127}z","#b49a73",2,fill)
        d.add("</g>")
        d.circle(x+118,y+8,7,"url(#bronze)")
        d.text(x,y+105,label,25)
    d.text(1554,1115,"SAME REAR PIVOT · 4° STUDY TRAVEL",30,LIGHT)
    d.text(610,1240,"DOT-MATRIX GLASS",26)
    glass(d,around(610,1310,515,68))
    dots(d,font,"120 BPM",610,1310,6)
    d.text(1580,1240,"SEVEN-SEGMENT GLASS",26)
    bounds = around(1580,1310,194,84)
    glass(d,bounds)
    seven(d,bounds,"-0.5",4)
    d.text(2490,1240,"RIVET · JEWEL · STAR PIERCING",26)
    rivet(d,2370,1310,28)
    d.circle(2490,1310,40,"url(#glass)","#b79667",5)
    aperture(d, 2600, 1310, 33, lit=True)
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("kit_source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows, excluded = load(args.snapshot)
    font = dot_font(args.kit_source.read_text())
    output = args.output
    write_manifest(output / "controls.toml", rows, excluded)
    clearances = []
    def save(name,d):
        clearances.append((d.save(output,name), name))
    save("01-face-plate",helm(rows,font,all_parts=False,values=False))
    save("01-compact-face-plate",helm(rows,font,compact=True,all_parts=False,values=False))
    for label,standalone,effects in (("host",False,False), ("standalone",True,False), ("effects",True,True)):
        save(f"02-compact-{label}",helm(rows,font,compact=True,standalone=standalone,effects=effects))
    for page in ("global","keys","lfo","exp"):
        bare = helm(rows,font,page=page,all_parts=False,values=False)
        deck(bare,rows,font,page,static=True)
        save(f"03-{page}-base",bare)
        d = helm(rows,font,page=page)
        deck(d,rows,font,page,live=True)
        save(f"03-{page}",d)
    d = helm(rows,font,page="macro")
    deck(d,rows,font,macros=True,live=True)
    save("03-global-macros",d)
    d = helm(rows,font,page="keys",conditional=True,quality="LO")
    deck(d,rows,font,"keys",pressed={"key.1","key.2"},live=True)
    save("04-conditional-osc-and-held-keys",d)
    save("04-external-active", helm(rows,font,compact=True,external=True,quality="HI"))
    for page, pins, offer in (("arp",False,False), ("fx",False,False),
                              ("fx",True,False), ("fx",True,True)):
        d = helm(rows,font,standalone=page=="fx",effects=page=="fx",page=page)
        deck(d,rows,font,"global",live=True)
        bounds = [370,BAY,3080,BAY+(265 if page == "arp" else 370 if pins else 170)]
        visible(d,bounds)
        d.box(bounds,"#143637","#a58558",10)
        d.add(f'<clipPath id="lower-drawer"><rect x="370" y="{BAY}" width="2710" height="{bounds[3]-BAY}"/></clipPath>')
        d.add('<g clip-path="url(#lower-drawer)">')
        deck(d,rows,font,page,live=True,pins=pins,drawer=True,pin_offer=offer)
        d.add("</g>")
        save(f"05-{page}" + ("-pin-offer" if offer else "-pins" if pins else ""),d)
        if page == "fx" and not offer:
            fx_browser(d,rows,font,parameter=pins)
            save("06-fx-parameters" if pins else "06-fx-picker", d)
    for mode in ("list","edit","midi"):
        d = helm(rows,font,browser=True)
        preset_drawer(d,rows,font,mode)
        save(f"07-presets-{mode}",d)
    for page,error,warning in ((None,False,False),(None,True,True),(None,False,True),(0,False,False),(1,False,False)):
        d = helm(rows,font,standalone=True,page="global")
        deck(d,rows,font,"global",live=True)
        audio_midi(d,rows,page,error,warning)
        save("08-audio-" + ("error" if error else "warning" if warning else "midi"
                            if page is None else f"picker-{page+1}"),d)
    for splits in (False, True):
        for compact in (True, False):
            d = helm(rows,font,compact=compact,quality="ULTRA",page="global" if not compact else "")
            if not compact:
                deck(d,rows,font,"global",live=True)
            ultra_note(d,splits)
            suffix = ("split" if splits else "whole") + ("" if compact else "-expanded")
            save("09-ultra-" + suffix,d)
    save("09-ultra-dismissed", helm(rows,font,compact=True,quality="ULTRA"))
    d = helm(rows,font,compact=True)
    menu(d,"SETTINGS",[
        ("#LOOK","+REALISTIC","CLASSIC","#LETTERING","+STANDARD","LARGE","#TICKS & TITLES","+STANDARD","QUIET"),
        ("#FREQUENCY DIALS","+SEMITONES","HARDWARE","#WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON"),
        ("#MOD WHEEL SOURCE","CHOOSE SOURCE…","#MPE","INPUT & TIMBRE…"),
    ],compact=True)
    save("10-compact-settings",d)
    d = helm(rows,font,standalone=True,effects=True,page="global")
    deck(d,rows,font,"global",live=True)
    menu(d,"SETTINGS",[
        ("#LOOK","+REALISTIC","CLASSIC","INSTALLED LOOK","#LETTERING","+STANDARD","LARGE",
         "#TICKS & TITLES","+STANDARD","QUIET","#FREQUENCY DIALS","+SEMITONES","HARDWARE"),
        ("#WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON","#MOD WHEEL SOURCE","CHOOSE SOURCE…",
         "#MPE","INPUT & TIMBRE…","#STANDALONE","AUDIO & MIDI…","#AGENTS","ALLOW","+OFF","COPY SETUP: CLAUDE CODE"),
    ])
    save("10-standalone-settings",d)
    for i,(label,words,anchor) in enumerate((
        ("MPE OPTIONS",("#MPE INPUT","+AUTO","LOWER ZONE","OFF","#TIMBRE REST","+CENTERED ON 64","FROM 0","FROM NOTE START"),(3055,1017)),
        ("SIZE",("75%","+100%","125%","150%","FIT TO SCREEN"),(3055,1017)),
        ("MOD WHEEL SOURCE",("+MOD WHEEL (CC 1)","AFTERTOUCH","OTHER…"),(3055,1017)),
        ("CUTOFF FREQUENCY",("MIDI LEARN","REMOVE MIDI ASSIGNMENT","SHOW MIDI ASSIGNMENTS"),(2350,540)),
        ("OSCILLATOR-3 WAVEFORM",("+STEPPED","CONTINUOUS","MIDI LEARN"),(1370,700)),
        ("LFO 1 WAVEFORM",("+STEPPED","CONTINUOUS","REVERSE"),(1100,1300)),
        ("QUALITY",("HIDE INDICATOR","SHOW INDICATOR"),(3080,530)),
        ("GLIDE",("NORMAL","LONG","MIDI LEARN"),(670,794)),
        ("PITCH WHEEL",("±2 SEMITONES","±12 SEMITONES","MIDI LEARN"),(660,1530)),
    ),1):
        d = helm(rows,font,standalone=i==9,page="lfo" if i==6 else "global")
        deck(d,rows,font,"lfo" if i==6 else "global",live=True)
        menu(d,label,[words],anchor)
        save(f"11-context-{i:02}",d)
    d = helm(rows,font,page="lfo")
    deck(d,rows,font,"lfo",live=True)
    sx,sy = rows["lfo1_level"]["pos"]
    tx,ty = rows["cutoff"]["pos"]
    d.path(f"M{sx} {sy} C{sx} {sy+110} {tx-170} {ty+270} {tx} {ty}","#3e653b",10)
    d.path(f"M{sx} {sy} C{sx} {sy+110} {tx-170} {ty+270} {tx} {ty}","#acd375",4)
    d.circle(tx,ty,57,"none","#acd375",3)
    menu(d,"LFO 1 → CUTOFF",[("DEPTH     +25 %","TYPE VALUE…","REMOVE","REMOVE ALL")],(2580,520))
    save("12-modulation-assignment",d)
    for label,description in (
        ("WHAT'S NEW",("CA-72","RELEASE NOTES","SCROLL TO READ MORE","CLOSE")),
        ("UPDATE AVAILABLE",("A NEW CA-72 VERSION IS AVAILABLE","VIEW RELEASE")),
        ("AUDIO & MIDI",("AUDIO COULD NOT START","CHECK THE OUTPUT DEVICE","CLOSE")),
    ):
        d = helm(rows,font,compact=label!="AUDIO & MIDI",standalone=label=="AUDIO & MIDI")
        menu(d,label,[description],(2350,740),d.height==BAY)
        save("13-"+label.lower().replace("'", "").replace(" & ","-").replace(" ","-"),d)
    save("14-hardware-study",studies(rows,font))
    d = Drawing(600)
    d.box([0,0,W,d.height], "url(#hull)")
    d.text(1554,77,"LAMP AND BUTTON TRAVEL STUDIES",42,LIGHT)
    for i, (caption, color) in enumerate(zip(("OFF","22%","55%","100%"),
                                             ("#361d16","#72351d","#bb652b",AMBER))):
        x = 285+i*230
        d.circle(x,232,58,"url(#bronze)","#211b17",4)
        d.circle(x,232,40,color,"#815136",4)
        mark(d,x,328,caption,32)
    for x,label,state in ((1590,"RAIL KEY RELEASED","released"),(1930,"RAIL KEY PRESSED","pressed"),
                          (2360,"TOGGLE CENTER","released"),(2720,"TOGGLE UP","selected")):
        if x < 2200:
            button(d,x,232,170,62,"",state)
        else:
            d.circle(x,232,28,"url(#bronze)","#201913",3)
            d.path(f"M{x} 239l{8 if state=='selected' else 1} {-42 if state=='selected' else -17}", "#d1aa7c", 17)
        mark(d,x,328,label,30)
    for x,drop in ((1590,0),(1930,9)):
        d.box(around(x,429,166,24),"url(#bronze)","#30251a",5)
        d.box(around(x,398+drop,144,29),"url(#phenolic)","#a07a53",4)
        d.path(f"M{x-56} {431-drop}v-8l4 -4 4 4 4 -4 4 4 4 -4 4 4v8", "#bc8656", 2)
    d.text(1758,513,"SAME BEZEL · VERTICAL TRAVEL",32,LIGHT)
    save("15-lamp-and-button-study",d)
    print("Smallest measured engraved caption pair:", min(clearances))
    assert all(pair[0] >= .5 for pair, _ in clearances), min(clearances)


if __name__ == "__main__":
    main()
