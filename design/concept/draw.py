"""CPU drawing of the Luthier’s Soundboard concept. Replay from the repository root."""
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
INK, IVORY, AMBER = "#392319", "#f3d9ae", "#ff7028"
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
 <linearGradient id="sun" x2="1" y2=".84"><stop stop-color="#f9e4b9"/><stop offset=".49" stop-color="#ecc992"/><stop offset="1" stop-color="#ce9a63"/></linearGradient>
 <linearGradient id="maple" x2=".54" y2="1"><stop stop-color="#b57b4c"/><stop offset=".52" stop-color="#8e522d"/><stop offset="1" stop-color="#5c311f"/></linearGradient>
 <linearGradient id="ebony" x2=".38" y2="1"><stop stop-color="#514033"/><stop offset=".41" stop-color="#2d221d"/><stop offset="1" stop-color="#190f0c"/></linearGradient>
 <linearGradient id="cap" x2=".35" y2="1"><stop stop-color="#655044"/><stop offset=".28" stop-color="#3c2e26"/><stop offset="1" stop-color="#211815"/></linearGradient>
 <linearGradient id="metal" x2=".38" y2="1"><stop stop-color="#f6d8a0"/><stop offset=".42" stop-color="#b58b59"/><stop offset=".58" stop-color="#79543a"/><stop offset="1" stop-color="#ca9f68"/></linearGradient>
 <linearGradient id="ivory" x2=".21" y2="1"><stop stop-color="#b39468"/><stop offset=".15" stop-color="#eee0bb"/><stop offset=".86" stop-color="#ead7b3"/><stop offset="1" stop-color="#cbb18c"/></linearGradient>
 <linearGradient id="glass" x2=".37" y2="1"><stop stop-color="#33241b"/><stop offset=".23" stop-color="#201614"/><stop offset="1" stop-color="#1a1312"/></linearGradient>
 <linearGradient id="seam" x2="0" y2="1"><stop stop-color="#301c14" stop-opacity=".53"/><stop offset="1" stop-color="#301c14" stop-opacity="0"/></linearGradient>
 <radialGradient id="lamp" cx=".38" cy=".37" r=".72"><stop stop-color="#fff0b0"/><stop offset=".42" stop-color="#ffae47"/><stop offset="1" stop-color="#9d340d"/></radialGradient>
 <clipPath id="face"><rect x="17" y="130" width="3074" height="795"/></clipPath>
 <clipPath id="wood"><rect width="3108" height="130"/></clipPath>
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
def grain():
    rng = random.Random(38)
    face, rim = [], []
    for _ in range(240):
        x = rng.uniform(0, 1554)
        drift, bow = rng.uniform(-5, 5), rng.uniform(-4, 4)
        colour = rng.choice(("#fff1ca", "#8e562d", "#ab784e", "#bc8654"))
        sw, opacity = rng.uniform(0.35, 2.8), rng.uniform(.04, .17)
        d = f"M {x:.2f} 130 Q {x+drift:.2f} 489 {x+bow:.2f} 925"
        face.append(path(d, stroke=colour, sw=sw, extra=f'opacity="{opacity:.3f}"'))
    for x in range(-22, W, 22):
        bend = rng.uniform(-12, 12)
        d = f"M {x} -5 Q {x+17+bend:.2f} 49 {x+3} 135"
        rim.append(path(d, stroke=rng.choice(("#e5b481", "#412312")), sw=rng.uniform(4, 18),
                        extra=f'opacity="{rng.uniform(.045,.15):.3f}"'))
    return "".join(face), "".join(rim)


