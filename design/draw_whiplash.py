#!/usr/bin/env python3
"""Replay Whiplash's vector drawings from the synchronized CA-72 planning snapshot.

Run on the draft Mac from the repository root with Python 3.11+ and Pillow.
The snapshot provides planning coordinates and state names. Rust remains the
authority for behavior, editor hit resolution, and the final completeness gate.
"""
import argparse
import collections
import functools
import html
import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import ImageFont

W, H, RAIL = 3108, 1775, 1041
PANEL = Path("crates/ca72-panel/src")
PLUGIN = Path("crates/ca72-plugin/src")
INK, BRONZE, EDGE, AMBER = "#f2e0ba", "#8e6840", "#ca9c61", "#ffb956"
DARK = "#1c1412"
DEFS = """
<defs>
 <linearGradient id="walnut" x2=".18" y2="1"><stop stop-color="#503526"/><stop offset=".48" stop-color="#342118"/><stop offset="1" stop-color="#211613"/></linearGradient>
 <linearGradient id="rim" x2="0" y2="1"><stop stop-color="#785234"/><stop offset=".32" stop-color="#442c1d"/><stop offset="1" stop-color="#281b15"/></linearGradient>
 <linearGradient id="metal" x2=".27" y2="1"><stop stop-color="#ba8c54"/><stop offset=".22" stop-color="#64462e"/><stop offset=".64" stop-color="#402b22"/><stop offset="1" stop-color="#795535"/></linearGradient>
 <radialGradient id="opal" cx=".32" cy=".24" r=".85"><stop stop-color="#e2e2c5"/><stop offset=".24" stop-color="#b3c7ac"/><stop offset=".69" stop-color="#789287"/><stop offset=".89" stop-color="#aaa784"/><stop offset="1" stop-color="#505d52"/></radialGradient>
 <linearGradient id="light-key" x2="0" y2="1"><stop stop-color="#998465"/><stop offset=".22" stop-color="#e0cdaf"/><stop offset=".96" stop-color="#efddbb"/><stop offset="1" stop-color="#ab9879"/></linearGradient>
 <linearGradient id="dark-key" x2="0" y2="1"><stop stop-color="#181415"/><stop offset=".27" stop-color="#423331"/><stop offset=".95" stop-color="#332324"/><stop offset="1" stop-color="#131112"/></linearGradient>
 <radialGradient id="dapple"><stop stop-color="#d8a76d" stop-opacity=".19"/><stop offset="1" stop-color="#d8a76d" stop-opacity="0"/></radialGradient>
</defs>
"""
UPPER_LABELS = {
    "a440": "A-440", "contour_amount": "CONTOUR AMT", "cutoff": "CUTOFF",
    "ext_on": "ON", "ext_volume": "EXT INPUT", "feedback": "FEEDBACK",
    "filter_attack": "ATTACK", "filter_decay": "DECAY", "filter_sustain": "SUSTAIN",
    "filter_mode": "MODE", "filter_poles": "POLES", "filter_mod": "FILTER MOD",
    "keyboard_control_1": "KEY TRACK 1", "keyboard_control_2": "KEY TRACK 2",
    "loudness_attack": "ATTACK", "loudness_decay": "DECAY", "loudness_sustain": "SUSTAIN",
    "main_output": "MAIN ON", "mod_mix": "MOD MIX", "noise_on": "ON",
    "noise_type": "WHITE / PINK", "noise_volume": "NOISE", "osc3_control": "OSC 3 CONTROL",
    "osc_mod": "OSC MOD", "power_lamp": "", "quality": "QUALITY",
    "quality_indicator": "", "volume": "VOLUME",
}
UPPER_POS = {
    "noise_type": (774, 663), "osc3_control": (287, 690), "feedback": (1375, 456),
    "overload": (1375, 739), "cutoff": (1574, 211), "emphasis": (1788, 211),
    "contour_amount": (2002, 211), "filter_mode": (1574, 408),
    "filter_poles": (1788, 408), "filter_mod": (2002, 408),
    "keyboard_control_1": (1788, 536), "keyboard_control_2": (2002, 536),
    "filter_attack": (1574, 710), "filter_decay": (1788, 710),
    "filter_sustain": (2002, 710), "loudness_attack": (2258, 407),
    "loudness_decay": (2480, 407), "loudness_sustain": (2370, 710),
    "volume": (2727, 211), "main_output": (2925, 211), "a440": (2925, 368),
    "phones": (2915, 618), "quality": (2660, 793), "quality_indicator": (2770, 793),
    "power": (2946, 793), "power_lamp": (3030, 793),
    "tune": (190, 807), "glide": (410, 807), "mod_mix": (638, 807), "osc_mod": (832, 807),
}
for n in range(1, 4):
    y = 226 + 177 * (n - 1)
    for key, x, label, dy in (
        ("range", 166, "RANGE", 0), ("frequency", 397, "FREQUENCY", 0),
        ("waveform", 631, "WAVEFORM", 0), ("timed", 166, "TIMED", 84),
        ("shape_mod", 631, "MOD", 84),
    ):
        UPPER_POS[f"osc{n}_{key}"] = (x, y + dy)
        UPPER_LABELS[f"osc{n}_{key}"] = label
for i, key in enumerate(("osc1", "osc2", "osc3", "noise", "ext")):
    y = 213 + 132 * i
    UPPER_POS[f"{key}_volume"] = (1010, y)
    UPPER_POS[f"{key}_on"] = (1204, y)
    if i < 3:
        UPPER_LABELS[f"{key}_volume"] = f"OSC {i + 1}"
        UPPER_LABELS[f"{key}_on"] = "ON"
DORMANT = {"phones", "osc1_shape_mod", "osc2_shape_mod", "osc3_shape_mod", "osc2_timed", "osc3_timed"}
PLUGIN_RAIL_SHIFT = {"rail.prev", "rail.next", "rail.save", "rail.panel", "rail.global", "rail.keys", "rail.lfo", "rail.arp"}
RAIL_LABELS = {"rail.prev": "<", "rail.next": ">", "rail.star": "☆", "rail.settings": "⚙"}
GROUPS = ("SOURCES", "MIXER", "FILTER", "AMP", "OUTPUT")
GROUP_X = (475, 1135, 1770, 2357, 2818)
# A single cut line with restrained entry strokes for the section initials.
INITIALS = {
    "S": "M 30 6 C 7 -4 -5 13 14 20 C 36 27 26 43 7 39 Q 1 38 1 33",
    "M": "M 1 39 Q 7 35 9 4 L 26 31 L 43 4 L 48 39 M 42 39 H 54",
    "F": "M 2 40 H 18 M 9 40 Q 11 22 12 4 H 36 Q 42 5 40 12 M 11 21 H 31",
    "A": "M 1 39 Q 10 28 22 3 Q 28 24 41 39 M 11 27 Q 23 22 32 27 M 32 39 H 47",
    "O": "M 36 7 C 23 -4 1 8 4 26 C 6 45 35 45 41 23 C 43 13 38 3 22 3",
}


