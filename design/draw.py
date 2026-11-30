#!/usr/bin/env python3
"""Build the Classroom Trainer SVG elevations, plot checks and drawing manifest."""
# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.69.1", "pillow==13.0.0"]
# ///
from collections import defaultdict
from functools import cache
from html import escape
import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import subprocess

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageStat

from replay import (DESIGN, ROOT, PANEL, PLUGIN, SNAPSHOT, centered, git, key_geometry,
                    read_snapshot, rail_geometry, require, settings_geometry, size, source,
                    upper_sizes, verify)

W, H, SHIFT = 3108, 1959, 160
RAIL, BAY = 1085, 1201
INK, SUB, BLUE, PAPER = "#142f49", "#45657a", "#bdddef", "#e7f1f4"
DARK, GLASS, IVORY, NICKEL = "#294760", "#17242b", "#f3ebda", "#a6b5b9"
RED, YELLOW, ROUTE_BLUE, AMBER = "#be4a46", "#e5b43a", "#316cb6", "#ffb363"
FONT = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
EM = FONT["head"].unitsPerEm
GLYPHS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()

UPPER = {
    "osc1_range": (315, 305), "osc1_waveform": (714, 305), "osc1_shape_mod": (829, 359),
    "osc2_range": (315, 510), "osc2_waveform": (714, 510), "osc2_shape_mod": (829, 564),
    "osc3_range": (315, 715), "osc3_waveform": (714, 715), "osc3_shape_mod": (829, 769),
    "osc2_frequency": (510, 510), "osc3_frequency": (510, 715),
    "osc2_timed": (510, 622), "osc3_timed": (510, 827), "osc3_control": (119, 736),
    "osc1_volume": (1000, 305), "osc2_volume": (1000, 510), "osc3_volume": (1000, 715),
    "osc1_on": (1145, 305), "osc2_on": (1145, 510), "osc3_on": (1145, 715),
    "noise_volume": (1323, 305), "noise_on": (1323, 441), "noise_type": (1323, 579),
    "ext_volume": (1323, 729), "ext_on": (1145, 817), "overload": (1312, 840),
    "cutoff": (1527, 305), "emphasis": (1740, 305), "contour_amount": (1953, 305),
    "filter_poles": (1527, 532), "filter_mode": (1740, 532), "filter_mod": (1953, 508),
    "keyboard_control_1": (1953, 631), "keyboard_control_2": (1740, 652),
    "filter_attack": (1527, 770), "filter_decay": (1740, 770), "filter_sustain": (1953, 770),
    "loudness_attack": (2183, 413), "loudness_decay": (2410, 413), "loudness_sustain": (2296, 668),
    "volume": (2667, 305), "main_output": (2910, 305), "a440": (2910, 465),
    "feedback": (2667, 556), "phones": (2910, 590),
    "quality": (2667, 786), "quality_indicator": (2836, 786),
    "power": (2980, 786), "power_lamp": (2980, 650),
    "tune": (395, 989), "glide": (708, 989), "mod_mix": (1165, 989), "osc_mod": (1510, 989),
}
LABELS = {
    "osc3_control": "KEY TRACK", "osc2_frequency": "PITCH", "osc3_frequency": "PITCH",
    "ext_volume": "EXT LEVEL", "ext_on": "EXT ON", "noise_volume": "NOISE LEVEL", "noise_type": "WHITE / PINK",
    "feedback": "FEEDBACK", "cutoff": "CUTOFF",
    "contour_amount": "ENV AMOUNT", "filter_poles": "POLES", "filter_mode": "MODE",
    "filter_mod": "FILTER MOD", "keyboard_control_1": "KEY TRACK 1",
    "keyboard_control_2": "KEY TRACK 2", "volume": "VOLUME", "main_output": "MAIN OUT",
    "power": "POWER", "standalone_settings.apply_done": "DONE", "quality": "QUALITY", "quality_indicator": "WINDOW", "note_priority": "PRIORITY",
    "mod_mix": "OSC 3 / NOISE MIX", "osc_mod": "OSC MOD", "mod_wheel": "MOD",
    "pitch_wheel": "PITCH", "rail.prev": "‹", "rail.next": "›", "rail.star": "FAV",
    "rail.settings": "⚙", "keyboard_range": "RANGE", "octave_down": "−", "octave_up": "+",
    "standalone.typing": "TYPE", "resizing": "RESIZE", "settings.whats_new": "WHAT’S NEW",
    "global.auto_gain.on": "ON", "exp.last": "LAST INPUT",
}
for n in range(1, 4):
    for suffix, title in (("range", "RANGE"), ("waveform", "WAVE"), ("shape_mod", "MOD"),
                          ("on", "ON"), ("volume", "LEVEL"), ("timed", "TIMED")):
        LABELS[f"osc{n}_{suffix}"] = title
for stem in ("filter", "loudness"):
    for tail in ("attack", "decay", "sustain"):
        LABELS[f"{stem}_{tail}"] = tail.upper()

OVERLAYS = {
    "settings": "Settings", "settings_submenu": "Settings choices", "midi_list": "MIDI mapping",
    "preset_edit": "Preset editing", "lfo_menu": "LFO waveform menus",
    "parameter_menu": "Oscillator, glide and bend menus",
    "modulation_overlay": "Modulation assignments", "notices": "Notices",
    "standalone_settings": "Audio & MIDI", "fx_browser": "Effect browser",
}
VIRTUAL = set(OVERLAYS) | {"preset_list"}


def translate(bounds, dx=0, dy=SHIFT):
    return [bounds[0] + dx, bounds[1] + dy, bounds[2] + dx, bounds[3] + dy]


