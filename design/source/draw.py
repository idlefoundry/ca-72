"""Draw the CA-72 source comparison and Ligne Claire vector proof at review sizes."""

import argparse
import base64
import ctypes
from functools import lru_cache
from math import cos, radians, sin
from pathlib import Path
import re
import subprocess

import cairo

from inventory import (DESIGN, FOLD, HEIGHT, PANEL, PLUGIN, ROOT, WIDTH, around,
                       pack_text, read, static_check, stock_rail, themed,
                       write_comparison, write_manifest, write_profiles)

INK, PAPER, IVORY = "#283743", "#F4E6CF", "#FFF3DA"
OCHRE, CORAL, BLUE, CELADON = "#F1CB86", "#EEA190", "#8FC4D9", "#C8DAD4"
GLASS, AMBER = "#302D2C", "#FFAE62"
ASSETS = PANEL / "assets/worn"
ART = (PANEL / "src/art.rs").read_text()
WORN = (PANEL / "src/strip/worn.rs").read_text()
PRESETS = (PANEL / "src/presets.rs").read_text()
KIT_FILE = "crates/plugin-kit-materials/src/lib.rs"
KIT_REV = re.search(r'plugin-kit\?rev=([a-f0-9]+)', (ROOT / "Cargo.lock").read_text())[1]

SHORT = {
    "cutoff": "CUTOFF", "emphasis": "EMPHASIS", "contour_amount": "CONTOUR",
    "filter_mode": "MODE", "filter_poles": "POLES", "filter_mod": "FILTER MOD",
    "filter_attack": "ATTACK", "filter_decay": "DECAY", "filter_sustain": "SUSTAIN",
    "keyboard_control_1": "KEYBOARD 1", "keyboard_control_2": "KEYBOARD 2",
    "loudness_attack": "ATTACK", "loudness_decay": "DECAY", "loudness_sustain": "SUSTAIN",
    "ext_volume": "EXT INPUT", "ext_on": "ON", "noise_on": "ON", "noise_type": "NOISE",
    "noise_volume": "NOISE", "osc3_control": "OSC 3 CTRL", "osc_mod": "OSC MOD",
    "feedback": "FEEDBACK", "mod_mix": "MOD MIX", "main_output": "MAIN ON",
    "quality": "QUALITY", "quality_indicator": "SHUTTER", "volume": "VOLUME",
    "power_lamp": "PILOT", "velocity_jack": "VELOCITY", "rail.save": "SAVE…", "rail.settings": "SET",
    "keyboard_range": "RANGE", "octave_up": "+", "octave_down": "−",
    "note_priority": "PRIORITY", "wheels.glide_jack": "GLIDE", "wheels.decay_jack": "DECAY",
    **{f"osc{n}_{part}": label for n in range(1, 4) for part, label in (
        ("range", "RANGE"), ("waveform", "WAVE"), ("frequency", "FREQUENCY"),
        ("timed", "TIMED"), ("shape_mod", "MOD"), ("volume", f"OSC {n}"), ("on", "ON"))},
}
CONDITIONAL = {name for name in SHORT if name.startswith("osc") and name.endswith(("_timed", "_shape_mod"))}
PAGES = ("global", "keys", "lfo", "macro", "exp", "arp", "fx")
SEVEN = dict(re.findall(r"\('(.?)', \"([a-g]*)\"\)", WORN.split("const SEGS:")[1].split("];")[0]))


def source_path(name):
    return re.search(rf'const {name}: &str = "([^"]+)";', ART)[1]


def load_dots(kit):
    source = subprocess.check_output(["git", "-C", str(kit), "show", f"{KIT_REV}:{KIT_FILE}"], text=True)
    values = source.split("const ASCII:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9A-Fa-f]{2},?\s*){7})\]", values)
    assert len(rows) == 95
    glyphs = {chr(32 + i): tuple(int(n, 16) for n in re.findall(r"0x[\dA-Fa-f]+", row))
              for i, row in enumerate(rows)}
    for char, row in re.findall(r"\('([gjpqy])', \[([^\]]+)\]\)", source):
        glyphs[char] = tuple(int(n, 16) for n in re.findall(r"0x[\dA-Fa-f]+", row))
    return glyphs


def fmt(number):
    return f"{number:.3f}".rstrip("0").rstrip(".")


