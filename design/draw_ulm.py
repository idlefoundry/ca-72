"""Generate the Ulm Bench planning manifest and SVG sheets from the shared CA-72 snapshot.

Run with Python 3.11+ and Pillow. Font files default to Omarchy's Liberation Sans.
"""

from collections import Counter
from copy import deepcopy
from html import escape
from itertools import combinations
import json
from pathlib import Path
import sys
import tomllib

from PIL import ImageFont

HERE = Path(__file__).resolve().parent
SNAPSHOT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
WIDTH = 3108
RAIL_BOTTOM = 1041
HEIGHT = 1775
SCALE = 1380 / WIDTH
FACE = "#F1EDE2"
GREY = "#C9C3B7"
CAP = "#53514A"
IVORY = "#F7F3E8"
INK = "#242420"
SECONDARY = "#45423C"
OCHRE = "#98601A"
WELL = "#2B2924"
RULE = "#948E82"
AMBER = "#FFBF68"
FONT_DIR = Path("/usr/share/fonts/liberation")

# Centres are in official editor coordinates, including the former top strip.
# The third field is the short printed caption. Source names remain in the manifest.
UPPER = {
    "osc1_range": (235, 252, "Range"),
    "osc1_waveform": (641, 252, "Waveform"),
    "osc2_range": (235, 408, ""),
    "osc2_frequency": (438, 408, ""),
    "osc2_waveform": (641, 408, ""),
    "osc3_range": (235, 564, ""),
    "osc3_frequency": (438, 564, ""),
    "osc3_waveform": (641, 564, ""),
    "osc1_volume": (888, 246, "Osc 1"),
    "osc1_on": (888, 352, "On"),
    "osc2_volume": (1104, 246, "Osc 2"),
    "osc2_on": (1104, 352, "On"),
    "osc3_volume": (1320, 246, "Osc 3"),
    "osc3_on": (1320, 352, "On"),
    "noise_volume": (888, 468, "Noise"),
    "noise_on": (888, 569, "On"),
    "noise_type": (991, 615, "White / Pink"),
    "ext_volume": (1104, 468, "Ext In"),
    "ext_on": (1104, 569, "On"),
    "feedback": (1320, 468, "Feedback"),
    "overload": (1320, 577, "Overload"),
    "cutoff": (1550, 246, "Cutoff"),
    "emphasis": (1764, 246, "Emphasis"),
    "contour_amount": (1978, 246, "Contour"),
    "filter_mode": (1550, 449, "Filter mode"),
    "filter_poles": (1764, 449, "Poles"),
    "filter_mod": (1978, 449, "Filter mod"),
    "keyboard_control_1": (1671, 593, "Key track 1"),
    "keyboard_control_2": (1885, 593, "Key track 2"),
    "volume": (2736, 246, "Volume"),
    "main_output": (2954, 246, "Main out"),
    "phones": (2954, 451, "Phones"),
    "osc1_shape_mod": (145, 778, "Osc 1 shape"),
    "osc2_shape_mod": (331, 778, "Osc 2 shape"),
    "osc3_shape_mod": (517, 778, "Osc 3 shape"),
    "osc_mod": (145, 870, "Osc mod"),
    "osc2_timed": (331, 870, "Osc 2 timed"),
    "osc3_timed": (517, 870, "Osc 3 timed"),
    "osc3_control": (690, 817, "Osc 3 ctrl"),
    "mod_mix": (867, 810, "Mod mix"),
    "tune": (1027, 810, "Tune"),
    "glide": (1187, 810, "Glide"),
    "a440": (1347, 810, "A-440"),
    "filter_attack": (1550, 810, "Attack"),
    "filter_decay": (1764, 810, "Decay"),
    "filter_sustain": (1978, 810, "Sustain"),
    "loudness_attack": (2196, 810, "Attack"),
    "loudness_decay": (2350, 810, "Decay"),
    "loudness_sustain": (2504, 810, "Sustain"),
    "quality": (2680, 816, "Quality"),
    "quality_indicator": (2820, 816, "Mode"),
    "power": (2960, 816, "Power"),
    "power_lamp": (3034, 817, ""),
}

# The snapshot records standalone positions for shared rail ids. Plugin centres
# below come from strip::KEYS and strip::NAME at the base commit.
PLUGIN_RAIL_X = {
    "rail.name": 1103, "rail.prev": 2008, "rail.next": 2108, "rail.save": 2252,
    "rail.panel": 2394, "rail.global": 2503, "rail.keys": 2612,
    "rail.lfo": 2712, "rail.arp": 2812,
}
TRANSPORT = dict(zip(("tempo", "typing", "midi", "panic"), (2380, 2570, 2700, 2840)))
UPPER_HITS = {
    "osc1_on": (116, 58), "osc2_on": (116, 58), "osc3_on": (116, 58),
    "noise_on": (116, 58), "ext_on": (116, 58),
    "osc3_control": (63, 119), "noise_type": (52, 122),
    "filter_mod": (116, 58), "osc_mod": (116, 58),
    "keyboard_control_1": (116, 56), "keyboard_control_2": (116, 56),
    "main_output": (118, 56), "a440": (120, 58),
}
RUNTIME_TEMPLATES = {
    "settings", "settings_submenu", "midi_list", "notices", "standalone_settings",
    "preset_list", "preset_edit", "fx_browser", "modulation_overlay",
    "parameter_menu", "lfo_menu",
}


