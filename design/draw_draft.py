#!/usr/bin/env python3
"""Draw the Streamline Broadcast placement studies and emit an inventory comparison.

Run from the worktree with the synced CA-72 TOML and the pinned plugin-kit materials
lib.rs as arguments. Uses source files and font metrics without invoking the renderer.
"""
import argparse
import csv
import hashlib
import math
import re
import tomllib
import xml.etree.ElementTree as ET
from collections import Counter
from functools import cache
from html import escape
from itertools import combinations
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
PANEL = ROOT / "crates/ca72-panel/src"
PLUGIN = ROOT / "crates/ca72-plugin/src"
WIDTH = 3108
RAIL_TOP, RAIL_CENTRE, BAY_TOP, BOTTOM = 925, 980, 1041, 1775
FONT = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
MATERIAL = tomllib.loads((DESIGN / "materials.toml").read_text())
CREAM = MATERIAL["legend"]["base"]
FACE = MATERIAL["phenolic_face"]["base"]
SHELL = MATERIAL["phenolic_shell"]["base"]
RAIL = MATERIAL["phenolic_rail"]["base"]
GLASS = MATERIAL["glass"]["base"]
NICKEL = MATERIAL["nickel"]["base"]
DARK = MATERIAL["knob_and_key"]["dark_base"]
AMBER = "#FF8C3A"


def rust(name):
    return (PANEL / name).read_text()


