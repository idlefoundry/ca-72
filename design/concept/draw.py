"""Draw Haute Horlogerie concept SVGs and direct-resolution proof PNGs."""
import argparse
import base64
import itertools
import math
import re
import subprocess
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

from source import COMPACT, DESIGN, HEIGHT, PANEL, PLUGIN, ROOT, WIDTH, bounds, geometry_contract, read

INK, GOLD, BLUE, AMBER = "#f0e9de", "#ddb67c", "#9abade", "#ff7028"
ASSETS = PANEL.parent / "assets/worn"
TABLE = {c["id"]: c for c in read(DESIGN / "controls.toml")["controls"]}
ART = (PANEL / "art.rs").read_text()
STRIP = (PANEL / "strip.rs").read_text()
DEFS = """
<linearGradient id="case" x2="0" y2="1"><stop stop-color="#a5abb4"/><stop offset=".08" stop-color="#666d7b"/><stop offset=".89" stop-color="#333741"/><stop offset="1" stop-color="#666d7b"/></linearGradient>
<linearGradient id="plate" x2="1" y2=".4"><stop stop-color="#424652"/><stop offset="1" stop-color="#292d39"/></linearGradient>
<linearGradient id="steel" x2=".7" y2="1"><stop stop-color="#e4e3db"/><stop offset=".19" stop-color="#88909e"/><stop offset=".6" stop-color="#505766"/><stop offset="1" stop-color="#272d38"/></linearGradient>
<linearGradient id="button" x2="0" y2="1"><stop stop-color="#556276"/><stop offset=".48" stop-color="#353f50"/><stop offset="1" stop-color="#232a37"/></linearGradient>
<linearGradient id="glass" x2=".32" y2="1"><stop stop-color="#203549"/><stop offset=".18" stop-color="#111e2a"/><stop offset="1" stop-color="#0d111b"/></linearGradient>
<linearGradient id="ivory" x2="0" y2="1"><stop stop-color="#d8cec0"/><stop offset=".12" stop-color="#fff3db"/><stop offset=".88" stop-color="#eadbc2"/><stop offset="1" stop-color="#948574"/></linearGradient>
<radialGradient id="crown" cx=".36" cy=".25" r=".76"><stop stop-color="#607083"/><stop offset=".74" stop-color="#333d4c"/><stop offset="1" stop-color="#242c39"/></radialGradient>
<radialGradient id="ruby" cx=".34" cy=".29" r=".64"><stop stop-color="#964351"/><stop offset=".32" stop-color="#57162d"/><stop offset="1" stop-color="#220d1c"/></radialGradient>
<radialGradient id="ruby_on" cx=".36" cy=".32" r=".67"><stop stop-color="#ffd3af"/><stop offset=".25" stop-color="#f76e81"/><stop offset=".6" stop-color="#a92949"/><stop offset="1" stop-color="#370e20"/></radialGradient>
<marker id="arrow" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="3.8" markerHeight="3.8" orient="auto"><path d="M0 0L6 3L0 6L2 3Z" fill="#ddb67c"/></marker>
"""
FONTS = {name: TTFont(ROOT / f"third_party/urw-gothic/URWGothic-{weight}.otf")
         for name, weight in (("book", "Book"), ("demi", "Demi"))}
FONT_CACHE = {}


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
        name = cmap.get(ord(ch), cmap[ord("?")])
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

    def image(self, name, x, y, w, h, opacity=1):
        png = base64.b64encode((ASSETS / (name + ".png")).read_bytes()).decode()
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


def rosette(p, x, y, radius, count, stroke="#666877", spread=4):
    for i in range(count):
        r = radius - i * spread
        if r < 3:
            break
        steps = []
        for k in range(97):
            a = k * 2 * math.pi / 96
            rr = r + 1.65 * math.sin(16*a + i*.35)
            steps.append(f"{x + rr * math.cos(a):.2f} {y + rr * math.sin(a):.2f}")
        p.path("M" + "L".join(steps) + "Z", stroke, .65)


def screw(p, x, y, r=7):
    p.circle(x, y, r, "url(#steel)", "#252930")
    p.path(f"M{x-r*.55} {y+r*.3}l{r*1.1} {-r*.6}", "#202631", 2)