@lru_cache(maxsize=768)
def outline(text, size, family="Liberation Sans", bold=True):
    context = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    context.select_font_face(family, cairo.FONT_SLANT_NORMAL,
                             cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    context.set_font_options(cairo.FontOptions(hint_style=cairo.HINT_STYLE_NONE,
                                              hint_metrics=cairo.HINT_METRICS_OFF))
    context.set_font_size(size)
    context.text_path(text)
    bounds = context.path_extents()
    commands = "".join("MLCZ"[command] + " ".join(map(fmt, points))
                       for command, points in context.copy_path())
    return commands, bounds


def dimensions(bounds):
    x, y, right, bottom = bounds
    return right - x, bottom - y


def rect(bounds, fill, stroke="none", line=2.5, radius=0):
    x, y, _, _ = bounds
    w, h = dimensions(bounds)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{line}"/>')


def circle(x, y, radius, fill, stroke="none", line=2.5):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{line}"/>'


def path(d, fill="none", stroke=INK, width=2.5, extra=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')


@lru_cache(maxsize=24)
def embedded(name):
    return base64.b64encode((ASSETS / (name + ".png")).read_bytes()).decode("ascii")


def asset(name, x, y, w, h, opacity=1):
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" opacity="{opacity}" '
            f'href="data:image/png;base64,{embedded(name)}"/>')


class Drawing:
    def __init__(self, dots):
        self.dots = dots
        self.parts = []
        self.captions = []
        self.covered = set()

    def add(self, *parts):
        self.parts.extend(parts)

    def label(self, text, x, y, size=26, fill=INK, limit=None, anchor="center", family="Liberation Sans"):
        commands, (left, top, right, bottom) = outline(text, size, family)
        width, height = right - left, bottom - top
        if not width or not height:
            return
        k = min(1, limit / width) if limit else 1
        assert k >= 0.55, (text, limit, width)
        x0 = x - (left if anchor == "left" else (left + right) / 2) * k
        y0 = y - (top + bottom) / 2
        self.add(path(commands, fill, "none", extra=f'transform="translate({x0} {y0}) scale({k} 1)"'))
        cap = outline("H", size, family)[1]
        self.captions.append((text, (x0 + left * k, y0 + top, x0 + right * k, y0 + bottom),
                              (cap[3] - cap[1]) / 2))

    def bitmap(self, text, x, y, pitch=5, anchor="center", fill=AMBER):
        text = text.replace("–", "-").replace("♯", "#")
        x0 = x - (6 * len(text) - 2) * pitch / 2 if anchor == "center" else x
        for i, char in enumerate(text):
            self.bitmap_sign(self.dots.get(char, self.dots["?"]), x0 + i * 6 * pitch, y, pitch, fill)
        # Two or more spaces in a dot-matrix row separate neighbouring fields.
        r = pitch * .32
        for group in re.finditer(r"\S+(?: \S+)*", text):
            ink = [
                (x0 + ((group.start() + i) * 6 + col) * pitch, y + (row - 3) * pitch)
                for i, char in enumerate(group[0])
                for row, bits in enumerate(self.dots.get(char, self.dots["?"]))
                for col in range(5) if bits & (1 << (4 - col))
            ]
            if ink:
                xx, yy = zip(*ink)
                self.captions.append((group[0], (min(xx)-r, min(yy)-r, max(xx)+r, max(yy)+r),
                                      (6 * pitch + 2 * r) / 2))

    def bitmap_sign(self, glyph, x, y, pitch, fill):
        for j, bits in enumerate(glyph):
            for i in range(5):
                if bits & (1 << (4 - i)):
                    self.add(circle(x + i * pitch, y + (j - 3) * pitch, pitch * .32, fill))

    def digits(self, text, bounds, cells):
        x, y, right, bottom = bounds
        pitch, ch, t = 44, 84 * .64, 44 * .19
        cw = pitch * .68
        x0 = right - 12 - pitch * cells + (pitch - cw) / 2
        y0 = (y + bottom - ch) / 2
        hx = t / 2 + 1.3
        bar = cw - 2 * hx
        upper = t / 2 + 1.2
        half = ch / 2 - 1.2 - upper
        lower = ch / 2 + 1.2
        segments = {
            "a": (hx, 0, bar, t), "g": (hx, ch / 2 - t / 2, bar, t), "d": (hx, ch - t, bar, t),
            "f": (0, upper, t, half), "b": (cw - t, upper, t, half),
            "e": (0, lower, t, half), "c": (cw - t, lower, t, half),
        }
        chars = []
        for char in text:
            if char == "." and chars:
                chars[-1] = (chars[-1][0], True)
            else:
                chars.append((char, False))
        chars = ([(" ", False)] * cells + chars)[-cells:]
        for i, (char, decimal) in enumerate(chars):
            self.add(f'<g transform="translate({x0 + pitch * i} {y0}) skewX(-7)">')
            for code, (sx, sy, sw, sh) in segments.items():
                self.add(rect((sx, sy, sx + sw, sy + sh),
                              AMBER if code in SEVEN[char] else "#4D3A32", radius=t / 2))
            self.add(circle(cw + 4.5, ch - 3, t * .55, AMBER if decimal else "#4D3A32"), "</g>")

    def write(self, path_out, *, view=(0, 0, WIDTH, HEIGHT), pixels=3840):
        x, y, w, h = view
        height = round(h * pixels / w)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{pixels}" height="{height}" viewBox="{x} {y} {w} {h}">\n')
        path_out.write_text(svg + "\n".join(self.parts) + "\n</svg>\n")


def title_parts(d, stock=False):
    d.add(rect((0, 0, WIDTH, HEIGHT), PAPER))
    d.add(rect((0, 0, WIDTH, 130), INK))
    for x in [155.4, 1087.8, 2020.2, 2952.6]:
        d.add(circle(x, 108, 7, "#919A95", "#182D36"), path(f"M{x - 4} 108h8", stroke="#182D36", width=2))
    if stock:
        d.label("CA-72  /  OFFICIAL SOURCE POSITIONS", WIDTH / 2, 59, 52, PAPER)
        d.add(rect((0, 130, WIDTH, 925), "#D9D1B8"))
        return
    d.label("CA-72", 2762, 58, 49, PAPER)
    d.label("LIGNE CLAIRE EXPLORER", 1520, 58, 53, IVORY, family="URW Gothic")
    for left, right in ((61, 640), (2190, 2470)):
        d.add(path(f"M{left} 61 H{right}", stroke="#8FC4D9", width=3))
    d.add(rect((15, 144, 3093, 755), CELADON, INK, 4, 14))
    # Adjacent color fields share one drawn seam. The plate stays coplanar.
    join = [
        "M819 144 V416 Q819 432 839 434 C901 439 900 507 839 512 Q819 514 819 530 V755",
        "M1469 144 V340 Q1469 352 1489 355 C1536 363 1536 404 1489 412 Q1469 416 1469 430 V755",
        "M2163 144 V497 Q2163 514 2184 516 C2231 522 2231 582 2184 590 Q2163 590 2163 608 V755",
        "M2614 144 V402 Q2614 416 2632 420 C2686 424 2686 481 2632 487 Q2614 490 2614 505 V755",
    ]
    d.add('<defs><clipPath id="enamel-edge"><rect x="15" y="144" width="3078" '
          'height="611" rx="14"/></clipPath></defs><g clip-path="url(#enamel-edge)">')
    for segment, color in reversed(list(zip(join, [OCHRE, CORAL, BLUE, "#BCD8D1"]))):
        d.add(path(segment + " H15 V144 Z", fill=color, stroke="none"))
    d.add("</g>", rect((15, 144, 3093, 755), "none", INK, 4, 14))
    for segment in join:
        d.add(path(segment, width=4))
    d.add(rect((15, 755, 3093, 910), PAPER, INK, 4, 12))
    for name, x in (("OSCILLATORS + NOISE", 397), ("MIXER", 1149), ("LADDER FILTER", 1815),
                    ("VCA", 2386), ("OUTPUT", 2861)):
        d.label(name, x, 188, 43, family="URW Gothic")
    for x in (819, 1469, 2163, 2614):
        d.add(path(f"M{x - 62} 188 H{x + 60} m-18 -11 18 11 -18 11", width=4))
    d.label("OSC 1", 383, 319, 33)
    for i, y in ((2, 525), (3, 690)):
        d.label(f"OSC {i}", 53, y, 23)
    # The physical feedback tap is the voice's output, ahead of the optional host effect chain.
    d.add(path("M2568 209 V231 H1460 V472 H1428",
               stroke="#344C56", width=3, extra='stroke-dasharray="8 10"'),
          path("M1437 463 l-9 9 9 9", stroke="#344C56", width=3))
    d.add(rect((2180, 216, 2495, 244), CELADON, radius=8))
    d.label("VOICE OUT FEEDBACK", 2338, 230, 20)


def selector_labels(d, row, continuous):
    identity = row["id"]
    symbols = ()
    labels = ()
    if identity.endswith("_range"):
        labels = ("LO", "32'", "16'", "8'", "4'", "2'")
    elif identity.endswith("_waveform"):
        symbols = ("TRIANGLE", "SHARK", "SAWTOOTH", "SQUARE", "WIDE", "NARROW")
        if identity == "osc3_waveform":
            symbols = ("TRIANGLE", "REVERSE_SHARK" if continuous else "REVERSE",
                       "REVERSE" if continuous else "SAWTOOTH", "SQUARE", "WIDE", "NARROW")
    elif identity == "filter_mode":
        symbols = ("", "LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH", "")
    elif identity == "filter_poles":
        labels = ("", "1", "2", "3", "4", "")
    for i, caption in enumerate(symbols or labels):
        if not caption:
            continue
        x, y = row["pos"]
        ang = radians(-83.75 + i * 33.5)
        distance = 81 if identity.startswith("filter_") else (88 if labels else 95)
        px, py = x + sin(ang) * distance, y - cos(ang) * distance
        if symbols:
            d.add(path(source_path(caption), extra=f'transform="translate({px} {py}) scale(.75)"'))
        else:
            d.label(caption, px, py, 19)


def dial(d, row, active, value=0.45, continuous=False, captions=True):
    x, y = row["pos"]
    selector = row["kind"] == "selector"
    r = 44 if selector else (53 if row["hit"][2] - row["hit"][0] > 130 else 45)
    for i in range(6 if selector else 11):
        deg = -83.75 + i * 33.5 if selector else -150 + i * 30
        if selector and row["id"].startswith("filter_") and i in (0, 5):
            continue
        a = radians(deg)
        distance = r + 9
        d.add(path(f"M{x + distance * sin(a)} {y - distance * cos(a)} "
                   f"L{x + (distance + 6) * sin(a)} {y - (distance + 6) * cos(a)}",
                   width=2.3))
    if selector and captions:
        selector_labels(d, row, continuous)
    if active:
        d.add(circle(x, y + 4, r + 1.5, "#29404A"), circle(x, y, r, IVORY, INK, 3))
        d.add(path(f"M{x-22} {y+3} Q{x-21} {y-24} {x+3} {y-23}",
                   stroke="#DAC9A7", width=2))
        angle = (-83.75 + round(value * 5) * 33.5) if selector else -150 + 300 * value
        d.add(path(f"M{x} {y-r+9}v14", width=4.8, extra=f'transform="rotate({angle} {x} {y})"'))



def aperture(d, x, y, state):
    d.add(circle(x, y, 50, "#222728", INK, 4))
    if state == "LO":
        d.add(asset("hamster-wheel", x - 45, y - 45, 90, 90),
              asset("hamster-asleep", x - 27, y - 14, 54, 52))
    elif state in ("HI", "ULTRA"):
        name = "ultra" if state == "HI" else "tesla"
        d.add(asset(f"{name}-bezel-on", x - 46, y - 46, 92, 92),
              asset(f"{name}-lens-on", x - 36, y - 36, 72, 72))
    else:
        for angle in range(0, 360, 45):
            d.add(path(f"M{x} {y}q8 -27 37 -31", stroke="#4D4C46", width=3,
                       extra=f'transform="rotate({angle} {x} {y})"'))

def screenshot_control(d, row, *, live=True, active=False, continuous=False, label=True, value=None,
                       pressed=False):
    identity, kind = row["id"], row["kind"]
    if identity in CONDITIONAL and not continuous:
        return
    dimmed = live and (identity in ("voices", "double") or continuous and identity == "osc3_control")
    if dimmed:
        d.add('<g opacity=".48">')
    d.covered.add(identity)
    x, y = row["pos"]
    box = row["hit"]
    w, h = dimensions(box)
    caption = SHORT.get(identity, row["label"])
    if row["surface"] == "lfo":
        caption = re.sub(r"^LFO \d ", "", caption).split(" (")[0]
    if identity.startswith("velocity_lamp."):
        label = False
    if row["surface"] == "fx_pins" or (row["surface"] == "macro" and kind == "knob"):
        label = False
    if identity in ("rail.name", "global.voice_field") or identity.endswith(".name"):
        label = False
    if identity.endswith(".readout") or (row["surface"] == "global" and kind == "display"):
        label = False
    if identity.startswith("exp."):
        caption = {"exp.input": "INPUT", "exp.last": "LAST", "exp.response": "VELOCITY RESPONSE",
                   "exp.modulates": "MODULATES"}[identity]

    if kind in ("knob", "selector"):
        resting = 0.5 if identity.startswith("filter_") or identity in ("osc2_frequency", "osc3_frequency") else .40
        dial(d, row, live, resting if value is None else value, continuous, label)
        if label:
            offset = 81 if kind == "knob" else 62
            if identity.endswith(("_range", "_waveform")) and row["surface"] == "upper":
                offset = 56
            if identity in ("cutoff", "emphasis", "contour_amount"):
                offset = -70
            if row["surface"] == "upper" and y > 750:
                offset = 68
            d.label(caption, x, y + offset, 24, limit=235 if identity in SHORT else 180)
    elif kind in ("button", "tab", "switch", "toggle"):
        if identity in CONDITIONAL or (row["surface"] == "lfo" and kind == "button"):
            w, h = 60, 24
        elif row["surface"] in ("rail", "standalone"):
            w, h = w - 8, h - 12
        elif kind == "toggle":
            w, h = ((50, 82) if identity == "quality" else (78, 42))
        elif kind in ("switch",):
            w, h = w - 8, h - 8
        elif kind == "tab" or row["surface"] == "arp":
            h -= 8
        hw, hh = w / 2, h / 2
        if live:
            d.add(rect((x - hw, y - hh, x + hw, y + hh), INK, INK, radius=6))
            if kind == "toggle":
                d.add(circle(x, y, 19, "#9CA9A4"))
                dx = 0 if identity == "quality" else int((value or .5) * 60 - 30)
                dy = int(25 - (value if value is not None else .5) * 50) if identity == "quality" else 0
                d.add(path(f"M{x} {y}l{dx} {dy}", stroke="#D8CFB8", width=16),
                      circle(x + dx, y + dy, 8, IVORY))
            else:
                offset = 5 if pressed else 1
                d.add(rect((x - hw + 3, y - hh + offset + 2, x + hw - 3, y + hh - 4),
                           "#FFD898" if active else IVORY, radius=5))
                if kind == "switch":
                    d.add(path(f"M{x - hw + 8} {y + hh - 10} H{x + hw - 8}", stroke="#B08F66"))
        if kind in ("switch", "toggle") and label:
            base = min(894, y + hh + 20) if row["surface"] == "upper" else y + hh + 20
            if row["surface"] == "lfo" and kind == "toggle":
                base -= 4
            if identity == "quality":
                d.label("QUALITY", x - 92, y - 31, 22)
                d.label("ULTRA", x, y - 53, 19)
                d.label("HI", x - 43, y, 19)
                d.label("LO", x, y + 55, 19)
            elif identity == "note_priority":
                d.label("PRIORITY", x - 146, y, 22)
                d.label("LAST", x, y - 33, 19)
                d.label("LOW", x - 38, y + 36, 19)
                d.label("HIGH", x + 38, y + 36, 19)
            elif identity == "noise_type":
                d.label("WHITE", x, y - 70, 19)
                d.label("PINK", x, y + 72, 19)
                d.label(caption, x, y + 104, 22)
            else:
                d.label(caption.upper(), x, base, 22, limit=168)
        elif label and (live or identity not in CONDITIONAL):
            if identity in ("rail.star", "rail.prev", "rail.next") and live:
                glyph = {"rail.star": "HOLLOW", "rail.prev": "UP", "rail.next": "DOWN"}[identity]
                pattern = re.search(rf"const {glyph}: \[u8; 7\] = \[([^\]]+)\]", PRESETS)[1]
                rays = [int(n, 16) for n in re.findall(r"0x[0-9a-f]+", pattern)]
                d.bitmap_sign(rays, x - 10, y, 5, INK)
            elif identity == "standalone.typing":
                d.add(rect((x - 23, y - 14, x + 23, y + 14), "none", INK, 2.6, 4))
                for j in range(2):
                    for i in range(6):
                        ax, ay = x - 16.5 + i * 6, y - 7.5 + j * 6
                        d.add(rect((ax, ay, ax + 3.4, ay + 3.4), INK))
                d.add(rect((x - 11, y + 5.5, x + 11, y + 8.9), INK))
            elif identity.endswith("_timed") and continuous and row["surface"] == "upper":
                # The editor's noteheads come from the FreeSerif subset in third_party.
                glyph, (left, top, right, bottom) = outline("𝅘𝅥𝅮", 48, "FreeSerif", False)
                assert 0 < right - left < 48 and bottom - top > 20
                d.add(path(glyph, INK, "none",
                           extra=f'transform="translate({x + 40 - left} {y - (top + bottom) / 2})"'))
                d.label("TIMED", x - 74, y, 18, limit=62, anchor="center")
            elif identity in CONDITIONAL or (row["surface"] == "lfo" and kind == "button"):
                d.label(caption, x + 44, y, 18, limit=68, anchor="left")
            else:
                d.label(caption, x, y + (2 if pressed else 0), 22, limit=w - 11)
    elif kind in ("display", "field"):
        d.add(rect(box, GLASS, INK, radius=8))
        if label and row["surface"] != "standalone":
            d.label(caption, x, box[1] - 19, 22, limit=max(74, w))
        if live and value is not None:
            if identity.endswith(".readout") or (row["surface"] == "global" and identity != "global.voice_field"):
                d.digits(str(value), box, 4 if identity.startswith(("pressure_", "timbre_", "velocity_")) else 3)
            else:
                pitch = 2.8 if row["surface"] == "fx_pins" else min(5.0, h / 10)
                d.bitmap(str(value), x, y - 2, pitch)
    elif kind == "lamp":
        if identity == "quality_indicator":
            if not live or value == "hidden":
                return
            aperture(d, x, y, value or "closed")
        else:
            r = min(w, h) * .27
            d.add(circle(x, y, r + 3, INK), circle(x, y, r, AMBER if active and live else "#765344"))
        if label:
            d.label(caption, x, y + min(h, 83) / 2 + 13, 21)
    elif kind == "jack":
        dormant = row["states"] == ["inactive"]
        r = min(w, h) * .5
        if dormant:
            if identity == "phones":
                d.add(asset("jack", x - r * 1.12, y - r * 1.12, r * 2.24, r * 2.24, .5))
            else:
                d.add(asset("jack", x - r, y - r, r * 2, r * 2, .5))
        else:
            if live:
                d.add(circle(x, y, r * .85, "#A8AAA0", INK), circle(x, y, r * .48, INK),
                      circle(x, y, r * .27, "#14181A"))
        if label:
            if identity.startswith("wheels."):
                d.label(caption, x, y + r + 15, 18)
            elif identity.startswith("macro"):
                d.label("OUT", x + 49, y, 17)
            elif identity == "velocity_jack":
                d.label(caption, x + 140, y - 8, 17)
            else:
                d.label("OUT" if identity.startswith(("macro", "lfo")) else caption,
                        x, y + r + 16, 20, limit=130)
    elif kind == "wheel":
        if live:
            d.add(rect((x - 48, y - 118, x + 48, y + 118), INK, radius=17))
            d.add(rect((x - 38, y - 101, x + 38, y + 101), "#465D62", radius=15))
            for dy in range(-78, 79, 15):
                d.add(path(f"M{x - 31} {y + dy}h62", stroke="#849A98", width=2))
            d.add(path(f"M{x - 12} {y + (18 if identity == 'mod_wheel' else 0)}h24", stroke=IVORY, width=4))
        d.label("PITCH" if identity == "pitch_wheel" else "MOD", x, y + 134, 20)
    elif kind == "grip":
        for i in range(3):
            offset = i * 10
            d.add(path(f"M{box[2] - 13} {box[3] - 21 - offset}l{-8 - offset} {8 + offset}", width=3))
    else:
        d.add(rect(box, IVORY, INK, radius=6))
        d.label(caption, x, y, 23, limit=w - 12)
    if dimmed:
        d.add("</g>")


def rail(d, rows, effects, live, selected):
    d.add(rect((15, 925, 3093, 1041), "#ABC4C0", INK, 3))
    for identity, (position, hit) in stock_rail(effects).items():
        row = dict(rows[identity], pos=position, hit=hit)
        screenshot_control(d, row, live=live, active=identity == f"rail.{selected}",
                           value="Init Patch" if identity == "rail.name" else None)


def keyboard(d, rows):
    notes = {int(key.split(".")[1]): row for key, row in rows.items() if key.startswith("key.")}
    d.add(rect((401, 1110, 3050, 1740), INK, radius=9))
    for row in notes.values():
        d.covered.add(row["id"])
    for number, row in sorted(notes.items(), key=lambda item: item[1]["kind"] == "black_key"):
        left, top, right, bottom = row["hit"]
        if row["kind"] == "white_key":
            previous, following = notes.get(number - 1), notes.get(number + 1)
            stem_left = previous["hit"][2] + 3 if previous and previous["kind"] == "black_key" else left
            stem_right = following["hit"][0] - 3 if following and following["kind"] == "black_key" else right
            notch = 1122 + (1728 - 1122) * .66 + 5
            d.add(path(f"M{stem_left} {top}H{stem_right}V{notch}H{right}V{bottom}"
                       f"H{left}V{notch}H{stem_left}Z", IVORY, INK, 1.5))
        else:
            d.add(rect((left, top, right, bottom), "#2C434B", INK, 2, 5))
    for name in ("octave_down", "keyboard_range", "octave_up"):
        screenshot_control(d, rows[name], label=name != "keyboard_range",
                           value="F2 - C6" if name == "keyboard_range" else None)


GLOBAL_VALUES = {
    "global.voices": "2", "global.entropy": "0", "global.width": "0",
    "global.inner": "0", "global.detune": "0", "global.drive": "0", "global.level": "0.0",
    "global.auto": "OFF",
}


def lower(d, rows, page, live, loaded_fx=False):
    if page in ("arp", "fx"):
        # These drawers cover only the top of the selected source page.
        depth = 265 if page == "arp" else 370 if loaded_fx else 170
        top = 1041 + depth
        d.add(f'<defs><clipPath id="{page}-under"><rect x="370" y="{top}" '
              f'width="2738" height="{1758-top}"/></clipPath></defs>',
              f'<g clip-path="url(#{page}-under)">')
        old_captions = len(d.captions)
        lower(d, rows, "global", live)
        d.captions[old_captions:] = [caption for caption in d.captions[old_captions:]
                                     if caption[1][1] >= top and caption[1][0] >= 370]
        d.add("</g>")
    if page not in ("arp", "fx"):
        d.add(rect((15, 1041, 3093, 1758), "#E7DDC6", INK, 3, 8))
    d.add(rect((20, 1047, 367, 1752), "#EED9B7", INK, 2, 9))
    if page == "global" or page == "macro":
        for left, right, title, fill in ((373, 970, "VOICES", OCHRE), (976, 2364, "STEREO", BLUE),
                                         (2370, 3079, "OUTPUT", CELADON)):
            d.add(rect((left, 1047, right, 1752), fill, INK, 2, 8))
            d.label(title, (left + right) / 2, 1083, 31)
    elif page == "lfo":
        for n in range(4):
            left = 376 + 676 * n
            d.add(rect((left, 1047, left + 667, 1752), (BLUE, CELADON)[n % 2], INK, 2, 9))
    elif page == "fx":
        d.add(rect((370, 1041, 3080, 1041 + depth), BLUE, INK, 3, 9))
        for x in (1000, 1626, 2252, 2880):
            d.add(path(f"M{x} 1062 V{1041 + depth - 12}", width=2))
    elif page in ("arp", "exp"):
        d.add(rect((370, 1041, 3080, 1306 if page == "arp" else 1751),
                   OCHRE if page == "arp" else BLUE, INK, 2, 9))
        d.label("ARPEGGIATOR" if page == "arp" else "EXPRESSION", 2400, 1080, 30)
    else:
        d.add(rect((375, 1049, 3079, 1751), BLUE, INK, 2, 9))
    if page == "keys" and live:
        keyboard(d, rows)
    surfaces = {
        "macro": {"macro", "global"},
        "fx": {"fx", "fx_pins", "wheels"},
        "keys": {"wheels"},
    }.get(page, {page, "wheels"})
    for row in rows.values():
        identity = row["id"]
        if row["surface"] not in surfaces:
            continue
        if row["surface"] == "fx_pins":
            if not loaded_fx or ".slot1." not in identity:
                continue
            d.covered.add(identity)
            # Slot 1 contains two pinned parameters, a free offer and an unused field.
            pin = int(identity.split(".")[2][-1])
            if row["kind"] == "knob" and pin > 2 or identity.endswith(".menu") and pin != 2:
                continue
        value = GLOBAL_VALUES.get(identity)
        if identity.endswith(".readout"):
            value = {"arp_rate": "16", "arp_gate": "50", "arp_swing": "0", "arp_octaves": "1"}.get(
                identity.split(".")[0], "0")
        if identity.startswith("macro") and identity.endswith(".name"):
            value = f"MACRO {identity[5]}"
        if identity.startswith("fx.slot") and identity.endswith(".name"):
            value = "State Filter" if loaded_fx and ".slot1." in identity else "Empty"
        if identity.endswith(".value") and row["surface"] == "fx_pins":
            value = ("Cutoff", "850 Hz", "+ PIN", "")[pin - 1]
        if identity == "exp.input":
            value = "OFF"
        if identity == "exp.last":
            value = "0"
        switch_on = identity in ("global.voice_mode.mono", "global.stereo_mode.scatter",
                                 "global.placement.center", "arp.up")
        screenshot_control(d, row, live=live, active=switch_on, value=value)
        x, y = row["pos"]
        if identity.endswith(".scope") or identity in ("global.voice_field", "exp.response"):
            l, t, r, b = row["hit"]
            if identity.endswith(".scope"):
                d.label(f"LFO {identity[3]}", r + 82, t + 24, 26)
            for offset in (.25, .5, .75):
                a = l + (r - l) * offset
                d.add(path(f"M{a} {t+8}V{b-8}", stroke="#575451", width=1.5))
            d.add(path(f"M{l+12} {y}H{r-12}", stroke="#575451", width=1.5))
            if live and identity == "exp.response":
                d.add(path(f"M{l + 18} {b - 14}L{r - 18} {t + 14}", stroke=AMBER, width=3))
    screenshot_control(d, rows["resize_grip"])


def full(dots, rows, *, page="global", stock=False, compact=False, effects=False,
         standalone=False, live=True, continuous=False, loaded_fx=False, quality="LO"):
    d = Drawing(dots)
    title_parts(d, stock)
    for row in rows.values():
        if row["surface"] == "upper":
            identity = row["id"]
            value = None
            if identity.endswith("_range"):
                value = 0 if continuous and identity != "osc1_range" else .6
            if identity == "quality":
                value = {"LO": 0, "HI": .5, "ULTRA": 1}.get(quality, .5)
            if identity == "quality_indicator":
                value = quality
            screenshot_control(d, row, live=live, continuous=continuous, value=value,
                               active=identity == "power_lamp" or continuous and identity in
                               ("osc2_timed", "osc3_timed"), label=not stock)
    if standalone:
        for row in rows.values():
            if row["surface"] == "standalone":
                screenshot_control(d, row, live=live,
                                   value="120 BPM" if row["id"] == "standalone.tempo" else None)
    rail(d, rows, effects, live, None if compact else page)
    if compact:
        row = dict(rows["resize_grip"], hit=[3064, 997, WIDTH, FOLD])
        screenshot_control(d, row)
    else:
        lower(d, rows, page, live, loaded_fx)
    return d


def audio_midi(d, rows, modal, state):
    d.add(rect((0, 0, WIDTH, HEIGHT), "#263744", radius=10))
    d.add(rect(modal["modal"], PAPER, BLUE, 5, 22))
    d.label("AUDIO & MIDI", 415, 230, 48, anchor="left")
    d.label("ALSA · Click a value to choose", 415, 295, 31, anchor="left")
    fields = [
        ("output_device", "OUTPUT DEVICE", "System default"),
        ("output_channels", "OUTPUT CHANNELS", "Stereo 1 / 2"),
        ("external_input", "EXTERNAL INPUT", "DISABLED"),
        ("input_channels", "INPUT CHANNELS", "Input is disabled"),
        ("sample_rate", "SAMPLE RATE", "48000 Hz"),
        ("buffer_size", "BUFFER REQUEST", "256 frames"),
        ("midi_inputs", "MIDI INPUTS", "Automatic (first available)"),
        ("midi_channel", "MIDI CHANNEL", "ALL"),
        ("tempo", "TEMPO", "120 BPM (the arpeggiator’s; applied at once)"),
    ]
    for identity, title, sample in fields:
        row = rows["standalone_settings." + identity]
        d.covered.add(row["id"])
        x, y, r, _ = row["hit"]
        cy = row["pos"][1]
        d.add(rect((x + 35, y, r - 35, y + 78), BLUE if identity == "midi_channel" else IVORY,
                   INK, 2, 8))
        d.label(title, x + 65, cy - 6, 30, anchor="left")
        d.label(sample, modal["value_left"] + 30, cy - 6, 32, anchor="left")
        d.add(path(f"M{r-110} {cy-10}h22l-11 15z", INK))
    for suffix, text in (("refresh", "REFRESH"), ("cancel", "CANCEL"),
                         ("apply_done", "APPLY" if state == "error" else "DONE")):
        row = rows[f"standalone_settings.{suffix}"]
        screenshot_control(d, dict(row, label=text), active=suffix == "refresh")
    d.covered.update(f"standalone_settings.{name}" for name in ("audio_backend", "status", "tempo_source"))
    d.label("RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms",
            415, 1234, 32, anchor="left")
    note = 1368
    if state == "error":
        d.covered.update(("standalone_settings.error", "standalone_settings.realtime_warning"))
        d.label("The selected device is unavailable", 415, 1304, 29, anchor="left")
        d.label("Audio is running at ordinary priority", 415, 1338, 27, anchor="left")
        d.label("Reduce the load or increase the buffer size", 415, 1372, 27, anchor="left")
        note = 1406
    d.label("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
            415, note, 27, anchor="left")
    if state.startswith("page"):
        x, y, r, b = modal["picker"]
        d.add(rect(modal["picker"], "#30444D", INK, 4, 11))
        # The tenth row remains visible after a +10 move scrolls the highlighted
        # index into view. Page down from ALL yields highlighted index 10, top 1.
        first = 1 if state == "page2" else 0
        d.captions.clear()  # Obscured dialog labels are not in this caption set.
        for i in range(10):
            j = first + i
            if j in (0, 10):
                d.add(rect((x + 4, y + i * 64, r - 4, y + (i + 1) * 64), "#426572", radius=7))
            d.label(str(j) if j else "✓    ALL", x + 85, y + i * 64 + 32,
                    32, IVORY, anchor="left")
        for side, text in (("previous", "↑  Previous page"), ("next", "Next page  ↓")):
            row = rows[f"standalone_settings.page_{side}"]
            d.label(text, *row["pos"], 28, IVORY)
            d.covered.add(row["id"])
        d.covered.add("standalone_settings.menu_choice")


def preset_browser(d, rows, mode):
    d.add(rect((15, 1041, 3093, 1760), PAPER, INK, 3, 8))
    names = [
        ("FIND", 406, (63, 1092, 750, 1139), (63, 1151, 750, 1748)),
        ("PRESETS", 1552, (814, 1092, 2290, 1748)),
        ("PRESET", 2693, (2354, 1285, 3032, 1748)),
    ]
    for name, x, *windows in names:
        d.label(name, x, 1068, 29)
        for bounds in windows:
            d.add(rect(bounds, GLASS, INK, 3, 8))
    for row in rows.values():
        if row["surface"] == "presets":
            d.covered.add(row["id"])
            if row["kind"] == "button" and row["id"] != "presets.update":
                screenshot_control(d, row)
    d.bitmap("Search", 75, 1114, 4.5, "left", "#CF8450")
    d.bitmap("BASS           LEAD", 77, 1180, 3.5, "left")
    d.bitmap("PAD            KEYS", 77, 1216, 3.5, "left")
    if mode != "midi_list":
        for i, title in enumerate(("ALL", "FACTORY", "MINE", "FAVOURITES")):
            d.bitmap(title, 835 + (0, 191, 394, 579)[i], 1107, 4, "left")
        for i, text in enumerate(("INIT PATCH             FACTORY   BASS",
                                  "OPEN CIRCUIT          FACTORY   LEAD",
                                  "LONG CONTOUR          FACTORY   PAD")):
            y = 1154 + i * 36
            if i == 0:
                d.add(rect((826, y - 18, 2279, y + 16), "#52423A", radius=3))
            d.bitmap("* " + text, 827, y, 3.5, "left")
    if mode != "preset_edit":
        d.bitmap("Init Patch", 2367, 1309, 4, "left")
        d.bitmap("Bass", 2367, 1355, 4, "left")
        d.bitmap("Check for updates", 2367, 1715, 4, "left")
    if mode == "midi_list":
        d.add(rect((814, 1092, 2290, 1748), GLASS, INK, 3, 8))
        for i, text in enumerate(("MIDI LEARN", "CUTOFF FREQUENCY            CC 74",
                                  "OSCILLATOR-1 RANGE          --", "MOD WHEEL                   RESERVED",
                                  "   LEARN    REMOVE    CANCEL")):
            d.bitmap(text.upper(), 837, 1120 + i * 36, 3.5, "left")
    elif mode == "preset_edit":
        d.add(rect((2354, 1285, 3032, 1748), GLASS, INK, 3, 8))
        for i, text in enumerate(("SAVE AS", "Name: Open Circuit_", "Tags: Lead", "Enter saves",
                                  "Esc cancels")):
            d.bitmap(text.upper(), 2367, 1310 + i * 40, 3.7, "left")
    d.covered.update(row["id"] for row in rows.values()
                     if row["surface"] in {"preset_list", mode})


def ultra_note(d, rows, split):
    src = (PLUGIN / "editor.rs").read_text()
    body = src.split("fn ultra_note_lines(splits: bool)")[1].split("fn power_switched")[0]
    sections = re.split(r"if splits \{|\} else \{|lines.extend\(\[\s*\(", body, maxsplit=2)
    lines = [re.findall(r'"([^"\n]+)"', section) for section in sections]
    # The final two lines are appended for either computer.
    rest = lines[2]
    content = lines[0] + (lines[1] if split else rest[:3]) + rest[-2:]
    size = 31
    w = max(outline(line, size)[1][2] for line in content) + size * 1.2
    right = rows["quality_indicator"]["pos"][0] - 83
    top = rows["quality_indicator"]["pos"][1] - 52
    h = size * (1.5 * len(content) + .3)
    assert top + h < FOLD, "ULTRA source anchor must fit compact"
    d.add(rect((right - w, top, right, top + h), "#30444D", AMBER, 3.4, 8))
    d.captions.clear()
    for i, text in enumerate(content):
        d.label(text, right - w / 2, top + size * (i * 1.5 + .85), size, AMBER if i in (0, len(content)-1) else IVORY)
    d.covered.add("notices.ultra_dismiss")


def menu(d, x, y, width, title, lines, row_height=48):
    bottom = y + (len(lines) + 1) * row_height
    d.add(rect((x, y, x + width, bottom), "#30444D", AMBER, 3, 8))
    d.label(title, x + 22, y + row_height / 2, 26, AMBER, anchor="left", limit=width - 44)
    for i, text in enumerate(lines):
        cy = y + (i + 1.5) * row_height
        if text.startswith("✓"):
            d.add(rect((x + 5, cy - row_height / 2, x + width - 5, cy + row_height / 2), "#47676C"))
        d.label(text, x + 22, cy, 23, IVORY, anchor="left", limit=width - 44)


def overlays(d, rows, surface):
    if surface == "settings":
        columns = [
            ("LOOK", ["✓ REALISTIC", "CLASSIC", "LIGNE CLAIRE EXPLORER", "LETTERING", "✓ STANDARD",
                      "LARGE", "TICKS & TITLES", "✓ STANDARD", "QUIET"]),
            ("FREQUENCY DIALS", ["✓ SEMITONES", "HARDWARE", "WINDOW", "SIZE…", "WHAT’S NEW…",
                                 "HOVER CABLES: OFF", "MOD WHEEL SOURCE", "CC 1…", "MPE", "INPUT & TIMBRE…"]),
            ("STANDALONE", ["AUDIO & MIDI…", "Audio running at ordinary priority", "AGENTS",
                            "ALLOW", "✓ OFF", "No agent connected", "COPY SETUP: CLAUDE CODE",
                            "COPY SETUP: JSON FOR OTHER APPS"]),
        ]
        for i, (title, lines) in enumerate(columns):
            menu(d, 1143 + 615 * i, 1040, 610, title, lines, 51)
    elif surface == "settings_submenu":
        for i, (title, lines) in enumerate([
            ("SIZE", ["Fit to Screen", "✓ 100%", "75%", "50%"]),
            ("MOD WHEEL SOURCE", ["✓ CC 1", "Choose CC…", "Learn…"]),
            ("MPE", ["MPE INPUT", "✓ Automatic", "Lower zone", "Upper zone", "TIMBRE REST", "✓ Center", "Low"]),
            ("QUALITY", ["Hide indicator"]),
            ("MIDI LEARN", ["Learn", "Cancel", "Remove", "MIDI Learn list"]),
        ]):
            menu(d, 54 + 610 * i, 1080, 557, title, lines)
    elif surface == "parameter_menu":
        for i, (title, lines) in enumerate([
            ("OSCILLATOR-1 WAVEFORM", ["✓ Stepped", "Continuous"]),
            ("OSCILLATOR-2 WAVEFORM", ["✓ Stepped", "Continuous"]),
            ("OSCILLATOR-3 WAVEFORM", ["✓ Stepped", "Continuous"]),
            ("GLIDE", ["✓ Short", "Long (×5)"]),
            ("PITCH WHEEL", ["BEND RANGE", "✓ 2 semitones", "12 semitones"]),
        ]):
            menu(d, 48 + 610 * i, 1090, 561, title, lines)
    elif surface == "lfo_menu":
        for i in range(4):
            menu(d, 388 + 676 * i, 1067, 540, f"LFO {i+1} WAVEFORM",
                 ["✓ Stepped", "Continuous", "Reverse"])
    elif surface in ("fx_browser", "fx-parameters", "fx-actions"):
        if surface == "fx-actions":
            menu(d, 453, 1149, 720, "STATE FILTER",
                 ["TRY AGAIN", "PARAMETERS…", "REPLACE…", "REMOVE"])
            menu(d, 1170, 1226, 635, "CUTOFF",
                 ["Choose another parameter…", "Remove pin"])
        else:
            x, y = 380, 1211
            d.add(rect((x, y, x + 1480, y + 540), PAPER, INK, 4, 10),
                  rect((x + 20, y + 20, x + 1460, y + 520), GLASS, INK, 3, 6))
            def line(number, *fields):
                for column, text in fields:
                    d.bitmap(text, x + 30 + 24 * column, y + 50 + number * 40, 3.7, "left")
            if surface == "fx_browser":
                line(0, (0, "REPLACE SLOT 1"), (49, "1 EFFECT"))
                line(1, (0, "FIND filter_"), (34, "NAME"), (40, "MAKER"), (47, "TYPE"), (53, "RECENT"))
                line(2, (2, "State Filter"), (27, "Example Audio"), (42, "CLAP"))
                line(4, (2, "Scan again"))
            else:
                line(0, (0, "STATE FILTER"), (43, "PARAMETERS"))
                line(1, (0, "FIND"), (43, "ALL"), (49, "PINNED"))
                line(2, (2, "Cutoff"), (30, "850 Hz"), (52, "PIN"))
                line(3, (2, "Mode"), (30, "LOW PASS"), (52, "STEP"))
                line(4, (2, "Resonance"), (30, "0.42"), (52, "PIN"))
        d.covered.update(row["id"] for row in rows.values() if row["surface"] == "fx_browser")
    elif surface == "modulation_overlay":
        sx, sy = rows["lfo1_level"]["pos"]
        tx, ty = rows["cutoff"]["pos"]
        d.add(path(f"M{sx} {sy}C{sx+200} {sy+280} {tx+455} {ty+875} {tx} {ty}",
                   stroke="#BA5264", width=8), circle(tx, ty, 63, "none", "#BA5264", 5))
        menu(d, 1750, 435, 755, "CUTOFF FREQUENCY", ["LFO 1 → Cutoff", "Depth · +22%", "Remove",
                                                   "Remove all", "Assign", "Type value · 1200 Hz"])
        menu(d, 1730, 1155, 648, "ASSIGNMENT OPTIONS",
             ["LFO colour", "LFO edge behaviour", "Macro colour", "Macro rename", "MIDI CC 74"])
    elif surface == "notices":
        menu(d, 410, 375, 1110, "WHAT’S NEW", ["Release notes", "Scroll for earlier changes", "Close"])
        menu(d, 1690, 375, 1050, "STANDALONE AUDIO", ["Could not open the output device", "Dismiss"])
        menu(d, 690, 810, 1550, "STATUS", ["Check for updates", "Audio running at ordinary priority",
                                           "Settings saved"])
    d.covered.update(row["id"] for row in rows.values() if row["surface"] == surface
                     and row["id"] != "notices.ultra_dismiss")


def studies(d, rows):
    for left, top, text in (
        (92, 85, "IVORY DOME · CONTINUOUS"), (680, 85, "SELECTOR · INDEXED"),
        (1270, 85, "ROCKER · OFF / ON"), (1850, 85, "TOGGLE · LO / HI / ULTRA"),
        (2500, 85, "WHEEL & RESIZE GRIP"), (92, 440, "KEY TRAVEL · RELEASED / DEPRESSED"),
        (92, 834, "QUALITY OPENING · HIDDEN / CLOSED / LO / HI / ULTRA"),
        (1670, 834, "LAMPS · 0 / 22 / 55 / 100%"),
        (92, 1180, "PORTS · LIVE VELOCITY / INERT GLIDE / INERT DECAY / INERT PHONES"),
        (1470, 1180, "GLASS · DOT MATRIX / SEVEN SEGMENTS"), (2470, 1180, "SCREW & ENAMEL SEAM"),
    ):
        d.label(text, left, top, 25, anchor="left")
    def part(identity, x, y, **state):
        row = rows[identity]
        ox, oy = row["pos"]
        l, t, r, b = row["hit"]
        screenshot_control(d, dict(row, pos=[x, y], hit=[l + x - ox, t + y - oy, r + x - ox, b + y - oy]),
                           label=False, **state)
    d.parts.insert(0, rect((0, 0, WIDTH, 1440), PAPER))
    for i, value in enumerate((0, .5, 1)):
        part("cutoff", 188 + i * 140, 237, value=value)
        part("osc1_waveform", 770 + i * 140, 237, value=value)
        part("quality", 1940 + i * 138, 237, value=value)
    for i in range(2):
        part("osc1_on", 1400 + i * 172, 237, pressed=bool(i), active=bool(i))
    part("mod_wheel", 2584, 242)
    part("resize_grip", 2800, 243)
    # A side elevation gives the travel scale. The top views share a hinge.
    for col, pressed in enumerate((False, True)):
        x = 175 + col * 365
        d.add(rect((x, 524, x + 220, 644 - pressed * 8), IVORY, INK, 3, 8))
        d.add(rect((x + 70, 524, x + 150, 590 - pressed * 5), INK, INK, radius=4))
        d.add(path(f"M{x} 695 H{x+220} l0 29 H{x}Z" if not pressed else
                   f"M{x} 695 L{x+220} 722 l0 29 L{x} 724Z", IVORY, INK, 3))
        d.add(circle(x + 6, 710, 9, CORAL, INK))
        part("rail.keys", x + 310, 582, pressed=pressed)
    d.label("SAME HINGE · WHITE 4 MM / BLACK 3 MM FRONT TRAVEL", 1020, 691, 25, anchor="left")
    d.label("RAIL KEY 0.9 MM THROW · ROCKER 7°", 1020, 737, 24, anchor="left")
    for i, caption in enumerate(("HIDDEN", "CLOSED", "LO", "HI", "ULTRA")):
        x = 185 + i * 226
        d.label(caption, x, 1043, 21)
        if i == 1:
            part("quality_indicator", x, 945)
        if i == 2:
            d.add(asset("hamster-wheel", x - 50, 895, 100, 100),
                  asset("hamster-asleep", x - 25, 931, 50, 48))
        if i in (3, 4):
            inner = "ultra" if i == 3 else "tesla"
            d.add(asset(f"{inner}-bezel-on", x - 50, 895, 100, 100),
                  asset(f"{inner}-lens-on", x - 41, 904, 82, 82))
    for i, color in enumerate(("#765344", "#A75730", "#D88644", "#FFCF80")):
        x = 1770 + i * 213
        d.add(circle(x, 945, 40, INK), circle(x, 945, 28, color))
    for i, identity in enumerate(("velocity_jack", "wheels.glide_jack", "wheels.decay_jack", "phones")):
        part(identity, 200 + i * 281, 1295)
    d.add(rect((1480, 1247, 1934, 1337), GLASS, INK, radius=10))
    d.bitmap("Init Patch", 1707, 1290)
    d.add(rect((2000, 1247, 2160, 1337), GLASS, INK, radius=10))
    d.digits("-2.5", (2000, 1247, 2160, 1337), 3)
    d.add(rect((2470, 1250, 2740, 1340), OCHRE, INK), rect((2740, 1250, 3000, 1340), BLUE, INK),
          circle(2605, 1295, 17, "#AAA49D", INK), path("M2593 1295 H2617", width=3))


def measurements(name, drawings):
    d = drawings[name]
    closest = float("inf")
    outcome = []
    closest_pair = ("", "", 0, 0)
    for i, (first, a, ra) in enumerate(d.captions):
        for second, b, rb in d.captions[i+1:]:
            dx = max(b[0] - a[2], a[0] - b[2], 0)
            dy = max(b[1] - a[3], a[1] - b[3], 0)
            gap = (dx * dx + dy * dy)**.5
            nearest = max(ra, rb)
            if gap < nearest - .01:
                outcome.append((first, second, round(gap, 2), round(nearest, 2)))
            if gap / nearest < closest:
                closest = gap / nearest
                closest_pair = (first, second, gap, nearest)
    return closest, closest_pair, outcome


def run(output, kit):
    excluded, source, modal = read()
    rows = themed(source)
    static_check(excluded, source, rows)
    assert (DESIGN / "pack/layout.toml").read_text() == pack_text()
    write_manifest(output / "regenerated-controls.toml", excluded, rows)
    assert (DESIGN / "controls.toml").read_bytes() == (output / "regenerated-controls.toml").read_bytes()
    write_comparison(output / "placement-comparison.tsv", source, rows)
    write_profiles(output / "host-profiles.tsv", source, rows)
    fontconfig = ctypes.CDLL("libfontconfig.so.1")
    fontconfig.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    note_font = ROOT / "third_party/gnu-freefont/FreeSerif-notes.otf"
    assert fontconfig.FcConfigAppFontAddFile(None, str(note_font).encode())
    dots = load_dots(kit)
    drawings = {}
    def proof(name, drawing, *, view=(0, 0, WIDTH, HEIGHT), widths=(3840, 1380)):
        drawings[name] = drawing
        for pixels in widths:
            filename = output / f"{name}-{pixels}.svg"
            drawing.write(filename, view=view, pixels=pixels)
            subprocess.run(["rsvg-convert", "-o", str(filename.with_suffix(".png")), str(filename)], check=True)

    compact = (0, 0, WIDTH, FOLD)
    proof("source-stock-expanded", full(dots, source, stock=True), widths=(1380, 860))
    proof("source-stock-compact", full(dots, source, stock=True, compact=True),
          view=compact, widths=(1380, 860))
    for page in PAGES:
        proof(page, full(dots, rows, page=page, effects=page == "fx", standalone=page == "fx"))
    proof("compact", full(dots, rows, compact=True), view=compact, widths=(3840, 1380, 860))
    fx_pins = full(dots, rows, page="fx", standalone=True, effects=True, loaded_fx=True)
    # The same four field/pointer roles appear in every occupied slot.
    fx_pins.covered.update(key for key, row in rows.items() if row["surface"] == "fx_pins")
    proof("fx-pins", fx_pins)
    proof("standalone-compact", full(dots, rows, compact=True, standalone=True, effects=True),
          view=compact)
    proof("standalone-no-fx", full(dots, rows, compact=True, standalone=True), view=compact)
    proof("plate-expanded", full(dots, rows, live=False))
    proof("plate-compact", full(dots, rows, compact=True, live=False), view=compact)
    proof("oscillator-conditional", full(dots, rows, compact=True, continuous=True), view=compact)
    for surface in ("presets", "preset_edit", "midi_list"):
        drawing = full(dots, rows, compact=True)
        drawing.captions.clear()
        preset_browser(drawing, rows, surface)
        proof(surface, drawing)
    for state in ("ready", "error", "page1", "page2"):
        drawing = Drawing(dots)
        audio_midi(drawing, rows, modal, state)
        proof(f"audio-midi-{state}", drawing)
    for split in (False, True):
        drawing = full(dots, rows, compact=True, quality="ULTRA")
        ultra_note(drawing, rows, split)
        proof("ultra-split" if split else "ultra-unsplit", drawing, view=compact)
    for quality in ("HI", "ULTRA", "hidden"):
        proof(f"quality-{quality.lower()}", full(dots, rows, compact=True, quality=quality), view=compact)
    for surface in ("settings", "settings_submenu", "parameter_menu", "lfo_menu",
                    "fx_browser", "fx-parameters", "fx-actions", "modulation_overlay", "notices"):
        fx_view = surface.startswith("fx")
        drawing = full(dots, rows, page="fx" if fx_view else "lfo" if surface == "modulation_overlay" else "global",
                       standalone=surface == "settings" or fx_view, effects=fx_view,
                       loaded_fx=surface in ("fx-parameters", "fx-actions"))
        drawing.captions.clear()
        overlays(drawing, rows, surface)
        proof(surface, drawing)
    drawing = Drawing(dots)
    studies(drawing, rows)
    proof("parts-and-travel", drawing, view=(0, 0, WIDTH, 1440))
    seen = set().union(*(d.covered for d in drawings.values()))
    print("Undrawn roles:", sorted(rows.keys() - seen))
    print("Extra drawn roles:", sorted(seen - rows.keys()))
    assert seen == rows.keys()
    for name in drawings:
        ratio, (first, second, gap, required), collisions = measurements(name, drawings)
        print(f"{name}: gap / required half-cap = {ratio:.3f} ({first} vs {second})")
        for width in [3840, 1380]:
            print(f"  {width} wide: {gap * width/WIDTH:.2f}px gap, "
                  f"{required * width/WIDTH:.2f}px half-cap")
        for collision in collisions:
            print("  ", *collision)
        assert not collisions, name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kit", type=Path, required=True, help="plugin-kit Git object store with the Cargo.lock revision")
    arguments = parser.parse_args()
    assert arguments.output.is_dir() and not arguments.output.resolve().is_relative_to(ROOT)
    run(arguments.output, arguments.kit)