def move(control, x, y, *, width=None, height=None):
    """Translate the source hit, enforcing a minimum size where live source differs."""
    ox, oy = control["pos"]
    x0, y0, x1, y1 = control["hit"]
    hit = [x + x0 - ox, y + y0 - oy, x + x1 - ox, y + y1 - oy]
    if width is not None:
        hit[0], hit[2] = x - width / 2, x + width / 2
    if height is not None:
        hit[1], hit[3] = y - height / 2, y + height / 2
    control["pos"], control["hit"] = [x, y], hit


def model(snapshot):
    controls = deepcopy(snapshot["controls"])
    for c in controls:
        key, surface = c["id"], c["surface"]
        if surface == "upper":
            x, y, c["caption"] = UPPER[key]
            move(c, x, y)
            if key in UPPER_HITS:
                w, h = UPPER_HITS[key]
                x0, y0, x1, y1 = c["hit"]
                move(c, x, y, width=max(w, x1-x0), height=max(h, y1-y0))
            if key == "quality":
                c["hit"] = [x-58, y-64, x+28, y+64]
            if c["kind"] == "button" and (key.endswith("_timed") or key.endswith("_shape_mod")):
                c["hit"] = [x-36, y-18, x+69, y+18]
        elif surface == "standalone":
            x = TRANSPORT[key.split(".")[1]]
            move(c, x, 57, width=261 if key == "standalone.tempo" else 94,
                 height=82 if key == "standalone.tempo" else 74)
        elif surface == "rail":
            x, y = c["pos"]
            x0, _, x1, _ = c["hit"]
            move(c, x, y, width=x1-x0 if key == "rail.name" else x1-x0+8, height=74)
            if key != "rail.fx":
                plugin = deepcopy(c)
                move(plugin, PLUGIN_RAIL_X.get(key, x), y,
                     width=1682 if key == "rail.name" else None)
                c["plugin_pos"], c["plugin_hit"] = plugin["pos"], plugin["hit"]
        elif key == "note_priority":
            x, y = c["pos"][0], 1118
            c["pos"] = [x, y]
            c["hit"] = [x-60, y-44, x+64, y+48]
        elif key == "velocity_jack":
            move(c, c["pos"][0], 1418)
        elif key == "retrigger":
            move(c, c["pos"][0], 1202, width=110)
        elif key in {"glide_on", "decay_on"}:
            move(c, c["pos"][0], c["pos"][1]+14)
        elif key in {"pitch_wheel", "mod_wheel"}:
            move(c, 104 if key == "pitch_wheel" else 246, 1598, width=126, height=276.5)
        elif surface == "macro" and key.endswith(".jack"):
            move(c, c["pos"][0], c["pos"][1]+12)
        elif surface == "fx_pins" and (key.endswith(".menu") or key.endswith(".value")):
            move(c, c["pos"][0], c["pos"][1]-18)
        elif key == "resize_grip":
            c["compact_pos"] = [WIDTH-22, RAIL_BOTTOM-22]
            c["compact_hit"] = [WIDTH-44, RAIL_BOTTOM-44, WIDTH, RAIL_BOTTOM]
        if surface in RUNTIME_TEMPLATES:
            c["anchor"] = "runtime template; sample bounds only"
        elif surface == "keys" and key.startswith("key."):
            c["anchor"] = "keyboard::rect / white_shape; rear notches and black-key priority"
        elif surface == "presets":
            c["anchor"] = "drawer origin follows reveal; stored at fully open"
        elif surface in {"fx", "fx_pins", "arp"}:
            c["anchor"] = "lower drawer origin follows reveal; stored at fully open"
    return controls


def manifest(snapshot, controls):
    header = [
        "# Ulm Bench draft. Origin is the top left of the official expanded editor.",
        "# pos = centre; hit = [left, top, right, bottom] in panel units.",
        "# Rail pos/hit use standalone coordinates; plugin and compact overrides are explicit.",
        "# Runtime-template rectangles are sample bounds. Source layout resolves live instances.",
        "display_name = \"Ulm Bench\"",
        "base_commit = \"a561a27e135c699823a4360534b3fca5af26348a\"",
        "width = 3108",
        "height = 1775",
        "compact_height = 1041",
        "default_editor_width = 1380",
        'status = "snapshot draft"',
        "",
        "[excluded]",
    ]
    header.extend(f"{key} = {json.dumps(reason)}" for key, reason in snapshot["excluded"].items())
    for c in controls:
        header.extend(("", "[[controls]]"))
        for key, value in c.items():
            if isinstance(value, list) and value and isinstance(value[0], (int, float)):
                value = [round(n, 6) for n in value]
            header.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
    return "\n".join(header) + "\n"