def number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def rect(x, y, w, h, fill, r=0, stroke="none", sw=2):
    return (f'<rect x="{number(x)}" y="{number(y)}" width="{number(w)}" height="{number(h)}"'
            f' rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def circle(x, y, r, fill, stroke="none", sw=2):
    return (f'<circle cx="{number(x)}" cy="{number(y)}" r="{number(r)}"'
            f' fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def trace(path, w, ink=NICKEL):
    return (f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{w}"'
            ' stroke-linecap="round" stroke-linejoin="round"/>')


@cache
def font(size):
    return ImageFont.truetype(FONT, size)


def caption(x, y, words, size=27, ink=CREAM):
    if not words:
        return "", None
    l, top, r, bottom = font(size).getbbox(words, anchor="ms")
    squash = 0.9
    y_baseline = y - (top + bottom) / 2
    svg = (f'<text transform="translate({x} {y_baseline}) scale({squash} 1)"'
           f' font-size="{size}" fill="{ink}">{escape(words)}</text>')
    height = bottom - top
    return svg, (x + l * squash, y - height / 2, x + r * squash, y + height / 2)


def text(x, y, words, size=27, ink=CREAM):
    return caption(x, y, words, size, ink)[0]


def glass(x, y, w, h):
    return rect(x - 4, y - 4, w + 8, h + 8, DARK, 9, NICKEL) + rect(x, y, w, h, GLASS, 6)


def bounds(x, y, w, h):
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def centre(box):
    l, t, r, b = box
    return ((l + r) / 2, (t + b) / 2)


def overlaps(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def group(identifier, body, label=""):
    return f'<g id="{escape(identifier)}"><title>{escape(label or identifier)}</title>{body}</g>'


def knob(x, y, radius, stops=0):
    tick = []
    selector_angles = (186.25, 219.75, 253.25, 286.75, 320.25, 353.75)
    angles = {4: selector_angles[1:-1], 6: selector_angles}.get(stops, range(135, 406, 27))
    for degrees in angles:
        a = math.radians(degrees)
        p = [(x + math.cos(a) * r, y + math.sin(a) * r) for r in (radius + 4, radius + 10)]
        tick.append(trace(f"M {number(p[0][0])} {number(p[0][1])} L {number(p[1][0])} {number(p[1][1])}", 2, CREAM))
    return ("".join(tick) + circle(x, y, radius, DARK, "#796369", 3)
            + circle(x, y, radius * 0.77, RAIL, "#796369")
            + circle(x, y, radius * 0.54, DARK))


def cap(box, fill=DARK):
    l, t, r, b = box
    return rect(l, t, r - l, b - t, fill, 10, "#887278")


def component(item, box=None, label=None, *, bare=False, caption_boxes=None):
    box = box if box is not None else item["hit"]
    label = label if label is not None else item["label"]
    l, t, r, b = box
    x, y = item.get("draft_pos", centre(box)) if box is item.get("draft_hit") else centre(box)
    w, h = r - l, b - t
    kind = item["kind"]
    if kind in {"knob", "selector"}:
        radius = min(w, h) / 2 - 17
        stops = 0
        if kind == "selector":
            stops = 4 if item["id"] in {"filter_mode", "filter_poles"} else 6
        body = knob(x, y, radius, stops)
    elif kind in {"switch", "toggle"}:
        body = cap(bounds(x, y, min(w - 6, 110), h - 8))
        if h > w:
            body += rect(x - 3, t + 14, 6, h - 28, NICKEL, 3)
        else:
            body += trace(f"M {x} {t + 12} V {b - 12}", 2, NICKEL)
    elif kind in {"button", "tab"}:
        body = cap(box)
        if not bare:
            size = min(27, max(14, int(w / (0.59 * max(1, len(label))))))
            printed, ink_box = caption(x, y, label, size)
            body += printed
            if ink_box and caption_boxes is not None:
                caption_boxes.append((item["id"], ink_box))
        label = ""
    elif kind in {"field", "display"}:
        body = glass(l, t, w, h)
        label = ""
    elif kind == "jack":
        body = circle(x, y, min(w, h) * 0.40, DARK, NICKEL) + circle(x, y, min(w, h) * 0.22, GLASS)
    elif kind == "lamp":
        if item["id"] == "quality_indicator":
            body = glass(l + 6, t + 6, w - 12, h - 12)
        else:
            body = circle(x, y, min(w, h) * 0.40, DARK, "#786465") + circle(x, y, min(w, h) * 0.28, "#592824")
    elif kind == "wheel":
        body = cap((l, t, r, b))
        body += "".join(trace(f"M {l + 16} {v} H {r - 16}", 3, "#786465") for v in range(int(t) + 30, int(b) - 20, 20))
    else:
        raise ValueError(kind)
    printed, ink_box = caption(x, t - 14, label, 24)
    if ink_box and caption_boxes is not None:
        caption_boxes.append((item["id"], ink_box))
    return group(item["id"], body + printed, label)


def check_captions(captions):
    smallest = (math.inf, "", "")
    for (a, ar), (b, br) in combinations(captions, 2):
        gap_x = max(0, ar[0] - br[2], br[0] - ar[2])
        gap_y = max(0, ar[1] - br[3], br[1] - ar[3])
        cap_height = max(ar[3] - ar[1], br[3] - br[1])
        candidate = (math.hypot(gap_x, gap_y) / cap_height, a, b)
        smallest = min(smallest, candidate)
    assert smallest[0] >= 0.5, f"Captions too close: {smallest}"
    return smallest


def upper_source(item, official):
    key = item["id"]
    fields = {c["param"]: c for c in official["control"]}
    if key in fields:
        field = fields[key]
        x, y = field["at"]
        if item["kind"] == "knob":
            box = bounds(x, y + 130, 146 if field.get("big") else 124, 146 if field.get("big") else 124)
        elif item["kind"] == "selector":
            box = bounds(x, y + 130, 120, 120)
        elif item["kind"] == "button":
            box = (x - 36, y + 112, x + 69, y + 148)
        elif item["kind"] == "switch":
            w, h = field["size"]
            box = bounds(x, y + 130, w + 8, h + 8)
        else:
            assert key == "quality"
            box = (x - 58, y + 66, x + 28, y + 194)
        return (x, y + 130), box, "official layout + interact::hit_control"
    fixture = {"power": "power", "power_lamp": "lamp", "overload": "overload",
               "quality_indicator": "ultra", "phones": "phones"}[key]
    x, y, *rest = official["fixtures"][fixture]
    box = bounds(x, y + 130, 52, 128) if key == "power" else None
    return (x, y + 130), box, "official layout fixture (display-only when bounds absent)"


def rail_variants():
    source = rust("strip.rs")
    names = {"Keyboard": "keys", "Mpe": "exp"}
    for arrays, width in (("KEYS", 1682), ("KEYS_FX", 1582)):
        data = source.split(f"const {arrays}:", 1)[1].split("];", 1)[0]
        keys = [(names.get(name, name.lower()), float(x), float(w))
                for x, w, name in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", data)]
        assert len(keys) == (12 if arrays == "KEYS" else 13)
        yield dict(keys=keys, name=width, standalone=arrays == "KEYS_FX")


def rail(variant):
    caps = []
    body = (rect(14, RAIL_TOP, 3080, BAY_TOP - RAIL_TOP, RAIL, 18)
            + trace(f"M 34 {RAIL_TOP + 7} H 3074", 2, NICKEL)
            + group("rail.name", glass(262, RAIL_CENTRE - 25, variant["name"], 50), "Preset name glass"))
    for key, x, width in variant["keys"]:
        label = {"star": "★", "prev": "‹", "next": "›", "settings": "⚙"}.get(key, key.upper())
        body += component(dict(id="rail." + key, kind="button"), bounds(x, RAIL_CENTRE, width, 62),
                          label, caption_boxes=caps)
    return body, check_captions(caps)


def upper(items, standalone=False):
    body = (rect(0, 0, WIDTH, 937, SHELL, 42)
            + rect(14, 14, 3080, 897, FACE, 33, NICKEL, 3)
            + rect(34, 744, 785, 156, RAIL, 32, "#72515C")
            + rect(2560, 503, 514, 391, RAIL, 34, "#72515C"))
    titles = [("OSCILLATORS", 950 if standalone else 455), ("MIXER", 1150), ("FILTER", 1830),
              ("AMPLIFIER", 2350), ("OUTPUT", 2810)]
    caps = []
    for title, x in titles:
        svg, box = caption(x, 81, title, 36)
        body += svg
        caps.append((title, box))
    body += text(2900, 38, "CA-72", 25)
    for number_, y in enumerate((225, 410, 595), 1):
        body += trace(f"M 62 {y} H 1290 C 1403 {y} 1393 126 1500 126", 8)
        body += rect(61, y - 26, 97, 52, RAIL, 13, "#8F777C")
        svg, box = caption(109, y, f"OSC {number_}", 24)
        body += svg
        caps.append((f"osc lane {number_}", box))
    body += trace("M 1500 126 H 3024", 18)
    body += trace("M 1503 123 H 3021", 2, "#E5D4C7")
    body += '<path d="M 3013 108 L 3043 126 L 3013 144 Z" fill="#B8ADA6"/>'
    body += trace("M 980 730 L 1275 730 Q 1460 730 1460 555 V 170 Q 1460 126 1500 126", 4, "#987979")
    body += trace("M 980 856 H 1274 Q 1460 856 1460 714 V 555", 4, "#987979")
    body += trace("M 1538 675 H 2120 M 2175 370 H 2535", 2, "#8F6D76")
    body += text(1830, 705, "FILTER ENVELOPE", 26)
    body += text(2355, 402, "LOUDNESS ENVELOPE", 26)
    for x in (62, 3046):
        body += circle(x, 43, 9, NICKEL)
        body += trace(f"M {x - 5} 46 l 10 -6", 2, DARK)
    for item in items:
        if item["surface"] == "upper":
            body += component(item, item["draft_hit"], item["draft_label"], caption_boxes=caps)
    if standalone:
        for item in items:
            if item["surface"] == "standalone":
                body += component(item, item["draft_hit"], item["label"])
    return body, check_captions(caps)


def keyboard(items):
    body = rect(397, 1109, 2658, 635, RAIL, 15, NICKEL)
    whites = {}
    blacks = {}
    pitch = (3038 - 414) / 26
    white_index = 0
    for i, note in enumerate(range(41, 85), 1):
        at = 414 + white_index * pitch
        if note % 12 in {1, 3, 6, 8, 10}:
            dx = {1: -0.12, 3: 0.12, 6: -0.15, 8: 0, 10: 0.15}[note % 12]
            x = at - 1 + dx * pitch
            blacks[i] = (x - pitch / 4, 1122, x + pitch / 4, 1122 + 606 * 0.66)
        else:
            whites[i] = (at, 1122, at + pitch - 2, 1728)
            white_index += 1
    for i, (x, y, r, b) in whites.items():
        stem_l = blacks[i - 1][2] + 3 if i - 1 in blacks else x
        stem_r = blacks[i + 1][0] - 3 if i + 1 in blacks else r
        notch = 1122 + 606 * 0.66 + 5
        points = [(stem_l, y), (stem_r, y), (stem_r, notch), (r, notch),
                  (r, b), (x, b), (x, notch), (stem_l, notch)]
        coords = " ".join(f"{number(a)},{number(c)}" for a, c in points)
        body += group(f"key.{i}", f'<polygon points="{coords}" fill="#DACEB5"/>')
    for i, (x, y, r, b) in blacks.items():
        body += group(f"key.{i}", rect(x, y, r - x, b - y, DARK, 3))
    for item in items:
        if item["surface"] == "keys":
            if item["id"].startswith("key."):
                source = (whites if item["kind"] == "white_key" else blacks)[int(item["id"].split(".")[-1])]
                # A white key occupies a notched polygon; the outer rectangle records the extent.
                item["live_hit"] = source
                item["live_pos"] = centre(source)
                item["draft_hit"] = source
                item["draft_pos"] = centre(source)
                item["comparison"] = "keyboard::rect/white_shape; stock geometry"
            else:
                x = {"keyboard_range": 1243, "octave_down": 1027.5, "octave_up": 1458.5}[item["id"]]
                width, height = (348, 33) if item["id"] == "keyboard_range" else (54, 38)
                hit = bounds(x, 1074, width, height)
                item.update(live_pos=(x, 1074), live_hit=hit, draft_pos=(x, 1074), draft_hit=hit,
                            comparison="keyboard::RANGE_WINDOW / OCTAVE_BUTTONS")
                label = {"octave_down": "‹", "octave_up": "›"}.get(item["id"], "")
                body += component(item, hit, label)
    return body


def glyphs(materials_file):
    data = materials_file.read_text().split("const ASCII:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[\dA-Fa-f]{2},?\s*){7})\]", data)
    assert len(rows) == 95
    return {chr(i + 32): [int(s, 16) for s in re.findall(r"0x[\dA-Fa-f]{2}", row)]
            for i, row in enumerate(rows)}


def dots(x, y, words, masks, pitch=4):
    runs = []
    for i, ch in enumerate(words):
        for row, bits in enumerate(masks[ch]):
            for col in range(5):
                if bits & (0x10 >> col):
                    runs.append(circle(x + (i * 6 + col) * pitch, y + row * pitch, pitch * 0.36, AMBER))
    return "".join(runs)


def seven(x, y, words):
    data = rust("strip/worn.rs").split("const SEGS:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
    masks = dict(re.findall(r"\('(.?)', \"([a-g]*)\"\)", data))
    pitch, h = 44, 84 * 0.64
    w, t = pitch * 0.68, pitch * 0.19
    hx, y1, y2, y3, y4 = t / 2 + 1.3, t / 2 + 1.2, h / 2 - 1.2, h / 2 + 1.2, h - t / 2 - 1.2
    segments = {"a": (hx, 0, w - 2 * hx, t), "g": (hx, h / 2 - t / 2, w - 2 * hx, t),
                "d": (hx, h - t, w - 2 * hx, t), "f": (0, y1, t, y2 - y1),
                "b": (w - t, y1, t, y2 - y1), "e": (0, y3, t, y4 - y3),
                "c": (w - t, y3, t, y4 - y3)}
    return "".join(f'<g transform="translate({x + i * pitch} {y}) skewX(-7)">'
                   + "".join(rect(*box, AMBER if key in masks[ch] else "#322020", 4.18)
                             for key, box in segments.items()) + "</g>"
                   for i, ch in enumerate(words))


def presets(items, masks):
    body = rect(14, BAY_TOP, 3080, BOTTOM - BAY_TOP, RAIL, 18, NICKEL)
    foot = BOTTOM - BAY_TOP - 27
    for x, y, w, h in [(63, 51, 687, 47), (63, 110, 687, foot - 110),
                       (814, 51, 1476, foot - 51), (2354, 244, 678, foot - 244)]:
        body += glass(x, BAY_TOP + y, w, h)
    for word, x in [("FIND", 405), ("PRESETS", 1552), ("PRESET", 2620)]:
        body += text(x, BAY_TOP + 31, word)
    keys = ("rename", "tags", "delete", "revert", "save_as", "restore", "midi_learn", "close", "init")
    by_id = {item["id"]: item for item in items}
    for i, key in enumerate(keys):
        x = (2422, 2603, 2784, 2965)[3 if key == "init" else i % 4]
        y = BAY_TOP + (31 if key == "init" else (99, 197)[i // 4])
        w, h = (136, 45) if key == "init" else (164, 61)
        box = bounds(x, y, w, h)
        item = by_id["presets." + key]
        item.update(live_pos=(x, y), live_hit=box, draft_pos=(x, y), draft_hit=box,
                    comparison="presets/drawer.rs::PresetKey rectangle")
        body += component(item, box)
    # Separate runtime layer samples only. Source dot pitch and row stride.
    live = [dots(77, BAY_TOP + 61, "SEARCH", masks, 4.5),
            dots(826, BAY_TOP + 58, "ALL     FACTORY     MINE     FAVOURITES", masks),
            dots(918, BAY_TOP + 98, "PROGRAM NAME", masks),
            dots(918, BAY_TOP + 134, "PROGRAM NAME", masks),
            dots(77, BAY_TOP + 120, "TAGS", masks),
            dots(2370, BAY_TOP + 260, "PRESET STATUS", masks)]
    return body + group("live-example", "".join(live), "Sample runtime dot-matrix layer")


def settings():
    # Representative multi-column arrangement using learn::Menu's 2× row height and
    # right edge under the Settings key. Live width and column breaks depend on content.
    x, y, size = 1180, 1023, 30
    groups = [
        [("LOOK", ["REALISTIC", "CLASSIC"]), ("LETTERING", ["STANDARD", "LARGE"]),
         ("TICKS & TITLES", ["STANDARD", "QUIET"])],
        [("FREQUENCY DIALS", ["SEMITONES", "HARDWARE"]), ("WINDOW", ["SIZE…", "WHAT’S NEW…", "HOVER CABLES"]),
         ("MOD WHEEL SOURCE", ["CHOOSE SOURCE…"])],
        [("MPE", ["INPUT & TIMBRE…"]), ("STANDALONE", ["AUDIO & MIDI…"]),
         ("AGENTS", ["ALLOW", "OFF", "COPY SETUP…"])]]
    stride = size * 2
    body = rect(x, y, 1875, 670, RAIL, 16, NICKEL)
    body += rect(x + 3, y + 3, 1869, stride, DARK, 12)
    body += text(x + 938, y + stride / 2, "SETTINGS · CA-72", size)
    for i, column in enumerate(groups):
        cy = y + stride * 1.5
        left = x + 18 + i * 620
        for heading, choices in column:
            body += rect(left, cy - stride / 2, 600, stride, FACE, 5)
            body += text(left + 300, cy, heading, 24, NICKEL)
            for choice in choices:
                cy += stride
                body += text(left + 300, cy, choice, size)
            cy += stride
    return body


def audio_midi():
    body = rect(360, 155, 2380, 1480, RAIL, 36, NICKEL, 3)
    body += text(1550, 276, "AUDIO & MIDI", 58)
    for i, label in enumerate(("OUTPUT DEVICE", "OUTPUT CHANNELS", "EXTERNAL INPUT", "INPUT CHANNELS",
                               "SAMPLE RATE", "BUFFER REQUEST", "MIDI INPUTS", "MIDI CHANNEL", "TEMPO")):
        y = 390 + i * 90
        body += rect(395, y, 2310, 78, GLASS, 8)
        body += text(650, y + 39, label, 30)
        body += text(2640, y + 39, "▾", 32)
    for x, width, label in [(405, 285, "REFRESH"), (2030, 305, "CANCEL"), (2375, 315, "DONE")]:
        cx, cy = x + width / 2, 1510 + 75 / 2
        body += cap(bounds(cx, cy, width, 75)) + text(cx, cy, label, 34)
    return body


def parts(masks):
    body = rect(0, 0, WIDTH, 570, FACE, 24, NICKEL)
    specimens = [
        ("Released natural", rect(97, 160, 106, 300, "#DACEB5", 5)),
        ("Pressed natural", rect(327, 160, 106, 291, "#DACEB5", 5) + rect(327, 444, 106, 7, NICKEL)),
        ("Released sharp", rect(593, 160, 54, 217, DARK, 5)),
        ("Pressed sharp", rect(823, 160, 54, 210, DARK, 5) + rect(823, 363, 54, 7, NICKEL)),
        ("Rocker", cap(bounds(1080, 210, 108, 50))),
        ("Knob", knob(1300, 210, 48)),
        ("Selector", knob(1520, 210, 48, 6)),
        ("Toggle", cap(bounds(1740, 210, 50, 106)) + trace("M 1740 210 V 175", 10)),
        ("Lamp", circle(1960, 210, 28, "#592824", NICKEL)),
        ("Jack", circle(2180, 210, 24, DARK, NICKEL) + circle(2180, 210, 13, GLASS)),
        ("Wheel", cap(bounds(2400, 210, 82, 138)) + trace("M 2370 209 H 2430", 3)),
        ("Dot matrix", glass(2520, 161, 470, 52) + dots(2550, 172, "120 BPM", masks, 4.5)),
        ("Seven segment", glass(2590, 348, 330, 84) + seven(2685, 363, "120")),
    ]
    for (label, svg), x in zip(specimens, [150, 380, 620, 850, 1080, 1300, 1520, 1740, 1960, 2180, 2400, 2755, 2755]):
        y = 112 if label != "Seven segment" else 315
        body += text(x, y, label, 26) + svg
    body += text(1080, 350, "Pushbutton", 26) + cap(bounds(1080, 406, 110, 60))
    body += text(1960, 350, "Nickel rib", 26) + trace("M 1880 406 H 2040", 18)
    body += text(2180, 350, "Screw", 26) + circle(2180, 406, 14, NICKEL)
    body += trace("M 2174 411 l 12 -10", 3, DARK)
    body += text(2400, 350, "Grip", 26) + trace("M 2380 426 l 40 -40 m -25 40 l 25 -25 m -10 25 l 10 -10", 4)
    return body


def write_svg(name, body, h, width=1380, top=0):
    px_h = round(h * width / WIDTH)
    body = body.replace("</g><g", "</g>\n<g")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{px_h}"'
           f' viewBox="0 {top} {WIDTH} {h}" font-family="Liberation Sans, sans-serif"'
           ' font-weight="700" text-anchor="middle">\n'
           f'<title>{escape(name.replace("-", " ").title())}</title>\n{body}\n</svg>\n')
    doc = ET.fromstring(svg)
    ids = [el.attrib["id"] for el in doc.iter() if "id" in el.attrib]
    assert len(set(ids)) == len(ids), name
    (DESIGN / "drawings" / f"{name}.svg").write_text(svg)


def compare_param_fields(data):
    def fields(source, struct):
        part = source.split(f"pub struct {struct} {{", 1)[1].split("\n}", 1)[0]
        return set(re.findall(r'#\[id = "([^"]+)"\]', part)), part

    ids, owner = fields((PLUGIN / "params.rs").read_text(), "Ca72Params")
    assert len(ids) == 102
    lfo = (PLUGIN / "lfo.rs").read_text()
    for prefix, nested in re.findall(r'id_prefix = "(lfo\d)"[^\n]+\n\s*pub \w+: crate::lfo::(\w+)', owner):
        ids.update(f"{prefix}_{key}" for key in fields(lfo, nested)[0])
    actual = Counter(key for item in data["controls"] for key in item["param"])
    assert set(actual) | data["excluded"].keys() == ids
    assert not (set(actual) & data["excluded"].keys())
    assert all(n == 1 for n in actual.values())
    return len(actual), len(ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("materials_lib", type=Path)
    args = parser.parse_args()
    raw = args.snapshot.read_bytes()
    fingerprint = hashlib.sha256(raw).hexdigest()
    assert fingerprint == "939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f"
    data = tomllib.loads(raw.decode())
    items = data["controls"]
    assert len(items) == len({item["id"] for item in items}) == 449
    visible, total = compare_param_fields(data)
    by_id = {i["id"]: i for i in items}
    official = tomllib.loads((PANEL.parent / "packs/official/layout.toml").read_text())
    planned = tomllib.loads((DESIGN / "upper.toml").read_text())
    upper_ids = {i["id"] for i in items if i["surface"] == "upper"}
    plan_ids = [i for block in planned.values() for i in block]
    assert set(plan_ids) == upper_ids and len(plan_ids) == len(upper_ids)
    for block in planned.values():
        for key, (x, y, label) in block.items():
            item = by_id[key]
            live_pos, live_hit, comparison = upper_source(item, official)
            if live_hit:
                proposed = [value + (x - live_pos[0] if i % 2 == 0 else y - live_pos[1])
                            for i, value in enumerate(live_hit)]
            else:
                proposed = [value + (x - item["pos"][0] if i % 2 == 0 else y - item["pos"][1])
                            for i, value in enumerate(item["hit"])]
            assert 14 <= proposed[0] < proposed[2] <= WIDTH - 14 and 130 <= proposed[1] < proposed[3] <= 925, key
            item.update(live_pos=live_pos, live_hit=live_hit, comparison=comparison,
                        draft_pos=(x, y), draft_hit=proposed, draft_label=label)
    for a, b in combinations(sorted(upper_ids), 2):
        assert not overlaps(by_id[a]["draft_hit"], by_id[b]["draft_hit"]), (a, b)
    plugin, standalone = rail_variants()
    for variant in (standalone,):
        for key, x, width in variant["keys"] + [("name", 262 + variant["name"] / 2, variant["name"])]:
            hit = bounds(x, RAIL_CENTRE, width + (0 if key == "name" else 8), 74)
            by_id["rail." + key].update(live_pos=(x, RAIL_CENTRE), live_hit=hit,
                                       draft_pos=(x, RAIL_CENTRE), draft_hit=hit,
                                       comparison="strip::Rail::Effects; plug-in variant also drawn")
    # Stock layout's local y is relative to the face. Add TOP for window y.
    tx, ty = official["fixtures"]["plate"]
    mirrored_centre = WIDTH - tx - 261 / 2
    for key, (x, y), hit_size in [
        ("tempo", (mirrored_centre, ty + 130 + 41), (261, 82)),
        *((key, (mirrored_centre + 187.5 + 100 * i, ty + 130 + 41), (94, 74))
          for i, key in enumerate(("typing", "midi", "panic"))),
    ]:
        hit = bounds(x, y, *hit_size)
        by_id["standalone." + key].update(live_pos=(x, y), live_hit=hit,
                                          draft_pos=(x, y), draft_hit=hit,
                                          comparison="art::tempo_window / tempo_key_at, official mirrored plate")
    by_id["resize_grip"].update(live_pos=(3063, 1745), live_hit=(3018, 1715, 3108, 1775),
                                draft_pos=(3063, 1745), draft_hit=(3018, 1715, 3108, 1775),
                                comparison="art::GRIP; compact variant has separate 44-unit square")

    masks = glyphs(args.materials_lib)
    panel, upper_gap = upper(items)
    panel_fx, standalone_gap = upper(items, standalone=True)
    plugin_rail, plugin_gap = rail(plugin)
    fx_rail, fx_gap = rail(standalone)
    opening = rect(0, BAY_TOP - 10, WIDTH, 10, FACE)
    bay = rect(0, BAY_TOP, WIDTH, BOTTOM - BAY_TOP, SHELL, 28)
    bay += rect(16, BAY_TOP + 3, 344, 721, RAIL, 27, "#8F6D76")
    bay += rect(370, BAY_TOP + 3, 2722, 721, FACE, 27, "#8F6D76")
    keyboard_body = keyboard(items)
    grip = trace("M 3067 1761 l 26 -26 m -14 27 l 15 -15 m -3 15 l 4 -4", 3)
    compact_grip = trace("M 3069 1032 l 24 -24 m -12 24 l 12 -12 m 0 12 l 1 -1", 3)

    def page(*surfaces):
        return "".join(component(i) for i in items if i["surface"] in surfaces)

    wheel_bay = page("wheels")
    full = panel + plugin_rail + bay + wheel_bay + page("global") + grip
    write_svg("default-expanded-1380", full, BOTTOM)
    write_svg("compact-1380", panel + plugin_rail + opening + compact_grip, BAY_TOP)
    write_svg("compact-860", panel + plugin_rail + opening + compact_grip, BAY_TOP, 860)
    write_svg("rail-plugin", plugin_rail, BAY_TOP - RAIL_TOP, top=RAIL_TOP)
    write_svg("rail-standalone", fx_rail, BAY_TOP - RAIL_TOP, top=RAIL_TOP)
    write_svg("standalone-expanded", panel_fx + fx_rail + bay + wheel_bay + page("global") + grip, BOTTOM)
    write_svg("keys", bay + wheel_bay + keyboard_body + grip, BOTTOM - BAY_TOP, top=BAY_TOP)
    write_svg("lfo-macro", bay + page("lfo", "macro") + grip, BOTTOM - BAY_TOP, top=BAY_TOP)
    write_svg("expression", bay + page("exp") + wheel_bay + grip, BOTTOM - BAY_TOP, top=BAY_TOP)
    write_svg("arp-overlay", bay + page("global") + wheel_bay
              + rect(372, BAY_TOP, 2708, 265, RAIL, 14, NICKEL) + page("arp") + grip,
              BOTTOM - BAY_TOP, top=BAY_TOP)
    write_svg("preset-overlay", presets(items, masks), BOTTOM - BAY_TOP, top=BAY_TOP)
    write_svg("settings-overlay", panel_fx + fx_rail + bay + wheel_bay + page("global") + settings(), BOTTOM)
    write_svg("audio-midi-modal", rect(0, 0, WIDTH, BOTTOM, "#251419") + audio_midi(), BOTTOM)
    write_svg("part-and-glyph-study", parts(masks), 570)
    write_svg("standalone-fx-overlay", bay + wheel_bay
              + rect(372, BAY_TOP, 2708, 370, RAIL, 18, NICKEL) + page("fx", "fx_pins"),
              BOTTOM - BAY_TOP, top=BAY_TOP)

    def vector(value):
        return ",".join(map(number, value)) if value else ""

    with (DESIGN / "placement.tsv").open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(("surface", "id", "kind", "parameter_ids", "element_candidate", "snapshot_centre",
                         "snapshot_box", "live_centre", "live_box", "draft_centre", "draft_box",
                         "comparison", "states_to_prove"))
        for i in items:
            comparison = i.get("comparison")
            if not comparison:
                if i["kind"] == "row":
                    comparison = "runtime template; geometry comes from its live owner"
                else:
                    comparison = "snapshot footprint; live replay pending"
            use_snapshot = i["kind"] != "row" and i.get("draft_hit") is None
            writer.writerow((i["surface"], i["id"], i["kind"], ",".join(i["param"]),
                             i["element"], vector(i["pos"]), vector(i["hit"]),
                             vector(i.get("live_pos")), vector(i.get("live_hit")),
                             vector(i["pos"] if use_snapshot else i.get("draft_pos")),
                             vector(i["hit"] if use_snapshot else i.get("draft_hit")),
                             comparison, " | ".join(i["states"])))

    print(f"Snapshot SHA-256 {fingerprint}")
    print(f"{len(items)} unique snapshot rows across {len(set(i['surface'] for i in items))} inventories")
    print(f"{visible} mapped parameter IDs of {total} source field IDs, {len(data['excluded'])} exclusions")
    print(f"{sum(not i['param'] for i in items)} snapshot rows without parameters")
    print(f"{len(upper_ids)} upper entries, in bounds, no overlapping draft primary bounding boxes")
    for label, sampled in [("upper", upper_gap), ("standalone upper", standalone_gap),
                           ("plug-in rail", plugin_gap), ("standalone rail", fx_gap)]:
        gap, a, b = sampled
        print(f"{label}: minimum caption separation {gap:.2f} cap heights ({a} / {b})")
    print("15 SVG documents parsed with unique internal IDs. No pixel, render or runtime claims.")


if __name__ == "__main__":
    main()