def case(p):
    p.rect((1, 1, 3107, p.height - 1), "#131720", radius=60)
    p.rect((7, 6, 3101, p.height-6), "url(#case)", "#d1d1c8", 2, 58)
    p.rect((25, 20, 3083, p.height-20), "url(#plate)", "#1b202b", 5, 43)
    p.rect((32, 27, 3076, p.height-27), "none", "#8e929b", 1.3, 37)
    for x in (155.4, 1087.8, 2020.2, 2952.6):
        screw(p, x, 108)
    for offset in range(4):
        p.path(f"M45 {32+offset*2}H3063 M45 {117+offset*2}H3063", "#727883", .55)
    p.path("M35 127H3073 M35 924H3073", "#181d26", 3)
    p.path("M35 130H3073 M35 927H3073", "#777e89", 1)
    if p.height > COMPACT:
        p.path("M35 1041H3073", "#151a24", 3)
    for i in range(3):
        y = p.height - 36 - i*8
        p.path(f"M{3050+i*8} {y}l10 10", "#b2b5be", 2)
    p.rect((2578, 24, 2839, 106), "#282c36", "#7d7f83", 2, 9)
    p.caption("CA-72", 2708.5, 57, 32, GOLD)
    p.caption("IDLE FOUNDRY", 2708.5, 85, 15)
    p.caption("HAUTE HORLOGERIE", 1554, 65, 39, GOLD)


def upper_static(p):
    for l, r, label in ((45, 344, "PERFORMANCE"), (368, 1078, "OSCILLATORS"),
                        (1100, 1589, "MIXER"), (1611, 2395, "FILTER"),
                        (2417, 2909, "AMPLIFIER / OUTPUT"), (2927, 3066, "SYSTEM")):
        p.rect((l, 158, r, 909), "none", "#747582", 2, 23)
        p.caption(label, (l+r)/2, 189, 27, GOLD, r-l-12)
    for y in (323, 545, 767):
        p.rect((391, y-86, 1060, y+95), "#343946", "#595e6e", 1.4, 78)
        rosette(p, 752, y, 76, 16, "#555966", 4.2)
    p.caption("OSC 1", 752, 323, 37, GOLD)
    for x, y, text in [(752, 445, "OSC 2"), (752, 667, "OSC 3")]:
        p.caption(text, x, y, 30, GOLD)
    for y in (323, 545, 767):
        p.path(f"M1065 {y}H1111", GOLD, 3, extra='marker-end="url(#arrow)"')
        p.path(f"M1248 {y}H1266", GOLD, 3)
        p.path(f"M1399 {y}H1423", GOLD, 3)
    p.path("M1423 767V202H1920Q1999 202 1999 272", GOLD, 4,
           extra='marker-end="url(#arrow)"')
    p.path("M1447 417H1423 M1447 754H1423", GOLD, 3)
    for y in (323, 417, 545, 754, 767):
        p.circle(1423, y, 4, GOLD)
    p.path("M2073 354Q2110 354 2110 239H2420Q2462 239 2462 307", GOLD, 4,
           extra='marker-end="url(#arrow)"')
    p.circle(2462,342,25,"url(#steel)","#221e23",2)
    p.caption("VCA",2462,342,17,INK)
    p.path("M2489 342H2619 M2757 342H2782", GOLD, 3,
           extra='marker-end="url(#arrow)"')
    p.path("M2462 369V436H2405V811H2485 M2485 826H2464V889H1598V438H1569", GOLD, 2.6,
           extra='stroke-dasharray="10 8" marker-end="url(#arrow)"')
    p.caption("FILTER CONTOUR", 2075, 543, 25, GOLD)
    p.caption("LOUDNESS CONTOUR", 2638, 552, 25, GOLD)
    p.caption("FEEDBACK RETURN", 2102, 865, 21, GOLD)
    p.caption("VOICE SUM", 2543, 315, 20, GOLD)
    p.caption("QUALITY", 3000, 387, 24)
    p.caption("ULTRA", 3012, 423, 19)
    p.caption("HI", 2968, 477, 19)
    p.caption("LO", 3012, 534, 19)
    p.caption("POWER", 3000, 710, 22)
    # Aperture and cage are fixed. The cutoff hand, ferrules and illuminated parts are layers.
    p.circle(1999, 354, 79, "url(#steel)", "#181e29", 2)
    p.circle(1999, 354, 74, "url(#glass)", "#9abade", 1.8)
    rosette(p, 1999, 354, 69, 6, "#4d6b86", 3)
    for a in (0, 120, 240):
        dx, dy = polar(72, a)
        p.path(f"M1999 354l{dx} {dy}", "#657b93", 6)
    p.path("M2462 542V382", "#829fb8", 2, extra='stroke-dasharray="3 5"')
    for x in (1999, 3000):
        p.circle(x, 290 if x == 3000 else 354, 46 if x == 3000 else 47,
                 "#171e2b", "#89939e", 2)