def attrs(**values):
    return " ".join(f'{k.replace("_", "-")}="{html.escape(str(v), quote=True)}"' for k, v in values.items())


def rect(x, y, w, h, fill, **style):
    return f"<rect {attrs(x=x, y=y, width=w, height=h, fill=fill, **style)}/>"


def ellipse(x, y, rx, ry, fill, **style):
    return f"<ellipse {attrs(cx=x, cy=y, rx=rx, ry=ry, fill=fill, **style)}/>"


def path(d, fill="none", **style):
    return f"<path {attrs(d=d, fill=fill, **style)}/>"


def group(body, name, id=None):
    tag = f' id="{html.escape(id)}"' if id else ""
    return f"<g{tag}><title>{html.escape(name)}</title>{body}</g>"


@functools.lru_cache
def metrics(label, size, serif):
    font_file = "/System/Library/Fonts/Times.ttc" if serif else "/System/Library/Fonts/Helvetica.ttc"
    font = ImageFont.truetype(font_file, size * 8)
    return tuple(n / 8 for n in font.getbbox(label, anchor="ms"))


class Drawing:
    def __init__(self, title, height=H, ymin=0):
        self.title, self.height, self.ymin = title, height, ymin
        self.captions = []

    def text(self, x, y, label, size=30, ink=INK, serif=False, track=False):
        if not label:
            return ""
        left, top, right, bottom = metrics(label, size, serif)
        baseline = y - (top + bottom) / 2
        if track:
            cap = -metrics("H", size, serif)[1]
            self.captions.append((label, x + left, baseline + top, x + right, baseline + bottom, cap))
        family = "Times" if serif else "Helvetica"
        return f"<text {attrs(x=x, y=baseline, text_anchor='middle', font_family=family, font_size=size, fill=ink)}>{html.escape(label)}</text>"

    def occlude(self, x, y, w, h):
        self.captions = [c for c in self.captions
                         if c[3] <= x or c[1] >= x+w or c[4] <= y or c[2] >= y+h]

    def caption_check(self):
        min_ratio = float("inf")
        pair = None
        for i, a in enumerate(self.captions):
            for b in self.captions[i + 1:]:
                dx = max(a[1] - b[3], b[1] - a[3], 0)
                dy = max(a[2] - b[4], b[2] - a[4], 0)
                ratio = (dx * dx + dy * dy) ** 0.5 / max(a[5], b[5])
                if ratio < min_ratio:
                    min_ratio, pair = ratio, (a[0], b[0])
        assert min_ratio >= 0.5, (self.title, min_ratio, pair)
        return f"{min_ratio:.2f} cap heights {pair}" if pair else "fewer than two tracked captions"

    def write(self, out, name, drawing, width=1380, band=None):
        band_height = 94 if band else 0
        height = self.height + band_height
        if band:
            y = self.ymin + self.height
            drawing += rect(0, y, W, band_height, "#1c1512")
            drawing += self.text(W / 2, y + 45, band, 34)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{round(width * height / W)}" viewBox="0 {self.ymin} {W} {height}">\n'
        drawing = drawing.replace("><g ", ">\n<g ")
        svg += f"<title>{html.escape(self.title)}</title>{DEFS}\n{drawing}\n</svg>\n"
        ET.fromstring(svg)
        (out / f"{name}.svg").write_text(svg)


def face(y, height):
    art = rect(0, y, W, height, "url(#rim)")
    art += rect(24, y + 10, W - 48, height - 20, "url(#walnut)", rx=22, stroke=BRONZE, stroke_width=2)
    for x, rel, rx, ry in ((110, .05, 200, 94), (680, .09, 490, 86), (1530, .06, 460, 70), (3000, .72, 160, 260)):
        art += ellipse(x, y + height * rel, rx, ry, "url(#dapple)")
    return art


def glass(x, y, w, h):
    return rect(x, y, w, h, "#191311", rx=7, stroke=BRONZE, stroke_width=3) + path(
        f"M {x+9} {y+6} H {x+w-9}", stroke="#765335", stroke_width=2, opacity=".6"
    )


def stem(d):
    route = ("M 136 118 C 276 122 357 76 475 95 C 605 119 712 126 810 116 "
             "S 1012 113 1135 105 S 1336 82 1456 92 S 1621 109 1770 115 "
             "S 1975 117 2117 105 S 2280 87 2357 93 S 2482 94 2576 99 "
             "S 2712 111 2818 109 S 2937 105 2992 91")
    body = path(route, stroke="#201511", stroke_width=15, stroke_linecap="round")
    body += path(route, stroke=BRONZE, stroke_width=10, stroke_linecap="round")
    body += path(route, stroke=EDGE, stroke_width=2.5, stroke_linecap="round")
    for x, y, caption in zip(GROUP_X, (95, 105, 115, 93, 109), GROUPS):
        body += path(f"M {x} {y} q 32 -6 34 -25 q 28 -12 43 3 q -17 18 -43 0", BRONZE, stroke=EDGE, stroke_width=2)
        advance = metrics(caption, 52, True)[2] - metrics(caption, 52, True)[0]
        offset = x - advance / 2
        body += f'<g transform="translate({offset} 32)">'
        body += path(INITIALS[caption[0]], stroke=INK, stroke_width=4.3, stroke_linecap="round", stroke_linejoin="round")
        body += "</g>"
        body += d.text(x+22, 51, caption[1:], 52, serif=True, track=True)
    for x, y in ((810, 116), (1456, 92), (2117, 105), (2576, 99), (2992, 91)):
        body += path(f"M {x-17} {y-10} l 20 8 l -17 12 z", EDGE)
    return group(body, "Bronze audio stem • Sources → Mixer → Filter → Amp → Output", "audio-stem")


