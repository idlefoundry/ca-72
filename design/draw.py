#!/usr/bin/env python3
"""Draw the Field Green Shortwave concept from the checked planning snapshot."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import combinations
import json
from math import cos, radians, sin, hypot
from pathlib import Path
import re
import subprocess
import tomllib

import cairo

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "crates/ca72-panel/src"
PLUGIN = ROOT / "crates/ca72-plugin/src"
WIDTH, FULL, COMPACT = 3108, 1970, 1170
SHIFT = 174
INK, GREEN, AMBER = "#f3edcd", "#bacc83", "#ffb06e"
STUDIES = {
    "presets", "preset_list", "preset_edit", "fx_browser", "settings", "settings_submenu",
    "midi_list", "modulation_overlay", "parameter_menu", "lfo_menu", "notices",
    "standalone_settings",
}
DORMANT = {"phones"}
CONDITIONAL = {f"osc{i}_shape_mod" for i in range(1,4)}
# Centres in the new face, measured from its upper left, and printed captions.
UPPER = {
    "osc1_range": (297, 255, "RANGE"), "osc1_waveform": (740, 255, "WAVEFORM"),
    "osc2_range": (297, 462, "RANGE"), "osc2_frequency": (520, 462, "FREQUENCY"),
    "osc2_waveform": (740, 462, "WAVEFORM"), "osc3_range": (297, 669, "RANGE"),
    "osc3_frequency": (520, 669, "FREQUENCY"), "osc3_waveform": (740, 669, "WAVEFORM"),
    "osc3_control": (879, 685, "KYBD"),
    "osc1_shape_mod": (857, 346, "MOD"), "osc2_timed": (135, 529, "TIMED"),
    "osc2_shape_mod": (857, 553, "MOD"), "osc3_timed": (135, 736, "TIMED"),
    "osc3_shape_mod": (795, 773, "MOD"),
    "osc1_volume": (1170, 234, "LEVEL"), "osc1_on": (1320, 234, "ON"),
    "osc2_volume": (1170, 365, "LEVEL"), "osc2_on": (1320, 365, "ON"),
    "osc3_volume": (1170, 496, "LEVEL"), "osc3_on": (1320, 496, "ON"),
    "noise_volume": (1170, 627, "LEVEL"), "noise_on": (1320, 627, "ON"),
    "ext_volume": (1170, 758, "LEVEL"), "ext_on": (1320, 758, "ON"),
    "noise_type": (1434, 617, "TYPE"), "overload": (1440, 760, "OVLD"),
    "feedback": (2170, 948, "FEEDBACK"),
    "cutoff": (1620, 282, "CUTOFF"), "emphasis": (1834, 282, "EMPHASIS"),
    "contour_amount": (2048, 282, "CONTOUR AMOUNT"),
    "filter_mode": (1620, 470, "MODE"), "filter_poles": (1834, 470, "POLES"),
    "filter_mod": (2048, 461, "FILTER MOD"),
    "keyboard_control_1": (1977, 548, "KEY CTL 1"), "keyboard_control_2": (2121, 548, "KEY CTL 2"),
    "filter_attack": (1620, 719, "ATTACK"), "filter_decay": (1834, 719, "DECAY"),
    "filter_sustain": (2048, 719, "SUSTAIN"),
    "loudness_attack": (2355, 318, "ATTACK"), "loudness_decay": (2598, 318, "DECAY"),
    "loudness_sustain": (2841, 318, "SUSTAIN"),
    "volume": (2355, 674, "VOLUME"), "main_output": (2598, 674, "MAIN OUTPUT"),
    "a440": (2841, 432, "A-440"),
    "phones": (2890, 749, "PHONES"), "tune": (282, 950, "TUNE"),
    "glide": (512, 950, "GLIDE"), "osc_mod": (830, 950, "OSC MOD"),
    "mod_mix": (1050, 950, "MOD MIX"),
    "quality": (2548, 947, "QUALITY"), "quality_indicator": (2680, 947, "QUALITY WELL"),
    "power": (2890, 948, "POWER"), "power_lamp": (2995, 948, "ON"),
}
SHORT = {
    "note_priority": "NOTE PRIORITY", "mod_wheel": "MOD WHEEL", "pitch_wheel": "PITCH",
    "octave_down": "−", "octave_up": "+", "rail.star": "★", "rail.prev": "‹", "rail.next": "›",
    "rail.settings": "SETUP", "double": "DOUBLE DETUNE", "global.auto_gain.on": "AUTO GAIN",
    "pressure_mod": "PRESSURE MOD", "pressure_filter": "PRESSURE CUTOFF",
    "timbre_mod": "TIMBRE MOD", "timbre_filter": "TIMBRE CUTOFF",
}


def rust(path):
    return path.read_text(encoding="utf-8")


def set_box(row, x, y, w, h):
    row["pos"] = [x, y]
    row["hit"] = [x-w/2, y-h/2, x+w/2, y+h/2]


def dimensions(row):
    x0, y0, x1, y1 = row["hit"]
    return x1-x0, y1-y0


def source_inventory(snapshot):
    data = tomllib.loads(rust(snapshot))
    rows = {row["id"]: row for row in data["controls"]}
    assert len(rows) == len(data["controls"]), "duplicate snapshot id"
    power = rust(PANEL / "art.rs")
    width = float(re.search(r"pub const PW: f64 = (\d+)", power)[1])
    assert width == WIDTH
    editor = rust(PLUGIN / "editor.rs")
    for name, size in (("DEFAULT_WIDTH", 1380), ("MIN_WIDTH", 860)):
        assert re.search(rf"const {name}: u32 = {size};", editor)
    params_source = rust(PLUGIN / "params.rs").split("pub struct Ca72Params {", 1)[1].split("\n}", 1)[0]
    id_attr = r'#\[id = "([^"]+)"\]'
    params = set(re.findall(id_attr, params_source))
    lfo_source = rust(PLUGIN / "lfo.rs")
    for prefix, struct in re.findall(r'id_prefix = "([^"]+)".*?pub \w+: crate::lfo::(\w+)', params_source, re.S):
        body = lfo_source.split(f"pub struct {struct} {{", 1)[1].split("\n}", 1)[0]
        params.update(f"{prefix}_{name}" for name in re.findall(id_attr, body))
    mapped = [p for row in rows.values() for p in row["param"]]
    duplicates = sorted(p for p, n in Counter(mapped).items() if n > 1)
    assert not duplicates, duplicates
    missing = sorted(params - set(mapped) - data["excluded"].keys())
    extra = sorted((set(mapped) | data["excluded"].keys()) - params)
    assert not missing and not extra, (missing, extra)
    assert not set(mapped) & data["excluded"].keys()
    controls_source = rust(PANEL / "controls.rs")
    table = controls_source.split("pub const CONTROLS: [Control; 117] = [", 1)[1].split("\n];", 1)[0]
    panel_ids = re.findall(r'\b(?:\w+)\(\s*"([a-z0-9_]+)"\s*,\s*"', table)
    panel_ids.extend(re.findall(r'param: "([a-z0-9_]+)"', table))
    columns = controls_source.split("const LFO_COLUMNS:", 1)[1].split("\n];", 1)[0]
    lfo_ids = re.findall(r'"(lfo[1-4]_[a-z_]+)"', columns)
    panel_ids.extend(lfo_ids[int(column)*10+int(part)]
                     for column, part in re.findall(r"LFO_COLUMNS\[(\d)\]\[(\d)\]", table))
    assert len(panel_ids) == len(set(panel_ids)) == 117, panel_ids
    assert set(panel_ids) <= rows.keys(), sorted(set(panel_ids)-rows.keys())
    assert set(UPPER) == {r["id"] for r in rows.values() if r["surface"] == "upper"}
    print(f"Rust declarations: {len(params)} ids, {len(mapped)} mapped, {len(data['excluded'])} excluded, "
          f"0 missing, 0 extra, 0 duplicate; {len(panel_ids)} panel entries mapped")
    print("Excluded:", json.dumps(data["excluded"], ensure_ascii=False, sort_keys=True))
    print("Parameter IDs:", " ".join(sorted(params)))
    print("Panel IDs:", " ".join(sorted(panel_ids)))

    settings = rust(PLUGIN / "standalone_settings.rs")
    assert '(X + 45.0, 285.0, "REFRESH", true)' in settings
    assert re.search(r'\(X \+ 45\.0\.\.X \+ 330\.0\).*?self\.app\.refresh\(\)', settings, re.S)
    assert re.search(r'\(BUTTON_Y\.\.BUTTON_Y \+ 75\.0\)', settings)
    assert re.search(r'f if f == ROWS => \{\s*self\.local_error = self\.app\.refresh\(\)', settings)
    rows["standalone_settings.refresh"] = {
        "id": "standalone_settings.refresh", "kind": "button", "label": "REFRESH",
        "param": [], "surface": "standalone_settings", "element": "standalone_settings/refresh",
        "states": ["released", "pressed", "focus", "device inventory refreshed", "refresh error"],
        "pos": [547.5, 1547.5], "hit": [405, 1510, 690, 1585],
    }
    print("Audio & MIDI Refresh: source draw, pointer and Enter agree. Original hit [405, 1510, 690, 1585].")
    return rows, data["excluded"]


def place(rows):
    layout = tomllib.loads(rust(PANEL.parent / "packs/official/layout.toml"))
    rockers = {r["param"]: r["size"] for r in layout["control"] if "size" in r and r["param"] != "quality"}
    for id, row in rows.items():
        row["source_hit"] = row["hit"].copy()
        x, y = row["pos"]
        w, h = dimensions(row)
        if id in rockers:
            w = max(w, rockers[id][0] + 8)
            h = max(h, rockers[id][1] + 8)
        if id in UPPER:
            x, y, row["caption"] = UPPER[id]
            if id == "quality":
                w, h = 86, 128
            elif id == "phones":
                w = h = 68
            set_box(row, x, y, w, h)
            marks = selector_print(id) if row["kind"] == "selector" else []
            if marks:
                row["hit_rects"] = [row["hit"]]
                row["detent_angles"] = []
                for angle, (mark, _) in zip((-83.75,-50.25,-16.75,16.75,50.25,83.75), marks):
                    if mark:
                        rad = radians(angle)
                        lx, ly = x+sin(rad)*82, y-cos(rad)*82
                        row["hit_rects"].append([lx-18,ly-14,lx+18,ly+14])
                        row["detent_angles"].append(angle)
        elif row["surface"] == "rail":
            set_box(row, x, 1112, w if row["kind"] == "display" else w + 8, 74)
            if id not in {"rail.macro", "rail.star", "rail.settings", "rail.exp", "rail.fx"}:
                hosted_x = x + 100
                if id == "rail.name":
                    hosted_x, w = x + 50, w + 100
                row["hosted"] = [hosted_x-w/2, 1075, hosted_x+w/2, 1149]
                if id != "rail.name":
                    row["hosted"][0] -= 4
                    row["hosted"][2] += 4
        elif row["surface"] == "standalone":
            if row["kind"] == "button":
                w, h = w+8, h+12
            else:
                w, h = w+12, h+12
            set_box(row, x + 1900, 74, w, h)
        elif id == "resize_grip":
            set_box(row, WIDTH-45, FULL-30, 90, 60)
            row["compact"] = [WIDTH-44, COMPACT-44, WIDTH, COMPACT]
        elif row["surface"] not in STUDIES:
            if id == "note_priority":
                w, h = 124, 92
            if (row["surface"] == "global" and row["kind"] == "tab") or (
                row["surface"] == "arp" and row["kind"] == "button"
            ):
                h += 8
            if row["surface"] == "fx":
                if row["kind"] == "button":
                    h += 8
                else:
                    w, h = w + 12, h + 12
            if row["surface"] == "macro":
                x = 137 if x < 150 else 300
                number = int(id[5])
                y = 1081 + ((number-1)//2)*230
                if id.endswith(".name"):
                    w, h = w+8, h+8
                elif id.endswith(".jack"):
                    y += 177
                else:
                    y += 85
            if row["surface"] == "fx_pins" and row["kind"] == "knob":
                y += 31
            if row["surface"] == "wheels":
                x += 16
                if row["kind"] == "wheel":
                    y += 26
            if row["surface"] == "lfo" and id.endswith("_mode"):
                w, h = 124, 92
                y -= 12
            if row["surface"] == "lfo" and id.endswith("_level"):
                w = h = 60
            if id.startswith("key."):
                x0, y0, x1, y1 = row["hit"]
                if row["kind"] == "white_key":
                    y = (y0 + (y1-y0)*.66 + 5 + y1) / 2
                    row["front_sample"] = True
                row["hit"] = [x0, y0+SHIFT, x1, y1+SHIFT]
                row["pos"] = [x, y+SHIFT]
            else:
                set_box(row, x, y+SHIFT, w, h)
        row.setdefault("caption", SHORT.get(id, row["label"]))
        if row["surface"] == "lfo" and "_" in id:
            row["caption"] = id.split("_", 1)[1].upper()
            if id.endswith("_level"):
                row["caption"] = "OUT / LEVEL"
        if id.startswith("velocity_lamp."):
            row["caption"] = ""
        if row["surface"] in STUDIES:
            row["geometry_kind"] = "representative overlay"
        elif id in DORMANT:
            row["geometry_kind"] = "source dormant fixture"
        elif id in CONDITIONAL:
            row["geometry_kind"] = "conditional actuator; continuous waveform only"
        else:
            row["geometry_kind"] = "concept placement; source-sized hit extent"


def keyboard(rows):
    source = rust(PANEL / "keyboard.rs")
    assert "pub const KEYS: usize = 44;" in source and "root: 41," in source
    bed = [float(n) for n in re.search(r"const BED: \[f64; 4\] = \[(.*?)\]", source)[1].split(", ")]
    left, top, right, bottom = bed
    pitch = (right-left)/26
    blacks = {1:-.12, 3:.12, 6:-.15, 8:0, 10:.15}
    assert all(f"{note} => {delta:.2f}" in source for note, delta in blacks.items() if delta)
    assert "WHITE_H * 0.66" in source and "CLEARANCE: f64 = 3.0" in source
    assert "WHITE_GAP: f64 = 2.0" in source and "BLACK_H + 5.0" in source
    black_bottom = top+(bottom-top)*.66
    whites = 0
    boxes = []
    for note in range(41, 85):
        x = left+pitch*whites
        if note % 12 in blacks:
            centre = x-1+blacks[note % 12]*pitch
            boxes.append([centre-pitch/4, top, centre+pitch/4, black_bottom])
        else:
            boxes.append([x, top, x+pitch-2, bottom])
            whites += 1
    for i, box in enumerate(boxes):
        row = rows[f"key.{i+1}"]
        original = row["source_hit"]
        assert max(abs(a-b) for a, b in zip(box, original)) < .01, (row["id"], box, original)
        a, b, c, d = row["hit"]
        if row["kind"] == "white_key":
            is_black = lambda j: (41+j) % 12 in blacks and 0 <= j < len(boxes)
            stem_left = boxes[i-1][2]+3 if is_black(i-1) else a
            stem_right = boxes[i+1][0]-3 if is_black(i+1) else c
            notch = black_bottom+SHIFT+5
            row["hit_rects"] = [[stem_left, b, stem_right, notch], [a, notch, c, d]]
        else:
            row["hit_rects"] = [row["hit"]]
    print("Keyboard: all 44 source rectangles agree. White-key hit polygons preserve the source stem and front.")


def attrs(**values):
    return " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in values.items())


class Drawing:
    """The plate, part silhouettes and measured vector lettering are independent layers."""

    def __init__(self, height=FULL, static_only=False):
        self.height = height
        self.static_only = static_only
        self.static_ink = []
        self.svg = []
        self.letters = []
        self.bodies = []
        self.visible = {}
        self.ink = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
        self.ink.select_font_face("Liberation Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)

    def tag(self, tag, **values):
        self.svg.append(f"<{tag} {attrs(**values)}/>")

    def rect(self, x, y, w, h, fill, **style):
        self.tag("rect", x=x, y=y, width=w, height=h, fill=fill, **style)

    def circle(self, x, y, r, fill, **style):
        self.tag("circle", cx=x, cy=y, r=r, fill=fill, **style)

    def path(self, d, fill="none", **style):
        self.tag("path", d=d, fill=fill, **style)

    def legend(self, label, x, y, size=25, room=None, fill=INK, owner=None):
        if not label:
            return
        ctx = self.ink
        ctx.set_font_size(size)
        ctx.new_path()
        ctx.move_to(0, 0)
        ctx.text_path(label)
        x0, y0, x1, y1 = ctx.path_extents()
        squeeze = min(.9, room/(x1-x0)) if room else .9
        if squeeze < .68:
            raise ValueError(f"caption too condensed: {label} {squeeze:.2f}")
        dx, dy = x-(x0+x1)/2*squeeze, y-(y0+y1)/2
        commands = {0:"M", 1:"L", 2:"C", 3:"Z"}
        path = " ".join(commands[k]+" ".join(f"{n:.3f}" for n in coords)
                        for k, coords in ctx.copy_path())
        self.path(path, fill, transform=f"translate({dx:.4f} {dy:.4f}) scale({squeeze:.5f} 1)")
        self.static_ink.append(self.svg[-1])
        self.letters.append((label, owner, (dx+x0*squeeze, dy+y0, dx+x1*squeeze, dy+y1)))

    def arrow(self, d, dashed=False):
        self.path(d, stroke=GREEN, stroke_width=3, marker_end="url(#arrow)",
                  stroke_dasharray="11 10" if dashed else "none")

    def compartment(self, x, y, w, h):
        self.rect(x, y, w, h, "url(#enamel)", rx=12, stroke="#24291e", stroke_width=4)
        self.path(f"M{x+14} {y+h-12} H{x+w-14}", stroke="#77795a", stroke_opacity=".55")

    def case(self):
        h = self.height
        self.rect(0, 0, WIDTH, h, "#22271a", rx=30)
        self.rect(7, 7, WIDTH-14, h-14, "url(#cloth)", rx=25)
        self.rect(37, 26, WIDTH-74, h-52, "url(#enamel)", rx=11, stroke="#171d13", stroke_width=6)
        self.path(f"M21 35 V{h-35} M3087 35 V{h-35}", stroke="#a2a17b", stroke_opacity=".56",
                  stroke_width=2, stroke_dasharray="12 8")
        for x in (54, 3054):
            for y in (45, h-44):
                self.circle(x, y, 8, "#252a21", stroke="#8e9276", stroke_width=2)
                self.path(f"M{x-4} {y+3} l8 -6", stroke="#a1a58e", stroke_width=1.5)

    def write(self, path, width=WIDTH):
        height = round(self.height*width/WIDTH)
        defs = """<defs>