def cabinet(s, expanded=True):
    face, rim = grain()
    s.add(rect(0, 0, W, H if expanded else RAIL, "#45281c"),
          rect(0, 0, W, 130, "url(#maple)"), f'<g clip-path="url(#wood)">{rim}</g>',
          rect(0, 0, W, 3, "#d6a26d"),
          rect(17, 130, W-34, 795, "url(#sun)"),
          f'<g clip-path="url(#face)">{face}<g transform="translate({W} 0) scale(-1 1)">{face}</g></g>',
          path("M1554 132V923", stroke="#9b643b", sw=1, extra='opacity=".38"'),
          rect(24, 139, W-48, 777, "none", 19, "#895434", 4),
          rect(31, 146, W-62, 763, "none", 16, "#f6d69e", 2),
          rect(0, 925, W, 116, "url(#maple)"),
          path("M0 932H3108M0 1036H3108", stroke="#5b3524", sw=3))
    if expanded:
        s.add(rect(17, RAIL, W-34, H-RAIL-10, "url(#sun)"),
              rect(17, RAIL, W-34, 21, "url(#seam)"),
              path("M368 1052V1744", stroke="#795238", sw=3),
              rect(0, H-10, W, 10, "url(#maple)"))
    for x in (155.4, 1087.8, 2020.2, 2952.6):
        s.add(circle(x, 108, 7, "url(#metal)", "#40291d", 1),
              path(f"M{x-4} 111 l8 -6", stroke="#3e2b20", sw=1.8))
    s.add(rect(2578, 24, 261, 82, "url(#ebony)", 13, "#ce9e65", 2))
    s.label("CA-72", 2708.5, 51, 32, IVORY)
    s.label("IDLE FOUNDRY", 2708.5, 84, 17, IVORY)
    s.label("LUTHIER’S SOUNDBOARD", 1554, 58, 37, "#fae2b9")


def inlay(d, dashed=False):
    if dashed:
        return path(d, stroke="#6e4731", sw=3, extra='stroke-dasharray="11 9"')
    return (path(d, stroke="#683d28", sw=9, extra='stroke-linejoin="round"')
            + path(d, stroke="#f6dda7", sw=3.6, extra='stroke-linejoin="round"'))


def route(s):
    for x, label in ((228, "PERFORMANCE"), (820, "OSCILLATORS"), (1490, "MIXER"),
                     (2175, "LADDER FILTER"), (2732, "OUTPUT"), (3023, "QUALITY")):
        s.label(label, x, 154 if label == "QUALITY" else 162, 24)
    s.add(inlay("M528 187H1993V597H2540V842H2808"))
    for x,y in ((1165,187), (1822,187), (2513,597), (2620,842)):
        s.add(path(f"M{x-8} {y-8} L{x+7} {y} L{x-8} {y+8}Z", "#683d28"))
    s.add(path("M1985 336L1993 350L2001 336Z", "#683d28"))
    for x in (515, 1145, 1817, 2576, 2941):
        s.add(path(f"M{x} 220V816", stroke="#93653e", sw=1.5, extra='opacity=".63"'))
    s.label("LOUDNESS AMPLIFIER", 2286, 575, 24)
    s.add(inlay("M2680 773V879H1580V705", dashed=True),
          path("M1573 716L1580 702L1587 716Z", "#683d28"))
    s.label("FEEDBACK RETURN TO EXTERNAL INPUT", 2132, 892, 20)
    # Half the sound hole is pierced; the lip follows a separately carved original contour.
    f_hole = ("M1757 739 C1786 730 1792 759 1771 772 C1756 779 1759 796 1746 819 "
              "C1732 844 1718 861 1705 849 C1695 841 1704 830 1715 835 C1723 839 1733 807 1742 791 "
              "L1728 793 L1731 788 L1745 784 C1752 770 1748 763 1744 755 C1740 749 1748 741 1757 739Z")
    s.add(path(f_hole, "#2a1711", "#9a623a", 4),
          path("M1754 744 C1779 735 1786 758 1767 766 M1742 806 Q1725 849 1710 850",
               stroke="#e2b681", sw=3))
    # Ebony tailpiece takes the main-output run at the edge of the soundboard.
    s.add(path("M2808 842 C2836 842 2843 825 2857 822 L2911 822 Q2928 829 2928 842 "
               "Q2928 855 2911 862 L2857 862 C2843 859 2836 842 2808 842Z",
               "url(#ebony)", "#543422", 2))
    for y in (829, 838, 846, 854):
        s.add(path(f"M2856 {y} Q2876 {y} 2893 {842+(y-842)*.7} H2911",
                   stroke="#e4b47b", sw=1.5))
    s.label("NOISE + EXT.", 1621, 279, 21)
    s.label("FILTER CONTOUR", 2281, 377, 20)



@cache
def glyph_tables():
    kit = next((Path.home() / ".cargo/git/db").glob("plugin-kit-*"))
    lib = subprocess.check_output(
        ["git", "--git-dir", str(kit), "show",
         "91faf69ae98045b9c1d3b4846c7831262353be98:crates/plugin-kit-materials/src/lib.rs"],
        text=True)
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
        result.extend(rect(*bounds, AMBER if seg in table.get(char, "") else "#342018", t/2)
                      for seg, bounds in positions.items())
        result.append(circle(cw+4.5, ch-3, t*.55, AMBER if point else "#342018"))
        result.append("</g>")
    return "".join(result)