def bounds(control, rail="fx"):
    x, y = control["pos"]
    l, t, r, b = control["hit"]
    tx, ty = x, y
    if control["surface"] == "upper":
        tx, ty = UPPER_POS.get(control["id"], (x, y))
        if control["id"] == "quality":
            l, t, r, b = x-58, y-64, x+28, y+64
        elif control["id"] in STOCK_ROCKERS:
            w, h = STOCK_ROCKERS[control["id"]]
            l, t, r, b = x-w/2, y-h/2, x+w/2, y+h/2
    elif control["surface"] == "wheels":
        if control["id"] in {"pitch_wheel", "mod_wheel"}:
            l, t, r, b = x-63, y-138.25, x+63, y+138.25
            tx, ty = (114 if control["id"] == "pitch_wheel" else 253), 1600
        elif control["id"] == "note_priority":
            l, t, r, b = x-60, y-44, x+64, y+48
    elif rail == "plugin" and control["surface"] == "rail":
        if control["id"] in PLUGIN_RAIL_SHIFT:
            tx += 100
        if control["id"] == "rail.name":
            tx += 50
            r += 50
            l -= 50
    return (l + tx - x, t + ty - y, r + tx - x, b + ty - y)


def hardware(d, c, rail="fx", pressed=False, act=False, label=True, plate_only=False):
    key, kind = c["id"], c["kind"]
    l, t, r, b = bounds(c, rail)
    x, y = (l + r) / 2, (t + b) / 2
    w, h = r - l, b - t
    caption = UPPER_LABELS.get(key, c["label"]) if c["surface"] == "upper" else c["label"]
    caption = RAIL_LABELS.get(key, caption)
    if c["surface"] == "wheels":
        caption = {"glide_on": "GLIDE", "decay_on": "DECAY", "note_priority": "PRIORITY",
                   "pitch_wheel": "PITCH", "mod_wheel": "MOD", "velocity_jack": "VELOCITY"}.get(key, caption)
        if kind == "lamp":
            caption = ""
    if c["surface"] == "lfo":
        caption = re.sub(r"^LFO [1-4] ", "", caption).split(" (")[0]
    if c["surface"] == "global":
        caption = caption.split(" (")[0]
        if kind == "display" and key != "global.voice_field":
            caption = ""
    if c["surface"] in {"macro", "exp", "fx_pins"} and kind == "display":
        caption = ""
    if c["surface"] == "fx_pins":
        caption = "⌄" if key.endswith(".menu") else ""
    if c["surface"] == "fx":
        caption = "LOCK" if key == "fx.lock" else "ON" if kind == "tab" else ""
    if kind in {"knob", "selector"}:
        rad = min(w, h) * .39
        art = ellipse(x, y+3, rad+4, rad+6, "#1c110e")
        art += ellipse(x, y, rad, rad, "url(#metal)", stroke=EDGE, stroke_width=2)
        art += ellipse(x, y-2, rad*.72, rad*.72, "url(#opal)", stroke="#a28d67", stroke_width=2)
        if kind == "knob":
            for index, dx in enumerate((-.72, -.44, 0, .44, .72)):
                tick_x = x + rad * dx
                tick_y = y + rad * (1.11 if index in (0, 4) else 1.34)
                art += path(f"M {tick_x} {tick_y} l {dx*5} 5", stroke="#b89972", stroke_width=2)
        if act:
            art += path(f"M {x} {y-rad*.86} v {rad*.37}", stroke=INK, stroke_width=5)
    elif kind in {"display", "field"}:
        art = glass(l, t, w, h)
        if kind == "display":
            caption = ""
    elif kind in {"lamp", "jack"}:
        rad = min(w, h) * .42
        art = ellipse(x, y, rad, rad, "url(#metal)", stroke=BRONZE, stroke_width=2)
        art += ellipse(x, y, rad*.72, rad*.72, "url(#opal)" if kind == "lamp" else "#130d0c")
        if kind == "lamp" and act:
            art += ellipse(x-2, y-3, rad*.36, rad*.36, AMBER)
    elif kind == "wheel":
        art = rect(l+10, t+5, w-20, h-10, "#1a1010", rx=16, stroke=BRONZE, stroke_width=3)
        art += rect(l+17, t+11, w-34, h-22, "url(#metal)", rx=13)
        for yy in range(round(t+25), round(b-15), 16):
            art += path(f"M {l+23} {yy} H {r-23}", stroke="#3c2820", stroke_width=3)
    elif kind in {"white_key", "black_key"}:
        art = key_cap(c, (l, t, r, b), pressed)
        caption = ""
    elif kind == "toggle":
        if key == "quality":
            x, y = UPPER_POS[key]
        rad = min(w, h)*.29
        art = ellipse(x, y, rad, rad, "url(#metal)", stroke=BRONZE, stroke_width=3)
        tip = 13 if pressed else -13
        art += path(f"M {x} {y} l 0 {tip}", stroke=EDGE, stroke_width=13, stroke_linecap="round")
        art += ellipse(x, y+tip, 6, 6, INK)
    elif kind == "grip":
        art = "".join(path(f"M {r-i} {b-6} L {r-6} {b-i}", stroke=EDGE, stroke_width=2) for i in (14, 25, 36))
        caption = ""
    else:
        inset = 5
        rise = 5 if pressed else 0
        art = rect(l+inset, t+inset, w-2*inset, h-2*inset, DARK, rx=7, stroke=BRONZE, stroke_width=2)
        fill = "url(#metal)" if not pressed else "#795536"
        art += rect(l+inset+3, t+inset+rise+1, w-2*inset-6, h-2*inset-7, fill, rx=5)
    if plate_only and kind not in {"display", "lamp", "jack", "grip"}:
        art = ""
        if kind in {"tab", "button", "switch", "wheel"}:
            art = rect(l+5, t+5, w-10, h-10, DARK, rx=7, stroke=BRONZE, stroke_width=2)
        if kind in {"button", "tab"}:
            caption = ""
    if label and caption:
        inside = kind in {"button", "tab", "field"}
        size = 30 if c["surface"] == "upper" else 28
        if inside or c["surface"] == "rail":
            size = min(size, 26)
            while size > 16 and metrics(caption, size, False)[2] - metrics(caption, size, False)[0] > w - 15:
                size -= 1
        anchor = y - 3 if inside else t - 16
        if key in {"pitch_wheel", "mod_wheel"}:
            anchor = b + 14
        if key == "velocity_jack":
            x -= 1
            anchor = y - 44
        if key in {"osc3_control", "noise_type"}:
            anchor = y
            x += 128 if key == "osc3_control" else 0
            if key == "noise_type":
                anchor = 664
                x = 849
                size = 22
        if key == "quality":
            anchor = b + 20
        if key == "power":
            anchor = y
            x -= 69
        if c["surface"] == "lfo" and kind not in {"button", "tab"}:
            size = 25
            if key.endswith(("_rate", "_phase", "_fade", "_waveform")):
                anchor = b + 14
        art += d.text(x, anchor, caption, size, track=True)
    return group(art, c["label"], key)


