#!/usr/bin/env python3
"""Produce the drafting manifest and vector elevations without a render or editor."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from math import cos, radians, sin
from pathlib import Path
import re
import tomllib
from xml.sax.saxutils import escape

import cairo

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
W, H, COMPACT, LOWER_SHIFT = 3108, 1856, 1085, 60
INK, SUB, AUDIO, CONTROL = "#ece0bf", "#c3b89a", "#e6b66d", "#a9b48a"
MOSS, OCHRE = "#687049", "#aa7840"
SHAPE_KEYS = {f"osc{i}_shape_mod" for i in (1, 2, 3)}
TIMED_KEYS = {"osc2_timed", "osc3_timed"}
CONDITIONAL = SHAPE_KEYS | TIMED_KEYS
STUDIES = {
    "preset_list", "preset_edit", "fx_browser", "settings", "settings_submenu",
    "midi_list", "modulation_overlay", "parameter_menu", "lfo_menu", "notices",
}
STRIPS = (
    (34, 363, "OSCILLATOR 1"), (373, 702, "OSCILLATOR 2"),
    (712, 1041, "OSCILLATOR 3"), (1051, 1253, "NOISE"),
    (1263, 1614, "EXTERNAL INPUT"), (1624, 2185, "FILTER"),
    (2195, 2657, "LOUDNESS VCA"), (2667, 3074, "MAIN OUTPUT"),
)


def box(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def size(rect):
    return rect[2] - rect[0], rect[3] - rect[1]


def centre(rect):
    l, t, r, b = rect
    return (l + r) / 2, (t + b) / 2


def source_inventory(snapshot):
    data = tomllib.loads(snapshot.read_text())
    rows = {r["id"]: r for r in data["controls"]}
    assert len(rows) == len(data["controls"])
    params = (PLUGIN / "src/params.rs").read_text().split("pub struct Ca72Params {")[1].split("\n}")[0]
    lfo = (PLUGIN / "src/lfo.rs").read_text()
    attr = r'#\[id = "([^"]+)"\]'
    ids = set(re.findall(attr, params))
    for prefix, name in re.findall(r'id_prefix = "([^"]+)".*?pub \w+: crate::lfo::(\w+)', params, re.S):
        body = lfo.split(f"pub struct {name} {{")[1].split("\n}")[0]
        ids.update(f"{prefix}_{p}" for p in re.findall(attr, body))
    ownership = Counter(p for r in rows.values() for p in r["param"])
    excluded = data["excluded"]
    assert ids == ownership.keys() | excluded.keys(), (ids - ownership.keys() - excluded.keys(), ownership.keys() - ids)
    assert not ownership.keys() & excluded.keys()
    assert all(n == 1 for n in ownership.values()), {p: n for p, n in ownership.items() if n != 1}
    source = (PANEL / "src/controls.rs").read_text()
    table = source.split("pub const CONTROLS: [Control; 117] = [")[1].split("\n];")[0]
    panel = re.findall(r'\b\w+\(\s*"([a-z0-9_]+)"\s*,\s*"', table)
    panel.extend(re.findall(r'param: "([a-z0-9_]+)"', table))
    columns = re.findall(r'"(lfo[1-4]_[a-z_]+)"', source.split("const LFO_COLUMNS:")[1].split("\n];")[0])
    panel.extend(columns[int(i) * 10 + int(j)] for i, j in re.findall(r'LFO_COLUMNS\[(\d)\]\[(\d)\]', table))
    assert len(panel) == len(set(panel)) == 117 and set(panel) <= rows.keys()
    settings = (PLUGIN / "src/standalone_settings.rs").read_text()
    constants = {name: float(value) for name, value in re.findall(r'^const (X|Y|WIDTH|HEIGHT|ROW_Y|ROW_H): f64 = ([\d.]+);', settings, re.M)}
    x, y, w, h = (constants[key] for key in ("X", "Y", "WIDTH", "HEIGHT"))
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in settings
    assert '(X + 45.0, 285.0, "REFRESH", true)' in settings
    assert re.search(r'\(BUTTON_Y\.\.BUTTON_Y \+ 75\.0\).*?\(X \+ 45\.0\.\.X \+ 330\.0\).*?self\.app\.refresh\(\)', settings, re.S)
    assert re.search(r'f if f == ROWS => \{\s*self\.local_error = self\.app\.refresh\(\)', settings)
    button_y = y + h - 125
    rid = "standalone_settings.refresh"
    assert rid not in rows
    rows[rid] = dict(
        id=rid, label="REFRESH", kind="button", param=[], surface="standalone_settings",
        element="standalone_settings/refresh",
        states=["released", "pressed", "keyboard focus", "inventory updated", "refresh error"],
        pos=[x + 187.5, button_y + 37.5], hit=[x + 45, button_y, x + 330, button_y + 75],
    )
    for index, name in enumerate(AUDIO_ROWS):
        top = constants["ROW_Y"] + index * constants["ROW_H"]
        row = rows[f"standalone_settings.{name}"]
        row["hit"] = [x, top, x + w, top + constants["ROW_H"]]
        row["pos"] = list(centre(row["hit"]))
    for name, left, right in (("cancel", w-710, w-405), ("apply_done", w-365, w-50)):
        row = rows[f"standalone_settings.{name}"]
        row["hit"] = [x+left, button_y, x+right, button_y+75]
        row["pos"] = list(centre(row["hit"]))
    editor = (PLUGIN / "src/editor.rs").read_text()
    assert re.search(r"if self\.ultra_note \{\s*self\.ultra_note = false;\s*self\.keep_settings\(Change::NoteRead\);\s*return;", editor)
    assert "range.value() != crate::params::Footage::Lo" in editor
    assert "at(&ca72_panel::render::MOD_KEYS).is_some_and(|n| !self.params.continuous(n))" in editor
    ultra = "notices.ultra"
    assert ultra not in rows
    rows[ultra] = dict(
        id=ultra, label="ULTRA NOTE / DISMISS", kind="row", param=[], surface="notices",
        element="notices/ultra", states=["hidden", "first-use notice", "dismissed on press"],
        pos=[W/2,H/2], hit=[0,0,W,H],
    )
    print(f"Declarations: {len(ids)} total / {len(ownership)} mapped / {len(excluded)} explicitly excluded. No missing, extra or duplicate IDs.")
    print("Parameter IDs:", " ".join(sorted(ids)))
    print("Panel table IDs:", " ".join(sorted(panel)))
    print(f"Refresh source: {rows[rid]['hit']}; pointer and ROWS + Enter invoke AppHandle::refresh.")
    print("ULTRA notice: open on first use, pointer consumes the press and records NoteRead.")
    return rows, excluded


def upper_positions():
    pos = {}
    for i, (left, _, _) in enumerate(STRIPS[:3], 1):
        a, b = left + 81, left + 247
        pos.update({
            f"osc{i}_range": (a, 255, "RANGE"),
            f"osc{i}_waveform": (b, 255, "WAVE"),
            f"osc{i}_volume": (a, 650, "LEVEL"),
            f"osc{i}_on": (b, 689, "ON"),
            f"osc{i}_shape_mod": (b, 458, "SHAPE MOD"),
        })
        if i > 1:
            pos[f"osc{i}_frequency"] = (a, 442, "FREQUENCY")
            pos[f"osc{i}_timed"] = (b, 404, "TIMED")
    return pos | {
        "osc3_control": (959, 566, "KEY CTRL"),
        "noise_type": (1152, 265, "TYPE"), "noise_volume": (1152, 500, "LEVEL"),
        "noise_on": (1152, 689, "ON"),
        "feedback": (1497, 265, "FEEDBACK"), "ext_volume": (1350, 451, "INPUT LEVEL"),
        "overload": (1524, 451, "OVERLOAD"), "ext_on": (1350, 689, "ON"),
        "cutoff": (1714, 242, "CUTOFF"), "emphasis": (1900, 242, "EMPHASIS"),
        "contour_amount": (2093, 242, "CONTOUR"),
        "filter_mode": (1714, 414, "MODE"), "filter_poles": (1900, 414, "POLES"),
        "filter_mod": (2093, 414, "MOD"),
        "keyboard_control_1": (1812, 538, "KBD 1"), "keyboard_control_2": (2001, 538, "KBD 2"),
        "filter_attack": (1714, 665, "ATTACK"), "filter_decay": (1900, 665, "DECAY"),
        "filter_sustain": (2093, 665, "SUSTAIN"),
        "loudness_attack": (2269, 378, "ATTACK"), "loudness_decay": (2426, 378, "DECAY"),
        "loudness_sustain": (2580, 378, "SUSTAIN"),
        "a440": (2426, 646, "A-440"), "volume": (2869, 334, "VOLUME"),
        "main_output": (2869, 602, "ON"), "phones": (2869, 470, "PHONES"),
        "tune": (180, 907, "TUNE"), "glide": (394, 907, "GLIDE"),
        "mod_mix": (632, 907, "MOD MIX"), "osc_mod": (875, 907, "OSC MOD"),
        "quality": (2445, 910, "QUALITY"), "quality_indicator": (2615, 910, "QUALITY WELL"),
        "power": (2824, 910, "POWER"), "power_lamp": (2989, 910, "ON"),
    }


def set_at(row, x, y, w=None, h=None):
    old_w, old_h = size(row["hit"])
    row["hit"] = box(x, y, old_w if w is None else w, old_h if h is None else h)
    row["pos"] = [x, y]


def place(rows):
    upper = upper_positions()
    assert upper.keys() == {r["id"] for r in rows.values() if r["surface"] == "upper"}
    layout = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
    sizes = {r["param"]: r["size"] for r in layout["control"] if "size" in r}
    rail_x = {"rail.macro": 96, "rail.star": 204, "rail.name": 1054, "rail.prev": 1908,
              "rail.next": 2008, "rail.save": 2149, "rail.panel": 2292,
              "rail.global": 2399, "rail.keys": 2504, "rail.lfo": 2599,
              "rail.arp": 2694, "rail.fx": 2789, "rail.exp": 2884, "rail.settings": 3006}
    boards = defaultdict(list)
    for rid, r in rows.items():
        surface = r["surface"]
        r["source_hit"] = r["hit"].copy()
        r["caption"] = r["label"].upper()
        r["zone"] = "fixed"
        x, y = r["pos"]
        w, h = size(r["hit"])
        if rid in upper:
            x, y, r["caption"] = upper[rid]
            if rid in sizes:
                sw, sh = sizes[rid]
                w, h = max(w, sw + 8), max(h, sh + 8)
            if rid == "osc_mod":
                w = 163
            if rid == "quality":
                w, h = max(w, 98), max(h, 128)
            if rid == "phones":
                w = h = 68
                r["zone"] = "dormant"
            if rid in CONDITIONAL:
                r["zone"] = "conditional"
                r["states"] += (["hidden away from LO", "available in LO"] if rid in TIMED_KEYS else
                                ["hidden in stepped waveform mode", "available in continuous waveform mode"])
        elif surface == "rail":
            x, y = rail_x[rid], 1034
            if rid == "rail.settings":
                r["caption"] = "SETUP"
            if rid == "rail.star":
                r["caption"] = "FAV"
        elif surface == "standalone":
            x, y = {"standalone.tempo": (1400, 50), "standalone.typing": (1600, 50),
                    "standalone.midi": (1710, 50), "standalone.panic": (1820, 50)}[rid]
            r["caption"] = {"standalone.typing": "TYPE", "standalone.tempo": "TEMPO"}.get(rid, r["caption"])
        elif surface == "standalone_settings":
            place_audio_midi(r)
            boards[surface].append(r)
            continue
        elif surface in STUDIES:
            r["zone"] = "context"
            boards[surface].append(r)
            continue
        else:
            y += LOWER_SHIFT
            if rid == "resize_grip":
                x, y = 3055, 1825
            if surface == "keys" and r["kind"] == "white_key":
                y = r["hit"][3] + LOWER_SHIFT - 90
            if rid in ("pitch_wheel", "mod_wheel"):
                x = 113 if rid == "pitch_wheel" else 252
                y += 7
                w, h = max(w,126), max(h,276.5)
                if rid == "mod_wheel":
                    r["caption"] = "MOD"
            if rid == "note_priority":
                r["caption"] = "PRIORITY"
            if rid == "velocity_jack":
                r["caption"] = "VEL"
            if rid.startswith("velocity_lamp."):
                r["caption"] = ""
            if rid in ("pressure_mod", "timbre_mod"):
                r["caption"] = r["caption"].replace("MODULATION", "MOD")
            if surface == "lfo":
                r["caption"] = re.sub(r"^LFO [1-4] ", "", r["caption"].split(" (")[0])
            if surface == "macro":
                index = int(rid[5]) - 1
                x = 112 + 175 * (index % 2)
                y += 10 if r["kind"] == "jack" else 0
        if surface == "keys" and r["kind"] == "white_key":
            r["hit"] = [r["hit"][0], r["hit"][1] + LOWER_SHIFT, r["hit"][2], r["hit"][3] + LOWER_SHIFT]
            r["pos"] = [x, y]
        else:
            set_at(r, x, y, w, h)
        if rid in CONDITIONAL:
            r["hit"] = [x - 36, y - 18, x + 69, y + 18]
        if rid == "quality":
            r["hit"] = [x - 58, y - 64, x + 40, y + 64]
        boards[surface].append(r)

    for surface in sorted(STUDIES):
        for index, row in enumerate(sorted(boards[surface], key=lambda r: (r["source_hit"][1], r["source_hit"][0]))):
            column, line = divmod(index, 7)
            set_at(row, 574 + column * 930, 358 + line * 151, 850, 84)
    set_at(rows["presets.search"], 413, 1176, 675, 53)
    return boards, layout


AUDIO_ROWS = ("output_device", "output_channels", "external_input", "input_channels",
              "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo")


def place_audio_midi(row):
    rid = row["id"].split(".")[-1]
    labels = {"buffer_size": "BUFFER REQUEST", "apply_done": "APPLY / DONE", "error": "ERROR / WARNING"}
    row["caption"] = labels.get(rid, row["caption"])
    row["zone"] = "dialog"
    if rid in AUDIO_ROWS:
        set_at(row, 1546, 435 + AUDIO_ROWS.index(rid) * 90)
    elif rid == "menu_choice":
        row["zone"] = "picker"
        set_at(row, 1870, 613, 1730, 64)
    elif rid in ("refresh", "cancel", "apply_done"):
        set_at(row, {"refresh": 620, "cancel": 2150, "apply_done": 2510}[rid], 1555,
               {"refresh": 300, "cancel": 305, "apply_done": 315}[rid], 75)
    else:
        row["zone"] = "read-only"
        set_at(row, 1535, {"audio_backend": 327, "tempo_source": 1260, "error": 1374}[rid], 2210, 60)


def toml_value(value):
    if isinstance(value, str):
        import json
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    return f"{value:.9g}"


def write_manifest(path, rows, excluded):
    chunks = ["# Generated with design/elevations.py. Hit coordinates are drawing units.\n",
              "[excluded]\n" + "".join(f"{k} = {toml_value(v)}\n" for k, v in excluded.items())]
    for row in sorted(rows.values(), key=lambda r: r["id"]):
        chunks.append("[[controls]]\n" + "".join(f"{k} = {toml_value(v)}\n" for k, v in row.items()))
    path.write_text("\n".join(chunks))


def write_layout(path, rows, layout):
    # Arrangement owns only the official upper placements and fixture geometry.
    chunks = ["format = 1\ncontrols = 8\n\n[panel]\nface = 868\nwood = 120\n", "[fixtures]\n"]
    for name, rid in (("power", "power"), ("lamp", "power_lamp"), ("overload", "overload"), ("ultra", "quality_indicator")):
        x, y = rows[rid]["pos"]
        chunks.append(f"{name} = [{x}, {y - 120}]\n")
    px, py = rows["phones"]["pos"]
    chunks.append(f"plate = [102, -99]\nphones = [{px}, {py - 120}, 34]\nscrews = [[59, -72, 7], [3049, -72, 7]]\n")
    for control in layout["control"]:
        rid = control["param"]
        x, y = rows[rid]["pos"]
        chunks.append(f"\n[[control]]\nparam = {toml_value(rid)}\nat = [{x}, {y - 120}]\n")
        for key, item in control.items():
            if key not in ("param", "at"):
                if rid == "osc_mod" and key == "size":
                    item = [155, item[1]]
                value = str(item).lower() if isinstance(item, bool) else toml_value(item)
                chunks.append(f"{key} = {value}\n")
    path.write_text("".join(chunks))


@lru_cache(maxsize=None)
def ink_path(text, points):
    context = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    context.select_font_face("URW Gothic", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    context.set_font_size(points)
    context.move_to(0, 0)
    context.text_path(text)
    bounds = context.path_extents()
    commands = ("M", "L", "C", "Z")
    path = " ".join(commands[op] + " ".join(f"{n:.3f}" for n in coords)
                    for op, coords in context.copy_path())
    return path, bounds


class Drawing:
    def __init__(self, name, height):
        self.name = name
        self.height = height
        self.items = []
        self.captions = []

    def add(self, markup):
        self.items.append(markup)

    def rect(self, bounds, fill, stroke="none", radius=0, weight=2):
        a, b, c, d = bounds
        self.add(f'<rect x="{a:.3f}" y="{b:.3f}" width="{c-a:.3f}" height="{d-b:.3f}" '
                 f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')

    def circle(self, x, y, radius, fill, stroke="none", weight=2):
        self.add(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')

    def line(self, path, ink, weight=3, attrs=""):
        self.add(f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{weight}" {attrs}/>')

    def label(self, text, x, y, points=30, color=INK, max_width=None, fit=False):
        if not text:
            return
        path, (a, b, c, d) = ink_path(text, points)
        width = c - a
        stretch = min(1, max_width / width) if fit and max_width and width else 1
        if max_width is not None:
            assert width * stretch <= max_width + .001, (self.name, text, width, max_width)
        ink = box(x, y, width * stretch, d - b)
        self.captions.append((text, ink, size(ink)[1]))
        self.add(f'<path aria-label="{escape(text, {chr(34): "&quot;"})}" d="{path}" '
                 f'transform="translate({x:.3f} {y:.3f}) scale({stretch:.5f} 1) '
                 f'translate({-(a+c)/2:.3f} {-(b+d)/2:.3f})" fill="{color}"/>')

    def save(self, output):
        violations = []
        min_ratio = float("inf")
        for (a, ar, ah), (b, br, bh) in combinations(self.captions, 2):
            xgap = max(ar[0] - br[2], br[0] - ar[2], 0)
            ygap = max(ar[1] - br[3], br[1] - ar[3], 0)
            ratio = (xgap**2 + ygap**2)**0.5 / (max(ah, bh) or 1)
            min_ratio = min(min_ratio, ratio)
            if ratio < 0.5:
                violations.append((a, b, round(ratio, 2)))
        assert not violations, (self.name, violations)
        for label, ink, _ in self.captions:
            assert 0 <= ink[0] < ink[2] <= W and 0 <= ink[1] < ink[3] <= self.height, (self.name, label, ink)
        cap = ink_path("H", 30)[1]
        default_cap = (cap[3] - cap[1]) * 1380 / W
        print(f"{self.name}: {len(self.captions)} ink boxes; minimum gap {min_ratio:.2f} cap heights; "
              f"standard capitals {default_cap:.2f} px at 1380; "
              f"smallest ink box {min(h for _, _, h in self.captions)*1380/W:.2f} px")
        body = "\n".join(self.items)
        for tag, width in (("default", 1380), ("minimum", 860), ("4k-placement", 3840)):
            header = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{round(width*self.height/W)}" viewBox="0 0 {W} {self.height}">'
            (output / f"{self.name}-{tag}.svg").write_text(header + "\n" + body + "\n</svg>\n")


DEFS = """
<defs>
  <linearGradient id="room" gradientUnits="userSpaceOnUse" x1="0" x2="2800" y1="0" y2="1835">
    <stop stop-color="#fff3cf" stop-opacity=".105"/><stop offset="1" stop-color="#100c08" stop-opacity=".21"/>
  </linearGradient>
  <linearGradient id="al" x2="0" y2="1" gradientUnits="objectBoundingBox">
    <stop stop-color="#817b63"/><stop offset=".22" stop-color="#746f5a"/>
    <stop offset=".24" stop-color="#79745e"/><stop offset=".89" stop-color="#5d594a"/><stop offset="1" stop-color="#474339"/>
  </linearGradient>
  <pattern id="grain" width="89" height="9" patternUnits="userSpaceOnUse">
    <path d="M0 1.1h89 M0 6.4h89" stroke="#fff3d2" stroke-opacity=".075"/>
    <path d="M0 3.5h89 M0 8.6h89" stroke="#140f0c" stroke-opacity=".18"/>
  </pattern>
  <marker id="arrow" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"
    viewBox="0 0 5 5" markerUnits="strokeWidth"><path d="M0 0L5 2.5L0 5Z" fill="#e6b66d"/></marker>
  <marker id="cv" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"
    viewBox="0 0 5 5" markerUnits="strokeWidth"><path d="M0 0L5 2.5L0 5Z" fill="#a9b48a"/></marker>
