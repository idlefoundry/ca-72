#!/usr/bin/env python3
"""Write CPU-light SVG and placement proofs. Run from the CA-72 repository root."""

import argparse
import csv
import hashlib
import itertools
import json
import math
import re
import tomllib
from collections import Counter
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from PIL import ImageFont


W, UPPER, RAIL_BOTTOM, FULL = 3108, 925, 1041, 1775
PANEL = Path("crates/ca72-panel")
PLUGIN = Path("crates/ca72-plugin")
DRAWINGS = Path("design/drawings")
METAL, INK = "#c5c6c1", "#1d252a"
TRIM, BAY, GLASS = "#272d31", "#d0d0c7", "#101e2d"
BLUE, TICKS, AMBER = "#79c9f3", "#b9d9e6", "#ffb020"
FONT = Path("third_party/urw-gothic/URWGothic-Demi.otf")

# Short captions use the stock stage context. The authoritative names stay in the TSV.
CAPTIONS = {
    "osc_mod": "OSC MOD", "mod_mix": "MOD MIX",
    "osc1_range": "RANGE", "osc2_range": "RANGE", "osc3_range": "RANGE",
    "osc2_frequency": "FREQUENCY", "osc3_frequency": "FREQUENCY",
    "osc1_waveform": "WAVEFORM", "osc2_waveform": "WAVEFORM", "osc3_waveform": "WAVEFORM",
    "osc3_control": "OSC 3 CTRL",
    "osc1_volume": "OSC 1 LEVEL", "osc2_volume": "OSC 2 LEVEL", "osc3_volume": "OSC 3 LEVEL",
    "osc1_on": "OSC 1", "osc2_on": "OSC 2", "osc3_on": "OSC 3",
    "ext_volume": "EXT LEVEL", "ext_on": "EXT IN",
    "noise_volume": "NOISE LEVEL", "noise_on": "NOISE",
    "noise_type": "NOISE TYPE", "filter_mode": "MODE", "filter_poles": "POLES",
    "filter_mod": "FILTER MOD", "keyboard_control_1": "KEY TRACK 1",
    "keyboard_control_2": "KEY TRACK 2", "cutoff": "CUTOFF", "contour_amount": "CONTOUR AMT",
    "filter_attack": "ATTACK", "filter_decay": "DECAY", "filter_sustain": "SUSTAIN",
    "loudness_attack": "ATTACK", "loudness_decay": "DECAY", "loudness_sustain": "SUSTAIN",
    "quality": "QUALITY", "volume": "VOLUME", "main_output": "MAIN OUT", "a440": "A–440", "feedback": "FEEDBACK",
}


def read(path):
    return Path(path).read_text()


def number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def corners(x, y, width, height):
    return [x - width / 2, y - height / 2, x + width / 2, y + height / 2]


def at(rect):
    x0, y0, x1, y1 = rect
    return [(x0 + x1) / 2, (y0 + y1) / 2]


def size_of(box):
    return box[2] - box[0], box[3] - box[1]


@lru_cache
def font(size):
    return ImageFont.truetype(str(FONT), size * 8)


