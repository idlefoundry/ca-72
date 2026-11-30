"""Draw Glacier Optics concept SVGs and direct-resolution proof PNGs."""
import argparse
import base64
import itertools
import math
import re
import subprocess
from io import BytesIO
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

from source import COMPACT, DESIGN, HEIGHT, PANEL, PLUGIN, ROOT, WIDTH, bounds, geometry_contract, read

INK, SLIT, ROUTE, AMBER = "#c5f5ff", "#d1f6f8", "#9dd3dc", "#ff842d"
ASSETS = PANEL.parent / "assets/worn"
TABLE = {c["id"]: c for c in read(DESIGN / "controls.toml")["controls"]}
ART = (PANEL / "art.rs").read_text()
STRIP = (PANEL / "strip.rs").read_text()
DEFS = """
<linearGradient id="case" x1="0%" y1="0%" x2="70%" y2="100%"><stop stop-color="#365d68"/><stop offset=".42" stop-color="#254650"/><stop offset="1" stop-color="#18333e"/></linearGradient>
<linearGradient id="plate" x1="0%" y1="0%" x2="42%" y2="100%"><stop stop-color="#2b4e59" stop-opacity=".22"/><stop offset="1" stop-color="#041821" stop-opacity=".16"/></linearGradient>
<linearGradient id="steel" x1="0%" y1="0%" x2="71%" y2="100%"><stop stop-color="#a3cbd1"/><stop offset=".25" stop-color="#42636e"/><stop offset="1" stop-color="#1a3440"/></linearGradient>
<linearGradient id="button" x1="0%" y1="0%" x2="57%" y2="100%"><stop stop-color="#587985"/><stop offset=".17" stop-color="#345362"/><stop offset="1" stop-color="#19303d"/></linearGradient>
<linearGradient id="glass" x1="0%" y1="0%" x2="66%" y2="100%"><stop stop-color="#263f4b"/><stop offset=".25" stop-color="#10232e"/><stop offset="1" stop-color="#08131d"/></linearGradient>
<linearGradient id="ivory" x1="0%" y1="0%" x2="20%" y2="100%"><stop stop-color="#b2d0d4"/><stop offset=".12" stop-color="#c0f5ff"/><stop offset=".94" stop-color="#c5dddd"/><stop offset="1" stop-color="#769caa"/></linearGradient>
<linearGradient id="crystal" x1="0%" y1="0%" x2="77%" y2="100%"><stop stop-color="#d5f9fc"/><stop offset=".28" stop-color="#81b0bf"/><stop offset=".49" stop-color="#365566"/><stop offset=".71" stop-color="#466b7a"/><stop offset="1" stop-color="#8cbfcb"/></linearGradient>
<radialGradient id="crown" cx="30%" cy="20%" r="80%"><stop stop-color="#294953"/><stop offset=".76" stop-color="#142a34"/><stop offset="1" stop-color="#162a35"/></radialGradient>
<radialGradient id="lamp_off" cx=".34" cy=".29" r=".64"><stop stop-color="#94694d"/><stop offset=".32" stop-color="#543823"/><stop offset="1" stop-color="#261b14"/></radialGradient>
<radialGradient id="lamp_on" cx=".36" cy=".32" r=".67"><stop stop-color="#ffe5ab"/><stop offset=".25" stop-color="#ffc15d"/><stop offset=".6" stop-color="#ce6d28"/><stop offset="1" stop-color="#482520"/></radialGradient>
<linearGradient id="slit"><stop stop-color="#baeaff" stop-opacity=".19"/><stop offset=".17" stop-color="#baeaff"/><stop offset=".82" stop-color="#a4d7f8"/><stop offset="1" stop-color="#99c9e9" stop-opacity=".2"/></linearGradient>
<marker id="arrow" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="3.8" markerHeight="3.8" orient="auto"><path d="M0 0L6 3L0 6L2 3Z" fill="#bafaff"/></marker>
"""
FONTS = {name: TTFont(ROOT / f"third_party/urw-gothic/URWGothic-{weight}.otf")
         for name, weight in (("book", "Book"), ("demi", "Demi"))}
FONTS["notes"] = TTFont(ROOT / "third_party/gnu-freefont/FreeSerif-notes.otf")
FONT_CACHE = {}
SIX = tuple(map(float, re.search(r"pub const SIX: .*? = \[(.*)\];", ART)[1].split(",")))


def source_glyphs():
    lock = read(ROOT / "Cargo.lock")
    rev = next(p["source"].split("#")[1] for p in lock["package"] if p["name"] == "plugin-kit-materials")
    db = next((Path.home() / ".cargo/git/db").glob("plugin-kit-*"), None)
    source_path = "crates/plugin-kit-materials/src/lib.rs"
    if db:
        blob = subprocess.run(["git", f"--git-dir={db}", "show", f"{rev}:{source_path}"],
                              capture_output=True, text=True)
    if db and blob.returncode == 0:
        code = blob.stdout
    else:
        code = subprocess.check_output(
            ["curl", "-fsSL", f"https://raw.githubusercontent.com/idlefoundry/plugin-kit/{rev}/{source_path}"],
            text=True)
    ascii_data = code.split("const ASCII:", 1)[1].split("= [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[\da-fA-F]{2},?\s*){7})\]", ascii_data)
    assert len(rows) == 95, len(rows)
    print(f"Dot glyphs from plugin-kit-materials {rev}")
    glyphs = {chr(32 + i): [int(n, 16) for n in re.findall(r"0x[\da-fA-F]{2}", line)]
              for i, line in enumerate(rows)}
    for glyph, source in (("★", "STAR"), ("☆", "HOLLOW"), ("▲", "UP"), ("▼", "DOWN")):
        line = re.search(rf"const {source}: \[u8; 7\] = (.*);", (PANEL / "presets.rs").read_text())[1]
        glyphs[glyph] = [int(n, 16) for n in re.findall(r"0x[\da-fA-F]{2}", line)]
    glyphs["▶"] = [0x10, 0x18, 0x1c, 0x1f, 0x1c, 0x18, 0x10]
    return glyphs


def glyph_paths(word, font_name):
    key = (word, font_name)
    if key in FONT_CACHE:
        return FONT_CACHE[key]
    font = FONTS[font_name]
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    parts, boxes = [], []
    x = 0
    for ch in word:
        name = cmap.get(ord(ch)) or cmap[ord("?")]
        glyph = glyphs[name]
        path, bbox = SVGPathPen(glyphs), BoundsPen(glyphs)
        glyph.draw(path)
        glyph.draw(bbox)
        if bbox.bounds:
            l, b, r, t = bbox.bounds
            boxes.append((x + l, b, x + r, t))
            parts.append(f'<path transform="translate({x} 0)" d="{path.getCommands()}"/>')
        x += glyph.width
    assert boxes, word
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes))
    result = "".join(parts), box, font["head"].unitsPerEm
    FONT_CACHE[key] = result
    return result