class Drawing:
    def __init__(self):
        self.parts = []
        self.metrics = []

    def add(self, markup):
        self.parts.append(markup)

    def rect(self, x, y, w, h, fill, stroke="none", radius=0):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
                 f'rx="{radius:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def box(self, bounds, fill, stroke="none", radius=0):
        x, y, r, b = bounds
        self.rect(x, y, r-x, b-y, fill, stroke, radius)

    def line(self, x1, y1, x2, y2, colour=RULE, width=2, dash=""):
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="M{x1:g} {y1:g} L{x2:g} {y2:g}" fill="none" stroke="{colour}" '
                 f'stroke-width="{width:g}"{dashes}/>')

    def circle(self, x, y, r, colour, stroke="none"):
        self.add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{colour}" '
                 f'stroke="{stroke}" stroke-width="3"/>')

    def label(self, x, y, words, size=27, colour=INK, *, left=False, bold=False, fit=None):
        if not words:
            return
        font = fonts[size, bold]
        _, top, _, bottom = font.getbbox(words, anchor="ls")
        width = font.getlength(words) / 4
        if fit is not None and width + 8 > fit:
            raise ValueError(f"{words!r} needs {width + 8:.1f} units; only {fit:.1f} available")
        if fit is not None:
            self.metrics.append((words, size*SCALE, (bottom-top)/4*SCALE,
                                 width*SCALE, (fit-width)*SCALE))
        baseline = y - (top+bottom)/8
        anchor = "start" if left else "middle"
        self.add(f'<text x="{x:g}" y="{baseline:g}" text-anchor="{anchor}" '
                 f'font-size="{size}" font-weight="{700 if bold else 400}" fill="{colour}">'
                 f'{escape(words)}</text>')

    def arrow(self, x, y, colour=OCHRE):
        self.add(f'<path d="M{x-18:g} {y-10:g} L{x:g} {y:g} L{x-18:g} {y+10:g}" '
                 f'fill="none" stroke="{colour}" stroke-width="5"/>')

    def title(self, y, words, note=""):
        self.label(40, y, words, 36, left=True, bold=True)
        self.label(40, y+42, note, 28, SECONDARY, left=True)

    def start(self, offset):
        self.add(f'<g transform="translate(0 {offset})">')

    def end(self):
        self.add("</g>")

    def save(self, name, height):
        w, h = round(WIDTH*SCALE), round(height*SCALE)
        header = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                  f'viewBox="0 0 {WIDTH} {height}" font-family="Liberation Sans, Arial, sans-serif">'
                  f'<title>Ulm Bench · {name}</title><desc>CA-72 flat proof at 1380 logical pixels wide.</desc>'
                  f'<rect width="{WIDTH}" height="{height}" fill="#E1DDD3"/>')
        (HERE / name).write_text("\n".join([header, *self.parts, "</svg>\n"]))


fonts = {
    (size, bold): ImageFont.truetype(str(FONT_DIR / f"LiberationSans-{'Bold' if bold else 'Regular'}.ttf"), size*4)
    for size in range(16, 65) for bold in (False, True)
}


def button(sheet, bounds, words, *, active=False, size=24):
    x0, y0, x1, y1 = bounds
    sheet.box(bounds, CAP if active else FACE, CAP, 6)
    sheet.label((x0+x1)/2, (y0+y1)/2, words, size, IVORY if active else INK,
                bold=active, fit=x1-x0)


def display(sheet, bounds, words, *, size=26):
    x0, y0, x1, y1 = bounds
    sheet.box(bounds, WELL, radius=4)
    sheet.label((x0+x1)/2, (y0+y1)/2, words, size, AMBER, fit=x1-x0)