class Drawing:
    def __init__(self):
        self.parts = []
        self.captions = []

    def rect(self, box, fill, radius=0, stroke="none", width=1):
        x, y, _, _ = box
        w, h = size_of(box)
        self.parts.append(
            f'<rect x="{number(x)}" y="{number(y)}" width="{number(w)}" height="{number(h)}"'
            f' rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )

    def circle(self, x, y, radius, fill, stroke="none", width=1):
        self.parts.append(
            f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(radius)}"'
            f' fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )

    def path(self, path, fill, stroke="none", width=1):
        self.parts.append(f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def caption(self, word, x, y, size=27, fill=INK, track=True, squeeze=1):
        # Measure the visible letter box at eight times drawing size with the bundled Demi.
        left, top, right, bottom = (v / 8 for v in font(size).getbbox(word, anchor="ls"))
        text_x = -(left + right) / 2
        baseline = -(top + bottom) / 2
        self.parts.append(
            f'<text transform="translate({number(x)} {number(y)}) scale({squeeze} 1)"'
            f' x="{number(text_x)}" y="{number(baseline)}" font-family="URW Gothic, sans-serif"'
            f' font-weight="bold" font-size="{size}" fill="{fill}">{escape(word)}</text>'
        )
        if track:
            box = corners(x, y, (right - left) * squeeze, bottom - top)
            cap_height = -font(size).getbbox("H", anchor="ls")[1] / 8
            self.captions.append((word, box, cap_height))

    def section(self, name, body):
        self.parts.append(f'<g id="{name}"><title>{escape(name)}</title>')
        body()
        self.parts.append("</g>")

    def frame(self, top, bottom):
        self.rect([0, top, W, bottom], METAL)
        self.rect([0, top, 15, bottom], TRIM)
        self.rect([W - 15, top, W, bottom], TRIM)

    def button(self, box, label, size=25):
        self.rect(box, "#495258", 6, TRIM, 3)
        w, h = size_of(box)
        left, top, right, bottom = font(size).getbbox(label, anchor="ls")
        squeeze = min(.92, (w - 10) * 8 / (right - left))
        assert (bottom - top) / 8 < h - 5, (label, box)
        assert squeeze >= .7, (label, box)
        self.caption(label, *at(box), size, "#f2ede0", squeeze=round(squeeze, 4))

    def glass(self, box):
        self.rect(box, GLASS, 6, "#59656c", 4)

    def knob(self, x, y, radius):
        self.circle(x, y, radius, "#80898b", "#414c51", 3)
        for angle in range(0, 360, 15):
            a = math.radians(angle)
            self.circle(x + (radius - 5) * math.cos(a), y + (radius - 5) * math.sin(a), 2.4, "#555f63")
        self.circle(x, y, radius * .71, "#b6babe", "#69747b", 2)

    def document(self, title, top, bottom, width=1380):
        height = round((bottom - top) * width / W)
        body = "\n".join(self.parts)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"'
            f' viewBox="0 {top} {W} {bottom - top}">\n<title>{escape(title)}</title>\n{body}\n</svg>\n'
        )
        ElementTree.fromstring(svg)
        return svg

    def verify_captions(self):
        smallest = math.inf
        for (name, a, cap_a), (other, b, cap_b) in itertools.combinations(self.captions, 2):
            dx = max(a[0] - b[2], b[0] - a[2], 0)
            dy = max(a[1] - b[3], b[1] - a[3], 0)
            gap = math.hypot(dx, dy)
            needed = max(cap_a, cap_b) / 2
            if gap + 1e-6 < needed:
                raise ValueError(f"Caption gap {name!r}/{other!r} at {at(a)}/{at(b)}: {gap:.2f} < {needed:.2f}")
            smallest = min(smallest, gap - needed)
        return smallest


def upper_placement(layout, inventory):
    upper = {}
    for control in layout["control"]:
        name = control["param"]
        kind = inventory[name]["kind"]
        x, y = control["at"]
        y += 130
        if name == "noise_type" or "size" in control:
            w, h = control["size"]
            hit = corners(x, y, w + 8, h + 8)
        elif kind == "knob":
            diameter = 146 if control.get("big", False) else 124
            hit = corners(x, y, diameter, diameter)
        elif kind == "selector":
            hit = corners(x, y, 120, 120)
        else:
            assert kind == "button", name
            hit = [x - 36, y - 18, x + 69, y + 18]
        upper[name] = ([x, y], hit)
    for name, field, dimensions in (
        ("power", "power", (52, 128)), ("power_lamp", "lamp", (80, 80)),
        ("overload", "overload", (60, 60)), ("quality_indicator", "ultra", (107.2, 107.2)),
        ("phones", "phones", (68, 68)),
    ):
        x, y, *_ = layout["fixtures"][field]
        upper[name] = ([x, y + 130], corners(x, y + 130, *dimensions))
    assert set(upper) == {name for name, row in inventory.items() if row["surface"] == "upper"}
    return upper


def rail_placement(name, source):
    section = source.split(f"const {name}:")[1].split("];", 1)[0]
    rows = re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", section)
    aliases = {"Mpe": "exp", "Keyboard": "keys"}
    keys = {}
    for x, w, target in rows:
        x, w = float(x), float(w)
        keys["rail." + aliases.get(target, target.lower())] = (
            [x, 980], corners(x, 980, w + 8, 74)
        )
    name_w = 1682 if name == "KEYS" else 1582
    keys["rail.name"] = ([262 + name_w / 2, 980], corners(262 + name_w / 2, 980, name_w, 74))
    assert len(keys) == (13 if name == "KEYS" else 14)
    return keys


def standalone_placement(layout):
    px, py = layout["fixtures"]["plate"]
    wx, wy = W - px - 261, 130 + py
    cy = wy + 41
    tempo_x = wx + 261 / 2
    return {
        "standalone.tempo": ([tempo_x, cy], corners(tempo_x, cy, 261, 82)),
        **{
            f"standalone.{name}": ([wx + 318 + i * 100, cy], corners(wx + 318 + i * 100, cy, 94, 74))
            for i, name in enumerate(("typing", "midi", "panic"))
        },
    }


def arp_placement(source):
    units = re.search(r"pub const UNITS: \[f64; 4\] = \[([^\]]+)\]", source)[1]
    controls = {}
    for x, name in zip(map(float, units.split(",")), ("rate", "octaves", "gate", "swing"), strict=True):
        controls[f"arp_{name}"] = ([x - 84, 1183], corners(x - 84, 1183, 124, 124))
        controls[f"arp_{name}.readout"] = ([x + 106, 1183], corners(x + 106, 1183, 156, 84))
    for middle, names in ((555, ("on", "hold")), (1114, ("up", "down", "up_down", "random", "order"))):
        for i, name in enumerate(names):
            x = middle + (i - (len(names) - 1) / 2) * 146
            controls[f"arp.{name}"] = ([x, 1183], corners(x, 1183, 140, 68))
    return controls


def keyboard_placement():
    white_pitch = (3038 - 414) / 26
    height = (1728 - 1122) * .66
    root = 41
    rects = {}
    whites = 0
    for note in range(root, root + 44):
        key = note % 12
        x = 414 + whites * white_pitch
        if key in {1, 3, 6, 8, 10}:
            x += {1: -.12, 3: .12, 6: -.15, 10: .15}.get(key, 0) * white_pitch - 1
            rects[note] = (True, [x - white_pitch / 4, 1122, x + white_pitch / 4, 1122 + height])
        else:
            rects[note] = (False, [x, 1122, x + white_pitch - 2, 1728])
            whites += 1
    return rects


def draw_keys(drawing, keys, root=41):
    drawing.rect([370, RAIL_BOTTOM, W - 15, 1769], BAY)
    drawing.glass([1069, 1057.5, 1417, 1090.5])
    drawing.caption("OCTAVE", 930, 1074, 28)
    for x, sign in ((1027.5, "−"), (1458.5, "+")):
        drawing.button(corners(x, 1074, 54, 38), sign, 32)
    drawing.rect([402, 1110, 3050, 1740], TRIM, 4)
    for note, (dark, box) in keys.items():
        if dark:
            continue
        x0, y, x1, y1 = box
        left = keys.get(note - 1)
        right = keys.get(note + 1)
        a = left[1][2] + 3 if left and left[0] else x0
        b = right[1][0] - 3 if right and right[0] else x1
        notch = 1122 + (1728 - 1122) * .66 + 5
        drawing.section(f"key.{note - root + 1}", lambda: drawing.path(
            f"M{a} {y} H{b} V{notch} H{x1} V{y1} H{x0} V{notch} H{a} Z", "#ede8d7"
        ))
    for note, (dark, box) in keys.items():
        if dark:
            drawing.section(f"key.{note - root + 1}", lambda: drawing.rect(box, "#343b40", 3))


def draw_dial(drawing, standalone=False):
    drawing.frame(0, 130)
    drawing.rect([15, 0, W - 15, 130], "#9ea6a6")
    drawing.caption("CA-72", 140, 65, 45)
    # The window begins after the standalone's TEMPO and three keys.
    drawing.path("M882 15 H3033 L3050 32 V98 L3033 115 H882 L865 98 V32 Z", GLASS, TRIM, 5)
    stages = [(948, "SOURCES"), (1370, "MIXER"), (1920, "FILTER"), (2280, "AMPLIFIER"), (2630, "OUTPUT")]
    if standalone:
        stages[-1] = (2500, "SYNTH OUT")
        stages.append((2700, "FX"))
    drawing.path("M918 84 H2730 l-17 -8 m17 8 l-17 8", "none", "#698692", 2)
    drawing.parts.append(
        '<path d="M2280 99 V105 H1370 l11 -4 m-11 4 l11 4" fill="none"'
        ' stroke="#637680" stroke-width="1.7" stroke-dasharray="6 5"/>'
    )
    for x, label in stages:
        drawing.caption(label, x, 51, 32, TICKS)
        drawing.path(f"M{x} 72 V96", "none", TICKS, 3)
    for x in range(980, 2710, 29):
        if all(abs(x - stage) > 9 for stage, _ in stages):
            drawing.path(f"M{x} 85 v6", "none", "#57717e", 2)
    for y, channel in ((48, "L"), (82, "R")):
        drawing.caption(channel, 2766, y, 25, TICKS)
        drawing.rect([2790, y - 6, 3026, y + 6], "#263c49")
        for x in range(2794, 3027, 29):
            drawing.path(f"M{x} {y - 6} v12", "none", "#67808d", 2)


def draw_upper(drawing, upper, inventory, standalone=False):
    drawing.frame(130, UPPER)
    draw_dial(drawing, standalone)
    for x0, y0, x1, y1 in (
        (442, 147, 442, 331), (442, 437, 442, 888), (1124, 147, 1124, 888),
        (1843, 147, 1843, 888), (1974, 581, 2567, 581), (2579, 147, 2579, 888),
        (2958, 147, 2958, 888),
    ):
        drawing.path(f"M{x0} {y0} L{x1} {y1}", "none", "#717c7e", 2)
    for name, x in (("CONTROLLERS", 230), ("OSCILLATORS", 792), ("MIXER", 1485),
                    ("FILTER / AMPLIFIER", 2195), ("OUTPUT", 2759)):
        drawing.caption(name, x, 891, 36)
    drawing.caption("FILTER CONTOUR", 2281, 543, 28)
    drawing.caption("LOUDNESS CONTOUR", 2281, 815, 28)

    for name, ((x, y), hit) in upper.items():
        if name == "phones":
            continue
        kind = inventory[name]["kind"]
        label = CAPTIONS.get(name, inventory[name]["label"].upper())
        w, h = size_of(hit)

        def body():
            if kind in {"knob", "selector"}:
                drawing.knob(x, y, w / 2 - 8)
                drawing.caption(label, x, y - h / 2 - 26, 26, squeeze=.9)
            elif kind == "lamp":
                if name == "quality_indicator":
                    drawing.circle(x, y, 53.6, "#555f63", TRIM, 3)
                    drawing.circle(x, y, 50, "#272d31", "#161d22", 2)
                else:
                    drawing.circle(x, y, 23, "#493b30", "#333b3e", 5)
                    if name == "overload":
                        drawing.caption(label, x, y - 47, 24)
            elif kind == "button":
                drawing.rect(corners(x, y, 60, 24), "#495258", 6, TRIM, 3)
                word = "MOD" if name.endswith("_shape_mod") else "TIMED"
                drawing.caption(word, x + 64, y, 22, squeeze=.87)
            elif name in {"quality", "noise_type", "osc3_control", "power"}:
                drawing.rect(corners(x, y, w - 8, h - 8), "#454f53", 5)
                drawing.rect(corners(x, y, (w - 8) * .6, (h - 8) * .5), "#9da6aa", 5)
                drawing.caption(label, x, y - h / 2 - 22, 23, squeeze=.85)
            else:
                drawing.button(corners(x, y, w - 8, h - 8), label, 23)

        drawing.section(name, body)


def draw_rail(drawing, positions, inventory, compact=False):
    drawing.frame(UPPER, RAIL_BOTTOM)
    drawing.rect([15, UPPER, W - 15, RAIL_BOTTOM], "#acb2af")
    for name, (centre, hit) in positions.items():
        if name == "rail.name":
            drawing.glass(corners(*centre, size_of(hit)[0], 50))
            continue
        label = {"rail.star": "☆", "rail.prev": "◀", "rail.next": "▶", "rail.settings": "≡"}.get(
            name, inventory[name]["label"]
        )
        drawing.section(name, lambda: drawing.button(corners(*centre, size_of(hit)[0] - 8, 62), label, 23))
    if compact:
        grip(drawing, W, RAIL_BOTTOM)


def grip(drawing, x, y):
    for shift in (0, 9, 18):
        drawing.path(f"M{x - 36 + shift} {y - 4} l16 -16", "none", "#e0dfd2", 2)


def draw_snapshot_page(drawing, inventory, pages, omit=()):
    for name, row in inventory.items():
        if row["surface"] not in pages or name in omit:
            continue
        x, y = row["pos"]
        box = row["hit"]
        kind = row["kind"]
        w, h = size_of(box)
        label = row["label"].upper()
        if name == "global.voice_field":
            label = ""
        elif label.startswith("LFO ") and not label.endswith("SCOPE"):
            label = label[6:]
        if label == "MODULATION":
            label = "MOD"
        if name.endswith("_polarity"):
            label = "POLARITY"
        if name.endswith("_mode"):
            label = "MODE"

        def body():
            if kind in {"knob", "selector"}:
                drawing.knob(x, y, min(w, h) / 2 - 8)
                drawing.caption(label, x, y - h / 2 - 22, 25, squeeze=.88)
            elif kind in {"display", "field", "scope"}:
                drawing.glass(box)
            elif kind == "lamp":
                drawing.circle(x, y, min(w, h) / 2, "#513e32")
            elif kind == "jack":
                drawing.circle(x, y, min(w, h) / 2, "#737e81", TRIM, 2)
                drawing.circle(x, y, min(w, h) / 4, "#171e24")
            elif kind == "wheel":
                drawing.rect(box, TRIM, 12)
                drawing.rect(corners(x, y, w * .8, h * .7), "#50595c", 12)
                drawing.caption(label, x, y - h / 2 - 20, 23)
            elif kind == "toggle":
                drawing.rect(box, TRIM, 6)
                drawing.rect(corners(x, y, w * .45, h * .45), "#9da6aa", 4)
                if name == "note_priority":
                    drawing.caption("PRIORITY", 117, y, 23)
                else:
                    drawing.caption(label, x, y - h / 2 - 16, 21)
            elif kind == "switch" and row["surface"] == "wheels":
                drawing.rect(box, "#495258", 6)
                drawing.caption(label, 117, y, 23)
            elif kind in {"tab", "switch", "button"}:
                drawing.button(box, label, 23)
            else:
                drawing.glass(box)
        drawing.section(name, body)


def glyphs(path):
    start = read(path).split("const ASCII: [[u8; 7]; 95] = [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[\da-fA-F]+,?\s*){7})\]", start)
    assert len(rows) == 95, "Plugin-kit dot matrix source changed"
    return {chr(32 + index): [int(v, 16) for v in row.split(",")] for index, row in enumerate(rows)}


def dot_text(drawing, text, x, y, pitch, alphabet):
    for index, char in enumerate(text):
        for row, mask in enumerate(alphabet[char]):
            for col in range(5):
                if mask & (16 >> col):
                    drawing.circle(x + (index * 6 + col) * pitch, y + row * pitch, .35 * pitch, AMBER)


def seven_segments(drawing, word, box, segment_source):
    mapping = dict(re.findall(r"\('(.)', \"([a-g]*)\"\)", segment_source.split("const SEGS:", 1)[1].split("];", 1)[0]))
    x, y, _, _ = box
    w, h = size_of(box)
    pitch = 44
    cw, ch, t = pitch * .68, 84 * .64, pitch * .19
    hx = t / 2 + 1.3
    y1, y2, y3, y4 = t / 2 + 1.2, ch / 2 - 1.2, ch / 2 + 1.2, ch - t / 2 - 1.2
    for i, char in enumerate(word.rjust(3)):
        cx = x + w - 12 - pitch * 3 + (pitch - cw) / 2 + i * pitch
        cy = y + (h - ch) / 2
        drawing.parts.append(f'<g transform="translate({cx} {cy}) skewX(-7)">')
        for k, a, b, rw, rh in (
            ("a", hx, 0, cw - 2 * hx, t), ("g", hx, ch / 2 - t / 2, cw - 2 * hx, t),
            ("d", hx, ch - t, cw - 2 * hx, t), ("f", 0, y1, t, y2 - y1),
            ("b", cw - t, y1, t, y2 - y1), ("e", 0, y3, t, y4 - y3),
            ("c", cw - t, y3, t, y4 - y3),
        ):
            drawing.rect([a, b, a + rw, b + rh], AMBER if k in mapping[char] else "#28251e", t / 2)
        drawing.parts.append("</g>")


def preset_drawer(drawing, alphabet):
    drawing.frame(RAIL_BOTTOM, FULL)
    for x, label in ((406.5, "FIND"), (1552, "PRESETS"), (2693, "PRESET")):
        drawing.caption(label, x, RAIL_BOTTOM + 31, 27)
    for x, y, w, h in ((63, 51, 687, 47), (63, 110, 687, 597),
                       (814, 51, 1476, 656), (2354, 244, 678, 463)):
        drawing.glass([x, y + RAIL_BOTTOM, x + w, y + RAIL_BOTTOM + h])
    for y, words in ((99, ("RENAME", "TAGS", "DELETE", "REVERT")),
                     (197, ("SAVE AS", "RESTORE", "MIDI LEARN", "CLOSE"))):
        for x, word in zip((2422, 2603, 2784, 2965), words, strict=True):
            drawing.button(corners(x, y + RAIL_BOTTOM, 164, 61), word, 26)
    # Example session state, kept in an overlay drawing away from static metal.
    drawing.section("example-drawer-state", lambda: (
        dot_text(drawing, "PAD", 75, 1100, 4.5, alphabet),
        dot_text(drawing, "ALL     FACTORY     MINE     FAVORITES", 824, 1098, 4, alphabet),
        dot_text(drawing, "SOFT PAD", 912, 1138, 4, alphabet),
        dot_text(drawing, "PAD", 77, 1160, 4, alphabet),
        dot_text(drawing, "SOFT PAD", 2368, 1294, 4, alphabet),
    ))


def fx_browser(drawing, inventory, alphabet):
    drawing.frame(RAIL_BOTTOM, FULL)
    drawing.rect([372, 1041, 3080, 1211], BAY)
    draw_snapshot_page(drawing, inventory, {"fx"})
    # Slot 1: list_rect clamps at LEFT + 8.
    drawing.rect([380, 1211, 1860, 1751], "#9ea6a6", 5, TRIM, 4)
    drawing.glass([400, 1231, 1840, 1731])
    drawing.section("example-fx-list-state", lambda: (
        dot_text(drawing, "FIND", 410, 1270, 4, alphabet),
        dot_text(drawing, "NAME", 410 + 34 * 24, 1270, 4, alphabet),
        dot_text(drawing, "MAKER", 410 + 40 * 24, 1270, 4, alphabet),
        dot_text(drawing, "TYPE", 410 + 47 * 24, 1270, 4, alphabet),
        dot_text(drawing, "RECENT", 410 + 53 * 24, 1270, 4, alphabet),
        dot_text(drawing, "ROOM DELAY", 458, 1310, 4, alphabet),
    ))


def audio_settings(drawing):
    drawing.rect([0, 0, W, FULL], "#20272b")
    drawing.rect([360, 155, 2740, 1635], "#263139", 20, "#75878d", 4)
    drawing.caption("AUDIO & MIDI", 615, 235, 52, TICKS)
    for i, label in enumerate(("OUTPUT DEVICE", "OUTPUT CHANNELS", "EXTERNAL INPUT", "INPUT CHANNELS",
                               "SAMPLE RATE", "BUFFER REQUEST", "MIDI INPUTS", "MIDI CHANNEL", "TEMPO")):
        y = 390 + 90 * i
        drawing.rect([395, y, 2705, y + 78], "#18252d", 8)
        drawing.caption(label, 645, y + 39, 34, "#e3e5dc")
        drawing.path(f"M2628 {y + 31} h24 l-12 16 z", AMBER)
    for left, right, word in ((405, 690, "REFRESH"), (2030, 2335, "CANCEL"), (2375, 2690, "APPLY")):
        drawing.button([left, 1510, right, 1585], word, 28)


def parts_study(drawing):
    drawing.frame(0, 290)
    for x, name in ((205, "FLUTED POT"), (525, "SELECTOR"), (840, "ROCKER"), (1155, "TOGGLE"),
                    (1465, "RELEASED KEY"), (1790, "DEPRESSED KEY"), (2110, "LAMP / SHUTTER"),
                    (2430, "WHEEL"), (2780, "JACK / PHONES")):
        drawing.caption(name, x, 240, 28)
    drawing.knob(205, 126, 65)
    drawing.knob(525, 126, 54)
    drawing.rect(corners(840, 126, 112, 50), "#404c51", 6)
    drawing.path("M784 134 L896 117 V151 H784 Z", "#7a8384")
    drawing.rect(corners(1155, 126, 50, 82), "#455457", 6)
    drawing.rect(corners(1155, 126, 20, 36), "#aab0b0", 6)
    for x, projected_front, y0 in ((1465, 202, 61), (1790, 195, 61)):
        drawing.rect([x - 48, y0 - 5, x + 48, 210], TRIM, 3)
        drawing.path(f"M{x - 29} {y0} h58 l8 {projected_front - y0} h-74 Z", "#ebe5d0", "#7b7f7c", 2)
        drawing.path(f"M{x - 37} {projected_front} h74", "none", "#616761", 3)
    drawing.circle(2080, 126, 24, "#493b30", TRIM, 5)
    drawing.glass([2119, 94, 2205, 158])
    drawing.rect(corners(2430, 126, 82, 115), TRIM, 12)
    drawing.rect(corners(2430, 126, 65, 92), "#506068", 12)
    for x in (2739, 2826):
        drawing.circle(x, 126, 30, "#899395", TRIM, 3)
        drawing.circle(x, 126, 17, "#181e22")
    drawing.circle(2826, 126, 17, "#2b3133")
    drawing.caption("DORMANT", 2826, 177, 20)


def declared_params():
    def struct(source, name):
        return source.split(f"pub struct {name} {{", 1)[1].split("\n}", 1)[0]

    root = struct(read(PLUGIN / "src/params.rs"), "Ca72Params")
    lfo = read(PLUGIN / "src/lfo.rs")
    ids = re.compile(r'#\[id = "([^"]+)"\]')
    out = set(ids.findall(root))
    for prefix, kind in re.findall(
        r'#\[nested\(id_prefix = "([^"]+)"[^\n]+\n\s*pub \w+: crate::lfo::(\w+)', root
    ):
        out.update(f"{prefix}_{name}" for name in ids.findall(struct(lfo, kind)))
    return out


def write_inventory(inventory, placements, plugin, excluded):
    counts = Counter()
    with Path("design/placements.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "surface", "kind", "snapshot_element", "source_label", "parameter_ids", "states",
                         "snapshot_centre", "snapshot_bounds", "source_or_proposed_centre",
                         "source_or_proposed_bounds", "basis"))
        for name, row in inventory.items():
            bound = placements.get(name)
            if bound:
                basis, centre, hit = bound
                if name == "phones":
                    basis += " / dormant study only"
                counts[basis] += 1
            else:
                basis, centre, hit = "snapshot planning only", [], []
                counts[basis] += 1
            writer.writerow((name, row["surface"], row["kind"], row["element"], row["label"],
                             ",".join(row["param"]), json.dumps(row["states"], ensure_ascii=False),
                             row["pos"], row["hit"], [round(v, 3) for v in centre],
                             [round(v, 3) for v in hit], basis))
        for name, (centre, hit) in plugin.items():
            row = inventory[name]
            writer.writerow((name, "plugin_rail", row["kind"], row["element"], row["label"], "", "see rail entry",
                             "", "", centre, hit, "strip.rs KEYS/NAME (plugin variant)"))
        writer.writerow(("standalone_settings.refresh", "standalone_settings", "button", "", "REFRESH",
                         "", "released / pressed", "", "", [547.5, 1547.5],
                         [405, 1510, 690, 1585], "standalone_settings.rs Dialog::press"))
        for name, kind, centre, box, states in (
            ("dial.trace", "indicator", [1824, 84], [918, 77, 2730, 91], "unlit / moving"),
            ("dial.meter_l", "meter", [2908, 48], [2790, 42, 3026, 54], "unavailable / idle / driven"),
            ("dial.meter_r", "meter", [2908, 82], [2790, 76, 3026, 88], "unavailable / idle / driven"),
        ):
            writer.writerow((name, "dial", kind, "", name, "", states, "", "", centre, box, "theme proposal"))
    expected = declared_params()
    mapped = {p for row in inventory.values() for p in row["param"]}
    assert set(excluded) <= expected
    assert not mapped & excluded.keys()
    assert expected == mapped | excluded.keys(), (
        sorted(expected - mapped - excluded.keys()), sorted(mapped - expected)
    )
    print(f"Static parameter declaration cross-check: {len(expected)} declarations, {len(mapped)} mapped,"
          f" {len(excluded)} snapshot exclusions, zero unmatched IDs")
    (Path("design") / "planning-exclusions.json").write_text(json.dumps(excluded, indent=2) + "\n")
    for basis, n in sorted(counts.items()):
        print(f"{basis}: {n}")
    for surface, n in sorted(Counter(row["surface"] for row in inventory.values()).items()):
        print(f"Snapshot {surface}: {n}")


