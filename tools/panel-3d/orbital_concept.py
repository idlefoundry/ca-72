#!/usr/bin/env python3
"""Build flat CA-72 Orbital Module drawing proofs. Requires Python 3.11 and Pillow."""

import argparse
import copy
import html
import itertools
import json
import re
import tomllib
from xml.etree import ElementTree
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT, COMPACT = 3108, 1775, 1041
DEFAULT, MINIMUM, MASTER = 1380, 860, 3840
PANEL_TOP = 130
INK, PAPER, FILM = "#242a29", "#e8e3d6", "#c38a42"
GLASS, AMBER = "#221d19", "#f7b049"
PROC = [(75, 900, "01  SOURCES"), (915, 1500, "02  MIXER"),
        (1515, 2145, "03  LADDER"), (2160, 2565, "04  VCA"),
        (2580, 3033, "05  OUTPUT")]
UPPER = {
    "osc1_range": (182, 286, "OSC 1 RANGE"), "osc1_waveform": (677, 286, "WAVEFORM"),
    "osc1_shape_mod": (812, 286, "SHAPE"),
    "osc2_range": (182, 452, "OSC 2 RANGE"), "osc2_frequency": (440, 452, "FREQUENCY"),
    "osc2_waveform": (677, 452, "WAVEFORM"), "osc2_timed": (282, 452, "TIMED"),
    "osc2_shape_mod": (812, 452, "SHAPE"),
    "osc3_range": (182, 618, "OSC 3 RANGE"), "osc3_frequency": (440, 618, "FREQUENCY"),
    "osc3_waveform": (677, 618, "WAVEFORM"), "osc3_timed": (282, 618, "TIMED"),
    "osc3_shape_mod": (812, 618, "SHAPE"),
    "noise_type": (680, 795, "WHITE / PINK"), "osc3_control": (815, 795, "OSC 3 CTRL"),
    "osc1_volume": (1005, 286, "OSC 1"), "osc1_on": (1147, 286, "ON"),
    "osc2_volume": (1005, 452, "OSC 2"), "osc2_on": (1147, 452, "ON"),
    "osc3_volume": (1005, 618, "OSC 3"), "osc3_on": (1147, 618, "ON"),
    "noise_volume": (1300, 286, "NOISE"), "noise_on": (1438, 286, "ON"),
    "ext_volume": (1300, 452, "EXT INPUT"), "ext_on": (1438, 452, "ON"),
    "feedback": (1300, 618, "FEEDBACK"), "overload": (1438, 618, "OVERLOAD"),
    "cutoff": (1615, 286, "CUTOFF"), "emphasis": (1815, 286, "EMPHASIS"),
    "contour_amount": (2015, 286, "CONTOUR AMT"),
    "filter_mode": (1615, 452, "FILTER MODE"), "filter_poles": (1815, 452, "POLES"),
    "filter_mod": (2015, 452, "FILTER MOD"),
    "filter_attack": (1615, 618, "ATTACK"), "filter_decay": (1815, 618, "DECAY"),
    "filter_sustain": (2015, 618, "SUSTAIN"),
    "keyboard_control_1": (1720, 805, "KEY TRACK 1"),
    "keyboard_control_2": (1940, 805, "KEY TRACK 2"),
    "loudness_attack": (2260, 286, "ATTACK"), "loudness_decay": (2460, 286, "DECAY"),
    "loudness_sustain": (2260, 452, "SUSTAIN"), "a440": (2460, 452, "A-440"),
    "volume": (2685, 286, "VOLUME"), "main_output": (2905, 286, "MAIN OUT"),
    "phones": (2905, 452, "PHONES"),
    "tune": (182, 805, "TUNE"), "glide": (377, 805, "GLIDE"),
    "mod_mix": (1030, 805, "MOD MIX"), "osc_mod": (1240, 805, "OSC MOD"),
    "quality": (2535, 805, "QUALITY"), "quality_indicator": (2692, 805, ""),
    "power": (2865, 805, "POWER"), "power_lamp": (3000, 805, ""),
}
PAGE_TITLES = {
    "global": "Voice and output setup", "exp": "Expression", "keys": "44-key manual", "lfo": "Low-frequency oscillators",
    "arp": "Arpeggiator", "fx": "Standalone effects", "fx_pins": "Effects parameter pins",
    "presets": "Preset browser", "preset_list": "Preset list and tags", "preset_edit": "Preset edit",
    "fx_browser": "Effect and parameter browser", "settings": "Settings",
    "settings_submenu": "Settings menus", "standalone_settings": "Audio & MIDI",
    "audio_midi_menu": "Audio & MIDI selection menu", "lfo_menu": "LFO waveform menu",
    "midi_list": "MIDI assignments", "modulation_overlay": "Modulation and value-entry overlays",
    "notices": "Notices and release notes", "parameter_menu": "Parameter context menus",
    "macro": "Macro controls", "wheels": "Performance controllers",
}
BODY = {
    "knob": "pot.fluted", "selector": "selector.fluted", "switch": "rocker.hinged",
    "toggle": "toggle.lever", "button": "keycap.travel", "tab": "keycap.travel",
    "white_key": "keyboard.white", "black_key": "keyboard.black", "wheel": "wheel.ribbed",
    "lamp": "lamp.diffuser", "jack": "jack.recessed", "display": "glass.recessed",
    "row": "overlay.row", "field": "glass.field", "grip": "grip.machined",
}
GLYPH_LABELS = {"rail.prev": "<", "rail.next": ">", "rail.star": "FAV", "rail.settings": "SET"}