def center(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def label(row):
    id_ = row["id"]
    if id_.startswith("lfo") and "_" in id_ and row["surface"] == "lfo":
        part = id_.split("_", 1)[1]
        return {"waveform": "WAVE", "level": "OUT", "polarity": "BI / UNI"}.get(part, part.upper())
    return LABELS.get(id_, row["label"])


def position(row, hit, provenance):
    row.update(hit=hit, pos=list(center(hit)), geometry=provenance)


def drawing_inventory(snapshot):
    inventory = read_snapshot(snapshot)
    rows = inventory["controls"]
    by_id = {r["id"]: r for r in rows}
    native_upper, native_rail = upper_sizes(), rail_geometry(True)
    settings = settings_geometry()
    for row in rows:
        id_, surface = row["id"], row["surface"]
        row["availability"] = "standalone" if (
            surface in ("standalone", "standalone_settings", "fx", "fx_pins", "fx_browser")
            or id_ in ("rail.fx", "settings.audio_midi", "notices.standalone_error",
                       "notices.standalone_error_close", "notices.realtime")
        ) else "dormant study only" if id_ == "phones" else "host and standalone"
        row.update(snapshot_hit=row["hit"][:], label=label(row))
        row["element"] = f"trainer/{row['element']}"
        row["source_hit"] = row["hit"] if surface not in VIRTUAL else None
        if surface == "lfo" and id_.endswith(("_mode", "_level")):
            w, h = (124, 92) if id_.endswith("_mode") else (60, 60)
            row["source_hit"] = centered(*center(row["hit"]), w, h)
            row["hit"] = row["source_hit"]
        if surface in ("global", "arp", "fx") and row["kind"] in ("button", "tab"):
            x, y = center(row["hit"])
            w, h = size(row["hit"])
            row["source_hit"] = centered(x, y, w, h+8)
            row["hit"] = row["source_hit"]
        if surface == "fx" and id_.endswith(".name"):
            x, y = center(row["hit"])
            row["source_hit"] = centered(x, y, 412, 62)
            row["hit"] = row["source_hit"]
        position(row, translate(row["hit"]), "Planning snapshot, translated to theme bay")
        if surface == "upper":
            if id_ == "quality_indicator":
                row["kind"] = "display"
            origin = native_upper.get(id_, row["snapshot_hit"])
            row["source_hit"] = origin
            bounds = centered(*UPPER[id_], *size(origin))
            position(row, bounds, "Classroom upper placement at source hit dimensions")
        elif surface == "rail":
            row["source_hit"] = native_rail[id_]
            position(row, translate(native_rail[id_]), "Source Effects rail hit math")
            plugin = rail_geometry(False).get(id_)
            row["host_hit"] = translate(plugin) if plugin is not None else None
        elif surface == "standalone":
            row["source_hit"] = centered(0, 0, *( (261, 82) if id_.endswith("tempo") else (94, 74) ))
            x = {"tempo": 2464, "typing": 2660, "midi": 2770, "panic": 2880}[id_.split(".")[1]]
            position(row, centered(x, 62, *size(row["source_hit"])), "Standalone plate/key source bounds")
        elif row["kind"] in ("white_key", "black_key"):
            index = int(id_.split(".")[1]) - 1
            native, polygon = key_geometry(index)
            row["source_hit"] = native
            position(row, translate(native), "keyboard::rect and keyboard::white_shape")
            if polygon:
                row["hit_polygon"] = [[x, y + SHIFT] for x, y in polygon]
                row["pos"][1] = (polygon[4][1] + polygon[3][1]) / 2 + SHIFT
        elif id_ in settings:
            row["source_hit"] = settings[id_]
            position(row, translate(settings[id_]), "Standalone Dialog::press")
        elif surface in VIRTUAL:
            position(row, translate(row["snapshot_hit"], dy=SHIFT + (96 if surface == "parameter_menu" else 0)),
                     "Representative virtual row, see surfaces.md")
        if surface == "lfo" and id_.endswith("_mono"):
            position(row, translate(row["hit"],dy=8), "Reflowed clear of source-sized MODE")
        if surface == "presets" and row["kind"] == "tab":
            position(row, centered(*row["pos"], size(row["hit"])[0], 48), "Enlarged preset filter tabs")
        if id_.endswith("_timed") or id_.endswith("_shape_mod"):
            if surface == "upper":
                row["cap_size"] = [86, 32]
    for i in range(1, 7):
        col, lane = (i - 1) % 2, (i - 1) // 2
        cx, y = 101 + col * 170, 1267 + lane * 224
        for suffix, cy in (("", y + 90), (".name", y + 8), (".jack", y + 184)):
            row = by_id[f"macro{i}{suffix}"]
            w,h = size(row["snapshot_hit"])
            if suffix == ".name":
                w,h = w+8,h+8
                row["source_hit"] = centered(*center(row["snapshot_hit"]), w, h)
            position(row, centered(cx, cy, w, h), "Reflowed macro at source hit dimensions")
    for id_, x, y, dimensions in [
        ("note_priority", 260, 1274, (124, 92)),
        ("retrigger", 260, 1381, (90, 46)),
        ("glide_on", 260, 1460, (90, 46)),
        ("decay_on", 260, 1539, (90, 46)),
        ("pitch_wheel", 100, 1739, (126, 276.5)),
        ("mod_wheel", 256, 1739, (126, 276.5)),
        ("velocity_jack", 87, 1466, (64, 64)),
    ]:
        row = by_id[id_]
        row["source_hit"] = centered(*center(row["snapshot_hit"]), *dimensions)
        position(row, centered(x, y, *dimensions), "Source left-hand hit metrics")
    position(by_id["resize_grip"], [W - 90, H - 60, W, H], "Source grip extent at new window edge")
    for i in range(1, 11):
        row = by_id[f"velocity_lamp.{i}"]
        position(row, centered(50 + (i-1) * 26, 1584, 17, 12), "VELOCITY indicator array")
    # Preset rows are a composite hit family sharing list and tag regions in native code.
    parts = {
        "row": (765, 1375, 1535, 1427), "star": (783, 1385, 826, 1417),
        "preset_name": (850, 1381, 1270, 1421), "preset_tags": (1290, 1381, 1508, 1421),
        "tag_chip": (99, 1375, 560, 1427), "update_status": (2360, 1760, 2985, 1813),
    }
    for part, rect in parts.items():
        position(by_id[f"preset_list.{part}"], list(rect), "Virtual preset-list prototype")
    return inventory


@cache
def glyph(name):
    pen = SVGPathPen(GLYPHS)
    GLYPHS[name].draw(pen)
    bounds = BoundsPen(GLYPHS)
    GLYPHS[name].draw(bounds)
    return pen.getCommands(), bounds.bounds, GLYPHS[name].width


def outlines(text):
    parts, xs, ys, cursor = [], [], [], 0
    for char in text:
        name = CMAP.get(ord(char), CMAP[ord("?")])
        path, bounds, width = glyph(name)
        if bounds:
            x0, y0, x1, y1 = bounds
            xs.extend((cursor + x0, cursor + x1))
            ys.extend((y0, y1))
            parts.append(f'<path d="{path}" transform="translate({cursor} 0)"/>')
        cursor += width
    return "".join(parts), (min(xs), min(ys), max(xs), max(ys))


def rect(box, color, stroke="none", sw=0, rx=0):
    x, y, _, _ = box
    w, h = size(box)
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{color}" stroke="{stroke}" stroke-width="{sw:g}"/>'


def circle(x, y, radius, color, stroke="none", sw=0):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" fill="{color}" stroke="{stroke}" stroke-width="{sw:g}"/>'


def path(d, color=INK, width=3, fill="none", extra=""):
    return f'<path d="{d}" stroke="{color}" stroke-width="{width:g}" stroke-linecap="round" stroke-linejoin="round" fill="{fill}" {extra}/>'


def polygon(points, fill, stroke="none"):
    return '<polygon points="' + " ".join(f"{x:g},{y:g}" for x, y in points) + f'" fill="{fill}" stroke="{stroke}"/>'


@cache
def masks():
    rev = re.search(r'plugin-kit-materials = .*?rev = "([a-f0-9]+)"', (PANEL / "Cargo.toml").read_text())[1]
    gitdb = os.environ.get("PLUGIN_KIT_GIT_DIR")
    if not gitdb:
        gitdb = next((Path.home() / ".cargo/git/db").glob("plugin-kit-*"))
    kit = subprocess.check_output(
        ["git", f"--git-dir={gitdb}", "show", f"{rev}:crates/plugin-kit-materials/src/lib.rs"], text=True
    )
    ascii_table = kit.split("const ASCII: [[u8; 7]; 95] = [", 1)[1].split("];", 1)[0]
    matrices = [tuple(int(b, 16) for b in re.findall(r"0x[0-9a-fA-F]+", line)) for line in
                re.findall(r"\[\s*((?:0x[\da-fA-F]+,?\s*){7})\]", ascii_table)]
    require(len(matrices) == 95, "Plugin-kit glyph table changed")
    segment = source(PANEL, "strip/worn.rs").split("const SEGS:", 1)[1].split("];", 1)[0]
    return dict(zip(map(chr, range(32, 127)), matrices)), dict(re.findall(r"\('(.{1})', \"([^\"]*)\"\)", segment)), rev


def dots(box, string, max_pitch=5.6):
    x, y = center(box)
    w, h = size(box)
    glyphs, _, _ = masks()
    stride = min(max_pitch, (w - 12) / (6 * len(string)), (h - 10) / 7)
    grid = [(i * 6 + col, r) for i, char in enumerate(string)
            for r, bits in enumerate(glyphs.get(char, glyphs["?"]))
            for col in range(5) if bits & (1 << (4 - col))]
    if not grid:
        return ""
    mid_column = (min(a for a, _ in grid) + max(a for a, _ in grid)) / 2
    mid_row = (min(b for _, b in grid) + max(b for _, b in grid)) / 2
    return "".join(circle(x + (a - mid_column) * stride, y + (b - mid_row) * stride,
                          stride * .35, AMBER) for a, b in grid)


def seven(box, string):
    _, segs, _ = masks()
    x, y = center(box)
    width, h = size(box)
    stride = min(44, (width - 12) / len(string), (h - 10) / 1.22)
    w, height, t = stride * .68, stride * 1.22, stride * .19
    gap = t / 2 + stride * .03
    middle = height / 2
    sections = {
        "a": (gap, 0, w - gap, t), "g": (gap, middle-t/2, w-gap, middle+t/2),
        "d": (gap, height-t, w-gap, height),
        "f": (0, gap, t, middle-1.2), "b": (w-t, gap, w, middle-1.2),
        "e": (0, middle+1.2, t, height-gap), "c": (w-t, middle+1.2, w, height-gap),
    }
    rendered = []
    for i, char in enumerate(string):
        left = x + (i - (len(string)-1)/2)*stride - w/2 + height*.06
        rendered.append(f'<g transform="translate({left:g} {y-height/2:g}) skewX(-7)">')
        for key, bounds in sections.items():
            rendered.append(rect(bounds, AMBER if key in segs.get(char, "") else "#3b332c", rx=t/2))
        rendered.append("</g>")
    return "".join(rendered)

class Elevation:
    def __init__(self, height=H):
        self.height = height
        self.parts = []
        self.text_bounds = []
        self.visible = []

    def add(self, svg):
        self.parts.append(svg)

    def caption(self, string, x, y, cap=23, max_width=None, fill=INK, align="center"):
        if not string.strip():
            return
        outline, (x0, y0, x1, y1) = outlines(string)
        scale = cap / (glyph(CMAP[ord("H")])[1][3])
        if max_width:
            scale = min(scale, max_width / (x1 - x0))
        width, actual_cap = (x1 - x0) * scale, (y1 - y0) * scale
        left = x if align == "left" else x - width / 2
        top = y - actual_cap / 2
        self.text_bounds.append((string, [left, top, left + width, top + actual_cap], cap))
        self.add(f'<g transform="translate({left - x0 * scale:g} {top + y1 * scale:g}) '
                 f'scale({scale:g} {-scale:g})" fill="{fill}" aria-label="{escape(string, quote=True)}">{outline}</g>')

    def svg(self, px, title):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{round(self.height * px/W)}" '
                f'viewBox="0 0 {W} {self.height}" preserveAspectRatio="none">'
                f'<title>{escape(title)}</title><defs>'
                '<marker id="arrow" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="12" '
                'markerHeight="12" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
                f'<path d="M 0 0 L 12 6 L 0 12 Z" fill="{INK}"/></marker></defs>'
                + "".join(self.parts) + "</svg>")

    def check(self, name):
        gaps = []
        ratios = []
        for i, (a, bounds, cap) in enumerate(self.text_bounds):
            require(bounds[0] >= 0 and bounds[2] <= W and bounds[1] >= 0 and bounds[3] <= self.height,
                    f"{name}: {a} outside face")
            for b, other, other_cap in self.text_bounds[i+1:]:
                dx = max(other[0]-bounds[2], bounds[0]-other[2], 0)
                dy = max(other[1]-bounds[3], bounds[1]-other[3], 0)
                gap = math.hypot(dx, dy)
                limit = min(cap, other_cap) / 2
                ratios.append(gap / (2 * limit))
                if gap < limit - .001:
                    gaps.append((round(gap, 3), a, b, limit))
        require(not gaps, f"{name}: caption margins {gaps[:24]}")
        return min(ratios, default=None)

    def control(self, row, sample=None, host=False, body=True):
        id_, kind = row["id"], row["kind"]
        b = row["host_hit"] if host and row["surface"] == "rail" else row["hit"]
        if b is None:
            return
        w, h = size(b)
        x, y = center(b)
        cap = row["label"]
        surface = row["surface"]
        self.visible.append(id_)
        self.add(f'<g data-control="{escape(id_)}" data-hit="{",".join(f"{v:g}" for v in b)}">')
        if kind in ("white_key", "black_key"):
            if body:
                dark = kind == "black_key"
                p = row.get("hit_polygon")
                self.add(polygon(p, IVORY) if p else rect(b, DARK, rx=4))
                if dark:
                    self.add(rect([b[0]+5, b[1]+6, b[2]-5, b[3]-12], "#375368", rx=3))
                else:
                    self.add(rect([b[0]+3, b[3]-16, b[2]-3, b[3]-2], "#b5aa96", rx=3))
        elif kind in ("knob", "selector"):
            r = min(w,h)/2 - 8
            if kind == "selector":
                r = min(r, 51)
            if w >= 95:
                for i in range(11):
                    angle = math.radians(-135 + i * 27)
                    a, c = math.sin(angle), -math.cos(angle)
                    if kind == "selector":
                        continue
                    self.add(path(f"M{x+a*(r+5):g} {y+c*(r+5):g} l{a*5:g} {c*5:g}", SUB, 2.7))
            if body:
                self.add(circle(x+1, y+3, r+1, "#7b9aac"))
                self.add(circle(x, y, r, INK))
                self.add(circle(x, y, r*.83, DARK, "#658094", 2))
                for i in range(18):
                    angle = math.radians(i * 20)
                    a, c = math.sin(angle), math.cos(angle)
                    self.add(path(f"M{x+a*r*.86:g} {y+c*r*.86:g} l{a*r*.11:g} {c*r*.11:g}", "#638092", 2))
                if sample is not None:
                    self.add(f'<g transform="rotate({sample} {x} {y})">'
                             + rect([x-2.2, y-r*.74, x+2.2, y-r*.42], IVORY, rx=2) + "</g>")
            self.caption(cap, x, b[3]+(11 if id_ in ("osc2_frequency","osc3_frequency") else 17), min(22, 15 if w < 55 else 22), 180)
        elif kind in ("switch", "button", "tab", "toggle"):
            cap_w, cap_h = row.get("cap_size", (w - 8, h - 8))
            if kind == "toggle":
                if surface in ("lfo","wheels"):
                    if body:
                        self.add(rect(centered(x,y,66,35),DARK,rx=8))
                        self.add(circle(x,y,13,NICKEL,DARK,2))
                        self.add(rect(centered(x,y,26,8),"#80919a",rx=3))
                    if surface == "lfo":
                        self.caption(cap, x, y-31, 17, 80)
                        self.caption("FREE", x-73,y, 13)
                        self.caption("RETRIG", x,y+27, 13)
                        self.caption("ENV", x+62,y, 13)
                    else:
                        self.caption(cap,x,y+34,21)
                        self.caption("LOW",x-49,y-27,13)
                        self.caption("LAST",x,y-27,13)
                        self.caption("HIGH",x+48,y-27,13)
                else:
                    if body:
                        self.add(rect(centered(x,y, min(51,w-10), min(73,h-12)), INK, rx=13))
                        self.add(circle(x,y, min(19,w*.23), NICKEL, DARK, 3))
                        self.add(rect(centered(x,y-(13 if sample == "selected" else 0), 10,38),
                                      "#80919a",rx=3))
                    self.caption(cap,x,b[3]+18,22,178)
                    if id_ == "quality":
                        self.caption("ULTRA",x-62,y-32,17)
                        self.caption("HI",x-52,y,17)
                        self.caption("LO",x-52,y+32,17)
            elif kind == "switch" and w < h:
                if body:
                    self.add(rect(centered(x,y,cap_w,cap_h), INK, rx=7))
                    self.add(rect(centered(x,y,cap_w-12,cap_h-17), DARK, "#6c899d", 2, 4))
                    self.add(path(f"M{x-12:g} {y:g}h24", NICKEL, 2))
                self.caption(cap, x, b[3]+16, 21, 177)
            else:
                if body:
                    dark = surface in ("rail", "standalone")
                    fill = YELLOW if sample == "selected" else DARK if dark else PAPER if kind != "switch" else IVORY
                    self.add(rect(centered(x, y+2, cap_w, cap_h), "#7994a3", rx=7))
                    self.add(rect(centered(x, y, cap_w, cap_h-3), fill, INK, 2, 7))
                    if id_ == "rail.star":
                        points = [(x + math.cos(math.radians(i*36-90)) * (19 if i%2 == 0 else 8),
                                   y + math.sin(math.radians(i*36-90)) * (19 if i%2 == 0 else 8))
                                  for i in range(10)]
                        self.add(polygon(points, PAPER if sample == "selected" else "none", PAPER))
                    elif surface == "fx_pins" and id_.endswith(".menu"):
                        self.add(path(f"M{x-5:g} {y-2:g}l5 5 5-5", INK, 2.5))
                    elif id_ in ("rail.prev", "rail.next"):
                        direction = 1 if id_.endswith("next") else -1
                        self.add(path(f"M{x-direction*7:g} {y-12:g}l{direction*12:g} 12l{-direction*12:g} 12",
                                      PAPER, 3))
                    elif id_ == "standalone.typing":
                        self.add(rect(centered(x,y,44,26), "none", PAPER if dark else INK, 2, 3))
                        for row_y in (-6, 0, 6):
                            self.add(path(f"M{x-15:g} {y+row_y:g}h30", PAPER if dark else INK, 2,
                                          extra='stroke-dasharray="3 3"' if row_y != 6 else ""))
                    elif id_ == "rail.settings":
                        self.add(circle(x,y,12,"none",PAPER if dark else INK,3))
                        for a in range(0,360,60):
                            self.add(f'<g transform="rotate({a} {x} {y})">' + path(f"M{x:g} {y-12:g}v-6", PAPER if dark else INK, 3) + "</g>")
                    else:
                        self.caption(cap, x, y, min(22, cap_h * .48), cap_w-14,
                                     PAPER if dark and sample != "selected" else INK)
        elif kind in ("display", "field"):
            if id_ == "quality_indicator":
                if body:
                    self.add(rect(b, NICKEL, INK, 2, 13))
                    self.add(rect([b[0]+9,b[1]+9,b[2]-9,b[3]-9], GLASS, rx=9))
                self.caption(cap, x, b[3]+21, 20, 182)
            else:
                if body:
                    self.add(rect(b, GLASS, "#738e9d", 2, 6))
                if sample and sample != "selected":
                    is_numeric = surface in ("global", "exp", "arp") and not id_.endswith(("field", "input", "last", "response", "modulates"))
                    self.add(seven(b, sample) if is_numeric else dots(b, sample))
                if (id_ == "keyboard_range" or id_.endswith(("voice_field", "response", "modulates"))):
                    self.caption(cap, x, b[1]-18, 19, min(180,w))
        elif kind == "jack":
            if id_ == "phones":
                if body:
                    self.socket(x,y,w/2,"#59676c")
                self.caption(cap + " · DORMANT", x, b[3]+17, 20, 178)
            else:
                if body:
                    self.socket(x,y,min(w,h)/2-6,
                                YELLOW if surface == "wheels" else RED if surface == "macro" else ROUTE_BLUE)
                if surface == "lfo":
                    self.caption("OUT",x,b[3]+18,21)
        elif kind == "lamp":
            if body:
                r = min(w,h)/2 - (2 if w < 20 else 8)
                self.add(circle(x,y,r,INK))
                self.add(circle(x,y,r*.67,"#805746" if id_ == "overload" else "#786546"))
                if sample == "lit":
                    self.add(circle(x,y,r*.52,AMBER))
            if surface != "wheels" and id_ != "power_lamp":
                self.caption(cap, x, b[3]+14, 19, 160)
        elif kind == "wheel":
            if body:
                self.add(rect(b, DARK, rx=12))
                self.add(rect([b[0]+16,b[1]+14,b[2]-16,b[3]-14], INK, rx=8))
                for dy in range(-105,105,21):
                    self.add(path(f"M{x-36:g} {y+dy:g}h72","#677e90",3))
            self.caption(cap, x, b[3]+18, 20)
        elif kind == "grip":
            for length in (18, 33, 48):
                self.add(path(f"M{b[2]-16-length:g} {b[3]-12:g}l{length} -{length}", SUB, 4))
        else:
            if body:
                self.add(rect(b, PAPER, "#7896a8", 2, 6))
                self.caption(cap, x, y, 24, w-20)
        self.add("</g>")

    def socket(self, x, y, radius, accent):
        self.add(circle(x,y,radius,accent, INK, 2.5))
        self.add(circle(x,y,radius*.67,NICKEL, INK, 1.5))
        self.add(circle(x,y,radius*.39,GLASS))