</defs>
"""


def screw(d, x, y):
    d.circle(x, y, 10, "#171711")
    d.circle(x, y - 1, 7, "#8c8267", "#514d3d")
    d.line(f"M{x-4} {y+1}l8 -4", "#2c291e", 2)


def inset(d, bounds):
    d.rect(bounds, "url(#al)", "#25251e")
    d.rect(bounds, "url(#grain)")


def base(d, compact=False):
    d.add(DEFS)
    d.rect([0, 0, W, d.height], "#1e1d19", "#100f0c", 17, 3)
    d.rect([23, 8, W-23, d.height-10], "#292823", "#5b5140", 8)
    inset(d, [7, 45, 21, d.height-25])
    inset(d, [W-21, 45, W-7, d.height-25])
    for a, b, title in STRIPS:
        fill = "#4f4b3b" if title == "EXTERNAL INPUT" else "#302f27"
        d.rect([a, 105, b, 736], fill, "#171610", 5)
        d.line(f"M {a+2} 723 V 106 H {b-2}", "#4d493a", 2)
        inset(d, [a+1, 105, b-1, 151])
        d.label(title, (a+b)/2, 128, 33, "#fbefcc", b-a-23)
    d.rect([35, 826, 3073, 983], "#302e26", "#161510", 7)
    d.rect([35, 995, 3073, 1068], "#4e4838", "#171610", 5)
    if not compact:
        d.rect([34, 1098, 3074, 1796], "#312f26", "#151410", 6)
        d.line("M 370 1102 V 1795", "#6a5c43", 3)
    d.rect([24, 8, W-24, d.height-10], "url(#room)", radius=8)
    d.label("CA-72", 192, 47, 54)
    d.label("KINGSTON DUB DESK", 510, 49, 33, SUB)
    for a in (56, W-56):
        for b in (49, d.height - 24):
            screw(d, a, b)


def routes(d):
    arrow = 'marker-end="url(#arrow)"'
    cv = 'stroke-dasharray="9 7" marker-end="url(#cv)"'
    # Five input strips terminate on the one physical mixer bus.
    for x in (115, 454, 793, 1152, 1350):
        d.line(f"M{x} 727v47", AUDIO, 3, arrow)
        d.circle(x, 780, 5, AUDIO)
    d.line("M115 780H1455 M1594 780H1860 M1972 780H2370 M2525 780H2779 M2959 780H3030", AUDIO, 3, arrow)
    for name, x in (("MIXER BUS", 1524), ("FILTER", 1916), ("LOUDNESS VCA", 2447), ("MAIN OUTPUT", 2869)):
        d.label(name, x, 779, 27, AUDIO)
    d.label("HOST INPUT", 1350, 263, 29, INK)
    d.label("PREAMP", 1350, 555, 26, SUB)
    d.line("M1350 289v65 M1350 520v15 M1350 580v67", AUDIO, 3, arrow)
    # Separate dashed return. Crosses the lower spine in a gap, never at a summing dot.
    d.line("M2525 780v27H1588V267h-35 M1440 265v32h-62v29h-28", CONTROL, 3, cv)
    d.circle(2525, 780, 5, AUDIO)
    d.label("VOICE FEEDBACK", 2117, 808, 25, CONTROL)
    d.label("FILTER CONTOUR", 1900, 570, 26, CONTROL)
    d.label("LOUDNESS CONTOUR", 2426, 473, 30, CONTROL)
    d.line("M2117 587h50V242h-16", CONTROL, 2.5, cv)
    d.line("M2426 490v37h175v201", CONTROL, 2.5, cv)


def profile(d, row, state="neutral", legend=True):
    rid, kind = row["id"], row["kind"]
    x, y = row["pos"]
    a, b, c, e = row["hit"]
    w, h = size(row["hit"])
    cap = "#b68246" if rid in ("cutoff", "feedback", "ext_volume", "volume", "emphasis") else MOSS
    if rid.startswith("loudness") or rid.startswith("filter_"):
        cap = OCHRE
    d.add(f'<g id="{rid.replace(".", "-")}" data-element="{row["element"]}">')
    if kind in ("knob", "selector"):
        radius = min(w, h) * .37
        d.circle(x, y, radius + 9, "#211e16", "#7a6b4e")
        d.circle(x, y, radius + 4, "#3b3729")
        if kind == "selector":
            selector_marks(d, row)
        else:
            for k in range(11):
                theta = radians(140 + 26*k)
                dx, dy = cos(theta), sin(theta)
                d.line(f"M{x+dx*(radius+12):.2f} {y+dy*(radius+12):.2f}"
                       f"L{x+dx*(radius+18):.2f} {y+dy*(radius+18):.2f}", "#a99972", 2)
        d.circle(x, y, radius, "#353528", "#91815b", 3)
        if kind == "selector":
            d.rect(box(x, y, 2*radius-15, radius+9), "#454431", "#5b5941", 9)
        else:
            for k in range(24):
                theta = radians(k * 15)
                dx, dy = cos(theta), sin(theta)
                d.line(f"M{x+dx*(radius-8):.2f} {y+dy*(radius-8):.2f}"
                       f"L{x+dx*(radius-1):.2f} {y+dy*(radius-1):.2f}", "#171c13", 2)
            d.circle(x, y, radius-8, cap, "#857254")
        if state != "neutral":
            d.line(f"M{x} {y-radius+9}v{radius*.5:.2f}", INK, 4)
        if legend:
            profile_legend(d, row)
    elif kind in ("lamp", "jack"):
        r = min(w, h) * .43
        d.circle(x, y, r, "#76664b" if kind == "jack" else "#211d14", "#9a8662", 2)
        d.circle(x, y, r * .72, "#191813" if kind == "jack" else "#4d3921")
        if kind == "lamp" and state == "lit":
            d.circle(x, y, r * .55, "#d98736")
            d.circle(x-1, y-2, r * .22, "#ffe6af")
        if legend:
            d.label(row["caption"], x, b - 21, 27, INK)
    elif kind == "wheel":
        d.rect([a+8, b+6, c-8, e-6], "#14140f", "#70634a", 19)
        d.rect([a+22, b+20, c-22, e-20], "#373b2a", "#656b4d", 16)
        for yy in range(round(b+44), round(e-35), 15):
            d.line(f"M{a+24} {yy}H{c-24}", "#1e2317", 3)
        if legend:
            d.label(row["caption"], x, b - 17, 27)
    elif kind == "grip":
        for offset in (13, 23, 34):
            d.line(f"M{c-8-offset} {e-7}l{offset} {-offset}", "#a3936e", 4)
    elif kind == "display" or kind == "field":
        d.rect([a+3, b+3, c-3, e-3], "#57503c", "#191612", 7)
        d.rect([a+9, b+7, c-9, e-7], "#1d1a11", "#756143", 4)
        if legend:
            # The aperture is empty. Transfer labels are on the adjacent metal.
            if rid == "standalone.tempo":
                d.label(row["caption"], a-59, y, 25, SUB)
            else:
                d.label(row["caption"], x, b-16, 25, SUB)
    else:
        d.rect([a+1,b+1,c-1,e-1], "#1e1b13", "#8b7c58", 5)
        body = [a+6,b+6,c-6,e-6]
        if kind == "toggle" or (kind == "switch" and h > 1.35 * w):
            if kind == "toggle":
                d.rect(body, "#605944", "#16140f", 5)
                if state != "neutral":
                    d.line(f"M{x} {y+4}v-16", "#b5a780", 7)
            else:
                d.rect(body, "#53573a", "#25281b", 6)
                d.line(f"M{x} {b+11}V{e-11}", "#8d8b65", 3)
            if legend:
                d.label(row["caption"], x, b-15, 25)
        else:
            down = state == "pressed"
            d.rect(body, "#3e412b" if down else "#53583b", "#292d20", 5)
            d.line(f"M{a+8} {b+(13 if down else 7)}H{c-8}", "#848260", 2)
            if legend:
                points = min(29, h*.78)
                text = row["caption"]
                d.label(text, x, y, points, INK, w-13, fit=True)
    d.add("</g>")


def profile_legend(d, row):
    x, y = row["pos"]
    b = row["hit"][1]
    rid = row["id"]
    caption_y = max(172, b - 19) if row["surface"] == "upper" else b - 21
    if row["kind"] == "selector":
        caption_y = y + 77
    if rid in ("osc2_frequency", "osc3_frequency"):
        caption_y = y + 91
    if rid in ("filter_attack", "filter_decay", "filter_sustain"):
        caption_y += 21
    d.label(row["caption"], x, caption_y, 29, INK)


@lru_cache(maxsize=None)
def selector_set(name):
    art = (PANEL / "src/art.rs").read_text()
    glyphs = dict(re.findall(r'const (\w+): &str = "(M [^"]+)";', art))
    values = re.search(rf'const {name}: \[&str; 6\] = \[([^]]+)\]', art)[1]
    angles = re.search(r'const SIX: \[f64; 6\] = \[([^]]+)\]', art)[1]
    return [(float(angle), value.strip('"') if value.startswith('"') else glyphs[value])
            for angle, value in zip(angles.split(", "), values.split(", ")) if value != '""']


def selector_marks(d, row):
    rid = row.get("original_id", row["id"])
    name = "MODES" if rid == "filter_mode" else "POLES" if rid == "filter_poles" else (
        "RANGES" if rid.endswith("_range") else "WAVES3" if rid.startswith("osc3") else "WAVES12")
    x, y = row["pos"]
    for angle, value in selector_set(name):
        dx, dy = sin(radians(angle)), -cos(radians(angle))
        d.line(f"M{x+52*dx:.2f} {y+58*dy:.2f}L{x+59*dx:.2f} {y+66*dy:.2f}", SUB, 2)
        px, py = x+69*dx, y+85*dy
        if value.startswith("M "):
            d.line(value, INK, 2.4, f'transform="translate({px:.2f} {py:.2f}) scale(.82)" stroke-linejoin="round"')
        else:
            d.label(value, px, py, 22, INK)


def key_geometry(rows):
    keys = [rows[f"key.{i}"] for i in range(1, 45)]
    assert Counter(r["kind"] for r in keys) == {"white_key": 26, "black_key": 18}
    black_top = keys[0]["hit"][1]
    notch_y = max(r["hit"][3] for r in keys if r["kind"] == "black_key") + 5
    rectangles = {}
    for i, key in enumerate(keys):
        a, b, c, e = key["hit"]
        if key["kind"] == "black_key":
            rectangles[key["id"]] = [[a,b,c,e]]
        else:
            prev = keys[i-1] if i else None
            following = keys[i+1] if i+1 < len(keys) else None
            left = prev["hit"][2] + 3 if prev and prev["kind"] == "black_key" else a
            right = following["hit"][0] - 3 if following and following["kind"] == "black_key" else c
            rectangles[key["id"]] = [[left, black_top, right, notch_y], [a, notch_y, c, e]]
        key["hit_pieces"] = rectangles[key["id"]]
    return rectangles


def draw_key(d, row, down=False):
    x, y = row["pos"]
    d.add(f'<g id="{row["id"].replace(".", "-")}" data-element="{row["element"]}">')
    for a, b, c, e in row["hit_pieces"]:
        if row["kind"] == "black_key":
            d.rect([a,b,c,e], "#1c2117", "#14150f", 4)
            drop = 12 if down else 34
            d.rect([a+4,b+3,c-4,e-drop], "#34392b", "#545843", 4)
            d.line(f"M{a+5} {e-drop}H{c-5}", "#777052", 2)
        else:
            d.rect([a,b,c,e], "#b6ae8c" if down else "#d1c7a3")
            if [a,b,c,e] == row["hit_pieces"][-1]:
                d.rect([a,e-(8 if down else 22),c,e], "#86785b")
    d.add("</g>")


def show(d, rows, omit=()):
    for r in rows:
        if r["id"] in omit or r["zone"] in ("conditional", "dormant"):
            continue
        if r["kind"] in ("white_key", "black_key"):
            draw_key(d, r)
        else:
            profile(d, r)


def relocate(row, x, y, width=None, height=None, rid=None):
    result = row.copy()
    set_at(result, x, y, width, height)
    if rid:
        result["original_id"] = result["id"]
        result["id"] = rid
    return result


def upper_face(d, boards, compact=False, standalone=False, fixtures=True):
    base(d, compact)
    routes(d)
    if fixtures:
        show(d, boards["upper"])
        show(d, boards["rail"])
        if standalone:
            show(d, boards["standalone"])
        if compact:
            profile(d, relocate(boards["window"][0], 3077, 1062, 44, 44, "resize_grip_compact"), legend=False)
        else:
            show(d, boards["window"])
    else:
        for row in boards["upper"]:
            if row["zone"] != "fixed":
                continue
            if row["kind"] == "selector":
                selector_marks(d, row)
            x, y = row["pos"]
            w, h = size(row["hit"])
            if row["kind"] in ("knob", "selector", "lamp"):
                radius = min(w,h) * .38
                d.circle(x, y, radius, "#211d15", "#79694a", 2)
            else:
                d.rect(box(x, y, w-9, h-9), "#211d15", "#79694a", 4)
            if row["kind"] in ("knob", "selector"):
                profile_legend(d, row)


def bay(d, boards, surface, key="wheels"):
    if key:
        show(d, boards[key])
    if surface == "keys":
        bed = [401, 1169, 3050, 1798]
        d.rect(bed, "#1a1911", "#796b4d", 6)
    show(d, boards[surface])
    if surface == "fx":
        show(d, boards["fx_pins"])
    if surface == "global":
        d.label("VOICE MODE", 673, 1117, 29)
        d.label("STEREO", 1600, 1117, 29)
        d.label("DRIVE / OUTPUT LEVEL", 2735, 1117, 29)
    if surface == "fx":
        d.label("STANDALONE INSERT CHAIN", 1640, 1103, 28, AUDIO)
        for x in (989, 1615, 2241):
            d.line(f"M{x-12} 1420h26", AUDIO, 2, 'marker-end="url(#arrow)"')
    if surface == "macro":
        d.label("MACRO CONTROL", 1736, 1358, 39, CONTROL)
        d.line("M395 1445H2550", CONTROL, 2, 'stroke-dasharray="10 10" marker-end="url(#cv)"')
        d.label("LFO, VELOCITY AND MACRO ROUTING IS DRAWN LIVE", 1538, 1510, 29, SUB)


STUDY_TITLES = {
    "preset_list": "PRESET RESULTS", "preset_edit": "PRESET EDIT ACTIONS",
    "fx_browser": "FX BROWSER AND PARAMETER PINS", "settings": "SETTINGS",
    "settings_submenu": "CONTEXT OPTIONS", "midi_list": "MIDI LEARN",
    "modulation_overlay": "MODULATION OVERLAYS", "parameter_menu": "PARAMETER CONTEXT MENUS",
    "lfo_menu": "LFO WAVEFORM MENUS", "notices": "STATUS AND NOTICES",
}


def study(d, boards, surface):
    d.add(DEFS)
    d.rect([34, 34, 3074, d.height-34], "#292823", "#514b38", 15)
    inset(d, [34, 34, 3074, 145])
    d.label(STUDY_TITLES[surface], W/2, 89, 51, INK)
    for row in boards[surface]:
        profile(d, row)


def audio_midi(d, boards, picker=False):
    d.add(DEFS)
    d.rect([0,0,W,H], "#12120d")
    d.rect([345, 166, 2747, 1670], "#39362a", "#817556", 17, 4)
    inset(d, [345,166,2747,267])
    d.label("AUDIO & MIDI", 1535, 217, 48)
    for r in boards["standalone_settings"]:
        if r["zone"] == "picker":
            continue
        rid = r["id"].split(".")[-1]
        if rid in AUDIO_ROWS:
            a,b,c,e = r["hit"]
            y = r["pos"][1]
            d.add(f'<g data-element="{r["element"]}">')
            d.rect([a+15,b+5,c-15,e-5], "#2a271c", "#6f6146", 5)
            d.label(r["caption"], 675, y, 29, INK, 452)
            d.rect([936,b+8,c-24,e-8], "#211d14", "#514733", 4)
            d.line(f"M{c-65} {y-6}l10 10 10-10", AUDIO, 3)
            d.add("</g>")
        else:
            profile(d, r)
    if picker:
        r = next(r for r in boards["standalone_settings"] if r["zone"] == "picker")
        a,b,c,_ = r["hit"]
        d.rect([a-11,b-14,c+11,b+402], "#1b1912", "#b3a075", 8)
        for index in range(5):
            ys = b+32+index*64
            d.rect([a,ys-26,c,ys+26], "#342e20", "#6b5c40", 4)
        d.line(f"M{a+42} {b+355}l12 13 12-13 M{c-66} {b+368}l12-13 12 13", AUDIO, 3)
        d.label("DEVICE CHOICES", (a+c)/2, b+350, 29, SUB)


def dot_font(kit):
    body = kit.read_text().split("const ASCII:")[1].split("\n    ];")[0]
    rows = [tuple(int(n, 16) for n in re.findall(r"0x[0-9A-Fa-f]+", line))
            for line in body.splitlines()[1:] if line.lstrip().startswith("[0x")]
    assert len(rows) == 95 and all(len(glyph) == 7 for glyph in rows)
    return {chr(32 + i): dots for i, dots in enumerate(rows)}


def dots(d, font, text, x, y, step):
    left = x - (len(text) * 6 - 2) * step / 2
    for index, c in enumerate(text):
        for line, bits in enumerate(font[c]):
            for col in range(5):
                if (bits >> (4-col)) & 1:
                    d.circle(left+(index*6+col)*step, y+(line-3)*step, step*.36, "#f0a13e")


def seven(d, x, y, text):
    source = (PANEL / "src/strip/worn.rs").read_text().split("const SEGS:")[1].split("\n    ];")[0]
    codes = dict(re.findall(r"\('([^']+)', \"([a-g]*)\"\)", source))
    assert len(codes) == 18
    # Source module dimensions and tilt from strip::{DIGIT_PITCH,DIGIT_HEIGHT}, worn::seven.
    strip = (PANEL / "src/strip.rs").read_text()
    pitch = float(re.search(r"const DIGIT_PITCH: f64 = ([\d.]+);", strip)[1])
    readout_h = float(re.search(r"const READOUT: \(f64, f64\) = \([\d.]+, ([\d.]+)\);", strip)[1])
    fraction = float(re.search(r"const DIGIT_HEIGHT: f64 = READOUT.1 \* ([\d.]+);", strip)[1])
    h = readout_h * fraction
    w, t = pitch*.68, pitch*.19
    hx = t/2+1.3
    y1, y2, y3, y4 = t/2+1.2, h/2-1.2, h/2+1.2, h-t/2-1.2
    seg = {"a": [hx,0,w-hx,t], "g": [hx,h/2-t/2,w-hx,h/2+t/2], "d": [hx,h-t,w-hx,h],
           "f": [0,y1,t,y2], "b": [w-t,y1,w,y2], "e": [0,y3,t,y4], "c": [w-t,y3,w,y4]}
    group = f"translate({x-len(text)*pitch/2:.3f} {y-h/2:.3f})"
    d.add(f'<g transform="{group}">')
    for index, c in enumerate(text):
        d.add(f'<g transform="translate({index*pitch:.3f} 0) skewX(-7)">')
        for key, shape in seg.items():
            d.rect(shape, "#f0a13e" if key in codes[c] else "#3f2b19", radius=1.6)
        d.add("</g>")
    d.add("</g>")


def parts(d, rows, font):
    d.add(DEFS)
    d.rect([34,34,3074,d.height-34], "#2f2c23", "#66583f", 13)
    inset(d, [34,34,3074,136])
    d.label("PARTS AND LIVE DISPLAY STUDY", 1554, 83, 49)
    samples = [
        ("osc1_volume","POT"), ("osc1_range","SELECTOR"), ("ext_on","ROCKER"),
        ("power","POWER ROCKER"), ("quality","THREE-POSITION LEVER"), ("arp.up","PUSH KEY"),
        ("pitch_wheel","WHEEL"), ("lfo1_level","MODULATION JACK"),
        ("overload","LAMP / DARK"), ("overload","LAMP / DRIVEN"),
        ("rail.name","DOT MATRIX"), ("arp_rate.readout","SEVEN SEGMENTS"),
        ("quality_indicator","QUALITY APERTURE"), ("resize_grip","GRIP"),
        ("osc2_shape_mod","CONTINUOUS MODE KEY"),
    ]
    for index, (rid, label) in enumerate(samples):
        row, col = divmod(index, 5)
        x, y = 390 + col * 583, 340 + row * 437
        d.rect(box(x, y, 530, 398), "#363226", "#594e39", 4)
        d.label(label, x, y-161, 31)
        original = rows[rid]
        w,h = size(original["hit"])
        changed = relocate(original, x, y+21, min(w,470), h, f"study_{index}")
        profile(d, changed, "lit" if label.endswith("DRIVEN") else "shown", legend=False)
        if label == "DOT MATRIX":
            dots(d, font, "PRESET", x, y+20, 5)
        if label == "SEVEN SEGMENTS":
            seven(d, x, y+22, "16t")
    for i, rid in enumerate(("key.1", "key.2")):
        for press in (False, True):
            x, y = 136 + 437 * (2 * i + press), 1570
            d.label(("NATURAL" if i == 0 else "SHARP") + (" / DOWN" if press else " / UP"), x+160, y-49, 30)
            sample = relocate(rows[rid], x+160, y+75, 135 if i == 0 else 89, 182, f"key_study_{i}_{press}")
            sample["hit_pieces"] = [sample["hit"]]
            draw_key(d, sample, press)
    d.label("UNPRESSED / PRESSED", 2235, 1521, 30)
    for i, state in enumerate(("released", "pressed")):
        sample = relocate(rows["arp.up"], 2135 + 202*i, 1633, 161, 86, f"button_study_{i}")
        profile(d, sample, state)
    screw(d, 2800, 1627)
    d.label("FLUSH SCREW", 2800, 1539, 30)


def assigned_modulation(d, boards, rows, font):
    upper_face(d, boards)
    bay(d, boards, "lfo")
    source = rows["lfo1_level"]["pos"]
    target = rows["cutoff"]["pos"]
    sx, sy = source
    tx, ty = target
    d.line(f"M{sx} {sy}C {sx+160} {sy+22} {tx-285} {ty+600} {tx} {ty}", "#13170e", 13)
    d.line(f"M{sx} {sy}C {sx+160} {sy+22} {tx-285} {ty+600} {tx} {ty}", CONTROL, 6)
    d.circle(sx, sy, 9, CONTROL, "#292e1d", 4)
    d.circle(tx, ty, 64, "none", CONTROL, 5)
    rx, ry = rows["rail.name"]["pos"]
    dots(d, font, "LFO 1 TO CUTOFF", rx, ry, 5)
    for rid in sorted(CONDITIONAL):
        profile(d, rows[rid], "shown")


def dormant(d, row):
    d.add(DEFS)
    d.rect([0,0,W,d.height], "#312d22")
    d.label("PHONES", 1554, 164, 52)
    profile(d, relocate(row, 1554, 396, 270, 270), legend=False)
    d.label("DORMANT FIXTURE", 1554, 623, 40, SUB)


def audit_geometry(rows, boards):
    keys = key_geometry(rows)
    fixed_sets = [
        ("base", boards["upper"] + boards["rail"] + boards["window"] + boards["standalone"]),
        ("compact", boards["upper"] + boards["rail"] + boards["standalone"] +
         [relocate(boards["window"][0], 3077, 1062, 44, 44, "resize_grip_compact")]),
        *[(s, boards[s] + boards["wheels"]) for s in ("keys","global","lfo","arp","exp")],
        ("macro", boards["macro"] + boards["global"]), ("fx", boards["fx"] + boards["fx_pins"] + boards["wheels"]),
        ("presets", boards["presets"]),
        ("Audio & MIDI", [r for r in boards["standalone_settings"] if r["zone"] == "dialog"]),
    ]
    result = []
    for name, roster in fixed_sets:
        if name not in ("base", "compact", "Audio & MIDI"):
            roster = roster + boards["window"] + boards["rail"]
        rectangles = [(r["id"], p) for r in roster if r["zone"] != "dormant" for p in keys.get(r["id"], [r["hit"]])]
        for rid, a in rectangles:
            assert 0 <= a[0] < a[2] <= W and 0 <= a[1] < a[3] <= H, (name, rid, a)
        for (a, ar), (b, br) in combinations(rectangles, 2):
            if a != b and min(ar[2],br[2]) > max(ar[0],br[0])+1e-7 and min(ar[3],br[3]) > max(ar[1],br[1])+1e-7:
                result.append((name, a, b))
    assert not result, result
    kinds = Counter(r["kind"] for r in rows.values())
    assert len({r["element"] for r in rows.values()}) == len(rows)
    print(f"{len(rows)} elements; {sum(not r['param'] for r in rows.values())} non-parameter placements; 0 fixed-hit overlaps; {dict(sorted(kinds.items()))}.")
    for surface in sorted(boards):
        print(f"{surface}: {len(boards[surface])}")
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("plugin_kit_source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    rows, excluded = source_inventory(args.snapshot)
    boards, layout = place(rows)
    audit_geometry(rows, boards)
    write_manifest(out / "controls.toml", rows, excluded)
    write_layout(out / "layout.toml", rows, layout)
    for surface in ("global","keys","lfo","macro","exp","arp","fx","presets"):
        name = "01-desk" if surface == "global" else f"10-{surface}"
        drawing = Drawing(name, H)
        upper_face(drawing, boards, standalone=surface == "fx")
        if surface == "presets":
            drawing.rect([36,1090,3072,1799], "#282419", "#716444", 5)
            show(drawing, boards["presets"])
            drawing.label("PRESET", 383, 1246, 28, SUB)
            drawing.label("TAGS", 1273, 1246, 28, SUB)
            for i in range(6):
                y = 1288 + i*78
                drawing.rect([71,y,2249,y+65], "#333022", "#625640", 5)
                drawing.line(f"M155 {y+6}v53 M1112 {y+6}v53", "#5f563e", 2)
        else:
            bay(drawing, boards, "global" if surface == "macro" else surface,
                key="macro" if surface == "macro" else "wheels")
        drawing.save(out)
    for standalone in (False, True):
        drawing = Drawing("02-compact-standalone" if standalone else "02-compact-host", COMPACT)
        upper_face(drawing, boards, compact=True, standalone=standalone)
        drawing.save(out)
    drawing = Drawing("03-standalone", H)
    upper_face(drawing, boards, standalone=True)
    bay(drawing, boards, "global")
    drawing.save(out)
    drawing = Drawing("04-transfer-plate", COMPACT)
    upper_face(drawing, boards, compact=True, fixtures=False)
    drawing.save(out)
    for picker in (False, True):
        drawing = Drawing("05-audio-midi-picker" if picker else "05-audio-midi", H)
        audio_midi(drawing, boards, picker)
        drawing.save(out)
    for surface in STUDY_TITLES:
        drawing = Drawing(f"20-{surface.replace('_', '-')}", 1480)
        study(drawing, boards, surface)
        drawing.save(out)
    font = dot_font(args.plugin_kit_source)
    drawing = Drawing("06-live-modulation", H)
    assigned_modulation(drawing, boards, rows, font)
    drawing.save(out)
    drawing = Drawing("06-part-study", H)
    parts(drawing, rows, font)
    drawing.save(out)
    drawing = Drawing("07-phones-dormant", 795)
    dormant(drawing, rows["phones"])
    drawing.save(out)


if __name__ == "__main__":
    main()