def box(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def move(control, x, y):
    px, py = control["pos"]
    x0, y0, x1, y1 = control["hit"]
    control["hit"] = [x0 + x - px, y0 + y - py, x1 + x - px, y1 + y - py]
    control["pos"] = [x, y]


def add(manifest, ident, surface, kind, label, bounds, states):
    x0, y0, x1, y1 = bounds
    control = dict(id=ident, param=[], surface=surface, element=ident.replace(".", "/"),
                   kind=kind, label=label, hit=bounds, states=states,
                   pos=[(x0 + x1) / 2, (y0 + y1) / 2])
    manifest["controls"].append(control)
    return control


def prepare(snapshot):
    manifest = copy.deepcopy(snapshot)
    controls = {c["id"]: c for c in manifest["controls"]}
    official = tomllib.loads((ROOT / "crates/ca72-panel/packs/official/layout.toml").read_text())
    for ident, (x, y, caption) in UPPER.items():
        move(controls[ident], x, y)
        controls[ident]["caption"] = caption
    assert set(UPPER) == {c["id"] for c in controls.values() if c["surface"] == "upper"}

    for entry in official["control"]:
        x, y, _ = UPPER[entry["param"]]
        entry["at"] = [x, y - PANEL_TOP]
    def fixture(ident):
        x, y, _ = UPPER[ident]
        return [x, y - PANEL_TOP]

    official["fixtures"] = dict(
        power=fixture("power"), lamp=fixture("power_lamp"), overload=fixture("overload"),
        ultra=fixture("quality_indicator"), plate=[2780, -106], phones=[*fixture("phones"), 34],
        screws=[[84, -34, 9], [3024, -34, 9]],
    )
    for key in ("title", "line", "text"):
        official.pop(key, None)

    # Keep the strip's source spacing and both rail variants. Store the visual opening separately
    # from pointer margins so a proof never shrinks a button's interaction area.
    shifted_plugin = {"prev", "next", "save", "panel", "global", "keys", "lfo", "arp"}
    for ident, control in controls.items():
        if control["surface"] == "rail":
            name = ident.removeprefix("rail.")
            x, y = control["pos"]
            x0, y0, x1, y1 = control["hit"]
            control["opening"] = control["hit"].copy()
            control["hit"] = [x0, y - 37, x1, y + 37] if name == "name" else box(x, y, x1 - x0 + 8, 74)
            if name in shifted_plugin:
                control["plugin_opening"] = [x0 + 100, y0, x1 + 100, y1]
                control["plugin_hit"] = [control["hit"][0] + 100, y - 37, control["hit"][2] + 100, y + 37]
            if name == "name":
                control["plugin_opening"] = [x0, y0, x1 + 100, y1]
                control["plugin_hit"] = [x0, y - 37, x1 + 100, y + 37]
        elif control["surface"] == "standalone":
            name = ident.removeprefix("standalone.")
            x = {"tempo": 197.5, "typing": 385, "midi": 485, "panic": 585}[name]
            move(control, x, 65)
            control["opening"] = control["hit"].copy()
            control["hit"] = box(x, 65, 261, 82) if name == "tempo" else box(x, 65, 94, 74)
        elif control["kind"] == "toggle":
            x, y = control["pos"]
            if re.fullmatch(r"lfo[1-4]_mode", ident):
                y -= 6
                move(control, x, y)
            control["opening"] = control["hit"].copy()
            delta = [-58, -64, 28, 64] if ident == "quality" else [-60, -44, 64, 48]
            control["hit"] = [x + delta[0], y + delta[1], x + delta[2], y + delta[3]]
        elif control["kind"] == "wheel":
            x = 112 if ident == "pitch_wheel" else 252
            y = control["pos"][1] + 3
            move(control, x, y)
            control["opening"] = control["hit"].copy()
            control["hit"] = box(x, y, 36 * 1.75 * 2, 79 * 1.75 * 2)
        elif re.fullmatch(r"key\.\d+", ident):
            x, y = control["pos"]
            move(control, x - 28, y)
        elif re.fullmatch(r"macro\d+\.jack", ident):
            x, y = control["pos"]
            move(control, x, y + 10)
        elif ident.startswith("global.") and control["kind"] == "tab":
            x, y = control["pos"]
            control["opening"] = control["hit"].copy()
            control["hit"] = box(x, y, 150, 68)
        elif re.fullmatch(r"macro\d+\.name", ident):
            x0, y0, x1, y1 = control["hit"]
            control["opening"] = control["hit"].copy()
            control["hit"] = [x0 - 4, y0 - 4, x1 + 4, y1 + 4]

    # The source's Audio & MIDI has rows and a modal list, not the snapshot's planning grid.
    dialog_rows = {
        "output_device": "OUTPUT DEVICE", "output_channels": "OUTPUT CHANNELS",
        "external_input": "EXTERNAL INPUT", "input_channels": "INPUT CHANNELS",
        "sample_rate": "SAMPLE RATE", "buffer_size": "BUFFER REQUEST",
        "midi_inputs": "MIDI INPUTS", "midi_channel": "MIDI CHANNEL", "tempo": "TEMPO",
    }
    buttons = {"refresh": (405, 690, "REFRESH"), "cancel": (2030, 2335, "CANCEL"),
               "apply_done": (2375, 2690, "APPLY / DONE")}
    button_states = ["released", "pressed", "focused", "enabled", "disabled"]
    refresh = add(manifest, "standalone_settings.refresh", "standalone_settings", "button",
                  "REFRESH", [405, 1510, 690, 1585], ["released", "pressed", "focused", "error"])
    controls[refresh["id"]] = refresh
    for row, (name, label) in enumerate(dialog_rows.items()):
        c = controls["standalone_settings." + name]
        c.update(label=label, kind="field", states=["unfocused", "focused", "menu_open", "unavailable"])
        y = 390 + 90 * row
        c.update(hit=[360, y, 2740, y + 90], opening=[395, y, 2705, y + 78],
                 value_hit=[890, y, 2740, y + 90], pos=[1550, y + 45], focus=row)
    for row, (name, (left, right, label)) in enumerate(buttons.items(), 9):
        c = controls["standalone_settings." + name]
        c.update(label=label, kind="button", hit=[left, 1510, right, 1585],
                 pos=[(left + right) / 2, 1547.5], focus=row)
        if name != "refresh":
            c["states"] = button_states if name == "apply_done" else button_states[:-1]
    for name, top, label, states in [
        ("audio_backend", 278, "BACKEND", ["live"]),
        ("tempo_source", 1215, "AUDIO STATUS", ["stopped", "starting", "running", "recovering", "error"]),
        ("error", 1274, "ERROR / WARNING", ["hidden", "error", "warning"]),
    ]:
        c = controls["standalone_settings." + name]
        c.update(label=label, kind="display", hit=[415, top, 2685, top + 52],
                 pos=[1550, top + 26], states=states)
    controls["standalone_settings.error"]["conditional"] = True
    menu = controls["standalone_settings.menu_choice"]
    menu.update(surface="audio_midi_menu", kind="row", label="DEVICE OR VALUE",
                hit=[895, 480, 2730, 544], pos=[1812.5, 512],
                states=["normal", "highlighted", "selected"])
    menu["repeat"] = "up to 10 rows, 64 units high; source menu top follows the active row"
    for name, left, right in [("previous", 895, 1812.5), ("next", 1812.5, 2730)]:
        add(manifest, "standalone_settings.menu_" + name, "audio_midi_menu", "button",
            name.upper() + " PAGE", [left, 1120, right, 1192], ["available", "limit", "pressed"])
    add(manifest, "standalone_settings.realtime", "standalone_settings", "display", "AUDIO PRIORITY",
        [415, 1332, 2685, 1406], ["unknown", "asking", "ordinary", "real-time", "RTKit"])["conditional"] = True

    for c in manifest["controls"]:
        c["part"] = BODY[c["kind"]]
        if c["id"] in GLYPH_LABELS:
            c["caption"] = GLYPH_LABELS[c["id"]]
        if c["id"] == "note_priority":
            c["caption"] = "PRIORITY"
        if c["id"] == "velocity_jack":
            c["caption"] = "VEL OUT"
        if c["id"] in ("pressure_mod", "timbre_mod"):
            c["caption"] = c["label"].replace("MODULATION", "MOD")
        if re.fullmatch(r"lfo[1-4]_mono", c["id"]):
            c["caption"] = "MONO"
        if re.fullmatch(r"lfo[1-4]_mode", c["id"]):
            c["caption"] = "MODE"
        if re.fullmatch(r"lfo[1-4]_polarity", c["id"]):
            c["caption"] = "BI / UNI"
        if c["id"] == "phones":
            c["conditional"] = True
            c["part"] = "jack.dormant"
        if c["id"] == "quality_indicator":
            c["part"] = "quality.shutter"
        if c["surface"] in ("parameter_menu", "lfo_menu", "settings", "settings_submenu", "fx_browser",
                            "preset_edit", "preset_list", "midi_list", "notices", "modulation_overlay"):
            c["placement"] = "overlay sample; resolve anchor, dimensions and visibility from source"
    return manifest, official


def layout_toml(layout):
    lines = ["# Orbital Module upper arrangement in CA-72 face units.",
             "format = 1", f"controls = {layout['controls']}", "", "[fixtures]"]
    lines.extend(f"{key} = {json.dumps(value)}" for key, value in layout["fixtures"].items())
    for c in layout["control"]:
        lines += ["", "[[control]]"]
        lines.extend(f"{key} = {json.dumps(value)}" for key, value in c.items())
    return "\n".join(lines) + "\n"


def manifest_toml(manifest):
    lines = ["# Orbital Module drawing units. See design/surfaces.md for conditional surfaces.",
             "[excluded]"]
    lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}"
                 for key, value in manifest["excluded"].items())
    for c in manifest["controls"]:
        lines += ["", "[[controls]]"]
        lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in c.items())
    return "\n".join(lines) + "\n"