def glass(s, x, y, w, h, value="", mode="dots", pitch=4, cells=3):
    s.add(rect(x-w/2, y-h/2, w, h, "url(#glass)", min(10,h/4), "#76513b", 2))
    if mode == "segments":
        s.add(digits(value, x, y, w, cells))
    elif value and mode == "dots":
        s.add(dots(value, x, y, min(pitch, (w-14)/(6*len(value)))))
    elif mode == "scope":
        s.add(path(f"M{x-w/2+12} {y}H{x+w/2-12}", stroke="#5e3f28", sw=1.5))


def cap(s, x, y, w, h, text="", state="", size=22):
    dw = 4 if state == "pressed" else 0
    face = "#594030" if state in ("selected", "focus") else "url(#cap)"
    edge = "#f1a758" if state == "focus" else "#735039"
    s.add(rect(x-w/2, y-h/2, w, h, "#211511", 9, "#9c6d47", 1.7),
          rect(x-w/2+3+dw, y-h/2+2+dw, w-6-2*dw, h-7-dw, face, 7, edge, 1.5))
    if text:
        s.label(text, x, y-1+dw, size, IVORY if state != "disabled" else "#a68c75")


def knob(s, x, y, r, angle=None, selector=False):
    if selector:
        turns = (0, 60, 120, 180, 240, 300)
    else:
        turns = range(0, 301, 30)
    for a in turns:
        theta = math.radians(a+120)
        r1, r2 = r+3, r+8
        s.add(path(f"M{x+math.cos(theta)*r1:.2f} {y+math.sin(theta)*r1:.2f}"
                   f"L{x+math.cos(theta)*r2:.2f} {y+math.sin(theta)*r2:.2f}",
                   stroke="#785035", sw=1.8))
    s.add(circle(x+3, y+6, r, "#5d3923"),
          circle(x, y, r, "url(#ebony)", "#35231b", 2),
          circle(x, y, r*.78, "url(#cap)", "#725641", 1.6))
    # The top paddle is broad enough to read as a peg head at editor scale.
    s.add(f'<g transform="rotate({angle or 0:g} {x:g} {y:g})">')
    s.add(path(f"M{x-r*.61:g} {y-r*.18:g} Q{x:g} {y-r*.66:g} {x+r*.61:g} {y-r*.18:g} "
               f"Q{x+r*.73:g} {y:g} {x+r*.61:g} {y+r*.24:g} "
               f"Q{x:g} {y+r*.44:g} {x-r*.61:g} {y+r*.24:g} Q{x-r*.72:g} {y:g} {x-r*.61:g} {y-r*.18:g}Z",
               "url(#ebony)", "#725641", 1.4))
    if angle is not None:
        s.add(path(f"M{x:g} {y-r*.87:g}v{r*.32:g}", stroke="#f9dfb1", sw=4,
                   extra='stroke-linecap="round"'))
    s.add("</g>")


