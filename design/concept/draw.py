"""CPU drawing of the Idle Foundry Forge concept. Replay from the repository root."""
import argparse
from collections import defaultdict
from functools import cache
from hashlib import sha256
import math
from pathlib import Path
import random
import re
import subprocess
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

from source_replay import ROOT, PANEL, PLUGIN, dialog_bounds, source_dialog

W, H, RAIL = 3108, 1775, 1041
INK, IVORY, AMBER = "#eee0cc", "#f2e5d1", "#ff9c52"
DB = tomllib.loads((ROOT / "design/controls.toml").read_text())
CONTROLS = {c["id"]: c for c in DB["controls"]}
SURFACES = defaultdict(list)
for control in DB["controls"]:
    SURFACES[control["surface"]].append(control)
FONT = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
GOTHIC, CMAP = FONT.getGlyphSet(), FONT.getBestCmap()
EM = FONT["head"].unitsPerEm

MATERIALS = """
<defs>
 <linearGradient id="steel" x2=".76" y2=".74"><stop stop-color="#3b4043"/><stop offset=".48" stop-color="#303436"/><stop offset="1" stop-color="#24282a"/></linearGradient>
 <linearGradient id="cast" x2=".64" y2=".85"><stop stop-color="#333638"/><stop offset=".42" stop-color="#222526"/><stop offset="1" stop-color="#151719"/></linearGradient>
 <linearGradient id="oxide" x2=".38" y2="1"><stop stop-color="#54606a"/><stop offset=".39" stop-color="#30383e"/><stop offset="1" stop-color="#161b20"/></linearGradient>
 <linearGradient id="cap" x2=".35" y2="1"><stop stop-color="#545d61"/><stop offset=".22" stop-color="#3e474b"/><stop offset=".81" stop-color="#262c30"/><stop offset="1" stop-color="#202529"/></linearGradient>
 <linearGradient id="blue" x2=".46" y2=".94"><stop stop-color="#8b7968"/><stop offset=".14" stop-color="#6e6a7c"/><stop offset=".29" stop-color="#4b6c87"/><stop offset=".61" stop-color="#394b5e"/><stop offset="1" stop-color="#252834"/></linearGradient>
 <linearGradient id="metal" x2=".38" y2="1"><stop stop-color="#b0b2ad"/><stop offset=".26" stop-color="#7d8587"/><stop offset=".68" stop-color="#465053"/><stop offset="1" stop-color="#808889"/></linearGradient>
 <linearGradient id="ivory" x2="0" y2="1"><stop stop-color="#bda98e"/><stop offset=".16" stop-color="#ede4cf"/><stop offset=".86" stop-color="#dcd2bc"/><stop offset="1" stop-color="#b5a893"/></linearGradient>
 <linearGradient id="glass" x2=".37" y2="1"><stop stop-color="#29282a"/><stop offset=".23" stop-color="#1a1b1c"/><stop offset="1" stop-color="#101214"/></linearGradient>
 <linearGradient id="seam" x2="0" y2="1"><stop stop-color="#101112" stop-opacity=".6"/><stop offset="1" stop-color="#101112" stop-opacity="0"/></linearGradient>
 <linearGradient id="runner" gradientUnits="userSpaceOnUse" x1="532" x2="2922" y1="180" y2="838">
   <stop stop-color="#814530"/><stop offset=".38" stop-color="#be6542"/><stop offset=".71" stop-color="#ee8e54"/><stop offset=".88" stop-color="#f7b175"/><stop offset="1" stop-color="#ffe0b2"/>
 </linearGradient>
 <radialGradient id="lamp" cx=".38" cy=".37" r=".72"><stop stop-color="#fff0b0"/><stop offset=".42" stop-color="#ffae47"/><stop offset="1" stop-color="#9d340d"/></radialGradient>
 <pattern id="mill" patternUnits="userSpaceOnUse" width="58" height="13">
   <path d="M0 2H58 M12 6H53 M0 6H7 M33 10H48" stroke="#ced0c7" stroke-width=".65" opacity=".095"/>
   <path d="M1 12H46 M0 7H23" stroke="#11181a" stroke-width=".75" opacity=".24"/>
 </pattern>
</defs>
"""


def rect(x, y, w, h, fill, radius=0, stroke="none", sw=0):
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius:g}"'
            f' fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>')


def circle(x, y, r, fill, stroke="none", sw=0):
    return (f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}"'
            f' stroke="{stroke}" stroke-width="{sw:g}"/>')


def path(d, fill="none", stroke="none", sw=0, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" {extra}/>'


@cache
def glyph(ch):
    item = GOTHIC[CMAP.get(ord(ch), CMAP[ord("?")])]
    outline, bounds = SVGPathPen(GOTHIC), BoundsPen(GOTHIC)
    item.draw(outline)
    item.draw(bounds)
    return outline.getCommands(), bounds.bounds, item.width


@cache
def lettering(word):
    pen, marks, boxes = 0, [], []
    for ch in word:
        d, bbox, advance = glyph(ch)
        if bbox:
            marks.append(path(d, extra=f'transform="translate({pen} 0)"'))
            l, b, r, t = bbox
            boxes.append((l + pen, b, r + pen, t))
        pen += advance
    l, b = (min(a[i] for a in boxes) for i in (0, 1))
    r, t = (max(a[i] for a in boxes) for i in (2, 3))
    return "".join(marks).replace('fill="none"', 'fill="inherit"'), (l, b, r, t)


class Sheet:
    def __init__(self):
        self.svg = []
        self.ink = []
        self.ids = set()

    def add(self, *items):
        self.svg.extend(items)

    def mark(self, *ids):
        self.ids.update(ids)

    def label(self, word, x, y, size=24, fill=INK, align="middle", lane=True):
        if not word.strip():
            return
        shapes, (l, b, r, t) = lettering(word)
        k = size / EM
        offset = l if align == "left" else (l + r) / 2
        dx, dy = x - offset * k, y + (b + t) / 2 * k
        self.add(f'<g fill="{fill}" transform="translate({dx:.5f} {dy:.5f}) scale({k:.8f} {-k:.8f})">{shapes}</g>')
        if lane:
            cap = (glyph("H")[1][3] - glyph("H")[1][1]) * k
            self.ink.append((word, dx + l*k, dy - t*k, dx + r*k, dy - b*k, cap))

    def coverage(self, minimum=0.5):
        closest = math.inf
        errors = []
        for i, (a, l, t, r, b, cap) in enumerate(self.ink):
            for z, ll, tt, rr, bb, size in self.ink[i+1:]:
                dx = max(l - rr, ll - r, 0)
                dy = max(t - bb, tt - b, 0)
                ratio = math.hypot(dx, dy) / max(cap, size)
                closest = min(ratio, closest)
                if ratio < minimum:
                    errors.append(f"{a} / {z} at ({l:.0f}, {t:.0f}) [{ratio:.2f} cap]")
        return closest, errors


def head(out, width, height, body):
    height_px = round(width * height / W)
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height_px}" '
                   f'viewBox="0 0 {W} {height}" preserveAspectRatio="none">'
                   + MATERIALS + "".join(body) + "</svg>")


@cache
def casting_grain():
    rng = random.Random(72)
    pits = []
    for _ in range(580):
        x, y = (rng.uniform(0, 104) for _ in range(2))
        r = rng.uniform(.26, 1.05)
        pits.append(circle(x-.37, y-.42, r, rng.choice(("#363939", "#404342", "#494a47"))))
        pits.append(circle(x, y, r, rng.choice(("#202223", "#1d2020", "#191c1d"))))
    return '<defs><pattern id="pits" patternUnits="userSpaceOnUse" width="104" height="104">' + "".join(pits) + '</pattern></defs>'


def steel_bed(s, x, y, w, h):
    s.add(rect(x, y, w, h, "url(#steel)", 10, "#181b1c", 3),
          rect(x+2, y+2, w-4, h-4, "url(#mill)", 8),
          path(f"M{x+10} {y+2}H{x+w-10}", stroke="#737a7a", sw=1.25),
          path(f"M{x+10} {y+h-2}H{x+w-10}", stroke="#1b1d1d", sw=1.8))