def keyboard_geometry(control, controls):
    """Resolve the 44-key F-to-C geometry used by keyboard::rect and white_shape."""
    x0, y0, x1, y1 = control["hit"]
    if control["kind"] == "black_key":
        return [[x0, y0, x1, y1]]
    i = int(control["id"].split(".")[-1])
    dark = {int(c["id"].split(".")[-1]): c["hit"] for c in controls if c["kind"] == "black_key"}
    stem_left = dark[i - 1][2] + 3 if i - 1 in dark else x0
    stem_right = dark[i + 1][0] - 3 if i + 1 in dark else x1
    notch = y0 + (y1 - y0) * .66 + 5
    return [[stem_left, y0, stem_right, notch], [x0, notch, x1, y1]]


def overlaps(a, b):
    return all(min(a[i + 2], b[i + 2]) - max(a[i], b[i]) > .001 for i in range(2))


def geometry_check(controls):
    active = [c for c in controls if not c.get("placement") and not c.get("conditional")]
    active = [c for c in active if c["surface"] != "audio_midi_menu"]
    common = {"upper", "rail", "standalone", "window"}
    layers = [{"wheels", "macro"}, {"global", "keys", "lfo", "exp", "presets"}]
    for c in active:
        for hit in [c["hit"], c.get("plugin_hit", c["hit"])]:
            x0, y0, x1, y1 = hit
            x, y = c["pos"]
            if hit == c["hit"]:
                assert x0 <= x <= x1 and y0 <= y <= y1, c["id"]
            assert 0 <= x0 < x1 <= WIDTH and 0 <= y0 < y1 <= HEIGHT, c["id"]
    count = 0
    for a, b in itertools.combinations(active, 2):
        sa, sb = a["surface"], b["surface"]
        if any(sa in group and sb in group and sa != sb for group in layers):
            continue
        # Drawers and modal settings take pointer priority over the covered surface.
        if sa != sb and ({sa, sb} & {"arp", "fx", "fx_pins", "standalone_settings", "presets"}):
            if {sa, sb} != {"fx", "fx_pins"} and not {sa, sb} <= common:
                continue
        va = keyboard_geometry(a, controls) if a["kind"].endswith("_key") else [a["hit"]]
        vb = keyboard_geometry(b, controls) if b["kind"].endswith("_key") else [b["hit"]]
        assert not any(overlaps(x, y) for x in va for y in vb), (a["id"], b["id"], va, vb)
        if sa == sb == "rail" and "rail.fx" not in (a["id"], b["id"]):
            assert not overlaps(a.get("plugin_hit", a["hit"]), b.get("plugin_hit", b["hit"])), (
                a["id"], b["id"], "plug-in rail")
        count += 1
    return len(active), count