class Plate:
    def __init__(self, name, height=HEIGHT, width=WIDTH):
        self.name, self.height, self.width = name, height, width
        self.parts, self.ink = [], []
        self.ids = set()

    def add(self, s):
        self.parts.append(s)

    def rect(self, box, fill, stroke="none", sw=1, radius=0):
        l, t, r, b = box
        assert r > l and b > t, box
        self.add(f'<rect x="{l}" y="{t}" width="{r-l}" height="{b-t}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def circle(self, x, y, r, fill, stroke="none", sw=1):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def path(self, d, stroke, sw, fill="none", extra=""):
        self.add(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" {extra}/>')

    def caption(self, text, x, y, size=25, color=INK, room=None, anchor="middle", font="demi", layer="main"):
        shape, (l, b, r, t), em = glyph_paths(text, font)
        scale = size / em
        if room is not None:
            scale = min(scale, room / (r - l))
        left = x - (l if anchor == "start" else (l + r) / 2) * scale
        baseline = y + (b + t) * scale / 2
        self.add(f'<g transform="translate({left:.5f} {baseline:.5f}) scale({scale:.8f} {-scale:.8f})" fill="{color}">{shape}</g>')
        self.ink.append((text, (left + l*scale, baseline - t*scale,
                                 left + r*scale, baseline - b*scale), layer))

    def image(self, name, x, y, w, h, opacity=1, frame=None):
        path = ASSETS / (name + ".png")
        if frame is None:
            data = path.read_bytes()
        else:
            with Image.open(path) as atlas:
                width = atlas.width // 8
                assert (width,atlas.height) == (230,120)
                frame_image = atlas.crop((width*frame,0,width*(frame+1),atlas.height))
                output = BytesIO()
                frame_image.save(output,format="PNG")
                data = output.getvalue()
        png = base64.b64encode(data).decode()
        self.add(f'<image x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" opacity="{opacity}" href="data:image/png;base64,{png}"/>')

    def svg(self, width):
        height = round(width * self.height / self.width)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                f'viewBox="0 0 {self.width} {self.height}"><defs>{DEFS}</defs>'
                + "".join(self.parts) + "</svg>")

    def clearance(self):
        closest = 1000.0
        for (a, p, la), (b, q, lb) in itertools.combinations(self.ink, 2):
            if la != lb:
                continue
            dx = max(p[0] - q[2], q[0] - p[2], 0)
            dy = max(p[1] - q[3], q[1] - p[3], 0)
            clearance = math.hypot(dx, dy)
            cap = min(p[3]-p[1], q[3]-q[1])
            if clearance < cap/2 - .01:
                raise ValueError(f"{self.name}: {a!r} {p} / {b!r} {q}: {clearance:.1f} < {cap/2:.1f}")
            closest = min(closest, clearance / cap)
        return closest


def polar(r, a):
    angle = math.radians(a)
    return r * math.sin(angle), -r * math.cos(angle)


def recess(p, box):
    """An etched boundary and an inset clear edge in the same PMMA slab."""
    l, t, r, b = box
    p.rect(box, "url(#plate)", "#6eacb9", 1.1, 8)
    p.path(f"M{l+11} {b-5}H{r-11}", "#81cbdc", 1.2, extra='opacity=".31"')
    p.path(f"M{l+11} {t+5}H{r-11}", "#c4f1f5", 1.3, extra='opacity=".30"')


def screw(p, x, y, r=7):
    p.circle(x, y, r, "url(#steel)", "#283846")
    p.path(f"M{x-r*.55} {y+r*.3}l{r*1.1} {-r*.6}", "#16232f", 2)


def case(p):
    bottom = p.height
    p.path(f"M30 2H3078L3106 30V{bottom-30}L3078 {bottom-2}H30L2 {bottom-30}V30Z",
           "#6a9ca8", 2, "#0a1822")
    p.path(f"M40 12H3068L3094 38V{bottom-39}L3068 {bottom-12}H40L14 {bottom-39}V38Z",
           "#96d8e5", 2.3, "url(#case)")
    p.path(f"M35 28V{bottom-34}M3073 28V{bottom-34}", "#92c4cf", 2,
           extra='opacity=".62"')
    p.path("M43 119H3065", "#a0dce8", 1.7)
    p.path("M43 125H3065", "#0e2531", 3)
    p.path("M43 925H3065", "#0e2531", 5)
    if bottom > COMPACT:
        p.path("M42 1041H3066", "#81aeba", 1.15)
    for x in (155.4, 1087.8, 2020.2, 2952.6):
        screw(p, x, 108)
    p.rect((2578,24,2839,106), "url(#glass)", "#87c7d5", 1.4, 7)
    p.caption("CA-72",2708.5,53,40)
    p.caption("IDLE FOUNDRY",2708.5,84,19)
    p.caption("GLACIER OPTICS",1554,62,49,SLIT)


def guide(p, path, intensity="input"):
    # Shape and luminance are fixed silkscreen information about circuit topology.
    # The two sides are separate pieces of acrylic seated in the same milled channel.
    p.path(path, "#142b38", 15, extra='stroke-linejoin="round"')
    p.path(path, "#4c7685" if intensity == "input" else "#428396", 9,
           extra='stroke-linejoin="round"')
    p.path(path, "#80a9b1" if intensity == "input" else "#bafaff", 3.2,
           extra='stroke-linejoin="round"')


def upper_static(p):
    for l,t,r,b,title in (
        (44,151,351,908,"PERFORMANCE"),
        (369,151,1053,908,"OSCILLATORS"),
        (1070,151,1599,908,"MIXER"),
        (1616,151,2347,908,"FILTER"),
        (2364,151,2604,538,"VCA"),
        (2621,151,2894,538,"SYNTH OUTPUT"),
        (2364,555,2894,908,None),
        (2911,151,3063,908,"SYSTEM"),
    ):
        recess(p,(l,t,r,b))
        if title:
            p.caption(title,(l+r)/2,178,28,room=r-l-23)

    # Oscillator rows and the two lower inputs meet the same mixer bus.
    oscillator_labels = ((721,251), (620,453), (620,668))
    for index, (y, (label_x, label_y)) in enumerate(zip((341,557,772), oscillator_labels), 1):
        p.caption(f"OSC {index}",label_x,label_y,25)
        guide(p,f"M1027 {y}H1081")
        guide(p,f"M1376 {y}H1410")
    guide(p,"M1410 772V224")
    for y in (437,752):
        guide(p,f"M1434 {y}H1410")
    guide(p,"M1410 224H1950")
    guide(p,"M1950 224H2869","output")
    # Optical coupler at the ladder exit and a finished output face.
    p.path("M1941 211H1959L1964 224L1959 237H1941L1936 224Z",
           "#9dd9e5",1.8,"#426d7d")
    p.path("M1947 218H1953L1956 224L1953 230H1947L1944 224Z",
           "none",0,"#bafaff")
    p.path("M2867 217l14 7l-14 7Z","none",0,"#bafaff")

    p.caption("FILTER CONTOUR",2013,574,27)
    p.caption("LOUDNESS CONTOUR",2630,587,27)
    p.path("M2478 452V243 M2770 243V288",
           "#87bbc8",1.5,extra='stroke-dasharray="5 5"')
    # The return leaves the per-voice VCA before the voice sum and output block.
    p.path("M2540 224H2593V553H2886V914H1585V438H1564",
           "#acd7df",1.7,extra='stroke-dasharray="8 6" marker-end="url(#arrow)"')
    p.caption("FEEDBACK RETURN",2162,888,22)
    p.caption("QUALITY",2994,390,25)
    p.caption("ULTRA",2994,420,19)
    p.caption("HI",2946,474,19)
    p.caption("LO",2994,535,19)
    p.caption("POWER",2994,710,22)


LABELS = {
    "mod_mix": "MOD MIX", "osc_mod": "OSC MOD", "osc3_control": "OSC 3 CONTROL", "cutoff": "CUTOFF",
    "contour_amount": "CONTOUR AMOUNT", "filter_mode": "FILTER MODE", "filter_poles": "POLES",
    "ext_volume": "EXT INPUT", "ext_on": "EXT INPUT ON",
    "noise_volume": "NOISE LEVEL", "noise_on": "NOISE ON", "volume": "VOLUME", "main_output": "MAIN OUT",
    "keyboard_control_1": "KEY CONTROL 1", "keyboard_control_2": "KEY CONTROL 2", "filter_mod": "FILTER MOD",
    "feedback": "FEEDBACK", "osc1_volume": "OSC 1 LEVEL", "osc2_volume": "OSC 2 LEVEL",
    "osc3_volume": "OSC 3 LEVEL", "osc1_on": "ON", "osc2_on": "ON", "osc3_on": "ON",
    "double": "DETUNE", "pressure_mod": "PRESSURE MOD", "timbre_mod": "TIMBRE MOD",
    "octave_down": "−", "octave_up": "+",
}
for key in TABLE:
    if key.startswith("osc") and "_" in key:
        suffix = key.split("_", 1)[1]
        if suffix in ("range", "waveform", "frequency", "shape_mod", "timed"):
            LABELS[key] = "MOD" if suffix == "shape_mod" else suffix.upper()
    if re.fullmatch("(filter|loudness)_(attack|decay|sustain)", key):
        LABELS[key] = key.split("_")[1].upper()
    if re.fullmatch("lfo[1-4]_.+", key):
        LABELS[key] = key[5:].split("_", 1)[0].upper()
LABELS.update({"rail.prev": "‹", "rail.next": "›", "rail.settings": "⚙"})


def button(p, box, text, state="released", dot=False, layer="main"):
    l, t, r, b = box
    pressed = state == "pressed"
    ink = SLIT if state in ("selected", "focused") else INK
    if state == "disabled":
        ink = "#82868b"
    p.rect(box, "#1e2b38", "#6a8ca4" if state != "focused" else SLIT, 1.4, 8)
    hinge = t + (8 if pressed else 3)
    cap_bottom = b-(2 if pressed else 6)
    p.rect((l+4, hinge, r-4, cap_bottom), "url(#button)",
           "#8bb6d3" if state in ("selected","focused") else "#5b7c92", .8, 5)
    if state == "selected":
        p.path(f"M{l+9} {cap_bottom-3}H{r-9}","#bafaff",2.3)
    if text:
        if dot:
            dots(p,text,(l+4,hinge,r-4,cap_bottom),maximum=3)
        else:
            p.caption(text, (l+r)/2, (hinge+cap_bottom)/2, 24, ink, r-l-10, layer=layer)



def rocker(p, box, on=False, vertical=False):
    l,t,r,b=box
    p.rect(box,"#1e2c39","#6e93ac",1.3,5)
    if vertical:
        p.rect((l+4,t+(3 if on else 7),r-4,b-(7 if on else 3)),
               "url(#button)","#273947",1.2,3)
        y=(t+b)/2+(-4 if on else 4)
        p.path(f"M{l+7} {y}H{r-7}","#779eb8",2)
    else:
        p.rect((l+(7 if on else 3),t+4,r-(3 if on else 7),b-4),
               "url(#button)","#273947",1.2,3)
        x=(l+r)/2+(4 if on else -4)
        p.path(f"M{x} {t+7}V{b-7}","#779eb8",2)

def optical_knob(p, x, y, r, angle, selector=False):
    """Faceted PMMA barrel and smaller graphite core, in upper-left light."""
    def ring(radius, turn):
        return [(x+dx, y+dy) for dx,dy in
                (polar(radius, a+turn) for a in range(0,360,45))]
    def polygon(points):
        return "M"+"L".join(f"{u:.3f} {v:.3f}" for u,v in points)+"Z"

    turn = 22.5 + (angle or 0)
    outer, inner = ring(r,turn), ring(r*.73,turn)
    p.circle(x+3,y+5,r+1,"#142530")
    p.path(polygon(outer),"#6a9dab",1.6,"url(#crystal)")
    for index in range(8):
        nxt=(index+1)%8
        p.path(polygon([outer[index],outer[nxt],inner[nxt],inner[index]]),
               "#6595a4",.75,"none")
    p.path(polygon(inner),"#8ab9c0",1.4,"url(#crown)")
    if angle is not None:
        p.add(f'<g transform="translate({x} {y}) rotate({angle})">')
        p.path(f"M-3 {-r*.87}H3V{-r*.30}H-3Z","none",0,
               "#d4fcff" if selector else "#9dc9d0")
        p.add("</g>")


def window(p, box):
    p.rect(box, "url(#glass)", "#6d93ac", 1.7, 8)


def dots(p, text, box, maximum=4.2, align="centre", tint=AMBER):
    l, t, r, b = box
    pitch = min(maximum, (r-l-10)/(6*max(1,len(text))), (b-t-6)/9)
    points = [(6*i + k, j) for i, char in enumerate(text)
              for j, row in enumerate(GLYPHS.get(char, GLYPHS["?"]))
              for k in range(5) if row & (16 >> k)]
    if not points:
        return
    lo, hi = min(x for x, _ in points), max(x for x, _ in points)
    top, bot = min(y for _, y in points), max(y for _, y in points)
    x0 = l + 8 - lo*pitch if align == "left" else (l+r)/2 - (lo+hi)*pitch/2
    y0 = (t+b)/2 - (top+bot)*pitch/2
    for x, y in points:
        p.circle(round(x0 + x*pitch, 4), round(y0 + y*pitch, 4), round(pitch*.34, 4), tint)
    p.ink.append((text, (x0+(lo-.34)*pitch, y0+(top-.34)*pitch,
                        x0+(hi+.34)*pitch, y0+(bot+.34)*pitch), "dots"))


def segment(p, text, box, cells=3):
    l, t, r, b = box
    pitch = min(44, (r-l-14)/cells, (b-t-10)/1.23)
    cw, h, th = pitch*.68, pitch*53.76/44, pitch*.19
    hx = th/2 + 1.3
    y1, y2, y3, y4 = th/2+1.2, h/2-1.2, h/2+1.2, h-th/2-1.2
    rects = {"a":(hx,0,cw-2*hx,th), "g":(hx,h/2-th/2,cw-2*hx,th),
             "d":(hx,h-th,cw-2*hx,th), "f":(0,y1,th,y2-y1), "b":(cw-th,y1,th,y2-y1),
             "e":(0,y3,th,y4-y3), "c":(cw-th,y3,th,y4-y3)}
    shown = []
    for c in text:
        if c == "." and shown:
            shown[-1][1] = True
        else:
            shown.append([c, False])
    shown = ([[" ", False]]*cells + shown)[-cells:]
    for i, (c, point) in enumerate(shown):
        x = r-10-pitch*(cells-i)+(pitch-cw)/2
        p.add(f'<g transform="translate({x} {(t+b-h)/2}) skewX(-7)">')
        for k, (x1, y1, w, ht) in rects.items():
            p.rect((x1,y1,x1+w,y1+ht), AMBER if k in SEGMENTS.get(c,"") else "#332a21", radius=th/2)
        p.circle(cw+4.5,h-3,th*.55, AMBER if point else "#332a21")
        p.add("</g>")


def selector_print(p, cid, x, y, continuous=False):
    typ = ("RANGES" if cid.endswith("_range") else "POLES" if cid == "filter_poles" else
           "MODES" if cid == "filter_mode" else "WAVES3" if cid.startswith("osc3") else "WAVES12")
    if continuous and typ=="WAVES3":
        typ="WAVES3_CONTINUOUS"
    bank = [i.strip() for i in re.search(rf"const {typ}: \[&str; 6\] = \[(.*?)\];", ART)[1].split(",")]
    if continuous:
        p.path(f"M{x-75} {y-8} A76 76 0 0 1 {x+75} {y+7}", "#7fa8c4", 1.4)
    for a, item in zip(SIX, bank, strict=True):
        if item == '""':
            continue
        dx, dy = polar(84 if typ in ("POLES", "MODES") else 95, a)
        i, j = polar(61, a)
        k, l = polar(70, a)
        p.path(f"M{x+i} {y+j}L{x+k} {y+l}", "#a0caea", 1.6)
        if item.startswith('"'):
            p.caption(item[1:-1], x+dx, y+dy, 19, SLIT)
        else:
            path = re.search(rf'const {item}: &str = "([^"]+)"', ART)[1]
            p.add(f'<g transform="translate({x+dx} {y+dy}) scale(.75)">')
            p.path(path, SLIT, 2.3)
            p.add("</g>")


def timed_dial(p,x,y):
    raw=ART.split("const TIMED_NUMBERS:",1)[1].split("];",1)[0]
    labels={int(n):value for n,value in re.findall(r'\((\d+), "([^"]+)"\)',raw)}
    assert len(labels)==8
    for step in range(18):
        angle=-150+300*step/17
        dx,dy=polar(72,angle)
        ux,uy=polar(80 if step in labels else 77,angle)
        p.path(f"M{x+dx} {y+dy}L{x+ux} {y+uy}",SLIT,1.4)
        if step in labels:
            dx,dy=polar(92,angle)
            if dy>77:
                dx+=math.copysign(7,dx)
                dy=77
            p.caption(labels[step],x+dx,y+dy,13,SLIT)


def upper_parts(p, mode="hi"):
    bare = mode == "plate"
    for cid, c in TABLE.items():
        if c["surface"] != "upper":
            continue
        if cid=="quality_indicator" and mode=="hidden":
            continue
        if cid.endswith("_shape_mod") and mode != "continuous":
            continue
        if cid.endswith("_timed") and mode not in ("lo", "lo-idle"):
            continue
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        kind = c["kind"]
        label = LABELS.get(cid, c["label"])
        if kind in ("knob", "selector"):
            radius = 56 if r-l > 135 else 45 if kind == "selector" else 50
            p.circle(x,y,radius+9,"none","#6e92ab",1.25)
            if kind == "selector":
                selector_print(p,cid,x,y,mode=="continuous" and cid.endswith("_waveform"))
            elif mode=="lo" and cid in ("osc2_frequency","osc3_frequency"):
                timed_dial(p,x,y)
            else:
                for a in range(-125, 126, 25):
                    ax,ay = polar(radius+5,a)
                    bx,by = polar(radius+9,a)
                    p.path(f"M{x+ax} {y+ay}L{x+bx} {y+by}", "#9cc6e5", 1)
            if cid=="feedback" and mode!="feedback" and not bare:
                p.add('<g opacity=".54">')
            if kind=="selector":
                if mode in ("lo","lo-idle") and cid.endswith("_range"):
                    angle=SIX[0]
                elif mode=="continuous" and cid.endswith("_waveform"):
                    angle=SIX[0]+2.4*(SIX[1]-SIX[0])
                else:
                    angle=SIX[2]
            else:
                angle=-32
            if not bare:
                optical_knob(p,x,y,radius,angle if mode != "rest" else None,selector=kind=="selector")
            if cid=="feedback" and mode!="feedback" and not bare:
                p.add("</g>")
            if cid=="feedback":
                p.caption(label,x+65,y,23,anchor="start",room=104)
            elif cid=="contour_amount":
                p.caption(label,x-13,y+66,22,room=144)
            else:
                label_y = y-radius-22 if cid in ("ext_volume","noise_volume") else y+radius+22
                if mode=="lo" and cid in ("osc2_frequency","osc3_frequency"):
                    label_y = y+97
                p.caption(label,x,label_y,25)
        elif kind == "switch":
            size=(r-l-8,b-t-8) if cid != "power" else (46,109)
            if not bare:
                if cid == "osc3_control" and mode == "lo":
                    p.add('<g opacity=".48">')
                rocker(p,bounds((x,y),*size),
                       on=(cid=="ext_on" and mode=="feedback") or (cid=="power" and mode!="off"),
                       vertical=size[1]>size[0])
                if cid == "osc3_control" and mode == "lo":
                    p.add("</g>")
            if cid=="noise_type":
                p.caption("WHITE",x-72,y-18,20)
                p.caption("PINK",x-72,y+17,20)
            elif cid!="power":
                p.caption(label,x,y-size[1]/2-16,20)
            if cid == "power":
                p.caption("ON",x,y+71,20)
        elif kind=="button":
            if not bare:
                timed = cid.endswith("_timed")
                active = mode in ("lo","continuous")
                button(p,bounds((x,y),60,24),"","selected" if active else "released")
                if active:
                    p.rect((x-22,y-5,x+22,y+5),"#a26331",radius=2)
                if timed:
                    # The source's initial division is a quarter note.
                    p.caption(chr(0x1d15f),x+54,y,39,anchor="start",font="notes")
                else:
                    p.caption("MOD",x+39,y,21,anchor="start")
        elif kind=="lamp":
            if bare:
                if cid=="overload":
                    p.caption("OVERLOAD",x,y-28,20)
                continue
            if cid=="quality_indicator":
                p.circle(x,y,48,"#20313e","#7195ae",2)
                if mode in ("lo", "lo-idle"):
                    p.image("hamster-wheel",x,y,90/.99,90/.99)
                    if mode=="lo-idle":
                        w=27
                        h=w*289/300
                        p.image("hamster-asleep",x,y+45*.91-h/2,w,h)
                    else:
                        w=45*.95
                        h=w*120/230
                        climb=math.radians(12)
                        foot=45*.91-h/2
                        dx,dy=foot*math.sin(climb),foot*math.cos(climb)
                        p.add(f'<g transform="rotate(-12 {x+dx} {y+dy})">')
                        p.image("hamster-run",x+dx,y+dy,w,h,frame=3)
                        p.add("</g>")
                elif mode=="ultra":
                    p.image("tesla-bezel-on",x,y,91,85)
                    p.image("tesla-lens-on",x,y,76,74)
                elif mode in ("rest","shutter"):
                    quality_shutter(p,x,y)
                else:
                    active = "off" if mode=="off" else "on"
                    p.image(f"ultra-bezel-{active}",x,y,88,82)
                    p.image(f"ultra-lens-{active}",x,y,67,65)
            else:
                lamp(p,x,y,22 if cid=="power_lamp" else 16,level=.85 if (cid=="power_lamp" and mode not in ("off","rest")) or (cid=="overload" and mode=="feedback") else 0)
                if cid == "overload":
                    p.caption("OVERLOAD", x, y-28, 20)
        elif kind=="toggle" and not bare:
            toggle(p,x,y,-1 if mode=="ultra" else 1 if mode in ("lo","lo-idle") else 0)
        elif kind=="jack":
            if not bare:
                p.image("jack",x,y,65,65,.5)
            p.caption("PHONES",x,y+53,22,"#a0a1a5")
        if not bare:
            p.ids.add(cid)


def quality_shutter(p,x,y):
    p.circle(x,y,43,"url(#steel)","#1b2a37",2)
    for angle in range(0,360,45):
        p.add(f'<g transform="translate({x} {y}) rotate({angle})">')
        p.path("M2 -2 Q11 -21 14 -40", "#1d2c39", 2)
        p.path("M4 -3 Q14 -22 16 -39", "#618198", .8)
        p.add("</g>")
    p.circle(x,y,3,"#1b2834")


def toggle(p, x, y, position, sideways=False):
    p.circle(x,y,23,"url(#steel)","#1d2a37",1.3)
    p.circle(x,y,14,"#1f2f3c","#759ab4",1)
    dx,dy=(28*position,0) if sideways else (0,28*position)
    p.path(f"M{x} {y}l{dx} {dy}","#6d94ad",13,extra='stroke-linecap="round"')
    p.circle(x+dx,y+dy,9,"url(#steel)","#2b3e4d",1)


def lamp(p,x,y,r,level=0):
    p.circle(x,y,r+4,"url(#steel)","#1a2632",1)
    p.circle(x,y,r,"url(#lamp_off)","#352315",1)
    if level:
        p.add(f'<g opacity="{level}">')
        p.circle(x,y,r,"url(#lamp_on)","#352315",1)
        p.add("</g>")


def rail(p, standalone, active=None, macro=False, name="INIT", typing=False):
    key_source = "KEYS_FX" if standalone else "KEYS"
    bank = STRIP.split(f"const {key_source}:",1)[1].split("];",1)[0]
    names = {"keyboard": "keys", "mpe": "exp"}
    for x, w, name_key in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)",bank):
        x,w,key=float(x),float(w),name_key.lower()
        cid="rail."+names.get(key,key)
        selected=cid=="rail."+str(active) or (cid=="rail.macro" and macro)
        button(p,bounds((x,980),w,62),{"rail.prev":"‹","rail.next":"›","rail.settings":"SET",
                                      "rail.star":"☆"}.get(cid,TABLE[cid]["label"]),
               "selected" if selected else "released",dot=cid=="rail.star")
        p.ids.add(cid)
    nw=1582 if standalone else 1682
    win=(262,955,262+nw,1005)
    window(p,win)
    dots(p,name,win,maximum=5.2)
    p.ids.add("rail.name")
    if standalone:
        for cid in ("standalone.tempo","standalone.typing","standalone.midi","standalone.panic"):
            c=TABLE[cid]
            x,y=c["pos"]
            if cid.endswith("tempo"):
                win=bounds((x,y),249,70)
                window(p,win)
                dots(p,"120 BPM" if name else "",win)
            else:
                keyboard_icon = cid=="standalone.typing"
                state = "selected" if keyboard_icon and typing else "released"
                button(p,bounds((x,y),86,62),"" if keyboard_icon else c["label"],state)
                if keyboard_icon:
                    p.rect(bounds((x,y),46,28),"none",INK,2.6,4)
                    for row in range(2):
                        for col in range(6):
                            p.rect(bounds((x-14.8+6*col,y-5.8+6*row),3.4,3.4),INK)
                    p.rect(bounds((x,y+7.2),22,3.4),INK)
            p.ids.add(cid)