def cabinet(s, expanded=True):
    height = H if expanded else RAIL
    s.add(casting_grain(),
          rect(0, 0, W, height, "#0d0f10"),
          rect(5, 5, W-10, height-10, "url(#cast)", 23, "#555955", 2),
          rect(7, 7, W-14, height-14, "url(#pits)", 21),
          rect(18, 131, W-36, 789, "url(#cast)", 17, "#0e1011", 4),
          rect(20, 133, W-40, 785, "url(#pits)", 15),
          path("M36 135H3072 M36 916H3072 M20 928H3088", stroke="#626663", sw=1.5),
          rect(17, 936, W-34, 103, "url(#cast)", 8, "#4d514e", 1.5),
          rect(19, 938, W-38, 99, "url(#pits)", 7))
    # Broad beds are inset into one casting at the same Z.
    for x, y, w, h in ((33,207,478,620), (518,219,611,608), (1136,207,682,620),
                       (1829,207,159,620), (2009,207,562,349), (2009,616,538,211),
                       (2582,207,353,620), (2946,177,128,650)):
        steel_bed(s, x, y, w, h)
    if expanded:
        steel_bed(s, 17, RAIL, 351, H-RAIL-10)
        steel_bed(s, 378, RAIL, W-395, H-RAIL-10)
        s.add(rect(17, RAIL, W-34, 16, "url(#seam)"))
    for x in (155.4, 1087.8, 2020.2, 2952.6):
        s.add(circle(x, 108, 8, "#141618"), circle(x, 107, 6.75, "url(#metal)", "#16191a", 1),
              path(f"M{x-4} 110 l8 -6", stroke="#26292a", sw=1.8))
    s.add(rect(2578, 24, 261, 82, "url(#steel)", 8, "#535959", 2),
          rect(2580, 26, 257, 78, "url(#mill)", 7))
    s.label("CA-72", 2708.5, 51, 32, IVORY)
    s.label("IDLE FOUNDRY", 2708.5, 84, 17, IVORY)
    s.label("IDLE FOUNDRY FORGE", 1554, 62, 46, IVORY)


def runner(d):
    bevel = 'stroke-linejoin="round" stroke-linecap="round"'
    return (path(d, stroke="#51534f", sw=18, extra=bevel)
            + path(d, stroke="#100f0f", sw=14, extra=bevel)
            + path(d, stroke="url(#runner)", sw=5.5, extra=bevel))


def route(s):
    for x, label in ((257, "PERFORMANCE"), (820, "OSCILLATORS"), (1490, "MIXER"),
                     (2286, "LADDER FILTER"), (2770, "MAIN OUT"), (3023, "QUALITY")):
        s.label(label, x, 157, 25 if label != "QUALITY" else 20)
    # Main runner descends between the filter's selectors and its envelope plate.
    s.add(runner("M532 181 H1986 Q1998 181 1998 194 V574 Q1998 598 2020 598 H2537 "
                 "Q2557 598 2557 617 V815 Q2557 840 2582 840 H2917"))
    for x, y, fill in ((1126,181,"#b35e3d"), (1812,181,"#d8794a"), (2496,598,"#ee965d"), (2800,840,"#ffcb98")):
        s.add(path(f"M{x-7} {y-7}L{x+9} {y}L{x-7} {y+7}Z", fill))
    s.add(path("M1991 352L1998 366L2005 352Z", "#db8453"))
    s.label("VCA · LOUDNESS CONTOUR", 2286, 575, 23)
    s.label("FILTER CONTOUR", 2281, 377, 21)
    s.label("EXTERNAL PREAMP", 1617, 259, 21)
    # The return does not pass through the main-volume or output controls.
    trace = "M2557 795 H2537V875H1698 Q1687 875 1687 862V444H1667"
    s.add(path(trace, stroke="#b97f62", sw=2.7,
               extra='stroke-linejoin="round" stroke-dasharray="8 7"'),
          path("M1679 439L1667 444L1679 449Z", "#c18466"))
    s.label("VCA FEEDBACK RETURN TO EXTERNAL PREAMP", 2140, 897, 20, "#d1a98e")
    # The polished lip is a recess in the output bed, with no socket or target.
    s.add(path("M2880 836Q2897 821 2916 821H2930Q2940 840 2930 859H2916Q2897 859 2880 844Z",
               "url(#metal)", "#22292a", 2),
          path("M2889 840Q2903 829 2919 829H2925Q2930 840 2925 851H2919Q2903 851 2889 840Z",
               "#272b2b", "#b8b2a6", 1.5),
          path("M2874 840H2923", stroke="#ffd4aa", sw=4,
               extra='stroke-linecap="round"'))


@cache
def glyph_tables():
    from source_replay import plugin_kit_materials
    lib, revision = plugin_kit_materials()
    print(f"plugin-kit dot glyph revision: {revision}", flush=True)
    ascii_table = lib.split("const ASCII:", 1)[1].split("\n    ];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9A-Fa-f]+,?\s*){7})\]", ascii_table)
    assert len(rows) == 95, len(rows)
    dot_table = {chr(32+i): [int(a, 16) for a in row.split(",") if a.strip()] for i, row in enumerate(rows)}
    descenders = lib.split("const DESCENDING:", 1)[1].split("\n    ];", 1)[0]
    for ch, row in re.findall(r"\('([a-z])', \[([^\]]+)\]", descenders):
        dot_table[ch] = [int(a, 16) for a in row.split(",")]
    signs = (PANEL / "presets.rs").read_text()
    for ident, key in (("STAR", "★"), ("UP", "▲"), ("DOWN", "▼")):
        hit = re.search(rf"const {ident}: \[u8; 7\] = \[([^\]]+)\]", signs)
        dot_table[key] = [int(a, 16) for a in hit[1].split(",")]
    worn = (PANEL / "strip/worn.rs").read_text()
    digit_table = dict(re.findall(r"""\('([^']+)', "([a-g]*)"\)""", worn.split("const SEGS:", 1)[1].split("\n    ];", 1)[0]))
    assert len(digit_table) == 18
    return dot_table, digit_table, sha256(lib.encode()).hexdigest()


def dots(text, x, y, pitch):
    table, _, _ = glyph_tables()
    occupied = [(6*i+col, row) for i, ch in enumerate(text)
                for row, bits in enumerate(table.get(ch, table["?"]))
                for col in range(5) if bits & (1 << (4-col))]
    if not occupied:
        return ""
    mx, my = ((min(a[i] for a in occupied) + max(a[i] for a in occupied))/2 for i in (0, 1))
    return "".join(circle(x+(col-mx)*pitch, y+(row-my)*pitch, pitch*.336, AMBER) for col, row in occupied)


def digits(text, x, y, w, cells=3):
    # Source dimensions and slant from strip::worn::seven.
    _, table, _ = glyph_tables()
    pitch, ch = 44, 84*.64
    cw, t = pitch*.68, pitch*.19
    hx, a, b, c, d = t/2+1.3, t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
    positions = dict(zip("agdfbec", (
        (hx, 0, cw-2*hx, t), (hx, ch/2-t/2, cw-2*hx, t), (hx, ch-t, cw-2*hx, t),
        (0, a, t, b-a), (cw-t, a, t, b-a), (0, c, t, d-c), (cw-t, c, t, d-c))))
    entries = []
    for char in text:
        if char == "." and entries:
            entries[-1][1] = True
        else:
            entries.append([char, False])
    entries = ([[" ", False]]*cells + entries)[-cells:]
    result = []
    for i, (char, point) in enumerate(entries):
        tx = x+w/2-12-pitch*(cells-i)+(pitch-cw)/2
        result.append(f'<g transform="translate({tx:g} {y-ch/2:g}) skewX(-7)">')
        result.extend(rect(*bounds, AMBER if seg in table.get(char, "") else "#3b2c23", t/2)
                      for seg, bounds in positions.items())
        result.append(circle(cw+4.5, ch-3, t*.55, AMBER if point else "#3b2c23"))
        result.append("</g>")
    return "".join(result)


