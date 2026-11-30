#!/usr/bin/env python3
"""Draw the orthographic Solarpunk Glasshouse source/shape proofs."""
import argparse
import base64
from collections import defaultdict
from functools import lru_cache
from html import escape
import json
from math import cos, hypot, pi, sin
from pathlib import Path
import subprocess
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

DESIGN = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, RAIL, BAY = 3108, 1775, 925, 1041
INK, COPPER, MINT = "#ffeed4", "#e7ab75", "#b8cab0"
DARK, GLASS, SAGE = "#202f28", "#132e2a", "#769180"
DEFINITIONS = """
<defs>
  <linearGradient id="shell" x2="1" y2="1" gradientUnits="objectBoundingBox">
    <stop stop-color="#a5634c"/><stop offset=".62" stop-color="#874934"/><stop offset="1" stop-color="#6d392e"/>
  </linearGradient>
  <linearGradient id="sage" x2=".25" y2="1">
    <stop stop-color="#9cb09a"/><stop offset=".5" stop-color="#758f7d"/><stop offset="1" stop-color="#506d5d"/>
  </linearGradient>
  <linearGradient id="glass" x2=".07" y2="1">
    <stop stop-color="#42645a"/><stop offset=".12" stop-color="#21443b"/><stop offset=".95" stop-color="#152b28"/>
    <stop offset="1" stop-color="#5f8370"/>
  </linearGradient>
  <linearGradient id="tray" x2=".65" y2="1">
    <stop stop-color="#4d6152"/><stop offset="1" stop-color="#293e34"/>
  </linearGradient>
  <linearGradient id="ivory" x2=".03" y2="1">
    <stop stop-color="#c9c4a4"/><stop offset=".16" stop-color="#f6e9ca"/><stop offset=".96" stop-color="#e2cdae"/>
    <stop offset="1" stop-color="#948366"/>
  </linearGradient>
  <radialGradient id="lens" cx=".38" cy=".32" r=".8">
    <stop stop-color="#aa7658"/><stop offset=".32" stop-color="#694435"/><stop offset="1" stop-color="#261716"/>
  </radialGradient>
</defs>
"""
DOC = tomllib.loads((DESIGN / "controls.toml").read_text())
BY_ID = {entry["id"]: entry for entry in DOC["controls"]}
SURFACE = defaultdict(list)
for entry in BY_ID.values():
    SURFACE[entry["surface"]].append(entry)
FONT = TTFont(DESIGN.parent / "third_party/urw-gothic/URWGothic-Demi.otf")
GLYPHS, CMAP = FONT.getGlyphSet(), FONT.getBestCmap()
DIGITS = {
    "global.voices": "8", "global.entropy": "36", "global.width": "65",
    "global.detune": "0", "global.auto": "-3.2", "global.drive": "7.5",
    "global.level": "-0.8", "global.inner": "25", "arp_rate.readout": "1/8",
    "arp_octaves.readout": "2", "arp_gate.readout": "50", "arp_swing.readout": "0",
    "pressure_mod.readout": "25", "pressure_filter.readout": "18", "timbre_mod.readout": "-12",
    "timbre_filter.readout": "40", "velocity_curve.readout": "10", "velocity_floor.readout": "0",
}
DOTS = {"rail.name": "preset", "keyboard_range": "range", "standalone.tempo": "tempo"}
SHORT = {
    "mod_mix": "MOD MIX", "osc_mod": "OSC MOD", "osc3_control": "OSC 3 CTRL",
    "filter_mod": "FILTER MOD", "keyboard_control_1": "KEY TRACK 1",
    "keyboard_control_2": "KEY TRACK 2", "contour_amount": "CONTOUR AMT",
    "cutoff": "CUTOFF", "noise_type": "WHITE / PINK", "ext_on": "EXT INPUT ON",
    "ext_volume": "EXT INPUT LEVEL", "noise_volume": "NOISE LVL", "volume": "VOLUME",
    "quality": "QUALITY", "power": "POWER", "power_lamp": "", "quality_indicator": "",
    "note_priority": "PRIORITY", "pitch_wheel": "PITCH", "mod_wheel": "MOD",
    "glide_jack": "", "decay_jack": "", "modulation_overlay.remove_all": "REMOVE ALL",
    "octave_down": "−", "octave_up": "+", "pressure_mod": "PRESSURE MOD",
    "timbre_mod": "TIMBRE MOD",
}
for n in range(1, 4):
    for suffix, word in [("range", "RANGE"), ("frequency", "FREQUENCY"), ("waveform", "WAVEFORM"),
                         ("volume", "LEVEL"), ("on", "ON"), ("timed", "TIMED"), ("shape_mod", "MOD")]:
        SHORT[f"osc{n}_{suffix}"] = word
for family in ("filter", "loudness"):
    for moment in ("attack", "decay", "sustain"):
        SHORT[f"{family}_{moment}"] = moment.upper()


@lru_cache
def glyph(char):
    name = CMAP.get(ord(char), CMAP[ord("?")])
    bounds = BoundsPen(GLYPHS)
    svg = SVGPathPen(GLYPHS)
    GLYPHS[name].draw(bounds)
    GLYPHS[name].draw(svg)
    return svg.getCommands(), bounds.bounds, GLYPHS[name].width