def arrow(s, d, dash=False):
    s.add(path(d, INK, 4, extra='marker-end="url(#arrow)" ' + ('stroke-dasharray="11 7"' if dash else "")))


def waveform(s, x, y, kind, scale=1):
    trace = {
        "triangle": "M-17 7L-8-7 0 7 9-7 17 7",
        "shark": "M-18 5L-5-7 2 7 16-5",
        "saw": "M-16 7L0-7V7L16-7",
        "reverse": "M-16-7L0 7V-7L16 7",
        "square": "M-17 7H-9V-7H8V7H17",
        "wide": "M-17 7H-13V-7H12V7H17",
        "narrow": "M-17 7H-5V-7H5V7H17",
        "low": "M-17-6H0Q7-6 17 7", "band": "M-17 7L-5-6H5L17 7",
        "high": "M-17 7Q-7-6 0-6H17", "notch": "M-17-6H-8L0 7 8-6H17",
    }[kind]
    s.add(f'<g transform="translate({x:g} {y:g}) scale({scale:g})">'
          + path(trace, INK, 3) + "</g>")


@cache
def native_waveforms():
    keys = {"triangle":"TRIANGLE", "shark":"SHARK", "saw":"SAWTOOTH", "reverse":"REVERSE",
            "square":"SQUARE", "wide":"WIDE", "narrow":"NARROW", "low":"LOWPASS",
            "band":"BANDPASS", "high":"HIGHPASS", "notch":"NOTCH"}
    art = source(PANEL, "art.rs")
    return {key: re.search(rf'const {constant}: &str = "([^"]+)"', art)[1]
            for key, constant in keys.items()}