def glass(s, x, y, w, h, value="", mode="dots", pitch=4, cells=3):
    s.add(rect(x-w/2, y-h/2, w, h, "url(#glass)", min(10,h/4), "#676d68", 2))
    if mode == "segments":
        s.add(digits(value, x, y, w, cells))
    elif value and mode == "dots":
        s.add(dots(value, x, y, min(pitch, (w-14)/(6*len(value)))))
    elif mode == "scope":
        s.add(path(f"M{x-w/2+12} {y}H{x+w/2-12}", stroke="#735443", sw=1.5))


def cap(s, x, y, w, h, text="", state="", size=22):
    dw = 4 if state == "pressed" else 0
    face = "#4e453e" if state in ("selected", "focus") else "url(#cap)"
    edge = "#f1a758" if state == "focus" else "#495358"
    s.add(rect(x-w/2, y-h/2, w, h, "#151819", 9, "#5c6467", 1.7),
          rect(x-w/2+3+dw, y-h/2+2+dw, w-6-2*dw, h-7-dw, face, 7, edge, 1.5))
    if text:
        s.label(text, x, y-1+dw, size, IVORY if state != "disabled" else "#a68c75")


def knob(s, x, y, r, angle=None, selector=False):
    if selector:
        turns = ()  # Selector marks are drawn from the source legend set.
    else:
        turns = range(0, 301, 30)
    for a in turns:
        theta = math.radians(a+120)
        r1, r2 = r+3, r+8
        s.add(path(f"M{x+math.cos(theta)*r1:.2f} {y+math.sin(theta)*r1:.2f}"
                   f"L{x+math.cos(theta)*r2:.2f} {y+math.sin(theta)*r2:.2f}",
                   stroke="#c1a58a", sw=1.8))
    s.add(circle(x+3, y+6, r, "#202326"),
          circle(x, y, r, "url(#oxide)", "#141719", 2),
          circle(x, y, r*.78, "url(#cap)", "#606869", 1.6))
    # The steel hub has broad scallops. Both rings share the stock pivot.
    s.add(f'<g transform="rotate({angle or 0:g} {x:g} {y:g})">')
    for a in range(0, 360, 45):
        theta = math.radians(a)
        s.add(circle(x+r*.75*math.sin(theta), y-r*.75*math.cos(theta),
                     r*.12, "#252b2d", "#565e61", .8))
    s.add(circle(x, y, r*.55, "url(#metal)", "#2c3335", 1.4))
    s.add(circle(x, y, r*.49, "url(#mill)"))
    if angle is not None:
        s.add(path(f"M{x:g} {y-r*.87:g}v{r*.32:g}", stroke="#f9dfb1", sw=4,
                   extra='stroke-linecap="round"'))
    s.add("</g>")


UPPER_LABELS = {
    "osc_mod": "OSC MOD", "mod_mix": "MOD MIX", "osc3_control": "OSC 3 CONTROL",
    "filter_poles": "POLES", "filter_mode": "MODE", "cutoff": "CUTOFF", "contour_amount": "CONTOUR",
    "ext_on": "EXT ON", "ext_volume": "EXT LEVEL", "noise_volume": "NOISE LEVEL",
    "noise_type": "", "loudness_attack": "ATTACK", "loudness_decay": "DECAY",
    "loudness_sustain": "SUSTAIN", "filter_attack": "ATTACK", "filter_decay": "DECAY",
    "filter_sustain": "SUSTAIN", "keyboard_control_1": "KEY TRACK 1", "keyboard_control_2": "KEY TRACK 2",
    "main_output": "MAIN OUTPUT", "volume": "VOLUME", "feedback": "FEEDBACK", "quality": "",
    "filter_mod": "FILTER MOD", "note_priority": "NOTE PRIORITY", "power_lamp": "POWER", "power": "", "quality_indicator": "",
}
for n in range(1, 4):
    UPPER_LABELS.update({f"osc{n}_{k}": v for k, v in
                         dict(range=f"{n} RANGE", waveform="WAVE", frequency="FREQUENCY",
                              volume=f"{n} LEVEL", on=f"OSC {n} ON", timed="TIMED", shape_mod="MOD").items()})


@cache
def selector_source():
    rust = (PANEL/"art.rs").read_text()
    paths = dict(re.findall(r'^const (\w+): &str = "(M [^"]+)";', rust, re.M))
    groups = {}
    for name in ("RANGES", "POLES", "MODES", "WAVES12", "WAVES3", "WAVES3_CONTINUOUS"):
        array = re.search(rf"const {name}: \[&str; 6\] = \[([^\]]+)\]", rust)[1]
        groups[name] = [paths.get(v.strip(),v.strip().strip('"')) for v in array.split(",")]
    return groups


def selector_print(s, ident, x, y, continuous=False):
    if ident.endswith("_range"):
        name = "RANGES"
    elif ident == "filter_poles":
        name = "POLES"
    elif ident == "filter_mode":
        name = "MODES"
    elif ident == "osc3_waveform":
        name = "WAVES3_CONTINUOUS" if continuous else "WAVES3"
    elif ident.endswith("_waveform"):
        name = "WAVES12"
    else:
        return
    small = name in ("POLES","MODES")
    for angle, word in zip((-83.75,-50.25,-16.75,16.75,50.25,83.75), selector_source()[name]):
        if not word:
            continue
        theta = math.radians(angle)
        ux,uy = math.sin(theta),-math.cos(theta)
        k = .75 if small else 1
        p1,p2 = 61*k,70*k
        radius = 89-70*(1-k)
        if word.startswith("M "):
            # Source path clearance uses the ink's stroked box against the tick.
            from fontTools.svgLib.path import parse_path
            b = BoundsPen(None)
            parse_path(word,b)
            left,top,right,bottom = [v*.75 for v in b.bounds]
            left,top,right,bottom = left-1.5,top-1.5,right+1.5,bottom+1.5
        else:
            advance = sum(glyph(ch)[2] for ch in word)*15/EM*1.09
            top = 15*(.36-FONT["hhea"].ascent/EM)-.35
            bottom = 15*(.36-FONT["hhea"].descent/EM)+.35
            left,right = -advance/2-.35, advance/2+.35
        while radius < 109-70*(1-k):
            dx,dy = ux*(70-radius-70*(1-k)),uy*(70-radius-70*(1-k))
            if math.hypot(max(left-dx,0,dx-right),max(top-dy,0,dy-bottom)) >= 8.5:
                break
            radius += .5
        xx,yy = x+radius*ux,y+radius*uy
        s.add(path(f"M{x+p1*ux:.2f} {y+p1*uy:.2f}L{x+p2*ux:.2f} {y+p2*uy:.2f}",stroke=INK,sw=2.8))
        if word.startswith("M "):
            s.add(path(word,stroke=INK,sw=3.6,extra=f'transform="translate({xx:.3f} {yy:.3f}) scale(.75)" '
                       'stroke-linecap="round" stroke-linejoin="round"'))
        else:
            s.label(word,xx,yy,15)
    if continuous:
        s.add(path(f"M{x-61:g} {y-6:g} A61 61 0 0 1 {x+61:g} {y-6:g}",stroke=INK,sw=1.7))


@cache
def quarter_note():
    # The stock TIMED sign uses GNU FreeSerif's quarter note, scaled by notehead height.
    font = TTFont(ROOT / "third_party/gnu-freefont/FreeSerif-notes.otf")
    shapes = font.getGlyphSet()
    glyph = shapes[font.getBestCmap()[0x1D15F]]
    outline, bounds = SVGPathPen(shapes), BoundsPen(shapes)
    glyph.draw(outline)
    glyph.draw(bounds)
    return outline.getCommands(), bounds.bounds


def oscillator_key(s, ident, x, y, state):
    cap(s,x,y,60,24,state=state)
    if ident.endswith("_shape_mod"):
        s.label("MOD",x+61,y,19)
        return
    d, (l,b,r,t) = quarter_note()
    k = 7/200
    tx, ty = x+39-l*k, y+(b+t)/2*k
    s.add(path(d,INK,INK,.45/k,extra=f'transform="translate({tx:g} {ty:g}) scale({k} {-k})"'))