def physical(sheet, c, words, *, active=False, sample="", fit=150):
    key, kind = c["id"], c["kind"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    if kind in {"knob", "selector"}:
        radius = min(55 if r-l > 140 else 47, (r-l)/2 - 2)
        sheet.circle(x, y, radius, CAP)
        sheet.line(x+radius*0.27, y-radius*0.49, x+radius*0.5, y-radius*0.86,
                   OCHRE if key == "volume" else IVORY, 5)
        if key == "volume":
            sheet.circle(x, y, radius+7, "none", OCHRE)
        sheet.label(x, y-radius-22, words, fit=fit)
        if sample:
            sheet.label(x, y+radius+21, sample, 24, SECONDARY, fit=fit)
    elif kind == "wheel":
        sheet.rect(x-45, y-113, 90, 226, WELL, radius=10)
        sheet.rect(x-33, y-67, 66, 134, CAP, radius=8)
        for dy in range(-44, 45, 22):
            sheet.line(x-23, y+dy, x+23, y+dy, RULE, 4)
        sheet.label(x, y-132, words, 24, fit=140)
    elif key == "quality_indicator":
        display(sheet, (l+5, t+5, r-5, b-5), "HI", size=30)
        sheet.label(x, b+20, "Quality window", 24, SECONDARY, fit=200)
    elif kind == "lamp":
        sheet.circle(x, y, min((r-l)/2-2, 19), WELL)
        sheet.circle(x, y, min((r-l)/2-3, 11), AMBER if active else RULE)
        if words:
            sheet.label(x, y+37, words, 26, SECONDARY, fit=fit)
    elif kind == "jack":
        radius = min((r-l)/2-2, 25)
        sheet.circle(x, y, radius, CAP)
        sheet.circle(x, y, radius*0.55, WELL)
        sheet.label(x, y+radius+23, words, 24, SECONDARY, fit=fit)
    elif kind == "display" or kind == "field":
        display(sheet, (l, t, r, b), sample or words, size=24)
    elif kind == "toggle" and key in {"quality", "note_priority"}:
        sheet.rect(x-21, y-18, 42, 36, WELL, radius=10)
        sheet.circle(x, y-7, 10, IVORY)
        if key == "quality":
            for dx, dy, s in [(-22, -49, "ULTRA"), (-56, 0, "HI"), (-24, 48, "LO")]:
                sheet.label(x+dx, y+dy, s, 24, fit=88)
        else:
            sheet.label(x, y-33, "Last", 24, fit=116)
            sheet.label(x-38, y+34, "Low", 24, fit=57)
            sheet.label(x+38, y+34, "High", 24, fit=62)
        sheet.label(x, t-21, words, 26, fit=fit)
    elif key.startswith("osc") and (key.endswith("_shape_mod") or key.endswith("_timed")):
        button(sheet, (x-33, t+1, x+33, b-1), "Off", size=24)
        sheet.label(x, t-22, words, 26, fit=fit)
    elif kind == "switch" and b-t > r-l:
        sheet.rect(x-17, y-26, 34, 52, CAP, radius=4)
        sheet.line(x-9, y-16, x+9, y-16, IVORY, 4)
        sheet.label(x, y+41 if key=="noise_type" else t-20, words, 25, fit=fit)
    elif kind == "switch" and key in {"main_output", "osc3_control", "filter_mod",
                                      "keyboard_control_1", "keyboard_control_2"}:
        button(sheet, (l+6, t+7, r-6, b-7), "ON" if active else "OFF", active=active)
        sheet.label(x, t-22, words, 26, fit=fit)
    else:
        button(sheet, (l+3, t+3, r-3, b-3), words, active=active, size=23)


def rail(sheet, controls, app, active, glow=()):
    sheet.rect(14, 925, WIDTH-28, RAIL_BOTTOM-925, GREY)
    sheet.line(14, 925, WIDTH-14, 925)
    labels = {"macro":"Macro", "star":"★", "prev":"‹", "next":"›", "save":"Save",
              "panel":"Panel", "global":"Global", "keys":"Keys", "lfo":"LFO", "arp":"Arp",
              "exp":"Exp", "fx":"FX", "settings":"⚙"}
    for c in controls:
        key = c["id"].split(".")[1]
        if key == "fx" and not app:
            continue
        l, t, r, b = c["hit" if app else "plugin_hit"]
        if key == "name":
            display(sheet, (l, t+8, r, b-8), "INIT PATCH   •   FACTORY", size=30)
        else:
            button(sheet, (l+4, t+6, r-4, b-6), labels[key], active=key in active, size=23)
            if key in glow:
                sheet.circle(r-12, t+14, 3.5, SECONDARY)


def grip(sheet, c, compact):
    l, t, r, b = c["compact_hit" if compact else "hit"]
    for d in (12, 20, 28):
        sheet.line(r-d-4, b-5, r-5, b-d-4, CAP, 3)


def face(sheet, groups, *, app=False):
    sheet.rect(0, 0, WIDTH, 925, CAP)
    sheet.rect(14, 0, WIDTH-28, 925, FACE)
    sheet.rect(14, 669, WIDTH-28, 256, GREY)
    sheet.label(50, 58, "Ulm Bench", 60, left=True, bold=True, fit=500)
    sheet.label(425, 58, "CA-72", 29, SECONDARY, left=True, fit=110)
    if app:
        for c in groups["standalone"]:
            key = c["id"].split(".")[1]
            physical(sheet, c, {"typing":"⌨", "midi":"MIDI", "panic":"Panic", "tempo":"120 BPM"}[key],
                     active=key == "typing")
    sheet.line(51, 155, 3058, 155, OCHRE, 6)
    for x, words in [(53,"Sources"), (805,"Mixer"), (1467,"Filter"), (2129,"Amp"), (2629,"Output")]:
        sheet.label(x, 120, words, 34, left=True, bold=True)
    for x in (775, 1440, 2100, 2600):
        sheet.line(x, 176, x, 906)
        sheet.arrow(x, 155)
    sheet.arrow(3058, 155)
    sheet.line(14, 669, WIDTH-14, 669)
    for x, y in [(95,252), (95,408), (95,564)]:
        sheet.label(x, y, f"Osc {(y-252)//156+1}", 30, bold=True, fit=110)
    sheet.label(438, 183, "Pitch", 27, fit=170)
    sheet.line(54, 329, 151, 329)
    sheet.line(54, 485, 151, 485)
    for x, words in [(51,"Oscillator modulation"), (805,"Performance"), (1467,"Filter contour"),
                     (2129,"Loudness contour"), (2629,"System")]:
        sheet.label(x, 700, words, 30, left=True, bold=True)
    for x in (1550, 2196):
        sheet.line(x-80, 661, x-80, 628, SECONDARY, 2, "6 6")
    # The amplifier's controls are its contour directly below.
    for a, b in [((2190,483),(2250,483)), ((2250,483),(2290,391)),
                 ((2290,391),(2376,437)), ((2376,437),(2482,437)),
                 ((2482,437),(2537,483))]:
        sheet.line(*a, *b, SECONDARY, 4)
    sheet.label(2360, 532, "Loudness envelope", 31, SECONDARY, fit=365)
    sheet.line(2360, 556, 2360, 664, SECONDARY, 3, "7 9")
    sheet.label(2808, 350, "FX → Device" if app else "→ Host", 30, SECONDARY, fit=240)
    sheet.line(1410, 628, 2720, 628, RULE, 2, "9 8")
    sheet.line(2720, 628, 2720, 377, RULE, 2, "9 8")
    sheet.add(f'<path d="M1429 618 L1410 628 L1429 638" fill="none" stroke="{RULE}" stroke-width="4"/>')
    sheet.label(2380, 605, "Feedback return to external mix", 26, SECONDARY, fit=430)
    values = {**{f"osc{i}_range": "8′" for i in (1, 2, 3)},
              **{f"osc{i}_waveform": "Saw" for i in (1, 2, 3)},
              "filter_mode":"LP", "filter_poles":"4"}
    for c in groups["upper"]:
        key = c["id"]
        physical(sheet, c, c["caption"], active=key in {
            "osc1_on", "osc2_on", "main_output", "power_lamp", "keyboard_control_1"},
            sample=values.get(key, ""), fit=170)
    sheet.label(2180, 58, "Tempo" if app else "", 26, SECONDARY, fit=90)


def lower(sheet, groups, surface, *, left="wheels"):
    sheet.rect(0, RAIL_BOTTOM, WIDTH, HEIGHT-RAIL_BOTTOM, CAP)
    sheet.rect(14, RAIL_BOTTOM, WIDTH-28, HEIGHT-RAIL_BOTTOM, GREY)
    sheet.line(370, RAIL_BOTTOM, 370, HEIGHT)
    if surface == "keys":
        white_keys = sorted((c for c in groups["keys"] if c["kind"] == "white_key"),
                            key=lambda c: c["pos"][0])
        blacks = [c for c in groups["keys"] if c["kind"] == "black_key"]
        for c in white_keys:
            l, t, r, b = c["hit"]
            notch = 1526.96
            stem_l = next((sharp["hit"][2]+3 for sharp in blacks if sharp["hit"][0]<l<sharp["hit"][2]), l)
            stem_r = next((sharp["hit"][0]-3 for sharp in blacks if sharp["hit"][0]<r<sharp["hit"][2]), r)
            sheet.add(f'<path d="M{stem_l:g} {t:g} H{stem_r:g} V{notch:g} H{r:g} V{b:g} H{l:g} '
                      f'V{notch:g} H{stem_l:g} Z" fill="{GREY if c["label"]=="C3" else IVORY}"/>')
        for c in blacks:
            sheet.box(c["hit"], CAP, radius=3)
        for c in groups["keys"]:
            key = c["id"]
            if key == "keyboard_range":
                physical(sheet, c, "", sample="F2 – C6")
            elif key in {"octave_up", "octave_down"}:
                physical(sheet, c, "+" if key.endswith("up") else "−")
        sheet.label(796, 1074, "Octave", 30, bold=True, fit=220)
        for c in white_keys:
            if c["label"][0] == "C":
                sheet.label(c["pos"][0], 1684, c["label"], 27, fit=92)
    for c in groups[left]:
        key = c["id"]
        if left == "macro":
            name = f"Macro {key[5]}"
            physical(sheet, c, "", sample=name if key.endswith(".name") else "")
        else:
            words = {"note_priority":"Note priority", "retrigger":"Retrig", "mod_wheel":"Mod",
                     "pitch_wheel":"Pitch"}.get(key, c["label"].title())
            if key == "velocity_jack":
                sheet.label(228, 1409, "Velocity", 24, SECONDARY, fit=145)
            physical(sheet, c, "" if key.startswith("velocity") else words, active=key.endswith(".5"))
    if surface == "keys":
        grip(sheet, groups["window"][0], False)
        return
    if surface == "lfo":
        for x in (1047.5, 1725, 2402.5):
            sheet.line(x, 1055, x, 1757)
    if surface in {"arp", "fx"}:
        # ARP and FX reveal over the current page. Show a Global page underneath,
        # masking the part owned by the drawer in this open state.
        lower_content_y = 1041 + (265 if surface == "arp" else 370)
        sheet.rect(371, 1041, 2709, lower_content_y-1041, "#D6D0C4")
        sheet.line(371, lower_content_y, 3080, lower_content_y, SECONDARY, 2)
        for c in groups["global"]:
            x, y = c["pos"]
            l, t, r, b = c["hit"]
            if t-40 < lower_content_y or c["id"] == "global.voice_field":
                continue
            words = {"global.level":"−6.0", "global.entropy":"0.10"}.get(c["id"], c["label"].title())
            physical(sheet, c, words, fit=200)
    for c in groups[surface]:
        key, words = c["id"], c["label"]
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        if surface == "global":
            words = {"double":"Detune", "global.auto":"0.0", "global.voices":"8",
                     "global.level":"−6.0", "global.drive":"0.0", "global.width":"0.40",
                     "global.inner":"0.20", "global.detune":"0.00", "global.entropy":"0.10"}.get(key, words.title())
            if key == "global.voice_field":
                sheet.box(c["hit"], WELL, radius=4)
                sheet.line(l+40, y, r-40, y, RULE)
                for n, dx in enumerate([-420, -360, -160, -58, 54, 188, 369, 440]):
                    sheet.circle(x+dx, y+(-1)**n*23, 7, AMBER)
                sheet.label(x, b+26, "Voice field", 27, SECONDARY, fit=245)
                continue
            if key in {"global.voice_mode.mono", "global.stereo_mode.scatter",
                       "global.placement.even", "global.auto_gain.on"}:
                sheet.label(l, t-29, {"global.voice_mode.mono":"Voice mode",
                            "global.stereo_mode.scatter":"Stereo", "global.placement.even":"Placement",
                            "global.auto_gain.on":"Auto gain"}[key], 30, left=True, bold=True, fit=225)
        elif surface == "lfo":
            words = words[6:].split(" (")[0].title() if words.startswith("LFO ") else words.title()
            if key.endswith(".scope"):
                sheet.box(c["hit"], WELL, radius=5)
                sheet.label(l+22, t+27, key[:4].upper().replace("LFO", "LFO "), 27, AMBER, left=True)
                sheet.add(f'<path d="M{l+25:g} {y+13:g} q45 -78 94 0 t94 0 t94 0 t94 0" '
                          f'fill="none" stroke="{AMBER}" stroke-width="4"/>')
                continue
            if key.endswith(".modulates"):
                words = "Modulates"
            if key.endswith("_polarity"):
                words = "Bi"
            if key.endswith("_mode"):
                words = "Free"
            if key.endswith("_level"):
                words = ""
        elif surface == "exp":
            words = words.title().replace("Modulation", "Mod")
            if key.startswith("exp."):
                words = {"exp.last":"Channel 2", "exp.response":"Velocity response",
                         "exp.input":"MPE input", "exp.modulates":"Modulates"}[key]
            elif key.endswith(".readout"):
                words = "0.00"
        elif surface == "arp":
            words = {"arp_rate.readout":"1/8", "arp_octaves.readout":"2",
                     "arp_gate.readout":"50%", "arp_swing.readout":"0%"}.get(key, words.title())
        elif surface == "fx":
            words = {"fx.slot1.name":"Tape delay", "fx.slot2.name":"Room",
                     "fx.slot3.name":"Equalizer", "fx.slot4.name":"Compressor"}.get(
                key, "Empty slot" if key.endswith(".name") else words.title())
        if key == "exp.response":
            sheet.box(c["hit"], WELL, radius=4)
            sheet.label(x, t+27, words, 24, AMBER, fit=r-l)
            sheet.add(f'<path d="M{l+32:g} {b-26:g} Q{x:g} {b-42:g} {r-32:g} {t+50:g}" '
                      f'fill="none" stroke="{AMBER}" stroke-width="4"/>')
            continue
        physical(sheet, c, words, active=key in {"global.voice_mode.poly",
                 "global.stereo_mode.scatter", "global.placement.even", "arp.up", "arp.on", "lfo1_on", "fx.slot1.on"},
                 fit=210)
    if surface == "fx":
        for c in groups["fx_pins"]:
            key = c["id"]
            physical(sheet, c, "·" if key.endswith(".menu") else "0.0" if key.endswith(".value")
                     else c["label"].title(), fit=127)
    grip(sheet, groups["window"][0], False)


def face_sheet(groups):
    s = Drawing()
    s.title(43, "Plugin · expanded",
            "Ochre carries audio left to right. The warm-grey zone groups modulation and performance.")
    s.start(120)
    face(s, groups)
    rail(s, groups["rail"], False, {"global"})
    lower(s, groups, "global")
    s.end()
    s.title(1960, "Standalone · compact",
            "The rail stays operational. The small FX and Exp dots indicate activity while their pages are closed.")
    s.start(2037)
    face(s, groups, app=True)
    rail(s, groups["rail"], True, set(), {"exp", "fx"})
    grip(s, groups["window"][0], True)
    s.end()
    s.title(3133, "Plugin · compact rail",
            "The plugin rail carries the wider preset display and the compact resize grip.")
    s.start(3210-925)
    rail(s, groups["rail"], False, set(), {"arp"})
    grip(s, groups["window"][0], True)
    s.end()
    s.save("proof-face.svg", 3365)
    return s.metrics


def pages_sheet(groups):
    s = Drawing()
    pages = [
        ("keys", "wheels", "Keys", "44 keys, source-derived offsets, octave buttons and range. C3 shows a pressed sample."),
        ("lfo", "macro", "LFO and Macro", "The six macros replace the wheel strip. Sources, scopes and assignments remain accessible."),
        ("exp", "wheels", "Expression", "Per-note pressure and timbre above velocity response."),
        ("arp", "wheels", "Arpeggiator", "The drawer opens beneath its lit Arp key."),
        ("fx", "wheels", "Standalone FX", "Four slots follow the synth output, with a separate pin reveal and effect browser."),
    ]
    for i, (page, left, name, note) in enumerate(pages):
        y = i*960
        s.title(y+44, name, note)
        s.start(y+116-925)
        rail(s, groups["rail"], page=="fx", {page, *({"macro"} if left=="macro" else set())})
        lower(s, groups, page, left=left)
        s.end()
    s.save("proof-pages.svg", 4800)
    return s.metrics


def overlay_sheet(groups):
    s = Drawing()
    s.title(44, "Preset drawer", "The open drawer owns the lower content area, with search, tags, navigation and edit actions.")
    s.start(116-925)
    rail(s, groups["rail"], False, {"global"})
    s.rect(14, RAIL_BOTTOM, WIDTH-28, HEIGHT-RAIL_BOTTOM, GREY)
    for c in groups["presets"]:
        key = c["id"].split(".")[1]
        words = {"midi_learn":"MIDI learn", "save_as":"Save as", "favourites":"Favourites"}.get(key, key.title())
        if key=="search":
            display(s, c["hit"], "Find a preset", size=26)
        else:
            button(s, c["hit"], words, active=key=="all", size=23)
    for i, (name, tags) in enumerate([("Init Patch", "Factory"), ("Soft pulse", "Bass"),
                                      ("Hollow reed", "Lead"), ("Slow opening", "Pad")]):
        y = 1200+94*i
        s.rect(69, y, 2175, 76, FACE if i!=1 else IVORY, RULE, 3)
        s.label(114, y+38, "★" if i==1 else "☆", 31, fit=80)
        s.label(187, y+38, name, 30, left=True, fit=1100)
        s.label(1560, y+38, tags, 26, SECONDARY, left=True, fit=400)
    s.label(2470, 1390, "Rename preset", 32, bold=True, fit=285)
    display(s, (2320,1430,3045,1505), "Soft pulse", size=29)
    button(s, (2320,1533,2485,1593), "Confirm", active=True, size=25)
    button(s, (2503,1533,2668,1593), "Cancel", size=25)
    s.end()

    s.title(1010, "Routing, value entry and Settings",
            "Routing follows the active source and target. Menus and readouts keep dark text or amber on glass.")
    s.rect(14, 1080, WIDTH-28, 661, GREY)
    s.rect(50, 1120, 1700, 560, FACE, RULE, 4)
    s.label(200, 1180, "Macro 1", 29, bold=True, fit=200)
    s.label(842, 1180, "Cutoff", 29, bold=True, fit=180)
    s.circle(200, 1290, 30, WELL)
    s.circle(200, 1290, 12, IVORY)
    s.circle(842, 1290, 47, CAP)
    s.circle(842, 1290, 60, "none", SECONDARY)
    s.add(f'<path d="M200 1290 C350 1596 612 1504 782 1290" fill="none" '
          f'stroke="{SECONDARY}" stroke-width="7" stroke-dasharray="12 6"/>')
    s.label(503, 1524, "Assigned", 26, SECONDARY, fit=210)
    s.label(1260, 1180, "Cutoff value", 29, bold=True, fit=275)
    display(s, (1090,1253,1430,1327), "820 Hz", size=31)
    s.label(1260, 1360, "Accept with Enter", 25, SECONDARY, fit=290)
    for i, word in enumerate(("Change depth", "Remove routing", "MIDI Learn")):
        button(s, (1090,1400+i*68,1490,1458+i*68), word, size=26)
    s.rect(1790, 1120, 1260, 560, FACE, RULE, 4)
    s.label(1835, 1178, "Settings", 34, bold=True, left=True, fit=320)
    for i, word in enumerate(("Look  ·  Ulm Bench", "Lettering  ·  Standard", "Window size  ›",
                              "Wheel source  ›", "MPE options  ›", "Audio / MIDI  ›")):
        button(s, (1835,1220+67*i,2335,1278+67*i), word, active=i==2, size=27)
    s.rect(2360, 1352, 458, 272, GREY, CAP, 5)
    for i, word in enumerate(("75%", "100%", "125%", "150%")):
        button(s, (2380,1370+59*i,2798,1422+59*i), word, active=i==1, size=25)

    s.title(1830, "Standalone overlays",
            "Effect selection and Audio/MIDI are representative open states. Lists and status content follow source state.")
    s.rect(14, 1900, WIDTH-28, 660, GREY)
    s.rect(50, 1940, 1380, 555, FACE, RULE, 4)
    s.label(88, 1994, "Choose an effect", 34, bold=True, left=True, fit=400)
    display(s, (88,2040,1372,2107), "Search effect name or maker")
    for i, word in enumerate(("Recent", "Name", "Maker", "Type")):
        button(s, (88+240*i,2130,300+240*i,2190), word, active=i==1, size=26)
    for i, word in enumerate(("Tape delay", "Room", "Saturation")):
        button(s, (88,2219+74*i,1372,2283+74*i), word, active=i==0, size=26)
    s.rect(1500, 1940, 1540, 555, FACE, RULE, 4)
    s.label(1540, 1994, "Audio / MIDI", 34, bold=True, left=True, fit=400)
    for i, (name, value) in enumerate((("Output", "System default"), ("Sample rate", "48 kHz"),
                                       ("Buffer size", "256 samples"), ("MIDI inputs", "Auto"))):
        y = 2080+i*77
        s.label(1540, y, name, 27, left=True, fit=400)
        button(s, (2110,y-30,2970,y+30), value, size=27)
    button(s, (2535,2410,2735,2470), "Apply", active=True, size=26)
    button(s, (2760,2410,2960,2470), "Cancel", size=26)
    s.save("proof-overlays.svg", 2610)
    return s.metrics


def verify(snapshot, controls, groups):
    source = {c["id"]: c for c in snapshot["controls"]}
    seen = Counter(c["id"] for c in controls)
    assert set(source) == set(seen) and all(n==1 for n in seen.values()), "id coverage"
    assert len({c["element"] for c in controls}) == len(controls), "duplicate element names"
    assert {c["id"] for c in groups["upper"]} == set(UPPER), "upper geometry coverage"
    params = [p for c in controls for p in c["param"]]
    assert len(set(params)) == len(params) and set(params).isdisjoint(snapshot["excluded"])
    for c in controls:
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        assert 0 <= l < x < r <= WIDTH and 0 <= t < y < b <= HEIGHT, c["id"]
        assert c["element"] and c["states"], c["id"]
        sl, st, sr, sb = source[c["id"]]["hit"]
        if c["id"] != "quality":  # Replace the snapshot bounding box with the live toggle hit.
            assert r-l+1e-8 >= sr-sl and b-t+1e-8 >= sb-st, c["id"]

    def disjoint(items, field="hit"):
        for a, b in combinations(items, 2):
            l1,t1,r1,b1 = a[field]
            l2,t2,r2,b2 = b[field]
            if max(l1,l2)+1e-8 < min(r1,r2) and max(t1,t2)+1e-8 < min(b1,b2):
                raise ValueError(f"bounds overlap: {a['id']} and {b['id']}")

    for group, items in groups.items():
        if group != "keys":
            disjoint(items)
    for a, b in (("upper", "standalone"), ("global", "wheels"), ("lfo", "macro"), ("fx", "fx_pins")):
        disjoint(groups[a] + groups[b])
    disjoint([c for c in groups["rail"] if "plugin_hit" in c], "plugin_hit")
    assert len([c for c in groups["keys"] if c["id"].startswith("key.")]) == 44
    print(f"Snapshot: {len(controls)} ids, {len(params)} distinct parameter ids, "
          f"{sum(not c['param'] for c in controls)} entries without parameter ids, "
          f"{len(snapshot['excluded'])} exclusions.")
    print("Snapshot mappings: 0 missing, 0 duplicate, 0 unnamed. "
          "Draft bounds: no overlapping rectangles within each non-key surface or tested shared view.")


def main():
    snapshot = tomllib.loads((Path(sys.argv[1]) if len(sys.argv)>1 else SNAPSHOT).read_text())
    controls = model(snapshot)
    groups = {s: [c for c in controls if c["surface"]==s]
              for s in sorted({c["surface"] for c in controls})}
    verify(snapshot, controls, groups)
    metrics = face_sheet(groups) + pages_sheet(groups) + overlay_sheet(groups)
    (HERE / "controls.toml").write_text(manifest(snapshot, controls))
    print(f"At 1380 px: {round(HEIGHT*SCALE)} px expanded, "
          f"{round(RAIL_BOTTOM*SCALE)} px compact, {len(metrics)} legend placements measured.")
    for field, name in [(1, "smallest nominal type"), (2, "smallest glyph box height"),
                        (4, "tightest horizontal clearance")]:
        m = min(metrics, key=lambda m: m[field])
        print(f"{name}: {m[field]:.2f} px ({m[0]}).")
    for word in ("Ulm Bench", "Contour", "Osc 3 timed", "White / Pink", "Quality window",
                 "Global", "F2 – C6", "Feedback return to external mix", "Accept with Enter"):
        m = next((m for m in metrics if m[0]==word), None)
        if m:
            print(f"{word}: {m[1]:.2f} px type, {m[2]:.2f} px glyph height, "
                  f"{m[3]:.2f} px advance, {m[4]:.2f} px horizontal clearance.")


if __name__ == "__main__":
    main()