LABELS = {
    "mod_mix": "MOD MIX", "osc_mod": "OSC MOD", "osc3_control": "OSC 3 CONTROL", "cutoff": "CUTOFF",
    "contour_amount": "CONTOUR AMOUNT", "filter_mode": "FILTER MODE", "filter_poles": "POLES",
    "ext_volume": "EXT INPUT", "ext_on": "EXT INPUT ON", "noise_volume": "NOISE VOLUME",
    "noise_volume": "NOISE LEVEL", "noise_on": "NOISE ON", "volume": "VOLUME", "main_output": "MAIN OUT",
    "keyboard_control_1": "KEY CONTROL 1", "keyboard_control_2": "KEY CONTROL 2", "filter_mod": "FILTER MOD",
    "feedback": "FEEDBACK", "osc1_volume": "OSC 1 LEVEL", "osc2_volume": "OSC 2 LEVEL",
    "osc3_volume": "OSC 3 LEVEL", "osc1_on": "ON", "osc2_on": "ON", "osc3_on": "ON",
    "double": "DETUNE", "pressure_mod": "PRESSURE MOD", "timbre_mod": "TIMBRE MOD",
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
    ink = GOLD if state in ("selected", "focused") else INK
    if state == "disabled":
        ink = "#82868b"
    p.rect(box, "#181f2c", "#7b8190" if state != "focused" else GOLD, 1.4, 8)
    hinge = t + (8 if pressed else 3)
    p.rect((l+4, hinge, r-4, b-(2 if pressed else 6)), "url(#button)", "#798492", .8, 5)
    if text:
        if dot:
            dots(p, text, box, maximum=3)
        else:
            p.caption(text, (l+r)/2, (t+b)/2 + int(pressed)*2, 24, ink, r-l-10, layer=layer)



def rocker(p, box, on=False, vertical=False):
    l,t,r,b=box
    p.rect(box,"#171c26","#85858b",1.3,5)
    if vertical:
        p.rect((l+4,t+(3 if on else 7),r-4,b-(7 if on else 3)),
               "url(#button)","#253241",1.2,3)
        y=(t+b)/2+(-4 if on else 4)
        p.path(f"M{l+7} {y}H{r-7}","#8a95a3",2)
    else:
        p.rect((l+(7 if on else 3),t+4,r-(3 if on else 7),b-4),
               "url(#button)","#253241",1.2,3)
        x=(l+r)/2+(4 if on else -4)
        p.path(f"M{x} {t+7}V{b-7}","#8a95a3",2)

def crown(p, x, y, r, angle, dim=False, selector=False):
    p.circle(x+2, y+4, r+1, "#202530")
    p.circle(x, y, r, "url(#steel)", "#161b25", 1.6)
    p.circle(x, y, .90*r, "url(#crown)", "#202735", 1.5)
    for a in range(0, 360, 15):
        ax, ay = polar(r*.92, a)
        bx, by = polar(r*.99, a)
        p.path(f"M{x+ax} {y+ay}L{x+bx} {y+by}", "#222935", 1.25)
    if angle is not None:
        p.add(f'<g transform="translate({x} {y}) rotate({angle})" opacity="{.62 if dim else 1}">')
        p.path(f"M-6 5L-5 {-r*.73}L0 {-r*.96}L5 {-r*.73}L6 5Z",
               "#b2cbeb", .9, "#38567a")
        p.circle(0, 0, r*.13 if selector else r*.10, "url(#steel)", "#182232", .8)
        p.add("</g>")


def window(p, box):
    p.rect(box, "url(#glass)", "#8292a3", 1.7, 8)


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
            p.rect((x1,y1,x1+w,y1+ht), AMBER if k in SEGMENTS.get(c,"") else "#332a2e", radius=th/2)
        p.circle(cw+4.5,h-3,th*.55, AMBER if point else "#332a2e")
        p.add("</g>")


def selector_print(p, cid, x, y):
    typ = ("RANGES" if cid.endswith("_range") else "POLES" if cid == "filter_poles" else
           "MODES" if cid == "filter_mode" else "WAVES3" if cid.startswith("osc3") else "WAVES12")
    bank = [i.strip() for i in re.search(rf"const {typ}: \[&str; 6\] = \[(.*?)\];", ART)[1].split(",")]
    for a, item in zip((-83.75, -50.25, -16.75, 16.75, 50.25, 83.75), bank):
        if item == '""':
            continue
        dx, dy = polar(84 if typ in ("POLES", "MODES") else 95, a)
        i, j = polar(61, a)
        k, l = polar(70, a)
        p.path(f"M{x+i} {y+j}L{x+k} {y+l}", "#c0b6a5", 1.6)
        if item.startswith('"'):
            p.caption(item[1:-1], x+dx, y+dy, 19, GOLD)
        else:
            path = re.search(rf'const {item}: &str = "([^"]+)"', ART)[1]
            p.add(f'<g transform="translate({x+dx} {y+dy}) scale(.75)">')
            p.path(path, GOLD, 2.3)
            p.add("</g>")


def upper_parts(p, mode="hi"):
    bare = mode == "plate"
    for cid, c in TABLE.items():
        if c["surface"] != "upper":
            continue
        if cid.endswith("_shape_mod") and mode != "continuous":
            continue
        if cid.endswith("_timed") and mode != "lo":
            continue
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        kind = c["kind"]
        label = LABELS.get(cid, c["label"])
        if kind in ("knob", "selector"):
            radius = 56 if r-l > 135 else 45 if kind == "selector" else 50
            if cid != "cutoff":
                p.circle(x,y,radius+9,"none","#777b87",1.25)
            if kind == "selector":
                selector_print(p, cid, x, y)
            else:
                for a in range(-125, 126, 25):
                    ax,ay = polar(radius+5,a)
                    bx,by = polar(radius+9,a)
                    p.path(f"M{x+ax} {y+ay}L{x+bx} {y+by}", "#b0a996", 1)
            if cid=="feedback" and mode!="feedback":
                p.add('<g opacity=".54">')
            angle=-83.75 if mode=="lo" and cid.endswith("_range") else -32
            if not bare:
                crown(p,x,y,radius,angle if mode != "rest" else None,selector=kind=="selector")
            if cid=="feedback" and mode!="feedback":
                p.add("</g>")
            if cid=="contour_amount":
                p.caption(label,2054,486,24)
            else:
                label_y = y-radius-17 if cid in ("ext_volume","noise_volume") else y+radius+22
                p.caption(label,x,y+98 if cid=="cutoff" else label_y,24)
        elif kind == "switch":
            size=(r-l-8,b-t-8) if cid != "power" else (46,109)
            if not bare:
                rocker(p,bounds((x,y),*size),on=cid=="ext_on" and mode=="feedback",
                       vertical=size[1]>size[0])
            if cid=="noise_type":
                p.caption("WHITE",x-91,y-27,19)
                p.caption("PINK",x-91,y+30,19)
            elif cid!="power":
                p.caption(label,x,y-size[1]/2-16,20)
            if cid == "power":
                p.caption("ON",x,y+71,20)
        elif kind=="button":
            button(p,bounds((x,y),62,25),label)
        elif kind=="lamp":
            if bare:
                if cid=="overload":
                    p.caption("OVERLOAD",x,y+29,20)
                continue
            if cid=="quality_indicator":
                if mode == "lo":
                    p.image("hamster-wheel", x,y,90,87)
                    p.image("hamster-run",x,y,67,58)
                elif mode=="ultra":
                    p.image("tesla-bezel-on",x,y,91,85)
                    p.image("tesla-lens-on",x,y,76,74)
                elif mode!="rest":
                    p.image("ultra-bezel-on",x,y,88,82)
                    p.image("ultra-lens-on",x,y,67,65)
            else:
                lamp(p,x,y,22 if cid=="power_lamp" else 16,level=.85 if mode=="ultra" else 0)
                if cid == "overload":
                    p.caption("OVERLOAD", x, y+29, 20)
        elif kind=="toggle" and not bare:
            toggle(p,x,y,-1 if mode=="ultra" else 1 if mode=="lo" else 0)
        elif kind=="jack":
            p.image("jack",x,y,65,65,.48)
            p.caption("PHONES",x,y+53,22,"#a0a1a5")
        if not bare:
            p.ids.add(cid)


def toggle(p, x, y, position, sideways=False):
    p.circle(x,y,23,"url(#steel)","#161c27",1.3)
    p.circle(x,y,14,"#242c36","#8794a6",1)
    dx,dy=(28*position,0) if sideways else (0,28*position)
    p.path(f"M{x} {y}l{dx} {dy}","#7c8b9b",13,extra='stroke-linecap="round"')
    p.circle(x+dx,y+dy,9,"url(#steel)","#2d3744",1)


def lamp(p,x,y,r,level=0):
    p.circle(x,y,r+4,"url(#steel)","#111827",1)
    p.circle(x,y,r,"url(#ruby)","#311322",1)
    if level:
        p.add(f'<g opacity="{level}">')
        p.circle(x,y,r,"url(#ruby_on)","#311322",1)
        p.add("</g>")


def rail(p, standalone, active=None, macro=False, name="INIT"):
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
                button(p,bounds((x,y),86,62),c["label"])
            p.ids.add(cid)


def lower_frame(p, left, top, right, bottom, heading=None):
    p.rect((left,top,right,bottom),"#323745","#747986",1.6,12)
    if heading:
        p.caption(heading,(left+right)/2,top+22,25,GOLD,layer="head")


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
        crown(p,x,y,rad,-29 if preview else None,selector=kind=="selector")
        p.caption(label,x,y-rad-16,22,room=194)
        if c["surface"]=="lfo" and kind=="selector":
            for a in (-83.75,-50.25,-16.75,16.75,50.25,83.75):
                ax,ay=polar(rad+10,a)
                bx,by=polar(rad+16,a)
                p.path(f"M{x+ax} {y+ay}L{x+bx} {y+by}",GOLD,1.7)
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
        p.rect((x-35,t+6,x+35,b-5),"#142030","#a4a7ab",1.6,24)
        p.rect((x-30,t+19,x+30,b-26),"url(#steel)","#1f2938",1.4,22)
        for py in range(int(t+35),int(b-36),12):
            p.path(f"M{x-26} {py}h52","#323e4e",2)
        p.caption(label,x,b+12,22,room=111)
    elif kind=="jack":
        rr=min(w,h)*.36
        p.circle(x,y,rr,"url(#steel)","#1d2530",2)
        p.circle(x,y,rr*.49,"#11141c")
        if cid.endswith("_level"):
            p.caption("LEVEL",x,y+43,19)
    elif kind=="lamp":
        p.rect((l,t,r,b), "#872d43" if preview and cid[-1:] in "1234" else "#31212b",radius=3)
    elif kind in ("button","tab","switch"):
        state="selected" if preview and cid in ("global.voice_mode.mono","global.auto_gain.on","arp.up") else "released"
        size=(w,h)
        if c["surface"]=="wheels":
            p.caption(label,151 if cid in ("glide_on","decay_on") else 105,y,22,room=99)
            label=""
        button(p,bounds((x,y),*size),label,state)
    elif kind in ("display","field"):
        window(p,(l,t,r,b))
        if cid.endswith(".scope"):
            p.caption(f"LFO {cid[3]}",l+51,t+24,25,GOLD)
            rosette(p,x,y+2,69,7,"#4d6070",5)
            p.circle(x,y+2,65,"none","#8192a7",2)
            for a in range(0,360,60):
                dx,dy=polar(66,a)
                p.path(f"M{x} {y+2}l{dx} {dy}","#3b4b62",1)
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
            dots(p,values.get(cid,label) if preview else "",(l,t,r,b))
    p.ids.add(cid)


def lower(p,page,macro=False,held=False):
    lower_frame(p,44,1047,360,1757,"MACRO" if macro else None)
    for cid,c in TABLE.items():
        if c["surface"]==("macro" if macro else "wheels"):
            lower_control(p,cid)
    if not macro:
        for y in (1268,1348):
            p.circle(88,y,22,"#3d404a","#676874",1.25)
            p.circle(88,y,12,"#1f2430")
    lower_frame(p,376,1047,3060,1757)
    if page=="keys":
        keyboard(p,held)
    for cid,c in TABLE.items():
        if c["surface"]==page and c["kind"] not in ("white_key","black_key"):
            lower_control(p,cid)
    if page=="lfo":
        for x in (397,1067,1737,2407):
            p.path(f"M{x} 1063V1742","#626978",1.4)
    if page=="global":
        for x in (990,2360):
            p.path(f"M{x} 1063V1742","#626978",1.4)


def instrument(name,page="global",standalone=False,compact=False,mode="hi",macro=False,held=False):
    p=Plate(name,COMPACT if compact else HEIGHT)
    case(p)
    upper_static(p)
    upper_parts(p,mode)
    rail(p,standalone,None if compact else page,macro)
    if not compact:
        lower(p,page,macro,held)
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
    p.rect((34,1041,3074,1758),"#292e39","#848993",2,10)
    regions=[(63,1092,750,1139),(63,1151,750,1748),(814,1092,2290,1748),(2354,1285,3032,1748)]
    for region in regions:
        window(p,region)
    for x,text in ((63,"FIND"),(814,"PRESETS"),(2354,"PRESET")):
        p.caption(text,x,1072,25,GOLD,anchor="start",layer="drawer")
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
              "  ☆ ESCAPEMENT            YOURS    KEYS",
              "  ☆ BLUE STEEL            YOURS    BASS")
        notes={"list":("INIT","FACTORY","UP TO DATE"),
               "edit":("SAVE AS","ESCAPEMENT_","KEYS","ENTER TO SAVE","ESC TO CANCEL"),
               "delete":("DELETE ESCAPEMENT?","ENTER TO DELETE","ESC TO CANCEL")}[state]
        group="preset_list" if state=="list" else "preset_edit"
    for i,text in enumerate(rows):
        dots(p,text,(846,1145+i*39,2250,1182+i*39),align="left")
    for i,text in enumerate(notes):
        dots(p,text,(2380,1298+i*47,3010,1343+i*47),align="left")
    p.ids.update(k for k,c in TABLE.items() if c["surface"]==group)


