"""Generate flat elevations and same-palette state diagrams. No plugin or Blender execution."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from math import hypot, sin, cos, radians
from pathlib import Path
from xml.sax.saxutils import escape
import json
import re
import sys

from PIL import ImageFont

from layout import COMPACT, CONTEXT, FULL, PANEL, STAGES, W, manifest, selector_sites, size, write_manifest

ALLOY = "#858177"
INK = "#f4f0e6"
GRAPHITE = "#242a2c"
GLASS = "#111e1b"
AMBER = "#ffb457"
GREEN = "#8ff0b9"
FONT = Path("third_party/urw-gothic/URWGothic-Demi.otf")
CAPS = "URW Gothic"
SAMPLES = {"rail.name": "FACTORY INIT", "standalone.tempo": "120 BPM",
           "keyboard_range": "F2 - C6", "exp.input": "MPE", "exp.last": "F2",
           "exp.modulates": "CUTOFF", "global.voice_field": "", "global.auto": "OFF"}


@lru_cache
def font(px):
    return ImageFont.truetype(str(FONT), px)


def overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


class Drawing:
    def __init__(self, name, height, width):
        self.name, self.height, self.width = name, height, width
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
                    f'height="{round(width * height / W)}" viewBox="0 0 {W} {height}">',
                    f'<title>{name}</title>',
                    '<defs><linearGradient id="metal" x2="0" y2="100%">'
                    '<stop stop-color="#5d625e"/><stop offset=".5" stop-color="#888984"/>'
                    '<stop offset="1" stop-color="#3c4140"/></linearGradient>'
                    '<linearGradient id="titanium" x2="0" y2="100%">'
                    '<stop stop-color="#9f9a8e"/><stop offset=".1" stop-color="#77776e"/>'
                    '<stop offset=".64" stop-color="#888478"/><stop offset="1" stop-color="#67665e"/>'
                    '</linearGradient></defs>']
        self.captions = []

    def rect(self, x, y, w, h, fill, stroke="none", sw=1, rx=0):
        self.svg.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
                        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def bounds(self, bounds, fill, stroke="none", sw=1, rx=0):
        self.rect(*bounds[:2], *size(bounds), fill, stroke, sw, rx)

    def circle(self, x, y, r, fill, stroke="none", sw=1):
        self.svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{sw}"/>')

    def path(self, path, color, width=3, fill="none", extra=""):
        self.svg.append(f'<path d="{path}" fill="{fill}" stroke="{color}" '
                        f'stroke-width="{width}" {extra}/>')

    def polygon(self, points, color, edge="none"):
        self.path("M " + " L ".join(f"{x:.3f} {y:.3f}" for x, y in points) + " Z", edge, 2, color)

    def caption(self, x, y, value, height=24, width=420, color=INK, group="panel"):
        if not value:
            return
        # Measure the actual fallback face's glyph bounds at 4× and center the ink.
        face = font(round(height * 4))
        l, t, r, b = [q / 4 for q in face.getbbox(value, anchor="ls")]
        stretch = min(1, width / max(1, r - l))
        ix, iy = (l + r) / 2, (t + b) / 2
        self.svg.append(f'<text transform="translate({x} {y}) scale({stretch:.5f} 1)" '
                        f'x="{-ix:.3f}" y="{-iy:.3f}" fill="{color}" font-family="{CAPS}" '
                        f'font-weight="600" font-size="{height}">{escape(value)}</text>')
        bounds = [x + (l - ix) * stretch, y + t - iy, x + (r - ix) * stretch, y + b - iy]
        self.captions.append((group, value, bounds))

    def save(self, folder):
        (folder / (self.name + ".svg")).write_text("\n".join(self.svg + ["</svg>"]) + "\n")


def dot_rows(path):
    raw = path.read_text().split("const ASCII:", 1)[1].split("\n    ];", 1)[0]
    rows = re.findall(r"\[((?:0x[\da-fA-F]+, ){6}0x[\da-fA-F]+)\]", raw)
    assert len(rows) == 95
    return [[int(x, 16) for x in row.split(", ")] for row in rows]


def dots(d, bounds, value, table):
    x, y, X, Y = bounds
    pitch = min(5.3, (X - x - 14) / (len(value) * 6), (Y - y - 8) / 7)
    sx, sy = (x + X - pitch * (6 * len(value) - 2)) / 2, (y + Y - 6 * pitch) / 2
    for i, c in enumerate(value):
        for row, mask in enumerate(table[ord(c) - 32]):
            for col in range(5):
                d.circle(sx + (i * 6 + col) * pitch, sy + row * pitch, pitch * .36,
                         AMBER if mask & (1 << (4 - col)) else "#3d3326")


def seven(d, bounds, value):
    # Geometry and character-to-segment mapping from strip/worn.rs::seven.
    raw = (PANEL / "strip/worn.rs").read_text().split("const SEGS:", 1)[1].split("];", 1)[0]
    masks = dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", raw))
    x, y, X, Y = bounds
    pitch, cw, ch, t = 44, 44 * .68, 84 * .64, 44 * .19
    hw = t / 2 + 1.3
    y1, y2, y3, y4 = t / 2 + 1.2, ch / 2 - 1.2, ch / 2 + 1.2, ch - t / 2 - 1.2
    coords = [(hw, 0, cw - 2*hw, t), (cw-t, y1, t, y2-y1),
              (cw-t, y3, t, y4-y3), (hw, ch-t, cw-2*hw, t),
              (0, y3, t, y4-y3), (0, y1, t, y2-y1),
              (hw, ch/2-t/2, cw-2*hw, t)]
    for i, c in enumerate(value):
        cx = X - 12 - pitch * (len(value) - i) + (pitch - cw) / 2
        d.svg.append(f'<g transform="translate({cx} {(y + Y - ch) / 2}) skewX(-7)">')
        for k, (rx, ry, rw, rh) in zip("abcdefg", coords):
            d.rect(rx, ry, rw, rh, GREEN if k in masks[c] else "#293a31", rx=t/2)
        d.svg.append("</g>")


def caption_position(c):
    x, y = c["pos"]
    id_, surface, kind = c["id"], c["surface"], c["kind"]
    w, h = size(c["hit"])
    label = c["draw_label"]
    if surface == "upper":
        if id_ == "overload":
            return x + 100, y, label, 23, 120
        if id_ == "quality":
            return x, y + 75, label, 21, 105
        if id_ == "power":
            return x, y - 84, label, 21, 102
        if id_ == "phones":
            return x, y + 42, label, 20, 104
        if id_ == "osc3_control":
            return x, y + 92, label, 20, 105
        if id_.endswith("_range"):
            return x - 89, y + 52, label, 23, 100
        if id_.endswith("_waveform"):
            return x - 41, y + 65, label, 23, 140
        if kind in ("knob", "selector"):
            return x, y + (76 if w >= 140 else 66), label, 24, 150
        if kind == "button":
            return x + (62 if id_.endswith("_timed") else 44), y, label, 19, 54
        if id_ == "noise_type":
            return x, y + 80, "NOISE TYPE", 21, 128
        return x, y, label, 21, w - 14
    if surface == "rail":
        value = {"rail.prev": "‹", "rail.next": "›", "rail.star": "☆",
                 "rail.settings": "SET"}.get(id_, label)
        return x, y, value, 25 if id_ in ("rail.prev", "rail.next", "rail.star") else 22, w - 13
    if kind in ("knob", "selector"):
        if surface == "macro":
            return x, y, "", 18, w
        if surface == "lfo":
            label = re.sub(r"^LFO \d+ ", "", label)
        return x, y + min(69, h/2 + 12), label, 22, 184
    if kind == "wheel":
        return x, y + 151, "PITCH" if id_ == "pitch_wheel" else "MOD", 23, 102
    if surface == "wheels" and kind in ("switch", "toggle"):
        return x + 3, y + (42 if kind == "toggle" else 32), label.split(" (")[0], 19, 165
    if kind in ("button", "row", "tab", "field"):
        if surface == "lfo":
            label = re.sub(r"^LFO \d+ ", "", label).split(" (")[0]
        return x, y, label, 22, w - 10
    return x, y, "", 22, w


def draw_control(d, c, glyphs, active=False, hit=False):
    x, y = c["pos"]
    b = c["hit"]
    w, h = size(b)
    kind, id_ = c["kind"], c["id"]
    if id_ == "phones" and not active:
        return
    if hit:
        d.bounds(b, "none", "#e8a865", 2)
        for legend in c.get("legend_hit", []):
            d.bounds(legend, "none", "#a6a2d0", 2)
    if kind in ("knob", "selector"):
        radius = min(w, h) * .4
        d.circle(x, y, radius + 5, "#191e20", "#797e77", 2)
        d.circle(x, y, radius, "url(#metal)", "#dad5ca", 2.8)
        d.circle(x, y, radius - 5, "#555a57", "#202727", 1)
        if active:
            d.path(f"M{x-16},{y-25} l-9,-16", INK, 4)
        if c["surface"] == "upper" and kind == "selector":
            selector(d, c)
    elif kind in ("button", "switch", "tab", "row", "field"):
        if c["surface"] == "upper" and kind == "button":
            d.rect(x - 29, y - 12, 57, 24, "#242a2c", "#8d9189", 1.2, 2)
        else:
            d.rect(x - w*.45, y - h*.38, w*.9, h*.76, "#303536", "#797b70", 2, 3)
            if kind == "switch":
                d.path(f"M{x-w*.36},{y+h*.25} h{w*.72}", "#171b1b", 4)
            if active and (id_.endswith(".on") or id_ == "arp.up"):
                d.rect(x - w*.42, y + h*.22, w*.84, 4, AMBER, rx=2)
    elif kind == "display":
        d.bounds(b, GLASS, "#58665c", 3, 4)
        if active:
            if id_.endswith(".readout") or id_ in ("global.voices", "global.drive", "global.level",
                                                    "global.entropy", "global.inner", "global.width", "global.detune"):
                sample = {"arp_rate.readout": " 16", "arp_octaves.readout": "  2",
                          "global.voices": "  4", "global.level": " -6"}
                seven(d, b, sample.get(id_, " 42"))
            elif id_.endswith(".scope") or id_ == "exp.response":
                d.path(f"M{x-w*.42},{y+h*.2} q{w*.2},{-h*.8} {w*.42},0 t{w*.42},0", GREEN, 4)
            else:
                sample = SAMPLES.get(id_, "PLATE" if c["surface"].startswith("fx")
                                     else "ON" if w < 170 else "FILTER")
                if sample:
                    dots(d, b, sample, glyphs)
    elif kind == "lamp":
        if id_ == "quality_indicator":
            d.circle(x, y, 40, "#15191a", "#b9b7a9", 4)
        else:
            r = min(w, h) / 2 - 2
            d.circle(x, y, r, "#192222", "#7d8176", 2)
            if active:
                d.circle(x, y, r * .54, AMBER, "#bb752d", 2)
    elif kind == "jack":
        r = min(w, h) * .42
        d.circle(x, y, r, "#323837", "#b3b3a5", 3)
        d.circle(x, y, r*.49, "#101516")
    elif kind == "toggle":
        d.circle(x, y, 22, GRAPHITE, "#acae9e", 3)
        if active:
            d.path(f"M{x},{y} v-24", "#dbd7ca", 12, extra='stroke-linecap="round"')
    elif kind == "wheel":
        d.rect(x - 41, y - 126, 82, 252, "#24292a", "#939487", 3, 7)
        for dy in range(-100, 106, 19):
            d.path(f"M{x-24},{y+dy} h48", "#555d56", 4)
    elif kind == "grip":
        for i in (0, 9, 18):
            d.path(f"M{b[2]-13-i},{b[3]-11} l{i+5},{-i-5}", "#93988e", 2.4)
    elif kind == "fastener":
        d.circle(x, y, 7, "#565d5a", "#9b9c8e", 1)
        d.path(f"M{x-4},{y+3} l8,-6", "#1d2325", 1.7)
    else:
        raise ValueError((id_, kind))
    cx, cy, label, height, width = caption_position(c)
    if kind != "display" and surface_for_caption(c):
        d.caption(cx, cy, label, height, width)


def surface_for_caption(c):
    return c["kind"] not in ("grip", "fastener") and c["surface"] != "osc_mod_overlay"


def selector(d, c):
    id_ = c["id"]
    x, y = c["pos"]
    art = (PANEL / "art.rs").read_text()
    lookup = ((id_.endswith("_range"), ["LO", "32′", "16′", "8′", "4′", "2′"]),
              (id_.endswith("_waveform"), ["TRIANGLE", "REVERSE" if id_.startswith("osc3")
                                         else "SHARK", "SAWTOOTH", "SQUARE", "WIDE", "NARROW"]),
              (id_ == "filter_poles", ["1", "2", "3", "4"]),
              (id_ == "filter_mode", ["LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH"]))
    values = next(v for match, v in lookup if match)
    for (a, (px, py)), value in zip(selector_sites(c), values):
        xs, ys = x + 61*sin(radians(a)), y - 61*cos(radians(a))
        xe, ye = x + 68*sin(radians(a)), y - 68*cos(radians(a))
        d.path(f"M{xs},{ys} L{xe},{ye}", "#d1cbbb", 2.5)
        icon = re.search(fr'const {value}: &str = "([^"]+)";', art)
        if icon:
            d.svg.append(f'<g transform="translate({px} {py}) scale(.86)">')
            d.path(icon[1], INK, 2.5)
            d.svg.append("</g>")
        else:
            d.caption(px, py, value, 21, 34)


def route(d, active):
    dark = "#4d6458"
    d.rect(1083, 555, 1942, 71, GLASS, "#a19f8f", 4, 9)
    d.rect(1250, 546, 612, 89, "#121c19", "#c6c0a9", 4, 10)
    # Five switched channels enter one collector; lower leg is the external preamp.
    for y in (221, 349, 477, 605, 733):
        d.path(f"M1035,{y} H1099 Q1117,{y} 1117,{y+(16 if y < 589 else -16)} V589",
               dark, 4)
    d.path("M1117,589 H3005", dark, 3)
    for i, x in enumerate(range(1145, 2996, 29)):
        h = (18 + 12 * (1 - min(1, abs(x-1554) / 308))) if 1250 < x < 1862 else 12
        bright = active and i % 19 < 13
        d.rect(x, 589-h/2, 19, h, GREEN if bright else "#354942", rx=2)
    # A-440 is injected in the VCA output circuit. The return is pre-master.
    d.path("M2193,490 V589", "#9aa89c", 3)
    d.path("M2390,589 V666 H2605 V678 M2605,812 V898 H1120 V733 H1095",
           "#a78561", 3, extra='stroke-dasharray="10 8"')
    for x in (1210, 1878, 2420, 3008):
        d.path(f"M{x-10} 579 L{x+1} 589 L{x-10} 599", GREEN if active else "#859c8d", 2.5)
    d.path("M2605,525 V555 M2845,492 V555", "#9aa89c", 3)


def draw_keys(d, entries, active):
    keys = sorted((c for c in entries if c["kind"].endswith("_key")), key=lambda c: int(c["id"].split(".")[-1]))
    d.bounds([395, 1108, 3050, 1739], "#101516", "#555954", 3)
    for index, c in enumerate(keys):
        if c["kind"] != "white_key":
            continue
        x, y, X, Y = c["hit"]
        prev = keys[index-1] if index else {}
        nxt = keys[index+1] if index+1 < len(keys) else {}
        l = prev["hit"][2] + 3 if prev.get("kind") == "black_key" else x
        r = nxt["hit"][0] - 3 if nxt.get("kind") == "black_key" else X
        notch = 1526.96
        depressed = active and index == 0
        points = [(l,y), (r,y), (r,notch), (X,notch),
                  (X,Y-(13 if depressed else 0)), (x,Y-(13 if depressed else 0)), (x,notch), (l,notch)]
        d.polygon(points, "#cac5b7" if depressed else "#e4ddd0", "#383a35")
        d.path(f"M{x+3},{Y-(15 if depressed else 3)} H{X-3}", "#aca89b", 3)
    for index, c in enumerate(keys):
        if c["kind"] != "black_key":
            continue
        x, y, X, Y = c["hit"]
        depressed = active and index == 3
        d.bounds([x,y,X,Y-(11 if depressed else 0)], "#1e2425", "#585b55", 2, 4)
        d.path(f"M{x+7},{y+6} V{Y-(15 if depressed else 7)} H{X-7}", "#404746", 3)
    return [c for c in entries if not c["kind"].endswith("_key")]


def draw_upper(d, groups, glyphs, flavor, compact=False, page=None, active=False, hit=False):
    page = page or ("keys" if flavor == "standalone" else "global")
    d.rect(0, 0, W, d.height, "#1e2425")
    d.rect(15, 0, W-30, 925, ALLOY, "#a8a69a", 2)
    d.rect(15, 925, W-30, 116, "#1c2224", "#a4a196", 2)
    d.rect(34, 16, 3040, 105, "url(#titanium)", "#c0bcad", 2)
    d.rect(1046, 25, 1016, 85, "#272d2e", "#b2ac9a", 2, 4)
    d.caption(1554, 64, "CA-72", 57, 270)
    if flavor == "standalone":
        d.caption(201, 61, "TEMPO", 24, 110, "#171d1d")
        for c in groups["standalone"]:
            draw_control(d, c, glyphs, active, hit)
    for c in groups["fascia"]:
        draw_control(d, c, glyphs, active, hit)
    for left, right, title in STAGES:
        d.rect(left, 137, right-left-4, 773, GRAPHITE, "#a5a196", 3)
        d.rect(left+9, 146, right-left-22, 35, "#4b504c")
        d.caption((left+right)/2 + (34 if title == "OSCILLATORS" else 0), 162, title, 30)
    for n, y in enumerate((264, 455, 646), 1):
        d.caption(79, y+20 if n < 3 else y-90, f"OSC {n}", 25, 97)
    for cut in (360, 550):
        d.path(f"M42,{cut} H695", "#555b55", 1.8)
    for y, label in zip((221, 349, 477, 605, 733), ("OSC 1", "OSC 2", "OSC 3", "NOISE", "PREAMP")):
        d.caption(1138, y-42 if y != 221 else y-12, label, 20, 117)
    d.caption(1554, 665, "FILTER CONTOUR", 23, 290)
    d.caption(2171, 665, "LOUDNESS CONTOUR", 23, 300)
    d.caption(2245, 533, "VCA", 20, 110)
    d.caption(2582, 889, "RETURN TO PREAMP", 21, 258, color="#e0bb8e")
    route(d, active)
    for c in groups["upper"]:
        draw_control(d, c, glyphs, active and c["id"] != "phones", hit)
    for c in groups["rail"]:
        if flavor == "host" and c["id"] == "rail.fx":
            continue
        if flavor == "host" and "variants" in c:
            h = c["variants"]["host"]
            c = dict(c, hit=h, pos=[(h[0]+h[2])/2, (h[1]+h[3])/2])
        draw_control(d, c, glyphs, active, hit)
        if active and c["id"] == f"rail.{page}":
            x, y = c["pos"]
            d.rect(x-32, y+20, 64, 4, AMBER, rx=2)
    if compact:
        draw_control(d, groups["compact"][0], glyphs, active, hit)
        return
    d.rect(15, 1041, W-30, FULL-1041, "#292f30", "#a8a498", 2)
    if page not in ("macro",):
        d.rect(34, 1052, 334, 693, "#333939", "#666a61", 3)
        for c in groups["wheels"]:
            draw_control(d, c, glyphs, active, hit)
    else:
        d.rect(34, 1052, 334, 693, "#333939", "#666a61", 3)
        for c in groups["global"]:
            draw_control(d, c, glyphs, active, hit)
    if page == "keys":
        entries = draw_keys(d, groups[page], active)
    else:
        entries = groups[page]
    for c in entries:
        draw_control(d, c, glyphs, active, hit)
    draw_control(d, groups["window"][0], glyphs, active, hit)


def study(d, surface, entries, glyphs):
    d.rect(0, 0, W, d.height, "#232a2b")
    d.rect(34, 35, 3040, 950, "#303638", "#9e9a8d", 3, 8)
    d.caption(1554, 104, surface.replace("_", " ").upper(), 45)
    d.caption(1554, 171, "REPRESENTATIVE STATES AND TARGETS", 23, 570, "#c4c0ad")
    for c in entries:
        # Contextual templates are diagrams for alternate overlays. Each item preserves its
        # draft rectangle width and height, translated into the study's own viewport.
        orig = c["hit"]
        b = [orig[0], orig[1]-860, orig[2], orig[3]-860]
        c = dict(c, hit=b, pos=[c["pos"][0], c["pos"][1]-860])
        # The preset drawer, MIDI map and FX lists use the existing source pixel font.
        if surface in ("preset_list", "midi_list", "fx_browser") and c["kind"] in ("row", "tab"):
            d.bounds(b, GLASS, "#5d6d60", 2, 4)
            dots(d, b, c["draw_label"], glyphs)
        else:
            draw_control(d, c, glyphs, active=True)


def audio_settings(d, entries):
    d.rect(0, 0, W, d.height, "#1c2223")
    d.bounds([360, 155, 2740, 1635], GRAPHITE, "#aaa69a", 4, 11)
    d.caption(1550, 232, "AUDIO & MIDI", 47)
    d.caption(660, 307, "AUDIO BACKEND · SYSTEM", 25, 540)
    values = {
        "output_device": "SYSTEM OUTPUT", "output_channels": "1 + 2",
        "external_input": "DISABLED", "input_channels": "INPUT IS DISABLED",
        "sample_rate": "48000 HZ", "buffer_size": "256 FRAMES", "midi_inputs": "AUTOMATIC",
        "midi_channel": "ALL", "tempo": "120 BPM",
    }
    for c in entries:
        item = c["id"].split(".")[-1]
        x, y = c["pos"]
        if item in values:
            d.bounds([395, c["hit"][1], 2705, c["hit"][3]-12], "#1a2123", "#555f59", 2, 4)
            d.caption(635, y-6, "BUFFER REQUEST" if item=="buffer_size" else c["draw_label"], 28, 410)
            d.caption(1300, y-6, values[item], 29, 690, "#e2cfaa")
            d.caption(2640, y-6, "›", 33, 45)
        elif item in ("refresh", "cancel", "apply_done"):
            d.bounds(c["hit"], "#2f3c35" if item=="refresh" else "#303637",
                     GREEN if item=="refresh" else "#7c857c", 4, 5)
            d.caption(x, y, "DONE" if item=="apply_done" else c["draw_label"], 31, 235)
    d.caption(1550, 1390, "TEMPO APPLIES IMMEDIATELY. DEVICE CHANGES MAY INTERRUPT SOUND.", 23, 1700)


def preset_browser(d, glyphs):
    d.rect(0, 0, W, d.height, "#161f20")
    d.bounds([34, 34, 3074, 1015], GRAPHITE, "#a8a497", 4, 6)
    for x, text in ((164,"CLOSE"), (493,"SAVE AS"), (819,"RENAME"), (1145,"TAGS"),
                    (1471,"RESTORE"), (1797,"REVERT"), (2123,"DELETE"), (2449,"INIT"), (2775,"MIDI LEARN")):
        d.rect(x-110, 79, 220, 59, "#383f3b", "#858c7d", 2, 4)
        d.caption(x, 109, text, 24, 196)
    sections = [
        ([78, 183, 3030, 260], [(238, "FIND"), (592, "PLATE")]),
        ([78, 288, 804, 843], [(383,"TAGS"), (383,"BASS"), (383,"KEYS"), (383,"LEAD"), (383,"PAD")]),
        ([839, 288, 3030, 843], [(1940,"ALL       FAVORITES       MINE       FACTORY"),
                                  (1140,"*   PLATE BASS"), (1140,"    FACTORY INIT"),
                                  (1140,"    GLASS KEYS"), (1140,"    SLOW SWELL")]),
        ([78, 870, 3030, 966], [(630,"PLATE BASS      BASS / MONO"), (2510,"CHECK FOR UPDATES")]),
    ]
    for bounds, lines in sections:
        d.bounds(bounds, GLASS, "#67796c", 3, 5)
        for index, (x, word) in enumerate(lines):
            y = bounds[1] + 38 + (85 if bounds[3] - bounds[1] > 100 else 0) * index
            width = max(320, len(word) * 32)
            dots(d, [x-width/2, y-24, x+width/2, y+24], word, glyphs)


def quality_study(d):
    d.rect(0, 0, W, d.height, GRAPHITE)
    d.caption(1554, 114, "QUALITY", 51)
    states = [
        ("LO", "HAMSTER WHEEL", "Existing source artwork rises."),
        ("HI", "EMPTY WELL", "Source shutter may close."),
        ("ULTRA", "AMBER COIL", "Existing coil rises and lights."),
    ]
    for index, (title, fixture, detail) in enumerate(states):
        x = 540 + 1014 * index
        d.circle(x, 385, 131, "#181d1f", "#abae9e", 4)
        d.circle(x, 385, 112, "#101718", "#4c544f", 3)
        if title == "LO":
            d.circle(x, 398, 57, "#29322b", "#867858", 4)
            for i in range(0, 360, 45):
                dx, dy = 57*sin(radians(i)), 57*cos(radians(i))
                d.path(f"M{x},{398} l{dx},{dy}", "#867858", 2)
            d.caption(x, 504, "SOURCE ART SLOT", 20, 195, "#b3a283")
        if title == "ULTRA":
            d.rect(x-28, 342, 56, 105, "#6b481f", AMBER, 3, 20)
            d.path(f"M{x-16},425 l24,-27 -12,-11 21,-27", AMBER, 7)
        d.caption(x, 626, title, 42)
        d.caption(x, 695, fixture, 29)
        d.caption(x, 747, detail, 23, 505, "#c4c0ad")


def parts(d, glyphs, groups, dormant=False):
    d.rect(0, 0, W, d.height, GRAPHITE)
    d.caption(1554, 80, "DORMANT SOURCE FIXTURE" if dormant else "PARTS AND STATES", 44)
    if dormant:
        c = next(c for c in groups["upper"] if c["id"] == "phones")
        c = dict(c, hit=[1519,370,1583,434], pos=[1551,402])
        draw_control(d, c, glyphs, active=True)
        d.caption(1554, 535, "PHONES PLACEHOLDER · NO PARAMETER OR HIT ACTION", 29, 1700)
        return
    names = [("KNOB", "knob"), ("SELECTOR", "selector"), ("ROCKER", "switch"),
             ("TOGGLE", "toggle"), ("PUSHKEY", "button"), ("TAB", "tab"),
             ("WHEEL", "wheel"), ("JACK", "jack"), ("LAMP", "lamp"),
             ("FASTENER", "fastener"), ("GRIP", "grip"), ("DISPLAY", "display")]
    for i, (title, kind) in enumerate(names):
        x, y = 249 + 519*(i % 6), 275 + 300*(i//6)
        w, h = {"wheel": (126, 277), "display": (265, 84), "tab": (150, 68),
                "button": (138, 63), "switch": (138, 63), "grip": (90,60)}.get(kind, (120,120))
        if kind == "wheel":
            y += 36
        c = dict(id=f"sample.{kind}", pos=[x,y], hit=[x-w/2,y-h/2,x+w/2,y+h/2],
                 kind=kind, surface="parts", draw_label="")
        draw_control(d, c, glyphs, active=True)
        d.caption(x, y+102 if kind != "wheel" else y+150, title, 23, 215)
    for idx, (name, depressed) in enumerate((("NATURAL · RELEASED", False), ("NATURAL · DEPRESSED", True),
                                             ("ACCIDENTAL · RELEASED", False), ("ACCIDENTAL · DEPRESSED", True))):
        x = 350 + idx*800
        dark = idx >= 2
        d.rect(x-67, 770, 134, 214, "#121818", "#677269", 2, 3)
        w, h = (55,130) if dark else (99,185)
        d.rect(x-w/2, 778, w, h-(14 if depressed else 0), "#232a2a" if dark else "#e0d9c9",
               "#858982", 3, 3)
        d.caption(x, 1021, name, 25, 470)


def check_geometry(groups, out):
    for surface, entries in groups.items():
        if surface in CONTEXT or surface in ("audio_route", "keys"):
            continue
        for c in entries:
            x, y, X, Y = c["hit"]
            h = COMPACT if surface == "compact" else FULL
            assert 0 <= x < X <= W and 0 <= y < Y <= h, c
            assert x <= c["pos"][0] <= X and y <= c["pos"][1] <= Y, c
        for a, b in combinations(entries, 2):
            targets_a = [a["hit"], *a.get("legend_hit", [])]
            targets_b = [b["hit"], *b.get("legend_hit", [])]
            assert not any(overlap(u, v) for u in targets_a for v in targets_b), (a["id"], b["id"])
    for flavor in ("host", "standalone"):
        rr = [c.get("variants", {}).get("host", c["hit"]) if flavor == "host" else c["hit"]
              for c in groups["rail"] if flavor != "host" or c["id"] != "rail.fx"]
        rr.append(groups["compact"][0]["hit"])
        assert not any(overlap(a, b) for a, b in combinations(rr, 2)), flavor
    # White bounding rectangles intentionally intersect adjacent accidentals. Check the
    # rendered stem/front domains against black-key rectangles and each other.
    keys = sorted((c for c in groups["keys"] if c["kind"].endswith("_key")),
                  key=lambda c: int(c["id"].split(".")[-1]))
    key_regions = []
    for i, c in enumerate(keys):
        x, y, X, Y = c["hit"]
        if c["kind"] == "black_key":
            key_regions.append(c["hit"])
            continue
        prev = keys[i-1] if i else {}
        nxt = keys[i+1] if i+1 < len(keys) else {}
        l = prev["hit"][2]+3 if prev.get("kind") == "black_key" else x
        r = nxt["hit"][0]-3 if nxt.get("kind") == "black_key" else X
        key_regions.extend(([l,y,r,1526.96], [x,1526.96,X,Y]))
    assert len(keys) == 44 and not any(overlap(a,b) for a,b in combinations(key_regions, 2))
    print("Placement: local base rectangles and host/standalone compact rail disjoint; 44 stem-aware keys disjoint.",
          file=out)


def check_captions(d, logfile):
    # Conservative Euclidean separation of boxes. At stock size the scale
    # multiplies both dimensions and therefore leaves the half-cap ratio intact.
    closest = []
    for (g, n, a), (h, m, b) in combinations(d.captions, 2):
        if g != h:
            continue
        dx = max(0, a[0]-b[2], b[0]-a[2])
        dy = max(0, a[1]-b[3], b[1]-a[3])
        cap = max(a[3]-a[1], b[3]-b[1])
        if cap:
            closest.append((hypot(dx, dy)/cap, n, m, hypot(dx,dy)*d.width/W, cap*d.width/W))
    if not closest:
        print(f"{d.name}: fewer than two neighboring static captions.", file=logfile)
        return True
    ratio, n, m, gap, cap = min(closest)
    print(f'{d.name}: closest {n!r} / {m!r}: {gap:.2f} px vs {cap/2:.2f} px half-cap ({ratio:.2f} cap).',
          file=logfile)
    for r, n, m, gap, cap in sorted(closest):
        if r < .5:
            print(f'  SHORT {n!r} / {m!r}: {gap:.2f} px vs {cap/2:.2f}px', file=logfile)
    return ratio >= .5


def main(inventory, font_source, out):
    out.mkdir(parents=True, exist_ok=True)
    draft, baseline, source, panel = manifest(inventory)
    write_manifest(out / "controls.toml", draft)
    groups = defaultdict(list)
    for c in draft["controls"]:
        groups[c["surface"]].append(c)
    glyphs = dot_rows(font_source)
    with (out / "source-replay.log").open("w") as log:
        print(f"Source declarations: {len(source)} host ids, {len(source)-len(draft['excluded'])} mapped, "
              f"{len(panel)} panel controls, 0 missing/extra/duplicate parameter ids, 0 unmapped panel ids. "
              f"Draft: {len(draft['controls'])} elements, {len(baseline)} shared IDs retained. "
              "Runtime Params::param_map not executed.", file=log)
        print("Host IDs:", " ".join(sorted(source)), file=log)
        print("Panel IDs:", " ".join(sorted(panel)), file=log)
        for surface, entries in sorted(groups.items()):
            print(surface, len(entries), " ".join(sorted(c["id"] for c in entries)), file=log)
        refresh = next(c for c in groups["standalone_settings"] if c["id"].endswith(".refresh"))
        print(f'Refresh: absent in snapshot; pointer {refresh["hit"]}; independently focused at ROWS '
              '(nine device/tempo rows), Enter calls app.refresh, errors stay local.', file=log)
        check_geometry(groups, log)
    checks = []
    with (out / "caption-replay.log").open("w") as log:
        for flavor in ("host", "standalone"):
            for compact, width in ((False,1380), (True,1380), (False,860), (True,860), (False,3840)):
                label = "compact" if compact else "default"
                d = Drawing(f"{flavor}-{label}-{width}", COMPACT if compact else FULL, width)
                draw_upper(d, groups, glyphs, flavor, compact)
                d.save(out)
                checks.append(check_captions(d, log))
        for surface in ("global", "keys", "lfo", "macro", "exp", "arp", "fx"):
            d = Drawing(f"page-{surface}-active", FULL, 1380)
            draw_upper(d, groups, glyphs, "standalone", page=surface, active=True)
            d.save(out)
            checks.append(check_captions(d, log))
        for surface in sorted(CONTEXT | {"fx_pins", "osc_mod_overlay"}):
            d = Drawing(f"study-{surface}", FULL if surface == "standalone_settings" else COMPACT, 1380)
            if surface == "standalone_settings":
                audio_settings(d, groups[surface])
            elif surface == "osc_mod_overlay":
                draw_upper(d, groups, glyphs, "host", compact=True)
                for c in groups[surface]:
                    draw_control(d, c, glyphs, active=True)
            else:
                study(d, surface, groups[surface], glyphs)
            d.save(out)
            checks.append(check_captions(d, log))
        d = Drawing("study-preset-browser-open", COMPACT, 1380)
        preset_browser(d, glyphs)
        d.save(out)
        checks.append(check_captions(d, log))
        d = Drawing("study-quality", COMPACT, 1380)
        quality_study(d)
        d.save(out)
        checks.append(check_captions(d, log))
        for dormant in (False, True):
            d = Drawing("study-phones" if dormant else "study-parts", FULL, 1380)
            parts(d, glyphs, groups, dormant)
            d.save(out)
        d = Drawing("host-compact-placement", COMPACT, 1380)
        draw_upper(d, groups, glyphs, "host", compact=True, hit=True)
        d.save(out)
    if not all(checks):
        sys.exit("Caption clearance failed. See caption-replay.log.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
