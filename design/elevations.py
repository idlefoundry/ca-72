"""Write source elevation drawings. No Blender, raster export, or UI process."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import hashlib
import json
import math
import os
import re
import tomllib

from PIL import ImageFont

from layout import DESIGN, PANEL, ROOT, WIDTH, HEIGHT, FOLD, DEFAULT, COMPACT, around

BONE, YELLOW, DARK, INK = "#d7cfb3", "#e3b33e", "#262d2b", "#202821"
PAPER, GLASS, PHOSPHOR, AMBER = "#ede8ca", "#10271c", "#a6e6a0", "#edaa54"
RAIL = "#303732"
FONT = Path(os.environ.get("CA72_DRAWING_FONT", "/usr/share/fonts/gsfonts/URWGothic-Demi.otf"))
ROWS = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
INDEX = {c["id"]: c for c in ROWS}
SURFACES = defaultdict(list)
for row in ROWS:
    SURFACES[row["surface"]].append(row)
HOST_RAIL = json.loads((DESIGN / "host-rail.json").read_text())
CAPTIONS = []
REPORT = []

BAYS = [
    (40, 826, "OSCILLATORS"), (847, 1381, "MIXER"),
    (1402, 2043, "LADDER FILTER"), (2064, 2542, "VCA"), (2563, 3068, "OUTPUT"),
]

DEFS = """<defs>
<linearGradient id="cap" x2="0" y2="1"><stop stop-color="#585b4d"/><stop offset=".56" stop-color="#30372e"/><stop offset="1" stop-color="#1c221e"/></linearGradient>
<linearGradient id="rubber" x2="0" y2="1"><stop stop-color="#191e19"/><stop offset=".45" stop-color="#535a4b"/><stop offset="1" stop-color="#282d26"/></linearGradient>
<linearGradient id="ivory" x2="0" y2="1"><stop stop-color="#e9dfbd"/><stop offset=".75" stop-color="#d7cfb3"/><stop offset="1" stop-color="#b9ad8d"/></linearGradient>
<linearGradient id="window" x2="0" y2="1"><stop stop-color="#293c2d"/><stop offset=".24" stop-color="#10271c"/><stop offset="1" stop-color="#081b13"/></linearGradient>
<linearGradient id="metal"><stop stop-color="#62695d"/><stop offset=".53" stop-color="#a4a89a"/><stop offset="1" stop-color="#5f665b"/></linearGradient>
<pattern id="hazard" patternUnits="userSpaceOnUse" width="22" height="22" patternTransform="rotate(36)"><path d="M0 0h22v22H0z" fill="#343b31"/><path d="M0 0h10v22H0z" fill="#dfaf3f"/></pattern>
<pattern id="grain" patternUnits="userSpaceOnUse" width="190" height="124"><path d="M8 17h3m41 34h2m36-9h4m35 67h6m18-80h2m25 54h3M21 102h2m39 12h5" stroke="#615944" stroke-opacity=".25" stroke-width="1.6" stroke-linecap="round"/></pattern>
<marker id="pointer" markerWidth="12" markerHeight="12" refX="13" refY="7" orient="auto" viewBox="0 0 14 14"><path d="M1 1l12 6L1 13" fill="none" stroke="#f3d16e" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></marker>
</defs>"""


def rect(x, y, w, h, fill, r=0, stroke="none", sw=0):
    return (f'<rect x="{x:.4f}" y="{y:.4f}" width="{w:.4f}" height="{h:.4f}" '
            f'rx="{r:.4f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def box(bounds, fill, r=0, stroke="none", sw=0):
    l, t, rr, b = bounds
    return rect(l, t, rr-l, b-t, fill, r, stroke, sw)


def disk(x, y, r, fill, stroke="none", sw=0):
    return (f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{r:.4f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def path(d, color, width=1, fill="none", attrs=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" {attrs}/>')


def scene(c, body):
    return f'<g data-id={quoteattr(c["id"])} data-element={quoteattr(c["element"])}>{body}</g>'


@lru_cache
def font(size):
    return ImageFont.truetype(str(FONT), size * 12)


def legend(value, x, y, size=26, color=INK, *, align="center", inside=None):
    """Center actual ink, retaining the same X compression in SVG and the fit check."""
    f = font(size)
    l, t, r, b = f.getbbox(value, anchor="ls")
    mask = f.getmask(value)
    ink = mask.getbbox()
    if ink is not None:
        l, t, r, b = l+ink[0], t+ink[1], l+ink[2], t+ink[3]
    squeeze = .86
    l, r = l*squeeze/12, r*squeeze/12
    t, b = t/12, b/12
    left = x - {"center": (l+r)/2, "left": l, "right": r}[align]
    baseline = y - (t+b)/2
    bounds = [left+l, baseline+t, left+r, baseline+b]
    cap = -f.getbbox("H", anchor="ls")[1] / 12
    CAPTIONS.append((value, bounds, cap, inside))
    return (f'<text transform="translate({left:.4f} {baseline:.4f}) scale({squeeze} 1)" '
            f'font-family="URW Gothic" font-weight="600" font-size="{size}" '
            f'fill="{color}">{escape(value)}</text>')


def glyph_sources():
    lock = tomllib.loads((ROOT / "Cargo.lock").read_text())
    source = next(p["source"] for p in lock["package"] if p["name"] == "plugin-kit-materials")
    rev = source.split("#")[-1]
    candidates = list((Path.home() / ".cargo/git/checkouts").glob(
        f"plugin-kit-*/{rev[:7]}/crates/plugin-kit-materials/src/lib.rs"))
    assert len(candidates) == 1, f"Expected a single plugin-kit-materials checkout at {rev}"
    table = candidates[0].read_text().split("const ASCII: [[u8; 7]; 95] = [")[1].split("\n    ];")[0]
    rows = [[int(n, 16) for n in re.findall(r"0x[\da-fA-F]+", line.split("//")[0])]
            for line in table.splitlines() if "[" in line]
    assert len(rows) == 95 and all(len(row) == 7 for row in rows)
    worn = PANEL / "src/strip/worn.rs"
    segments = worn.read_text().split("const SEGS: [(char, &str); 18] = [")[1].split("];")[0]
    digit = dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", segments))
    assert len(digit) == 18
    REPORT.extend((f"Legend font: {FONT}, SHA256 {hashlib.sha256(FONT.read_bytes()).hexdigest()}", f"Dot matrix: {source}, 95 × 5 × 7, {candidates[0]}",
                   f"Seven segment: {worn.relative_to(ROOT)}, 18 masks, source pitch/height/skew"))
    return rows, digit


MATRIX, SEGMENTS = glyph_sources()
ART = (PANEL / "src/art.rs").read_text()
DETENTS = tuple(float(a) for a in re.search(r"pub const SIX: \[f64; 6\] = \[([^\]]+)\]", ART)[1].split(","))
REPORT.append(f"Rotary selector angles: {DETENTS}; POLES and MODE use the middle four.")


def dots(value, bounds, step=5):
    l, t, r, b = bounds
    value = value.upper().translate(str.maketrans("♯−–", "#--"))
    value = value[:int((r-l-12)//(step*6))]
    assert all(32 <= ord(ch) <= 126 for ch in value), value
    x, y = (l+r)/2-(len(value)*6-2)*step/2, (t+b)/2
    return "".join(disk(x+(i*6+j)*step, y+(k-3)*step, .33*step, PHOSPHOR)
                   for i, ch in enumerate(value) for k, row in enumerate(MATRIX[ord(ch)-32])
                   for j in range(5) if row & (16 >> j))


def seven(value, bounds):
    l, t, r, b = bounds
    pitch, h = 44, 84*.64
    w, thick = pitch*.68, pitch*.19
    cells = int((r-l-22)//pitch)
    shown = []
    for ch in value:
        if ch == "." and shown:
            shown[-1][1] = True
        else:
            shown.append([ch, False])
    shown = ([[" ", False]]*cells + shown)[-cells:]
    x = r-12-cells*pitch+(pitch-w)/2
    y = (t+b-h)/2
    hx = thick/2+1.3
    y1, y2, y3, y4 = thick/2+1.2, h/2-1.2, h/2+1.2, h-thick/2-1.2
    parts = {"a": (hx, 0, w-2*hx, thick), "g": (hx, h/2-thick/2, w-2*hx, thick),
             "d": (hx, h-thick, w-2*hx, thick), "f": (0, y1, thick, y2-y1),
             "b": (w-thick, y1, thick, y2-y1), "e": (0, y3, thick, y4-y3),
             "c": (w-thick, y3, thick, y4-y3)}
    result = []
    for i, (ch, dp) in enumerate(shown):
        result.append(f'<g transform="translate({x+i*pitch:.4f} {y:.4f}) skewX(-7)">')
        result.extend(rect(*p, PHOSPHOR if k in SEGMENTS[ch] else "#20372a", thick/2)
                      for k, p in parts.items())
        result.append(disk(w+5, h-thick/2, thick*.35, PHOSPHOR if dp else "#20372a"))
        result.append("</g>")
    return "".join(result)


def screw(x, y):
    return disk(x, y, 9, "#494d3d") + disk(x, y-1, 5.5, "url(#metal)") + path(
        f"M{x-3} {y-1}l6 -1 M{x} {y-4}v5", "#36382c", 1.6)


def glass(bounds):
    l, t, r, b = bounds
    return (box(bounds, "#1c2520", 10, "#646b59", 2)
            + box([l+5, t+5, r-5, b-5], "url(#window)", 7)
            + path(f"M{l+13} {t+9}H{r-13}", "#415946", 2))


SEVEN_IDS = {
    "global.detune", "global.drive", "global.entropy", "global.inner",
    "global.level", "global.voices", "global.width",
}
DOT_IDS = {
    "rail.name", "standalone.tempo", "global.auto", "exp.input", "exp.last", "exp.modulates",
}
CAPS = {
    "filter_mod": "FILTER MOD", "quality_indicator": "STATUS", "rail.settings": "SET",
    "rail.prev": "PREV", "rail.next": "NEXT", "rail.star": "★",
    "keyboard_range": "RANGE", "fader": "FADE", "octave_up": "+", "octave_down": "−",
    "osc3_control": "KEY TRACK", "standalone.typing": "TYPE",
    "exp.response": "VELOCITY RESPONSE", "exp.modulates": "MODULATES",
    "preset_list.update_status": "UPDATE STATUS",
    "cutoff": "CUTOFF", "contour_amount": "ENV AMOUNT", "filter_mode": "MODE",
    "filter_poles": "POLES", "keyboard_control_1": "KEY TRACK 1", "keyboard_control_2": "KEY TRACK 2",
    "mod_mix": "MOD MIX", "volume": "VOLUME", "a440": "A–440",
    **{f"{prefix}_{state}": state.upper() for prefix in ("filter", "loudness")
       for state in ("attack", "decay", "sustain")},
    **{f"osc{n}_{part}": text for n in range(1, 4)
       for part, text in (("frequency", "FREQ"), ("waveform", "WAVE"),
                          ("range", "RANGE"), ("volume", "LEVEL"), ("on", "ON"),
                          ("timed", "TIMED"), ("shape_mod", "MOD"))},
}


def caption(c):
    i = c["id"]
    text = "⋯" if i.endswith(".menu") else CAPS.get(i, c["label"].split(" (")[0])
    return re.sub(r"^(?:LFO [1-4] )", "", text)


def component(c, active=False, value="", state=""):
    """An elevation silhouette with separately authored state marks."""
    i, k = c["id"], c["kind"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    w, h = r-l, b-t
    if k in ("display", "field"):
        result = glass(c["hit"])
        if not active or not value:
            return result
        if i in SEVEN_IDS or i.endswith(".readout"):
            return result + seven(value, c["hit"])
        if (i in DOT_IDS or i.endswith((".modulates", ".name"))):
            return result + dots(value, c["hit"], min(5, h/10))
        return result + legend(value, x, y, 26, PHOSPHOR, inside=c["hit"])
    if k in ("knob", "selector"):
        q = min(w, h)*.39
        angles = DETENTS if k == "selector" else tuple(range(-150, 151, 30))
        if i in {"filter_mode", "filter_poles"}:
            angles = DETENTS[1:-1]
        result = "".join(path(f"M{x} {y-q-12}v{5 if j%2 else 8}", "#625f49", 2.5 if j%2 else 3,
                              attrs=f'transform="rotate({a:.2f} {x} {y})"')
                         for j, a in enumerate(angles))
        result += disk(x, y+4, q+3, "#55513b")
        if active:
            result += disk(x, y, q, "url(#cap)", "#222a21", 3)
            result += disk(x, y, q*.76, "none", "#77796a", 2)
            for j in range(20):
                hdir = j*math.tau/20
                result += disk(x+q*.87*math.cos(hdir), y+q*.87*math.sin(hdir), 2, "#252c24")
            angle = {"left": angles[0], "middle": angles[(len(angles)-1)//2],
                     "right": angles[-1]}.get(state, angles[2])
            result += path(f"M{x} {y-q*.59}v{q*.38}", PAPER, 6,
                           attrs=f'transform="rotate({angle} {x} {y})"')
        return result
    if k == "wheel":
        result = rect(l+5, t+6, w-10, h-12, "#151a16", 17, "#514f3d", 4)
        if not active:
            return result
        result += rect(l+12, t+14, w-24, h-28, "url(#rubber)", 22)
        travel = {"left": -40, "right": 40}.get(state, 0)
        return result + "".join(path(f"M{l+22} {yy}h{w-44}", "#1c221c", 5)
                                for yy in range(int(y-60+travel), int(y+61+travel), 12))
    if k == "jack":
        radius = min(w, h)*.34
        result = disk(x, y, radius+6, "#292d25")
        if active:
            result += disk(x, y, radius, "url(#metal)", "#bcc0ae", 2)
            result += disk(x, y, radius*.52, "#111713")
        return result
    if k == "lamp":
        if i == "quality_indicator":
            result = disk(x, y, 46, "#454d3b", "#665e43", 4)
            result += disk(x, y, 37, "#182019", "#807354", 2)
            if active and state == "LO":
                result += disk(x, y, 27, "none", "#bc9c65", 4)
                result += path(f"M{x-22} {y}h44 M{x} {y-22}v44", "#bc9c65", 3)
                result += disk(x+8, y+12, 11, "#b19b6c", "#73603e", 2)
            if active and state == "HI":
                result += disk(x, y, 24, "#6e5030", "#b29c66", 3)
                result += path(f"M{x-10} {y+4}q9-20 19 0 l-9 8z", AMBER, 6)
            if active and state == "ULTRA":
                result += disk(x, y, 25, "#314d41", "#b29c66", 3)
                result += path(f"M{x-13} {y+14}l14-12-6-4 16-14 -3 11 10 1-18 19", PHOSPHOR, 3)
            return result
        radius = min(w, h)*.32
        color = {"off": "#526147", "dim": "#7a6541", "mid": "#c98a40", "bright": AMBER}.get(
            state or ("dim" if active else "off"), "#526147")
        if i == "power_lamp" and active:
            color = {"off": "#526147", "dim": "#617755", "mid": "#7fa576", "bright": PHOSPHOR}.get(state, PHOSPHOR)
        return (disk(x, y, radius+min(4, radius*.35), "#282d23")
                + disk(x, y, radius, color) + disk(x-radius*.2, y-radius*.42, radius*.21, "#c8c6a3"))
    if k == "toggle":
        radius = min(w, h)*.2
        result = disk(x, y, radius+4, "#4d5043")
        if active:
            end = {"left": -1, "right": 1}.get(state, 0)
            dx, dy = (end*20, -7) if i != "quality" else (-7, end*24)
            result += disk(x, y, radius, "url(#metal)")
            result += path(f"M{x} {y}l{dx} {dy-8}", "#4e5146", 15)
            result += disk(x+dx, y+dy-8, 8, YELLOW, "#4e5146", 2)
        return result
    if k == "grip":
        return "".join(path(f"M{r-d} {b-8}L{r-8} {b-d}", "#a6a285", 4) for d in (20, 31, 42))
    # Route and text overlays have their own active view. Unselected keys use neutral plastic.
    if k == "row":
        result = box(c["hit"], "#313b31", 7, "#52604d", 2)
        return result + legend(caption(c), l+16, y, 25, PAPER, align="left", inside=c["hit"])
    vertical = i in {"power", "noise_type", "osc3_control"}
    if k == "switch":
        cw, ch = min(w-7, 116), min(h-7, 115)
        cl, ct = x-cw/2, y-ch/2
        result = rect(cl, ct, cw, ch, "#35382a", 7)
        if active:
            tilt = state in {"on", "pressed"}
            offx, offy = (0, 7) if vertical else (7, 0)
            if tilt:
                offx, offy = -offx, -offy
            result += rect(cl+5+offx/2, ct+5+offy/2, cw-10, ch-10,
                           YELLOW if i == "power" else "#d2c9a4", 5)
            result += disk(x+offx*2, y+offy*2, 4.5, INK)
        return result
    selected = active and state == "selected"
    inset = 3 if h < 45 else 5
    hw = min(w-2*inset, 147) if i.endswith(("_timed", "_shape_mod", "_mono", "_on")) else w-2*inset
    face = around(x, y, hw, h-2*inset)
    result = box(face, YELLOW if selected else "#32372c", 7, "#7a7962", 2)
    if active:
        drop = 3 if state == "pressed" else 0
        result += rect(face[0]+4, face[1]+3+drop, hw-8, h-2*inset-10-drop,
                       YELLOW if selected else "url(#cap)", 5)
    result += legend(caption(c), x, y, 21 if w < 114 else 24, INK if selected else PAPER, inside=face)
    return result


def shell(fold=False):
    height = FOLD if fold else HEIGHT
    out = [rect(0, 0, WIDTH, height, DARK, 18)]
    out += [rect(17, 12, WIDTH-34, 107, "#333a32", 12, "#666854", 3),
            rect(34, 123, WIDTH-68, 11, "#7e6c42", 3),
            rect(58, 125, WIDTH-116, 4, "#f1d793", 2),
            rect(22, 144, WIDTH-44, 766, "#5c5845", 14)]
    out.extend(screw(x, y) for x in (34, 3074) for y in (32, 897))
    if not fold:
        out += [rect(22, FOLD, WIDTH-44, HEIGHT-FOLD-16, "#343c32", 10, "#6e6851", 3)]
    return "".join(out)


def conduit(d, chalk=True):
    result = path(d, "#232b24", 23) + path(d, "#555a47", 15)
    if chalk:
        result += path(d, "#e2bd61", 4.4, attrs='marker-end="url(#pointer)"')
    return result


def upper(active):
    out = [legend("CA–72", 2265, 63, 60, PAPER, align="left"),
           legend("FREIGHTER AUDIO CONSOLE", 2460, 63, 31, PAPER, align="left")]
    for left, right, title in BAYS:
        out += [rect(left, 149, right-left, 752, "url(#ivory)", 12, "#5a5641", 3.5),
                rect(left+2, 151, right-left-4, 748, "url(#grain)", 12),
                rect(left+10, 157, 23, 56, "url(#hazard)", 5),
                legend(title, left+48, 187, 35, INK, align="left")]
    out += [rect(2576, 525, 477, 352, "#dbb54f", 10, "#936f33", 3),
            rect(2580, 529, 469, 344, "url(#grain)", 9),
            conduit("M95 246H1378"), conduit("M1395 246H2040"), conduit("M2057 246H2538"),
            conduit("M2555 246H3016"),
            path("M2523 229Q2523 216 2509 216H1458 M1212 216h-48q-15 0-15 18", "#595644", 4,
                 attrs='stroke-dasharray="11 8"'),
            path("M1560 214H1438 M1226 214h-63q-15 0-15 20", "#6e5b2d", 3.5),
            legend("VOICE FEEDBACK RETURN", 1340, 216, 21),
            path("M1133 689V246 M1102 355h31 M1102 531h31 M1102 689h31 M1146 355h-13 M1146 531h-13",
                 "#82764e", 3.5),
            disk(1133, 246, 7, "#e2bd61"),
            path("M1490 429H1954 M1490 611H1954 M2090 529H2507", "#777451", 2.5),
            path("M1975 660h28V297l-23-19", "#716848", 3, attrs='stroke-dasharray="9 8"'),
            path("M2506 561V283l-27-29", "#716848", 3, attrs='stroke-dasharray="9 8"'),
            path("M2290 326v-59", "#716848", 3, attrs='stroke-dasharray="9 8"'),
            legend("FILTER CONTOUR", 1734, 642, 26), legend("LOUDNESS CONTOUR", 2310, 552, 26)]
    for n, y in enumerate((355, 520, 685), 1):
        out.append(legend(f"OSC {n}", 70, y-57, 28, align="left"))
    for name, x, y in (("OSC 1", 1002, 280), ("OSC 2", 1257, 280),
                       ("OSC 3", 1002, 463), ("NOISE", 1257, 463), ("EXT IN", 1002, 637)):
        out.append(legend(name, x, y, 26))
    for y in (436, 602, 769):
        out.append(path(f"M56 {y}H807", "#92876b", 2))
    out += [path("M557 750h75v39 M674 802h32 M810 824h24V534", "#86784d", 3,
                 attrs='stroke-dasharray="9 7"'),
            legend("MOD BUS", 703, 789, 23),
            legend("KILL GAIN BEFORE SERVICE", 2267, 865, 26),
            rect(2569, 885, 491, 13, "url(#hazard)", 6),
            legend("SERVICE ISOLATOR", 2720, 813, 26)]
    for c in SURFACES["upper"]:
        i = c["id"]
        if i == "phones" or ("_timed" in i or "_shape_mod" in i):
            continue
        x, y = c["pos"]
        label = caption(c)
        if c["kind"] in ("knob", "selector"):
            out.append(legend(label, x, c["hit"][3]+16, 25))
        elif i == "quality_indicator":
            out.append(legend("STATUS", x-33, 707, 25))
        elif i not in {"power", "power_lamp", "osc_mod", "noise_type"} and c["kind"] in ("switch", "toggle", "lamp"):
            label_y = c["hit"][3]+15
            out.append(legend(label, x, label_y, 25))
        elif i in {"power", "power_lamp"}:
            out.append(legend("POWER" if i == "power" else "PILOT", x, 735, 24))
        elif i == "osc_mod":
            out.append(legend("OSC MOD", x, 875, 24))
        elif i == "noise_type":
            out.append(legend("WHITE / PINK", x-11, 801, 22))
        if i == "osc3_control":
            out[-1] = legend("OSC 3 CTRL", x+1, 897, 21)
            CAPTIONS.pop(-2)
        if i == "quality":
            CAPTIONS.pop()
            out[-1] = legend("QUALITY", x, 560, 26)
            out.extend(legend(state, sx, sy, 20) for state, sx, sy in
                       [("ULTRA", x, 606), ("HI", x-41, y), ("LO", x, 690)])
        value = "HI" if i == "quality_indicator" else ""
        state = {"osc1_on": "on", "osc2_on": "on", "main_output": "on",
                 "power": "on", "quality_indicator": "HI"}.get(i, "")
        out.append(scene(c, component(c, active, value, state)))
    return "".join(out)


def keyboard(pressed=()):
    keys = [c for c in SURFACES["keys"] if c["kind"].endswith("_key")]
    whites = [c for c in keys if c["kind"] == "white_key"]
    blacks = [c for c in keys if c["kind"] == "black_key"]
    shapes = {c["id"]: [c["hit"]] for c in blacks}
    out = [rect(399, 1095, 2656, 630, "#141b16", 8, "#77795f", 4)]
    for c in whites:
        x0, y0, x1, y1 = c["hit"]
        notch = blacks[0]["hit"][3]+5
        left = max((k["hit"][2]+3 for k in blacks if k["hit"][0] < x0 < k["hit"][2]), default=x0)
        right = min((k["hit"][0]-3 for k in blacks if k["hit"][0] < x1 < k["hit"][2]), default=x1)
        shapes[c["id"]] = [[left, y0, right, notch], [x0, notch, x1, y1]]
        drop = 10 if c["id"] in pressed else 0
        out.append(scene(c, path(f"M{left} {y0+drop}H{right}V{notch}H{x1}V{y1-3}H{x0}V{notch}H{left}Z",
                                 "#4b4a39", 2, "url(#ivory)")
                         + rect(x0+2, y1-21+drop, x1-x0-4, 17-drop, "#a69e80", 3)))
    for c in blacks:
        l, t, r, b = c["hit"]
        drop = 10 if c["id"] in pressed else 0
        out.append(scene(c, box([l, t+drop, r, b], "url(#cap)", 6, "#171e19", 2)
                         + rect(l+6, b-42+drop, r-l-12, 36-drop, "#191f19", 4)))
    for a, b in combinations(shapes, 2):
        for l, t, r, end in shapes[a]:
            for ll, tt, rr, ee in shapes[b]:
                assert min(r, rr) <= max(l, ll) or min(end, ee) <= max(t, tt), (a, b)
    for c in keys:
        x, y = c["pos"]
        assert any(l <= x < r and t <= y < b for l, t, r, b in shapes[c["id"]]), c
    return "".join(out)


VALUES = {
    "rail.name": "FREIGHTER BASS", "standalone.tempo": "120 BPM",
    "global.voices": "4", "global.drive": "0", "global.level": "0",
    "global.detune": "6", "global.entropy": "0", "global.width": "25", "global.inner": "0",
    "global.auto": "AUTO", "exp.input": "MPE", "exp.last": "VELOCITY 100",
    "pressure_mod.readout": "-25", "pressure_filter.readout": "-2.5",
    "timbre_mod.readout": "25", "timbre_filter.readout": "1.5",
    "velocity_curve.readout": "0.5",
    "exp.modulates": "FILTER", "arp_rate.readout": "16t", "arp_gate.readout": "50",
    "arp_swing.readout": "0", "arp_octaves.readout": "1", "keyboard_range": "F2 – C6",
    "fx.slot1.name": "EFFECT A", "fx.slot2.name": "EMPTY", "fx.slot3.name": "EMPTY",
    "fx.slot4.name": "EMPTY",
}
SELECTED = {"arp.up", "global.voice_mode.mono", "global.stereo_mode.scatter", "global.placement.even",
            "lfo1_on", "standalone.typing"}


def rail(active, page="global", effect=False):
    out = [rect(20, 925, WIDTH-40, FOLD-925, RAIL, 0, "#191f1b", 2),
           rect(30, 936, WIDTH-60, 4, "#b39b5b", 2),
           rect(30, 1025, WIDTH-60, 6, "#141b16", 2)]
    for c in SURFACES["rail"]:
        i = c["id"]
        if not effect:
            if i not in HOST_RAIL:
                continue
            l, t, r, b = HOST_RAIL[i]
            c = {**c, "hit": [l, t, r, b], "pos": [(l+r)/2, (t+b)/2]}
        selected = "selected" if i == f"rail.{page}" else ""
        out.append(scene(c, component(c, active, VALUES.get(i, ""), selected)))
    return "".join(out)


def dock(surface, active=True):
    out = []
    if surface == "keys":
        out.append(keyboard(("key.2", "key.3") if active else ()))
    if surface == "global":
        for x, title in ((451, "VOICING"), (1076, "STEREO FIELD"), (2510, "OUTPUT TRIM")):
            out.append(legend(title, x, 1077, 31, PAPER, align="left"))
        for x in (1040, 2380):
            out.append(rect(x, 1070, 14, 620, "url(#hazard)", 3))
    if surface == "macro":
        for n in range(6):
            x = 335+484*n
            out += [rect(x-211, 1080, 422, 615, "url(#ivory)", 10, "#70664d", 3),
                    rect(x-204, 1088, 408, 12, "url(#hazard)", 3),
                    legend(f"MACRO {n+1}", x, 1145, 33),
                    path(f"M{x} 1490v29", "#716848", 8)]
    if surface == "wheels":
        out += [rect(45, 1047, 325, 694, "url(#ivory)", 11, "#7e7559", 2),
                rect(57, 1137, 301, 5, "#8b815e", 2),
                rect(57, 1384, 301, 5, "#8b815e", 2),
                legend("VELOCITY", 203, 1401, 19)]
    if surface == "lfo":
        for n in range(4):
            x = 384+677*n
            out += [rect(x, 1050, 645, 704, RAIL, 9, "#7c785c", 2),
                    rect(x, 1050, 645, 12, "url(#hazard)", 4),
                    legend(f"LFO {n+1}", x+18, 1078, 24, PAPER, align="left")]
    if surface == "exp":
        out += [legend("PRESSURE / MODULATION", 686, 1100, 28, PAPER, align="left"),
                legend("TIMBRE / MODULATION", 1990, 1100, 28, PAPER, align="left"),
                legend("VELOCITY", 2020, 1370, 28, PAPER, align="left"),
                rect(1920, 1095, 15, 565, "url(#hazard)", 3),
                path("M675 1340H3035", "#808063", 3)]
    if surface == "arp":
        out += [rect(399, 1102, 2672, 545, RAIL, 12, "#766a4b", 3),
                rect(414, 1115, 2640, 14, "url(#hazard)", 4),
                legend("ARPEGGIATOR", 445, 1197, 42, PAPER, align="left")]
    for c in SURFACES[surface]:
        i, kind = c["id"], c["kind"]
        if kind.endswith("_key"):
            continue
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        value = VALUES.get(i, "")
        if i.endswith(".readout") and not value:
            value = "0"
        if i.startswith("macro") and i.endswith(".name"):
            value = f"MACRO {i[5]}"
        if i.endswith(".modulates") and not value:
            value = "CUTOFF" if i.startswith("lfo1") else ""
        state = "selected" if i in SELECTED else ""
        if i == "note_priority":
            out.append(legend("NOTE PRIORITY", 65, y, 20, align="left"))
        elif i in ("pitch_wheel", "mod_wheel"):
            out.append(legend("PITCH" if i == "pitch_wheel" else "MOD", x, b+13, 23))
        elif kind in ("knob", "selector", "toggle", "switch") and surface not in {"fx_pins", "macro"}:
            color = INK if surface == "wheels" else PAPER
            label = caption(c).replace(" MODULATION", " MOD").replace("DETUNE (DOUBLE)", "DETUNE")
            if surface == "lfo" and i.endswith("_mode"):
                label = "MODE"
            dy = 14 if surface != "lfo" else 12
            out.append(legend(label, x, t-dy, 23, color))
        elif i == "keyboard_range":
            out.append(legend("OCTAVE", l-87, y, 23, PAPER, align="right"))
        elif i.endswith(".readout") and surface in ("exp", "arp"):
            pass
        elif kind == "display" and surface in ("global", "exp") and i not in SEVEN_IDS:
            side = t-13
            out.append(legend(caption(c), x, side, 21, PAPER))
        body = component(c, active, value, state)
        if active and i == "exp.response":
            points = [(l+12+(r-l-24)*j/36, b-12-(b-t-24)*(.12+.88*(j/36)**(3**.5)))
                      for j in range(37)]
            body += path("M" + " L".join(f"{xx:.2f} {yy:.2f}" for xx, yy in points), PHOSPHOR, 3)
            body += disk(*points[25], 6, PHOSPHOR)
        if active and i.endswith(".scope"):
            fn = [math.sin, math.cos][int(i[3])%2]
            points = [(l+14+j*(r-l-28)/90, y+fn(j/90*math.tau*2)*(b-t)*.28) for j in range(91)]
            trace = " ".join(f"{x0:.1f},{y0:.1f}" for x0, y0 in points)
            body += f'<polyline points="{trace}" stroke="{PHOSPHOR}" stroke-width="4" fill="none"/>'
        out.append(scene(c, body))
    return "".join(out)


MODALS = {
    "fx_browser": "EFFECT BROWSER", "lfo_menu": "LFO WAVEFORM MENU",
    "midi_list": "MIDI ASSIGNMENTS", "modulation_overlay": "MODULATION OVERLAYS",
    "notices": "NOTICES", "parameter_menu": "CONTROL MENU",
    "preset_edit": "PRESET ACTIONS", "preset_list": "PRESET BROWSER ROWS",
    "presets": "PRESET BROWSER", "settings": "SETTINGS", "settings_submenu": "SETTINGS MENUS",
}


def drawers(surface):
    # Repeatable content is represented by one template for each role. The live row owners
    # will place instances, handle scroll/focus, and suppress the underlying panel's targets.
    out = [rect(40, 1052, 3028, 691, DARK, 14, "#81785c", 3),
           rect(49, 1061, 22, 674, "url(#hazard)", 5),
           legend(MODALS[surface], 105, 1080, 33, PAPER, align="left")]
    for c in SURFACES[surface]:
        out.append(scene(c, component(c)))
    return "".join(out)


def audio_modal(picker=False):
    out = [rect(0, 0, WIDTH, HEIGHT, "#131a158f"),
           rect(360, 155, 2380, 1480, DARK, 20, "#96906d", 6),
           rect(378, 167, 17, 1450, "url(#hazard)", 5),
           legend("AUDIO & MIDI", 420, 231, 48, PAPER, align="left")]
    values = {"output_device": "System default", "output_channels": "1 / 2",
              "external_input": "Disabled", "input_channels": "1 / 2",
              "sample_rate": "48 000 Hz", "buffer_size": "256 samples", "midi_inputs": "Automatic",
              "midi_channel": "Omni", "tempo": "120 BPM"}
    literals = {"audio_backend": "Choose a value or use Tab and Enter.",
                "tempo_source": "Tempo source  /  Local",
                "error": "Status  /  Device errors appear here"}
    for c in SURFACES["standalone_settings"]:
        i = c["id"].split(".")[-1]
        if i == "menu_choice":
            continue
        l, t, r, b = c["hit"]
        x, y = c["pos"]
        if i in values:
            body = (rect(l+42, t+2, r-l-59, b-t-6, "#2f382e", 7)
                    + rect(890, t+11, r-927, b-t-25, GLASS, 8)
                    + legend(caption(c), l+62, y, 31, PAPER, align="left")
                    + ("" if picker and i in {"output_channels", "external_input", "input_channels"} else
                       legend(values[i], 922, y, 32, PHOSPHOR, align="left"))
                    + path(f"M{r-72} {y-4}l14 9 14-9", "#b9b287", 3))
        elif i in literals:
            body = legend(literals[i], l+20, y, 29, PAPER, align="left", inside=c["hit"])
        else:
            c = {**c, "kind": "button", "label": {"cancel": "CANCEL", "apply_done": "DONE",
                                                       "refresh": "REFRESH"}[i]}
            body = component(c, True, state="selected" if i == "refresh" and not picker else "")
        out.append(scene(c, body))
    if picker:
        c = INDEX["standalone_settings.menu_choice"]
        l, t, r, _ = c["hit"]
        out += [scene(c, rect(l, t, r-l, 264, DARK, 10, "#987e4c", 4)
                 + "".join(rect(l+12, t+8+n*64, r-l-24, 55, "#475441", 5)
                           + legend(text, l+31, t+35+n*64, 30, PAPER, align="left")
                           for n, text in enumerate(("SYSTEM DEFAULT", "AUDIO INTERFACE", "BUILT-IN OUTPUT"))))]
    return "".join(out)


def routed():
    src = INDEX["lfo1_level"]["pos"]
    dst = INDEX["cutoff"]["pos"]
    x, y = src
    u, v = dst
    return (path(f"M{x} {y}C{x+70} 1370 {u-100} 1090 {u} {v}", "#10271c", 15)
            + path(f"M{x} {y}C{x+70} 1370 {u-100} 1090 {u} {v}", "#80b383", 9)
            + disk(x, y, 18, "url(#metal)", DARK, 4)
            + disk(u, v, 65, "none", "#98cf87", 6)
            + rect(1480, 275, 233, 36, GLASS, 5)
            + dots("LFO 1 +32%", [1480, 275, 1713, 311], 5))


def state_study():
    samples = [
        ("TUNING POT", "tune", ("left", "middle", "right")),
        ("RANGE SELECTOR", "osc1_range", ("left", "middle", "right")),
        ("MIXER ROCKER", "osc1_on", ("off", "pressed", "on")),
        ("QUALITY TOGGLE", "quality", ("left", "middle", "right")),
        ("TRANSPORT KEY", "rail.save", ("released", "pressed", "selected")),
        ("WHEEL", "pitch_wheel", ("left", "middle", "right")),
        ("ROUTING SOCKET", "lfo1_level", ("",)),
        ("OVERLOAD LENS", "overload", ("off", "dim", "mid", "bright")),
        ("PILOT LENS", "power_lamp", ("off", "dim", "mid", "bright")),
        ("VELOCITY LENS", "velocity_lamp.1", ("off", "dim", "mid", "bright")),
        ("QUALITY WELL", "quality_indicator", ("", "LO", "HI", "ULTRA")),
        ("CRT GLASS", "global.voices", ("",)),
        ("VALUE FIELD", "fx.slot1.pin1.value", ("",)),
        ("RESIZE GRIP", "resize_grip", ("",)),
    ]
    out = [rect(20, 20, 3068, 1735, "url(#ivory)", 15),
           legend("PARTS AND TRAVEL", 60, 63, 40, align="left")]
    for n, (name, i, states) in enumerate(samples):
        c = INDEX[i]
        x, y = 350+(n%4)*768, 320+(n//4)*363
        out += [rect(x-303, y-165, 706, 345, BONE, 10, "#9f916f", 3),
                legend(name, x-277, y-142, 29, align="left")]
        l, t, r, b = c["hit"]
        for j, state in enumerate(states):
            cx = x-186+j*166
            fake = {**c, "pos": [cx, y+10], "hit": around(cx, y+10, min(r-l, 146), b-t)}
            if i == "global.voices":
                fake["hit"] = around(cx+22, y+10, 156, b-t)
                fake["pos"] = [cx+22, y+10]
            out += [component(fake, True, "8" if i == "global.voices" else "", state),
                    legend((state or "STUDY").upper(), cx, y+153, 21)]
    return "".join(out)


def finish(name, width, body, view=(0, 0, WIDTH, HEIGHT)):
    x, y, w, h = view
    scale = width/w
    nearest = math.inf
    min_cap = math.inf
    diagnostics = []
    for name_a, bb, cap, limit in CAPTIONS:
        min_cap = min(min_cap, cap*scale)
        l, t, r, b = bb
        fit = limit or [x, y, x+w, y+h]
        if l < fit[0]+1 or t < fit[1]+1 or r > fit[2]-1 or b > fit[3]-1:
            diagnostics.append(f"{name_a!r} exceeds its caption space [{l:.1f} {t:.1f} {r:.1f} {b:.1f}]")
    for (name_a, a, cap, _), (name_b, b, cap_b, _) in combinations(CAPTIONS, 2):
        dx = max(0, a[0]-b[2], b[0]-a[2])
        dy = max(0, a[1]-b[3], b[1]-a[3])
        clearance = math.hypot(dx, dy) / min(cap, cap_b)
        nearest = min(nearest, clearance)
        if clearance < .5:
            diagnostics.append(f"{name_a!r} and {name_b!r} gap {clearance:.2f} cap heights")
    nearest_text = f"{nearest:.2f}" if nearest != math.inf else "n/a"
    REPORT.append(f"{name:30} {width:4} px  {len(CAPTIONS):3} captions  "
                  f"min cap {min_cap if CAPTIONS else 0:.2f} px  "
                  f"closest {nearest_text} cap heights  {len(diagnostics)} fit issues")
    REPORT.extend(f"  {d}" for d in diagnostics)
    CAPTIONS.clear()
    (DESIGN / "proofs" / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{round(h*scale)}" '
        f'viewBox="{x} {y} {w} {h}" role="img" aria-label="{name.replace("-", " ")}">'
        f'{DEFS}{body}</svg>\n')
    return not diagnostics


def run():
    results = []
    for name, width, crop, active in [
        ("default-host", DEFAULT, False, True),
        ("compact-host", DEFAULT, True, True),
        ("minimum-compact-host", COMPACT, True, True),
        ("layout-3840", 3840, False, True),
        ("static-plate-default", DEFAULT, False, False),
        ("static-plate-compact", DEFAULT, True, False),
    ]:
        out = shell(crop)+upper(active)+rail(active)
        if not crop:
            out += dock("wheels", active)+dock("global", active)
        else:
            c = {**INDEX["resize_grip"], "hit": [3064, FOLD-44, 3108, FOLD]}
            out += scene(c, component(c))
        if not crop:
            c = INDEX["resize_grip"]
            out += scene(c, component(c))
        results.append(finish(name, width, out, (0, 0, WIDTH, FOLD if crop else HEIGHT)))

    for name, drawing in [
        ("upper", lambda: shell(True)+upper(True)),
        ("rail", lambda: rail(True, effect=True)),
        ("window", lambda: scene(INDEX["resize_grip"], component(INDEX["resize_grip"]))),
    ]:
        view = {"upper": (0, 0, WIDTH, 925), "rail": (0, 925, WIDTH, 116),
                "window": (2998, 1665, 110, 110)}[name]
        results.append(finish(name, 110 if name == "window" else DEFAULT, drawing(), view))
    common = {"upper", "rail", "window"}
    for surface in SURFACES:
        if surface in common:
            continue
        if surface == "standalone":
            out = "".join(scene(c, component(c, True, VALUES.get(c["id"], ""))) for c in SURFACES[surface])
            out = shell()+upper(True)+rail(True, effect=True)+out+dock("wheels")+dock("global")
        elif surface == "standalone_settings":
            out = shell()+audio_modal()
        elif surface in MODALS:
            out = shell()+upper(True)+rail(True)+drawers(surface)
        else:
            show_fx = surface in {"fx", "fx_pins"}
            out = shell()+upper(True)+rail(True, surface if not show_fx else "fx", show_fx)
            out += dock(surface)
            if surface in ("global", "keys", "exp", "arp", "lfo", "fx", "fx_pins"):
                out += dock("wheels")
            if surface == "fx_pins":
                out += dock("fx")
        results.append(finish(surface, DEFAULT, out))

    static = shell()+upper(True)+rail(True, "lfo")+dock("lfo")+dock("wheels")
    results.append(finish("routing-active", DEFAULT, static+routed()))
    results.append(finish("audio-and-midi-picker", DEFAULT, shell()+audio_modal(True)))
    results.append(finish("parts-and-states", DEFAULT, state_study()))
    out = [rect(0, FOLD, WIDTH, HEIGHT-FOLD, DARK), keyboard(("key.2", "key.3")),
           legend("KEY TRAVEL   F2 RELEASED   F♯2 AND G2 DEPRESSED", 420, 1075, 34, PAPER, align="left")]
    results.append(finish("key-travel", DEFAULT, "".join(out), (0, FOLD, WIDTH, HEIGHT-FOLD)))
    c = INDEX["phones"]
    out = [rect(2580, 430, 450, 214, BONE, 10), legend("PHONES / DORMANT", 2611, 525, 30, align="left"),
           scene(c, component(c, True))]
    results.append(finish("dormant-phones", 450, "".join(out), (2580, 430, 450, 214)))
    study = []
    study += [legend("OSCILLATOR MODE CONTROLS", 58, 67, 39, PAPER, align="left"),
              legend("TIMED / RANGE LO", 58, 248, 25, PAPER, align="left"),
              legend("MOD / CONTINUOUS SHAPE", 680, 248, 25, PAPER, align="left")]
    for c in SURFACES["upper"]:
        i = c["id"]
        if i.endswith(("_timed", "_shape_mod")):
            study += [legend(f"OSC {i[3]}", c["pos"][0]+100, c["pos"][1]+42, 25, PAPER, align="left"),
                      scene(c, component(c, True, state="pressed"))]
    results.append(finish("conditional-oscillator-controls", DEFAULT, shell()+"".join(study)))
    print("\n".join(REPORT))
    return all(results)


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