def lower_frame(p, left, top, right, bottom, heading=None):
    recess(p,(left,top,right,bottom))
    if heading:
        p.caption(heading,(left+right)/2,top+22,25,SLIT,layer="head")


def key_shape(c, pressed=False):
    l,t,r,b=c["hit"]
    y=b-(20 if pressed else 0)
    if c["kind"]=="black_key":
        return f"M{l} {t}H{r}V{y}H{l}Z"
    black=[k["hit"] for k in TABLE.values() if k["kind"]=="black_key"]
    left=next((z[2]+3 for z in black if z[0]<l<z[2]),l)
    right=next((z[0]-3 for z in black if z[0]<r<z[2]),r)
    step=t+(b-t)*.66+5
    return f"M{left} {t}H{right}V{step}H{r}V{y}H{l}V{step}H{left}Z"


def keyboard(p, held=False):
    for kind in ("white_key","black_key"):
        for cid,c in TABLE.items():
            if c["kind"]!=kind:
                continue
            pressed=held and cid in {"key.3","key.8"}
            p.path(key_shape(c,pressed),"#2a2a31",.8,
                   "url(#ivory)" if kind=="white_key" else "url(#button)")
            p.ids.add(cid)


def inert_nut(p, x, y):
    # art::column calls art::jack at 50% opacity with a 22-unit ring.
    r = 22
    nut = [polar(r+6, a) for a in range(30,360,60)]
    p.add('<g opacity=".5">')
    p.path("M"+"L".join(f"{x+dx} {y+dy}" for dx,dy in nut)+"Z",
           "#222b30",1.5,"url(#steel)")
    p.circle(x+3,y+4,r+1,"#12212a")
    p.circle(x,y,r,"url(#steel)","#222b30",1.5)
    p.circle(x,y,r*.66,"none","#222b30",3)
    p.circle(x,y,r*.36,"#10161b")
    p.add("</g>")