@lru_cache(maxsize=2)
def font(heavy):
    weight = "Demi" if heavy else "Book"
    return ImageFont.truetype(ROOT / f"third_party/urw-gothic/URWGothic-{weight}.otf", 512)


class Drawing:
    def __init__(self, width, height=HEIGHT, title="CA-72 Orbital Module"):
        self.width, self.height = width, height
        self.labels = []
        h = round(width / WIDTH * height)
        self.items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" '
                      f'viewBox="0 0 {WIDTH} {height}"><title>{html.escape(title)}</title>']

    def append(self, fragment):
        self.items.append(fragment)

    def rect(self, xyxy, fill, stroke="none", radius=0):
        x0, y0, x1, y1 = xyxy
        self.append(f'<rect x="{x0:.3f}" y="{y0:.3f}" width="{x1-x0:.3f}" height="{y1-y0:.3f}" '
                    f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def circle(self, x, y, radius, fill, stroke="none"):
        self.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" fill="{fill}" '
                    f'stroke="{stroke}" stroke-width="2"/>')

    def path(self, data, stroke, fill="none", width=3):
        self.append(f'<path d="{data}" stroke="{stroke}" fill="{fill}" stroke-width="{width}"/>')

    def text(self, caption, x, y, size=25, max_width=280, fill=INK, heavy=True, group=""):
        if not caption:
            return
        face = font(heavy)
        advance = face.getlength(caption) / 512
        size = min(size, max_width / advance)
        x0, y0, x1, y1 = [v * size / 512 for v in face.getbbox(caption, anchor="ls")]
        baseline = y - (y0 + y1) / 2
        left = x - advance * size / 2
        self.labels.append((caption, [left + x0, baseline + y0, left + x1, baseline + y1], group))
        weight = 600 if heavy else 400
        self.append(f'<text x="{x:.3f}" y="{baseline:.3f}" fill="{fill}" font-family="URW Gothic" '
                    f'font-weight="{weight}" font-size="{size:.3f}" text-anchor="middle">'
                    f'{html.escape(caption)}</text>')

    def check_text(self):
        minimum, min_ratio = (float("inf"), ""), float("inf")
        for caption, (x0, y0, x1, y1), _ in self.labels:
            assert 0 <= x0 < x1 <= WIDTH and 0 <= y0 < y1 <= self.height, (caption, x0, y0, x1, y1)
            minimum = min(minimum, ((y1 - y0) * self.width / WIDTH, caption))
        for (a, r, group), (b, s, other) in itertools.combinations(self.labels, 2):
            if group != other:
                continue
            dx = max(r[0] - s[2], s[0] - r[2], 0)
            dy = max(r[1] - s[3], s[1] - r[3], 0)
            if dx > 160 or dy > 160:
                continue
            cap = max(r[3] - r[1], s[3] - s[1])
            ratio = (dx * dx + dy * dy) ** .5 / cap
            assert ratio >= .5, (a, b, round(ratio, 3))
            min_ratio = min(min_ratio, ratio)
        return minimum, min_ratio

    def write(self, path, *, measure=True):
        path.write_text("\n".join([*self.items, "</svg>"]) + "\n")
        if measure:
            (height, shortest), gap = self.check_text()
            return f"{path.name}: {len(self.labels)} captions; min ink height {height:.2f}px ({shortest}); min gap {gap:.2f}× taller glyph height"


def part(d, c, controls, overlay=False, plugin=False):
    hit = c.get("plugin_opening", c.get("opening", c["hit"])) if plugin else c.get("opening", c["hit"])
    x0, y0, x1, y1 = hit
    x, y = c["pos"]
    if plugin and "plugin_opening" in c:
        x = (x0 + x1) / 2
    w, h = x1 - x0, y1 - y0
    kind = c["kind"]
    label = c.get("caption", c["label"])
    lower = c["surface"] not in ("upper", "standalone", "rail")
    if kind in ("knob", "selector", "lamp", "jack"):
        rim = min(w, h) / 2
        r = max(rim - (8 if kind in ("knob", "selector") else 3), 3)
        color = "#7c5940" if kind == "lamp" else "#303837"
        d.circle(x, y, r, color, "#5b615a")
        if kind in ("knob", "selector"):
            d.circle(x, y, r * .8, "#303837", "#90928a")
            for i in range(0, 12):
                d.append(f'<path d="M {x} {y-r+1.5} v {r*.14}" stroke="#141a18" stroke-width="3" '
                         f'transform="rotate({30*i} {x} {y})"/>')
        if kind == "jack":
            d.circle(x, y, r * .48, "#111614", "#a4a59a")
        if c["id"].startswith("velocity_lamp."):
            return
        if kind == "jack" and c["surface"] in {"macro", "lfo"}:
            return
        size = 24 if lower else 25
        if c["surface"] == "wheels":
            size = 22
        if c["surface"] == "upper":
            d.rect(box(x, y0 - 19, max(78, w + 8), 32), "#d8b27c", radius=3)
        d.text(label, x, y0 - 19, size, max(105, w + 16))
    elif kind == "wheel":
        d.rect([x0+6, y0+5, x1-6, y1-5], "#353b38", "#a2a397", 15)
        for cy in range(int(y0 + 16), int(y1 - 12), 19):
            d.path(f"M{x0+14} {cy} H{x1-14}", "#69716a", width=2)
        d.text(label, x, y1 + 17, 23, 137)
    elif kind in ("white_key", "black_key"):
        shapes = keyboard_geometry(c, controls)
        if kind == "white_key":
            a, b = shapes
            d.path(f"M{a[0]} {a[1]} H{a[2]} V{a[3]} H{b[2]} V{b[3]} H{b[0]} V{b[1]} "
                   f"H{a[0]} Z", "#a6a399", "#ece8da", 1)
            if re.match(r"[FC]\d", label):
                d.text(label, x, y1 - 30, 26, 75)
        else:
            d.rect(hit, "#303736", "#585b54", 7)
    elif kind in ("display", "field"):
        d.rect(hit, GLASS, "#7e7666", 5)
        if c["surface"] == "standalone_settings":
            if kind == "field":
                d.text(label, 640, y - 6, 31, 390, PAPER)
                d.path(f"M2616 {y-11} h26 l-13 18 z", FILM, FILM, 1)
            elif overlay:
                d.text(label, x, y, 30, w-30, PAPER, group="active")
        elif c["id"] == "standalone.tempo":
            d.text("TEMPO", x, y + 54, 25, w)
    elif kind in ("row", "button", "tab", "switch", "toggle"):
        if kind == "row":
            color, print_color = "#f4e8d2", INK
        else:
            color, print_color = "#3f4844", PAPER
        if kind == "toggle":
            d.rect(hit, "#6b7770", "#7d7869", 8)
            d.rect(box(x, y, min(w, 21), min(h, 32)), "#28312e", "#636e67", 5)
            d.text(label, x, y0 - 19, 25, 124)
        elif kind == "switch" and c["surface"] == "upper":
            d.rect(hit, color, "#6d7368", 7)
            d.path(f"M{x0+5} {y} H{x1-5}", "#5a665e", width=3)
            d.text(label, x, y0 - 19, 25, max(108, w+20))
        else:
            d.rect(hit, color, "#75796d", 7)
            if c["id"] in ("rail.prev", "rail.next"):
                sign = 1 if c["id"] == "rail.prev" else -1
                d.path(f"M{x+8*sign} {y-12} l{-14*sign} 12 l{14*sign} 12", PAPER, width=4)
            elif c["id"] in ("octave_down", "octave_up"):
                d.path(f"M{x-13} {y} h26", PAPER, width=4)
                if c["id"].endswith("up"):
                    d.path(f"M{x} {y-11} v22", PAPER, width=4)
            elif c["id"].startswith("fx.slot") and c["id"].endswith(".menu"):
                for dy in (-8, 0, 8):
                    d.circle(x, y + dy, 2.5, PAPER)
            else:
                d.text(label, x, y, 28 if lower else 24, w - 12, print_color)
    elif kind == "grip":
        for k in range(3):
            d.path(f"M{x1-14-15*k} {y1-13} l14 -14", "#4a5048", width=4)