UPPER_LABELS = {
    "osc_mod": "OSC MOD", "mod_mix": "MOD MIX", "osc3_control": "OSC 3 CONTROL",
    "filter_poles": "POLES", "filter_mode": "MODE", "cutoff": "CUTOFF", "contour_amount": "CONTOUR",
    "ext_on": "EXT ON", "ext_volume": "EXT LEVEL", "noise_volume": "NOISE LEVEL",
    "noise_type": "WHITE / PINK", "loudness_attack": "ATTACK", "loudness_decay": "DECAY",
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
    hardware = not static or ident == "phones"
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
                          circle(x+dx, y+dy, 13, "url(#metal)", "#251713", 2))
                else:
                    offset = 6 if state == "pressed" else 0
                    s.add(rect(x-w*.34+offset, y-h*.33+offset, w*.68-offset, h*.66-offset,
                               "#613b25", 5, "#9c6d47", 1.5),
                          path(f"M{x-w*.29+offset:g} {y-h*.18:g} h{w*.55:g}", stroke="#956347", sw=2.1))
                    if ident in ("power","noise_type","osc3_control"):
                        for n in range(-2,3):
                            s.add(path(f"M{x-w*.24:g} {y+n*6+offset:g}h{w*.48:g}",stroke="#3e281d",sw=2))
                if state == "disabled":
                    s.add("</g>")
            if word:
                lx, ly = (358, 716) if ident == "osc3_control" else (x, 1055 if ident == "note_priority" else y-(h-8)/2-18)
                s.label(word,lx,ly,20)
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
            s.add(circle(x, y, 51.5, "#492b21", "#986644", 3.6),
                  circle(x, y, 45.5, "url(#glass)", "#2b1a16", 2))
            if state in ("LO", "HI", "ULTRA"):
                quality_art(s, state.lower(), x, y)
        elif hardware and ident.startswith("velocity_lamp."):
            s.add(rect(x-w/2, y-h/2, w, h, AMBER if state == "live" else "#58402f", 2))
        elif hardware:
            s.add(circle(x, y, min(w,h)*.36, "#2b1a16", "#74513b", 3),
                  circle(x, y, min(w,h)*.25, "url(#lamp)" if state == "live" else "#694030"))
        if not ident.startswith("velocity_lamp.") and word:
            s.label(word, x, t-14, 18)
    elif kind == "jack" and hardware:
        if ident.endswith("_level") and c["surface"] == "lfo" and not hardware_study:
            s.label("LEVEL",x,y-46,18)
        if ident == "velocity_jack" and not hardware_study:
            s.label("VELOCITY", 219, 1410, 18)
        if ident == "phones":
            s.label(word, x, t-18, 20)
            s.add('<g opacity=".5">')
        radius = min(w,h)*.41
        s.add(circle(x, y, radius, "url(#metal)", "#60412e", 2),
              circle(x, y, radius*.67, "#3b2922"), circle(x, y, radius*.47, "#18110e"))
        if ident == "phones":
            s.add("</g>")
    elif kind == "wheel" and hardware:
        cap(s, x, y, w-12, h-20)
        dy = 16 if state == "pressed" else 0
        s.add(rect(x-w*.31, y-h*.35+dy, w*.62, h*.7, "url(#ebony)", 22, "#7a573b", 2))
        for offset in range(-57, 58, 12):
            s.add(path(f"M{x-w*.23:g} {y+offset+dy:g}h{w*.46:g}", stroke="#6e5340", sw=2))
        s.label(word, x, b+3, 17)
    elif kind == "grip" and hardware:
        for i in range(3):
            s.add(path(f"M{r-12-i*12:g} {b-10:g} l{9+i*12:g} {-9-i*12:g}", stroke="#d4ae7d", sw=2.5))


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
    for c in SURFACES["upper"]:
        ident = c["id"]
        if ident.endswith(("_timed", "_shape_mod")) and variant != "conditional":
            continue
        state = ""
        if variant == "conditional" and ident == "osc3_control":
            state = "disabled"
        elif variant.startswith("quality-") and ident == "quality_indicator":
            state = variant.split("-")[1].upper()
        elif variant.startswith("quality-") and ident == "quality":
            state = {"quality-lo":"down", "quality-hi":"mid", "quality-ultra":"up"}[variant]
        elif variant == "conditional" and ident.endswith("_waveform"):
            state = "continuous"
        elif variant == "conditional" and ident in ("osc2_range","osc3_range"):
            state = "lo"
        elif variant in ("hero", "conditional") and c["kind"] in ("knob", "selector"):
            state = "live"
        control(s, c, state, static=static)
    for text,x,y in (("ULTRA",3023,346),("HI",2983,396),("LO",3023,448),("ON",3023,638)):
        s.label(text,x,y,17)
    if variant == "conditional":
        for x, y in ((617,584),(617,790)):
            s.add(circle(x-38, y-2, 3, AMBER))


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
    s.add(rect(408,1110,2636,625,"#302017",10,"#93704d",3))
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
        s.add(rect(x0, y0+down, x1-x0, y1-y0, "#201713", 5),
              rect(x0+4, y0+down, x1-x0-9, y1-y0-22+down*.35, "url(#ebony)", 4, "#66503e", 1.4))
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
          rect(start, RAIL, 2710, height, "url(#sun)", 0, "#6e4b32", 3))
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
    s.add(rect(x+7,y+12,w,h,"#3c2519",12),
          rect(x,y,w,h,"url(#ebony)",12,"#c58d56",3))
    s.label(title,x+28,y+34,27,IVORY,"left")


def menu(s, title, x, y, w, rows):
    h = 76 + 37*len(rows)
    panel_popup(s, x,y,w,h,title)
    for i, (label, samples) in enumerate(rows):
        cy = y+74+i*37
        if i == 0:
            s.add(rect(x+12,cy-16,w-24,32,"#573927",4))
        s.label(label,x+32,cy,24,"#f4dfbc","left")
        s.mark(*samples)