def held_velocity(view):
    # An idle instrument has no meter reading. The held-key illustrations show a sample strike.
    return 6 if view in ("02-standalone-typing","08-lo-timed-and-held") else 0


def lower_control(p,cid,preview=True):
    c=TABLE[cid]
    kind=c["kind"]
    x,y=c["pos"]
    l,t,r,b=c["hit"]
    w,h=r-l,b-t
    label=LABELS.get(cid,c["label"])
    if c["surface"]=="lfo" and cid.endswith(("_level", ".modulates")):
        label="LEVEL" if cid.endswith("_level") else label
    if kind in ("knob","selector"):
        rad=min(w*.4,h*.43)
        inactive = cid in ("voices","double") and "stereo-poly" not in p.name
        if inactive:
            p.add('<g opacity=".55">')
        optical_knob(p,x,y,rad,-29 if preview else None,selector=kind=="selector")
        p.caption(label,x,y-rad-16,22,room=194)
        if inactive:
            p.add("</g>")
        if c["surface"]=="lfo" and kind=="selector":
            for a in (-83.75,-50.25,-16.75,16.75,50.25,83.75):
                ax,ay=polar(rad+10,a)
                bx,by=polar(rad+16,a)
                p.path(f"M{x+ax} {y+ay}L{x+bx} {y+by}",SLIT,1.7)
    elif kind=="toggle":
        toggle(p,x,y,0,sideways=True)
        if c["surface"] == "wheels":
            p.caption("PRIORITY",113,y,23)
            for text,dx,dy in (("LOW",-44,37),("LAST",0,-39),("HIGH",44,37)):
                p.caption(text,x+dx,y+dy,17)
        else:
            p.caption(label,x,y-68,20,room=105)
            for text,dx,dy in (("FREE",-70,0),("RETRIG",0,-40),("ENV",66,0)):
                p.caption(text,x+dx,y+dy,15,room=57)
    elif kind=="wheel":
        p.rect((x-35,t+6,x+35,b-5),"#21303d","#799eb8",1.6,24)
        p.rect((x-30,t+19,x+30,b-26),"url(#steel)","#273947",1.4,22)
        for py in range(int(t+35),int(b-36),12):
            p.path(f"M{x-26} {py}h52","#334a5a",2)
        p.caption(label,x,b+6,20,room=111)
    elif kind=="jack":
        if c["states"] == ["inactive"]:
            # Same centre, radius, nut and 50% opacity as the panel's non-interactive fittings.
            inert_nut(p,x,y)
            p.ids.add(cid)
            return
        rr=min(w,h)*.36
        p.circle(x,y,rr,"url(#steel)","#20313e",2)
        p.circle(x,y,rr*.49,"#121e29")
        if cid.endswith("_level"):
            p.caption("LEVEL",x,y+43,19)
    elif kind=="lamp":
        lit = preview and held_velocity(p.name) >= int(cid.rsplit(".",1)[1])
        p.rect((l,t,r,b), "#f67838" if lit else "#302226",radius=3)
    elif kind in ("button","tab","switch"):
        selected = ("global.voice_mode.poly", "global.stereo_mode.double") if "stereo-poly" in p.name else (
            "global.voice_mode.mono", "global.stereo_mode.scatter",
        )
        state="selected" if preview and cid in (*selected,"global.auto_gain.on","arp.up") else "released"
        size=(w,h)
        if c["surface"]=="wheels":
            p.caption(label,151 if cid in ("glide_on","decay_on") else 105,y,22,room=99)
            label=""
        button(p,bounds((x,y),*size),label,state)
    elif kind in ("display","field"):
        window(p,(l,t,r,b))
        if cid.endswith(".scope"):
            p.caption(f"LFO {cid[3]}",l+65,t+24,25,SLIT)
            for sx in (l+10,r-10):
                for sy in (t+10,b-10):
                    screw(p,sx,sy,4.4)
            p.circle(x,y+2,65,"none","#6891aa",2)
            for a in range(0,360,60):
                dx,dy=polar(66,a)
                p.path(f"M{x} {y+2}l{dx} {dy}","#2f4d5e",1)
            if preview:
                points=" ".join(f"{l+15+i*6:.2f},{y+28*math.sin(i*.16):.2f}" for i in range(69))
                p.add(f'<polyline points="{points}" fill="none" stroke="{AMBER}" stroke-width="2.4"/>')
        elif cid=="global.voice_field":
            if preview:
                for dx in (-380,-140,0,180,405):
                    p.circle(x+dx,y,9,AMBER)
        elif cid=="exp.response":
            p.path(f"M{l+20} {b-20}Q{x} {b-50} {r-20} {t+20}",AMBER if preview else "#394652",2.8)
        elif cid.startswith("global.") or cid.endswith(".readout"):
            sample = {"global.auto":"ON", "global.voices":"1", "arp_rate.readout":"16",
                      "arp_octaves.readout":"1", "arp_gate.readout":"50"}.get(cid,"0.00")
            segment(p,sample if preview else "",(l,t,r,b),4 if w>175 else 3)
        else:
            values={"keyboard_range":"F2 - C6", "exp.input":"MPE AUTO","exp.last":"NO INPUT",
                    "exp.modulates":"MODULATES","fx.slot1.name":"EMPTY","fx.slot2.name":"EMPTY",
                    "fx.slot3.name":"EMPTY","fx.slot4.name":"EMPTY"}
            if cid=="keyboard_range":
                # A 5 × 7 display uses the glass's full cap height.
                dots(p,values[cid] if preview else "",(l,t-2,r,b+2),maximum=4.2)
            else:
                dots(p,values.get(cid,label) if preview else "",(l,t,r,b))
    p.ids.add(cid)