def key_cap(c, box, pressed):
    l, t, r, b = box
    # Model travel in projection and a revealed lip in the state drawing.
    lip = rect(l, b-10, r-l, 10, "#211611", rx=2) if pressed else ""
    b -= 8 if pressed else 0
    if c["kind"] == "black_key":
        return lip + rect(l, t+3, r-l, b-t-3, "url(#dark-key)", rx=5, stroke="#1e1111", stroke_width=2)
    if c["id"].startswith("key."):
        n = int(c["id"].split(".")[1])
        neighbours = KEY_CONTROLS
        prev, nxt = neighbours.get(n-1), neighbours.get(n+1)
        sl = prev["hit"][2]+3 if prev and prev["kind"] == "black_key" else l
        sr = nxt["hit"][0]-3 if nxt and nxt["kind"] == "black_key" else r
        notch = 1526.96
    else:
        sl, sr, notch = l+5, r-8, t+(b-t)*.55
    return lip + path(f"M {sl} {t} H {sr} V {notch} H {r} V {b} H {l} V {notch} H {sl} Z",
                      "url(#light-key)", stroke="#251913", stroke_width=2)


def font_rows(source):
    text = source.read_text()
    block = text.split("const ASCII:", 1)[1].split("];", 1)[1].split("\n    ];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9A-F]{2},?\s*){7})\]", block)
    assert len(rows) == 95, len(rows)
    glyphs = {chr(i + 32): tuple(int(x, 16) for x in re.findall(r"0x[0-9A-F]{2}", row))
              for i, row in enumerate(rows)}
    descending = text.split("const DESCENDING:", 1)[1].split("\n    ];", 1)[0]
    for letter, row in re.findall(r"\('([a-z])', \[([^]]+)\]\)", descending):
        glyphs[letter] = tuple(int(x, 16) for x in re.findall(r"0x[0-9A-F]{2}", row))
    return glyphs


def dots(text, x, y, pitch=4, ink=AMBER):
    dots_out = []
    for i, letter in enumerate(text):
        for row, bits in enumerate(GLYPHS[letter]):
            for col in range(5):
                if bits >> (4-col) & 1:
                    dots_out.append(ellipse(x+(i*6+col)*pitch, y+row*pitch, pitch*.36, pitch*.36, ink))
    return group("".join(dots_out), text)


def seven(text, x, y):
    pitch, ch = 44, 84*.64
    cw, t = pitch*.68, pitch*.19
    hx, y1, y2, y3, y4 = t/2+1.3, t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
    segments = {
        "a": (hx, 0, cw-2*hx, t), "g": (hx, ch/2-t/2, cw-2*hx, t), "d": (hx, ch-t, cw-2*hx, t),
        "f": (0, y1, t, y2-y1), "b": (cw-t, y1, t, y2-y1),
        "e": (0, y3, t, y4-y3), "c": (cw-t, y3, t, y4-y3),
    }
    return "".join(
        f'<g transform="translate({x+i*pitch} {y}) skewX(-7)">'
        + "".join(rect(*box, AMBER if k in SEGS[c] else "#433029", rx=t/2) for k, box in segments.items())
        + "</g>" for i, c in enumerate(text)
    )


def devices(d, cs, rail="fx", **state):
    return "".join(hardware(d, c, rail, **state) for c in cs)


def upper(d, plate_only=False):
    artwork = face(0, 925) + stem(d)
    for x in (905, 1473, 2128, 2573):
        artwork += path(f"M {x} 138 v 606", stroke=BRONZE, stroke_width=2, opacity=".58")
    for x0, x1, y, text in ((76, 870, 888, "PITCH & MODULATION"), (1516, 2058, 584, "FILTER CONTOUR"),
                             (2174, 2519, 291, "LOUDNESS CONTOUR")):
        artwork += path(f"M {x0} {y+21} H {x1}", stroke=BRONZE, stroke_width=2)
        artwork += d.text((x0+x1)/2, y, text, 32, ink=EDGE, track=True)
    for i, y in enumerate((226, 403, 580), start=1):
        artwork += d.text(63, y, f"OSC {i}", 24, ink=EDGE, track=True)
    artwork += d.text(2820, 531, "Whiplash", 69, serif=True, track=True)
    artwork += path("M 2676 553 c 62 18 207 20 285 0", stroke=EDGE, stroke_width=3)
    artwork += d.text(2820, 605, "CA-72", 31, track=True)
    return artwork + devices(d, [c for c in SURFACES["upper"] if c["id"] not in DORMANT],
                              plate_only=plate_only)


def rail(d, variant):
    artwork = face(925, 116)
    return artwork + devices(d, [c for c in SURFACES["rail"] if variant == "fx" or c["id"] != "rail.fx"], variant)


def page(d, name, footer="wheels"):
    area = face(RAIL, H-RAIL)
    if name in {"arp", "fx", "fx_pins"}:
        depth = {"arp": 265, "fx": 170, "fx_pins": 370}[name]
        area = page(d, "global")
        d.occlude(398, RAIL, 2682, depth+16)
        area += rect(398, RAIL, 2682, depth+16, "#160e0c", opacity=".72")
        area += rect(398, RAIL, 2682, depth, "#39251c", stroke=BRONZE, stroke_width=3)
    if name == "global":
        for x, title in ((678, "VOICES"), (1771, "STEREO"), (2788, "OUTPUT")):
            area += d.text(x, 1074, title, 34, ink=EDGE, track=True)
        for x in (1006, 2465):
            area += path(f"M {x} 1090 v 615", stroke=BRONZE, stroke_width=2)
    if name == "lfo":
        for x in (1056, 1733, 2411):
            area += path(f"M {x} 1058 v 687", stroke=BRONZE, stroke_width=2)
        for i, x in enumerate((604, 1281, 1959, 2636), start=1):
            area += d.text(x, 1051, f"LFO {i}", 24, ink=EDGE, track=True)
    if name == "exp":
        for x, title in ((536, "INPUT"), (1310, "PRESSURE"), (2503, "TIMBRE"), (1056, "VELOCITY")):
            area += d.text(x, 1074 if title != "VELOCITY" else 1385, title, 34, ink=EDGE, track=True)
    if name in {"fx", "fx_pins"}:
        for index, c in enumerate(c for c in SURFACES["fx"] if c["id"].endswith(".name")):
            area += d.text(c["pos"][0], 1070, f"FX {index+1}", 28, ink=EDGE, track=True)
    if name == "arp":
        area += d.text(555, 1080, "ARP", 34, ink=EDGE, track=True)
        area += d.text(1114, 1080, "DIRECTION", 34, ink=EDGE, track=True)
    controls = list(SURFACES[name])
    if name == "fx_pins":
        controls = SURFACES["fx"] + controls
    if name == "keys":
        controls.sort(key=lambda c: c["kind"] == "black_key")
    if name != footer and name not in {"arp", "fx", "fx_pins"}:
        controls = SURFACES[footer] + controls
    area += devices(d, controls)
    return area