def convert_rows(surface, labels=None):
    return [(label, [c["id"]]) for c, label in zip(
        SURFACES[surface],
        labels or [c["label"] for c in SURFACES[surface]],
        strict=True)]


def presets(s, mode):
    s.add(rect(17,RAIL,3074,H-RAIL-13,"url(#sun)"))
    s.ink = [item for item in s.ink if item[4] < RAIL]
    for x, title in ((65, "FIND"), (815, "PRESETS"), (2354, "PRESET")):
        s.label(title,x,1069,25,INK,"left")
    for x,y,w,h in ((63,1092,687,47),(63,1151,687,597),
                     (814,1092,1476,656),(2354,1285,678,463)):
        s.add(rect(x,y,w,h,"url(#glass)",7,"#795439",2))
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
    s.add(rect(x+18,y+57,w-36,h-76,"url(#glass)",8,"#725039",2))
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
    panel_popup(s,x,y,w,h,"Audio & MIDI")
    s.label("Audio backend  ·  Host default", x+55,y+145,31,IVORY,"left")
    s.mark("standalone_settings.audio_backend")
    specs = ("System Output", "1–2", "Disabled", "Input is disabled", "Device default",
             "256 frames", "Automatic (first available)", "ALL", "120 BPM (applied at once)")
    for c, value in zip(sorted((c for c in SURFACES["standalone_settings"] if c["kind"] == "field"),
                               key=lambda c: c["pos"][1]), specs, strict=True):
        ident = c["id"]
        _,t,_,_ = c["hit"]
        focused = mode in ("devices", "devices-page-2") and ident.endswith("output_device")
        s.add(rect(x+35,t,w-70,78,"#513423" if focused else "#271b16",8))
        s.label(c["label"],x+65,t+39,30,"#e4bd93","left")
        s.label(value,bounds["VALUE_X"],t+39,33,"#fae6c9","left")
        at = bounds["NEXT_X"]
        s.add(path(f"M{at-12:g} {t+31:g}h24l-12 16Z","#f0a030"))
        s.mark(ident)
    s.label("RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms",
            x+55,1239,33,"#ffbd76","left")
    s.mark("standalone_settings.status")
    if mode == "issue":
        s.label("Requested output device is unavailable",x+55,1306,30,"#f4bc76","left")
        s.mark("standalone_settings.error")
    s.label("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
            x+55,1385,27,"#dbc0a4","left")
    for ident in ("refresh", "cancel", "apply_done"):
        c = CONTROLS[f"standalone_settings.{ident}"]
        s.mark(c["id"])
        l,t,r,b = c["hit"]
        focused = mode == "focus" and ident == "refresh"
        s.add(rect(l,t,r-l,b-t,"#594030",8,"#f1a758" if focused else "#937457",3))
        s.label("APPLY" if mode == "issue" and ident == "apply_done" else c["label"],
                (l+r)/2,(t+b)/2,34,"#978070" if mode == "issue" and ident == "apply_done" else IVORY)
    if mode.startswith("devices"):
        # Opening with the first choice selected highlights row zero. Source
        # move_by(10) scrolls just enough to leave item ten on the last row.
        highlighted = 10 if mode.endswith("2") else 0
        start = max(0,highlighted-9)
        l,t,r,b = dialog_bounds(0,10,bounds)
        s.ink = [a for a in s.ink if a[3] <= l or a[1] >= r or a[4] <= t or a[2] >= b]
        s.add(rect(l,t,r-l,b-t,"#2a1d18",8,"#b38763",3))
        for row in range(10):
            yy = t+row*64
            item = start+row
            if item == highlighted:
                s.add(rect(l+4,yy,r-l-8,64,"#533926"))
            if item == 0:
                s.add(path(f"M{l+28:g} {yy+31:g}l11 11l22 -25",stroke="#ffae61",sw=5,
                           extra='stroke-linecap="round" stroke-linejoin="round"'))
            s.label("System default" if item == 0 else f"Output device {item:02}",
                    l+85,yy+32,32,IVORY,"left")
        for word, cx in (("↑ Previous page",(3*l+r)/4),("Next page ↓",(l+3*r)/4)):
            s.label(word,cx,b-36,30,IVORY)
        s.mark(*(f"standalone_settings.menu_{act}" for act in ("choice","previous","next")))