def lower(p,page,macro=False,held=False,typing=False):
    lower_frame(p,44,1047,360,1768,"MACRO" if macro else None)
    for cid,c in TABLE.items():
        if c["surface"]==("macro" if macro else "wheels"):
            lower_control(p,cid)
    if not macro:
        for y in (1188,1268,1348):
            for x in (206,306):
                screw(p,x,y,5)
        for x in (61.5,183.5):
            for y in (1486,1710):
                screw(p,x,y,5)
        p.caption("VELOCITY",219,1417,18)
    lower_frame(p,376,1047,3060,1757)
    if page=="keys":
        keyboard(p,held)
        sections=STRIP.split("const SECTIONS:",1)[1].split("];",1)[0]
        bounds_by_section=[tuple(map(float,pair)) for pair in re.findall(r"\(([\d.]+), ([\d.]+),",sections)]
        cv=sum(bounds_by_section[1])/2
        ci=sum(bounds_by_section[2])/2
        p.caption("OCTAVE",cv,1074,28)
        if typing:
            p.caption("A = C3 · Z / X OCTAVE",ci,1074,18)
    for cid,c in TABLE.items():
        if c["surface"]==page and c["kind"] not in ("white_key","black_key"):
            lower_control(p,cid)
    if page=="lfo":
        for x in (397,1067,1737,2407):
            p.path(f"M{x} 1063V1742","#6e8da5",1.4)
    if page=="global":
        for x in (990,2360):
            p.path(f"M{x} 1063V1742","#6e8da5",1.4)


def resize_grip(p):
    c=TABLE["resize_grip"]
    x,y=c["pos"]
    y += p.height-HEIGHT
    for i in range(3):
        k=i*9
        p.path(f"M{x-20+k} {y+19}l26 -26 M{x-19+k} {y+20}l26 -26",
               "#9ac4e3",1.4)
    p.ids.add(c["id"])


def instrument(name,page="global",standalone=False,compact=False,mode="hi",macro=False,held=False,typing=False):
    p=Plate(name,COMPACT if compact else HEIGHT)
    case(p)
    upper_static(p)
    upper_parts(p,mode)
    rail(p,standalone,None if compact else page,macro,typing=typing)
    resize_grip(p)
    if not compact:
        lower(p,page,macro,held,typing)
    return p


def drawer(p, page):
    depth = {"arp": 265, "fx": 170, "fx_pins": 370}[page]
    lower_frame(p,372,1041,3080,1041+depth)
    for cid,c in TABLE.items():
        if c["surface"]==page:
            if page=="fx_pins":
                # Theme proposal shows a populated set of four pins in each live slot.
                if c["kind"]=="field":
                    window(p,c["hit"])
                    dots(p,"0.50",c["hit"],maximum=2.6)
                    p.ids.add(cid)
                else:
                    lower_control(p,cid)
            else:
                lower_control(p,cid)