<linearGradient id="enamel" x2="100%" y2="18%" gradientUnits="userSpaceOnUse"><stop stop-color="#50573d"/><stop offset="1" stop-color="#3d452f"/></linearGradient>
<linearGradient id="phenolic" x2="68%" y2="100%"><stop stop-color="#494032"/><stop offset=".65" stop-color="#30281f"/><stop offset="1" stop-color="#222019"/></linearGradient>
<linearGradient id="glass" x2="20%" y2="100%"><stop stop-color="#151d18"/><stop offset="1" stop-color="#242c22"/></linearGradient>
<linearGradient id="ivory" x2="0%" y2="100%"><stop stop-color="#d8d0ad"/><stop offset=".9" stop-color="#b7ac88"/><stop offset="1" stop-color="#8c8367"/></linearGradient>
<pattern id="cloth" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="#3d422c"/><path d="M0 1H16M1 0V16" stroke="#5c6247" fill="none"/><path d="M0 5H16M0 10H16M6 0V16M11 0V16" stroke="#464b34" stroke-width=".6"/></pattern>
<marker id="arrow" refX="8" refY="5" markerWidth="10" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0L10 5L0 10Z" fill="#bacc83"/></marker>
</defs>"""
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                        f'viewBox="0 0 {WIDTH} {self.height}" preserveAspectRatio="xMidYMid meet">\n'
                        +defs+"\n"+"\n".join(self.svg)+"\n</svg>\n")


@lru_cache
def selector_print(id):
    art = rust(PANEL / "art.rs")
    key = None
    if id.startswith("osc") and id.endswith("_range"):
        key = "RANGES"
    elif id.endswith("_waveform") and id.startswith(("osc", "lfo")):
        key = "WAVES3" if id.startswith("osc3") else "WAVES12"
    elif id in {"filter_poles","filter_mode"}:
        key = {"filter_poles":"POLES","filter_mode":"MODES"}[id]
    if not key:
        return []
    strings = re.findall(r'(?m)^const (\w+): &str = "([^"]+)";', art)
    symbols = dict(strings)
    tokens = re.search(rf"const {key}: \[&str; 6\] = \[(.+?)\];", art)[1].split(", ")
    return [(symbols[token], True) if token in symbols else (token.strip('"'), False)
            for token in tokens]


def physical(d, row, *, caption=True, show_index=False, selected=False, pressed=False, strength=0):
    id, kind = row["id"], row["kind"]
    x, y = row["pos"]
    a, b, c, e = row["hit"]
    w, h = c-a, e-b
    title = row["caption"] if caption else ""
    first = len(d.svg)
    first_ink = len(d.static_ink)
    d.visible[id] = row
    if kind in {"knob", "selector"}:
        # Knob bodies and their printed scale are distinct parts of the drawing.
        r = min(w, h)/2-9
        outer = r+12
        marks = selector_print(id) if kind == "selector" else []
        angles = [-83.75,-50.25,-16.75,16.75,50.25,83.75] if marks else range(-130,131,26)
        for i, value in enumerate(angles):
            if marks and not marks[i][0]:
                continue
            angle = radians(value)
            dx, dy = sin(angle), -cos(angle)
            d.path(f"M{x+dx*outer:.2f} {y+dy*outer:.2f} l{dx*6:.2f} {dy*6:.2f}",
                   stroke=GREEN, stroke_width=2.6)
            d.static_ink.append(d.svg[-1])
            if marks:
                label, symbol = marks[i]
                lx,ly = x+dx*(outer+19), y+dy*(outer+19)
                if symbol:
                    d.path(label, stroke=INK,stroke_width=2.2,stroke_linejoin="round",
                           transform=f"translate({lx:.3f} {ly:.3f})")
                    d.static_ink.append(d.svg[-1])
                else:
                    d.legend(label,lx,ly,18,owner=id)
        d.circle(x+2, y+4, r+2, "#1c2117", opacity=".65")
        d.circle(x, y, r, "url(#phenolic)", stroke="#211d17", stroke_width=3)
        for angle in range(0, 360, 30):
            rad = radians(angle)
            dx, dy = sin(rad), cos(rad)
            d.path(f"M{x+dx*(r-7):.2f} {y+dy*(r-7):.2f} l{dx*7:.2f} {dy*7:.2f}",
                   stroke="#191912", stroke_width=4, stroke_linecap="round")
        d.circle(x, y, r-15, "url(#phenolic)", stroke="#5e5340", stroke_width=1.6)
        if show_index:
            d.path(f"M{x} {y-r+14} v23", stroke=GREEN, stroke_width=6, stroke_linecap="round")
        body = [x-r-1, y-r-1, x+r+4, y+r+6]
        d.legend(title, x, y-outer-(42 if marks else 20), 25, owner=id)
    elif kind == "switch":
        bw, bh = w-12, h-10
        d.rect(x-bw/2, y-bh/2, bw, bh, "#1d2118", rx=5)
        d.rect(x-bw/2+4, y-bh/2+4, bw-8, bh-8, "url(#phenolic)", rx=3,
               stroke="#625643", stroke_width=2)
        if bw > bh:
            d.path(f"M{x} {y-bh/2+6} V{y+bh/2-6}", stroke="#776c50", stroke_width=1)
        else:
            d.path(f"M{x-bw/2+6} {y} H{x+bw/2-6}", stroke="#776c50", stroke_width=1)
        if bw > bh:
            if len(title) > 7:
                d.legend(title, x, y-bh/2-17, 22, owner=id)
            else:
                d.legend(title, x, y, min(24, bh*.61), bw-12, owner=id)
        else:
            d.legend(title, x, y+bh/2+20, 21, owner=id)
        body = [x-bw/2, y-bh/2, x+bw/2, y+bh/2]
    elif kind in {"button", "tab"}:
        bw, bh = w-8, h-8
        dx = 3 if pressed else 0
        d.rect(x-bw/2, y-bh/2, bw, bh, "#272d22", rx=6, stroke="#242519", stroke_width=2)
        d.rect(x-bw/2+2, y-bh/2+2+dx, bw-4, bh-6-dx,
               "#6b7354" if selected else "url(#phenolic)", rx=4,
               stroke="#b9ca82" if selected else "#776953", stroke_width=1.7)
        if id.endswith(".menu"):
            d.path(f"M{x-5} {y-2}h10l-5 5Z", fill=INK)
        elif id == "rail.star":
            points = []
            for i in range(10):
                angle, radius = radians(i*36), 13 if i % 2 == 0 else 5.7
                points.append(f"{x+sin(angle)*radius:.2f},{y-cos(angle)*radius:.2f}")
            d.tag("polygon", points=" ".join(points), fill="none",stroke=INK,stroke_width=1.5)
        else:
            d.legend(title, x, y-1+dx/2, min(23, bh*.77), bw-9, owner=id)
        body = [x-bw/2, y-bh/2, x+bw/2, y+bh/2]
    elif kind == "toggle":
        r = min(w, h)*.26
        d.circle(x, y, r, "#24251c", stroke="#92927b", stroke_width=3)
        d.circle(x, y, r*.7, "#596052", stroke="#292d21", stroke_width=2)
        offset = -r*.5 if selected else 0
        d.circle(x, y+offset, r*.37, "#a8ad98", stroke="#31372a", stroke_width=2)
        d.legend(title, x, y-r-19, 23, owner=id)
        body = [x-r-2, y-r-2, x+r+2, y+r+2]
    elif kind == "wheel":
        bw, bh = w-11, h-10
        d.rect(x-bw/2, y-bh/2, bw, bh, "#23251b", rx=8, stroke="#1d2118", stroke_width=3)
        d.rect(x-bw/2+10, y-bh/2+10, bw-20, bh-20, "url(#phenolic)", rx=6, stroke="#726349", stroke_width=2)
        for dy in range(-84, 85, 14):
            d.path(f"M{x-bw/2+16} {y+dy} H{x+bw/2-16}", stroke="#1b1b13", stroke_width=3)
        if show_index:
            d.path(f"M{x-18} {y} h36", stroke=GREEN, stroke_width=4)
        d.legend(title, x, y-bh/2-17, 22, owner=id)
        body = [x-bw/2-2, y-bh/2-2, x+bw/2+2, y+bh/2+2]
    elif kind == "jack":
        r = min(w, h)/2-6
        d.circle(x, y, r, "#696857", stroke="#262b22", stroke_width=3)
        d.circle(x, y, r*.66, "#232820", stroke="#9c9b7e", stroke_width=2)
        d.circle(x, y, r*.37, "#101510")
        if id == "velocity_jack":
            d.legend("VELOCITY", x, y-r-17, 20, owner=id)
        elif id.endswith("_level"):
            d.legend("OUT", x, y-r-14, 19, owner=id)
        elif not id.startswith("macro"):
            d.legend(title, x, y-r-13, 20, owner=id)
        body = [x-r-2, y-r-2, x+r+2, y+r+2]
    elif kind == "lamp":
        if w < 20:
            d.rect(a+1, b+1, w-2, h-2, "#262921", rx=2, stroke="#909078", stroke_width=1)
            body = [a, b, c, e]
        else:
            r = min(w, h)/2-5
            d.circle(x, y, r, "#1f2119", stroke="#7c7d61", stroke_width=2)
            d.circle(x, y, r*.64, "#393125" if strength == 0 else f"#ff{int(90+strength*94):02x}{int(27+strength*93):02x}",
                     stroke="#191c15", stroke_width=2)
            d.path(f"M{x-r/3} {y-r/3} q{r/3} {-r/3} {r*2/3} {-r/8}", stroke="#86745d", stroke_width=2.2)
            d.legend(title, x, y-r-17, 21, owner=id)
            body = [x-r-1, y-r-1, x+r+1, y+r+1]
    elif kind in {"display", "row", "field"}:
        if id == "quality_indicator":
            d.circle(x, y, 47, "#22291e", stroke="#909276", stroke_width=3)
            d.circle(x, y, 41, "#252b21", stroke="#161b13", stroke_width=2)
            d.legend(title, x, y-66, 22, owner=id)
            body = [x-49, y-49, x+49, y+49]
        else:
            d.rect(a+2, b+2, w-4, h-4, "url(#glass)", rx=5, stroke="#72765f", stroke_width=2)
            if kind != "display":
                d.legend(title, x, y, min(h*.6, 25), w-12, owner=id)
            body = [a+1, b+1, c-1, e-1]
    elif kind == "grip":
        for p in (0, 10, 20):
            d.path(f"M{WIDTH-17-p} {d.height-12} l{p+3} {-p-3}", stroke="#9f9e7f", stroke_width=3,
                   stroke_linecap="round")
        body = [WIDTH-38, d.height-34, WIDTH-12, d.height-9]
    elif kind in {"white_key", "black_key"}:
        if kind == "white_key" and "hit_rects" in row:
            (l, t, r, n), (_, _, _, _) = row["hit_rects"]
            end = e-8 if pressed else e
            d.path(f"M{l} {t} H{r} V{n} H{c} V{end} H{a} V{n} H{l}Z",
                   "url(#ivory)", stroke="#716c54", stroke_width=1.4)
            d.path(f"M{a+4} {end-11} H{c-4}", stroke="#ece4be", stroke_width=2)
        else:
            end = e-(8 if pressed else 0)
            d.rect(a+1, b+1, w-2, end-b-1, "url(#phenolic)" if kind == "black_key" else "url(#ivory)",
                   rx=3, stroke="#1d2118", stroke_width=1.5)
            d.path(f"M{a+5} {end-12} H{c-5}", stroke="#726651", stroke_width=2)
        body = [a, b, c, e]
    else:
        raise ValueError((id, kind))
    if kind in {"white_key", "black_key"} and "hit_rects" in row:
        for box in row["hit_rects"]:
            d.bodies.append((id, box))
    else:
        d.bodies.append((id, body))
    if d.static_only:
        d.svg[first:] = d.static_ink[first_ink:] if (kind not in {"button","tab","switch"} or len(title)>7) else []
    else:
        d.svg[first:] = [f'<g id="{id}" data-kind="{kind}">', *d.svg[first:], "</g>"]


def upper(d, rows, standalone, conditional=False):
    d.legend("CA-72", 156, 69, 58)
    d.legend("FIELD GREEN SHORTWAVE", 506, 69, 32, fill=GREEN)
    d.path("M68 111H3040", stroke="#7d825e", stroke_width=2)
    for x, w in ((61, 876), (950, 523), (1486, 704), (2203, 844)):
        d.compartment(x, 165, w, 669)
    d.compartment(61, 849, 2986, 191)
    for label, x in (("OSCILLATORS", 513), ("MIXER", 1194), ("FILTER", 1832),
                     ("LOUDNESS VCA", 2618)):
        d.legend(label, x, 151, 31, fill=GREEN)
    d.arrow("M850 151H995")
    d.arrow("M1304 151H1720")
    d.arrow("M1925 151H2295")
    d.legend("LOUDNESS CONTOUR", 2598, 201, 27)
    d.legend("FILTER CONTOUR", 1834, 604, 27)
    d.path("M2230 487 H3018", stroke="#959979", stroke_width=1.4)
    d.legend("MAIN OUTPUT STAGE", 2610, 552, 27)
    d.arrow("M2610 449V521")
    d.arrow("M2610 576V609")
    d.arrow("M2610 728V769")
    if standalone:
        d.legend("FX", 2610, 794, 24, fill=GREEN)
        d.legend("TO AUDIO DEVICE", 2866, 794, 24, fill=GREEN)
        d.arrow("M2640 794H2737")
    else:
        d.legend("TO HOST", 2610, 794, 24, fill=GREEN)
    for label, y in zip(("OSC 1", "OSC 2", "OSC 3", "NOISE", "EXT"), (234,365,496,627,758)):
        d.legend(label, 1017, y, 27)
        d.arrow(f"M1066 {y} H1092")
    d.legend("LEVEL", 1060, 190, 18, fill=GREEN)
    for i, (osc_y, mixer_y) in enumerate(((255,234),(462,365),(669,496)), 1):
        d.legend(f"OSC {i}", 131, osc_y, 26)
        d.arrow(f"M918 {osc_y} H944 V{mixer_y} H974")
    for y in (383, 590):
        d.path(f"M73 {y} H195 M407 {y} H434 M602 {y} H631 M843 {y} H922",
               stroke="#8c8c6a", stroke_opacity=".67", stroke_width=2)
    d.legend("TUNING", 127, 910, 23, fill=GREEN)
    d.legend("OSC 3 + NOISE", 1344, 903, 23, fill=GREEN)
    d.legend("MOD WHEEL", 1512, 963, 22, fill=GREEN)
    d.legend("FILTER MOD", 1765, 936, 22, fill=GREEN)
    d.legend("OSC MOD", 1765, 992, 22, fill=GREEN)
    d.arrow("M1264 908 H1160 L1114 927", True)
    d.arrow("M1122 982 H1411", True)
    d.arrow("M1602 962 H1655 V936 H1684", True)
    d.arrow("M1655 962 V992 H1684", True)
    d.legend("VCA RETURN TO EXT", 1998, 1007, 19, fill=GREEN)
    d.arrow("M2277 452 H2221 V818 H2277 V939 H2245", True)
    d.arrow("M2090 978 H1904 V841 H1451 V819", True)
    d.path("M1171 786 V809 H1447", stroke="#929975", stroke_width=1.5)
    for id in UPPER:
        if id not in DORMANT and (conditional or id not in CONDITIONAL):
            physical(d, rows[id], caption=id not in {"osc1_volume","osc2_volume","osc3_volume","ext_volume","noise_volume"})
    if standalone:
        for row in rows.values():
            if row["surface"] == "standalone":
                physical(d, row)
        d.legend("TEMPO", 2150, 74, 21, fill=GREEN)


def copy_at(row, box):
    copy = row.copy()
    x, y, x1, y1 = box
    set_box(copy, (x+x1)/2, (y+y1)/2, x1-x, y1-y)
    return copy


def toolbar(d, rows, standalone):
    d.compartment(40, 1055, 3028, 108)
    for row in rows.values():
        if row["surface"] != "rail" or (not standalone and row["id"] == "rail.fx"):
            continue
        adapted = copy_at(row, row["hosted"]) if not standalone and "hosted" in row else row
        physical(d, adapted)


def page(d, rows, page_name, macros=False):
    base = "macro" if macros else "wheels"
    d.compartment(52, 1185, 331, 733)
    d.compartment(393, 1185, 2666, 733)
    d.legend("MACRO OUT" if macros else "PERFORMANCE", 217, 1205, 21, fill=GREEN)
    for id, row in rows.items():
        if row["surface"] == base:
            physical(d, row, caption=base != "macro" or row["kind"] != "knob")
    if macros:
        for i in range(1, 7):
            row = rows[f"macro{i}.name"]
            x, y = row["pos"]
            d.legend(f"M{i}",x-42,y-24,18,fill=GREEN)
    if page_name == "keys":
        d.legend("OCTAVE", 884, 1248, 25)
        d.rect(404, 1283, 2645, 634, "#20271b", rx=8, stroke="#798065", stroke_width=3)
    elif page_name == "lfo":
        for i in range(4):
            d.compartment(373+i*677.5, 1220, 670, 692)
            d.legend(f"LFO {i+1} / OUT", 675+i*677.5, 1226-18, 24, fill=GREEN)
    elif page_name == "global":
        for name, x in (("VOICE MODE", 673), ("STEREO MODE", 1418), ("PLACEMENT", 1928), ("OUTPUT", 2736)):
            d.legend(name, x, 1256, 24, fill=GREEN)
        d.legend("VOICE FIELD", 1673, 1689, 25, fill=GREEN)
    elif page_name == "exp":
        for label, x, y in (("PRESSURE", 1275, 1251), ("TIMBRE", 2480, 1251), ("VELOCITY", 2480, 1588)):
            d.legend(label, x, y, 26, fill=GREEN)
        for id, label in [("exp.input","INPUT"),("exp.last","LAST"),("exp.response","VELOCITY RESPONSE"),
                          ("exp.modulates","MODULATES")]:
            x,y = rows[id]["pos"]
            d.legend(label, x, y-dimensions(rows[id])[1]/2-16, 23)
    elif page_name == "arp":
        d.legend("ARPEGGIATOR", 820, 1245, 28, fill=GREEN)
        d.legend("CLOCK AND TIMING", 2300, 1229, 28, fill=GREEN)
    elif page_name == "fx":
        for i in range(1,5):
            x, _ = rows[f"fx.slot{i}.name"]["pos"]
            d.legend(f"SLOT {i}", x, 1237, 24, fill=GREEN)
            if i < 4:
                d.arrow(f"M{x+390:g} 1316 h19")
    for row in rows.values():
        if row["surface"] == page_name or (page_name == "fx" and row["surface"] == "fx_pins"):
            physical(d, row, caption=not (row["kind"] == "field" or row["id"].endswith(".menu")))


def dot_font(path):
    source = rust(path)
    section = source.split("const ASCII:", 1)[1].split("\n    ];", 1)[0]
    rows = re.findall(r'\[((?:0x[\da-fA-F]{2},?\s*){7})\]', section)
    assert len(rows) == 95
    return {chr(i+32): [int(h, 16) for h in re.findall(r"0x[\da-fA-F]{2}", row)]
            for i, row in enumerate(rows)}


def dots(d, label, x, y, glyphs, pitch=5.0):
    width = len(label)*6*pitch-pitch
    for i, c in enumerate(label):
        for j, bits in enumerate(glyphs[c]):
            for k in range(5):
                if bits & 1 << (4-k):
                    d.circle(x-width/2+(i*6+k)*pitch, y+(j-3)*pitch, pitch*.36, AMBER)


def segments(d, label, x, y):
    source = rust(PANEL / "strip/worn.rs").split("const SEGS:", 1)[1].split("\n    ];", 1)[0]
    font = dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", source))
    assert len(font) == 18
    strip = rust(PANEL / "strip.rs")
    pitch = float(re.search(r"DIGIT_PITCH: f64 = (\d+\.\d+)", strip)[1])
    h, w, t = 84*.64, pitch*.68, pitch*.19
    u = t/2+1.3
    y1, y2, y3, y4 = t/2+1.2, h/2-1.2, h/2+1.2, h-t/2-1.2
    shapes = {"a":(u,0,w-2*u,t), "g":(u,h/2-t/2,w-2*u,t), "d":(u,h-t,w-2*u,t),
              "f":(0,y1,t,y2-y1), "b":(w-t,y1,t,y2-y1), "e":(0,y3,t,y4-y3),
              "c":(w-t,y3,t,y4-y3)}
    for i, c in enumerate(label):
        d.svg.append(f'<g transform="translate({x+(i-len(label)/2)*pitch+(pitch-w)/2} {y-h/2}) skewX(-7)">')
        for key, (l,b,sw,sh) in shapes.items():
            d.rect(l, b, sw, sh, AMBER if key in font[c] else "#44362b", rx=1.7)
        d.svg.append("</g>")


def exemplar(d, x, y, w, h, kind, name, **state):
    row = {"id": re.sub("[^a-z0-9]+", "-", name.lower()).strip("-"), "kind": kind, "caption": ""}
    set_box(row, x, y, w, h)
    physical(d, row, **state)
    d.legend(name, x, y+h/2+25, 24)


def parts(d, glyphs):
    d.case()
    d.legend("FIELD GREEN SHORTWAVE  /  PARTS AND STATES", 1554, 91, 42, fill=GREEN)
    d.legend("FRONT ELEVATION AND TRAVEL DRAWINGS", 1554, 156, 26)
    for top in (205, 591, 983, 1370):
        d.compartment(75, top, 2958, 359)
    for x, w, h, kind, name, options in [
        (360,124,124,"knob","STANDARD POT",{"show_index": True}),
        (840,146,146,"knob","LARGE POT",{"show_index": True}),
        (1320,120,120,"selector","DETENT KNOB",{"show_index": True}),
        (1790,116,58,"switch","ROCKER",{}),
        (2260,86,128,"toggle","THREE-WAY LEVER",{"selected":True}),
        (2750,64,64,"jack","ASSIGNABLE JACK",{}),
    ]:
        exemplar(d, x, 355, w, h, kind, name, **options)
    for x, kind, name, pressed in [
        (420,"white_key","NATURAL RELEASED",False),(855,"white_key","NATURAL DEPRESSED",True),
        (1290,"black_key","SHARP RELEASED",False),(1735,"black_key","SHARP DEPRESSED",True),
        (2240,"button","BUTTON RELEASED",False),(2735,"button","BUTTON DEPRESSED",True),
    ]:
        w, h = {"white_key":(101,175),"black_key":(54,133),"button":(140,60)}[kind]
        exemplar(d, x, 724, w, h, kind, name, pressed=pressed)
        if kind.endswith("_key"):
            drop = 14 if pressed else 0
            d.path(f"M{x-80} 902h160 M{x-76} 882L{x+65} {882+drop}", stroke=GREEN, stroke_width=3)
            d.circle(x-75,882,5,INK)
    for x, level in ((340,0),(670,.22),(1000,.55),(1330,1)):
        exemplar(d, x, 1112, 80, 80, "lamp", f"LAMP {int(level*100)}%", strength=level)
    exemplar(d, 1750, 1138, 109, 210, "wheel", "PERFORMANCE WHEEL", show_index=True)
    exemplar(d, 2250, 1112, 530, 65, "display", "DOT MATRIX")
    dots(d, "FIELD LOG 02", 2250, 1112, glyphs)
    exemplar(d, 2772, 1112, 190, 84, "display", "SEVEN SEGMENT")
    segments(d, "025", 2772, 1112)
    for i, (name, desc) in enumerate((
        ("LO", "BRASS WHEEL AND HAMSTER"), ("HI", "AMBER FILAMENT"),
        ("ULTRA", "COBALT LENS AND COIL"), ("HIDDEN", "FLUSH PANEL"),
    )):
        x = 450+i*735
        d.legend(name, x, 1422, 28, fill=GREEN)
        if name != "HIDDEN":
            d.circle(x, 1521, 64, "#252b20", stroke="#81816a", stroke_width=2.5)
        if name == "LO":
            d.circle(x, 1521, 48, "#28251b", stroke="#ba9a5e", stroke_width=4)
            for angle in range(0, 360, 45):
                rad = radians(angle)
                d.path(f"M{x} 1521l{46*cos(rad):.2f} {46*sin(rad):.2f}", stroke="#9e8050", stroke_width=2.5)
            d.tag("ellipse", cx=x+3, cy=1543, rx=29, ry=17, fill="#a47b4d")
            d.circle(x+23,1534,11,"#b18d66")
        elif name != "HIDDEN":
            color = "#785325" if name == "HI" else "#303d64"
            d.circle(x,1521,48,color,stroke="#403729",stroke_width=5)
            d.path(f"M{x-20} 1538q15 -39 25 -3q11 21 17 -17",stroke=AMBER if name=="HI" else "#8795c7",
                   stroke_width=3)
        d.legend(desc, x, 1623, 24)
    d.legend("RIPSTOP / REINFORCEMENT GRID", 580, 1809, 26)
    d.rect(122, 1755, 190, 110, "url(#cloth)", rx=9, stroke="#2e3325", stroke_width=4)
    d.legend("SLOTTED RETAINER", 1535, 1809, 25)
    d.circle(1306,1809,23,"#616554",stroke="#92947f",stroke_width=2)
    d.path("M1295 1817l22 -16",stroke="#2c2d24",stroke_width=5)
    d.legend("RECESSED RESIZE NOTCHES", 2480, 1809, 26)
    d.path("M2175 1835l38 -38 M2190 1835l23 -23 M2204 1835l9 -9",stroke="#aaa68a",stroke_width=4)


STUDY_TITLES = {
    "presets":"PRESET DRAWER", "preset_list":"PRESET LIST / ROW AND TABS",
    "preset_edit":"PRESET SAVE, RENAME, TAG AND DELETE", "fx_browser":"EFFECT AND PARAMETER BROWSER",
    "settings":"SETTINGS MENU", "settings_submenu":"SETTINGS SUBMENUS",
    "midi_list":"MIDI CONTROLLER LIST", "modulation_overlay":"MODULATION MENUS AND VALUE OVERLAYS",
    "parameter_menu":"CONTEXT CHOICES", "lfo_menu":"LFO WAVEFORM MENU",
    "notices":"RELEASE NOTES, UPDATE AND ERROR", "standalone_settings":"AUDIO & MIDI",
}
OVERLAY_TEXT = {
    "preset_list.preset_name": "FIELD LOG 02", "preset_list.preset_tags":"FACTORY / LEAD",
    "preset_list.star":"★", "preset_list.row":"SELECT PRESET",
    "settings.agents_allow":"ALLOW AGENTS", "settings.agents_off":"AGENTS OFF",
    "settings.audio_midi":"AUDIO & MIDI", "settings.whats_new":"WHAT’S NEW",
    "fx_browser.parameter_row":"PARAMETER", "fx_browser.effect_row":"EFFECT",
    "fx_browser.status":"SCAN STATUS", "fx_browser.search":"FIND EFFECT",
    "modulation_overlay.depth":"DEPTH", "modulation_overlay.lfo_edges":"LFO EDGES",
    "notices.standalone_error_close":"CLOSE", "notices.release_notes_close":"CLOSE NOTES",
    "preset_edit.edit_field":"PRESET NAME OR TAGS", "preset_edit.delete_message":"DELETE PRESET?",
    "keyboard_range":"F2 — C6",
}


def place_overlay(rows):
    groups = {
        "settings": ["look_realistic look_classic installed_look lettering_standard lettering_large print_standard print_quiet dials_semitones dials_hardware window_size",
                     "whats_new hover_cables wheel_source mpe_options audio_midi agents_allow agents_off agent_status agent_setup"],
        "settings_submenu": ["window_size_choice wheel_source_choice wheel_cc_choice",
                             "mpe_input timbre_rest quality_shutter", "midi_learn midi_cancel midi_remove midi_list"],
        "preset_list": ["row preset_name preset_tags star tag_chip update_status"],
        "preset_edit": ["edit_field save_name save_tags", "delete_message confirm cancel status"],
        "midi_list": ["row controller_value reserved status", "learn cancel remove"],
        "modulation_overlay": ["routing_cable assignment_ring source target midi_map_mark tooltip",
                               "depth value_entry entry_status assign remove remove_all",
                               "lfo_colour lfo_edges macro_colour macro_rename"],
        "notices": ["release_notes release_notes_scroll release_notes_close update",
                    "realtime standalone_error standalone_error_close settings_status"],
        "fx_browser": ["search effect_row replace remove retry status confirmation",
                       "all_parameters pinned_parameters parameter_row value step pin repin unpin"],
    }
    for surface, columns in groups.items():
        for i, names in enumerate(columns):
            for j, key in enumerate(names.split()):
                row = rows[surface+"."+key] if surface != "fx_browser" else rows["fx_browser."+key]
                w,h = dimensions(row)
                set_box(row, 690+i*810, 1290+j*68, max(w, 760), max(h, 48))
            # Standard mode for long settings lists uses two short columns.
    for i, key in enumerate(("name", "maker", "type", "recent")):
        set_box(rows["fx.order."+key], 466+430*i, 1250, 400, 52)
    # Browser and save actions inhabit a drawer in the assembled proof.
    for row in rows.values():
        if row["surface"] == "presets":
            x,y = row["pos"]
            w,h = dimensions(row)
            if row["kind"] == "button" and row["id"] != "presets.update":
                w, h = w+8, h+8
            if row["id"] == "presets.search":
                w, h = 687, 47
                row["caption"] = "FIND PRESET"
            if row["id"] == "presets.update":
                y -= 150
            set_box(row, x, y+SHIFT+61, w, h)
        if row["surface"] == "parameter_menu":
            w,h = dimensions(row)
            order = ("osc1_shape_mode","osc2_shape_mode","osc3_shape_mode","glide_range","midi_bend_range")
            set_box(row, 790 if row["id"].startswith("osc") else 2060,
                    1318+105*(order.index(row["id"]) % 3), max(w,960), h)
        if row["surface"] == "lfo_menu":
            i = int(row["id"][3])-1
            w,h = dimensions(row)
            set_box(row, 720+i*677.5, 1335 if row["id"].endswith("wave_mode") else 1422,
                    max(w,450), h)

    # Numeric bounds are from standalone_settings.rs, kept in source-scale units.
    source = rust(PLUGIN / "standalone_settings.rs")
    n = lambda name: float(re.search(rf"const {name}: f64 = (\d+\.\d+);", source)[1])
    x, y, w, h = (n(key) for key in ("X", "Y", "WIDTH", "HEIGHT"))
    row_y, row_h = n("ROW_Y"), n("ROW_H")
    assert "VALUE_X: f64 = X + 560.0" in source and "BUTTON_Y: f64 = Y + HEIGHT - 125.0" in source
    seq = ("output_device","output_channels","external_input","input_channels","sample_rate",
           "buffer_size","midi_inputs","midi_channel","tempo")
    for i, key in enumerate(seq):
        set_box(rows["standalone_settings."+key], x+w/2, row_y+i*row_h+row_h/2, w, row_h)
    button_y = y+h-125
    refresh = rows["standalone_settings.refresh"]
    assert refresh["hit"] == [x+45,button_y,x+330,button_y+75]
    for suffix, left, size in (("apply_done",x+w-365,315),("cancel",x+w-710,305)):
        set_box(rows["standalone_settings."+suffix], left+size/2, button_y+37.5,size,75)
    for key, cy in (("audio_backend",y+153),("error",y+1195),("tempo_source",y+1270)):
        set_box(rows["standalone_settings."+key], x+w/2, cy, w-100, 62)
    assert "let height = self.visible() as f64 * 64.0 + 72.0;" in source
    choice = rows["standalone_settings.menu_choice"]
    set_box(choice, (x+535+x+w-10)/2, row_y+row_h+32, w-545, 64)
    print("Audio & MIDI: nine 2380 × 90 row-focus regions; choice height 64; Refresh/Cancel/Apply or Done from press().")


def study_back(d, name):
    d.rect(45, 1171, 3018, 742, "#282e21", rx=15, stroke="#777d5e", stroke_width=3)
    d.legend(STUDY_TITLES[name], 1554, 1199, 26, fill=GREEN)
    d.path("M78 1223 H3030", stroke="#797c60", stroke_width=2)


def preset_composition(d, rows, glyphs):
    """Assembled preset drawer before the separate launcher/menu states."""
    study_back(d,"presets")
    for x,w,label in ((62,690,"FIND AND TAGS"),(808,1490,"PRESETS"),(2350,688,"PRESET DETAILS")):
        d.legend(label, x+w/2, 1285, 23, fill=GREEN)
        d.rect(x,1310,w,548,"#182219",rx=7,stroke="#717960",stroke_width=3)
    for id,row in rows.items():
        if row["surface"] == "presets":
            if row["kind"] == "tab":
                d.visible[id] = row
                dots(d,row["caption"],*row["pos"],glyphs,pitch=3)
            else:
                physical(d,row)
    for i,(name,tags) in enumerate((("FIELD LOG 02","FACTORY   LEAD"),("NIGHT WATCH","FACTORY   BASS"),
                                   ("CAMP SIGNAL","YOURS     PAD"),("DRIFT TRACE","YOURS     KEYS"))):
        y = 1418+i*56
        if i == 0:
            d.rect(823,y-23,1460,46,"#2e3d26",rx=3)
        d.circle(855,y,9,"none",stroke=AMBER,stroke_width=2)
        dots(d,name,1080,y,glyphs,pitch=4.3)
        dots(d,tags,1700,y,glyphs,pitch=4.3)
    for i,name in enumerate(("LEAD","BASS","PAD","KEYS")):
        dots(d,name,260,1430+i*52,glyphs,pitch=4.1)
    dots(d,"FIELD LOG 02",2679,1625,glyphs,pitch=4.0)
    dots(d,"FACTORY / LEAD",2679,1685,glyphs,pitch=3.8)
    d.legend("ILLUSTRATIVE PRESET CONTENTS",1554,1910,22,fill=GREEN)


def overlay_row(d, row):
    row = row.copy()
    row["caption"] = OVERLAY_TEXT.get(row["id"], row["caption"])
    if row["kind"] == "button" or row["kind"] == "tab":
        physical(d, row)
    else:
        if row["kind"] == "display":
            row["kind"] = "row"
        physical(d, row)


def settings(d, rows):
    x, y, w, h = 360, 155, 2380, 1480
    d.rect(37, 28, WIDTH-74, FULL-56, "#171d15", opacity=".7")
    d.letters.clear()
    d.bodies.clear()
    d.visible.clear()
    d.rect(x, y, w, h, "#323a29", rx=18, stroke="#889170", stroke_width=4)
    d.legend("AUDIO & MIDI", 1550, 235, 50, fill=GREEN)
    for row in rows.values():
        if row["surface"] != "standalone_settings":
            continue
        id = row["id"]
        if id.endswith((".refresh", ".cancel", ".apply_done")):
            row = row.copy()
            row["caption"] = "DONE" if id.endswith(".apply_done") else row["caption"]
            physical(d, row)
        elif id.endswith((".audio_backend", ".error", ".tempo_source", ".menu_choice")):
            continue  # context is drawn separately from the rows
        else:
            a, b, c, e = row["hit"]
            d.rect(a+40,b+3,c-a-80,e-b-6,"#232b20",rx=3,stroke="#657055",stroke_width=2)
            d.legend(row["caption"],a+275,(b+e)/2,30,440,owner=id)
            d.legend("CHOOSE  ›",c-175,(b+e)/2,27,fill=GREEN,owner=id)
            d.visible[id] = row
    for key, label in (("audio_backend","SYSTEM AUDIO BACKEND"),("error","DEVICE STATUS / ERRORS"),
                       ("tempo_source","TEMPO APPLIES TO THE ARPEGGIATOR WHEN A HOST CLOCK IS ABSENT")):
        row = rows["standalone_settings."+key]
        x,y = row["pos"]
        d.legend(label,x,y,25,fill=GREEN,owner=row["id"])
        d.visible[row["id"]] = row


def route_study(d, rows, glyphs):
    x,y = rows["lfo1_level"]["pos"]
    tx,ty = rows["cutoff"]["pos"]
    d.path(f"M{x} {y} C{x+30} {y-335} {tx+500} {ty+370} {tx} {ty}",
           stroke="#1c2119", stroke_width=14, opacity=".8")
    d.path(f"M{x} {y} C{x+30} {y-335} {tx+500} {ty+370} {tx} {ty}",
           stroke=GREEN, stroke_width=6)
    d.circle(x,y,12,"#626a52",stroke=GREEN,stroke_width=2)
    d.circle(tx,ty,70,"none",stroke=GREEN,stroke_width=4)
    d.legend("LIVE EXAMPLE  /  LFO 1 → CUTOFF", 2060, 1935, 27, fill=GREEN)
    dots(d,"FIELD LOG 02",1053,1112,glyphs)


def intersects(a, b):
    return min(a[2],b[2]) - max(a[0],b[0]) > .001 and min(a[3],b[3]) - max(a[1],b[1]) > .001


def separation(a, b):
    return hypot(max(a[0]-b[2], b[0]-a[2], 0),max(a[1]-b[3], b[1]-a[3], 0))


def check_proof(d, name):
    """Illustrative layers have their own audits. Geometry applies to the interactive face proofs."""
    boxes = [(id, box) for id,row in d.visible.items() if id not in DORMANT
             for box in row.get("hit_rects", [row["hit"]])]
    for id, box in boxes:
        if not (0 <= box[0] < box[2] <= WIDTH and 0 <= box[1] < box[3] <= d.height):
            raise ValueError((name,"hit bounds",id,box))
    problems = []
    for (a,box), (b,other) in combinations(boxes,2):
        if a != b and intersects(box,other):
            problems.append(("HIT OVERLAP",name,a,b))
    min_gap = (1000,"","")
    for (t,a,box), (u,b,other) in combinations(d.letters,2):
        cap = min(box[3]-box[1],other[3]-other[1])
        gap = separation(box,other)
        min_gap = min(min_gap, (gap/cap,t,u))
        if gap < cap/2:
            problems.append(("LETTER GAP",name,t,u,f"{gap:.1f} / {cap/2:.1f}",a,b))
    for label, owner, box in d.letters:
        for id, other in d.bodies:
            if owner != id and intersects(box,other):
                problems.append(("BODY CAPTION",name,label,owner,id))
    for (a, box), (b, other) in combinations(d.bodies, 2):
        if a != b and intersects(box, other):
            problems.append(("BODY OVERLAP",name,a,b))
    for problem in problems:
        print(*problem)
    if problems:
        raise ValueError(f"{name}: {len(problems)} geometry errors")
    print(f"Proof {name}: {len(d.visible)} elements; {len(d.letters)} captions; "
          f"closest ink clearance {min_gap[0]:.2f} cap heights {min_gap[1:]}")


def make_panel(rows, page_name=None, standalone=False, macros=False):
    d = Drawing(FULL if page_name else COMPACT)
    d.case()
    upper(d, rows, standalone)
    toolbar(d, rows, standalone)
    grip = rows["resize_grip"]
    physical(d, copy_at(grip, grip["compact"]) if not page_name else grip)
    if page_name:
        page(d, rows, page_name, macros)
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--plugin-kit-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    glyphs = dot_font(args.plugin_kit_source)
    rows, excluded = source_inventory(args.snapshot)
    place(rows)
    keyboard(rows)
    place_overlay(rows)
    args.out.mkdir(parents=True,exist_ok=True)

    visible = set()
    def proof(d, name, audit=True):
        if audit:
            check_proof(d,name)
        visible.update(d.visible)
        for width, label in ((3840,"4k"), (1380,"default"), (860,"min")):
            d.write(args.out/f"{name}-{label}.svg",width)

    d = Drawing(COMPACT, static_only=True)
    d.case()
    upper(d, rows, False)
    d.compartment(40,1055,3028,108)
    proof(d,"00-bare-plate",False)
    proof(make_panel(rows,"global"),"01-host-global")
    proof(make_panel(rows),"02-host-collapsed")
    proof(make_panel(rows,"global",True),"03-standalone-global")
    proof(make_panel(rows,None,True),"04-standalone-collapsed")
    for i, name in enumerate(("keys","lfo","exp","arp","fx"),5):
        proof(make_panel(rows,name,standalone=name=="fx"),f"{i:02d}-{name}")
    proof(make_panel(rows,"global",macros=True),"10-macro-with-global")
    d = make_panel(rows,"global",macros=True)
    for i in range(1, 7):
        dots(d, f"MACRO {i}", *d.visible[f"macro{i}.name"]["pos"], glyphs, pitch=3.3)
    d.legend("LIVE EXAMPLE  /  MACRO NAMES", 1960, 1935, 25, fill=GREEN)
    proof(d,"10-macro-live-example")

    d = make_panel(rows, "lfo", True)
    route_study(d, rows, glyphs)
    proof(d,"11-antenna-field-live-example")
    d = make_panel(rows, "keys")
    for id, text in (("keyboard_range","F2 - C6"), ("rail.name","FIELD LOG 02")):
        dots(d,text,*d.visible[id]["pos"],glyphs,pitch=4.4 if id=="keyboard_range" else 5)
    d.legend("LIVE EXAMPLE  /  KEY RANGE AND PRESET", 1960, 1935, 25, fill=GREEN)
    proof(d,"12-key-range-live-example")
    d = Drawing(COMPACT)
    d.case()
    upper(d, rows, True, conditional=True)
    toolbar(d, rows, True)
    dots(d,"FIELD LOG 02",*d.visible["rail.name"]["pos"],glyphs)
    dots(d,"120 BPM",*d.visible["standalone.tempo"]["pos"],glyphs)
    d.legend("LIVE EXAMPLE  /  CONTINUOUS WAVEFORMS", 1220, 73, 24, fill=GREEN)
    proof(d,"12-waveform-live-example")
    d = make_panel(rows, "exp")
    segments(d,"-025",*d.visible["pressure_mod.readout"]["pos"])
    dots(d,"PRESSURE",*d.visible["exp.input"]["pos"],glyphs,pitch=4.0)
    dots(d,"CUTOFF",*d.visible["exp.modulates"]["pos"],glyphs)
    d.legend("LIVE EXAMPLE  /  EXPRESSION READOUTS", 2020, 1940, 25, fill=GREEN)
    proof(d,"12-expression-live-example")
    d = Drawing()
    parts(d,glyphs)
    proof(d,"13-parts-and-states")
    d = Drawing(COMPACT)
    d.case()
    d.legend("DORMANT SOURCE FIXTURE", 1554, 156, 38, fill=GREEN)
    d.legend("PHONES", 1554, 316, 31)
    physical(d,copy_at(rows["phones"],[1520,356,1588,424]),caption=False)
    d.legend("DIMMED JACK / NO ACTION",1554, 469, 27)
    proof(d,"14-dormant-phones")

    for index, surface in enumerate(STUDY_TITLES, 15):
        standalone = surface.startswith(("standalone","fx")) or surface == "settings"
        d = make_panel(rows, None, standalone)
        # Reframe the exact compact face to accept the lower drawer study.
        d.height = FULL
        original = d.svg
        d.svg = []
        d.case()
        d.svg.extend(original)
        d.visible.pop("resize_grip")
        d.bodies = [b for b in d.bodies if b[0] != "resize_grip"]
        if surface == "standalone_settings":
            settings(d,rows)
            proof(d,f"{index:02d}-audio-midi")
            d.rect(886,474,1857,286,"#242b20",rx=8,stroke=GREEN,stroke_width=3)
            d.legend("OUTPUT DEVICE CHOICES  /  ILLUSTRATIVE",1690,516,28,fill=GREEN)
            d.legend("SYSTEM DEFAULT",1570,593,29)
            d.legend("SPEAKERS",1570,671,29)
            visible.add("standalone_settings.menu_choice")
            proof(d,f"{index:02d}-audio-midi-choice",False)
            continue
        if surface == "presets":
            preset_composition(d, rows, glyphs)
        else:
            study_back(d,surface)
            for row in rows.values():
                if row["surface"] == surface:
                    overlay_row(d,row)
        d.legend("REPRESENTATIVE OVERLAY", 1554, 1940, 22, fill=GREEN)
        proof(d, f"{index:02d}-{surface.replace('_','-')}",False)
    d = make_panel(rows, "global")
    # The hosted menu applies no standalone options. Paint the proof over the lower bay.
    d.visible.clear()
    study_back(d,"settings")
    standalone_settings = {"audio_midi","agents_allow","agents_off","agent_status","agent_setup"}
    for id, row in rows.items():
        if row["surface"] == "settings" and id.split(".",1)[1] not in standalone_settings:
            overlay_row(d,row)
    d.legend("REPRESENTATIVE HOSTED SETTINGS", 1554, 1940, 22, fill=GREEN)
    proof(d,"19-settings-hosted",False)
    assert set(rows) <= visible, sorted(set(rows)-visible)
    print(f"Coverage: {len(rows)} canonical placements, {len(set(rows)-visible)} without evidence. "
          f"{sum(not r['param'] for r in rows.values())} placements owning no parameter.")
    print("Surface counts:", json.dumps(dict(sorted(Counter(r["surface"] for r in rows.values()).items()))))
    print("Placement IDs:", " ".join(sorted(rows)))
    (args.out/"controls.json").write_text(json.dumps(
        {"face":{"w":WIDTH,"full":FULL,"collapsed":COMPACT},"excluded":excluded,
         "controls":list(rows.values())},indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
