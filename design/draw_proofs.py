#!/usr/bin/env python3
"""Build the source-and-vector concept from the shared CA-72 planning snapshot."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
import json
import math
from pathlib import Path
import re
import tomllib

DESIGN = Path(__file__).resolve().parent
REPO = DESIGN.parent
PANEL = REPO / "crates/ca72-panel"
W, RAIL, BAY, H = 3108, 925, 1041, 1775
INK, SECONDARY, RED, AMBER = "#f4e8d3", "#c9bbab", "#a62620", "#ff7028"
OVERLAYS = (
    "settings", "settings_submenu", "parameter_menu", "lfo_menu", "preset_list",
    "preset_edit", "midi_list", "fx_browser", "modulation_overlay", "notices",
    "standalone_settings",
)
TITLES = {
    "global": "GLOBAL", "keys": "KEYS", "lfo": "LFO", "macro": "MACRO",
    "exp": "EXPRESSION", "arp": "ARPEGGIATOR", "fx": "EFFECTS",
    "presets": "PRESET BROWSER", "fx_pins": "EFFECT PINS",
}
UPPER = json.loads((DESIGN / "upper-layout.json").read_text())
OFFICIAL = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
ART = (PANEL / "src/art.rs").read_text()
WORN = (PANEL / "src/strip/worn.rs").read_text()
STRIP = (PANEL / "src/strip.rs").read_text()
PRESETS = (PANEL / "src/presets.rs").read_text()
WAVES = dict(re.findall(r'const (\w+): &str = "(M [^"]+)";', ART))
SEGS = dict(re.findall(r"\('(.{1})', \"([a-g]*)\"\)", WORN))
DEFAULT_WIDTH = 1380

DEFS = """<defs>
  <linearGradient id="case"><stop stop-color="#302e29"/><stop offset="1" stop-color="#1d1d1c"/></linearGradient>
  <linearGradient id="red" x2="0" y2="1"><stop stop-color="#ca4438"/><stop offset=".19" stop-color="#a62620"/><stop offset="1" stop-color="#741d1a"/></linearGradient>
  <linearGradient id="metal" x2="1" y2="1"><stop stop-color="#62605a"/><stop offset=".24" stop-color="#383733"/><stop offset="1" stop-color="#181817"/></linearGradient>
  <linearGradient id="chrome" x2="1" y2="1"><stop stop-color="#9c9788"/><stop offset=".48" stop-color="#3d3a34"/><stop offset="1" stop-color="#151514"/></linearGradient>
  <linearGradient id="ivory" x2="0" y2="1"><stop stop-color="#ded2bb"/><stop offset=".95" stop-color="#a99d88"/></linearGradient>
  <linearGradient id="glass" x2="0" y2="1"><stop stop-color="#21211d"/><stop offset="1" stop-color="#100f0d"/></linearGradient>
  <marker id="solid" markerWidth="12" markerHeight="10" refX="10" refY="5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L12 5 0 10Z" fill="#f4e8d3"/></marker>
  <marker id="fine" markerWidth="12" markerHeight="10" refX="10" refY="5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L12 5 0 10Z" fill="#c9bbab"/></marker>
  <mask id="stencil" maskUnits="userSpaceOnUse" x="-2500" y="-100" width="5000" height="200">
    <rect x="-2500" y="-100" width="5000" height="200" fill="white"/>
    <path d="M-2500 4H2500" stroke="black" stroke-width="2.5"/>
  </mask>