def preset_drawer(p,state):
    # SEARCH, TAGS, LIST and STATUS geometry comes directly from the stock drawer.
    p.rect((34,1041,3074,1758),"#2b3d4c","#779cb6",2,10)
    regions=[(63,1092,750,1139),(63,1151,750,1748),(814,1092,2290,1748),(2354,1285,3032,1748)]
    for region in regions:
        window(p,region)
    for x,text in ((63,"FIND"),(814,"PRESETS"),(2354,"PRESET")):
        p.caption(text,x,1072,25,SLIT,anchor="start",layer="drawer")
    for cid,c in TABLE.items():
        if c["surface"]!="presets":
            continue
        if c["kind"]=="field":
            dots(p,"SEARCH" if state=="list" else "",regions[0],align="left")
        elif c["kind"]=="tab":
            text={"presets.favourites":"FAVOURITES"}.get(cid,c["label"])
            dots(p,text,c["hit"],maximum=3)
        elif cid=="presets.update":
            dots(p,"CHECK",c["hit"],maximum=3)
        else:
            button(p,c["hit"],c["label"],layer="drawer")
        p.ids.add(cid)
    categories=("BASS", "LEAD", "KEYS", "PAD", "SEQUENCE")
    for i, text in enumerate(categories):
        dots(p,text,(78,1161+i*38,380,1196+i*38),align="left")
    if state=="midi":
        rows=("CUTOFF                      CC 74        64",
              "MODULATION WHEEL            CC  1        RESERVED",
              "VOLUME                      CC  7        100",
              "PRESET NEXT                 unassigned",
              "PRESET PREV                 unassigned")
        notes=("MIDI LEARN","ENTER TO LEARN","ESC TO CANCEL","DELETE TO REMOVE")
        group="midi_list"
    else:
        rows=("▶ ★ INIT                  FACTORY",
              "  ☆ SILVER LEAD           FACTORY  LEAD",
              "  ☆ PRISM KEYS            YOURS    KEYS",
              "  ☆ ICE SHELF            YOURS    BASS")
        notes={"list":("INIT","FACTORY","UP TO DATE"),
               "edit":("SAVE AS","PRISM KEYS_","KEYS","ENTER TO SAVE","ESC TO CANCEL"),
               "delete":("DELETE PRISM KEYS?","ENTER TO DELETE","ESC TO CANCEL")}[state]
        group="preset_list" if state=="list" else "preset_edit"
    for i,text in enumerate(rows):
        dots(p,text,(846,1145+i*39,2250,1182+i*39),align="left")
    for i,text in enumerate(notes):
        dots(p,text,(2380,1298+i*47,3010,1343+i*47),align="left")
    p.ids.update(k for k,c in TABLE.items() if c["surface"]==group)


def dialog(p, view):
    source, g = geometry_contract()
    x,y,w,h = (g[k] for k in ("X","Y","WIDTH","HEIGHT"))
    p.rect((1,1,3107,p.height-1),"#162430c8",radius=60)
    p.rect((x,y,x+w,y+h),"#2c3f4e","#7fa8c4",3,20)
    p.caption("AUDIO & MIDI",x+55,y+85,52,SLIT,anchor="start",layer="modal")
    p.caption("ALSA · Click a value to choose; Tab selects a setting; Enter opens its list",
              x+55,y+153,31,anchor="start",layer="modal")
    values=("System default (Studio interface)","Stereo 1 / 2","DISABLED","Input is disabled",
            "Device default","256 frames","Automatic (first available; 12 detected)","ALL",
            "120 BPM (the arpeggiator's; applied at once)")
    rows=sorted((c for c in TABLE.values() if c["surface"]=="standalone_settings" and c["kind"]=="field"),
                key=lambda c:c["pos"][1])
    for i,(c,value) in enumerate(zip(rows,values)):
        l,t,r,b=c["hit"]
        focus = i == {"devices":0,"page-end":0,"tempo":8,"midi-devices":6}.get(view,-1)
        row = (l+35,t,r-35,b-12)
        p.rect(row,"#294d60" if focus else "url(#glass)",radius=8)
        p.caption(c["label"],x+65,t+39,30,anchor="start",layer="modal")
        p.caption(value,g["VALUE_X"],t+39,33,room=r-g["VALUE_X"]-140,
                  anchor="start",font="book",layer="modal")
        dx=g["NEXT_X"]
        p.path(f"M{dx-12} {t+31}h24l-12 16Z","none",0,SLIT)
        p.ids.add(c["id"])
    for cid in ("refresh","cancel","apply_done"):
        c=TABLE["standalone_settings."+cid]
        state = "released"
        if cid == "refresh" and view == "refresh":
            state = "focused"
        if cid == "apply_done":
            state = {"apply":"focused","applying":"disabled","error":"disabled"}.get(view,state)
        button(p,c["hit"],"APPLY" if cid=="apply_done" and view in ("apply","applying","error")
               else c["label"],state,layer="modal")
        p.ids.add(c["id"])
    by=g["ROW_Y"]+9*g["ROW_H"]+50
    status = ("ERROR    Audio has not started" if view=="error" else
              "RUNNING    48000 Hz · actual callback 256 frames · buffer duration 5.33 ms")
    p.caption(status,x+55,by,34,SLIT,anchor="start",layer="modal")
    if view=="error":
        p.caption("Selected output device is unavailable",x+55,by+67,30,SLIT,anchor="start",layer="modal")
    p.caption("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
              x+55,by+135,27,anchor="start",layer="modal")
    p.ids.update("standalone_settings."+id for id in ("audio_backend","status","error"))
    if view not in ("devices","tempo","page-end","midi-devices"):
        return
    visible=4 if view=="midi-devices" else 10
    row={"devices":0,"page-end":0,"tempo":8,"midi-devices":6}[view]
    width=g["X"]+g["WIDTH"]-g["VALUE_X"]-10
    left=g["VALUE_X"]-25
    height=visible*64+72
    top=max(g["Y"]+190,min(g["ROW_Y"]+(row+1)*g["ROW_H"],g["BUTTON_Y"]-height-15))
    p.rect((left,top,left+width,top+height),"#243a48","#95c1e0",3,8)
    tempo_range = re.search(r"TEMPO_LIST: .* = \((\d+), (\d+), (\d+)\)", source)
    lo, hi, step = map(int, tempo_range.groups())
    tempos = list(range(lo, hi+1, step))
    if row==0:
        devices = ["System default (Studio interface)"] + [f"Studio interface {i:02d}" for i in range(1,24)]
        at_last_page = view=="page-end"
        options = devices[-visible:] if at_last_page else devices[:visible]
        focus = visible-1 if at_last_page else 0
        chosen = None if at_last_page else 0
    elif row==6:
        options=("Automatic","Keyboard A","Keyboard B","MIDI Bridge")
        chosen, focus = 1, 2
    else:
        focus = visible-1
        first = max(0,tempos.index(120)-focus)
        options = [f"{bpm} BPM" for bpm in tempos[first:first+visible]]
        chosen = focus
    for i, val in enumerate(options):
        yy=top+i*64
        if i==focus:
            p.rect((left+4,yy+2,left+width-4,yy+62),"#354c5d",radius=4)
        if i==chosen:
            p.path(f"M{left+28} {yy+31}l11 11l22 -25",SLIT,4)
        p.caption(val,left+85,yy+32,32,anchor="start",font="book",layer="menu")
    split=left+width/2
    cap=top+visible*64+36
    p.ids.add("standalone_settings.menu_choice")
    if view == "midi-devices":
        p.caption("Click to select inputs; click outside to finish",left+30,cap,27,
                  SLIT,anchor="start",layer="menu")
    else:
        p.path(f"M{split} {cap-34}v68","#777d83",1)
        p.caption("↑ Previous page",(left+split)/2,cap,29,SLIT,layer="menu")
        p.caption("Next page ↓",(split+left+width)/2,cap,29,SLIT,layer="menu")
        p.ids.update("standalone_settings."+i for i in ("menu_previous","menu_next"))


def ultra_notice(p, splits):
    raw=(PLUGIN/"editor.rs").read_text().split("fn ultra_note_lines(",1)[1].split("\n}\n",1)[0]
    strings=lambda s: re.findall(r'"([^"\n]+)"\s*,\s*Tone::\w+',s)
    both,rest=raw.split("if splits {",1)
    first,rest=rest.split("} else {",1)
    second,closing=rest.split("lines.extend([",2)[1:]
    lines=strings(both)+strings(first if splits else second)+strings(closing)
    x,y=TABLE["quality_indicator"]["pos"]
    right=x-83
    left=right-1360
    y-=52
    p.rect((left,y,right,y+67+43*len(lines)),"#273a48","#80a8c4",3,13)
    for i,line in enumerate(lines):
        color=SLIT if i in (0,len(lines)-1) else INK
        p.caption(line,left+28,y+39+43*i,29,color,room=right-left-56,anchor="start",layer="ultra")
    p.ids.add("notices.ultra_notice_dismiss")