def key_button(d, x, y, w, h, label):
    return rect(x-w/2, y-h/2, w, h, "url(#metal)", rx=6, stroke=BRONZE, stroke_width=2) + d.text(x, y, label, 26, track=True)


def preset_drawer(d, state):
    y = RAIL
    art = face(y, H-y)
    for x, cap in ((63, "FIND"), (814, "PRESETS"), (2354, "PRESET")):
        art += d.text(x+103, y+30, cap, 30, ink=EDGE)
    for x, yy, w, h in ((63, 51, 687, 47), (63, 110, 687, 597), (814, 51, 1476, 656), (2354, 244, 678, 463)):
        art += glass(x, y+yy, w, h)
    art += dots("Search presets", 77, y+62, 4.5, "#ab7b45")
    for i, cap in enumerate(("RENAME", "TAGS", "DELETE", "REVERT", "SAVE AS", "RESTORE", "MIDI LEARN", "CLOSE")):
        art += key_button(d, (2422, 2603, 2784, 2965)[i%4], y+(99, 197)[i//4], 164, 61, cap)
    if state == "midi":
        art += dots("MIDI LEARN", 824, y+57)
        for i, row in enumerate(("CUTOFF                 CC 74   REMOVE", "EMPHASIS               LEARN", "GLIDE                  LEARN")):
            art += dots(row, 824, y+97+i*36)
        art += dots("RESERVED CC", 77, y+122)
        art += dots("CC 1  MOD WHEEL", 77, y+160)
        art += dots("CHOOSE A CONTROL", 2370, y+258)
        return art
    art += dots("ALL     FACTORY  MINE     FAVORITES", 824, y+57)
    for i, row in enumerate(("* Walnut Solo                   Lead", "  Ladder Strings                Pad", "  Drift Bass                    Bass")):
        art += dots(row, 824, y+97+i*36)
    art += dots("Bass", 77, y+122) + dots("Lead", 414, y+122) + dots("Pad", 77, y+158)
    detail = {"edit": ("RENAME PRESET", "Name: Walnut Solo_"),
              "delete": ("DELETE WALNUT SOLO?", "ENTER TO DELETE", "ESC TO CANCEL")}.get(state, ("PRESET DETAILS",))
    for i, line in enumerate(("Walnut Solo", "YOURS", "Lead", "", *detail)):
        art += dots(line, 2370, y+258+i*40)
    art += dots("CHECK FOR UPDATE", 2370, y+647, 4, "#c8945b")
    return art


def fx_list(d, mode):
    # The first slot anchors a 1480 × 540 sheet at the compact FX drawer foot.
    x, y = 406, RAIL+170
    d.occlude(x, y, 1480, 540)
    art = rect(x, y, 1480, 540, "#39251c", rx=8, stroke=BRONZE, stroke_width=3)
    art += glass(x+20, y+20, 1440, 500)
    fields = [[(0, mode.upper()), (51, "2 FOUND")], [(0, "FIND")]]
    if mode == "FX browser":
        fields[1] += [(5, "A NAME, MAKER OR TYPE"), (34, "NAME"), (40, "MAKER"), (47, "TYPE"), (53, "RECENT")]
        for name in ("Room Reverb", "Plate Reverb"):
            fields.append([(2, name), (27, "Example"), (42, "Reverb"), (53, "CLAP")])
    else:
        fields[1] += [(5, "A PARAMETER"), (43, "ALL"), (49, "PINNED")]
        fields.extend([[(2, "MIX"), (30, "35%"), (48, "PIN")], [(2, "DECAY"), (30, "1.6 S")]])
    for i, row in enumerate(fields):
        for col, text in row:
            art += dots(text, x+30+col*24, y+36+i*40)
    return art


def menu(d, right, top, width, entries, row=41):
    x = right-width
    height = row*len(entries)+16
    d.occlude(x, top, width, height)
    art = rect(x, top, width, height, DARK, rx=8, stroke=EDGE, stroke_width=2)
    for i, entry in enumerate(entries):
        y = top + 8 + i*row
        if entry.startswith("@"):
            art += rect(x+4, y, width-8, row, "#312219")
        art += d.text(x+width/2, y+row/2, entry.lstrip("@"), 26,
                      ink=EDGE if entry.startswith("@") else INK, track=True)
    return art


def audio_dialog(d):
    x, y = 360, 155
    art = rect(0, 0, W, H, "#110d0d", opacity=".74")
    art += rect(x, y, 2380, 1480, "#302018", rx=20, stroke=BRONZE, stroke_width=4)
    art += d.text(684, 226, "AUDIO & MIDI", 52, ink=EDGE)
    values = (("OUTPUT DEVICE", "System default"), ("OUTPUT CHANNELS", "1 – 2"),
              ("EXTERNAL INPUT", "DISABLED"), ("INPUT CHANNELS", "Input is disabled"),
              ("SAMPLE RATE", "Device default"), ("BUFFER REQUEST", "128 frames"),
              ("MIDI INPUTS", "Automatic"), ("MIDI CHANNEL", "ALL"), ("TEMPO", "120 BPM"))
    for i, (label, value) in enumerate(values):
        yy = 390+90*i
        art += rect(x+35, yy, 2310, 78, DARK, rx=8)
        art += d.text(x+275, yy+39, label, 32)
        art += d.text(x+850, yy+39, value, 36)
        art += path(f"M 2616 {yy+33} h 24 l -12 16 z", EDGE)
    art += d.text(815, 1250, "RUNNING · 48 kHz · 128 frames", 33, ink=EDGE)
    art += key_button(d, 2100, 1510, 315, 75, "CANCEL")
    art += key_button(d, 2532, 1510, 315, 75, "DONE")
    return art


def release_notes(d):
    art = rect(0, 0, W, H, "#110d0d", opacity=".74")
    art += rect(360, 155, 2380, 1480, "#302018", rx=20, stroke=BRONZE, stroke_width=4)
    art += d.text(647, 230, "WHAT'S NEW", 52, ink=EDGE)
    art += rect(400, 360, 2272, 1060, DARK, rx=7)
    art += d.text(680, 448, "RELEASE NOTES", 38)
    art += d.text(850, 552, "Installed version and release history", 32)
    art += rect(2692, 379, 10, 316, BRONZE, rx=5)
    art += key_button(d, 2532, 1510, 315, 75, "GOT IT")
    return art


def state_sample(d, kind, x, y, w, h, state, label):
    control = {"id": f"study.{len(d.captions)}", "surface": "study", "kind": kind,
               "label": "", "pos": (x, y), "hit": (x-w/2, y-h/2, x+w/2, y+h/2)}
    art = hardware(d, control, pressed=state == "pressed", act=state == "active", label=False)
    return art + d.text(x, y+h/2+31, label, 32, track=True)


def part_study(d):
    art = face(0, d.height)
    art += d.text(W/2, 65, "WHIPLASH  ·  HARDWARE STUDIES", 53, serif=True)
    rows = (
        (("knob", 145, 145, "active", "Glass-fruit pot"), ("selector", 120, 120, "active", "Detented selector"),
         ("switch", 119, 59, "", "Rocker released"), ("switch", 119, 59, "pressed", "Rocker depressed"),
         ("toggle", 58, 89, "pressed", "Bat toggle"), ("button", 140, 60, "pressed", "Hinged button"),
         ("tab", 150, 60, "", "Inset tab"), ("grip", 44, 44, "", "Resize grip")),
        (("lamp", 80, 80, "", "Opal lens dark"), ("lamp", 80, 80, "active", "Opal lens lit"),
         ("jack", 64, 64, "", "Routing jack"), ("wheel", 110, 260, "", "Pitch wheel"),
         ("white_key", 99, 300, "", "Light key released"), ("white_key", 99, 300, "pressed", "Light key down"),
         ("black_key", 51, 200, "", "Dark key released"), ("black_key", 51, 200, "pressed", "Dark key down")),
    )
    for yy, items in zip((242, 564), rows):
        for i, (kind, w, h, state, label) in enumerate(items):
            art += state_sample(d, kind, 215+i*381, yy, w, h, state, label)
    art += glass(270, 855, 590, 84) + dots("F2 - C6", 307, 882, 4)
    art += d.text(565, 969, "Source dot-matrix glass", 32, track=True)
    art += glass(1390, 855, 156, 84) + seven("16t", 1411, 870)
    art += d.text(1468, 970, "Source segmented glass", 32, track=True)
    art += glass(2220, 855, 295, 84)
    art += path("M 2232 920 Q 2320 921 2352 877 Q 2413 872 2502 871", stroke=AMBER, stroke_width=3)
    art += d.text(2367, 970, "Response glass", 32, track=True)
    return art


def dormant_study(d):
    art = face(0, d.height)
    art += d.text(W/2, 64, "SOURCE-GATED HARDWARE", 50, serif=True)
    for i, (caption, detail) in enumerate((("Waveform MOD", "Only in continuous waveform mode"),
            ("TIMED", "Oscillators 2 and 3 in LO range"), ("PHONES", "Dimmed display fixture with no hit action"),
            ("QUALITY", "Shutter open or closed independently of mode"))):
        x = 426+i*750
        art += d.text(x, 146, caption, 39, track=True)
        art += d.text(x, 388, detail, 29, track=True)
        if i < 2:
            art += key_button(d, x, 267, 112, 47, "MOD" if i == 0 else "TIMED")
        elif i == 2:
            art += ellipse(x, 266, 30, 30, "#5c432e") + ellipse(x, 266, 22, 22, "#1b1410")
        else:
            for j, label in enumerate(("LO", "HI", "ULTRA", "SHUT")):
                xx = x-240+j*158
                art += glass(xx-50, 217, 100, 100)
                if j == 0:
                    art += ellipse(xx, 267, 35, 35, "none", stroke=EDGE, stroke_width=3)
                    art += path(f"M {xx-22} 270 q 23 -30 42 -2 l -6 10 h -30 z", BRONZE)
                if j == 1:
                    art += ellipse(xx, 267, 22, 22, "url(#opal)") + ellipse(xx, 266, 9, 9, AMBER)
                if j == 2:
                    art += path(f"M {xx} 238 v 58 m -15 -45 q 30 7 0 14 q 30 7 0 14", stroke=AMBER, stroke_width=4)
                if j == 3:
                    art += rect(xx-46, 221, 92, 92, "url(#metal)", rx=6)
                art += d.text(xx, 339, label, 28, track=True)
    return art


def source_replay(snapshot, font_path):
    controls = [c for cs in SURFACES.values() for c in cs]
    by_id = {c["id"]: c for c in controls}
    assert len(by_id) == len(controls) == len({c["element"] for c in controls})
    assert all(c["states"] and c["element"] for c in controls)
    src = (PANEL / "controls.rs").read_text()
    table = src.split("pub const CONTROLS:", 1)[1].split("\n];", 1)[0]
    columns = src.split("const LFO_COLUMNS:", 1)[1].split("\n];", 1)[0]
    column_ids = re.findall(r'"(lfo[1-4]_\w+)"', columns)
    panel_ids = re.findall(r'\b(?:knob|big|key|arp_knob|mpe_knob|macro_knob|strip_knob|selector|rocker|switch)\(\s*"([^"]+)"|\bparam: "([^"]+)"', table)
    panel_ids = [a or b for a, b in panel_ids]
    panel_ids += [column_ids[int(c)*10+int(k)] for c, k in re.findall(r"LFO_COLUMNS\[(\d+)\]\[(\d+)\]", table)]
    assert len(panel_ids) == len(set(panel_ids)) == 117
    assert not set(panel_ids) - by_id.keys(), set(panel_ids) - by_id.keys()
    p_src = (PLUGIN / "params.rs").read_text().split("pub struct Ca72Params {", 1)[1].split("\n}", 1)[0]
    lfo_src = (PLUGIN / "lfo.rs").read_text()
    field_ids = re.compile(r'#\[id = "([^"]+)"\]')
    host = field_ids.findall(p_src)
    for prefix, record in re.findall(r'#\[nested\(id_prefix = "(lfo\d)"[^\n]+\n[^\n]+crate::lfo::(\w+)', p_src):
        body = lfo_src.split(f"pub struct {record} {{", 1)[1].split("\n}", 1)[0]
        host.extend(f"{prefix}_{key}" for key in field_ids.findall(body))
    mapped = {param for c in controls for param in c["param"]}
    missing = sorted(set(host) - mapped - snapshot["excluded"].keys())
    extra = sorted(mapped - set(host))
    excluded = sorted(set(host) - mapped)
    assert len(host) == len(set(host))
    assert not missing and not extra and excluded == sorted(snapshot["excluded"]), (missing, extra, excluded)
    print(f"Rust source replay: {len(host)} host field IDs resolved, {len(mapped)} mapped, {len(excluded)} excluded ({', '.join(excluded)}).")
    print(f"Panel table replay: {len(panel_ids)} constructor/array entries, 0 absent in planning snapshot.")
    print(f"Snapshot: {len(controls)} unique placement IDs and element names, {sum(not c['param'] for c in controls)} without parameter binding.")
    print(f"Glyph inputs: {font_path.name} (pinned plugin-kit ASCII and descending rows), strip/worn.rs SEGS.")
    print("Count and geometry replay is static. Live Params::param_map(), build, state export and interaction checks pending.")
    for name, cs in SURFACES.items():
        print(f"  {name}: {len(cs)}")


def check_upper():
    controls = [c for c in SURFACES["upper"] if c["id"] != "phones"]
    for i, a in enumerate(controls):
        l, t, r, b = bounds(a)
        assert 24 <= l < r <= W-24 and 130 <= t < b <= 925, a["id"]
        for other in controls[i+1:]:
            ol, ot, rr, ob = bounds(other)
            assert max(l, ol) >= min(r, rr) or max(t, ot) >= min(b, ob), (a["id"], other["id"])
    print(f"Upper draft: {len(controls)} interactive/indicator rectangles inside face, zero rectangle overlaps (includes conditional seats).")


def main():
    global SURFACES, KEY_CONTROLS, GLYPHS, SEGS, STOCK_ROCKERS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("kit_materials", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    snapshot = tomllib.loads(args.snapshot.read_text())
    stock = tomllib.loads(Path("crates/ca72-panel/packs/official/layout.toml").read_text())
    STOCK_ROCKERS = {c["param"]: tuple(v+8 for v in c["size"]) for c in stock["control"] if "size" in c}
    SURFACES = collections.defaultdict(list)
    for control in snapshot["controls"]:
        SURFACES[control["surface"]].append(control)
    KEY_CONTROLS = {int(c["id"].split(".")[1]): c for c in SURFACES["keys"] if c["id"].startswith("key.")}
    GLYPHS = font_rows(args.kit_materials)
    segments = (PANEL / "strip/worn.rs").read_text().split("const SEGS:", 1)[1].split("\n    ];", 1)[0]
    SEGS = dict(re.findall(r"""\('([^'])', "([^"]*)"\)""", segments))
    assert len(SEGS) == 18
    source_replay(snapshot, args.kit_materials)
    check_upper()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    def write(d, name, art, width=1380, band=None):
        d.write(out, name, art, width, band)
        print(f"{name}.svg  {width}px  {d.caption_check()}")

    d = Drawing("Whiplash default • upper panel, plug-in rail and GLOBAL")
    panel = upper(d) + rail(d, "plugin") + page(d, "global") + devices(d, SURFACES["window"])
    write(d, "default", panel)
    write(d, "default-3840-vector", panel, 3840)
    write(d, "default-annotated", panel, band="Bronze stem follows dry audio • pitch and modulation are grouped below • GLOBAL keeps the wheels")
    d = Drawing("Whiplash upper plate • inlay, engraving and fixed apertures", 925)
    write(d, "upper-static-plate", upper(d, plate_only=True))

    d = Drawing("Whiplash compact • PANEL collapsed, plug-in rail retained", RAIL)
    art = upper(d) + rail(d, "plugin")
    art += "".join(path(f"M {3101-i} 1035 L 3101 {1035-i}", stroke=EDGE, stroke_width=2) for i in (10, 20, 30))
    write(d, "compact", art, 860)
    write(d, "compact-annotated", art, 860, "860 logical px · collapsed lower panel · stock 44-unit corner grip")

    for name in ("global", "keys", "lfo", "macro", "exp", "arp", "fx", "fx_pins"):
        d = Drawing(f"Whiplash {name.upper()} at the lower rail", H-925, 925)
        art = rail(d, "fx" if name.startswith("fx") else "plugin")
        art += page(d, "global", "macro") if name == "macro" else page(d, name)
        if name == "keys":
            art += dots("F2 - C6", 1171, 1062, 3.5)
        write(d, f"lower-{name}", art, band="Rail stays in place • lower bay and drawer area shown at their full height")

    for name, drawer_state in (("presets", "browse"), ("preset-edit", "edit"),
                                ("preset-delete", "delete"), ("midi-list", "midi")):
        d = Drawing(f"Whiplash {name} • drawer open under the rail")
        art = upper(d) + rail(d, "plugin") + preset_drawer(d, drawer_state)
        art += dots("Walnut Solo", 320, 965, 4.15)
        write(d, f"overlay-{name}", art)

    for kind, name in (("FX browser", "fx-browser"), ("FX parameters", "fx-parameters")):
        d = Drawing(f"Whiplash {kind} • picker below active slot", H-925, 925)
        art = rail(d, "fx") + page(d, "fx") + fx_list(d, kind)
        write(d, f"overlay-{name}", art)

    d = Drawing("Whiplash settings • from the right edge of the gear")
    art = upper(d) + rail(d, "plugin") + page(d, "global")
    art += menu(d, 3055, 1017, 484, ("@LOOK", "REALISTIC", "CLASSIC", "Whiplash", "@LETTERING", "STANDARD",
              "LARGE", "@TICKS & TITLES", "STANDARD", "QUIET", "@FREQUENCY DIALS", "SEMITONES",
              "HARDWARE", "@WINDOW", "SIZE…", "WHAT'S NEW…", "HOVER CABLES: ON", "@MOD WHEEL SOURCE",
              "CHOOSE SOURCE…", "@MPE", "INPUT & TIMBRE…"), row=34)
    write(d, "overlay-settings", art)

    d = Drawing("Whiplash size submenu • source menu anchors the top right")
    art = upper(d) + rail(d, "plugin") + page(d, "global")
    art += menu(d, 3055, 1017, 425, ("@WINDOW SIZE", "75%", "100%", "125%", "150%", "200%"))
    write(d, "overlay-settings-size", art)

    submenus = {
        "settings-mpe": (3055, 1017, 500, ("@MPE INPUT", "AUTO", "LOWER ZONE", "OFF",
                         "@TIMBRE REST", "CENTERED ON 64", "FROM 0", "FROM THE NOTE'S START")),
        "settings-wheel": (3055, 1017, 670, ("@MOD WHEEL SOURCE", "CC 1 · MODULATION WHEEL", "CC 2 · BREATH",
                           "CC 4 · FOOT", "CC 11 · EXPRESSION", "CC 74 · TIMBRE / MPE Y",
                           "CHANNEL AFTERTOUCH", "POLYPHONIC AFTERTOUCH · MAX HELD", "OTHER…")),
        "quality": (2840, 525, 590, ("@QUALITY: SET PER PLUGIN INSTANCE", "SHOW ITS INDICATOR",
                    "HIDE ITS INDICATOR", "NOT LEARNED BY MIDI LEARN", "MIDI ASSIGNMENTS…")),
        "lfo-menu": (980, 1230, 435, ("@LFO 1 WAVEFORM", "STEPPED", "CONTINUOUS", "REVERSE")),
    }
    for name, (right, top, width, entries) in submenus.items():
        d = Drawing(f"Whiplash {name} in source context")
        art = upper(d) + rail(d, "plugin") + page(d, "lfo" if name == "lfo-menu" else "global")
        write(d, f"overlay-{name}", art + menu(d, right, top, width, entries))

    d = Drawing("Whiplash modulation • MACRO source to CUTOFF live composition")
    art = upper(d) + rail(d, "plugin") + page(d, "global", "macro")
    art += path("M 102 1263 C 140 1542 1400 1308 1574 211", stroke="#bbceb9", stroke_width=6)
    art += ellipse(1574, 211, 60, 60, "none", stroke="#bbceb9", stroke_width=4, stroke_dasharray="11 4")
    art += menu(d, 1995, 279, 360, ("@CUTOFF", "MACRO 1", "DEPTH", "REMOVE", "REMOVE ALL"), row=43)
    write(d, "overlay-routing", art)

    d = Drawing("Whiplash value entry and oscillator menu")
    art = upper(d) + rail(d, "plugin") + page(d, "global")
    art += glass(1386, 287, 207, 64) + dots("1000 Hz_", 1417, 309, 4.1)
    art += menu(d, 930, 274, 290, ("@WAVEFORM", "STEPPED", "CONTINUOUS"))
    write(d, "overlay-control-menu", art)

    for name, overlay in (("audio-midi", audio_dialog), ("release-notes", release_notes)):
        d = Drawing(f"Whiplash {name} • separate modal")
        art = upper(d) + rail(d, "fx") + page(d, "global") + overlay(d)
        write(d, f"overlay-{name}", art)
    d = Drawing("Whiplash standalone startup error • distinct 720-wide window", 950)
    art = face(0, 950)
    art += d.text(670, 202, "CA-72 could not finish", 108)
    art += d.text(730, 408, "The audio device could not be opened.", 65)
    art += d.text(580, 522, "Check the device and launch again.", 65)
    art += key_button(d, 2680, 800, 455, 160, "CLOSE")
    write(d, "overlay-standalone-error", art, 720)

    d = Drawing("Stock and Whiplash upper-panel control centers at the same scale", 2170)
    art = ""
    stock_at = {c["param"]: c["at"] for c in stock["control"]}
    fixtures = stock["fixtures"]
    quality = (PANEL / "art.rs").read_text().split("const QUALITY_AT:", 1)[1].split(";", 1)[0]
    quality_at = tuple(float(v) for v in re.search(r"= \(([\d.]+), ([\d.]+)\)", quality).groups())
    stock_at.update(quality=quality_at, power=fixtures["power"], power_lamp=fixtures["lamp"], overload=fixtures["overload"],
                    quality_indicator=fixtures["ultra"], phones=fixtures["phones"][:2])
    for row, title in enumerate(("SOURCE · OFFICIAL REVISION 8", "WHIPLASH · THEMED DRAFT")):
        dy = 110 + row*1040
        art += d.text(W/2, dy-52, title, 48, ink=EDGE)
        body = face(0, 925)
        if row:
            body += stem(Drawing(title))
        for c in SURFACES["upper"]:
            ident = c["id"]
            if not row and ident not in stock_at:
                continue
            l, t, r, b = bounds(c)
            if not row:
                x, y = stock_at[ident]
                ox, oy = UPPER_POS.get(ident, c["pos"])
                l, r = l+x-ox, r+x-ox
                t, b = t+y+130-oy, b+y+130-oy
            body += group(rect(l, t, r-l, b-t, "#5b4732", rx=4, stroke=EDGE, stroke_width=2),
                          c["label"])
            body += d.text((l+r)/2, (t+b)/2, ident.replace("oscillator", "osc").replace("_", " "),
                           14, track=False)
        art += f'<g transform="translate(0 {dy})">{body}</g>'
    write(d, "source-comparison", art, band="Matched scale · rectangles show draft seats at official and proposed centers · hover for full names")

    d = Drawing("Whiplash standalone header • conditional tempo, typing, MIDI and panic", 265, -180)
    art = face(-180, 265) + devices(d, SURFACES["standalone"])
    art += d.text(447.5, -77, "TEMPO", 31, track=True)
    art += dots("120 BPM", 336, -142, 4.1)
    write(d, "standalone-header", art)
    d = Drawing("Whiplash physical part studies • proposed shared-rig geometry", 1041)
    write(d, "parts", part_study(d))
    d = Drawing("Whiplash dormant source-backed fixtures and Quality states", 460)
    write(d, "dormant-fixtures", dormant_study(d))

    rows = ["id\tstates\tstock_x\tstock_y\tdraft_x\tdraft_y\thit_l\thit_t\thit_r\thit_b"]
    for c in sorted(SURFACES["upper"], key=lambda c: c["id"]):
        ident = c["id"]
        x, y = stock_at[ident]
        dx, dy = UPPER_POS.get(ident, c["pos"])
        cells = (ident, "; ".join(c["states"]), x, y+130, dx, dy, *bounds(c))
        rows.append("\t".join(str(v) for v in cells))
    (out / "upper-placements.tsv").write_text("\n".join(rows)+"\n")


if __name__ == "__main__":
    main()