def dialog(p, view):
    source, g = geometry_contract()
    x,y,w,h = (g[k] for k in ("X","Y","WIDTH","HEIGHT"))
    p.rect((1,1,3107,p.height-1),"#171c25c8",radius=60)
    p.rect((x,y,x+w,y+h),"#252b35","#9a9788",3,20)
    p.caption("AUDIO & MIDI",x+55,y+85,52,GOLD,anchor="start",layer="modal")
    p.caption("ALSA · Click a value to choose; Tab selects a setting; Enter opens its list",
              x+55,y+153,31,anchor="start",layer="modal")
    values=("System default (Studio interface)","Stereo 1 / 2","DISABLED","Input is disabled",
            "Device default","256 frames","Automatic (first available; 12 detected)","ALL",
            "120 BPM (the arpeggiator's; applied at once)")
    rows=sorted((c for c in TABLE.values() if c["surface"]=="standalone_settings" and c["kind"]=="field"),
                key=lambda c:c["pos"][1])
    for i,(c,value) in enumerate(zip(rows,values)):
        l,t,r,b=c["hit"]
        cy=(t+b)/2
        focus=(view=="devices" and i==0) or (view in ("tempo","page-end") and i==8)
        p.caption(c["label"],x+55,cy,32,anchor="start",layer="modal")
        vbox=(g["VALUE_X"]-30,t+8,r-35,b-9)
        p.rect(vbox,"url(#glass)",GOLD if focus else "#535b68",2,6)
        p.caption(value,g["VALUE_X"]+6,cy,31,room=vbox[2]-g["VALUE_X"]-85,
                  anchor="start",font="book",layer="modal")
        dx=g["NEXT_X"]
        p.path(f"M{dx-12} {cy-6}h24l-12 16Z","none",0,GOLD)
        p.ids.add(c["id"])
    for cid in ("refresh","cancel","apply_done"):
        c=TABLE["standalone_settings."+cid]
        state=("focused" if view=="refresh" and cid=="refresh" else
               "disabled" if cid=="apply_done" and view=="error" else "released")
        button(p,c["hit"],"APPLY" if cid=="apply_done" and view=="error" else c["label"],state,layer="modal")
        p.ids.add(c["id"])
    by=g["ROW_Y"]+9*g["ROW_H"]+50
    status = ("ERROR    Audio has not started" if view=="error" else
              "RUNNING    48000 Hz · actual callback 256 frames · buffer duration 5.33 ms")
    p.caption(status,x+55,by,34,GOLD,anchor="start",layer="modal")
    if view=="error":
        p.caption("Selected output device is unavailable",x+55,by+67,30,GOLD,anchor="start",layer="modal")
    p.caption("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
              x+55,by+135,27,anchor="start",layer="modal")
    p.ids.update("standalone_settings."+id for id in ("audio_backend","status","error"))
    if view not in ("devices","tempo","page-end"):
        return
    visible=10
    row=0 if view=="devices" else 8
    width=g["X"]+g["WIDTH"]-g["VALUE_X"]-10
    left=g["VALUE_X"]-25
    height=visible*64+72
    top=max(g["Y"]+190,min(g["ROW_Y"]+(row+1)*g["ROW_H"],g["BUTTON_Y"]-height-15))
    p.rect((left,top,left+width,top+height),"#242d3a","#a5a18c",3,8)
    tempo_range = re.search(r"TEMPO_LIST: .* = \((\d+), (\d+), (\d+)\)", source)
    lo, hi, step = map(int, tempo_range.groups())
    tempos = list(range(lo, hi+1, step))
    if row==0:
        options = ["System default (Studio interface)"] + [f"Studio interface {i:02d}" for i in range(1, visible)]
        focus = chosen = 0
    else:
        focus = visible-1
        first = len(tempos)-visible if view=="page-end" else max(0,tempos.index(120)-focus)
        options = [f"{bpm} BPM" for bpm in tempos[first:first+visible]]
        chosen = focus if view=="tempo" else None
    for i, val in enumerate(options):
        yy=top+i*64
        if i==focus:
            p.rect((left+4,yy+2,left+width-4,yy+62),"#43404a",radius=4)
        if i==chosen:
            p.path(f"M{left+28} {yy+31}l11 11l22 -25",GOLD,4)
        p.caption(val,left+85,yy+32,32,anchor="start",font="book",layer="menu")
    split=left+width/2
    cap=top+visible*64+36
    p.path(f"M{split} {cap-34}v68","#777d83",1)
    p.caption("↑ Previous page",(left+split)/2,cap,29,GOLD,layer="menu")
    p.caption("Next page ↓",(split+left+width)/2,cap,29,GOLD,layer="menu")
    p.ids.update("standalone_settings."+i for i in ("menu_choice","menu_previous","menu_next"))