def cabinet(d, controls, *, compact=False, plugin=True, study=False):
    d.rect([0, 0, WIDTH, d.height], "#cbc8bb")
    d.rect([15, 10, WIDTH-15, d.height-10], PAPER, "#7e8073", 14)
    d.rect([36, 126, WIDTH-36, 925], "#d6d0c1", "#8f9282", 12)
    d.rect([40, 929, WIDTH-40, 1030], "#a8ae9c", "#778071", 12)
    # The removable perimeter blanket terminates at flush cabinet clamps.
    for x in (24, WIDTH-24):
        d.path(f"M{x} 130 V{d.height-24}", "#f3ecdf", width=4)
        for y in (170, 432, 670, 896):
            d.rect(box(x, y, 19, 53), "#59635a", "#454f48", 5)
    for x in (961.5, 2146.5):
        d.path(f"M{x-122} 64 H{x+122}", "#686f69", width=19)
        d.path(f"M{x-122} 60 H{x+122}", "#9da59d", width=8)
        for pin in (x-122, x+122):
            d.circle(pin, 63, 17, "#7d8880", "#5d665b")
    d.path("M753 103 H2580", "#59635b", width=7)
    for x in (790, 1220, 1830, 2290, 2530):
        d.rect(box(x, 103, 30, 23), "#abb1a2", "#575f56", 4)
    d.rect([2780, 24, 3041, 106], "#bab6a8", "#858c7f", 8)
    d.text("IDLE FOUNDRY", 2910.5, 65, 27, 203)
    d.text("CA-72 ORBITAL MODULE", 1554, 59, 54, 810)
    for i, (left, right, title) in enumerate(PROC):
        d.rect([left, 143, right, 183], FILM, "#a47745", 3)
        d.text(title, (left+right)/2, 164, 30, right-left-55)
        if i:
            d.path(f"M{left-20} 163 h14 l-4 -4 m4 4 l-4 4", INK, width=3)
            d.path(f"M{left-7.5} 189 V669", "#a39784", width=2)
    d.text("FILTER CONTOUR", 1815, 698, 25, 290)
    d.text("LOUDNESS CONTOUR", 2360, 514, 25, 375)
    d.path("M2492 603 V724 H1300 V684 m-7 8 7 -8 7 8", "#6f472e", width=4)
    d.text("VOICE OUT → EXT INPUT", 2225, 748, 26, 480, "#633c27")
    d.path("M78 719 H888 M912 719 H1225", "#7d887d", width=3)
    for c in controls:
        if c["surface"] == "rail" and not (plugin and c["id"] == "rail.fx"):
            part(d, c, controls, plugin=plugin)
        elif c["surface"] == "upper" and (study or not c.get("conditional")):
            part(d, c, controls)
        elif c["surface"] == "standalone" and not plugin:
            part(d, c, controls)
    if not compact:
        d.rect([43, 1052, WIDTH-43, HEIGHT-17], "#d9d4c4", "#8e9485", 9)
        d.path("M370 1060 V1754", "#7a8479")
    else:
        d.path("M3070 1033 l17 -17 m-9 17 l11 -11", "#485149", width=4)


