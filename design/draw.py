"""Write the Deco layout, snapshot mapping and schematic SVG proofs without a renderer."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import math
import re
import tomllib
from xml.sax.saxutils import escape, quoteattr

from PIL import ImageFont


ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
PANEL = ROOT / "crates/ca72-panel"
W, UPPER, RAIL, FULL = 3108, 1380, 116, 2230
STOCK_UPPER = 925
Y_SHIFT = UPPER - STOCK_UPPER
SOURCE_SHA = "939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f"
INK, GOLD, CHROME = "#f5dfba", "#c79a51", "#bab4a7"
ENAMEL, GLASS, AMBER = "#251c18", "#2d1c12", "#f0a030"
WALNUT, HONEY, OXBLOOD = "#593421", "#b57635", "#632d26"

# All coordinates use the top of the complete cabinet as y=0.
# Mix switches share the adjacent channel title. Source toggles retain separate captions.
UPPER_SECTIONS = {
    "PERFORMANCE": {
        "tune": (240, 459, "TUNE"), "glide": (490, 459, "GLIDE"),
        "mod_mix": (240, 683, "MODULATION MIX"), "osc_mod": (490, 683, "OSC MOD"),
        "quality": (220, 904, "QUALITY"), "quality_indicator": (490, 904, ""),
        "power": (207, 1162, "POWER"), "power_lamp": (490, 1162, ""),
    },
    "FILTER": {
        "cutoff": (1554, 275, "CUTOFF"),
        "filter_mode": (1090, 469, "MODE"), "filter_poles": (1322, 469, "POLES"),
        "emphasis": (1786, 469, "EMPHASIS"), "contour_amount": (2018, 469, "CONTOUR AMOUNT"),
        "filter_mod": (1007, 639, "FILTER MOD"), "keyboard_control_1": (1168, 639, "KEY CTRL 1"),
        "keyboard_control_2": (1329, 639, "KEY CTRL 2"),
        "filter_attack": (1670, 625, "ATTACK"), "filter_decay": (1880, 625, "DECAY"),
        "filter_sustain": (2090, 625, "SUSTAIN"),
    },
    "MIXER": {
        "osc1_volume": (1090, 809, "OSC 1"), "osc2_volume": (1322, 809, "OSC 2"),
        "osc3_volume": (1554, 809, "OSC 3"), "noise_volume": (1786, 809, "NOISE"),
        "ext_volume": (2018, 809, "EXT INPUT"),
        "osc1_on": (1090, 908, ""), "osc2_on": (1322, 908, ""),
        "osc3_on": (1554, 908, ""), "noise_on": (1786, 908, ""), "ext_on": (2018, 908, ""),
    },
    "SOURCES": {
        "osc1_range": (1000, 1060, "RANGE"), "osc1_waveform": (1180, 1060, "WAVEFORM"),
        "osc1_shape_mod": (1180, 1210, "MOD"),
        "osc2_range": (1464, 1060, "RANGE"), "osc2_waveform": (1644, 1060, "WAVEFORM"),
        "osc2_frequency": (1444, 1246, "FREQUENCY"),
        "osc2_shape_mod": (1644, 1185, "MOD"), "osc2_timed": (1644, 1261, "TIMED"),
        "osc3_range": (1928, 1060, "RANGE"), "osc3_waveform": (2108, 1060, "WAVEFORM"),
        "osc3_frequency": (1908, 1246, "FREQUENCY"),
        "osc3_shape_mod": (2108, 1185, "MOD"), "osc3_timed": (2108, 1261, "TIMED"),
        "noise_type": (753, 1234, "NOISE TYPE"), "osc3_control": (2325, 1234, "OSC 3 CONTROL"),
    },
    "LOUDNESS / VCA": {
        "loudness_attack": (2395, 468, "ATTACK"), "loudness_decay": (2645, 468, "DECAY"),
        "loudness_sustain": (2895, 468, "SUSTAIN"),
    },
    "OUTPUT": {
        "volume": (2404, 646, "VOLUME"), "main_output": (2645, 652, "MAIN OUTPUT"),
        "a440": (2895, 652, "A-440"), "phones": (2895, 897, "PHONES"),
        "feedback": (2572, 870, "FEEDBACK"), "overload": (2298, 870, "OVERLOAD"),
    },
}
UPPER_POS = {name: point for group in UPPER_SECTIONS.values() for name, point in group.items()}
FIXTURES = {
    "power": "power", "lamp": "power_lamp", "overload": "overload", "ultra": "quality_indicator",
}
# Keep name plate and mirrored transport over the timber, above the stepped face.
PLATE = (2578, 52)
# art::tempo_window and art::tempo_key_at mirror the 261 × 82 name plate.
TEMPO_LEFT = W - PLATE[0] - 261 + 6
TEMPO_CENTER = (TEMPO_LEFT + 249 / 2, PLATE[1] + 82 / 2)
TEMPO_FIRST_KEY = TEMPO_LEFT + 249 + 6 + 14 + 86 / 2
STANDALONE = {
    "tempo": TEMPO_CENTER,
    **{key: (TEMPO_FIRST_KEY + i * 100, TEMPO_CENTER[1])
       for i, key in enumerate(("typing", "midi", "panic"))},
}


def pair(values, delta):
    return [v + delta if i % 2 else v for i, v in enumerate(values)]


def place(stock):
    result = []
    for entry in stock:
        row = dict(entry)
        name = row["id"]
        x, y = row["pos"]
        if name in UPPER_POS:
            x1, y1, _ = UPPER_POS[name]
        elif row["surface"] == "standalone":
            x1, y1 = STANDALONE[name.split(".")[1]]
        else:
            x1, y1 = x, y + Y_SHIFT
        dx, dy = x1 - x, y1 - y
        row["pos"] = [x1, y1]
        row["hit"] = [v + (dy if i % 2 else dx) for i, v in enumerate(row["hit"])]
        # The catalogue uses artwork bounds for toggles. The editor hits their wider legends.
        if name == "quality":
            row["hit"] = [x1 - 58, y1 - 64, x1 + 29, y1 + 64]
        if name == "note_priority":
            row["hit"] = [x1 - 60, y1 - 44, x1 + 64, y1 + 48]
        if name == "phones":
            row["hit"] = [x1 - 34, y1 - 34, x1 + 34, y1 + 34]
        if name == "cutoff":
            row["hit"] = [x1 - 80, y1 - 80, x1 + 80, y1 + 80]
        result.append(row)
    return result


def write_manifest(exclusions, rows):
    with (DESIGN / "controls.toml").open("w") as out:
        out.write("# Proposed placement in top-of-cabinet units. Regenerate with design/draw.py.\n")
        out.write("# Overlay row bounds represent templates. See design/surfaces.md.\n[excluded]\n")
        for name, reason in exclusions.items():
            out.write(f"{name} = {json.dumps(reason, ensure_ascii=False)}\n")
        for row in rows:
            out.write("\n[[controls]]\n")
            for key, value in row.items():
                if key in ("pos", "hit"):
                    value = [round(v, 5) for v in value]
                out.write(f"{key} = {json.dumps(value, ensure_ascii=False)}\n")


def write_layout(official):
    lines = [
        "# Generated by design/draw.py from the official controls and the Deco placement.",
        "format = 1", f'controls = {official["controls"]}', "",
        "[panel]", "wood = 180.0", "face = 1200.0", "", "[fixtures]",
    ]
    for field, name in FIXTURES.items():
        lines.append(f"{field} = {pair(UPPER_POS[name][:2], -180)}")
    lines += [f"plate = {pair(PLATE, -180)}",
              f"phones = {pair(UPPER_POS['phones'][:2], -180) + [34]}",
              "screws = [[76, -124, 7], [3032, -124, 7]]"]
    for row in official["control"]:
        entry = dict(row, at=pair(UPPER_POS[row["param"]][:2], -180))
        lines += ["", "[[control]]"]
        lines += [f"{k} = {json.dumps(v)}" for k, v in entry.items()]
    for section, group in UPPER_SECTIONS.items():
        for name, (x, y, caption) in group.items():
            if caption:
                cy, size = caption_placement(name, y)
                lines += ["", "[[text]]", f"text = {json.dumps(caption)}",
                          f"at = {pair((x + (80 if name.endswith('_timed') else 0), cy), -180)}", f"size = {size}"]
    (DESIGN / "pack/layout.toml").write_text("\n".join(lines) + "\n")


def caption_placement(name, y):
    if name == "cutoff":
        return y - 109, 40
    if name in ("filter_attack", "filter_decay", "filter_sustain"):
        return y + 75, 26
    if name in ("filter_mode", "filter_poles", "emphasis", "contour_amount"):
        return y - 81, 27
    if name in UPPER_SECTIONS["MIXER"]:
        return y - 75, 25
    if name.endswith(("_shape_mod", "_timed")):
        return y, 19
    if name == "osc_mod" or name.startswith(("keyboard_control_", "filter_mod")):
        return y + 44, 24
    if name in ("main_output", "a440", "overload", "phones"):
        return y + 55, 25
    if name in ("power", "quality", "noise_type", "osc3_control"):
        return y + 83, 27
    if name.endswith("_frequency"):
        return y + 87, 25
    return y + 83, 28


def n(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def tag(name, **attrs):
    return f"<{name} " + " ".join(
        f"{key.replace('_', '-')}={quoteattr(n(value) if isinstance(value, (int, float)) else value)}"
        for key, value in attrs.items()
    ) + "/>"


FONT = PANEL.parent.parent / "third_party/urw-gothic/URWGothic-Demi.otf"


def ink_box(content, x, y, size):
    font = ImageFont.truetype(FONT, size * 8)
    a, b, c, d = font.getbbox(content, anchor="ms")
    return (x + a / 8, y - (d - b) / 16, x + c / 8, y + (d - b) / 16), -(b + d) / 16


class Drawing:
    def __init__(self, title, width, height, pixels=1380):
        self.title = title
        self.width = width
        self.height = height
        self.lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{pixels}" '
            f'height="{round(pixels * height / width)}" viewBox="0 0 {width} {height}">',
            f"<title>{escape(title)}</title>",
        ]
        self.captions = []

    def label(self, content, x, y, size=28, fill=INK, check=False):
        if not content:
            return
        bounds, dy = ink_box(content, x, y, size)
        if check:
            self.captions.append((content, bounds))
        self.lines.append(
            f'<text x="{n(x)}" y="{n(y + dy)}" text-anchor="middle" font-size="{size}" '
            f'font-family="URW Gothic" font-weight="600" fill="{fill}">{escape(content)}</text>'
        )

    def box(self, x, y, w, h, fill, stroke="none", radius=0):
        self.lines.append(tag("rect", x=x, y=y, width=w, height=h, rx=radius,
                              fill=fill, stroke=stroke, stroke_width=2))

    def circle(self, x, y, r, fill, stroke="none", sw=1):
        self.lines.append(tag("circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=sw))

    def path(self, commands, stroke, width=3, fill="none", **attrs):
        self.lines.append(tag("path", d=commands, fill=fill, stroke=stroke, stroke_width=width,
                              stroke_linejoin="round", **attrs))

    def glass(self, x, y, w, h):
        self.box(x, y, w, h, GLASS, "#94704a", 8)

    def write(self, filename):
        path = DESIGN / "drawings" / filename
        path.write_text("\n".join([*self.lines, "</svg>", ""]))


def chrome_arch(d):
    # Three recessed shoulders sweeping toward the wider skirt, without a full mirror frame.
    d.path("M 892 1356 V 428 H 936 V 331 H 991 V 225 H 1096 V 155 H 1208 "
           "Q 1554 -37 1900 155 H 2012 V 225 H 2117 V 331 H 2172 V 428 H 2216 V 1356 Z",
           "#21140f", 16, "#2f2119")
    d.path("M 892 432 H 936 V 331 H 991 V 225 H 1096 V 155 H 1208 Q 1554 -37 1900 155 "
           "H 2012 V 225 H 2117 V 331 H 2172 V 432 H 2216", CHROME, 11)
    d.path("M 917 432 H 959 V 344 H 1012 V 240 H 1110 V 172 H 1210 Q 1554 -13 1898 172 "
           "H 1998 V 240 H 2096 V 344 H 2149 V 432 H 2191", "#79685a", 7)


def stock_dot_rows(materials):
    source = materials.read_text()
    table = source.split("const ASCII:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
    matches = re.findall(r"\[((?:0x[0-9A-Fa-f]{2},?\s*){7})\]", table)
    assert len(matches) == 95
    return {chr(32 + i): [int(v, 16) for v in re.findall("0x[0-9A-Fa-f]+", row)]
            for i, row in enumerate(matches)}


def dots(d, content, x, y, font, pitch=5, fill=AMBER):
    x -= (len(content) * 6 - 2) * pitch / 2
    for i, ch in enumerate(content):
        for j, row in enumerate(font[ch]):
            for col in range(5):
                if row >> (4 - col) & 1:
                    d.circle(x + (6 * i + col) * pitch, y + (j - 3) * pitch,
                             pitch * 0.38, fill)


def seven_segment(d, x, y, value=None, cells=3, window_width=156):
    # Geometry and decimal point from strip/worn.rs::seven, on the source right-aligned grid.
    pitch, h = 44, 84 * 0.64
    w, t = pitch * 0.68, pitch * 0.19
    hx = t / 2 + 1.3
    y1, y2, y3, y4 = t / 2 + 1.2, h / 2 - 1.2, h / 2 + 1.2, h - t / 2 - 1.2
    segments = [(hx, 0, w - 2 * hx, t), (w - t, y1, t, y2 - y1),
                (w - t, y3, t, y4 - y3), (hx, h - t, w - 2 * hx, t),
                (0, y3, t, y4 - y3), (0, y1, t, y2 - y1), (hx, h / 2 - t / 2, w - 2 * hx, t)]
    flags = {" ": "", "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd",
             "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
             "8": "abcdefg", "9": "abcdfg"}
    for i, ch in enumerate((value or "").rjust(cells)):
        cx = x + window_width / 2 - 12 - pitch * (cells - i) + (pitch - w) / 2
        d.lines.append(f'<g transform="translate({n(cx)} {n(y-h/2)}) skewX(-7)">')
        for code, (sx, sy, sw, sh) in zip("abcdefg", segments):
            d.box(sx, sy, sw, sh, AMBER if code in flags[ch] else "#472e19", radius=t / 2)
        d.circle(w + 4.5, h - 3, t * 0.55, "#472e19")
        d.lines.append("</g>")


def bounds(row):
    x, y, r, b = row["hit"]
    return x, y, r - x, b - y


def part(d, row, *, label=None, y_offset=0, lower=False):
    name, kind = row["id"], row["kind"]
    x, y = row["pos"]
    a, b, w, h = bounds(row)
    y += y_offset
    b += y_offset
    if name in ("phones", "quality_indicator"):
        return
    if kind in ("knob", "selector"):
        radius = min(w, h) / 2 - 8
        if name == "cutoff":
            radius = 72
        d.circle(x, y, radius, "#442318", "#a27c55", 3)
        d.circle(x, y, radius - 6, HONEY, "#624227", 2)
        if kind == "selector":
            d.path(f"M {n(x-0.7*radius)} {n(y)} h {n(1.4*radius)}", "#d5a25c", 6)
        else:
            for tick in range(0, 360, 30):
                angle = math.radians(tick)
                tx, ty = x + (radius - 10) * math.cos(angle), y + (radius - 10) * math.sin(angle)
                d.circle(tx, ty, 2, "#8a5229")
    elif kind in ("jack", "lamp"):
        radius = min(w, h) * 0.38
        d.circle(x, y, radius, "#8a7965", "#140e0b", 3)
        d.circle(x, y, radius * 0.65, "#321d12" if kind == "lamp" else "#15110d")
    elif kind in ("display", "field", "readout"):
        d.glass(a, b, w, h)
    elif kind == "wheel":
        d.box(a, b, w, h, "#2e1e18", "#807267", 10)
        for yy in range(round(b + 12), round(b + h - 8), 12):
            d.path(f"M {n(a+8)} {yy} H {n(a+w-8)}", "#634432")
    elif kind == "grip":
        for offset in (0, 13, 26):
            d.path(f"M {n(x+15+offset)} {n(y+17)} l 16 -16", CHROME, 3)
    elif kind == "toggle":
        d.circle(x, y, 27, "#857567", "#30241e", 3)
        d.circle(x, y, 18, CHROME, "#756457", 2)
        d.circle(x, y, 11, OXBLOOD, "#ae7860", 2)
    elif kind in ("switch", "button", "tab"):
        fill = OXBLOOD if kind == "switch" else "#403028"
        if name.endswith(("_shape_mod", "_timed")):
            # KEY_HIT also covers the sign to the right of a 60 × 24 cap.
            a, b, w, h = x - 30, y - 12, 60, 24
        d.box(a + 2, b + 2, w - 4, h - 4, fill, "#90745a", min(8, h / 6))
    if label is None:
        label = row["label"]
    if lower:
        if kind in ("knob", "selector"):
            d.label(label, x, b + h + 22, 22)
        if kind in ("button", "tab", "switch"):
            d.label(label, x, y, 23)
        if kind == "wheel" or name == "note_priority":
            d.label(label, x, b + h + 24, 23)


def plate(d, x, y, w, h):
    d.box(x, y, w, h, ENAMEL, "#866444", 16)


def upper(d, by_id, standalone):
    d.box(0, 0, W, UPPER, WALNUT)
    d.box(25, 24, W - 50, UPPER - 48, "#6d412a", "#41261a", 32)
    # An abstract mirrored veneer indication on the drafting elevation.
    for side in (-1, 1):
        for i in range(10):
            x = 1554 + side * (850 + i * 66)
            d.path(f"M {x} 150 q {side*90} 255 {side*14} 481 t {side*35} 667",
                   "#70472e" if i % 2 else "#613b27", 3)
    chrome_arch(d)
    for x, y, w, h in ((105, 320, 500, 940), (2285, 349, 718, 405),
                       (2235, 772, 768, 250), (635, 1151, 225, 194),
                       (2219, 1151, 220, 194), (929, 707, 1250, 249),
                       (929, 974, 1250, 379)):
        plate(d, x, y, w, h)
    d.label("DECO WATERFALL RADIO", 1554, 68, 42, GOLD, check=True)
    d.label("CA-72", 2708.5, 93, 39, check=True)
    d.label("LADDER FILTER", 1554, 399, 33, GOLD, check=True)
    d.label("PERFORMANCE", 355, 355, 37, GOLD, check=True)
    d.label("LOUDNESS / VCA", 2645, 381, 34, GOLD, check=True)
    d.label("OUTPUT", 2645, 591, 32, GOLD, check=True)
    d.label("FILTER CONTOUR", 1880, 557, 26, GOLD, check=True)
    d.label("MIXER", 1554, 691, 31, GOLD, check=True)
    for i, x in enumerate((1090, 1554, 2018), 1):
        d.label(f"OSCILLATOR {i}", x, 996, 27, GOLD, check=True)
    for x in (1322, 1786):
        d.path(f"M {x} 1020 V 1324", "#715437", 2)
    # Gold fan with the dial as its centre of curvature. Flats remain unlit.
    for a in range(195, 346, 10):
        angle = math.radians(a)
        x, y = math.cos(angle), math.sin(angle)
        d.path(f"M {n(1554+86*x)} {n(275+86*y)} L {n(1554+169*x)} {n(275+119*y)}", GOLD, 2)
    # Unbroken audio route through the left gutter into the crown, then out to the VCA.
    d.lines.append('<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
                   'markerWidth="4" markerHeight="4" orient="auto"><path d="M 0 0 L 10 5 L 0 10 Z" '
                   f'fill="{GOLD}"/></marker></defs>')
    for route in ("M 914 1301 V 923", "M 914 906 V 411 H 1460",
                  "M 1640 356 H 2215 V 381 H 2270", "M 2980 532 V 582"):
        d.path(route, GOLD, 5, marker_end="url(#arrow)")
    d.path("M 2977 734 V 792 H 2663 M 2490 870 H 2170 V 845",
           GOLD, 3, stroke_dasharray="11 10", marker_end="url(#arrow)")
    if standalone:
        d.path("M 2980 737 H 3027 V 1364 H 2832", GOLD, 4, marker_end="url(#arrow)")
        d.label("TO STANDALONE FX", 2712, 1325, 27, GOLD)
    for name, (x, y, caption) in UPPER_POS.items():
        part(d, by_id[name], label="")
        if name in ("phones", "quality_indicator"):
            continue
        cy, size = caption_placement(name, y)
        d.label(caption, x + (80 if name.endswith("_timed") else 0), cy, size, check=True)
    if standalone:
        for name in STANDALONE:
            row = by_id[f"standalone.{name}"]
            part(d, row, label="")
            if name != "tempo":
                x, y = row["pos"]
                d.label({"typing": "TYPE", "midi": "MIDI", "panic": "PANIC"}[name], x, y, 22, check=True)
        d.label("TEMPO", TEMPO_CENTER[0], 148, 23, check=True)


# Rail::keys and Rail::name have different source widths in the two variants.
PLUGIN_RAIL_X = {"prev": 2008, "next": 2108, "save": 2252, "panel": 2394, "global": 2503,
                 "keys": 2612, "lfo": 2712, "arp": 2812}


def rail(d, by_id, top=UPPER, standalone=False, compact=False):
    d.box(0, top, W, RAIL, "#34241c")
    d.path(f"M 25 {top+8} H 3083 M 25 {top+13} H 3083", CHROME, 2)
    labels = {"star": "", "prev": "‹", "next": "›", "name": "", "settings": "SET",
              "save": "SAVE AS"}
    for row in by_id.values():
        if row["surface"] != "rail":
            continue
        name = row["id"].split(".")[1]
        if name == "fx" and not standalone:
            continue
        x, _ = row["pos"]
        _, _, w, h = bounds(row)
        label = labels.get(name, name.upper())
        if name == "name":
            d.glass(262, top + 30, 1582 if standalone else 1682, 50)
            continue
        if not standalone:
            x = PLUGIN_RAIL_X.get(name, x)
        d.box(x - w/2, top + 55 - h/2, w, h, "#4c3528", "#8c6d51", 7)
        d.label(label, x, top + 55, 23, check=True)
    if compact:
        grip(d, W - 20, top + RAIL - 11)


def grip(d, x, y):
    for i in range(3):
        d.path(f"M {x-34+9*i} {y} L {x} {y-34+9*i}", CHROME, 2)


def keys(d, by_id, all_rows):
    # The source uses black-key hit priority and notched light keys. Bounding rectangles
    # overlap by design. Cut the stem back to each adjacent sharp with source clearance.
    entries = [r for r in all_rows if r["id"].startswith("key.")]
    assert len(entries) == 44
    entries.sort(key=lambda r: int(r["id"].split(".")[1]))
    black = [r["kind"] == "black_key" for r in entries]
    for i, row in enumerate(entries):
        a, b, w, h = bounds(row)
        if black[i]:
            continue
        left = entries[i-1]["hit"][2] + 3 if i and black[i-1] else a
        right = entries[i+1]["hit"][0] - 3 if i < 43 and black[i+1] else a+w
        notch = b + h * .66 + 5
        d.path(f"M {n(left)} {n(b)} H {n(right)} V {n(notch)} H {n(a+w)} "
               f"V {n(b+h)} H {n(a)} V {n(notch)} H {n(left)} Z", "#5c422e", 2, INK)
    for i, row in enumerate(entries):
        if black[i]:
            d.box(*bounds(row), "#281d19", "#120f0b", 6)
    for name, label in (("keyboard_range", ""), ("octave_down", "−"), ("octave_up", "+")):
        row = by_id[name]
        part(d, row, label=label, lower=True)


def bay(d, by_id, surface):
    plate(d, 25, 1496, 3058, FULL - 1525)
    plate(d, 28, 1507, 330, 701)
    plate(d, 375, 1507, 2695, 701)
    for row in by_id.values():
        if row["surface"] in ("macro" if surface == "macro" else "wheels",
                              "global" if surface == "macro" else surface):
            if surface == "keys" and row["surface"] == "keys":
                continue
            label = {"velocity_jack": "", "global.voice_field": "", "mod_wheel": "MOD",
                     "note_priority": "PRIORITY"}.get(row["id"], row["label"])
            part(d, row, label=label, lower=True)
            if row["kind"] == "display" and (row["id"].endswith(".readout")
                                               or row["id"].startswith("global.")):
                x, y = row["pos"]
                width = bounds(row)[2]
                if width == 156:
                    seven_segment(d, x, y)
                elif width == 198:
                    seven_segment(d, x, y, cells=4, window_width=width)
    if surface == "keys":
        keys(d, by_id, list(by_id.values()))
    grip(d, W - 12, FULL - 13)


def drawer(d, by_id, font):
    # drawer.rs windows: source search, tags, list and status. The stock drawer is 734 high.
    end = 707
    plate(d, 25, 0, 3058, 734)
    for x, y, w, h in ((63, 51, 687, 47), (63, 110, 687, end-110),
                       (814, 51, 1476, end-51), (2354, 244, 678, end-244)):
        d.glass(x, y, w, h)
    for text, x in (("FIND", 406.5), ("PRESETS", 1552), ("PRESET", 2603)):
        d.label(text, x, 31, 26)
    for row in by_id.values():
        if row["surface"] != "presets" or row["id"] in ("presets.search", "presets.update"):
            continue
        x, y = row["pos"]
        if row["kind"] == "tab":
            dots(d, row["label"], x, y-1496, font, pitch=4)
        else:
            part(d, row, y_offset=-1496, lower=True)
    # Illustrative live strings within the source column groups.
    dots(d, "SEARCH", 193, 74.5, font, pitch=4.5)
    for i, text in enumerate(("BASS", "LEAD", "PAD")):
        dots(d, text, 165, 134 + 36*i, font, pitch=4)
    for i, text in enumerate(("LOW BRASS", "GOLD REED", "SOFT TRIANGLE")):
        dots(d, text, 1133, 106 + i*36, font, pitch=4)
        dots(d, "FACTORY", 1570, 106 + i*36, font, pitch=4)
    dots(d, "SELECT A PRESET", 2575, 272, font, pitch=4)


def fx_browser(d, by_id, font):
    plate(d, 25, 0, 3058, 734)
    for row in by_id.values():
        if row["surface"] == "fx":
            part(d, row, y_offset=-1496, lower=True)
    # Slot 2, with list_rect() anchored below its aperture and clamped at the lower-bay edge.
    x, y, w, h = 1005.625, 170, 1480, 540
    plate(d, x, y, w, h)
    d.glass(x+20, y+20, w-40, h-40)
    for row, cells in enumerate((
        ("FIND", "NAME", "MAKER", "TYPE"),
        ("NAME", "MAKER", "TYPE", "RECENT"),
        ("ROOM", "EXAMPLE", "REVERB", "CLAP"),
        ("TAPE DELAY", "EXAMPLE", "DELAY", "VST3"),
    )):
        for text, center in zip(cells, (x+183, x+700, x+1060, x+1285)):
            dots(d, text, center, y+50+row*40, font, pitch=4)


def settings(d, by_id):
    plate(d, 25, 116, 3058, 734)
    rail(d, by_id, top=0)
    # editor::settings_menu_corner: right edge of the key plus a six-unit gap below it.
    # The source fits groups into columns at run time. This is an expanded plugin example.
    x, y, w = 1835, 92, 1220
    plate(d, x, y, w, 629)
    d.label("SETTINGS · CA-72", x + w/2, y + 40, 30, GOLD)
    groups = (
        (("LOOK", ["REALISTIC", "CLASSIC"]),
         ("LETTERING", ["STANDARD", "LARGE"]),
         ("TICKS & TITLES", ["STANDARD", "QUIET"]),
         ("FREQUENCY DIALS", ["SEMITONES", "HARDWARE"])),
        (("WINDOW", ["SIZE…", "WHAT'S NEW…", "HOVER CABLES: OFF"]),
         ("MOD WHEEL SOURCE", ["CC 1…"]),
         ("MPE", ["INPUT & TIMBRE…"])),
    )
    for i, column in enumerate(groups):
        cy = y + 95
        cx = x + (i + 0.5) * w / 2
        for heading, items in column:
            d.label(heading, cx, cy, 25, GOLD)
            cy += 35
            for item in items:
                d.label(item, cx, cy, 25)
                cy += 35
            cy += 18
    d.path(f"M {x+w/2} {y+75} v 483", "#564239", 2)


def studies(d, font):
    d.box(0, 0, W, d.height, ENAMEL)
    d.label("PARTS AND DISPLAY STATES", 1554, 72, 40, GOLD)
    for x, text in ((550, "DOT MATRIX / LIVE PRESET"), (1554, "SEVEN SEGMENT / LIVE VALUE"),
                    (2558, "QUALITY / HIDDEN")):
        d.label(text, x, 173, 32)
    d.glass(250, 221, 600, 68)
    dots(d, "GOLDEN REED", 550, 255, font)
    d.glass(1476, 213, 156, 84)
    seven_segment(d, 1554, 255, "123")
    d.box(2500, 213, 116, 84, "#17100d", "#684b34", 9)
    d.label("PHONES / DORMANT", 2558, 369, 32)
    d.circle(2558, 448, 34, "#554638", "#806954", 2)
    d.circle(2558, 448, 17, "#160e0b")
    # Same elevation and one projected side section of the key in both hinge states.
    for x, pressed in ((550, False), (1554, True)):
        d.label("KEY / DEPRESSED" if pressed else "KEY / RELEASED", x, 369, 32)
        nose = 487 if pressed else 463
        d.path(f"M {x-240} 453 L {x+220} {nose} l 18 18 H {x-240} Z", "#755943", 4, INK)
        d.circle(x-222, 463, 8, OXBLOOD)
        d.path(f"M {x-240} 522 H {x+238}", CHROME, 2)


def compare(stock, rows, official):
    keys = ("id", "label", "kind", "param", "surface", "element", "states")
    assert [{k: r[k] for k in keys} for r in stock] == [
        {k: r[k] for k in keys} for r in rows
    ]
    ids = [r["id"] for r in rows]
    elements = [r["element"] for r in rows]
    params = [p for r in rows for p in r["param"]]
    assert len(ids) == len(set(ids)) == len(set(elements))
    assert len(params) == len(set(params))
    assert all(r["label"] and r["states"] and r["element"] for r in rows)
    assert set(UPPER_POS) == {r["id"] for r in rows if r["surface"] == "upper"}
    assert set(UPPER_POS) == {r["param"] for r in official["control"]} | set(FIXTURES.values()) | {"phones"}
    for src, theme in zip(stock, rows):
        x, y, r, b = theme["hit"]
        cx, cy = theme["pos"]
        assert 0 <= x < cx < r <= W and 0 <= y < cy < b <= FULL, theme
        assert all(a + 1e-8 >= b for a, b in zip(bounds(theme)[2:], bounds(src)[2:])), theme
    upper_rows = [r for r in rows if r["surface"] == "upper"]
    for a, b in combinations(upper_rows, 2):
        x, y, r, btm = a["hit"]
        ax, ay, ar, ab = b["hit"]
        assert max(x, ax) >= min(r, ar) or max(y, ay) >= min(btm, ab), (a["id"], b["id"])
    print(f"Snapshot comparison: {len(ids)} placements, {len(params)} unique mapped parameters, "
          f"{sum(not r['param'] for r in rows)} non-parameter rows. Zero missing, extra or duplicate.")
    print(f"All {len(upper_rows)} upper rectangles are pairwise disjoint. All {len(ids)} bounds "
          "contain their centre and preserve both snapshot dimensions.")
    print(f"Official layout has {len(official['control'])} control IDs. Exact upper ID match "
          "after adding five fixtures.")
    print("Surface counts:", ", ".join(f"{k}={v}" for k, v in sorted(
        Counter(r["surface"] for r in rows).items())))
    table = []
    for source, theme in zip(stock, rows):
        if source["surface"] != "upper":
            continue
        official_pos = next((i["at"] for i in official["control"] if i["param"] == source["id"]), None)
        if official_pos:
            official_pos = pair(official_pos, 130)
        else:
            field = next((key for key, val in FIXTURES.items() if val == source["id"]), source["id"])
            official_pos = pair(official["fixtures"][field][:2], 130)
        table.append(f"{source['id']}\t{n(official_pos[0])},{n(official_pos[1])}\t"
                     f"{n(source['pos'][0])},{n(source['pos'][1])}\t"
                     f"{n(theme['pos'][0])},{n(theme['pos'][1])}\t"
                     f"{n(bounds(theme)[2])}×{n(bounds(theme)[3])}")
    (DESIGN / "upper-placement.tsv").write_text(
        "id\tstock source centre\tsnapshot centre\tDeco centre\tDeco box\n" + "\n".join(table) + "\n")


def caption_clearance(d):
    cap_height = lambda bounds: bounds[3] - bounds[1]
    minimum = float("inf")
    for (lhs, a), (rhs, b) in combinations(d.captions, 2):
        dx = max(a[0] - b[2], b[0] - a[2], 0)
        dy = max(a[1] - b[3], b[1] - a[3], 0)
        ratio = math.hypot(dx, dy) / min(cap_height(a), cap_height(b))
        if ratio < minimum:
            minimum, names = ratio, (lhs, rhs)
    assert minimum >= 0.5, (minimum, names)
    print(f"{d.title}: {len(d.captions)} measured captions, smallest edge gap "
          f"{minimum:.2f}× the shorter ink height ({names[0]} / {names[1]}).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("materials_source", type=Path)
    args = parser.parse_args()
    snapshot = args.snapshot.read_bytes()
    assert sha256(snapshot).hexdigest() == SOURCE_SHA
    stock = tomllib.loads(snapshot.decode())
    official = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
    font = stock_dot_rows(args.materials_source)
    controls = place(stock["controls"])
    compare(stock["controls"], controls, official)
    write_manifest(stock["excluded"], controls)
    write_layout(official)
    by_id = {row["id"]: row for row in controls}
    for filename, width, height, surface, standalone in (
        ("default.svg", 1380, FULL, "global", False),
        ("minimum.svg", 860, FULL, "global", False),
        ("compact.svg", 1380, UPPER+RAIL, None, False),
        ("fitted-1080.svg", 1204, FULL, "global", False),
        ("standalone.svg", 1380, FULL, "fx", True),
    ):
        drawing = Drawing(f"Deco Waterfall Radio — {filename.removesuffix('.svg')}", W, height, width)
        upper(drawing, by_id, standalone)
        rail(drawing, by_id, standalone=standalone, compact=surface is None)
        if surface:
            bay(drawing, by_id, surface)
        if filename == "default.svg":
            caption_clearance(drawing)
        if filename == "standalone.svg":
            caption_clearance(drawing)
        drawing.write(filename)
    for standalone in (False, True):
        d = Drawing("Compact preset rail", W, RAIL)
        rail(d, by_id, top=0, standalone=standalone, compact=True)
        d.write("rail-fx.svg" if standalone else "rail.svg")
    for surface in ("keys", "arp", "exp", "lfo", "macro"):
        d = Drawing(f"{surface.upper()} bay at stock width", W, FULL-1496)
        d.lines.append('<g transform="translate(0 -1496)">')
        bay(d, by_id, surface)
        d.lines.append("</g>")
        d.write(f"bay-{surface}.svg")
    d = Drawing("Standalone FX pins at stock width", W, 370)
    plate(d, 25, 0, 3058, 370)
    for row in controls:
        if row["surface"] in ("fx", "fx_pins"):
            label = "…" if row["id"].endswith(".menu") else (
                "" if row["surface"] == "fx_pins" else row["label"]
            )
            part(d, row, label=label, y_offset=-1496, lower=True)
    d.write("bay-fx-pins.svg")
    for name, draw in (
        ("overlay-presets", lambda d: drawer(d, by_id, font)),
        ("overlay-fx-browser", lambda d: fx_browser(d, by_id, font)),
        ("overlay-settings", lambda d: settings(d, by_id)),
        ("parts-and-states", lambda d: studies(d, font)),
    ):
        d = Drawing(name.replace("-", " "), W, 850 if name == "overlay-settings" else 734)
        draw(d)
        d.write(f"{name}.svg")


if __name__ == "__main__":
    main()