def ultra_notice(p, splits):
    raw=(PLUGIN/"editor.rs").read_text().split("fn ultra_note_lines(",1)[1].split("\n}\n",1)[0]
    strings=lambda s: re.findall(r'"([^"\n]+)"\s*,\s*Tone::\w+',s)
    both,rest=raw.split("if splits {",1)
    first,rest=rest.split("} else {",1)
    second,closing=rest.split("lines.extend([",2)[1:]
    lines=strings(both)+strings(first if splits else second)+strings(closing)
    right=2917
    left=right-1360
    y=238
    p.rect((left,y,right,y+67+43*len(lines)),"#1f2734","#a98e6b",3,13)
    for i,line in enumerate(lines):
        color=GOLD if i in (0,len(lines)-1) else INK
        p.caption(line,left+28,y+39+43*i,29,color,room=right-left-56,anchor="start",layer="ultra")
    p.ids.add("notices.ultra_notice_dismiss")


def menu(p, name, lines, right, top, width=630, focus=0, surface=None):
    if not lines:
        return
    l,r=right-width,right
    h=42
    p.rect((l,top,r,top+20+h*(len(lines)+1)),"#202633","#91866e",2,9)
    p.caption(name,l+18,top+26,25,GOLD,anchor="start",layer=f"menu{xid(right,top)}")
    for i,text in enumerate(lines):
        mid=top+19+h*(i+1)
        if i==focus:
            p.rect((l+8,mid-18,r-8,mid+18),"#46536a",radius=4)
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
    for i,title in enumerate(("CROWN / SELECTOR","ROCKER / BAT / BUTTON","FERRULE / SAPPHIRE",
                              "WHEEL / JACK / TRIM","KEY TRAVEL")):
        l=45+607*i
        lower_frame(p,l,166,l+590,879,title)
    crown(p,200,324,50,-60)
    crown(p,442,324,45,35,selector=True)
    p.caption("CONTINUOUS CROWN",200,411,23)
    p.caption("DETENT",442,411,23)
    for i,angle in enumerate((-150,-75,0,75,150)):
        crown(p,103+115*i,550,37,angle)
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
    screw(p,2215,563)
    p.caption("CASE SCREW",2215,600,22)
    p.path("M2200 661l21 21m-10-28l21 21m-10-28l21 21","#a5abb4",3)
    p.caption("RESIZE GRIP",2215,729,22)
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
    yield instrument("03-lfo-balance","lfo")
    yield instrument("04-expression","exp")
    yield instrument("05-macros",macro=True)
    yield instrument("06-collapsed-host",compact=True)
    yield instrument("07-collapsed-standalone",standalone=True,compact=True)
    yield instrument("08-lo-timed-and-held","keys",mode="lo",held=True)
    yield instrument("09-continuous-waveform",mode="continuous")
    yield instrument("09-feedback-return-open",mode="feedback")
    p=instrument("09-quality-shutter")
    window(p,(2954,244,3046,336))
    yield p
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
    p.path("M643 1612C701 1450 1734 1522 1838 1280S1940 577 1999 354","#15212c",8)
    p.path("M643 1612C701 1450 1734 1522 1838 1280S1940 577 1999 354",BLUE,3.5)
    p.circle(1999,354,68,"none",BLUE,3.5)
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
    for view in ("refresh","error","devices","tempo","page-end"):
        p=instrument(f"20-audio-midi-{view}",standalone=True)
        dialog(p,view)
        yield p
    for compact,splits in ((False,True),(True,False)):
        p=instrument("21-ultra-"+("collapsed" if compact else "expanded"),compact=compact,mode="ultra")
        ultra_notice(p,splits)
        yield p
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
    p=Plate("25-bare-plate",COMPACT)
    case(p)
    upper_static(p)
    upper_parts(p,"plate")
    yield p
    yield studies()