def selector_legends(s, row):
    id_, (x,y) = row["id"], row["pos"]
    if id_.endswith("_range"):
        choices = ["LO", "32′", "16′", "8′", "4′", "2′"]
    elif id_.endswith("_waveform"):
        choices = ["triangle", "reverse" if id_ == "osc3_waveform" else "shark",
                   "saw", "square", "wide", "narrow"]
    elif id_ == "filter_poles":
        choices = ["1", "2", "3", "4"]
    elif id_ == "filter_mode":
        choices = ["low", "band", "high", "notch"]
    else:
        return
    start = 0 if len(choices) == 6 else 1
    for number, choice in enumerate(choices, start):
        angle = math.radians(-83.75 + number * 33.5)
        sx, sy = math.sin(angle), -math.cos(angle)
        gx, gy = x + sx*87, y + sy*87
        if id_.endswith("_range") or id_ == "filter_poles":
            s.caption(choice, gx, gy, 18)
        else:
            s.add(f'<g transform="translate({gx:g} {gy:g}) scale(1.15)">'
                  + path(native_waveforms()[choice], INK, 2.4) + "</g>")
        s.add(path(f"M{x+sx*57:g} {y+sy*57:g}l{sx*9:g} {sy*9:g}",INK,3))
        # Each selector retains its own individual legend click areas.
        if "legend_hits" not in row:
            row["legend_hits"] = []
        hit = centered(gx, gy, 36, 28)
        if hit not in row["legend_hits"]:
            row["legend_hits"].append(hit)


def base(s, standalone):
    s.add(rect((0, 0, W, s.height), INK))
    s.add(rect((17, 15, W-17, s.height-13), BLUE, "#7798ae", 3, 15))
    s.add(rect((24, 23, W-24, 103), DARK, rx=8))
    s.caption("CA-72", 59, 63, 47, fill=PAPER, align="left")
    s.add(path("M255 43V82", "#819cac", 2.5))
    s.caption("CLASSROOM TRAINER", 284, 63, 30, fill=PAPER, align="left")
    if standalone:
        s.caption("STANDALONE", 1845, 63, 22, fill=PAPER, align="left")
        s.caption("TEMPO", 2240, 63, 20, fill=PAPER, align="left")
    if s.height > RAIL:
        s.add(path(f"M24 {RAIL}H3084", INK, 4))