def assert_disjoint(label, items, low, high):
    for name, (centre, a) in items.items():
        assert low <= a[1] <= centre[1] <= a[3] <= high and 0 <= a[0] <= centre[0] <= a[2] <= W, name
    for (name, (_, a)), (other, (_, b)) in itertools.combinations(items.items(), 2):
        assert not (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]), (name, other)
    print(f"{label}: {len(items)} rectangles in bounds and pairwise disjoint")


def verify_files():
    """Check the serialized drawing files independently of their creation order."""
    def svg(name):
        return ElementTree.parse(DRAWINGS / f"{name}.svg").getroot()

    stock, small, compact = (svg(name) for name in ("default", "minimum-width", "compact"))
    assert stock.attrib["viewBox"] == small.attrib["viewBox"] == "0 0 3108 1775"
    assert [ElementTree.tostring(child) for child in stock][1:] == [
        ElementTree.tostring(child) for child in small
    ][1:]
    assert compact.attrib["viewBox"] == "0 0 3108 1041"

    files = sorted(DRAWINGS.glob("*.svg"))
    for path in files:
        root = ElementTree.parse(path).getroot()
        names = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
        assert len(names) == len(set(names)), path
        assert "phones" not in names, path
        example_states = [name for name in names if name.startswith("example-")]
        examples = {"arp-overlay", "dial-study", "presets-overlay", "fx-browser-overlay", "routing-overlay"}
        assert bool(example_states) == (path.stem in examples), path

    for name, expected in (("keys", 44), ("default", 12), ("standalone-rail", 13)):
        root = svg(name)
        prefix = "key." if name == "keys" else "rail."
        actual = sum(node.get("id", "").startswith(prefix) for node in root.iter())
        # The display window is part of the rail and has no control group in the SVG.
        assert actual == expected, (name, actual)

    materials = tomllib.loads(read("design/materials.toml"))
    assert materials["rig"]["silkscreen_texture_width"] >= 3840 * 1.4
    assert materials["face"]["metallic"] == 1 and materials["face"]["coat"] == 0
    Path("design/drawing-checks.txt").write_text(
        f"{len(files)} well-formed SVGs, unique group IDs within each drawing.\n"
        "Default and minimum widths share identical drawing elements and full drawing bounds.\n"
        "Compact view ends at the stock drawer top, y=1041.\n"
        "Example dial, readout, browser and routing states are isolated in their studies.\n"
        "44 keyboard shapes and distinct stock/standalone rail button groups are present.\n"
        "Materials TOML parses and the texture-width and face finish checks pass.\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml")
    parser.add_argument("--kit-source", type=Path, required=True, help="pinned plugin-kit-materials src/lib.rs")
    args = parser.parse_args()
    print(f"Snapshot SHA-256: {hashlib.sha256(args.snapshot.read_bytes()).hexdigest()}")
    data = tomllib.loads(read(args.snapshot))
    inventory = {row["id"]: row for row in data["controls"]}
    assert len(inventory) == len(data["controls"]) == 449
    assert len({row["element"] for row in inventory.values()}) == len(inventory)
    print("449 snapshot records with unique IDs and snapshot element names")
    layout = tomllib.loads(read(PANEL / "packs/official/layout.toml"))
    strip = read(PANEL / "src/strip.rs")
    alphabet = glyphs(args.kit_source)
    upper = upper_placement(layout, inventory)
    standalone = standalone_placement(layout)
    plugin = rail_placement("KEYS", strip)
    effects = rail_placement("KEYS_FX", strip)
    keys = keyboard_placement()
    arp = arp_placement(read(PANEL / "src/strip/arp.rs"))
    assert_disjoint("Upper nominal hit/fixture rectangles", upper, 130, UPPER)
    assert_disjoint("Plugin rail hit rectangles", plugin, UPPER, RAIL_BOTTOM)
    assert_disjoint("Standalone rail hit rectangles", effects, UPPER, RAIL_BOTTOM)
    assert_disjoint("Standalone corner hit rectangles", standalone, 0, 130)
    assert_disjoint("ARP hit rectangles", arp, RAIL_BOTTOM, RAIL_BOTTOM + 265)

    placements = {}
    for basis, placed in (("official layout + source hit formulas", upper),
                          ("strip.rs KEYS_FX/NAME_FX", effects),
                          ("art.rs tempo_window/tempo_key_hit", standalone),
                          ("strip/arp.rs tab/readout and panel knob formulas", arp)):
        placements.update({name: (basis, *value) for name, value in placed.items()})
        moved = sum(any(abs(a - b) > .001 for a, b in zip(centre, inventory[name]["pos"], strict=True))
                    for name, (centre, _) in placed.items())
        print(f"{basis}: {moved} of {len(placed)} centres differ from the snapshot")
    placements.update({
        f"key.{note - 40}": ("keyboard.rs at root 41 / bounding box", at(box), box)
        for note, (_, box) in keys.items()
    })
    keyboard_source = read(PANEL / "src/keyboard.rs")
    assert "pub const BED: [f64; 4] = [414.0, 1122.0, 3038.0, 1728.0];" in keyboard_source
    assert len(keys) == 44 and sum(dark for dark, _ in keys.values()) == 18
    print("Keyboard: 26 natural, 18 accidental, source offsets and natural-key notch construction")
    write_inventory(inventory, placements, plugin, data["excluded"])

    def save(name, drawing, top=0, bottom=FULL, width=1380):
        margin = drawing.verify_captions()
        (DRAWINGS / f"{name}.svg").write_text(drawing.document(name, top, bottom, width))
        print(f"{name}.svg: {width} x {round((bottom - top) * width / W)},"
              f" {len(drawing.captions)} measured captions, minimum surplus gap {margin:.2f} units")

    for name, width, bottom in (("default", 1380, FULL), ("minimum-width", 860, FULL), ("compact", 1380, RAIL_BOTTOM)):
        drawing = Drawing()
        draw_upper(drawing, upper, inventory)
        draw_rail(drawing, plugin, inventory, bottom == RAIL_BOTTOM)
        if bottom == FULL:
            drawing.frame(RAIL_BOTTOM, FULL)
            drawing.rect([15, RAIL_BOTTOM, W - 15, FULL], BAY)
            draw_snapshot_page(drawing, inventory, {"wheels", "global"})
            grip(drawing, W, FULL)
        save(name, drawing, bottom=bottom, width=width)

    drawing = Drawing()
    draw_rail(drawing, effects, inventory)
    save("standalone-rail", drawing, UPPER, RAIL_BOTTOM)

    drawing = Drawing()
    draw_upper(drawing, upper, inventory, standalone=True)
    for name, (centre, _) in standalone.items():
        if name.endswith(".tempo"):
            drawing.glass(corners(*centre, 249, 70))
        else:
            label = {"standalone.typing": "⌨", "standalone.midi": "MIDI", "standalone.panic": "PANIC"}[name]
            drawing.button(corners(*centre, 86, 62), label, 21)
    save("standalone-upper", drawing, bottom=UPPER)

    drawing = Drawing()
    draw_dial(drawing, standalone=True)
    drawing.section("example-dial-state", lambda: (
        drawing.rect([1902, 80, 1967, 88], "#387a9d", 4),
        drawing.rect([1914, 81, 1955, 87], BLUE, 3),
        drawing.rect([2794, 45, 2936, 51], BLUE, 2),
        drawing.rect([2794, 79, 2897, 85], BLUE, 2),
    ))
    drawing.caption("EXAMPLE DIAL STATE", 452, 65, 32)
    save("dial-study", drawing, bottom=130)

    for name, pages in (("keys", {"wheels"}), ("lfo", {"wheels", "lfo"}), ("expression", {"wheels", "exp"}),
                        ("macro", {"global", "macro"}), ("arp-overlay", {"wheels", "arp"})):
        drawing = Drawing()
        drawing.frame(RAIL_BOTTOM, FULL)
        drawing.rect([15, RAIL_BOTTOM, W - 15, FULL], BAY)
        bottom = FULL
        if name == "keys":
            draw_keys(drawing, keys)
        if name == "arp-overlay":
            drawing.rect([372, RAIL_BOTTOM, 3080, RAIL_BOTTOM + 265], "#abaeaa", 0, "#69747b", 3)
            pages = {"arp"}
            bottom = RAIL_BOTTOM + 265
        draw_snapshot_page(drawing, inventory, pages)
        if name == "arp-overlay":
            box = inventory["arp_rate.readout"]["hit"]
            drawing.section("example-rate-state", lambda: seven_segments(
                drawing, "16t", box, read(PANEL / "src/strip/worn.rs")
            ))
        save(name, drawing, RAIL_BOTTOM, bottom)

    drawing = Drawing()
    preset_drawer(drawing, alphabet)
    save("presets-overlay", drawing, RAIL_BOTTOM)

    drawing = Drawing()
    fx_browser(drawing, inventory, alphabet)
    save("fx-browser-overlay", drawing, RAIL_BOTTOM)

    drawing = Drawing()
    draw_upper(drawing, upper, inventory)
    draw_rail(drawing, plugin, inventory)
    drawing.frame(RAIL_BOTTOM, FULL)
    draw_snapshot_page(drawing, inventory, {"global", "macro"})
    source = inventory["macro1.jack"]["pos"]
    (target_x, target_y), _ = upper["cutoff"]
    drawing.section("example-routing-drag", lambda: (
        drawing.path(f"M{source[0]} {source[1]} C755 1550, 1690 1110, {target_x} {target_y + 58}",
                     "none", "#253036", 14),
        drawing.path(f"M{source[0]} {source[1]} C755 1550, 1690 1110, {target_x} {target_y + 58}",
                     "none", "#65b2bf", 7),
        drawing.circle(target_x, target_y, 67, "none", "#3c8a98", 4),
        drawing.circle(target_x, target_y + 58, 13, "#253036", "#65b2bf", 3),
    ))
    save("routing-overlay", drawing)

    drawing = Drawing()
    audio_settings(drawing)
    save("audio-midi-overlay", drawing)

    drawing = Drawing()
    parts_study(drawing)
    save("parts-study", drawing, 0, 290)
    verify_files()


if __name__ == "__main__":
    main()