def render(out, plates):
    (out/"proofs").mkdir(parents=True,exist_ok=True)
    (out/"crops").mkdir(exist_ok=True)
    for p in plates:
        clear=p.clearance()
        for size in (3840,1380,860):
            stem=out/"proofs"/f"{p.name}-{size}"
            svg,png=stem.with_suffix(".svg"),stem.with_suffix(".png")
            svg.write_text(p.svg(size))
            subprocess.run(["rsvg-convert",str(svg),"-o",str(png)],check=True)
            with Image.open(png) as im:
                assert im.size==(size,round(size*p.height/p.width))
        print(f"{p.name}: 3840 / 1380 / 860 direct, caption clearance ≥ {clear:.2f} cap heights, {len(p.ids)} associated inventory IDs",flush=True)
    for name,view,box in (
        ("filter-sapphire","01-global",(1620,220,2370,545)),
        ("oscillator-subdials","01-global",(390,224,1061,455)),
        ("ruby-and-quality","01-global",(2925,223,3069,883)),
        ("lfo-balance","03-lfo-balance",(370,1040,1060,1450)),
        ("audio-refresh","20-audio-midi-refresh",(390,1480,715,1604)),
        ("held-keys","08-lo-timed-and-held",(410,1120,940,1735)),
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
    render(args.out,(p for p in make_plates() if args.only is None or p.name.startswith(args.only)))