def menu(p, name, lines, right, top, width=630, focus=0, surface=None):
    if not lines:
        return
    l,r=right-width,right
    h=42
    p.rect((l,top,r,top+20+h*(len(lines)+1)),"#243644","#7297b1",2,9)
    p.caption(name,l+18,top+26,25,SLIT,anchor="start",layer=f"menu{xid(right,top)}")
    for i,text in enumerate(lines):
        mid=top+19+h*(i+1)
        if i==focus:
            p.rect((l+8,mid-18,r-8,mid+18),"#375668",radius=4)
        p.caption(text,l+20,mid,25,room=width-44,anchor="start",font="book",layer=f"menu{xid(right,top)}")
    if surface:
        p.ids.update(k for k,c in TABLE.items() if c["surface"]==surface)


def xid(right,top):
    return f"-{right}-{top}"


def fx_browser(p,state):
    # Slot one, clamped list rectangle from strip/fx.rs::list_rect.
    left,top=380,1211
    lower_frame(p,left,top,left+1480,top+540)
    window(p,(left+20,top+20,left+1460,top+520))
    lines={
        "pick":("FIND","NAME          MAKER          TYPE          RECENT",
                "  ROOM REVERB          DEMO         REVERB       CLAP",
                "▶ SPRING TANK          DEMO         REVERB       VST3",
                "  STEREO DELAY         DEMO         DELAY        CLAP",
                "ENTER TO LOAD    ESC TO CLOSE"),
        "params":("PARAMETERS   ·   SEARCH","ALL PARAMETERS      PINNED PARAMETERS",
                  "▶ MIX                                            0.45",
                  "  DECAY                                          2.10 S",
                  "PIN    REPIN    UNPIN      - STEP +"),
        "error":("EFFECT UNAVAILABLE","THE EFFECT COULD NOT BE OPENED",
                 "RETRY    REPLACE    REMOVE","REMOVE EFFECT?    ENTER TO CONFIRM"),
    }[state]
    for i,text in enumerate(lines):
        dots(p,text,(left+39,top+35+52*i,left+1430,top+84+52*i),align="left")
    p.ids.update(k for k,c in TABLE.items() if c["surface"]=="fx_browser")


def studies():
    p=Plate("physical-studies",920)
    case(p)
    for i,title in enumerate(("OPTICAL CAP / SELECTOR","ROCKER / BAT / BUTTON","LAMP / SMOKED GLASS",
                              "WHEEL / JACK / TRIM","KEY TRAVEL")):
        l=45+607*i
        lower_frame(p,l,166,l+590,879,title)
    optical_knob(p,200,324,50,-60)
    optical_knob(p,442,324,45,35,selector=True)
    p.caption("CONTINUOUS KNOB",200,411,23)
    p.caption("DETENT",442,411,23)
    for i,angle in enumerate((-150,-75,0,75,150)):
        optical_knob(p,103+115*i,550,37,angle)
    p.caption("ROTATION STUDY",333,618,24)
    for i,s in enumerate(("released","pressed")):
        y=305+i*117
        rocker(p,bounds((815,y),110,50),on=i==1)
        button(p,bounds((1090,y),111,62),"KEY",s)
        p.caption(s.upper(),950,y+47,22)
    for i,pos in enumerate((-1,0,1)):
        x=770+i*168
        toggle(p,x,645,pos)
        p.caption(("UP","MID","DOWN")[i],x,718,22)
    for i in range(4):
        x=1333+i*143
        lamp(p,x,313,24,level=(0,.22,.55,1)[i])
        p.caption(("OFF","DIM","MID","BRIGHT")[i],x,369,21)
    window(p,(1320,461,1765,548))
    dots(p,"120 BPM",(1320,461,1765,548))
    window(p,(1426,587,1658,675))
    segment(p,"-100",(1426,587,1658,675),4)
    p.caption("SOURCE DISPLAY GLYPHS",1543,730,21)
    p.rect((1940,276,2010,542),"url(#steel)","#1d242e",3,24)
    for y in range(295,528,13):
        p.path(f"M1947 {y}h56","#36414e",2)
    p.caption("WHEEL",1975,600,23)
    p.circle(2170,332,33,"url(#steel)","#182332",2)
    p.circle(2170,332,17,"#121721")
    p.caption("ROUTING JACK",2170,406,22)
    p.image("jack",2328,332,65,65,.48)
    p.caption("INERT PHONES",2328,406,21)
    p.path("M2200 725l21 21m-10-28l21 21m-10-28l21 21","#a5abb4",3)
    p.caption("RESIZE GRIP",2215,786,22)
    for x, title in ((2162,"GLIDE"),(2327,"DECAY")):
        inert_nut(p,x,524)
        p.caption(title,x,571,23)
    screw(p,2215,627)
    p.caption("CASE SCREW",2215,660,22)
    # Draw the released and depressed pairs at the same dimensions as the keybed.
    natural, sharp = TABLE["key.1"], TABLE["key.2"]
    for i, pressed in enumerate((False, True)):
        x, y = 2534+i*274, 215
        for key in (natural, sharp):
            t = key["hit"][1]
            shift_x = x-natural["hit"][0]
            p.add(f'<g transform="translate({shift_x} {y-t})">')
            p.path(key_shape(key,pressed),"#2a2a31",1.4,
                   "url(#ivory)" if key["kind"]=="white_key" else "url(#button)")
            p.add("</g>")
        wing = x+145
        slope = 14 if pressed else 0
        p.path(f"M{wing} 756l99 {slope}v12l-99 {-slope}Z",
               "#28303a",1.6,"url(#ivory)")
        p.caption("DEPRESSED" if pressed else "RELEASED",x+67,851,23)
    return p


def make_plates():
    yield instrument("01-global")
    yield instrument("02-keys","keys")
    yield instrument("02-standalone-typing","keys",standalone=True,held=True,typing=True)
    yield instrument("03-lfo","lfo")
    yield instrument("04-expression","exp")
    yield instrument("05-macros",macro=True)
    yield instrument("05-stereo-poly")
    yield instrument("06-collapsed-host",compact=True)
    yield instrument("07-collapsed-standalone",standalone=True,compact=True)
    yield instrument("08-lo-timed-and-held","keys",mode="lo",held=True)
    yield instrument("09-continuous-waveform",mode="continuous")
    yield instrument("09-lo-timed-off",mode="lo-idle")
    yield instrument("09-power-off",mode="off")
    yield instrument("09-feedback-return-open",mode="feedback")
    yield instrument("09-quality-shutter",mode="shutter")
    yield instrument("09-quality-hidden",mode="hidden")
    for state,number in (("arp",10),("fx",11),("fx_pins",12)):
        p=instrument(f"{number:02}-{state}","global",standalone=state!="arp")
        drawer(p,"fx" if state=="fx_pins" else state)
        if state=="fx_pins":
            drawer(p,state)
        yield p
    for state in ("pick","params","error"):
        p=instrument(f"13-fx-{state}",standalone=True)
        drawer(p,"fx")
        fx_browser(p,state)
        yield p
    for state in ("list","edit","delete","midi"):
        p=instrument(f"14-preset-{state}")
        preset_drawer(p,state)
        yield p
    p=instrument("15-settings",standalone=True)
    menu(p,"SETTINGS",("CLASSIC","REALISTIC","INSTALLED LOOKS","STANDARD / LARGE LETTERING",
                       "STANDARD / QUIET PRINT","HARDWARE / SEMITONE DIALS","WINDOW SIZE",
                       "MOD WHEEL SOURCE","MPE OPTIONS","HOVER CABLES","AUDIO & MIDI",
                       "AGENTS","WHAT'S NEW"),3034,1017,725,focus=10,surface="settings")
    yield p
    p=instrument("16-settings-submenu")
    menu(p,"SETTINGS",("WINDOW SIZE","MOD WHEEL SOURCE","MPE OPTIONS","WHAT'S NEW"),3034,1017,570,focus=1,surface="settings")
    menu(p,"MOD WHEEL SOURCE",("CC 1 · MODULATION","CHANNEL PRESSURE","PITCH BEND","OTHER CC",
                               "MIDI LEARN","CANCEL LEARN","REMOVE","MIDI LIST"),2448,1094,555,surface="settings_submenu")
    yield p
    p=instrument("17-parameter-menu",mode="continuous")
    menu(p,"OSCILLATOR 1 WAVEFORM",("STEPPED","CONTINUOUS","MIDI LEARN","MODULATES"),
         1100,420,528,1,"parameter_menu")
    yield p
    for name,heading,lines in (
        ("glide", "GLIDE RANGE", ("NORMAL","LONG","MIDI LEARN")),
        ("bend", "PITCH BEND RANGE", ("2 SEMITONES","7 SEMITONES","12 SEMITONES","MIDI LEARN")),
        ("quality", "QUALITY", ("SHOW QUALITY INDICATOR","MIDI LEARN")),
    ):
        p=instrument(f"17-context-{name}")
        menu(p,heading,lines,2976 if name=="quality" else 676,558 if name=="quality" else 415,
             620 if name=="quality" else 535,surface="parameter_menu")
        yield p
    p=instrument("18-lfo-context","lfo")
    menu(p,"LFO 1 WAVEFORM",("STEPPED","CONTINUOUS","REVERSE","COLOUR","EDGES"),
         928,1197,480,1,"lfo_menu")
    yield p
    p=instrument("19-live-routing","lfo")
    p.path("M643 1612C701 1450 1734 1522 1838 1280S1940 577 1940 351","#15212c",8)
    p.path("M643 1612C701 1450 1734 1522 1838 1280S1940 577 1940 351",ROUTE,3.5)
    p.circle(1940,351,68,"none",ROUTE,3.5)
    menu(p,"CUTOFF MODULATION",("LFO 1 · DEPTH +12%","ASSIGN","REMOVE","REMOVE ALL",
                                "TYPE VALUE","MIDI LEARN"),2700,404,490,0,"modulation_overlay")
    yield p
    p=instrument("19-live-entry")
    menu(p,"CUTOFF VALUE",("Frequency in Hz","1440_","ENTER TO SET","ESC TO CANCEL"),2530,404,513,1,
         "modulation_overlay")
    yield p
    p=instrument("19-macro-rename",macro=True)
    menu(p,"MACRO 1",("RENAME","BRILLIANCE_","COLOUR","MODULATES"),720,1164,600,1,"modulation_overlay")
    yield p
    for view in ("refresh","error","devices","tempo","page-end","apply","applying","midi-devices"):
        p=instrument(f"20-audio-midi-{view}",standalone=True)
        dialog(p,view)
        yield p
    for compact,splits in ((False,True),(True,False)):
        p=instrument("21-ultra-"+("collapsed" if compact else "expanded"),compact=compact,mode="ultra")
        ultra_notice(p,splits)
        yield p
    yield instrument("21-ultra-dismissed",mode="ultra")
    p=instrument("22-notices",standalone=True)
    menu(p,"WHAT'S NEW",("CA-72","RELEASE NOTES","SCROLL TO READ",
                         "PAGE UP / PAGE DOWN","CLOSE"),2450,240,1780,0,"notices")
    yield p
    p=instrument("23-startup-error",standalone=True)
    menu(p,"AUDIO COULD NOT START",("The output device is unavailable.","CLOSE"),
         2250,358,1420,0,"notices")
    yield p
    p=Plate("24-unlit-assembly",COMPACT)
    case(p)
    upper_static(p)
    # Static legends and surrounds are drawn, with neutral controls for clearance reference.
    # The clean plate below retains the actual shell and aperture, and excludes these parts.
    upper_parts(p,"rest")
    rail(p,False,name="")
    yield p
    p=Plate("25-bare-plate")
    case(p)
    upper_static(p)
    upper_parts(p,"plate")
    yield p
    yield studies()
    yield optics_study()