def upper(s, inventory, standalone=False, static=False, sample=False):
    base(s, standalone)
    bay_x = [40, 910, 1420, 2062, 2531, 3068]
    titles = ("OSCILLATORS", "MIXER", "FILTER", "AMPLIFIER", "OUTPUT")
    block_x = [335, 1057, 1620, 2190, 2678]
    for i, title in enumerate(titles):
        x0, x1 = bay_x[i:i+2]
        s.add(rect((x0, 204, x1-9, 905), "none", SUB, 2.8, 8))
        x = block_x[i]
        s.add(rect((x, 126, x+227, 181), PAPER, INK, 2.6, 4))
        s.caption(title, x+111, 153, 23, 199)
        if i < 4:
            arrow(s, f"M{x+227} 153H{block_x[i+1]-12}")
    # An envelope sketch sits inside each circuit block, away from movable part shadows.
    for x0, x1 in ((1435, 2036),(2079, 2514)):
        s.add(path(f"M{x0+21} 892h19l13-15 11 4h16l11 11h17", SUB, 3))
        s.caption("FILTER CONTOUR" if x0 < 2000 else "LOUDNESS CONTOUR",
                  (x0+x1)/2 + (46 if x0 > 2000 else 0), 888, 21)
    for y, suffix in [(305,"1"), (510,"2"), (715,"3")]:
        s.caption("OSC "+suffix, 115, y-51, 27)
        if suffix != "3":
            waveform(s, 115, y-14, ["triangle","saw"][int(suffix)-1], 1.8)
        if y < 715:
            s.add(path(f"M53 {y+108}H199", SUB, 2))
    # Source-internal aux feeds; arrows end at the printed stage blocks.
    s.add(path("M1212 236V883", SUB, 2.5, extra='stroke-dasharray="3 10"'))
    s.caption("OSC FEEDS", 1067, 226, 19)
    s.caption("AUX FEEDS", 1300, 226, 19)
    s.caption("PERFORMANCE", 73, 986, 24, align="left")
    s.caption("FIRST PATCH · GLOBAL", 1848, 948, 27, align="left")
    s.add(rect((1840, 975, 2124, 1030), PAPER, INK, 2.5, 5))
    s.add(rect((2250, 975, 2466, 1030), PAPER, INK, 2.5, 5))
    s.caption("VELOCITY OUT", 1982, 1002, 22)
    s.caption("CUTOFF", 2358, 1002, 22)
    arrow(s, "M2124 1002H2238", dash=True)
    s.caption("Drag the yellow jack to Cutoff. Play softly, then firmly.", 2491, 1002, 21,
              543, align="left")
    s.add(path("M1814 927V1057", SUB, 2.5))
    s.caption("A-440 → VCA     FEEDBACK → EXT IN", 2759, 940, 20, 565)

    for row in inventory["controls"]:
        if row["id"] == "phones":
            continue
        if row["surface"] == "upper" or (standalone and row["surface"] == "standalone"):
            if row["kind"] == "selector":
                selector_legends(s, row)
            s.control(row, sample="120 BPM" if sample and row["id"] == "standalone.tempo" else None,
                      body=not static)
    for x in (35, 3073):
        for y in (115, 1064):
            s.add(circle(x,y,6,NICKEL,INK,1.8))
            s.add(path(f"M{x-3} {y+2}l6 -4", INK, 1.1))


def rail(s, inventory, standalone, active, sample):
    s.add(rect((24, RAIL+11, 3084, BAY-12), "#a6c8db", SUB, 2.5, 7))
    for row in inventory["controls"]:
        if row["surface"] != "rail":
            continue
        id_ = row["id"]
        value = "TRAINER EXAMPLE" if sample and id_ == "rail.name" else (
            "selected" if sample and (id_ == f"rail.{active}" or active == "macro" and id_ == "rail.global") else None)
        s.control(row, sample=value, host=not standalone)


def left_hand(s, inventory, macro=False):
    s.add(rect((31, 1211, 355, H-34), "none", SUB, 2.5, 7))
    if macro:
        s.caption("MACRO OUT", 188, 1236, 24)
        for row in inventory["controls"]:
            if row["surface"] == "macro":
                s.control(row, sample=f"MACRO {row['id'][5]}" if row["kind"] == "display" else None)
        return
    s.caption("PERFORMANCE", 114, 1237, 20, 134)
    s.caption("VELOCITY OUT", 108, 1411, 21, 132)
    for row in inventory["controls"]:
        if row["surface"] == "wheels":
            s.control(row)
    # The source jack is an output. There is no receiving audio socket.
    s.caption("VELOCITY", 130, 1555, 19, 128)


def instances(inventory, surface):
    return [row for row in inventory["controls"] if row["surface"] == surface]


def display_sample(id_):
    if id_ == "keyboard_range":
        return "F2 - C6"
    if id_.startswith("global."):
        return {"voices":"4", "entropy":"0", "width":"50", "inner":"0",
                "detune":"0", "auto":"0", "drive":"0", "level":"0"}.get(id_.split(".")[1])
    if id_.endswith(".readout"):
        return {"arp_rate.readout":"16t","arp_octaves.readout":"2",
                "arp_gate.readout":"50","arp_swing.readout":"0"}.get(id_, "0")
    if id_.startswith("fx.slot") and id_.endswith(".name"):
        return ("DELAY","CHORUS","EQ","LIMITER")[int(id_.split(".")[1][-1])-1]
    if id_.endswith(".value"):
        return "50"
    return None