</defs>"""


def rect(x, y, w, h, fill, stroke="none", r=0, extra=""):
    return (
        f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
        f'rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'
    )


def box(bounds, fill, stroke="none", r=0, extra=""):
    x, y, right, bottom = bounds
    return rect(x, y, right - x, bottom - y, fill, stroke, r, extra)


def disk(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" stroke="{stroke}"/>'


def line(d, color=SECONDARY, width=2, extra=""):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" {extra}/>'


def label(x, y, words, size=25, color=INK, align="middle", stencil=False):
    # Keep the artwork baseline within each caption cell. Render-stage optical measurement uses
    # the face actually shipped. SVG labels stay editable for this pass.
    weight = 900 if stencil else 700
    gap = "1.7" if stencil else ".32"
    mask = 'mask="url(#stencil)"' if stencil else ""
    return (
        f'<g transform="translate({x:.3f} {y:.3f})"><text x="0" y="{size*.343:.3f}" '
        f'text-anchor="{align}" fill="{color}" font-size="{size}" font-weight="{weight}" '
        f'letter-spacing="{gap}" {mask}>{escape(words)}</text></g>'
    )


def rivet(x, y, radius=8):
    return disk(x + 2, y + 3, radius, "#171512") + disk(x, y, radius, "url(#chrome)", "#24221d")


def glass(hit):
    x, y, right, bottom = hit
    return box(hit, "#0c0c0b", "#6f6a5d", 5) + box(
        (x + 4, y + 4, right - 4, bottom - 4), "url(#glass)", "#352d25", 3
    )


def document(title, body, view=(0, 0, W, H), width=DEFAULT_WIDTH):
    height = round(view[3] * width / view[2])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="{" ".join(map(str, view))}" font-family="Liberation Sans, Arial, sans-serif" '
        f'role="img"><title>{escape(title)}</title>\n{DEFS}\n{body}\n</svg>\n'
    )


def glyph_library(kit):
    kit_text = kit.read_text()
    arrays = re.search(r"const ASCII: .*?= \[(.*?)\n    \];", kit_text, re.S)[1]
    rows = [
        [int(bit, 16) for bit in re.findall(r"0x[0-9A-Fa-f]+", line)]
        for line in re.findall(r"^\s*\[([^\n]+?)\],", arrays, re.M)
    ]
    assert len(rows) == 95 and all(len(row) == 7 for row in rows)
    glyphs = {chr(i + 32): row for i, row in enumerate(rows)}
    for character, name in (("★", "STAR"), ("▲", "UP"), ("▼", "DOWN")):
        row = re.search(rf"const {name}: \[u8; 7\] = \[([^\]]+)\]", PRESETS)[1]
        glyphs[character] = [int(bit, 16) for bit in re.findall("0x[0-9a-f]+", row)]
    return glyphs


def matrix(x, y, words, pitch, glyphs):
    return "".join(
        disk(x + (i * 6 + j) * pitch, y + (row - 3) * pitch, pitch * .36, AMBER)
        for i, character in enumerate(words)
        for row, bits in enumerate(glyphs[character])
        for j in range(5)
        if bits & (1 << (4 - j))
    )


def seven(hit, cells, value=""):
    x, y, right, bottom = hit
    pitch, ch, thickness = 44, 84 * .64, 44 * .19
    cw = pitch * .68
    left = right - 12 - pitch * cells + (pitch - cw) / 2
    top = (y + bottom - ch) / 2
    hx = thickness / 2 + 1.3
    y1, y2, y3, y4 = thickness / 2 + 1.2, ch / 2 - 1.2, ch / 2 + 1.2, ch - thickness / 2 - 1.2
    segments = {
        "a": (hx, 0, cw - 2 * hx, thickness),
        "g": (hx, ch / 2 - thickness / 2, cw - 2 * hx, thickness),
        "d": (hx, ch - thickness, cw - 2 * hx, thickness),
        "f": (0, y1, thickness, y2 - y1),
        "b": (cw - thickness, y1, thickness, y2 - y1),
        "e": (0, y3, thickness, y4 - y3),
        "c": (cw - thickness, y3, thickness, y4 - y3),
    }
    shown = []
    for char in value:
        if char == "." and shown:
            shown[-1] = (shown[-1][0], True)
        else:
            shown.append((char, False))
    shown = [(char, False) for char in " " * max(0, cells - len(shown))] + shown[-cells:]
    out = []
    for i, (char, dot) in enumerate(shown):
        out.append(f'<g transform="translate({left + pitch*i:.3f} {top:.3f}) skewX(-7)">')
        for segment, shape in segments.items():
            opacity = 1 if segment in SEGS.get(char, "") else .05
            out.append(rect(*shape, AMBER, r=thickness / 2, extra=f'opacity="{opacity}"'))
        opacity = 1 if dot else .05
        out.append(f'<g opacity="{opacity}">{disk(cw + 4.5, ch - 3, thickness*.55, AMBER)}</g></g>')
    return "".join(out)


def around(pos, offsets):
    x, y = pos
    a, b, c, d = offsets
    return [x + a, y + b, x + c, y + d]


def centered(pos, w, h):
    return around(pos, (-w / 2, -h / 2, w / 2, h / 2))


def move(control, pos, offsets=None):
    if offsets is None:
        x, y = control["pos"]
        offsets = [v - (x, y)[i % 2] for i, v in enumerate(control["hit"])]
    control["pos"], control["hit"] = list(pos), around(pos, offsets)


def upper_offsets(c, stock):
    kind = c["kind"]
    if c["id"] == "power":
        return [-26, -64, 26, 64]
    if c["id"] == "quality":
        return [-58, -64, 28, 64]
    if kind == "button":
        return [-36, -18, 69, 18]
    if kind == "knob":
        r = 73 if stock.get("big") else 62
        return [-r, -r, r, r]
    if kind == "selector":
        return [-60, -60, 60, 60]
    if kind == "switch":
        w, h = stock["size"]
        return [-w/2-4, -h/2-4, w/2+4, h/2+4]
    return None


def control_geometry(controls):
    stock = {c["param"]: c for c in OFFICIAL["control"]}
    for group, placements in UPPER.items():
        for cid, (x, y, caption) in placements.items():
            c = controls[cid]
            offsets = upper_offsets(c, stock.get(cid, {}))
            move(c, (x, y), offsets)
            c["field"], c["caption"] = group, caption
            if c["kind"] in {"knob", "selector"}:
                c["shape"] = "circle"
            if c["kind"] == "selector":
                c["legend_hit"] = [centered((lx, ly), 36, 28) for lx, ly, _ in detents(c)]
            if cid == "phones":
                c["state_study_only"] = True

    # Official standalone tempo controls use the reflected nameplate. Move the four as one
    # assembly to the upper centre, preserving the source's relative spacing and hit areas.
    plate_x, plate_y = OFFICIAL["fixtures"]["plate"]
    tempo_x, tempo_y = W - plate_x - 261, plate_y + 130
    origin_x, origin_y = 1210, 40
    for i, cid in enumerate(("tempo", "typing", "panic", "midi")):
        source = (tempo_x + 130.5, tempo_y + 41) if i == 0 else (
            tempo_x + 261 + 14 + 43 + 100 * (i-1), tempo_y + 41
        )
        pos = (source[0] - tempo_x + origin_x, source[1] - tempo_y + origin_y)
        size = (261, 82) if i == 0 else (94, 74)
        c = controls[f"standalone.{cid}"]
        c["source_pos"], c["source_hit"] = list(source), centered(source, *size)
        c["pos"], c["hit"] = list(pos), centered(pos, *size)

    simple = {"pitch_wheel": (126, 276.5), "mod_wheel": (126, 276.5)}
    for cid in ("glide_on", "decay_on", "retrigger"):
        simple[cid] = (90, 46)
    for i in range(1, 7):
        simple[f"macro{i}.name"] = (156, 36)
    for prefix, count, width in (("arp.", 7, 140), ("global.", 8, 150)):
        tabs = [c for c in controls.values()
                if c["id"].startswith(prefix) and c["kind"] in {"button", "tab"}]
        assert len(tabs) == count
        for c in tabs:
            simple[c["id"]] = (width, 68)
    for cid, size in simple.items():
        c = controls[cid]
        c["hit"] = centered(c["pos"], *size)
        c["source_hit"] = c["hit"].copy()
        c["geometry_basis"] = "stock hit function at snapshot centre"
    for i in range(1, 5):
        c = controls[f"lfo{i}_level"]
        c["hit"] = centered(c["pos"], 60, 60)
        c["source_hit"] = c["hit"].copy()
        c["shape"] = "circle"
        c["geometry_basis"] = "strip/lfo.rs jack hit"
    c = controls["note_priority"]
    c["hit"] = around(c["pos"], (-60,-44,64,48))
    c["source_hit"] = c["hit"].copy()
    c["geometry_basis"] = "interact.rs TOGGLE_HIT_ACROSS"

    # The stock key bodies and precedence come from keyboard.rs, using the default F2 root.
    white_w = (3038 - 414) / 26
    black_bottom = 1122 + (1728 - 1122) * .66
    black_offsets = {1: -.12, 3: .12, 6: -.15, 8: 0, 10: .15}
    white_count = 0
    for i in range(44):
        note = 41 + i
        c = controls[f"key.{i+1}"]
        x = 414 + white_w * white_count
        if note % 12 in black_offsets:
            center = x - 1 + white_w * black_offsets[note % 12]
            c["hit"] = [center - white_w*.25, 1122, center + white_w*.25, black_bottom]
            c["pos"] = [center, (1122 + black_bottom)/2]
        else:
            c["hit"] = [x, 1122, x + white_w - 2, 1728]
            c["pos"] = [x + (white_w-2)/2, 1678]
            white_count += 1
    for i in range(1, 45):
        c = controls[f"key.{i}"]
        if c["kind"] != "white_key":
            continue
        previous, following = controls.get(f"key.{i-1}"), controls.get(f"key.{i+1}")
        x, y, b, z = c["hit"]
        left = previous["hit"][2]+3 if previous and previous["kind"] == "black_key" else x
        right = following["hit"][0]-3 if following and following["kind"] == "black_key" else b
        notch = black_bottom + 5
        c["polygon"] = [[left,y], [right,y], [right,notch], [b,notch], [b,z], [x,z], [x,notch], [left,notch]]


def rails(controls):
    variants = {}
    names = {"Macro":"macro", "Star":"star", "Prev":"prev", "Next":"next", "Save":"save",
             "Panel":"panel", "Global":"global", "Keyboard":"keys", "Lfo":"lfo", "Arp":"arp",
             "Fx":"fx", "Mpe":"exp", "Settings":"settings"}
    for mode, constant in (("plugin", "KEYS"), ("standalone", "KEYS_FX")):
        array = re.search(rf"const {constant}: .*?= \[(.*?)\n\];", STRIP, re.S)[1]
        keys = {}
        for x, w, variant in re.findall(r"\(([0-9.]+), ([0-9.]+), BarTarget::(\w+)\)", array):
            cid = "rail." + names[variant]
            c = controls[cid].copy()
            c["pos"] = [float(x), 980]
            c["hit"] = centered(c["pos"], float(w)+8, 74)
            keys[cid] = c
        c = controls["rail.name"].copy()
        w = 1682 if mode == "plugin" else 1582
        c["pos"] = [262 + w/2, 980]
        c["hit"] = centered(c["pos"], w, 74)
        keys[c["id"]] = c
        variants[mode] = keys
    for cid, c in variants["standalone"].items():
        controls[cid].update(c)
    return variants


def detents(c):
    x, y = c["pos"]
    cid = c["id"]
    if cid.endswith("range"):
        words = ("LO", "32′", "16′", "8′", "4′", "2′")
    elif cid == "filter_poles":
        words = ("", "1", "2", "3", "4", "")
    elif cid == "filter_mode":
        words = ("", "LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH", "")
    else:
        second = "REVERSE" if cid.startswith("osc3") else "SHARK"
        words = ("TRIANGLE", second, "SAWTOOTH", "SQUARE", "WIDE", "NARROW")
    return [
        (x + 93*math.sin(math.radians(a)), y - 93*math.cos(math.radians(a)), word)
        for a, word in zip((-83.75, -50.25, -16.75, 16.75, 50.25, 83.75), words)
        if word
    ]


def selector_print(c, continuous=False):
    x, y = c["pos"]
    out = []
    for lx, ly, word in detents(c):
        dx, dy = (lx-x)/93, (ly-y)/93
        out.append(line(f"M{x+61*dx:.2f} {y+61*dy:.2f} L{x+70*dx:.2f} {y+70*dy:.2f}", INK, 3))
        if continuous and c["id"] == "osc3_waveform":
            word = {"REVERSE":"REVERSE_SHARK", "SAWTOOTH":"REVERSE"}.get(word, word)
        if word in WAVES:
            out.append(f'<g transform="translate({lx:.2f} {ly:.2f})">{line(WAVES[word], INK, 2.6)}</g>')
        else:
            out.append(label(lx, ly, word, 21))
    return "".join(out)


def rocker(hit, state=None):
    x, y, r, b = hit
    w, h = r-x, b-y
    cap = rect(x+9, y+8, w-18, h-16, "url(#metal)", "#7e7464", 3)
    if state == "pressed":
        cap = rect(x+9, y+12, w-18, h-19, "#383531", "#51483b", 3)
    return box(hit, "#171614", "#544d42", 4) + cap


def control_art(c, caption=None, state=None, print_legend=True):
    cid = c["id"]
    x, y = c["pos"]
    hit = c["hit"]
    a, b, r, d = hit
    w, h = r-a, d-b
    kind = c["kind"]
    words = c.get("caption", c["label"]) if caption is None else caption
    if kind in {"knob", "selector"}:
        radius = min(w, h) / 2 - 8
        art = disk(x+5, y+6, radius, "#141312") + disk(x, y, radius, "url(#metal)", "#11100e")
        art += disk(x, y, radius*.72, "url(#metal)", "#797064")
        for angle in range(-144, 145, 24):
            rad = math.radians(angle)
            xx, yy = math.sin(rad), -math.cos(rad)
            art += line(f"M{x+radius*.77*xx:.2f} {y+radius*.77*yy:.2f}L{x+radius*.94*xx:.2f} {y+radius*.94*yy:.2f}", "#a09a89", 2)
        if state:
            art += line(f"M{x-12:.2f} {y-15:.2f}L{x-22:.2f} {y-31:.2f}", INK, 4)
        if kind == "selector" and c["surface"] == "upper" and print_legend:
            art += selector_print(c)
        if print_legend and words:
            art += label(x, d+10, words, 24)
    elif kind in {"display", "field"}:
        art = glass(hit)
        if cid.startswith("global.") and cid.split(".")[-1] not in {"voice_field", "auto_gain"}:
            art += seven(hit, 3)
        if cid.endswith(".readout"):
            art += seven(hit, 4 if c["surface"] == "exp" else 3)
        if print_legend and words:
            art += label(x, b-16, words, 23)
    elif kind == "wheel":
        art = box(centered((x,y),109,259.5), "#11100f", "#5b5347", 15)
        art += rect(a+17, b+16, w-34, h-32, "url(#metal)", "#6a645a", 12)
        for yy in range(int(b+23), int(d-16), 14):
            art += line(f"M{a+24} {yy}H{r-24}", "#797365", 2)
        art += label(x, min(d+12, 1748), words, 23)
    elif kind in {"jack", "lamp", "toggle"}:
        if kind == "lamp" and h < 20:
            return box(hit, "#4d2d1b", "#866351", 3)
        radius = min(w, h)/2 - 4
        art = disk(x, y, radius, "url(#chrome)", "#151411")
        if kind == "jack":
            art += disk(x, y, radius*.55, "#0c0b0a", "#5f594d")
        elif kind == "lamp":
            art += disk(x, y, radius*.62, "#58331f", "#2a221a")
        else:
            art += disk(x, y, radius*.43, "#22211e", "#888071")
        if print_legend and words:
            if cid == "quality":
                art += label(x, y-43, "ULTRA", 21)
                art += label(x-46, y, "HI", 21)
                art += label(x, y+44, "LO", 21)
                art += label(x, d+14, words, 23)
            elif cid == "velocity_jack":
                art += label(x+87, y-23, words, 22)
            elif cid == "note_priority":
                art += label(x-60, y-22, "LOW", 19)
                art += label(x, y-34, "LAST", 19)
                art += label(x+58, y-22, "HIGH", 19)
                art += label(165, y, "PRIORITY", 22)
            elif cid.startswith("lfo") and cid.endswith("_mode"):
                art += label(x, y-37, words, 22)
            else:
                art += label(x, d+14, words, 23)
    elif kind == "grip":
        art = "".join(line(f"M{r-11-i*6} {d-12}l{5+i*6} {-5-i*6}", "#9c9182", 2.5) for i in range(3))
    elif kind in {"white_key", "black_key"}:
        if kind == "white_key" and "polygon" in c:
            polygon = " ".join(f"{xx:.3f},{yy:.3f}" for xx, yy in c["polygon"])
            art = f'<polygon points="{polygon}" fill="url(#ivory)" stroke="#484135"/>'
        else:
            art = box(hit, "url(#metal)", "#11100f", 3)
            art += rect(a+5, b+5, w-10, h-14, "url(#metal)", "#554f44", 2)
    else:
        # The source's momentary target includes the sign to the right of the cap.
        # Use an elongated inset here so the themed word remains legible within the target.
        cap_box = (a, b-3, r, d+3) if kind == "button" and h == 36 else hit
        art = rocker(cap_box, state)
        if print_legend and words:
            size = min(28, max(17, (w-18)/(max(3, len(words))*.68)))
            if cid == "noise_type":
                art += label(x, b-16, "WHITE", 22) + label(x, d+15, "PINK", 22)
            elif words in {"MOD", "TIMED"}:
                art += label((a+r)/2, y, words, 21)
            elif h > w and w < 70:
                art += label(x, d+17, words, 23)
            else:
                art += label(x, y, words, size)
    return f'<g data-control="{escape(cid)}"><title>{escape(c["label"])}</title>{art}</g>'


def shell(top, bottom):
    return (
        rect(0, top, W, bottom-top, "#141311")
        + rect(16, top+4, W-32, bottom-top-8, "url(#case)")
        + line(f"M16 {top+4}V{bottom-4} M3092 {top+4}V{bottom-4}", "#70685b", 2)
    )


def upper_plate(controls):
    out = [shell(0, RAIL), label(60, 47, "CA-72", 64, align="start", stencil=True)]
    out += [

        label(268, 254, "CALIBRATION", 29, align="middle"),
        label(667, 242, "HARDWARE MODULATION", 29, align="middle"),
        line("M460 94V240", "#63594d"),
        # Rising strap and a narrow rolled edge. It sits behind the cleats and carries audio.
        '<path d="M49 327 L3059 38 L3059 107 L49 396 Z" fill="url(#red)" stroke="#4e1d17" stroke-width="3"/>',
        line("M50 328L3058 39", "#d14b3e", 3),
        line("M51 396L3058 107", "#17100e", 4),
    ]
    fields = (
        (49, 385, 792, 921, 90, 310, "SOURCES"),
        (812, 319, 1345, 922, 866, 277, "MIXER"),
        (1365, 264, 2008, 880, 1420, 230, "LADDER VCF"),
        (2028, 195, 2523, 657, 2080, 166, "LOUDNESS VCA"),
        (2543, 147, 3059, 526, 2600, 116, "OUTPUT"),
    )
    for x, y, right, bottom, anchor, ay, words in fields:
        out.extend((
            box((x,y,right,bottom), "#2b2925", "#6b6053", 3),
            line(f"M{x+1} {bottom-1}H{right-1}", "#131210", 4),
            # Low cleat overlapping the face and strap.
            rect(anchor-38, ay-29, 366, 58, "#86231e", "#56251d", 2),
            rivet(anchor-22, ay-18, 5), rivet(anchor-22, ay+18, 5),
            rivet(anchor+312, ay-18, 5), rivet(anchor+312, ay+18, 5),
            label(anchor+145, ay, words, 33, stencil=True),
        ))
    for x in (75, 558, 758, 1245, 1310, 1830, 1960, 2470, 3009):
        y = 361 - (x - 49)*289/3010
        out.append(rivet(x, y, 7))
    for x in (717, 1270, 1923, 2446, 3006):
        y = 361 - (x - 49)*289/3010
        out.append(line(f"M{x-54} {y+3}L{x} {y-2}", INK, 4, 'marker-end="url(#solid)"'))
    for y, name in zip((478,661,724), ("OSC 1", "OSC 2", "OSC 3")):
        out.append(label(89, y, name, 23))
    for y, name in zip((350,475,600,725,850), ("OSC 1", "OSC 2", "OSC 3", "NOISE", "EXT IN")):
        out.append(label(835, y, name, 24, INK, "start"))
        if y < 850:
            out.append(line(f"M832 {y+62.5}H1202", "#484038", 1.5))
    out += [
        label(1694, 706, "FILTER CONTOUR", 28),
        label(2278, 236, "LOUDNESS CONTOUR", 28),
        label(2277, 494, "REFERENCE TONE", 24, SECONDARY),
        line("M2277 609 V633 H2490 V418", SECONDARY, 2, 'stroke-dasharray="8 7" marker-end="url(#fine)"'),
        line("M2894 315V370H2656V444 M2656 394H2700 M2656 444H2700", SECONDARY, 2),
        label(2720, 394, "HOST / DEVICE", 24, align="start"),
        label(2720, 444, "STANDALONE FX → DEVICE", 22, align="start"),
        box((2543,557,3059,920), "#262421", "#675d51", 3),
        label(2568, 593, "SYSTEM", 29, align="start", stencil=True),
        line("M2506 652V909H2120", SECONDARY, 2, 'stroke-dasharray="12 5 2 5"'),
        line("M1550 909H1355V837H1321", SECONDARY, 2,
             'stroke-dasharray="12 5 2 5" marker-end="url(#fine)"'),
        label(1835, 909, "VOICE OUTPUT RETURN TO EXT PREAMP", 24, SECONDARY),
        line("M816 175H1160V221H1270", SECONDARY, 2,
             'stroke-dasharray="7 7" marker-end="url(#fine)"'),
        label(1065, 151, "PITCH / CUTOFF / WAVEFORM", 23, SECONDARY),
    ]
    # Neutral static artwork contains the steel, ink and fixed geometry. Moving hardware,
    # windows and lenses are independent layers in the assembled proof.
    for c in controls.values():
        if c["surface"] != "upper" or c.get("state_study_only"):
            continue
        x, y = c["pos"]
        if c["kind"] == "selector":
            out.append(selector_print(c))
        if c["kind"] in {"knob", "selector"} and c["caption"]:
            out.append(label(x, c["hit"][3]+10, c["caption"], 22))
    return "".join(out)


def upper_controls(controls):
    return "".join(
        control_art(c, print_legend=c["kind"] not in {"knob", "selector"})
        for c in controls.values() if c["surface"] == "upper" and not c.get("state_study_only")
    )


def rail_art(items):
    out = [shell(RAIL, BAY), rect(30, 932, 3048, 98, "#252320", "#705d4e")]
    for c in items.values():
        cid = c["id"]
        x, y = c["pos"]
        if cid == "rail.name":
            l, _, r, _ = c["hit"]
            out.append(glass((l-6, y-31, r+6, y+31)))
            continue
        caption = {"rail.prev":"◀", "rail.next":"▶", "rail.star":"☆", "rail.settings":"⚙"}.get(cid, c["label"])
        out.append(control_art(c, caption=caption))
    return "".join(out)


def page_art(controls, page, auxiliary="wheels"):
    out = [shell(BAY, H)]
    out.append(box((30,1050,359,1750), "#262421", "#776650", 3))
    out.append(box((370,1050,3078,1750), "#262421", "#776650", 3))
    if page in {"global","lfo","exp","arp","fx","fx_pins","presets"}:
        if page == "global":
            for x, name in ((652,"VOICES"),(1673,"STEREO"),(2736,"OUTPUT")):
                out.append(label(x, 1083, name, 31, stencil=True))
            for x in (966, 2395):
                out.append(line(f"M{x} 1070V1717", "#71594c"))
        elif page == "lfo":
            for i in range(4):
                x = 383.75 + 677.5*i
                out.append(rect(x, 1054, 655, 691, "#292621", "#645747", 4))
                out.append(label(x+490, 1084, f"LFO {i+1}", 31, stencil=True))
        elif page not in {"presets","fx_pins"}:
            y = 1079 if page != "fx" else 1178
            out.append(label(401, y, TITLES[page], 31, align="start", stencil=True))
    if page == "presets":
        # Four stock glass apertures. Preserve the drawer's dot-grid search and list.
        out.append(box((30,1050,3078,1750), "#292621", "#715f4e", 3))
        out += [glass((63,1092,750,1139)), glass((63,1151,750,1748)),
                glass((814,1092,2290,1748)), glass((2354,1285,3032,1748))]
        for x, word in ((63,"FIND"),(814,"PRESETS"),(2354,"PRESET")):
            out.append(label(x, 1073, word, 25, align="start", stencil=True))
    else:
        if auxiliary == "macro":
            out.append(label(194, 1061, "MACRO", 24, stencil=True))
    candidates = [c for c in controls.values() if c["surface"] in {page,"window"} or
                  page != "presets" and c["surface"] == auxiliary or
                  page == "fx_pins" and c["surface"] == "fx"]
    # Accidentals are drawn after the natural-key shapes, matching source hit priority.
    for c in sorted(candidates, key=lambda c: (c["kind"] == "black_key", c["pos"][1], c["pos"][0])):
        cid, kind = c["id"], c["kind"]
        if page == "presets" and cid == "presets.search":
            continue  # Glass above is the exact SEARCH aperture.
        words = c["label"]
        if page == "lfo" and words.startswith("LFO "):
            words = words.split(" ", 2)[-1].split(" (")[0]
        if page == "lfo" and cid.endswith(".scope"):
            words = ""
        if kind in {"display","field"} and (
            cid != "global.voice_field" and c["surface"] in {"global","macro","keys"}
            or cid.endswith(".readout")
        ):
            words = ""
        if c["surface"] == "wheels":
            words = {
                "note_priority":"NOTE PRIORITY","velocity_jack":"VELOCITY",
                "pitch_wheel":"PITCH","mod_wheel":"MOD",
            }.get(cid, words)
        if cid in {"octave_down","octave_up"}:
            words = "−" if cid.endswith("down") else "+"
        if cid.startswith("fx.slot"):
            if kind == "display":
                words = "SLOT " + cid.split(".")[1][-1]
            else:
                words = "ON"
        out.append(control_art(c, caption=words))
    return "".join(out)


def overlay_sheet(controls, surfaces):
    top = 22
    out = []
    for surface in surfaces:
        items = [c for c in controls.values() if c["surface"] == surface]
        top += 57
        out.append(label(50, top-13, surface.replace("_"," ").upper(), 39, align="start", stencil=True))
        rows = math.ceil(len(items)/5)
        out.append(rect(30, top+21, 3048, rows*91+18, "#22211e", "#685447", 3))
        for i, c in enumerate(sorted(items, key=lambda c: (c["pos"][1],c["pos"][0]))):
            x, y = 58 + (i%5)*600, top+34+(i//5)*91
            out.append(rect(x, y, 576, 68, "#302b24", "#665747", 3))
            caption = c["label"].replace("_", " ").upper()
            out.append(label(x+16, y+34, caption, 27, align="start"))
        top += rows*91+55
    return shell(0,top) + "".join(out), top


def part_study(controls, glyphs):
    out = [shell(0,1080), label(55,53,"PARTS AND DISPLAY STUDY",45,align="start",stencil=True)]
    samples = [
        ("volume","ROTARY POT"), ("osc2_frequency","LARGE POT"), ("osc1_waveform","DETENT SELECTOR"),
        ("main_output","ROCKER"), ("quality","3-POSITION TOGGLE"),
        ("osc2_timed","MOMENTARY KEY"), ("pitch_wheel","PERFORMANCE WHEEL"), ("power","POWER ROCKER"),
        ("power_lamp","PILOT JEWEL"), ("overload","OVERLOAD JEWEL"), ("velocity_jack","MODULATION JACK"),
        ("phones","PHONES · DORMANT"), ("velocity_lamp.5","VELOCITY LED"), ("quality_indicator","QUALITY WINDOW"),
    ]
    for index, (cid, words) in enumerate(samples):
        x, y = 170+(index%7)*455, 248+(index//7)*320
        c = controls[cid].copy()
        move(c, (x,y))
        out.append(control_art(c, caption="", state="pressed" if cid == "osc2_timed" else "study"))
        out.append(label(x, y+151, words, 27))
    for x, dy, words in ((2070,0,"RELEASED"),(2455,34,"DEPRESSED")):
        out.append(line(f"M{x-132} 810H{x+132}", "#6a5e50", 2))
        out.append(f'<path d="M{x-108} 837 L{x+111} {837+dy} L{x+111} {870+dy} L{x-108} 870Z" fill="url(#ivory)" stroke="#9e907d"/>')
        out.append(f'<path d="M{x-100} 809 L{x+6} {809+dy/2} L{x+6} {835+dy/2} L{x-100} 835Z" fill="url(#metal)" stroke="#736a5c"/>')
        out.append(disk(x-108, 853, 6, "#28231e"))
        out.append(label(x, 954, words, 27))
    hit = (1170, 808, 1368, 892)
    out += [
        glass((60,815,1000,889)), matrix(83,852,"CA-72  120 BPM  ▲ ★",6,glyphs),
        glass(hit), seven(hit,4,"-3.8"),
        label(60, 948, "STOCK DOT MATRIX", 25, SECONDARY, "start"),
        label(1269,948,"STOCK SEGMENTS",25,SECONDARY),
        label(2265,1008,"WHITE AND BLACK KEYS · HINGE TRAVEL",25,SECONDARY),
    ]
    return "".join(out)



def dynamic_study(controls, rail_variants, glyphs):
    """Examples of the source glyphs in actual glass positions plus dormant hardware."""
    rail = rail_art(rail_variants["plugin"])
    rail += matrix(316, 980, "DARK STEEL", 5, glyphs)
    rail += matrix(280, 980, "★", 5, glyphs)
    rail += matrix(1900, 980, "▼", 5, glyphs)
    out = [rail, page_art(controls, "presets")]
    for x,y,word,pitch in (
        (78,1116,"STEEL",4.5), (79,1185,"FIND BY TAG",4),
        (827,1168,"DARK STEEL",4), (827,1204,"OPEN CIRCUIT",4),
        (2371,1320,"DARK STEEL",4),
    ):
        out.append(matrix(x,y,word,pitch,glyphs))
    return "".join(out)


def anchored_overlay(controls, rail_variants):
    """A settings menu attached to the source settings control, shown over GLOBAL."""
    out = [upper_plate(controls), upper_controls(controls), rail_art(rail_variants["plugin"]),
           page_art(controls, "global")]
    # The stock menu opens below the top-right settings key. The fit logic in learn.rs
    # chooses live rows, columns, width and height. This is one representative envelope.
    right, top = 3055, 1017
    names = ("LOOK", "LETTERING", "PRINT", "DIALS", "HOVER CABLES",
             "WINDOW SIZE", "WHEEL SOURCE", "MPE OPTIONS", "WHAT’S NEW")
    out.append(rect(right-524, top, 524, 67+52*len(names), "#171613", "#9a8269", 4))
    out.append(label(right-493, top+32, "SETTINGS", 30, align="start", stencil=True))
    for i, name in enumerate(names):
        y = top + 67 + i*52
        out.append(rect(right-506, y-18, 483, 46, "#312a23", "#54473a", 3))
        out.append(label(right-488, y+5, name, 25, align="start"))
        out.append(label(right-42, y+5, "›", 30, align="end"))
    return "".join(out)


def dormant_study(controls):
    out = [shell(0,600), label(54,54,"DORMANT JACKS · QUALITY STATES",39,align="start",stencil=True)]
    for x,name in ((256,"GLIDE"),(592,"DECAY"),(928,"PHONES")):
        c = controls["phones"].copy()
        move(c, (x,253))
        out.append(control_art(c, caption=""))
        out.append(label(x,373,name,28))
    for x,name,description in ((1360,"SHUTTER CLOSED","No live light"),
                               (1810,"LO","Stock wheel and hamster"),
                               (2260,"HI","Stock amber lamp"),
                               (2710,"ULTRA","Stock Tesla lens")):
        out.append(glass(centered((x,253),188,142)))
        out.append(label(x,373,name,28))
        out.append(label(x,421,description,24,SECONDARY))
    out.append(label(54,537,"Quality mechanisms are sourced from CA-72 Worn artwork at compositing time.",26,SECONDARY,"start"))
    return "".join(out)


def source_comparison(controls):
    out = [shell(0,955), label(72,44,"STOCK CA-72 · CENTRES AND HIT BOUNDS",34,align="start",stencil=True)]
    for c in controls.values():
        if c["surface"] != "upper":
            continue
        x, y = c["source_pos"]
        a,b,r,d = c["source_hit"]
        out.extend((
            box((a,b,r,d),"#332e27","#695a49",3),
            disk(x,y,5,INK),
            label(x,d+13,c["id"].replace("_"," ").upper(),18,SECONDARY),
        ))
    return "".join(out)


def write(path, value):
    if not path.exists() or path.read_text() != value:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)


def official_source(controls):
    stock = {c["param"]: c for c in OFFICIAL["control"]}
    fixtures = OFFICIAL["fixtures"]
    for cid, c in controls.items():
        c["source_pos"], c["source_hit"] = c["pos"].copy(), c["hit"].copy()
        c["geometry_basis"] = "planning snapshot"
        if c["surface"] != "upper":
            continue
        if cid in stock:
            x,y = stock[cid]["at"]
        else:
            name = {"power_lamp":"lamp", "quality_indicator":"ultra"}.get(cid, cid)
            x,y = fixtures[name][:2]
        c["source_pos"] = [x,y+130]
        offsets = upper_offsets(c, stock.get(cid, {}))
        if offsets is None:
            sx,sy = c["pos"]
            offsets = [v-(sx,sy)[i%2] for i,v in enumerate(c["hit"])]
        c["source_hit"] = around(c["source_pos"], offsets)
        c["geometry_basis"] = ("official fixture centre and snapshot body" if
                               c["kind"] in {"jack","lamp"} else "official arrangement and interact.rs")


def boxes_intersect(a,b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def static_check(snapshot, controls, rail_variants):
    assert sorted(controls) == sorted(c["id"] for c in snapshot), "Snapshot coverage changed"
    assert len({c["element"] for c in controls.values()}) == len(controls), "Duplicate scene element"
    upper_ids = [cid for group in UPPER.values() for cid in group]
    assert len(upper_ids) == len(set(upper_ids))
    assert set(upper_ids) == {cid for cid,c in controls.items() if c["surface"] == "upper"}
    assert len(SEGS) == 18
    assert all(c["element"] and c["states"] for c in controls.values())
    bodies = [c for c in controls.values() if c["surface"] == "upper"]
    targets = []
    for c in bodies:
        a,b,r,d = c["hit"]
        x,y = c["pos"]
        assert 0 <= a < x < r <= W and 0 <= b < y < d <= RAIL, c["id"]
        source = c["source_hit"]
        assert math.isclose(r-a, source[2]-source[0]) and math.isclose(d-b, source[3]-source[1]), c["id"]
        if not c.get("state_study_only"):
            targets.extend((c["id"], rect) for rect in [c["hit"],*c.get("legend_hit",[])])
    for i, (cid,a) in enumerate(targets):
        for other,b in targets[i+1:]:
            if cid != other:
                assert not boxes_intersect(a,b), f"Overlapping upper hit extents: {cid}, {other}"
    for mode, items in rail_variants.items():
        assert len(items) == (13 if mode == "plugin" else 14)
        for i, c in enumerate(items.values()):
            for other in list(items.values())[i+1:]:
                assert not boxes_intersect(c["hit"], other["hit"]), (mode,c["id"],other["id"])
    assert sum(c["kind"] == "white_key" for c in controls.values()) == 26
    assert sum(c["kind"] == "black_key" for c in controls.values()) == 18


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("kit_source", type=Path)
    parser.add_argument("--out", type=Path, default=DESIGN)
    args = parser.parse_args()
    snapshot = tomllib.loads(args.snapshot.read_text())
    controls = {c["id"]:c.copy() for c in snapshot["controls"]}
    official_source(controls)
    control_geometry(controls)
    rail_variants = rails(controls)
    static_check(snapshot["controls"], controls, rail_variants)
    glyphs = glyph_library(args.kit_source)
    for c in controls.values():
        if c["surface"] == "keys":
            c["geometry_basis"] = "keyboard.rs at F2" if c["id"].startswith("key.") else "planning snapshot"
        elif c["surface"] == "rail":
            c["geometry_basis"] = "strip.rs standalone and plugin rail hit branches"
        elif c["surface"] == "standalone":
            c["geometry_basis"] = "art.rs mirrored TEMPO assembly and tempo_key_hit"
        elif c["surface"] in OVERLAYS:
            c["geometry_basis"] = "snapshot state-study cells; live anchor belongs to source overlay"
    manifest = {
        "width": W, "upper_height": RAIL, "compact_height": BAY, "expanded_height": H,
        "status": "planning, pending live replay",
        "excluded": snapshot["excluded"],
        "source_inventory_sha256": sha256(args.snapshot.read_bytes()).hexdigest(),
        "plugin_kit_glyph_source_sha256": sha256(args.kit_source.read_bytes()).hexdigest(),
        "stock_dormant_fixtures": [
            {"id": "glide_jack", "source_pos": [88,1268], "body_radius": 22},
            {"id": "decay_jack", "source_pos": [88,1348], "body_radius": 22},
        ],
        "screen_variants": {
            "compact_grip": [W-44,BAY-44,W,BAY],
            "rails": {
                mode: {cid: {"position": c["pos"], "hit": c["hit"]} for cid,c in items.items()}
                for mode,items in rail_variants.items()
            },
        },
        "controls": list(controls.values()),
    }
    # Store one record per line so placement changes are easy to compare in a diff.
    entries = manifest.pop("controls")
    index = json.dumps(manifest, indent=2, ensure_ascii=False)[:-2]
    write(args.out / "placement.json", index + ',\n  "controls": [\n' +
          ",\n".join("    "+json.dumps(c, ensure_ascii=False) for c in entries) + "\n  ]\n}\n")

    def save(name, body, view=(0,0,W,H), width=DEFAULT_WIDTH):
        write(args.out/"proofs"/(name+".svg"), document(name.replace("-"," ").title(), body, view, width))

    plate = upper_plate(controls)
    upper = plate + upper_controls(controls)
    plug_rail = rail_art(rail_variants["plugin"])
    app_rail = rail_art(rail_variants["standalone"])
    grip = controls["window.grip"].copy() if "window.grip" in controls else next(
        c.copy() for c in controls.values() if c["surface"] == "window"
    )
    grip["hit"] = manifest["screen_variants"]["compact_grip"]
    compact = upper + plug_rail + control_art(grip)
    save("default", upper + plug_rail + page_art(controls,"global"))
    save("default-3840-vector", upper + plug_rail + page_art(controls,"global"), width=3840)
    save("compact", compact, (0,0,W,BAY))
    save("upper-plate", plate, (0,0,W,RAIL))
    save("rails", plug_rail + f'<g transform="translate(0 166)">{app_rail}</g>' +
         label(50,903,"PLUG-IN",32,align="start",stencil=True) +
         label(50,1069,"STANDALONE",32,align="start",stencil=True), (0,877,W,330))
    save("standalone-corner", upper + app_rail + "".join(
        control_art(c, caption="" if c["id"].endswith("tempo") else c["label"])
        for c in controls.values() if c["surface"] == "standalone"
    ), (0,0,W,BAY))
    for page in TITLES:
        if page == "global":
            continue
        mode = app_rail if page in {"fx","fx_pins"} else plug_rail
        save(page.replace("_","-"), mode + page_art(controls,page), (0,RAIL,W,H-RAIL))
    save("macro", plug_rail + page_art(controls,"global","macro"), (0,RAIL,W,H-RAIL))
    for name,surfaces in (
        ("overlay-settings", ("settings","settings_submenu","standalone_settings")),
        ("overlay-parameter", ("parameter_menu","lfo_menu","modulation_overlay")),
        ("overlay-library", ("preset_list","preset_edit","midi_list","notices")),
        ("overlay-effects", ("fx_browser",)),
    ):
        artwork,height = overlay_sheet(controls,surfaces)
        save(name, artwork, (0,0,W,height))
    save("parts", part_study(controls,glyphs), (0,0,W,1080))
    save("dormant", dormant_study(controls), (0,0,W,600))
    save("preset-display-state", dynamic_study(controls,rail_variants,glyphs), (0,RAIL,W,H-RAIL))
    save("overlay-settings-open", anchored_overlay(controls,rail_variants), (0,0,W,H))
    save("source-placement", source_comparison(controls)+f'<g transform="translate(0 985)">{upper}</g>'
         + label(72,977,"RED DIAGONAL · PROPOSED",33,align="start",stencil=True), (0,0,W,1910))
    groups = Counter(c["surface"] for c in controls.values())
    params = {p for c in controls.values() for p in c["param"]}
    print(f"Planning snapshot: {len(entries)} entries, {len(params)} unique mapped parameter IDs, "
          f"{sum(not c['param'] for c in entries)} parameter-free entries, {len(snapshot['excluded'])} exclusions")
    print("Entries by surface:", ", ".join(f"{s}={n}" for s,n in sorted(groups.items())))
    print("Static checks PASS: snapshot IDs, unique scene names, state lists, upper bounds and overlap, "
          "rail variants and overlap, key counts, source dot and segment definitions")
    print("Live source replay, scene/export checks and runtime interaction remain pending.")


if __name__ == "__main__":
    main()