def optics_study():
    p=Plate("optics-section-study",920)
    case(p)
    lower_frame(p,98,190,3010,834)
    p.caption("SECTION THROUGH THE SLAB",1554,244,43)
    p.caption("FROSTED FACE",550,385,38)
    p.caption("CLEAR LIGHT GUIDE",1420,385,38)
    p.caption("POLISHED COUPLER",2310,385,38)
    p.path("M205 465H2767L2864 541V626H305L205 550Z",
           "#98d2df",5,"url(#case)")
    p.path("M205 465H2767L2864 541H307Z",
           "#9dd9e5",4,"url(#crystal)")
    p.path("M305 548H2864V599H305Z",
           "#2d5d70",3,"url(#glass)")
    guide(p,"M420 570H2000")
    guide(p,"M2030 570H2790","output")
    p.path("M2004 552H2026L2033 570L2026 588H2004L1997 570Z",
           "#c8f8fc",3,"url(#crystal)")
    p.caption("MIXER TO FILTER",1170,721,40)
    p.caption("FILTER TO VCA",2450,721,40)
    return p


def raster_witnesses(out):
    """Check raster placement and the passive fixture visibility at each proof size."""
    widths = (3840, 1380, 860)
    draw_dir = out / "proofs"
    top = {"tune", "osc1_range", "cutoff", "volume", "power"}
    for size in widths:
        def open_view(name):
            with Image.open(draw_dir / f"{name}-{size}.png") as view:
                return view.convert("RGB")

        def pixel(view, x, y):
            return view.getpixel((round(x * size / WIDTH), round(y * size / WIDTH)))

        hero, bare = open_view("01-global"), open_view("25-bare-plate")
        for cid in top:
            x, y = TABLE[cid]["pos"]
            assert sum(abs(a-b) for a,b in zip(pixel(hero,x,y),pixel(bare,x,y))) >= 6, (size,cid)

        normal = ("01-global","02-keys","02-standalone-typing","03-lfo","04-expression",
                  "05-stereo-poly","10-arp","11-fx","12-fx_pins")
        for cid in ("glide_jack","decay_jack"):
            x, y = TABLE[cid]["pos"]
            core = pixel(hero,x,y)
            assert core != pixel(hero,x-34,y), (size,cid)
            for name in normal[1:]:
                assert pixel(open_view(name),x,y) == core, (size,cid,name)
            for name in ("05-macros","14-preset-list"):
                assert pixel(open_view(name),x,y) != core, (size,cid,name)
            assert round(y*size/WIDTH) >= open_view("06-collapsed-host").height
        before, after = pixel(hero,1880,224), pixel(hero,2300,224)
        assert sum(after) > sum(before) + 70, (size,before,after)
        print(f"Raster {size}: five representative control centres differ from bare plate. "
              f"Passive jack samples match across {len(normal)} normal views. "
              f"Guide RGB before {before}, after {after}.")

def render(out, plates, require_every_id):
    (out/"proofs").mkdir(parents=True,exist_ok=True)
    (out/"crops").mkdir(exist_ok=True)
    seen=set()
    for p in plates:
        clear=p.clearance()
        seen.update(p.ids)
        widths=(3840,1380,860)
        geometry=set()
        for size in widths:
            stem=out/"proofs"/f"{p.name}-{size}"
            svg,png=stem.with_suffix(".svg"),stem.with_suffix(".png")
            markup=p.svg(size)
            geometry.add(markup.split("viewBox=",1)[1])
            svg.write_text(markup)
            subprocess.run(["rsvg-convert",str(svg),"-o",str(png)],check=True)
            with Image.open(png) as im:
                assert im.size==(size,round(size*p.height/p.width))
        assert len(geometry)==1, f"{p.name}: placement changed between widths"
        print(f"{p.name}: 3840 / 1380 / 860 direct, caption clearance ≥ {clear:.2f} cap heights, {len(p.ids)} associated inventory IDs",flush=True)
    if require_every_id:
        assert seen==TABLE.keys(), (sorted(TABLE.keys()-seen),sorted(seen-TABLE.keys()))
        print(f"Surface views associate all {len(seen)} manifest IDs. Menu templates use representative rows.")
        raster_witnesses(out)
    for name,view,box in (
        ("filter-waveguide","01-global",(1620,220,2370,545)),
        ("oscillator-coupling","01-global",(390,224,1061,455)),
        ("acrylic-and-quality","01-global",(2925,223,3069,883)),
        ("lfo","03-lfo",(370,1040,1060,1450)),
        ("audio-refresh","20-audio-midi-refresh",(390,1480,715,1604)),
        ("held-keys","08-lo-timed-and-held",(410,1120,940,1735)),
        ("passive-wheel-jacks","02-keys",(42,1228,326,1382)),
        ("filter-coupler","01-global",(1700,165,2220,277)),
        ("slab-section","optics-section-study",(1950,440,2870,644)),
        ("hamster-running","08-lo-timed-and-held",(2934,245,3054,363)),
        ("hamster-asleep","09-lo-timed-off",(2934,245,3054,363)),
        ("key-travel","physical-studies",(2478,174,3070,881)),
    ):
        src=out/"proofs"/f"{view}-3840.png"
        if src.exists():
            with Image.open(src) as im:
                im.crop(tuple(round(n*3840/WIDTH) for n in box)).save(out/"crops"/f"{name}.png")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--only",help="Render one proof or prefix during inspection")
    args=parser.parse_args()
    GLYPHS=source_glyphs()
    code=(PANEL/"strip/worn.rs").read_text().split("const SEGS:",1)[1].split("];",1)[0]
    SEGMENTS=dict(re.findall(r"""\('(.{1})', "([a-z]*)"\)""",code))
    assert len(SEGMENTS)==18
    plates=(p for p in make_plates() if args.only is None or p.name.startswith(args.only))
    render(args.out,plates,require_every_id=args.only is None)