def ultra(s, split):
    source = (PLUGIN/"editor.rs").read_text().split("fn ultra_note_lines(",1)[1].split("fn power_switched",1)[0]
    before, rest = source.split("if splits {")
    first, rest = rest.split("} else {")
    second, after = rest.split("]);\n    }")
    strings = lambda part: re.findall(r'"([^"\n]+)"', re.sub(r"//.*", "", part))
    rows = strings(before)+strings(first if split else second)+strings(after)
    x,y,w = 1742,170,1198
    panel_popup(s,x,y,w,(len(rows)+1)*39,rows[0])
    for i,label in enumerate(rows[1:]):
        s.label(label,x+26,y+76+i*39,24,IVORY,"left")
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
                   stroke="#514132",sw=12,extra='stroke-linecap="round"'),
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
    s.add(rect(0,0,W,round(k*h),"url(#ebony)"))
    s.label("CA-72 could not finish",32*k,45*k,26*k,IVORY,"left")
    s.label("The selected audio output is unavailable.",32*k,84*k,18*k,IVORY,"left")
    s.label("Choose an available output device and reopen CA-72.",32*k,108*k,18*k,IVORY,"left")
    cap(s,620*k,(h-39)*k,136*k,38*k,"CLOSE",size=17*k)
    s.mark("notices.standalone_error","notices.standalone_error_close")
    return s,round(k*h)


def study():
    s = Sheet()
    s.add(rect(0,0,W,1130,"url(#sun)"), rect(0,0,W,112,"url(#maple)"))
    s.label("PARTS AT PANEL SCALE",1554,58,34,IVORY)
    for i,(name,id,state,value) in enumerate((
        ("Ebony peg · min","cutoff","minimum",""), ("Ebony peg · max","cutoff","maximum",""),
        ("Detented selector","osc1_range","detent",""), ("Rocker · released","main_output","",""),
        ("Rocker · pressed","main_output","pressed",""), ("Toggle · up","quality","up",""),
        ("Toggle · mid","quality","mid",""), ("Toggle · down","quality","down",""),
        ("Button · released","rail.settings","",""), ("Button · pressed","rail.settings","pressed",""),
        ("Pressure jack","velocity_jack","",""), ("PHONES · inert","phones","",""),
        ("Lens · resting","power_lamp","",""), ("Lens · lit","power_lamp","live",""),
        ("Felted wheel","pitch_wheel","",""), ("Wheel · advanced","pitch_wheel","pressed",""),
        ("Seven segments","global.voices","","18"), ("Amber matrix","keyboard_range","","F2 - C6"),
        ("Resize grip","resize_grip","",""), ("Tab · selected","global.auto_gain.on","selected",""),
        ("LO · hamster","quality_indicator","LO",""), ("HI · amber lamp","quality_indicator","HI",""),
        ("ULTRA · coil","quality_indicator","ULTRA",""), ("Opening · dark","quality_indicator","",""),
    )):
        x=182+(i%8)*386
        row = i//8
        y = (280,582,943)[row]
        s.label(name,x,(174,418,820)[row],25)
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


def write_renders(sheets, output):
    manifest_ids = set()
    report = ["sheet\tcaption_count\tminimum_cap_gap\twidth_height\tcovered_contours"]
    errors = []
    for name,(s,h) in sheets.items():
        manifest_ids.update(s.ids)
        closest, failures = s.coverage()
        errors.extend(f"{name}: {failure}" for failure in failures)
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
    missing = sorted(set(CONTROLS)-manifest_ids)
    print("Unshown inventory IDs:", missing)
    print(f"Caption pairs below half cap height: {len(errors)}")
    print("\n".join(errors))
    (output/"checks"/"vector-raster.tsv").write_text("\n".join(report)+"\n")
    print("Dot font source sha256:",glyph_tables()[2])
    return bool(missing or errors)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    args=p.parse_args()
    for sub in ("svg","checks"):
        (args.output/sub).mkdir(parents=True,exist_ok=True)
    sheets = {"hero":(instrument("keys","hero"),H), "static-upper":(instrument(view="static",compact=True),RAIL),
              "parts":(study(),1130), "compact-panel":(instrument(compact=True),RAIL),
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
        ("global","conditional",False,False),("keys","standalone-keys",True,False),
        ("global","quality-lo",False,False),("global","quality-hi",False,False),("global","quality-ultra",False,False),
        ("global","ultra-whole",False,False),("global","ultra-split",False,True),
        ("global","ultra-dismissed",False,False),
    ):
        sheets[view] = (instrument(page,view,stand,compact), RAIL if compact else H)
    failed = write_renders(sheets,args.output)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