def proof(directory, controls, surfaces, width, *, compact=False, plugin=False):
    name = "-".join(surfaces)
    d = Drawing(width, COMPACT if compact else HEIGHT, f"Orbital Module — {name}")
    cabinet(d, controls, compact=compact, plugin=plugin)
    for surface in surfaces:
        if surface in ("full", "compact"):
            continue
        items = [c for c in controls if c["surface"] == surface]
        is_overlay = any(c.get("placement") for c in items)
        if surface == "standalone_settings":
            d.labels = [text for text in d.labels if not overlaps(text[1], [360, 155, 2740, 1635])]
            d.rect([360, 155, 2740, 1635], "#bcae95", "#625e50", 25)
            d.rect([382, 178, 2718, 354], "#ded3bd", "#8c7c64", 8)
            d.text("AUDIO & MIDI", 700, 235, 51, 550)
        elif surface == "audio_midi_menu":
            d.labels = [text for text in d.labels if not overlaps(text[1], [360, 155, 2740, 1635])]
            d.rect([360, 155, 2740, 1635], "#bcae95", "#625e50", 25)
            d.text("AUDIO & MIDI", 700, 235, 51, 550)
            d.rect([895, 480, 2730, 1192], "#e8d9ba", "#776850", 8)
        elif surface == "fx_pins":
            for c in controls:
                if c["surface"] == "fx":
                    part(d, c, controls)
        elif surface == "presets":
            for x0, y0, x1, y1, title in [
                (63, 1151, 750, 1748, "TAGS"), (814, 1092, 2290, 1748, "PRESETS"),
                (2354, 1285, 3032, 1748, "PRESET"),
            ]:
                d.rect([x0, y0, x1, y1], GLASS, "#8d826d", 4)
                d.text(title, (x0+x1)/2, y0-(20 if title == "PRESETS" else 12), 25, 330, INK)
        elif is_overlay:
            d.rect([65, 1047, 3045, 1717], "#baad93", "#625e50", 12)
            d.text(PAGE_TITLES[surface].upper(), 1554, 1094 if surface != "parameter_menu" else 1190, 33, 1100)
        elif surface not in ("window", "rail", "upper", "standalone", "wheels"):
            if surface not in ("presets", "keys", "lfo", "exp", "global", "fx_pins", "fx"):
                d.text(PAGE_TITLES[surface].upper(), 1725, 1689, 35, 1450)
            if surface in ("global", "lfo", "exp", "keys", "fx"):
                for x in (1030, 1700, 2370) if surface == "lfo" else ():
                    d.path(f"M{x} 1080 V1730", "#ad9e84", width=2)
        for c in items:
            if c.get("conditional") or surface in ("rail", "upper", "standalone"):
                continue
            part(d, c, controls, overlay=is_overlay or surface == "standalone_settings")
        if surface == "audio_midi_menu":
            for y in range(544, 1120, 64):
                d.path(f"M895 {y} H2730", "#968974", width=2)
        if surface == "standalone_settings":
            d.text("The device selection menu opens from each value field.", 1550, 1440, 32, 1750)
    return d.write(directory / f"{name}-{width}.svg")


def source_font(kit_file):
    source = kit_file.read_text()
    table = source.split("const ASCII: [[u8; 7]; 95] = [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9a-fA-F]+,? ?){7})\]", table)
    assert len(rows) == 95, len(rows)
    return {chr(32 + i): [int(x, 16) for x in row.split(",")] for i, row in enumerate(rows)}


def matrix(d, glyphs, sample, x, y, dot):
    for k, c in enumerate(sample):
        for j, bits in enumerate(glyphs[c]):
            for col in range(5):
                lit = bits & (1 << (4-col))
                d.circle(x + (k*6+col)*dot, y+j*dot, dot*.32, AMBER if lit else "#393027")


def seven_segments(d, x, y, sample):
    source = (ROOT / "crates/ca72-panel/src/strip/worn.rs").read_text().split("const SEGS:", 1)[1]
    segments = dict(re.findall(r"\('([^']+)', \"([a-g]*)\"\)", source.split("];", 1)[0]))
    pitch, ch, t = 44, 84*.64, 44*.19
    cw = .68*pitch
    hx = t/2 + 1.3
    y1, y2, y3, y4 = t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
    glyph = {"a": (hx, 0, cw-2*hx, t), "g": (hx, ch/2-t/2, cw-2*hx, t),
             "d": (hx, ch-t, cw-2*hx, t), "f": (0, y1, t, y2-y1),
             "b": (cw-t, y1, t, y2-y1), "e": (0, y3, t, y4-y3),
             "c": (cw-t, y3, t, y4-y3)}
    for i, c in enumerate(sample):
        d.append(f'<g transform="translate({x + pitch*i} {y}) skewX(-7)">')
        for seg, (rx, ry, rw, rh) in glyph.items():
            d.rect([rx, ry, rx+rw, ry+rh], AMBER if seg in segments[c] else "#443627", radius=t/2)
        d.append("</g>")