def lower(s, inventory, page, sample=False):
    s.add(rect((31 if page == "presets" else 366, BAY+10, 3074, H-36), "none", SUB, 2.5, 7))
    by_id = {row["id"]: row for row in inventory["controls"]}
    if page in ("global","macro"):
        for x0, x1, caption in ((405, 937, "VOICE MODE"), (991, 2340, "STEREO FIELD"),
                                (2393, 3058, "GAIN")):
            s.add(rect((x0, 1218, x1, 1854), "none", SUB, 2, 6))
            s.caption(caption,(x0+x1)/2, 1244, 25)
    elif page == "keys":
        s.caption("KEYBOARD", 440, 1233, 28, align="left")
        s.add(rect((404, 1270, 3046, 1897), INK, rx=8))
    elif page == "lfo":
        for i in range(1,5):
            bounds = by_id[f"lfo{i}.scope"]["hit"]
            left = bounds[0]-10
            s.add(rect((left, 1214, left+659, H-33), "none", SUB, 2, 5))
            s.caption(f"LFO {i}", bounds[2]+91, 1239, 27)
    elif page == "exp":
        s.caption("EXPRESSION", 426, 1244, 27, align="left")
        for label_, x0, x1 in (("PRESSURE", 875, 1828), ("TIMBRE", 2045, 2940)):
            s.caption(label_, (x0+x1)/2, 1257, 26)
            s.add(path(f"M{x0} 1277H{x1}", SUB, 2))
        s.caption("VELOCITY", 2460, 1600, 27)
        s.add(path("M2045 1625H2940", SUB, 2))
    elif page == "arp":
        s.caption("ARPEGGIATOR", 430, 1255, 27, align="left")
        s.caption("DIRECTION", 1130, 1282, 21)
    elif page == "fx":
        s.caption("STANDALONE SERIES ROUTE", 439, 1665, 27, align="left")
        for i, term in enumerate(("SYNTH OUT","FX 1","FX 2","FX 3","FX 4","DEVICE OUT")):
            x0=436+i*432
            s.add(rect((x0,1702,x0+276,1760),PAPER,INK,2,5))
            s.caption(term,x0+138,1731,23)
            if i<5:
                arrow(s,f"M{x0+276} 1731H{x0+418}")
        for i in range(1,5):
            box = by_id[f"fx.slot{i}.name"]["hit"]
            s.caption(f"EFFECT {i}", box[0], box[1]-20, 22, align="left")
    groups = {
        "macro": ["global"], "fx": ["fx", "fx_pins"],
        "presets": ["presets", "preset_list"],
    }
    for group in groups.get(page, [page]):
        if group == "preset_list":
            s.caption("FIND", 80, 1231, 20, align="left")
            s.add(rect((84, 1326, 698, 1861), GLASS, rx=10))
            s.add(rect((744, 1326, 2286, 1861), GLASS, rx=10))
            s.caption("TAGS", 124, 1357, 24, fill=PAPER, align="left")
            s.caption("PRESETS", 789, 1357, 24, fill=PAPER, align="left")
            for row in sorted(instances(inventory, group), key=lambda item: not item["id"].endswith(".row")):
                id_ = row["id"]
                b = row["hit"]
                s.visible.append(id_)
                s.add(f'<g data-control="{id_}" data-hit="{",".join(str(v) for v in b)}">')
                if id_.endswith(".row"):
                    s.add(rect(b, "#2d414b", rx=4))
                elif id_.endswith("update_status"):
                    s.add(rect(b, GLASS, rx=6))
                elif id_.endswith("tag_chip"):
                    if sample:
                        s.add(dots(b, "BASS"))
                elif sample:
                    s.add(dots(b, {"star": "*", "preset_name": "TRAINER EXAMPLE", "preset_tags": "BASS"}[id_.split(".")[1]]))
                s.add("</g>")
            if sample:
                for i, name in enumerate(("PLUCK", "REED", "ROUND LEAD", "SOFT BASS"), 1):
                    s.add(dots((820, 1381+i*64, 1260, 1421+i*64),name))
            continue
        rows = instances(inventory, group)
        if group == "keys":
            rows.sort(key=lambda r: (r["kind"] == "black_key", r["id"]))
        for row in rows:
            id_ = row["id"]
            val = display_sample(id_) if sample and row["kind"] in ("display", "field") else None
            if group == "lfo" and row["kind"] == "selector":
                selector_legends(s, row)
            s.control(row, sample=val)
            if group == "global" and sample and id_ == "global.voice_field":
                x0,y0,x1,y1 = row["hit"]
                y = (y0+y1)/2
                s.add(path(f"M{x0+30} {y}H{x1-30}","#58717e",2))
                for dx in (-260,-95,95,260):
                    s.add(circle((x0+x1)/2+dx,y,7,AMBER))
            if group == "lfo" and sample and id_.endswith(".scope"):
                x0, y0, x1, y1 = row["hit"]
                y = (y0+y1)/2
                s.add(path(f"M{x0+16:g} {y:g}H{x1-16:g}", "#536268", 1.4))
                s.add(path(f"M{x0+18:g} {y:g}q97 -100 201 0t201 0", AMBER, 3))
            if group == "exp" and sample and id_.endswith(".response"):
                x0, y0, x1, y1 = row["hit"]
                s.add(path(f"M{x0+30:g} {y0+22:g}V{y1-30:g}H{x1-25:g}", "#789099", 2))
                s.add(path(f"M{x0+30:g} {y1-30:g}Q{x1*.25+x0*.75:g} {y1-32:g} {x1-25:g} {y0+24:g}", AMBER, 3))


def row_cell(s, row, value=None, display=False):
    b = row["hit"]
    x, y = center(b)
    w, h = size(b)
    if display:
        s.visible.append(row["id"])
        s.add(f'<g data-control="{row["id"]}" data-hit="{",".join(str(v) for v in b)}">')
        s.add(rect(b, GLASS, rx=6))
        s.add(dots(b, value or row["label"], max_pitch=5.2))
        s.add("</g>")
    else:
        s.control(row)


def modal(s, box, title):
    s.text_bounds = [(text, bounds, cap) for text, bounds, cap in s.text_bounds
                     if bounds[2] <= box[0] or bounds[0] >= box[2]
                     or bounds[3] <= box[1] or bounds[1] >= box[3]]
    s.add(rect((24, 104, 3084, H-18), "#142f4966"))
    s.add(rect(box, BLUE, INK, 4, 12))
    x, y, x1, _ = box
    s.add(rect((x+8, y+8, x1-8, y+76), DARK, rx=8))
    s.caption(title, x+33, y+42, 29, fill=PAPER, align="left")


def standalone_dialog(s, inventory):
    rows = instances(inventory, "standalone_settings")
    modal(s, (360, 315, 2740, 1795), "AUDIO & MIDI")
    s.caption("REPRESENTATIVE VALUES", 427, 422, 24, align="left")
    values = {
        "output_device": "SYSTEM OUTPUT", "output_channels": "1 + 2", "external_input": "NONE",
        "input_channels": "1 + 2", "sample_rate": "48 000 HZ", "buffer_size": "256 SAMPLES",
        "midi_inputs": "AUTO", "midi_channel": "OMNI", "tempo": "120 BPM",
    }
    fallback = {"audio_backend": ("BACKEND · ALSA", 478), "tempo_source": ("TEMPO SOURCE · INTERNAL", 1420),
                "error": ("DEVICE STATUS", 1474), "menu_choice": ("OPTIONS OPEN FROM A VALUE ROW", 1583)}
    for row in rows:
        key = row["id"].split(".")[1]
        b = row["hit"]
        x, y = center(b)
        if key in values:
            s.visible.append(row["id"])
            s.add(f'<g data-control="{row["id"]}" data-hit="{",".join(str(v) for v in b)}">')
            s.add(rect([b[0]+45,b[1]+4,b[2]-50,b[3]-4], PAPER, "#8ca8b8", 2, 5))
            s.caption(row["label"], 423, y, 24, 490, align="left")
            s.caption(values[key], 923, y, 24, 1200, align="left")
            s.add(path(f"M2598 {y-4:g}l8 9 8-9", INK, 3))
            s.add("</g>")
        elif key in fallback:
            title, y = fallback[key]
            s.visible.append(row["id"])
            s.add(f'<g data-control="{row["id"]}">')
            s.caption(title, 424, y, 21, align="left")
            s.add("</g>")
        else:
            s.control(row)
    s.caption("Refresh rescans devices. Apply can briefly interrupt audio.", 1550, 1765, 22)



def sample_rate_choices(s):
    # Dialog::SelectionMenu::rectangle for sample_rate (row 4) with three choices.
    # Real availability and list order come from the device.
    box = (895, 1000, 2730, 1264)
    s.text_bounds = [(title,b,cap) for title,b,cap in s.text_bounds
                     if b[2] <= box[0] or b[0] >= box[2] or b[3] <= box[1] or b[1] >= box[3]]
    s.add(rect(box, DARK, INK,3,10))
    for i,text in enumerate(("DEVICE DEFAULT","44 100 HZ","48 000 HZ")):
        y=box[1]+i*64
        s.add(rect((box[0]+10,y+4,box[2]-10,y+60),YELLOW if i == 2 else BLUE,rx=5))
        s.caption(text,box[0]+34,y+32,23,align="left")
    s.caption("SAMPLE RATE · EXAMPLE CHOICES",box[0]+34,box[3]-33,20,fill=PAPER,align="left")

def overlays(s, inventory, name):
    if name == "standalone_settings":
        standalone_dialog(s, inventory)
        return
    modal(s, (60, 1213, 3046, 1872), OVERLAYS[name].upper() + " · REPRESENTATIVE")
    rows = instances(inventory, name)
    if name == "fx_browser":
        s.caption("SORT", 96, 1635, 23, align="left")
    dot_values = {
        "midi_list.controller_value": "CC 74", "midi_list.row": "CONTROLLER ROW",
        "midi_list.status": "WAITING FOR MIDI", "preset_edit.edit_field": "TRAINER EXAMPLE",
        "preset_edit.save_name": "TRAINER EXAMPLE", "preset_edit.save_tags": "BASS",
        "fx_browser.search": "FIND", "fx_browser.effect_row": "EFFECT RESULT",
        "fx_browser.parameter_row": "PARAMETER", "fx_browser.status": "STATUS",
    }
    for row in rows:
        if row["id"] in dot_values:
            row_cell(s, row, dot_values[row["id"]], display=True)
        else:
            s.control(row)
    captions = {
        "settings": ("LOOK AND LETTERING", "DIALS, WINDOW AND CABLES", "PERFORMANCE AND DEVICES", "AGENTS"),
        "notices": ("Release notes and device errors are separate overlays.",),
        "parameter_menu": ("Shown as an index. Each menu opens from its own control.",),
        "lfo_menu": ("Shown as an index. Each waveform menu opens on its own LFO column.",),
        "modulation_overlay": ("Assignment ring, cable and pointer states are drawn by the compositor.",),
    }
    for i, text in enumerate(captions.get(name, ())):
        s.caption(text, 99, 1730+i*35, 19, align="left")