def rect(x0, y0, x1, y1, fill, border="none", radius=0):
    return (f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{radius}" '
            f'fill="{fill}" stroke="{border}" stroke-width="2"/>')


def path(d, fill="none", stroke="none", width=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"/>'


def circle(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def move(x, y, marks, extra=""):
    return f'<g transform="translate({x} {y})" {extra}>{marks}</g>'


def panel_window(bounds, stroke="#526b57"):
    a, b, c, d = bounds
    return rect(a,b,c,d,"#182522",stroke,5) + rect(a+4,b+4,c-4,d-4,"url(#glass)",radius=3)


class Plate:
    def __init__(self):
        self.layers = []
        self.captions = []
        self.ids = set()

    def add(self, *marks):
        self.layers.extend(marks)

    def caption(self, x, y, word, cap=19, *, fill=INK, limit=None, align="middle", guide=True):
        if not word:
            return ""
        advance, paths, bounds = 0, [], []
        for char in word:
            shape, box, width = glyph(char)
            if box:
                paths.append(move(advance, 0, path(shape, fill)))
                bounds.append((box[0]+advance, box[1], box[2]+advance, box[3]))
            advance += width
        if not bounds:
            return ""
        left = min(b[0] for b in bounds)
        right = max(b[2] for b in bounds)
        bottom = min(b[1] for b in bounds)
        top = max(b[3] for b in bounds)
        scale = cap/glyph("H")[1][3]
        if limit and (right-left)*scale > limit:
            scale = limit/(right-left)
        width, height = (right-left)*scale, (top-bottom)*scale
        x0 = x if align == "left" else x-width/2
        if guide:
            self.captions.append((word, x0, y-height/2, x0+width, y+height/2, scale*glyph("H")[1][3]))
        transform = f"translate({x0-left*scale:.6f} {y+(top+bottom)*scale/2:.6f}) scale({scale:.8f} {-scale:.8f})"
        return f'<g aria-label="{escape(word, quote=True)}" transform="{transform}">{"".join(paths)}</g>'

    def part(self, entry, art):
        ident = entry["id"]
        self.ids.add(ident)
        self.add(f'<g data-control="{ident}" data-element="{entry["element"]}">{art}</g>')

    def obscure_captions(self, bounds):
        a,b,c,d = bounds
        self.captions = [row for row in self.captions
                         if row[3]<=a or row[1]>=c or row[4]<=b or row[2]>=d]

    def svg(self, height, y=0):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
                f'viewBox="0 {y} {WIDTH} {height}">{DEFINITIONS}{"".join(self.layers)}</svg>')


@lru_cache
def native_art(root, name):
    file = root / "native-art" / f"{name}.png"
    with Image.open(file) as image:
        bounds = image.convert("RGBA").getchannel("A").getbbox()
        cropped = image.crop(bounds)
        from io import BytesIO
        buffer = BytesIO()
        cropped.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode(), cropped.size


def asset(root, name, x, y, w, h):
    data, (aw, ah) = native_art(root, name)
    factor = min(w/aw,h/ah)
    sw, sh = aw*factor, ah*factor
    return (f'<image x="{x-sw/2}" y="{y-sh/2}" width="{sw}" height="{sh}" '
            f'href="data:image/png;base64,{data}"/>')


def jack(radius, nut):
    r = radius
    hexagon = " ".join(f"{(r+6)*sin(k*pi/3+pi/6):.3f},{-(r+6)*cos(k*pi/3+pi/6):.3f}" for k in range(6))
    return ((f'<polygon points="{hexagon}" fill="#8a7c63" stroke="#39382f" stroke-width="1.5"/>' if nut else "")
            + circle(3,4,r+1,"#50382e") + circle(0,0,r,"#b1a387","#40392d")
            + circle(0,0,r*.66,"#463d30","#2e2c26") + circle(0,0,r*.36,"#15120f"))


def pot(radius, angle, selector):
    r = radius
    # A broad three-lobed seed cap. The selector adds a molded pointer ridge.
    outline = " ".join(
        f"{r*(1+.075*cos(3*t))*sin(t):.2f},{-r*(1+.075*cos(3*t))*cos(t):.2f}"
        for t in (k*2*pi/48 for k in range(48))
    )
    tick = "" if selector else "".join(path(
        f"M{(r+8)*sin(a):.2f} {-((r+8)*cos(a)):.2f} L{(r+12)*sin(a):.2f} {-((r+12)*cos(a)):.2f}",
        stroke=MINT, width=2) for a in ((i-4)*pi/10 for i in range(9)))
    pointer = f"M0 {-r*.77} Q{-r*.56} {-r*.2} 0 {r*.28} Q{r*.42} {-r*.2} 0 {-r*.77}Z"
    body = (f'<polygon points="{outline}" fill="url(#sage)" stroke="#324a3e" stroke-width="2"/>'
            + path(pointer, "#6e8a74", "#466553", 1.3)
            + path(f"M0 {-r*.83}V{-r*.50}",stroke=INK,width=4)
            + (path(f"M{-r*.33} {r*.16}L{r*.33} {r*.16}",stroke="#adc3a5",width=2) if selector else ""))
    return (circle(2,5,r+1,"#372b23") + tick + f'<g transform="rotate({angle})">{body}</g>')


def button(w, h, held=False, lit=False):
    # Fixed recess and cap with a travel reveal along the far edge.
    a, b = w/2, h/2
    shift = 3 if held else -3
    return (rect(-a,-b,a,b,"#26362d","#566553",min(9,b/2))
            + rect(-a+4,-b+5+shift,a-4,b-5+shift,"#765944" if lit else "url(#sage)",
                   "#bd9f77" if lit else "#94a98f", min(7,b/2)))


def rocker(w,h,active):
    vertical = h > w
    a,b = (h/2,w/2) if vertical else (w/2,h/2)
    cap = (rect(-a,-b,a,b,"#26332a","#755e45",min(10,b*.55))
           + path(f"M{-a+5} 0 Q0 {-b*1.65} {a-5} 0 Q0 {b*1.65} {-a+5} 0Z",
                  "url(#sage)","#b0b096",2))
    spot = (1 if active else -1)*a*.55
    cap += path(f"M{spot} {-b*.43}V{b*.43}",stroke=INK,width=2.4)
    return f'<g transform="rotate({90 if vertical else 0})">{cap}</g>'


@lru_cache
def selector_source():
    import re
    art = (DESIGN.parent/"crates/ca72-panel/src/art.rs").read_text()
    glyphs = dict(re.findall(r'const (\w+): &str = "(M [-HV L 0-9]+)";',art))
    families = {}
    for name in ("WAVES12","WAVES3","WAVES3_CONTINUOUS","MODES","POLES","RANGES"):
        block = re.search(fr"const {name}: \[&str; 6\] = \[(.*?)\]",art)[1]
        families[name] = [(glyphs[item],True) if item in glyphs else (item.strip('"'),False)
                          for item in (part.strip() for part in block.split(","))]
        assert len(families[name])==6 and all(len(t)<7 or g for t,g in families[name])
    return families


def selector_print(plate,c,conditional):
    ident = c["id"]
    x,y = c["pos"]
    name = ("RANGES" if ident.endswith("_range") else
            "WAVES3_CONTINUOUS" if conditional and ident=="osc3_waveform" else
            "WAVES3" if ident=="osc3_waveform" else "WAVES12" if ident.endswith("_waveform") else
            "POLES" if ident=="filter_poles" else "MODES")
    shrink = .75 if name in {"POLES","MODES"} else 1
    art = []
    for (word,symbol),angle in zip(selector_source()[name],(-83.75,-50.25,-16.75,16.75,50.25,83.75)):
        if not word:
            continue
        u,v = sin(angle*pi/180), -cos(angle*pi/180)
        r = 89-70*(1-shrink)
        art.append(path(f"M{x+u*61*shrink} {y+v*61*shrink} L{x+u*70*shrink} {y+v*70*shrink}",
                        stroke=MINT,width=3))
        if symbol:
            art.append(move(x+u*r,y+v*r,f'<g transform="scale(.75)">{path(word,stroke=INK,width=3.5)}</g>'))
        else:
            art.append(plate.caption(x+u*r,y+v*r,word,15,fill=INK))
    return "".join(art)


def hardware(plate, c, root, value=None, show_caption=True, *, conditional=False):
    ident, kind, surface = c["id"],c["kind"],c["surface"]
    x,y = c["pos"]
    a,b,d,e = c["hit"]
    w,h = d-a,e-b
    radius = min(w,h)/2
    title = SHORT.get(ident,c["label"].split(" (")[0])
    if surface == "lfo" and "_" in ident:
        title = {"MODE": "MODE", "LEVEL": "OUT", "TIMED": "SYNC"}.get(title.split()[-1],title.split()[-1])
    if kind in {"knob","selector"}:
        mark = move(x,y,pot(radius*.68, value if isinstance(value,(int,float)) else -24, kind=="selector"))
        label_y = y+radius+8
        if kind=="selector" and surface=="upper" and show_caption:
            if ident.startswith("osc"):
                label_y = y+54
            mark += selector_print(plate,c,conditional)
    elif kind == "wheel":
        mark = panel_window((x-w*.40,b+4,x+w*.4,e-6))
        pos = (y+38 if value == "down" else y)
        mark += rect(x-w*.30,b+14,x+w*.30,e-16,"url(#sage)",radius=14)
        for row in range(-7,8):
            yy = y+row*14
            mark += path(f"M{x-w*.28} {yy}H{x+w*.28}",stroke="#3a4d3e",width=3)
        mark += path(f"M{x-w*.26} {pos}H{x+w*.26}",stroke=COPPER,width=4)
        label_y = e+13
    elif kind in {"fixture","jack"}:
        passive = c["states"] == ["inactive"]
        mark = move(x,y,jack(radius if passive else radius*.69,ident!="phones"),
                    'opacity=".5"' if passive else "")
        label_y = y+radius+14
        if ident == "velocity_jack":
            title, label_y = "VELOCITY", y-42
    elif kind == "switch":
        mark = move(x,y,rocker(w*.82,h*.77, bool(value)))
        label_y = y+h/2+14
    elif kind == "toggle":
        angle = value if isinstance(value,(int,float)) else 0
        mark = move(x,y,rect(-24,-14,24,14,"#29382e","#b29978",13)
                    + f'<g transform="rotate({angle})">{path("M-5 6L-7 -23Q0 -31 7 -23L5 6Z","url(#sage)","#aeb197")}</g>')
        label_y = b-14 if surface=="lfo" else y+radius+8
    elif kind == "lamp":
        if ident == "quality_indicator":
            mark = panel_window((a+5,b+4,d-5,e-4))
            if isinstance(value,str):
                mark += asset(root,f"quality-{value}",x,y,w-16,h-9)
        elif ident.startswith("velocity_lamp."):
            mark = rect(a,b,d,e,"#e7a158" if value else "#372722","#241e18",2)
        else:
            mark = circle(x,y,radius*.65,"#26332b","#a58364") + circle(
                x,y,radius*.46,{"dim":"#b77a4d","mid":"#e3a354","bright":"#ffe6a7"}.get(value,"url(#lens)"))
        label_y = y+37 if ident=="overload" else y+radius+10
        if ident.startswith("velocity_lamp."):
            title = ""
    elif kind in {"display","field"}:
        mark = panel_window((a,b,d,e))
        if value and ident in DOTS:
            mark += asset(root, f"display-{DOTS[ident]}",x,y,w*.85,h*.68)
        elif value and ident in DIGITS:
            mark += asset(root,f"digits-{DIGITS[ident].replace('/','-')}",x,y,w-16,h-9)
        elif value and ident.endswith(".scope"):
            points = " ".join(f"{a+16+i*(w-32)/64:.2f},{y+sin(i*pi/16)*h*.22:.2f}" for i in range(65))
            mark += f'<polyline points="{points}" fill="none" stroke="{MINT}" stroke-width="3"/>'
        elif isinstance(value,str):
            mark += plate.caption(x,y,value,19,limit=w-18,fill=COPPER)
        title = ""
        label_y = y
    else:
        # Some source keys have an asymmetrical hit region because the indication
        # beside the cap can also be clicked. Centre the cap on the hardware pivot.
        hit_centred = surface not in {"upper","lfo"}
        cx = (a+d)/2 if hit_centred else x
        w = w*.86 if hit_centred else min(w*.68,84)
        h *= .68 if surface == "rail" else .86
        lit = value in {"lit","held"}
        mark = move(cx,y,button(w,h,value=="held",lit))
        if ident == "standalone.typing":
            mark += move(cx,y-2,rect(-19,-12,19,12,"none","#213029",3)
                         + "".join(rect(-14+col*5,-7+row*5,-11+col*5,-4+row*5,"#213029")
                                   for row in range(2) for col in range(6))
                         + rect(-9,3,9,6,"#213029"))
        else:
            mark += plate.caption(cx,y+(3 if value=="held" else -3),title,
                                  min(16,h*.43),fill=INK if lit else "#17231e",limit=w-12)
        title, label_y = "", y
    if show_caption and title:
        if kind == "switch" and surface=="wheels":
            mark += plate.caption(155,y,title,15,limit=101)
        elif kind=="toggle" and surface=="wheels":
            mark += plate.caption(122,y,title,16,limit=126)
        else:
            cap = 15 if surface in {"wheels","lfo"} or ident=="noise_type" or kind=="selector" else 18
            mark += plate.caption(x,label_y,title,cap,limit=184 if surface=="upper" else 205)
    plate.part(c,mark)


def copper_route(plate):
    # See voice.rs: three oscillators, noise and external input join at the mix bus.
    plate.add(panel_window((530,131,2914,188)))
    plate.add(path("M624 172H2790",stroke=COPPER,width=4))
    for x, label in [(624,"OSC 1"),(760,"OSC 2"),(894,"OSC 3"),(1028,"NOISE"),
                     (1184,"EXT INPUT"),(1496,"MIXER"),(2007,"LADDER FILTER"),
                     (2450,"VCA"),(2752,"OUTPUT")]:
        plate.add(plate.caption(x,148,label,16,fill=INK))
        if x < 1250:
            plate.add(path(f"M{x} 162 Q{x+12} 172 {x+40} 172",stroke=COPPER,width=2.2),
                      circle(x,162,3.5,COPPER))
        else:
            plate.add(path(f"M{x-13} 166L{x} 172L{x-13} 178",stroke=INK,width=2),
                      circle(x+12,172,4.5,COPPER))
    for n in range(5):
        petal = path("M0 0 Q-11 -10 0 -19 Q11 -10 0 0Z","none",COPPER,2)
        plate.add(f'<g transform="translate(2871 161) rotate({n*72})">{petal}</g>')
    plate.add(path("M2785 172Q2833 172 2871 161",stroke=COPPER,width=3))


@lru_cache
def dot_table(root):
    import re
    source = (root/"plugin-kit-materials.rs").read_text()
    table = source.split("const ASCII: [[u8; 7]; 95] = [",1)[1].split("    ];",1)[0]
    dots = [tuple(int(value,16) for value in re.findall(r"0x[0-9A-F]+", line.split("//")[0]))
            for line in table.splitlines() if "0x" in line]
    assert len(dots) == 95 and all(len(rows)==7 for rows in dots)
    return dict(zip(map(chr,range(32,127)),dots,strict=True))


def display_text(root,x,y,word,pitch,limit=None,left=False):
    data = dot_table(root)
    pixels = [(i*6+col,row) for i,char in enumerate(word) for row,bits in
              enumerate(data.get(char,data["?"])) for col in range(5) if bits & (16>>col)]
    if not pixels:
        return ""
    lo, hi = min(col for col,_ in pixels), max(col for col,_ in pixels)
    top, bottom = min(row for _,row in pixels), max(row for _,row in pixels)
    pitch = min(pitch,limit/(hi-lo+1)) if limit else pitch
    origin = lo if left else (lo+hi)/2
    return (f'<g aria-label="{escape(word,quote=True)}" fill="#efb06e">'
            + "".join(f'<circle cx="{x+(col-origin)*pitch:.3f}" cy="{y+(row-(top+bottom)/2)*pitch:.3f}" r="{pitch*.37:.3f}"/>'
                      for col,row in pixels) + "</g>")


def outlines(root):
    source = json.loads((root/"source-layout/page-keys.json").read_text())
    whites = [c for c in source["controls"] if c["kind"]=="white_key"]
    midi = min(int(c["param"]) for c in whites)
    return {f"key.{int(c['param'])-midi+1}":c["shape"] for c in whites}


def keys(plate,root,held=()):
    plate.add(rect(397,1108,3053,1742,"#26362d","#788978",7))
    whites = outlines(root)
    for c in sorted(SURFACE["keys"],key=lambda c: c["kind"]=="black_key"):
        ident = c["id"]
        kind = c["kind"]
        a,b,d,e = c["hit"]
        active = ident in held
        if kind=="white_key":
            dy = 5 if active else 0
            coords = " ".join(f"{x:.3f},{y+RAIL+(y+RAIL-b)/(e-b)*dy:.3f}" for x,y in whites[ident])
            strip = f'<polygon points="{coords}" fill="url(#ivory)" stroke="#7d7d60" stroke-width="2"/>'
            plate.part(c,strip + path(f"M{a+7} {e-13+dy} H{d-7}",stroke="#b19c80",width=4 if active else 7))
        elif kind=="black_key":
            dy = 7 if active else 0
            plate.part(c,rect(a,b,d,e+dy,"#25352e","#14231c",5)
                       + rect(a+4,b+12,d-4,e-26+dy,"url(#sage)",radius=4))
        else:
            hardware(plate,c,root,value=True if ident=="keyboard_range" else None)


def rail_geometry(root):
    import re
    source = (DESIGN.parent/"crates/ca72-panel/src/strip.rs").read_text()
    rows = source.split("const KEYS:",1)[1].split("];",1)[0]
    names = {"Keyboard":"keys","Mpe":"exp"}
    hosted = {}
    for x,w,k in re.findall(r"\(([0-9.]+), ([0-9.]+), BarTarget::(\w+)\)",rows):
        x,w = float(x),float(w)
        ident = f"rail.{names.get(k,k.lower())}"
        hosted[ident] = {**BY_ID[ident],"pos":[x,980],"hit":[x-w/2,949,x+w/2,1011]}
    assert len(hosted)==12
    hosted["rail.name"] = {**BY_ID["rail.name"],"pos":[1103,980],"hit":[262,955,1944,1005]}
    return hosted


def base(root, *, hosted=True, page="keys", compact=False, macro=False, advanced=False,
         drawer=None, static=False, held=()):
    plate = Plate()
    height = BAY if compact else HEIGHT
    plate.add(rect(0,0,WIDTH,height,"url(#shell)"))
    plate.add(rect(15,12,3093,118,"#384c3e","#a68664",5))
    plate.add(plate.caption(1554,58,"SOLARPUNK  GLASSHOUSE",46),
              plate.caption(2708,59,"CA-72",38,fill=COPPER))
    for x in (155.4,1087.8,2020.2,2952.6):
        plate.add(circle(x,108,7,"#715746","#554536"),
                  path(f"M{x-3} 110l6 -4",stroke="#c0a383",width=1))
    copper_route(plate)
    for x,spans in ((511,((232,639),(813,845))), (1134,((232,845),)),
                    (1824,((232,415),(464,845))), (2580,((232,845),)), (2945,((291,845),))):
        for a,b in spans:
            plate.add(path(f"M{x} {a}V{b}",stroke="#dc9b71",width=1.6))
    for x,y,name in [(265,255,"CONTROLLERS"),(823,876,"OSCILLATORS"),
                     (1450,876,"MIXER"),(2195,876,"FILTER / LOUDNESS CONTOURS"),
                     (2762,876,"OUTPUT")]:
        plate.add(plate.caption(x,y,name,22,fill=INK))
    plate.add(path("M45 899H3063",stroke="#e09e77",width=2))
    plate.add(rect(0,RAIL,WIDTH,BAY,"#37493c","#bd8f6c",0))
    if not compact:
        plate.add(rect(0,BAY,WIDTH,HEIGHT,"url(#shell)"))
        plate.add(rect(15,BAY,3093,1769,"url(#tray)","#987657",5))
        plate.add(path("M369 1044V1768",stroke="#bfa683",width=3))
    for left,right in ((0,15),(3093,3108)):
        plate.add(rect(left,0,right,height,"#473d32"))
    if not static:
        for c in SURFACE["upper"]:
            name = c["id"]
            if (name.endswith("_timed") or name.endswith("_shape_mod")) and not advanced:
                continue
            value = None
            if name=="quality_indicator":
                value = "hi"
            elif name in held:
                value = "held"
            elif name=="power_lamp":
                value = "mid"
            if name.endswith("_range"):
                value = -83.75 if advanced and name!="osc1_range" else 16.75
            elif name.endswith("_waveform"):
                value = -16.75
            elif name=="filter_poles":
                value = 50.25
            elif name=="filter_mode":
                value = -50.25
            hardware(plate,c,root,value,conditional=advanced)
        if not hosted:
            for c in SURFACE["standalone"]:
                hardware(plate,c,root,"held" if c["id"] in held else c["id"]=="standalone.tempo")
        for c in rail_geometry(root).values() if hosted else SURFACE["rail"]:
            ident = c["id"]
            lit = ident==f"rail.{drawer or page}" or (macro and ident=="rail.macro")
            hardware(plate,c,root,"held" if ident in held else
                     True if ident=="rail.name" else "lit" if lit and not compact else None)
    if static:
        for ident in ("phones","glide_jack","decay_jack"):
            hardware(plate,BY_ID[ident],root)
    if not static and not compact and drawer not in {"presets","midi"}:
        if macro:
            plate.add(rect(15,BAY,366,1769,"#344638","#818f6e",4))
            for c in SURFACE["macro"]:
                hardware(plate,c,root)
                if c["id"].endswith(".name"):
                    x,y = c["pos"]
                    plate.add(display_text(root,x,y,f"MACRO {c['id'][5]}",2.2))
        else:
            for c in SURFACE["wheels"]:
                hardware(plate,c,root)
        if page=="keys":
            keys(plate,root,held)
        elif page=="global":
            for x,word in ((673,"VOICES"),(1673,"STEREO"),(2720,"OUTPUT")):
                plate.add(plate.caption(x,1074,word,25))
            for c in SURFACE[page]:
                hardware(plate,c,root,True if c["id"] in DIGITS else None)
        elif page=="exp":
            for x,word in ((540,"INPUT"),(1594,"PRESSURE / TIMBRE"),(2548,"VELOCITY")):
                plate.add(plate.caption(x,1084,word,22))
            for c in SURFACE[page]:
                value = True if c["id"] in DIGITS else None
                hardware(plate,c,root,value)
                if c["kind"]=="display" and c["id"] not in DIGITS:
                    x,y = c["pos"]
                    if c["id"]=="exp.response":
                        a,b,d,e = c["hit"]
                        plate.add(path(f"M{a+22} {e-20} Q{x+35} {e-34} {d-22} {b+20}",stroke=MINT,width=4))
                    else:
                        plate.add(display_text(root,x,y,{"exp.input":"MPE · AUTO","exp.last":"NO INPUT",
                                                        "exp.modulates":"UNASSIGNED"}[c["id"]],3))
        else:
            for c in SURFACE[page]:
                ident = c["id"]
                hardware(plate,c,root,True if ident.endswith(".scope") else None)
                x,y = c["pos"]
                if ident.endswith(".scope"):
                    plate.add(plate.caption(x,y-62,f"LFO {ident[3]}",22,fill=MINT))
                elif ident.endswith(".modulates"):
                    plate.add(display_text(root,x,y,"MODULATES",3.2))
        if drawer in {"arp","fx","fx_pins"}:
            depth = {"arp":265,"fx":170,"fx_pins":370}[drawer]
            plate.obscure_captions((370,BAY,3080,BAY+depth))
            plate.add(rect(370,BAY,3080,BAY+depth,"#34493e","#a0886a",5))
            deck = "ARPEGGIATOR" if drawer=="arp" else "EFFECTS"
            plate.add(plate.caption(420,1070,deck,19,align="left"))
            surfaces = ("fx","fx_pins") if drawer=="fx_pins" else (drawer,)
            for surface in surfaces:
                for c in SURFACE[surface]:
                    hardware(plate,c,root,True if c["id"] in DIGITS else None)
                    if c["id"].startswith("fx.") and c["kind"] in {"display","field"}:
                        x,y = c["pos"]
                        label = ("REVERB","DELAY","CHORUS","EQ")[int(c["id"][7])-1]
                        value = label if c["kind"]=="display" else ("MIX","TIME","TONE","LEVEL")[int(c["id"].split(".")[2][-1])-1]
                        plate.add(display_text(root,x,y,value,4 if c["kind"]=="display" else 2.4))
    if not static:
        x,y = (3063,HEIGHT-30) if not compact else (3063,BAY-32)
        plate.part(BY_ID["resize_grip"],"".join(path(
            f"M{x+i} {y+14}l{23-i} {-23+i}",stroke="#b79370",width=3) for i in (0,7,14)))
    return plate,height


def preset(plate,root,midi=False):
    plate.add(rect(15,BAY,3093,1769,"#394c3f","#a0886a",5))
    for bounds,title in [((63,1151,750,1748),"TAGS"),((814,1092,2290,1748),"PRESETS"),
                         ((2354,1285,3032,1748),"PRESET")]:
        plate.add(panel_window(bounds))
        if title!="PRESET":
            plate.add(plate.caption(bounds[0]+8,bounds[1]-10,title,18,align="left"))
    for entry in SURFACE["presets"]:
        hardware(plate,entry,root,"lit" if entry["id"]=="presets.all" else None)
    for i,word in enumerate(["FILTER","FACTORY","BASS","LEAD","PAD","SEQUENCE"]):
        plate.add(display_text(root,102,1177+i*36,word,4,left=True))
    if midi:
        for i,(name,cc,action) in enumerate([("CUTOFF","CC 74","REMOVE"),("VOLUME","CC 7","REMOVE"),
                                             ("TUNE","UNASSIGNED","LEARN"),("MOD MIX","WAITING","CANCEL")]):
            for x,word in ((870,name),(1410,cc),(2010,action)):
                plate.add(display_text(root,x,1150+i*36,word,4,left=True))
        for entry in SURFACE["midi_list"]:
            plate.ids.add(entry["id"])
    else:
        for i,(name,tag) in enumerate([("WORKSHOP BASS","BASS"),("SUNROOM","PAD"),
                                       ("GLASS CANOPY","LEAD"),("ROOT DIVISION","SEQUENCE")]):
            for x,word in ((850,">" if i==0 else " "),(920,name),(1895,"FACTORY"),(2100,tag)):
                plate.add(display_text(root,x,1150+i*36,word,4,left=True))
    for i,word in enumerate(["WORKSHOP BASS","FACTORY","BASS"]):
        plate.add(display_text(root,2386,1320+i*36,word,4,left=True))
    plate.ids.update(c["id"] for c in SURFACE["preset_list"])


def component_study(root):
    plate = Plate()
    plate.add(rect(0,0,WIDTH,1030,"url(#shell)"))
    plate.add(plate.caption(100,68,"SOLARPUNK GLASSHOUSE  /  PART AND STATE STUDY",35,align="left"))
    samples = [
        ("SEED KNOB","cutoff", -35), ("DETENT SELECTOR","osc1_range", 30),
        ("LEAF ROCKER · OFF","osc1_on",False), ("LEAF ROCKER · ON","osc1_on",True),
        ("TOGGLE · UP","quality",-50), ("TOGGLE · MIDDLE","quality",0),
        ("TOGGLE · DOWN","quality",50), ("BUTTON · RELEASED","rail.keys",None),
        ("BUTTON · DEPRESSED","rail.keys","held"), ("OPEN SOURCE JACK","velocity_jack",None),
        ("GLIDE · INACTIVE","glide_jack",None), ("DECAY · INACTIVE","decay_jack",None),
        ("PHONES · INACTIVE","phones",None), ("WHEEL","mod_wheel","down"),
        ("UNLIT LENS","power_lamp",None), ("DIM LENS","power_lamp","dim"),
        ("MID LENS","power_lamp","mid"), ("BRIGHT LENS","power_lamp","bright"),
        ("DOT MATRIX","rail.name",True), ("SEVEN SEGMENT","global.drive",True),
        ("QUALITY · HIDDEN","quality_indicator",None), ("QUALITY · LO","quality_indicator","lo"),
        ("QUALITY · HI","quality_indicator","hi"), ("QUALITY · ULTRA","quality_indicator","ultra"),
    ]
    for i,(caption,ident,value) in enumerate(samples):
        x,y = 235+i%8*378,210+i//8*230
        c = BY_ID[ident]
        ox,oy = c["pos"]
        a,b,d,e = c["hit"]
        scale = .60 if ident=="mod_wheel" else 1
        bounds = [x+(a-ox)*scale,y+(b-oy)*scale,x+(d-ox)*scale,y+(e-oy)*scale]
        if ident=="rail.name":
            bounds = [x-155,y-25,x+155,y+25]
        sample = {**c,"pos":[x,y],"hit":bounds}
        plate.add(rect(x-176,y-105,x+176,y+103,"#3b5043","#a37f5e",5))
        hardware(plate,sample,root,value,show_caption=False)
        plate.add(plate.caption(x,y+80,caption,19,limit=330))
    for x,pressed in ((100,False),(1630,True)):
        plate.add(rect(x,826,x+1310,986,"#34473d","#af8a69",8))
        plate.add(plate.caption(x+350,900,"KEYS · "+("DEPRESSED" if pressed else "RELEASED"),24))
        dy = 8 if pressed else 0
        for i in (0,1):
            a,b = x+620+i*96,842+dy
            shape = (f"M{a} {b}h{60 if not i else 90}v65h{30 if not i else 0}v53h-90"
                     + ("v-118" if not i else "v-53h28v-65h62")+"Z")
            plate.add(path(shape,"url(#ivory)","#91816a",2))
        plate.add(rect(x+684,843+dy,x+735,920+dy,"url(#sage)","#213027",4))
        plate.add(path(f"M{x+626} {959+dy}h78 M{x+723} {959+dy}h78",stroke="#a99776",width=5))
    return plate,1030


def clearance(name,plate,width):
    caps = plate.captions
    violations = []
    s = width/WIDTH
    for i,(word,a,b,c,d,h) in enumerate(caps):
        for other,e,f,g,j,k in caps[i+1:]:
            # Compare the ink boxes after snapping outwards to real pixel boundaries.
            from math import ceil,floor
            dx = max(0,floor(s*e)-ceil(s*c),floor(s*a)-ceil(s*g))
            dy = max(0,floor(s*f)-ceil(s*d),floor(s*b)-ceil(s*j))
            gap = hypot(dx,dy)
            limit = min(h,k)*s*.5
            if gap+1e-6<limit:
                violations.append((name,width,word,other,round(gap,2),round(limit,2)))
    return violations


def write_proofs(root):
    import overlays
    overlays.validate_source_svg(root)
    out = root/"proofs"
    log = root/"checks"
    log.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    views = {
        "hosted-default": dict(page="keys"),
        "hosted-collapsed": dict(compact=True),
        "hosted-global": dict(page="global"),
        "hosted-lfo": dict(page="lfo"),
        "hosted-exp": dict(page="exp"),
        "hosted-macro": dict(macro=True),
        "hosted-macro-lfo": dict(page="lfo",macro=True),
        "hosted-arp": dict(drawer="arp"),
        "hosted-conditional": dict(advanced=True),
        "hosted-held": dict(held=("key.14","key.15")),
        "standalone-default": dict(hosted=False),
        "standalone-collapsed": dict(hosted=False,compact=True),
        "standalone-fx": dict(hosted=False,drawer="fx"),
        "standalone-fx-pins": dict(hosted=False,drawer="fx_pins"),
        "static-plate": dict(static=True),
        "presets": dict(drawer="presets"),
        "midi-map": dict(drawer="midi"),
    }
    plates = {name:base(root,**args) for name,args in views.items()}
    for name in ("presets","midi-map"):
        preset(plates[name][0],root,midi=name=="midi-map")
    for surface,title in [
        ("settings","SETTINGS"),("settings_submenu","SETTINGS CHOICES"),
        ("lfo_menu","LFO MENU"),("parameter_menu","PARAMETER MENU"),
        ("modulation_overlay","MODULATION / MIDI LEARN / VALUE ENTRY"),
        ("preset_edit","PRESET EDIT / CONFIRMATION"),("fx_browser","FX BROWSER / PARAMETERS"),
        ("notices","NOTICES / STATUS"),
    ]:
        standalone = surface=="fx_browser"
        name=f"{surface.replace('_','-')}-study"
        plate,height = base(root,hosted=not standalone,drawer="fx" if standalone else None)
        overlays.template(plate,(surface,),title)
        plates[name] = plate,height
    for name in ("refresh-focus","tempo-list","apply-error","realtime-warning","realtime-and-issue"):
        plate,height = base(root,hosted=False)
        overlays.source_layer(plate,root,name)
        plates[f"audio-midi-{name}"] = plate,height
    for name,highlight in (("devices-initial",0),("devices-paged",10),("devices-end",15)):
        plate,height = base(root,hosted=False)
        overlays.paging(plate,root,highlight)
        plates[f"audio-midi-{name}"] = plate,height
    for split in (False,True):
        name = "ultra-notice-split" if split else "ultra-notice-whole"
        for compact in (False,True):
            plate,height = base(root,compact=compact)
            overlays.ultra_notice(plate,root,split,compact)
            plates[f"{name}-{'compact' if compact else 'expanded'}"] = plate,height
    plates["part-and-state-study"] = component_study(root)
    passive = {"glide_jack","decay_jack"}
    for name,(plate,height) in plates.items():
        show = height==HEIGHT and name not in {"presets","midi-map","hosted-macro","hosted-macro-lfo"}
        if name in views:
            assert (plate.ids & passive) == (passive if show else set()), name
    union = set.union(*(p.ids for p,_ in plates.values()))
    if union != BY_ID.keys():
        raise RuntimeError(f"Proof coverage missing {sorted(BY_ID.keys()-union)}; extra {sorted(union-BY_ID.keys())}")
    violations, coverage = [], []
    for name,(plate,height) in plates.items():
        file = out/f"{name}.svg"
        file.write_text(plate.svg(height))
        widths = (3840,1380,860)
        for width in widths:
            directory = out/str(width)
            directory.mkdir(exist_ok=True)
            raster_height = round(height*width/WIDTH)
            subprocess.run(["rsvg-convert","-w",str(width),"--page-width",str(width),
                            "--page-height",str(raster_height),"-o",str(directory/f"{name}.png"),
                            str(file)],check=True)
            violations.extend(clearance(name,plate,width))
        coverage.append((name,height,len(plate.ids),','.join(sorted(plate.ids))))
    import csv
    for name,head,rows in (
        ("coverage",("proof","view_height","mapped_ids","ids"),coverage),
        ("optical-gaps",("proof","width","first","second","gap_px","min_required_px"),violations),
    ):
        with (log/f"{name}.tsv").open("w") as file:
            writer = csv.writer(file,delimiter="\t")
            writer.writerow(head)
            writer.writerows(rows)
    print(f"{len(plates)} SVGs, {len(plates)*3} raster proofs, {len(union)} mapped placements")
    print(f"{len(violations)} caption clearance violations")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence",type=Path)
    args = parser.parse_args()
    write_proofs(args.evidence.resolve())