def control(s, c, state="", value="", static=False, hardware_study=False):
    ident, kind = c["id"], c["kind"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    w, h = r-l, b-t
    word = UPPER_LABELS.get(ident, c["label"])
    if c["surface"] == "lfo":
        word = re.sub(r"^LFO [1-4] ", "", word).split(" (")[0]
    if c["surface"] == "fx_pins":
        word = "…" if ident.endswith(".menu") else ""
    if ident == "double":
        word = "DETUNE"
    word = {"octave_down": "−", "octave_up": "+", "rail.prev": "‹",
            "rail.next": "›", "rail.star": "★", "rail.settings": "SET"}.get(ident, word)
    s.mark(ident)
    if hardware_study:
        word = ""
    fixed_jack = c["states"] == ["inactive"] and kind == "jack"
    hardware = not static or fixed_jack
    if kind in ("knob", "selector"):
        radius = min(w, h)*(.35 if c["surface"] != "fx_pins" else .39)
        if hardware:
            if state == "disabled":
                s.add('<g opacity=".48">')
            turn = {"minimum": -150, "maximum": 150, "detent": 16.75, "live": -16.75 if kind == "selector" else -25,
                    "lo":-83.75, "continuous":-38}.get(state)
            knob(s, x, y, radius, turn, kind == "selector")
            if state == "disabled":
                s.add("</g>")
        if kind == "selector" and not hardware_study:
            selector_print(s, ident,x,y,state == "continuous")
        if word:
            label_y = y-radius-28
            if kind == "selector":
                label_y = y+radius+16 if c["surface"] == "upper" else y-radius-64
            s.label(word,x,label_y,21 if c["surface"] == "upper" else 24)
    elif kind in ("button", "tab", "switch", "toggle"):
        if kind in ("switch", "toggle"):
            if hardware:
                if state == "disabled":
                    s.add('<g opacity=".5">')
                draw_size = {"quality": (50,80.83), "note_priority": (80.83,50), "power": (46,124)}
                cap(s,x,y,*draw_size.get(ident,(w-14,h-8)),state=state)
                if kind == "toggle":
                    dx = 0 if w < h else {"down": 14, "up": -14}.get(state, 0)
                    dy = 0 if w >= h else {"down": 22, "up": -22}.get(state, 0)
                    s.add(circle(x+dx, y+dy+3, 15, "#15100e"),
                          circle(x+dx, y+dy, 13, "url(#blue)", "#191e24", 2))
                else:
                    offset = 6 if state == "pressed" else 0
                    s.add(rect(x-w*.34+offset, y-h*.33+offset, w*.68-offset, h*.66-offset,
                               "url(#blue)", 5, "#5c6467", 1.5),
                          path(f"M{x-w*.29+offset:g} {y-h*.18:g} h{w*.55:g}", stroke="#7790a3", sw=2.1))
                    if ident in ("power","noise_type","osc3_control"):
                        for n in range(-2,3):
                            s.add(path(f"M{x-w*.24:g} {y+n*6+offset:g}h{w*.48:g}",stroke="#222b35",sw=2))
                if state == "disabled":
                    s.add("</g>")
            if word:
                if ident in ("glide_on", "decay_on", "retrigger", "note_priority"):
                    s.label("PRIORITY" if ident == "note_priority" else word,
                            143 if ident == "retrigger" else 161, y, 18)
                else:
                    lx, ly = (358, 716) if ident == "osc3_control" else (x, y-(h-8)/2-18)
                    s.label(word,lx,ly,20)
        elif hardware and ident.endswith(("_timed", "_shape_mod")) and c["surface"] == "upper":
            oscillator_key(s, ident, x, y, state)
        elif hardware:
            sign = ident in ("rail.star", "rail.prev", "rail.next", "standalone.typing")
            cap(s, x, y, w-1, h-1, "" if sign else (value or word), state,
                size=17 if w < 108 else (20 if h < 42 else 22))
            if ident in ("rail.prev","rail.next"):
                direction = -1 if ident.endswith("prev") else 1
                s.add(path(f"M{x-direction*4:g} {y-9:g}l{direction*9:g} 9l{-direction*9:g} 9",
                           stroke=IVORY,sw=2.7,extra='stroke-linejoin="round"'))
            if ident == "standalone.typing":
                s.add(rect(x-23,y-14,46,28,"none",4,IVORY,2.6))
                for row in range(2):
                    for col in range(6):
                        s.add(rect(x-16.5+col*6,y-7.5+row*6,3.4,3.4,IVORY))
                s.add(rect(x-11,y+5.5,22,3.4,IVORY))
            if ident == "rail.star":
                if state in ("selected", "live"):
                    s.add(dots("★", x, y-1, 3.2))
                else:
                    s.add(f'<g opacity=".20">{dots("★", x, y-1, 3.2)}</g>')
    elif kind in ("display", "field"):
        if hardware:
            mode = "dots"
            tag = ident.split(".")[-1]
            if tag in ("scope", "response", "voice_field"):
                mode = "scope"
            elif (c["surface"] == "global" and tag != "voice_field") or tag == "readout":
                mode = "segments"
            glass(s, x, y, w, h, value, mode, pitch=3.6 if h < 38 else 4.3,
                  cells=4 if ident.endswith("_mod.readout") else 3)
            if value and mode == "scope":
                s.add(path(f"M{x-w*.38:g} {y+h*.18:g} Q{x-w*.16:g} {y-h*.43:g} {x:g} {y:g} "
                           f"T{x+w*.38:g} {y-h*.18:g}", stroke=AMBER, sw=2.7))
    elif kind == "lamp":
        if hardware and ident == "quality_indicator":
            s.add(circle(x, y, 51.5, "#323534", "#6b7270", 3.6),
                  circle(x, y, 45.5, "url(#glass)", "#161919", 2))
            if state in ("LO", "HI", "ULTRA"):
                quality_art(s, state.lower(), x, y)
        elif hardware and ident.startswith("velocity_lamp."):
            s.add(rect(x-w/2, y-h/2, w, h, AMBER if state == "live" else "#30241f", 2))
        elif hardware:
            lens = {"dim": "#92492f", "mid": "#bc6340", "live": "url(#lamp)"}
            s.add(circle(x, y, min(w,h)*.36, "#161919", "#686456", 3),
                  circle(x, y, min(w,h)*.25, lens.get(state, "#603f31")))
        if not ident.startswith("velocity_lamp.") and word:
            s.label(word, x, t-14, 18)
    elif kind == "jack" and hardware:
        if ident.endswith("_level") and c["surface"] == "lfo" and not hardware_study:
            s.label("LEVEL",x,y-46,18)
        if ident == "velocity_jack" and not hardware_study:
            s.label("VELOCITY", 219, 1410, 18)
        if ident == "phones" and word:
            s.label(word, x, t-18, 20)
        radius = min(w,h)*(.5 if fixed_jack else .41)
        if fixed_jack:
            s.add('<g opacity=".5">')
        if ident in ("glide_jack", "decay_jack", "velocity_jack"):
            pts = [(x+(radius+6)*math.cos(math.radians(a)), y+(radius+6)*math.sin(math.radians(a)))
                   for a in range(30,390,60)]
            s.add(path("M" + "L".join(f"{xx:.3f} {yy:.3f}" for xx,yy in pts) + "Z",
                       "url(#metal)", "#42484a", 1.5))
        s.add(circle(x+3,y+4,radius+1,"#151819"),
              circle(x, y, radius, "url(#metal)", "#42484a", 1.5),
              circle(x, y, radius*.66, "#41474a", "#2a3034", 2.5),
              circle(x, y, radius*.36, "#121617"))
        if fixed_jack:
            s.add("</g>")
    elif kind == "wheel" and hardware:
        cap(s, x, y, w-12, h-20)
        dy = 16 if state == "pressed" else 0
        s.add(rect(x-w*.31, y-h*.35+dy, w*.62, h*.7, "url(#oxide)", 22, "#585f63", 2))
        for offset in range(-57, 58, 12):
            s.add(path(f"M{x-w*.23:g} {y+offset+dy:g}h{w*.46:g}", stroke="#777f83", sw=2))
        s.label(word, x, b+3, 17)
    elif kind == "grip" and hardware:
        for i in range(3):
            s.add(path(f"M{r-12-i*12:g} {b-10:g} l{9+i*12:g} {-9-i*12:g}", stroke="#9eaaa9", sw=2.5))


@cache
def artwork(name):
    from base64 import b64encode
    art = ROOT / f"crates/ca72-panel/assets/worn/{name}.png"
    return b64encode(art.read_bytes()).decode()


def quality_art(s, mode, x, y):
    names = {"lo": ("hamster-wheel", "hamster-asleep"), "hi": ("ultra-lens-on",),
             "ultra": ("tesla-lens-on",)}
    for name in names[mode]:
        s.add(f'<image x="{x-39:g}" y="{y-39:g}" width="78" height="78" '
              f'href="data:image/png;base64,{artwork(name)}"/>')


def adjusted(c, x=None, y=None, w=None):
    px, py = c["pos"]
    x, y = px if x is None else x, py if y is None else y
    l, t, r, b = c["hit"]
    l, r = (l+x-px, r+x-px) if w is None else (x-w/2, x+w/2)
    return {**c, "pos": [x,y], "hit": [l, t+y-py, r, b+y-py]}


def upper(s, variant="", static=False):
    route(s)
    at_lo = variant in ("conditional", "lo-timed-released")
    continuous = variant in ("conditional", "continuous-waves")
    for c in SURFACES["upper"]:
        ident = c["id"]
        if (ident.endswith("_timed") and not at_lo) or (ident.endswith("_shape_mod") and not continuous):
            continue
        state = ""
        if variant == "conditional" and ident == "osc3_control":
            state = "disabled"
        elif ident == "quality_indicator" and (variant.startswith("quality-") or variant == "hero"):
            state = "HI" if variant == "hero" else variant.split("-")[1].upper()
        elif variant.startswith("quality-") and ident == "quality":
            state = {"quality-lo":"down", "quality-hi":"mid", "quality-ultra":"up"}[variant]
        elif variant == "hero" and ident in ("power_lamp", "power"):
            state = "live" if ident == "power_lamp" else "pressed"
        elif continuous and ident.endswith("_waveform"):
            state = "continuous"
        elif at_lo and ident in ("osc2_range","osc3_range"):
            state = "lo"
        elif variant == "conditional" and ident.endswith("_timed"):
            state = "selected"
        elif variant in ("hero", "conditional") and c["kind"] in ("knob", "selector"):
            state = "live"
        control(s, c, state, static=static)
    for text,x,y in (("ULTRA",3023,346),("HI",2983,396),("LO",3023,448),("ON",3023,638),
                     ("WHITE",1766,538),("PINK",1766,689)):
        s.label(text,x,y,17)


def rail(s, page, standalone=False, static=False):
    rust = (PANEL/"strip.rs").read_text()
    targets = {"keyboard": "keys", "mpe": "exp", **{n:n for n in
               ("macro","star","prev","next","save","panel","global","lfo","arp","fx","settings")}}
    name = adjusted(CONTROLS["rail.name"], x=1053 if standalone else 1103, w=1582 if standalone else 1682)
    control(s, name, value="Init" if not static else "", static=static)
    if not static:
        x, y = name["pos"]
        s.add(dots("▼", name["hit"][2]-32, y, 3.3))
    block = "KEYS_FX" if standalone else "KEYS"
    row = rust.split(f"const {block}:", 1)[1].split("\n];", 1)[0]
    for x, w, target in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", row):
        ident = "rail." + targets[target.lower()]
        control(s, adjusted(CONTROLS[ident], x=float(x), w=float(w)),
                "selected" if ident == f"rail.{page}" else "", static=static)


def keyboard(s, depressed=()):
    cs = sorted((c for c in SURFACES["keys"] if c["id"].startswith("key.")),
                key=lambda c:int(c["id"].split(".")[-1]))
    s.add(rect(408,1110,2636,625,"#191b1d",10,"#707570",3))
    for i, c in enumerate(cs):
        if c["kind"] != "white_key":
            continue
        x0, y0, x1, y1 = c["hit"]
        left = cs[i-1]["hit"][2]+3 if i and cs[i-1]["kind"] == "black_key" else x0
        right = cs[i+1]["hit"][0]-3 if i+1 < len(cs) and cs[i+1]["kind"] == "black_key" else x1
        notch = 1122+(1728-1122)*.66+5
        down = 15 if c["id"] in depressed else 0
        s.add(path(f"M{left:g} {y0+down:g}H{right:g}V{notch:g}H{x1:g}V{y1-13+down*.6:g}H{x0:g}V{notch:g}H{left:g}Z",
                   "url(#ivory)", "#64513d", 1.2),
              path(f"M{x0:g} {y1-13+down*.6:g}H{x1:g}V{y1+4:g}H{x0:g}Z",
                   "#b39a73" if not down else "#786344"))
        s.mark(c["id"])
    for c in cs:
        if c["kind"] != "black_key":
            continue
        x0, y0, x1, y1 = c["hit"]
        down = 18 if c["id"] in depressed else 0
        s.add(rect(x0, y0+down, x1-x0, y1-y0, "#151718", 5),
              rect(x0+4, y0+down, x1-x0-9, y1-y0-22+down*.35, "url(#oxide)", 4, "#5b605f", 1.4))
        s.mark(c["id"])
    for ident in ("octave_down", "keyboard_range", "octave_up"):
        control(s, CONTROLS[ident], value="F2 - C6" if ident == "keyboard_range" else "")


def lower(s, page, variant=""):
    if page == "keys":
        keyboard(s, ("key.19","key.21") if variant == "travel" else ())
        return
    titles = {
        "global": ((675, "VOICES"), (1418, "STEREO"), (1928, "PLACEMENT"), (2750, "OUTPUT TRIM")),
        "lfo": tuple((709+678*i, f"LFO {i+1}") for i in range(4)),
        "exp": ((875,"INPUT"), (1710,"PRESSURE & TIMBRE"), (2630,"VELOCITY")),
        "macro": ((188,"MACROS"),),
    }
    for x, title in titles.get(page, ()):
        s.label(title, x, 1080 if page != "lfo" else 1735, 24)
    if page == "wheels":
        for x, y in [(x, y) for x in (206,306) for y in (1188,1268,1348)] + [
                (x,y) for x in (61.5,183.5) for y in (1486,1710)]:
            s.add(circle(x,y,5,"url(#metal)","#1b1e20",1),
                  path(f"M{x-3:g} {y+2:g}l6 -4",stroke="#242727",sw=1.25))
        for name,x,y in (("LAST",256,1065),("LOW",216,1136),("HIGH",296,1136),
                         ("ON",292,1222),("ON",292,1302),("ON",292,1382)):
            s.label(name,x,y,16)
    for c in SURFACES[page]:
        ident = c["id"]
        state, value = "", ""
        if page == "global":
            voice_mode = "mono" if variant == "global-inert" else "poly"
            if ident in (f"global.voice_mode.{voice_mode}", "global.stereo_mode.scatter", "global.placement.even"):
                state = "selected"
            if ident == "global.voices":
                value = "" if variant == "global-inert" else "4"
            elif c["kind"] == "display" and ident not in ("global.voice_field","global.detune"):
                value = "0"
            if ident == "voices" and variant == "global-inert":
                state = "disabled"
            if ident == "double":
                state = "disabled"
        if page == "wheels" and ident.startswith("velocity_lamp.") and int(ident.split(".")[-1]) < 6:
            state = "live"
        if page == "macro" and c["kind"] == "display":
            value = "MACRO " + ident[5]
        if page == "lfo":
            if ident.endswith(".scope"):
                value = "trace"
            elif ident.endswith(".modulates"):
                value = "MODULATES"
            elif ident.endswith("_polarity"):
                value = "BI"
        if page == "exp" and c["kind"] == "display":
            value = "0" if ident.endswith(".readout") else {"exp.input":"MPE","exp.response":"curve"}.get(ident,"")
        control(s, c, state, value)


def drawer(s, page, active=False):
    start = 370
    height = {"arp":265, "fx":170, "fx_pins":370}[page]
    s.ink = [item for item in s.ink if item[3] <= start or item[2] >= RAIL+height or item[4] <= RAIL]
    s.add(rect(start, RAIL, 2710, height+11, "url(#seam)"),
          rect(start, RAIL, 2710, height, "url(#steel)", 0, "#464c4b", 3))
    if page == "arp":
        s.label("ARPEGGIATOR", 547,1078,24)
        s.label("DIRECTION", 1114,1078,24)
    else:
        for i in range(4):
            s.label(f"SLOT {i+1}", 600+625.75*i, 1067, 19)
    for group in (("fx", "fx_pins") if page == "fx_pins" else (page,)):
        for c in SURFACES[group]:
            ident = c["id"]
            value = ""
            if group == "fx" and ident.endswith(".name"):
                value = ("Room","Delay","Chorus","EQ")[int(ident[7])-1] if active else "EMPTY"
            elif group == "arp" and ident.endswith(".readout"):
                value = {"arp_rate":"16t", "arp_octaves":"2", "arp_gate":"50", "arp_swing":"0"}[ident.split(".")[0]]
            elif group == "fx_pins" and ident.endswith(".value"):
                value = "0.4" if active else ""
            control(s, c, "selected" if ident == "arp.up" else "", value)


def standalone(s, state=""):
    for c in SURFACES["standalone"]:
        ident = c["id"]
        if ident == "standalone.tempo":
            control(s,c,value="120 BPM")
        else:
            face = adjusted(c, w=86)
            x,y = face["pos"]
            face["hit"][1::2] = [y-31,y+31]
            control(s,face,"selected" if ident == "standalone.typing" and state == "typing" else "")


def panel_popup(s, x, y, w, h, title):
    # Foreground menus own their region. Covered legends are excluded from visible-ink tests.
    s.ink = [item for item in s.ink
             if item[3] <= x or item[1] >= x+w or item[4] <= y or item[2] >= y+h]
    s.add(rect(x+7,y+12,w,h,"#171a1c",12),
          rect(x,y,w,h,"url(#oxide)",12,"#797978",3))
    s.label(title,x+28,y+34,27,IVORY,"left")


def menu(s, title, x, y, w, rows):
    h = 76 + 37*len(rows)
    panel_popup(s, x,y,w,h,title)
    for i, (label, samples) in enumerate(rows):
        cy = y+74+i*37
        if i == 0:
            s.add(rect(x+12,cy-16,w-24,32,"#4f4237",4))
        s.label(label,x+32,cy,24,"#f4dfbc","left")
        s.mark(*samples)


def convert_rows(surface, labels=None):
    return [(label, [c["id"]]) for c, label in zip(
        SURFACES[surface],
        labels or [c["label"] for c in SURFACES[surface]],
        strict=True)]


def presets(s, mode):
    s.add(rect(17,RAIL,3074,H-RAIL-13,"url(#steel)"))
    s.ink = [item for item in s.ink if item[4] < RAIL]
    for x, title in ((65, "FIND"), (815, "PRESETS"), (2354, "PRESET")):
        s.label(title,x,1069,25,INK,"left")
    for x,y,w,h in ((63,1092,687,47),(63,1151,687,597),
                     (814,1092,1476,656),(2354,1285,678,463)):
        s.add(rect(x,y,w,h,"url(#glass)",7,"#535757",2))
    for c in SURFACES["presets"]:
        ident = c["id"]
        if ident == "presets.search":
            s.mark(ident)
            s.add(dots("FIND PRESETS",240,1116,4))
        elif ident == "presets.update" and mode != "update":
            continue
        elif c["kind"] == "tab":
            s.mark(ident)
            s.add(dots(c["label"],*c["pos"],3.6))
        else:
            control(s,c)
    if mode == "midi":
        s.add(dots("MIDI LEARN",1150,1170,4),
              dots("CUTOFF         CC 74        LEARN       REMOVE",1510,1242,4),
              dots("UP, DOWN: CHOOSE  ENTER: LEARN  ESC: CANCEL",1500,1685,4))
        s.mark(*(c["id"] for c in SURFACES["midi_list"]))
        return
    for i, text in enumerate(("★  INIT                FACT.  INIT", "   WARM STRINGS        FACT.  PAD",
                              "   SLOW BRASS          FACT.  BRASS", "   DRY BASS            FACT.  BASS")):
        s.add(dots(text,1356,1171+36*i,4))
    s.add(dots("ALL TAGS",176,1171,4), dots("BASS",130,1207,4), dots("PAD",118,1243,4))
    s.mark(*(c["id"] for c in SURFACES["preset_list"]))
    if mode == "edit":
        s.add(dots("NAME  Warm Strings",2640,1330,4),
              dots("TAGS  pad, slow",2604,1374,4),
              dots("ENTER TO SAVE   ESC TO CANCEL",2700,1420,3.7),
              dots("DELETE THIS PRESET?",2600,1510,3.9))
        s.mark(*(c["id"] for c in SURFACES["preset_edit"]))
    elif mode == "update":
        s.add(dots("UPDATE AVAILABLE",2600,1344,4))


def fx_list(s, mode):
    x,y,w,h = 380,1211,1480,536
    panel_popup(s,x,y,w,h,"EFFECTS" if mode=="effects" else "EFFECT PARAMETERS")
    s.add(rect(x+18,y+57,w-36,h-76,"url(#glass)",8,"#575a58",2))
    values = {"effects": ["NAME        MAKER       TYPE         RECENT","SEARCH",
                          "Room        Example     Reverb", "Delay       Example     Delay",
                          "REPLACE    REMOVE    RETRY", "CONFIRM     CANCEL"],
              "params": ["SEARCH           ALL          PINNED","MIX          0.40      PIN",
                         "DECAY        1.3 s     REPIN", "MODE        STEP       UNPIN", "READY"]}[mode]
    for i,text in enumerate(values):
        s.add(dots(text,x+560,y+105+i*43,4))
    used = ["search","effect_row","replace","remove","retry","confirmation"] if mode=="effects" else [
             "search","all_parameters","pinned_parameters","parameter_row","pin","value","step","repin","unpin","status"]
    s.mark(*(f"fx_browser.{ident}" for ident in used))
    if mode == "effects":
        s.mark(*(f"fx.order.{ident}" for ident in ("name","maker","type","recent")))


def audio_dialog(s, mode):
    _, bounds = source_dialog()
    x,y,w,h = (bounds[k] for k in ("X","Y","WIDTH","HEIGHT"))
    s.ink.clear()  # The source modal dims its whole owning viewport.
    s.add(f'<rect width="{W}" height="{H}" fill="#08090b" opacity=".72"/>',
          rect(x,y,w,h,"#1f2228",20,"#4a4640",4))
    s.label("AUDIO & MIDI",x+55,y+66,52,"#f0a030","left")
    s.label("Host default · Click a value to choose; Tab selects a setting; Enter opens its list",
            x+55,y+142,31,"#a6a5a1","left")
    s.mark("standalone_settings.audio_backend")
    specs = ("System default (Output device)", "Stereo 1 / 2", "DISABLED", "Input is disabled",
             "Device default", "256 frames", "Automatic (first available; 1 detected)", "ALL",
             "120 BPM (the arpeggiator's; applied at once)")
    for c, value in zip(sorted((c for c in SURFACES["standalone_settings"] if c["kind"] == "field"),
                               key=lambda c: c["pos"][1]), specs, strict=True):
        ident = c["id"]
        _,t,_,_ = c["hit"]
        focused = mode in ("devices", "devices-page-2") and ident.endswith("output_device")
        s.add(rect(x+35,t,w-70,78,"#3a3022" if focused else "#15171b",8))
        s.label(c["label"],x+65,t+39,30,"#a6a5a1","left")
        s.label(value,bounds["VALUE_X"],t+39,33,"#ebe6d8","left")
        at = bounds["NEXT_X"]
        s.add(path(f"M{at-12:g} {t+31:g}h24l-12 16Z","#f0a030"))
        s.mark(ident)
    status = ("RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms"
              " · ordinary priority")
    s.label(status, x+55,1226,34,"#f0a030","left")
    s.mark("standalone_settings.status")
    if mode == "issue":
        s.label("Requested output device is unavailable",x+55,1295,30,"#e5b94d","left")
        s.mark("standalone_settings.error")
    s.label("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
            x+55,1365,27,"#a6a5a1","left")
    for ident in ("refresh", "cancel", "apply_done"):
        c = CONTROLS[f"standalone_settings.{ident}"]
        s.mark(c["id"])
        l,t,r,b = c["hit"]
        focused = mode == "focus" and ident == "refresh"
        s.add(rect(l,t,r-l,b-t,"#4e453e",8,"#f1a758" if focused else "#937457",3))
        s.label("APPLY" if mode == "issue" and ident == "apply_done" else c["label"],
                (l+r)/2,(t+b)/2,34,"#978070" if mode == "issue" and ident == "apply_done" else IVORY)
    if mode.startswith("devices"):
        # Opening with the first choice selected highlights row zero. Source
        # move_by(10) scrolls just enough to leave item ten on the last row.
        highlighted = 10 if mode.endswith("2") else 0
        start = max(0,highlighted-9)
        l,t,r,b = dialog_bounds(0,10,bounds)
        s.ink = [a for a in s.ink if a[3] <= l or a[1] >= r or a[4] <= t or a[2] >= b]
        s.add(rect(l,t,r-l,b-t,"#1f2228",8,"#82715c",4))
        for row in range(10):
            yy = t+row*64
            item = start+row
            if item == highlighted:
                s.add(rect(l+4,yy,r-l-8,64,"#3a3022"))
            if item == 0:
                s.add(path(f"M{l+28:g} {yy+31:g}l11 11l22 -25",stroke="#ffae61",sw=5,
                           extra='stroke-linecap="round" stroke-linejoin="round"'))
            s.label("System default" if item == 0 else f"Output device {item:02}",
                    l+85,yy+32,32,"#ebe6d8","left")
        for word, cx in (("↑ Previous page",(3*l+r)/4),("Next page ↓",(l+3*r)/4)):
            s.label(word,cx,b-37,27,"#a6a5a1")
        s.mark(*(f"standalone_settings.menu_{act}" for act in ("choice","previous","next")))


def ultra(s, split):
    source = (PLUGIN/"editor.rs").read_text().split("fn ultra_note_lines(",1)[1].split("fn power_switched",1)[0]
    before, rest = source.split("if splits {")
    first, rest = rest.split("} else {")
    second, after = rest.split("]);\n    }")
    strings = lambda part: re.findall(r'"([^"\n]+)"', re.sub(r"//.*", "", part))
    rows = strings(before)+strings(first if split else second)+strings(after)
    size = 26
    w = max(sum(glyph(ch)[2] for ch in line) for line in rows)*size/EM + 1.2*size
    h = size*(1.5*len(rows)+.3)
    ux, uy = CONTROLS["quality_indicator"]["pos"]
    l, t = ux-83-w, uy-52
    s.ink = [a for a in s.ink if a[3] <= l or a[1] >= l+w or a[4] <= t or a[2] >= t+h]
    s.add(rect(l,t,w,h,"#202123",size*.3,"#dc9963",size/8))
    for i,label in enumerate(rows):
        fill = "#ffd097" if i in (0, len(rows)-1) else IVORY
        s.label(label,l+w/2,t+size*(1.5*i+.9),size,fill)
    s.mark("notices.ultra_notice_dismiss")


def settings(s, mode):
    main = [
        ("Realistic", ["look_realistic"]), ("Classic", ["look_classic"]),
        ("Installed looks ›", ["installed_look"]), ("Lettering · Standard / Large", ["lettering_standard","lettering_large"]),
        ("Print · Standard / Quiet", ["print_standard","print_quiet"]),
        ("Frequency dials · Semitones / Hardware", ["dials_semitones","dials_hardware"]),
        ("Window size ›", ["window_size"]), ("What’s New", ["whats_new"]),
        ("Show cables on hover", ["hover_cables"]), ("Mod wheel source ›", ["wheel_source"]),
        ("Expression ›", ["mpe_options"]),
    ]
    if mode == "standalone":
        main += [("Audio & MIDI…", ["audio_midi"]), ("Allow agents", ["agents_allow"]),
                 ("Agents off", ["agents_off"]), ("Agent status", ["agent_status"]), ("Agent setup", ["agent_setup"])]
    menu(s,"SETTINGS",2307,1017,748,[(a,[f"settings.{i}" for i in ids]) for a,ids in main])


def overlays(s, variant):
    if variant == "settings":
        settings(s,"plugin")
    elif variant == "settings-standalone":
        settings(s,"standalone")
    elif variant == "settings-submenu":
        menu(s,"MOD WHEEL SOURCE",2230,1026,798,convert_rows("settings_submenu"))
    elif variant == "parameter-menu":
        menu(s,"OSCILLATOR 2 WAVEFORM",960,528,610,convert_rows("parameter_menu"))
    elif variant == "lfo-menu":
        menu(s,"LFO 2",1112,1245,615,convert_rows("lfo_menu"))
    elif variant == "assignment":
        s.add(path("M642 1612C780 1602 444 1012 933 945S2220 576 2081 300",
                   stroke="#434b56",sw=12,extra='stroke-linecap="round"'),
              path("M642 1612C780 1602 444 1012 933 945S2220 576 2081 300",
                   stroke="#dbab76",sw=3,extra='stroke-dasharray="3 5"'),
              circle(2081,300,53,"none","#9e632b",4))
        menu(s,"MODULATION",2147,393,710,convert_rows("modulation_overlay")[:14])
    elif variant == "value-entry":
        panel_popup(s,2110,367,515,122,"CUTOFF")
        s.label("1.20 kHz",2162,446,30,IVORY,"left")
        s.mark("modulation_overlay.value_entry","modulation_overlay.entry_status",
               "modulation_overlay.tooltip","modulation_overlay.midi_map_mark")
    elif variant == "notices":
        panel_popup(s,565,239,1980,1125,"WHAT’S NEW")
        s.label("CA-72",625,390,40,IVORY,"left")
        s.label("Scroll to read · Esc or Enter to close",625,464,27,IVORY,"left")
        cap(s,2375,1270,214,65,"CLOSE")
        s.mark("notices.release_notes","notices.release_notes_scroll","notices.release_notes_close")
    elif variant == "status-notices":
        menu(s,"STANDALONE AUDIO",2000,420,970,[
            ("Audio did not start",["notices.standalone_error"]),
            ("Close",["notices.standalone_error_close"]),
            ("Ordinary thread priority",["notices.realtime"]),
            ("Settings saved",["notices.settings_status"]),
            ("Update available",["notices.update"]),
        ])


def startup_error():
    # Standalone opens this separate window after the audio runtime stops.
    # Map its logical 720-unit viewport to the sheet width for its dedicated proof.
    s = Sheet()
    k = W/720
    h = 210
    s.add(rect(0,0,W,round(k*h),"url(#oxide)"))
    s.label("CA-72 could not finish",32*k,45*k,26*k,IVORY,"left")
    s.label("The selected audio output is unavailable.",32*k,84*k,18*k,IVORY,"left")
    s.label("Choose an available output device and reopen CA-72.",32*k,108*k,18*k,IVORY,"left")
    cap(s,620*k,(h-39)*k,136*k,38*k,"CLOSE",size=17*k)
    s.mark("notices.standalone_error","notices.standalone_error_close")
    return s,round(k*h)


def study():
    s = Sheet()
    s.add(casting_grain(), rect(0,0,W,1640,"url(#steel)"), rect(0,0,W,1640,"url(#mill)"),
          rect(0,0,W,112,"url(#cast)"), rect(0,0,W,112,"url(#pits)"))
    s.label("PARTS AT PANEL SCALE",1554,58,34,IVORY)
    for i,(name,id,state,value) in enumerate((
        ("Scalloped dial · min","cutoff","minimum",""), ("Scalloped dial · max","cutoff","maximum",""),
        ("Detented selector","osc1_range","detent",""), ("Rocker · released","main_output","",""),
        ("Rocker · pressed","main_output","pressed",""), ("Toggle · up","quality","up",""),
        ("Toggle · mid","quality","mid",""), ("Toggle · down","quality","down",""),
        ("Button · released","rail.settings","",""), ("Button · pressed","rail.settings","pressed",""),
        ("Pressure jack","velocity_jack","",""), ("PHONES · inert","phones","",""),
        ("Lens · resting","power_lamp","",""), ("Lens · lit","power_lamp","live",""),
        ("Fluted wheel","pitch_wheel","",""), ("Wheel · advanced","pitch_wheel","pressed",""),
        ("Seven segments","global.voices","","18"), ("Amber matrix","keyboard_range","","F2 - C6"),
        ("Resize grip","resize_grip","",""), ("Tab · selected","global.auto_gain.on","selected",""),
        ("LO · hamster","quality_indicator","LO",""), ("HI · amber lamp","quality_indicator","HI",""),
        ("ULTRA · coil","quality_indicator","ULTRA",""), ("Opening · dark","quality_indicator","",""),
        ("Lens · 22% study","power_lamp","dim",""), ("Lens · 55% study","power_lamp","mid",""),
        ("Overload · lit","overload","live",""), ("Velocity LED · lit","velocity_lamp.1","live",""),
        ("Small button · pressed","octave_up","pressed",""), ("GLIDE jack · inert","glide_jack","",""),
        ("Normal switch · up","power","",""), ("Normal switch · down","power","pressed",""),
        ("TIMED · quarter note","osc2_timed","selected",""), ("MOD · continuous","osc2_shape_mod","",""),
    )):
        x=182+(i%8)*386
        row = i//8
        y = (280,582,943,1245,1515)[row]
        s.label(name,x,(174,418,820,1146,1430)[row],25)
        c={**adjusted(CONTROLS[id],x=x,y=y+19),"label":""}
        control(s,c,state,value,hardware_study=True)
    return s


def instrument(page="global", view="", is_standalone=False, compact=False):
    s = Sheet()
    cabinet(s, not compact)
    static = view == "static"
    upper(s,"quality-ultra" if view.startswith("ultra-") else view,static)
    active = view if view in ("arp","fx") else ("fx" if view.startswith("fx-") else page)
    rail(s,active if not static else "",is_standalone,static)
    if is_standalone:
        standalone(s,"typing" if page == "keys" else "")
    if not compact and not static:
        lower(s,"macro" if view=="macro" else "wheels")
        lower(s,page,"travel" if view=="key-travel" else view)
        if view=="key-travel":
            for label,x in (("B3 DEPRESSED",840),("C#4 DEPRESSED",2230)):
                s.label(label,x,1075,23)
        if view in ("arp","fx","fx-pins","fx-effects","fx-params"):
            group = "fx_pins" if view in ("fx-pins","fx-params") else ("arp" if view=="arp" else "fx")
            drawer(s,group,active=view!="fx")
        if view in ("presets","preset-update","preset-edit","preset-midi"):
            presets(s,view.removeprefix("preset-"))
        if view in ("fx-effects","fx-params"):
            fx_list(s,view.removeprefix("fx-"))
    if view.startswith("audio-"):
        audio_dialog(s,view.removeprefix("audio-"))
    elif view in ("ultra-whole", "ultra-split"):
        ultra(s,view.endswith("split"))
    else:
        overlays(s,view)
    if compact and not static:
        c={**CONTROLS["resize_grip"],"pos":[3086,1019],"hit":[3064,997,3108,1041]}
        control(s,c)
    elif not static:
        control(s,CONTROLS["resize_grip"])
    return s


def write_renders(sheets, output, full=True):
    manifest_ids = set()
    report = ["sheet\tcaption_count\tminimum_cap_gap\twidth_height\tcovered_contours"]
    coverage = {name: sheet.coverage() for name, (sheet, _) in sheets.items()}
    errors = [f"{name}: {failure}" for name, (_, failures) in coverage.items() for failure in failures]
    if errors:
        print(f"Caption pairs below half cap height: {len(errors)}", *errors, sep="\n")
        return True
    for name,(s,h) in sheets.items():
        manifest_ids.update(s.ids)
        closest, _ = coverage[name]
        sizes = []
        for px in (3840,1380,860):
            target = output / str(px)
            target.mkdir(exist_ok=True)
            master = output/"svg"/f"{name}.svg"
            if px == 3840:
                head(master,px,h,s.svg)
            png = target / f"{name}.png"
            subprocess.run(["rsvg-convert","-w",str(px),"-h",str(round(px*h/W)),
                            "-o",str(png),str(master)],check=True)
            with Image.open(png) as image:
                assert image.size == (px,round(px*h/W)), (name,image.size)
                sizes.append("x".join(map(str,image.size)))
        report.append(f"{name}\t{len(s.ink)}\t{closest:.3f}\t{' '.join(sizes)}\t{len(s.ids)}")
    missing = sorted(set(CONTROLS)-manifest_ids) if full else []
    print(f"Sheets: {len(sheets)}. SVG placements witnessed: {len(manifest_ids)}.")
    print("Unshown inventory IDs:", missing)
    print(f"Caption pairs below half cap height: {len(errors)}")
    (output/"checks"/"vector-raster.tsv").write_text("\n".join(report)+"\n")
    print("Dot font source sha256:",glyph_tables()[2])
    return bool(missing or errors)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--only",nargs="+",help="Render selected sheets for iteration.")
    args=p.parse_args()
    for sub in ("svg","checks"):
        (args.output/sub).mkdir(parents=True,exist_ok=True)
    sheets = {"hero":(instrument("keys","hero"),H), "static-upper":(instrument(view="static",compact=True),RAIL),
              "parts":(study(),1640), "compact-panel":(instrument(compact=True),RAIL),
              "standalone-compact":(instrument(is_standalone=True,compact=True),RAIL),
              "standalone-error-window":startup_error()}
    for page, view, stand, compact in (
        ("global","global",False,False),("global","global-inert",False,False),("keys","key-travel",False,False),("lfo","lfo",False,False),
        ("exp","exp",False,False),("global","macro",False,False),("global","arp",False,False),
        ("global","fx",True,False),("global","fx-pins",True,False),("global","fx-effects",True,False),
        ("global","fx-params",True,False),("global","presets",False,False),
        ("global","preset-update",False,False),("global","preset-edit",False,False),
        ("global","preset-midi",False,False),("global","settings",False,False),
        ("global","settings-standalone",True,False),("global","settings-submenu",False,False),
        ("global","parameter-menu",False,False),("lfo","lfo-menu",False,False),
        ("lfo","assignment",False,False),("global","value-entry",False,False),
        ("global","notices",False,False),("global","status-notices",True,False),
        ("global","audio-focus",True,False),("global","audio-devices",True,False),
        ("global","audio-devices-page-2",True,False),("global","audio-issue",True,False),
        ("global","audio-applying",True,False), ("global","ultra-dismissed-compact",False,True),
        ("global","conditional",False,False),("global","lo-timed-released",False,False),
        ("global","continuous-waves",False,False),("keys","standalone-keys",True,False),
        ("global","quality-lo",False,False),("global","quality-hi",False,False),("global","quality-ultra",False,False),
        ("global","ultra-whole",False,False),("global","ultra-split",False,True),
        ("global","ultra-dismissed",False,False),
    ):
        sheets[view] = (instrument(page,view,stand,compact), RAIL if compact else H)
    if args.only:
        sheets = {name: sheets[name] for name in args.only}
    failed = write_renders(sheets,args.output,full=not args.only)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