def make_page(inventory, name, page="global", standalone=False, sample=False, collapsed=False, overlay=None, choices=False):
    height = BAY if collapsed else H
    s = Elevation(height)
    upper(s, inventory, standalone, sample=sample)
    rail(s, inventory, standalone, "panel" if collapsed else page, sample)
    if not collapsed:
        if page != "presets":
            left_hand(s, inventory, macro=page == "macro")
        lower(s, inventory, page, sample)
    grip = instances(inventory, "window")[0]
    if collapsed:
        grip = {**grip, "hit": translate(grip["hit"],dy=BAY-H)}
    s.control(grip)
    if overlay:
        overlays(s, inventory, overlay)
    if choices:
        sample_rate_choices(s)
    s.check(name)
    return s


def first_patch(inventory):
    s = make_page(inventory, "first-patch", sample=True)
    ids = {row["id"]: row for row in inventory["controls"]}
    x0, y0 = ids["velocity_jack"]["pos"]
    x1, y1 = ids["cutoff"]["pos"]
    s.add(path(f"M{x0:g} {y0:g}C{x0-15:g} 1090 1480 1070 {x1:g} {y1:g}", "#835311",10))
    s.add(path(f"M{x0:g} {y0:g}C{x0-15:g} 1090 1480 1070 {x1:g} {y1:g}", "#e5b43a",5.5))
    for x,y in ((x0,y0),(x1,y1)):
        s.add(circle(x,y,13,YELLOW,INK,3))
    s.add(circle(x1,y1,65,"none",YELLOW,5))
    box = (1800, 1866, 2280, 1903)
    s.add(rect(box, GLASS, rx=7))
    s.add(dots(box, "VELOCITY +25%"))
    s.caption("DRAG STUDY · REPRESENTATIVE LIVE OVERLAY", 2028, 1922, 18)
    return s


def study(inventory):
    s = Elevation(1150)
    base(s, False)
    s.caption("PART STUDY · MATCHED TOP VIEW", 55, 151, 35, align="left")
    s.caption("Illustrated travel and finish reference for a single orthographic studio rig",
              56, 201, 24, align="left")
    by_id = {r["id"]: r for r in inventory["controls"]}
    tiles = [
        ("POTENTIOMETER", "cutoff", -40), ("ROTARY SELECTOR", "osc1_range", 51),
        ("ROCKER", "osc1_on", None), ("3-WAY BAT TOGGLE", "quality", "selected"),
        ("BUTTON", "rail.save", None), ("POWER ROCKER", "power", None),
        ("INDICATOR LAMP", "power_lamp", "lit"), ("ACTIVE SOURCE JACK", "velocity_jack", None),
        ("PITCH / MOD WHEEL", "pitch_wheel", None), ("RESIZE GRIP", "resize_grip", None),
        ("DOT MATRIX", "rail.name", "TRAINER"), ("SEVEN SEGMENT", "arp_rate.readout", "16t"),
        ("SIGNAL SCOPE", "lfo1.scope", None), ("QUALITY GLASS", "quality_indicator", None),
        ("DORMANT PHONES", "phones", None),
    ]
    for i, (title, id_, state) in enumerate(tiles):
        col, row = i % 5, i // 5
        x, y = 321+col*616, 361+row*270
        s.add(rect(centered(x,y,550,236), "none", SUB, 2, 6))
        s.caption(title,x,y-88,24)
        element = by_id[id_]
        w, h = size(element["hit"])
        h = min(h,135)
        w = min(w,420)
        if id_ == "pitch_wheel":
            # Full-size example spans the dedicated key travel study below.
            s.add(rect(centered(x,y+17,79,117), DARK, rx=12))
            for dy in range(-28,78,13):
                s.add(path(f"M{x-24:g} {y+dy:g}h48","#708699",3))
        else:
            copy = {**element, "hit": centered(x,y+24,w,h), "surface": element["surface"]}
            s.control(copy, sample=state)
    return s


def travel_study():
    s = Elevation(860)
    base(s,False)
    s.caption("KEY TRAVEL · PLAN AND SECTION", 57, 152, 33, align="left")
    s.caption("Each cap keeps its material. The key pivots at its rear screw and drops at the nose.",
              58, 206, 24, align="left")
    for i,(title, dark, pressed) in enumerate((
        ("WHITE · RELEASED",False,False), ("WHITE · DEPRESSED",False,True),
        ("BLACK · RELEASED",True,False), ("BLACK · DEPRESSED",True,True),
    )):
        x, y = 405+i*765, 471
        color = DARK if dark else IVORY
        s.add(rect(centered(x,y,660,412), PAPER, SUB, 2, 10))
        s.caption(title,x,y-161,27)
        p = [(x-34,y-117),(x+34,y-117),(x+34,y-19),(x+57,y-19),
             (x+57,y+62-(6 if pressed else 0)),(x-57,y+62-(6 if pressed else 0)),
             (x-57,y-19),(x-34,y-19)]
        if dark:
            s.add(rect((x-34,y-117,x+34,y+62-(6 if pressed else 0)),color,INK,1,4))
        else:
            s.add(polygon(p, color, INK))
        s.add(path(f"M{x-223:g} {y+151:g}h436", SUB, 3))
        s.add(path(f"M{x-200:g} {y+105:g}L{x+200:g} {y+105+(24 if pressed else 0):g}",
                   INK,13))
        s.add(circle(x-200,y+105,10,NICKEL,INK,3))
        if pressed:
            arrow(s,f"M{x+222:g} {y+94:g}v35")
    s.caption("Proposed front travel · white 4.0 mm · black 3.2 mm · momentary caps 0.8 mm",
              W/2, 767, 25)
    return s



def state_study():
    s = Elevation(1200)
    base(s, False)
    s.caption("FIXTURE STATES", 58, 153, 34, align="left")
    s.caption("Study samples · one rig, neutral plate", 58, 203, 24, align="left")
    def asset(name, box):
        data = base64.b64encode((PANEL / "assets/worn" / name).read_bytes()).decode()
        w, h = size(box)
        s.add(f'<image x="{box[0]}" y="{box[1]}" width="{w}" height="{h}" '
              f'href="data:image/png;base64,{data}"/>')

    for x, label, desc in (
        (550,"LO","Hamster wheel"), (1554,"HI","Amber lamp"), (2558,"ULTRA","Tesla coil"),
    ):
        y = 492
        s.add(rect(centered(x,y,888,494), PAPER,SUB,2,10))
        s.caption(label,x,y-189,31)
        s.add(circle(x,y,143,NICKEL,INK,3))
        s.add(circle(x,y,126,GLASS))
        if label == "LO":
            asset("hamster-wheel.png", centered(x,y,239,239))
            asset("hamster-asleep.png", centered(x-22,y+31,155,130))
        elif label == "HI":
            asset("ultra-lens-on.png", centered(x,y,229,229))
        else:
            # The compositor synthesizes the actual arc. This sample is its silhouette guide.
            s.add(circle(x,y,100,"#193344","#54718f",3))
            for yy,r in ((68,42),(57,39),(46,34),(35,29),(-24,43)):
                s.add(rect(centered(x,y+yy,r*2,9),NICKEL,rx=3))
            s.add(path(f"M{x} {y-24}l-21 -18 28 -10 -13 -28 38 -18", "#a8d5fc", 3.5))
        s.caption(desc,x,y+183,25)
    s.caption("LED DRIVE", 63, 820, 27, align="left")
    for i, (caption, tone) in enumerate((("OFF","#775d42"),("DIM","#9e652d"),
                                          ("MID","#c77836"),("FULL",AMBER))):
        x=375+i*741
        s.add(circle(x,985,64,INK))
        s.add(circle(x,985,48,tone,NICKEL,2))
        if i:
            s.add(circle(x-8,980,6+i*3,AMBER))
        s.caption(caption,x,1132,24)
    s.check("fixture-states")
    return s