def studies(directory, glyphs, controls):
    d = Drawing(DEFAULT, 920, "Part elevations and travel")
    d.rect([0, 0, WIDTH, 920], PAPER)
    d.text("ORBITAL MODULE  /  PART ELEVATIONS", 1554, 70, 53, 1900)
    samples = [
        ("FLUTED POT", "knob", 124, 124), ("DETENT SELECTOR", "selector", 120, 120),
        ("HINGED ROCKER", "switch", 116, 58), ("THREE-WAY TOGGLE", "toggle", 58, 89),
        ("LIT-KEY CAP", "button", 150, 60), ("RIBBED WHEEL", "wheel", 109, 260),
        ("DIFFUSER LAMP", "lamp", 80, 80), ("MODULATION JACK", "jack", 64, 64),
    ]
    for i, (label, kind, w, h) in enumerate(samples):
        x, y = 215 + (i % 8) * 375, 300
        c = dict(id=kind, label="", surface="upper", kind=kind, hit=box(x, y, w, h), pos=[x, y])
        if kind == "button":
            d.rect(c["hit"], "#3f4844", "#75796d", 7)
        else:
            part(d, c, controls)
        d.text(label, x, 466, 30, 310)
    for i, (head, lowered) in enumerate([("RELEASED", False), ("DEPRESSED", True)]):
        x = 350 + 415*i
        d.path(f"M{x-115} 580 h230 l-15 8 h-215 z", "#59635a", "#959c8b", 3)
        dy = 39 if lowered else 0
        d.path(f"M{x-90} 578 L{x+180} {578+dy} v15 L{x-90} 593 Z", INK, "#e6dbc7", 3)
        d.circle(x-90, 587, 6, FILM)
        d.text(head, x+20, 660, 31, 335)
    d.text("KEY HINGE · SIDE ELEVATION", 580, 720, 38, 880)
    for i, text in enumerate(("BETA CLOTH", "HOOK AND LOOP", "POLYIMIDE LABEL", "HANDRAIL AND CLIP")):
        x = 1250 + i*485
        d.rect(box(x, 600, 365, 102), ("#e8e3d6", "#4b5555", "#c38a42", "#849090")[i], "#7e7666", 5)
        d.text(text, x, 690, 30, 375)
    d.write(directory / "parts-and-key-travel.svg")

    d = Drawing(DEFAULT, 610, "Source-supported dormant fixtures")
    d.rect([0, 0, WIDTH, 610], PAPER)
    d.text("SOURCE-SUPPORTED DORMANT FIXTURES", 1554, 80, 52, 1750)
    d.circle(781, 275, 35, "#333c38", "#6d756c")
    d.circle(781, 275, 13, "#131a18", "#848779")
    d.text("PHONES · INACTIVE", 781, 380, 37, 560)
    d.rect(box(2290, 275, 150, 120), "#393931", "#7f8376", 18)
    for dy in (-38, -20, 0, 20, 38):
        d.path(f"M2234 {275+dy} H2346", "#616256")
    d.text("QUALITY · SHUTTER CLOSED", 2290, 380, 37, 730)
    d.write(directory / "dormant-fixtures.svg")

    d = Drawing(DEFAULT, 650, "Source display glyph studies on active layers")
    d.rect([0, 0, WIDTH, 650], PAPER)
    d.text("ACTIVE DISPLAY LAYERS", 1554, 77, 53, 1450)
    examples = [("PRESET RAIL", "CHECKOUT", 5), ("TEMPO", "120 BPM", 5), ("KEY RANGE", "F2 - C6", 4),
                ("EXPRESSION", "PRESSURE", 5), ("MACRO NAME", "MACRO 1", 3.25), ("FX SLOT", "ADD EFFECT", 5)]
    for i, (label, word, pitch) in enumerate(examples):
        x, y = 360 + (i%3)*760, 215 + (i//3)*182
        d.rect(box(x, y, 490, 80), GLASS, "#7e7666", 7)
        matrix(d, glyphs, word, x-(len(word)*6-2)*pitch/2, y-3*pitch, pitch)
        d.text(label, x, y-70, 26, 440)
    d.rect(box(2660, 215, 210, 84), GLASS, "#7e7666", 7)
    seven_segments(d, 2571, 188.12, "-100")
    d.text("EXP · SEVEN SEGMENT", 2660, 145, 26, 435)
    d.rect(box(2660, 397, 156, 84), GLASS, "#7e7666", 7)
    seven_segments(d, 2600, 370.12, "16t")
    d.text("ARP · TRIPLET", 2660, 327, 26, 435)
    d.write(directory / "source-display-overlays.svg")

    d = Drawing(DEFAULT, 680, "Source virtual modulation route drawing")
    d.rect([0, 0, WIDTH, 680], PAPER)
    d.text("VIRTUAL MODULATION ROUTE", 1554, 72, 54, 1650)
    d.rect([530, 160, 2578, 518], "#d6d0c1", "#828878", 12)
    d.circle(759, 321, 34, "#323c37", "#636e65")
    d.circle(2240, 321, 58, "#363f3a", "#879188")
    d.path("M759 321 C809 469 1019 469 1120 465 H1685 Q2060 450 2240 321", "#433b31", width=16)
    d.path("M759 319 C809 467 1019 467 1120 463 H1685 Q2060 448 2240 319", "#9b6738", width=8)
    d.circle(759, 321, 13, "#bd8a45")
    d.circle(2240, 321, 39, "none", "#bd8a45")
    d.text("MACRO JACK", 759, 255, 33, 330)
    d.text("CUTOFF", 2240, 222, 33, 330)
    d.text("While dragging or inspecting an assigned route", 1554, 592, 36, 1220)
    d.write(directory / "active-modulation-route.svg")


def static_plate(directory, controls):
    d = Drawing(MASTER, HEIGHT, "Orbital Module static plate")
    cabinet(d, [], plugin=True)
    for c in controls:
        if c["surface"] != "upper" or c.get("conditional") or not c.get("caption"):
            continue
        x, _ = c["pos"]
        x0, y0, x1, _ = c.get("opening", c["hit"])
        w = x1 - x0
        if c["kind"] in ("knob", "selector", "lamp"):
            d.rect(box(x, y0 - 19, max(78, w + 8), 32), "#d8b27c", radius=3)
        d.text(c["caption"], x, y0 - 19, 25, max(105, w + 16))
    d.write(directory / "static-plate-3840.svg")


def compare_projections(directory, name):
    masters = [ElementTree.parse(directory / f"{name}-{width}.svg").getroot()
               for width in (MASTER, DEFAULT, MINIMUM)]
    master = masters[0]
    for copy in masters[1:]:
        assert master.attrib["viewBox"] == copy.attrib["viewBox"]
        assert list(map(ElementTree.tostring, master)) == list(map(ElementTree.tostring, copy))
    print(f"{name}: control, label and route coordinates identical at 3840, 1380 and 860 widths.")


def source_replay(path, controls, excluded, plugin_kit):
    """Cross-check declaration text and capture anchors for the later compiled replay."""
    plugin = ROOT / "crates/ca72-plugin/src"

    def struct(file, name):
        return file.read_text().split(f"pub struct {name} {{", 1)[1].split("\n}", 1)[0]

    def ids(text):
        return set(re.findall(r'#\[id\s*=\s*"([^"]+)"\]', text))

    params = struct(plugin / "params.rs", "Ca72Params")
    nested = re.findall(r'#\[nested\(id_prefix = "(lfo\d)",[^\n]+\)\]\s+'
                        r'pub \w+: crate::lfo::(\w+)', params)
    direct = ids(params)
    expanded = {f"{prefix}_{ident}" for prefix, model in nested
                for ident in ids(struct(plugin / "lfo.rs", model))}
    expected = {ident for c in controls for ident in c["param"]} | set(excluded)
    declared = direct | expanded
    assert expected == declared, (sorted(declared - expected), sorted(expected - declared))

    log = ["Static replay from source. Live Rust and native interaction remain pending.",
           f"Ca72Params: {len(direct)} direct declarations, {len(expanded)} expanded LFO declarations.",
           "Missing and extra parameter IDs: none. The live Params::param_map test is authoritative.",
           "", "Standalone Audio & MIDI — geometry, drawing, pointer, keyboard and command:"]
    anchors = [
        (plugin / "standalone_settings.rs", ("const X:", "const Y:", "const WIDTH:", "const HEIGHT:",
         "const ROW_Y:", "const ROW_H:", "const VALUE_X:", "const BUTTON_Y:", "const ROWS:",
         "X + 45.0..X + 330.0", "self.local_error = self.app.refresh().err()",
         "f if f == ROWS =>", '"REFRESH", true', "KeyState::Down")),
        (plugin / "editor.rs", ("standalone_settings::take_requested", "dialog.press(x, y)",
                                "dialog.key(k)")),
        (plugin_kit / "crates/plugin-kit-standalone/src/lib.rs",
         ("pub fn refresh(&self)", "self.submit(Command::Refresh)")),
        (plugin_kit / "crates/plugin-kit-standalone/src/runtime.rs",
         ("Some(Command::Refresh)", "last_poll = Instant::now() - Duration::from_secs(2);")),
        (ROOT / "crates/ca72/src/voice.rs", ("pub fn tick_jacks", "pub(crate) fn tick_looped",
              "preamp.fine(ext[k] + t * feedback * y)", "the channels.")),
        (plugin / "engine.rs", ("pub fn output_gain(",)),
        (plugin / "lib.rs", ("fx.process_modulated(",)),
        (ROOT / "crates/ca72-panel/src/strip/worn.rs", ("fn seven(", "const SEGS:", "font::glyph")),
        (ROOT / "crates/ca72-panel/src/keyboard.rs", ("pub fn white_shape(", "pub fn hit(")),
    ]
    for file, needles in anchors:
        log += ["", f"{file.relative_to(ROOT) if file.is_relative_to(ROOT) else file.relative_to(plugin_kit)}"]
        found = set()
        for number, line in enumerate(file.read_text().splitlines(), 1):
            for needle in needles:
                if needle in line:
                    log.append(f"{number}: {line.strip()}")
                    found.add(needle)
        assert found == set(needles), (file, set(needles) - found)

    dialog = (plugin / "standalone_settings.rs").read_text()
    metrics = {key: float(number) for key, number in re.findall(
        r"const (X|Y|WIDTH|HEIGHT|ROWS): (?:f64|usize) = (\d+(?:\.\d+)?);", dialog)}
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in dialog
    assert "(BUTTON_Y..BUTTON_Y + 75.0).contains(&y)" in dialog
    y = metrics["Y"] + metrics["HEIGHT"] - 125
    x = metrics["X"]
    refresh = next(c for c in controls if c["id"] == "standalone_settings.refresh")
    assert refresh["hit"] == [x + 45, y, x + 330, y + 75]
    assert refresh["focus"] == metrics["ROWS"]
    log += ["", f"Refresh recorded hit: {refresh['hit']}; centre: {refresh['pos']}; focus: {refresh['focus']}.",
            "Full replay: pointer and key-down Enter both submit Refresh. Confirm dialog stays open.",
            "Capture normal/focused/disabled, popup paging, button travel, and live damage before critic."]
    path.write_text("\n".join(log) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--plugin-kit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--write-layout", action="store_true")
    args = parser.parse_args()
    snapshot = tomllib.loads(args.snapshot.read_text())
    manifest, layout = prepare(snapshot)
    controls = manifest["controls"]
    assert len(controls) == len({c["id"] for c in controls}) == len({c["element"] for c in controls})
    assert all(c["states"] and c["part"] for c in controls)
    before = Counter(p for c in snapshot["controls"] for p in c["param"])
    after = Counter(p for c in controls for p in c["param"])
    assert before == after and set(after.values()) == {1}
    geometry_rows, geometry_pairs = geometry_check(controls)
    print(f"Planning comparison: {len(before)} parameter IDs, {sum(not c['param'] for c in controls)} "
          f"parameter-free placements, {len(controls)} placements, zero lost, duplicate or empty mappings.")
    print(f"Fixed geometry: {geometry_rows} placements and {geometry_pairs} compatible pairs. "
          "Source modal precedence, keyboard stem polygons and separate rail variants applied.")
    print("Live Params::param_map, Arrangement::read, scene and native replay are pending.")
    for name, body in [("controls.toml", manifest_toml(manifest)), ("layout.toml", layout_toml(layout))]:
        path = ROOT / "design" / name
        if args.write_layout:
            path.write_text(body)
        else:
            assert path.read_text() == body, f"{name} differs from the drawing model"
    args.out.mkdir(parents=True, exist_ok=True)
    for size in (MASTER, DEFAULT, MINIMUM):
        print(proof(args.out, controls, ["full", "wheels", "global", "window"], size, plugin=True))
        print(proof(args.out, controls, ["compact"], size, compact=True, plugin=True))
    print(proof(args.out, controls, ["full", "wheels", "global", "window", "standalone"], DEFAULT))
    print(proof(args.out, controls, ["compact", "standalone"], DEFAULT, compact=True))
    for page in PAGE_TITLES:
        if page in ("wheels", "global"):
            continue
        base = ["wheels"] if page in ("keys", "lfo", "arp", "fx", "fx_pins", "exp") else []
        for size in (MASTER, DEFAULT):
            print(proof(args.out, controls, [*base, page], size))
    for name in ("full-wheels-global-window", "compact"):
        compare_projections(args.out, name)
    static_plate(args.out, controls)
    source_replay(args.out / "source-replay-static.log", controls, manifest["excluded"], args.plugin_kit)
    glyphs = source_font(args.plugin_kit / "crates/plugin-kit-materials/src/lib.rs")
    studies(args.out, glyphs, controls)


if __name__ == "__main__":
    main()