def write_crops(out):
    target = out / "crops"
    target.mkdir(exist_ok=True)
    images = {
        "global-4k": {
            "selector-and-pitch": (205,400,789,627),
            "adjacent-filter-knobs": (1445,220,2059,409),
            "velocity-source": (32,1380,337,1605),
            "rail-glass": (242,1090,1955,1186),
        },
        "keys-4k": {"keyboard-notches": (420,1264,1000,1710)},
        "fixture-states-4k": {"quality-apertures": (254,344,2834,662)},
    }
    for filename, zones in images.items():
        with Image.open(out / (filename + ".png")) as img:
            for name, (x0,y0,x1,y1) in zones.items():
                x_ratio = img.width / W
                # Full-size raster with its rounded height. Crops are never rescaled.
                box = tuple(round(value*x_ratio) for value in (x0,y0,x1,y1))
                img.crop(box).save(target / f"{name}.png")

def rectangles(row):
    b = row["hit"]
    if "hit_polygon" not in row:
        return [b, *row.get("legend_hits", [])]
    p = row["hit_polygon"]
    return [[p[0][0],p[0][1],p[1][0],p[3][1]], [p[5][0],p[3][1],p[4][0],p[4][1]]]


def check_hits(inventory):
    group = defaultdict(list)
    for row in inventory["controls"]:
        group[row["surface"]].append(row)
        b = row["hit"]
        require(0 <= b[0] < b[2] <= W and 0 <= b[1] < b[3] <= H, f"Out of bounds: {row['id']} {b}")
        if row["source_hit"]:
            require(all(m+1e-6 >= n for m,n in zip(size(b), size(row["source_hit"]))),
                    f"Target smaller than source: {row['id']}")
    min_key = math.inf
    for page in ("global","keys","lfo","arp","exp","macro","fx","presets"):
        left = group["macro"] if page == "macro" else ([] if page == "presets" else group["wheels"])
        entries = [r for r in group["upper"] if r["id"] != "phones"] + group["rail"] + left + group["window"]
        entries += group["global"] if page == "macro" else group[page]
        if page == "fx":
            entries += group["fx_pins"]
        for i,row in enumerate(entries):
            for other in entries[i+1:]:
                for a in rectangles(row):
                    for b in rectangles(other):
                        width = min(a[2],b[2])-max(a[0],b[0])
                        height = min(a[3],b[3])-max(a[1],b[1])
                        require(width <= 1e-6 or height <= 1e-6,
                                f"{page}: overlapping hits {row['id']} / {other['id']} ({width:g} x {height:g})")
                        if row["surface"] == other["surface"] == "keys":
                            min_key = min(min_key, math.hypot(max(-width,0),max(-height,0)))
    print(f"Source-sized or larger drawing targets; keyboard polygon min clearance {min_key:.3f} units")
    for standalone in (False, True):
        upper = [r for r in group["upper"] if r["id"] != "phones"]
        rail = [r if standalone else {**r, "hit": r["host_hit"]}
                for r in group["rail"] if standalone or r["host_hit"]]
        entries = upper + rail + (group["standalone"] if standalone else [])
        for i, row in enumerate(entries):
            for other in entries[i+1:]:
                for a in rectangles(row):
                    for b in rectangles(other):
                        require(min(a[2],b[2]) <= max(a[0],b[0])+1e-6
                                or min(a[3],b[3]) <= max(a[1],b[1])+1e-6,
                                f"Top-level hit overlap: {row['id']} / {other['id']}")
    print("No overlapping physical targets in co-visible drawing arrangements, including selector legends.")
    print("Host and standalone rail hit sets checked with their corresponding top corners.")


def write_proof(out, name, elevation, raster):
    sizes = (("4k",3840),("default",1380),("compact",860))
    ratio = elevation.check(name)
    if ratio is not None:
        print(f"{name}: min outline caption gap {ratio:.3f} cap heights")
    for suffix, width in sizes:
        svg = out / f"{name}-{suffix}.svg"
        svg.write_text(elevation.svg(width, f"CA-72 Classroom Trainer — {name} ({suffix})"))
        if raster and suffix in ("4k","default","compact"):
            png = svg.with_suffix(".png")
            subprocess.run(["rsvg-convert", str(svg), "-o", str(png)], check=True)

    if raster:
        with Image.open(out / f"{name}-4k.png") as original:
            f = original.convert("RGB")
            height = original.height
        for suffix, width in sizes[1:]:
            with Image.open(out / f"{name}-{suffix}.png") as image:
                require(image.width == width and image.height == round(elevation.height*width/W),
                        f"{name}: {suffix} raster has unexpected dimensions")
                delta = ImageChops.difference(image.convert("RGB"), f.resize(image.size, Image.Resampling.LANCZOS))
                error = sum(ImageStat.Stat(delta).mean) / 3
                require(error < 4, f"{name}: {suffix} projected raster differs by {error:.3f}/255")
            print(f"{name}: {suffix} matches 3840×{height} registration, mean pixel delta {error:.3f}/255")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--snapshot", type=Path, default=SNAPSHOT)
    ap.add_argument("--raster", action="store_true")
    ap.add_argument("--only", help="Write only this proof (development)")
    args = ap.parse_args()
    print("Commit:", git("rev-parse", "HEAD"))
    print("Pinned plugin-kit glyphs:", masks()[2])
    inventory = drawing_inventory(args.snapshot)
    verify(inventory)

    pages = {}
    for page in ("global","keys","lfo","macro","exp","arp","fx","presets"):
        pages[page] = dict(page=page, standalone=page == "fx", sample=True)
    pages["host-collapsed"] = dict(collapsed=True, sample=True)
    pages["standalone-global"] = dict(standalone=True, sample=True)
    pages["standalone-collapsed"] = dict(standalone=True, collapsed=True, sample=True)
    for overlay in OVERLAYS:
        pages[overlay.replace("_","-")] = dict(
            page={"fx_browser":"fx","preset_edit":"presets","midi_list":"presets",
                  "lfo_menu":"lfo"}.get(overlay,"global"),
            standalone=overlay in ("standalone_settings","fx_browser"),
            overlay=overlay,
        )
    pages["standalone-rate-menu"] = dict(standalone=True, overlay="standalone_settings", choices=True)
    args.out.mkdir(parents=True, exist_ok=True)
    drawn, covered = set(), set()
    extra = {"first-patch": lambda: first_patch(inventory),
             "parts": lambda: study(inventory), "key-travel": travel_study,
             "fixture-states": state_study}
    for name, config in pages.items():
        if args.only and args.only != name:
            continue
        elevation = make_page(inventory, name, **config)
        covered.update(elevation.visible)
        write_proof(args.out, name, elevation, args.raster)
        drawn.add(name)
    for name, get in extra.items():
        if args.only and args.only != name:
            continue
        s = get()
        covered.update(s.visible)
        write_proof(args.out, name, s, args.raster)
        drawn.add(name)
    if not args.only or args.only == "static-plate":
        s = Elevation(RAIL)
        upper(s, inventory, static=True)
        s.check("static-plate")
        write_proof(args.out, "static-plate", s, args.raster)
        drawn.add("static-plate")
    if not args.only:
        check_hits(inventory)
        missing = sorted(set(r["id"] for r in inventory["controls"]) - covered)
        require(not missing, f"Unillustrated manifest entries: {missing}")
    if args.raster and not args.only:
        write_crops(args.out)
    manifest = {"commit": git("rev-parse", "HEAD"), "canvas": [W,H],
                "review_widths": [1380,860,3840], "proofs": sorted(drawn), **inventory}
    (args.out / "controls.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n")
    print(f"{len(drawn)} proofs generated; {len(covered)} IDs represented")
    print("Caption outlines measured at design scale; minimum pair gap is half the smaller cap height.")
    print("Placement proof only. Native scene, raster state and compositor gates remain open.")


if __name__ == "__main__":
    main()
