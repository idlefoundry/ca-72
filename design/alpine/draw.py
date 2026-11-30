"""Draw Alpine Cartography proof plates in stock CA-72 drawing coordinates."""
import argparse
import base64
from collections import defaultdict
from functools import lru_cache
import html
import itertools
import json
from math import cos, hypot, pi, sin
from pathlib import Path
import random
import re
import subprocess
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

from source import MANIFEST, PANEL, PLUGIN, ROOT, dialog_geometry, menu, source_geometry

INK = "#253631"
RIVER = "#15575a"
AMBER = "#ffb265"
ALU = "#ddd1b5"
WIDTH = 3108
HEIGHT = 1775
BAY = 1041
ASSETS = PANEL / "assets/worn"
CHANNELS = {
    "controllers": (15, 524), "oscillators": (524, 1120), "mixer": (1120, 1810),
    "filter": (1810, 2570), "output": (2570, 2940), "quality": (2940, 3093),
}
STAGES = [
    (550, 43, "OSCILLATORS"), (1180, 58, "MIXER"), (1815, 74, "FILTER"),
    (2235, 89, "VCA"), (2788, 103, "MAIN OUTPUT"),
]
CAPTIONS = dict(
    osc_mod="OSC. MODULATION", osc3_control="OSC. 3 CONTROL",
    cutoff="CUTOFF", contour_amount="CONTOUR",
    filter_attack="ATTACK", filter_decay="DECAY", filter_sustain="SUSTAIN",
    loudness_attack="ATTACK", loudness_decay="DECAY", loudness_sustain="SUSTAIN",
    ext_on="EXTERNAL INPUT", ext_volume="VOLUME", noise_volume="VOLUME",
    noise_on="NOISE", noise_type="WHITE / PINK", main_output="OUTPUT ON",
    volume="VOLUME", feedback="FEEDBACK", note_priority="PRIORITY",
    keyboard_control_1="KEYBOARD 1", keyboard_control_2="KEYBOARD 2",
    filter_poles="FILTER POLES", filter_mode="FILTER MODE", quality_indicator="",
    power_lamp="", velocity_jack="VELOCITY", octave_down="−", octave_up="+",
    standalone_typing="KEYS",
)
GRADIENTS = '''
<linearGradient id="birch" x1="0" x2="1" y1="0" y2="1" gradientUnits="objectBoundingBox">
<stop stop-color="#dac39d"/><stop offset=".58" stop-color="#c5a376"/><stop offset="1" stop-color="#a68258"/>
</linearGradient>
<linearGradient id="alu" x1="0" x2="0" y1="0" y2="1">
<stop stop-color="#eee4cc"/><stop offset=".36" stop-color="#e3d9bf"/><stop offset="1" stop-color="#c8bda2"/>
</linearGradient>
<linearGradient id="slate" x1="0" x2=".25" y1="0" y2="1">
<stop stop-color="#53605a"/><stop offset=".6" stop-color="#34423d"/><stop offset="1" stop-color="#25332e"/>
</linearGradient>
<linearGradient id="metal" x1="0" x2="1" y1="0" y2="1">
<stop stop-color="#eee1bc"/><stop offset=".33" stop-color="#b8a27a"/><stop offset=".7" stop-color="#6f6952"/><stop offset="1" stop-color="#b8a481"/>
</linearGradient>
<linearGradient id="glass" x1="0" x2="0" y1="0" y2="1">
<stop stop-color="#171d1c"/><stop offset=".3" stop-color="#272c24"/><stop offset="1" stop-color="#1f2420"/>
</linearGradient>
<linearGradient id="key-ivory" x1="0" x2="0" y1="0" y2="1">
<stop stop-color="#afa793"/><stop offset=".17" stop-color="#ece3cd"/><stop offset=".9" stop-color="#e3dac7"/><stop offset="1" stop-color="#faf0d7"/>
</linearGradient>
<radialGradient id="dome" cx=".34" cy=".3" r=".65">
<stop stop-color="#fff4bc"/><stop offset=".22" stop-color="#ef9f55"/><stop offset=".75" stop-color="#ad512a"/><stop offset="1" stop-color="#5b2818"/>
</radialGradient>
'''


def fmt(value):
    return f"{value:.3f}".rstrip("0").rstrip(".") or "0"


def tag(name, **attributes):
    attrs = " ".join(f'{k.replace("_", "-")}="{html.escape(fmt(v) if isinstance(v, float) else str(v), quote=True)}"'
                     for k, v in attributes.items())
    return f"<{name} {attrs}/>"


def rect(box, fill, *, radius=0, **attrs):
    x, y, r, b = box
    return tag("rect", x=x, y=y, width=r-x, height=b-y, rx=radius, fill=fill, **attrs)


def circle(x, y, r, fill, **attrs):
    return tag("circle", cx=x, cy=y, r=r, fill=fill, **attrs)


def path(points, fill="none", **attrs):
    d = "M " + " L ".join(f"{fmt(x)} {fmt(y)}" for x, y in points)
    return tag("path", d=d + (" Z" if fill != "none" else ""), fill=fill, **attrs)


def line(x1, y1, x2, y2, stroke, width=1, **attrs):
    return tag("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=width, **attrs)


@lru_cache(maxsize=None)
def font(weight):
    filename = subprocess.check_output(
        ["fc-match", "-f", "%{file}", f"Noto Serif:style={weight}"], text=True
    )
    face = TTFont(filename)
    return face.getGlyphSet(), face.getBestCmap(), face["head"].unitsPerEm, face["OS/2"].sCapHeight


@lru_cache(maxsize=None)
def lettering(value, weight):
    glyphs, cmap, em, cap = font(weight)
    bounds = []
    shapes = []
    x = 0
    for char in value:
        glyph = glyphs[cmap.get(ord(char), cmap[ord("?")])]
        outline = SVGPathPen(glyphs)
        glyph.draw(outline)
        ink = BoundsPen(glyphs)
        glyph.draw(ink)
        if ink.bounds:
            l, t, r, b = ink.bounds
            bounds.append((l + x, t, r + x, b))
            shapes.append(tag("path", d=outline.getCommands(), transform=f"translate({x} 0)"))
        x += glyph.width
    if not bounds:
        return "", (0, 0, 0, 0), em, cap
    l, t, r, b = zip(*bounds)
    return "".join(shapes), (min(l), min(t), max(r), max(b)), em, cap


class Drawing:
    def __init__(self, height=HEIGHT):
        self.height = height
        self.body = []
        self.captions = []
        self.parts = {}

    def add(self, *shapes):
        self.body.extend(shapes)

    def text(self, x, y, value, size, *, limit=1000, align="center", fill=INK,
             weight="SemiBold", measure=True):
        shapes, (l, t, r, b), em, cap = lettering(value, weight)
        if not shapes:
            return
        scale = min(size / em, limit / (r-l))
        ox = x - (l if align == "left" else (l+r)/2) * scale
        oy = y + (t+b)/2 * scale
        self.add(f'<g fill="{fill}" aria-label="{html.escape(value, quote=True)}" '
                 f'transform="translate({fmt(ox)} {fmt(oy)}) scale({scale:.10f} {-scale:.10f})">' +
                 shapes + "</g>")
        if measure:
            self.captions.append((value, (ox+l*scale, oy-b*scale, ox+r*scale, oy-t*scale), cap*scale))

    def svg(self, width):
        height = round(self.height * width / WIDTH)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{width}" height="{height}" viewBox="0 0 {WIDTH} {self.height}">'
                f'<defs>{GRADIENTS}</defs>' + "".join(self.body) + "</svg>\n")


def relief(d, y0, y1, center, spread, count):
    """Cut contour rings across exposed birch. Each outline describes the same massif."""
    cx, cy = center
    rx, ry = spread
    label = f"birch-{y0}-{int(cx)}"
    d.add(f'<clipPath id="{label}">{rect((15,y0,3093,y1), "#fff")}</clipPath>',
          f'<g clip-path="url(#{label})">')
    randomizer = random.Random(int(cx))
    for n in range(125):
        y = randomizer.uniform(y0, y1)
        x = randomizer.uniform(-300, 3040)
        right = x + randomizer.uniform(65, 660)
        d.add(tag("path", d=f"M {x:.2f} {y:.2f} Q {(x+right)/2:.2f} {y+2.8:.2f} {right:.2f} {y:.2f}",
                  fill="none", stroke="#69492e", stroke_width=.65, opacity=.16))
    for index in range(1, count + 1):
        pts = []
        for angle in range(0, 361, 4):
            a = angle * pi / 180
            r = index/count * (1 + .13*sin(3*a+.4) + .09*cos(5*a+index*.07))
            pts.append((cx + rx*r*cos(a) + index*12, cy + ry*r*sin(a) + index*1.9))
        d.add(path([(x,y+2) for x,y in pts], stroke="#f5dbae", stroke_width=1.3, opacity=.65),
              path(pts, stroke="#6e4b2f", stroke_width=1.5 if index%5 else 2.5, opacity=.58))
    d.add("</g>")


def plate(d, box):
    d.add(rect(box, "url(#alu)", radius=3, stroke="#716c58", stroke_width=2))
    x,y,r,b = box
    d.add(line(x+3,y+3,r-3,y+3,"#fff6df",1.7,opacity=.85),
          line(x+3,b-2,r-3,b-2,"#5e4e37",1.3,opacity=.6))


def screw(d, x, y, r=7):
    d.add(circle(x+1, y+1.8, r+1, "#514a38"), circle(x,y,r,"url(#metal)"),
          line(x-r*.55,y-r*.38,x+r*.55,y+r*.38,"#463d2c",2))


def cabinet(d, expanded=True, standalone=False):
    d.add(rect((0,0,WIDTH,d.height), "#4d4232"),
          rect((15,10,3093,d.height-6), "url(#birch)"))
    relief(d, 12, 129, (805,-16), (985,186), 22)
    relief(d, 929, min(d.height-6,1040), (2250,944), (1000,170), 14)
    for x in (7, 3101):
        d.add(line(x, 9, x, d.height-7, "#987654", 7), line(x, 9, x, d.height-7, "#d0ad78", 1))
    for x0, x1 in CHANNELS.values():
        plate(d, (x0+3, 134, x1-3, 916))
    for x in (154, 1092, 2028, 2954):
        screw(d, x, 117)
    for x in (30, 3078):
        for y in (149, 903):
            screw(d, x, y, 6)
    if expanded:
        d.add(rect((17, BAY+2, 3091, HEIGHT-8), "url(#birch)"))
        plate(d, (22, BAY+10, 360, HEIGHT-12))
    d.text(49, 41, "CA-72", 49, align="left", weight="Bold")
    d.text(50, 91, "ALPINE CARTOGRAPHY", 23, align="left", limit=201 if standalone else 400)
    d.text(2668, 46, "IDLE FOUNDRY", 36, align="left", weight="Bold")
    stages = [(940,43,"OSCILLATORS"), *STAGES[1:]] if standalone else STAGES
    points = [(x,y) for x,y,_ in stages]
    d.add(path(points, stroke="#f3dec1", stroke_width=9),
          path(points, stroke=RIVER, stroke_width=4))
    for x,y,label in stages:
        d.add(circle(x,y,6,RIVER))
        d.text(x,y-17,label,25,fill=RIVER,weight="Bold",limit=310)
    for (x,y),(nx,ny) in zip(points,points[1:]):
        mx,my=(x+nx)/2,(y+ny)/2
        d.add(path([(mx-7,my-6),(mx+7,my),(mx-7,my+6)],RIVER))
    d.text(1480, 94, "NOISE + EXTERNAL INPUT", 20, limit=360)
    d.add(path([(1420,84),(1310,81),(1260,61)], stroke=RIVER, stroke_width=1.7),
          path([(1264,70),(1260,61),(1270,61)], RIVER))
    for x, text in [(260,"CONTROLLERS"),(785,"OSCILLATOR BANK"),(1465,"MIXER"),(2188,"FILTER"),
                    (2755,"OUTPUT")]:
        d.text(x, 152, text, 29, weight="Bold")
    d.text(2283, 815, "LOUDNESS CONTOUR  /  VCA", 27, weight="Bold")
    d.text(2283, 577, "FILTER CONTOUR", 23, weight="Bold")
    for y in (577,815):
        d.add(line(2015,y,2080,y,"#85775a"), line(2495,y,2535,y,"#85775a"))


def dots(text, kit):
    ascii_section = kit.split("const ASCII:")[1].split("= [", 1)[1].split("];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9a-fA-F]{2},?\s*){7})\]", ascii_section)
    assert len(rows) == 95
    glyphs = [[int(n,16) for n in re.findall(r"0x[0-9a-fA-F]{2}", row)] for row in rows]
    text = text.upper().replace("−", "-").replace("·", ".")
    pixels = [(i*6+k, j) for i, c in enumerate(text)
              for j, row in enumerate(glyphs[ord(c)-32 if 32 <= ord(c) <= 126 else 31])
              for k in range(5) if row & (16 >> k)]
    if not pixels:
        return []
    return pixels


def dot_ink(d, box, value, kit, *, max_pitch=5):
    x,y,r,b=box
    pts = dots(value, kit)
    if not pts:
        return
    l,t,rr,bb = min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
    k = min(max_pitch, (r-x-8)/(rr-l+1), (b-y-6)/(bb-t+1))
    if k <= 0:
        return
    xc, yc = (x+r)/2, (y+b)/2
    d.add(*(circle(xc+(px-(l+rr)/2)*k,yc+(py-(t+bb)/2)*k,k*.36,AMBER) for px,py in pts))


def segment_ink(d, box, text, source):
    x,y,r,b=box
    x += 5
    r -= 5
    pitch = 44
    height = 84*.64
    width,thick=pitch*.68,pitch*.19
    cells=re.findall(r"\('([^'])', \"([^\"]*)\"\)",source.split("const SEGS:")[1].split("];",1)[0])
    assert len(cells)==18
    glyph = dict(cells)
    dx = thick/2+1.3
    y1,y2,y3,y4=thick/2+1.2,height/2-1.2,height/2+1.2,height-thick/2-1.2
    seg = dict(a=(dx,0,width-dx,thick), g=(dx,height/2-thick/2,width-dx,height/2+thick/2),
               d=(dx,height-thick,width-dx,height),f=(0,y1,thick,y2),e=(0,y3,thick,y4),
               b=(width-thick,y1,width,y2),c=(width-thick,y3,width,y4))
    parsed = re.findall(r"[^.]\.?", text)
    k = min(1,(r-x)/max(1,len(parsed)*pitch),(b-y-6)/height)
    xp=(x+r-len(parsed)*pitch*k)/2
    yp=(y+b-height*k)/2
    for i, symbol in enumerate(parsed):
        d.add(f'<g transform="translate({xp+pitch*i*k:.5f} {yp:.5f}) scale({k:.7f}) skewX(-7)">')
        for letter, bounds in seg.items():
            d.add(rect(bounds,AMBER,radius=thick/2,opacity=1 if letter in glyph.get(symbol[0],"") else .07))
        if symbol.endswith("."):
            d.add(circle(width+4.5,height-3,thick*.55,AMBER))
        d.add("</g>")


def dial(d,x,y,r,angle,selector=False):
    angles = [a-90 for a in selector_art()[1]] if selector else list(range(120,421,10))
    for i, angle_degrees in enumerate(angles):
        a = angle_degrees*pi/180
        long = selector or i%5==0
        rin = r+(7 if long else 13)
        col = "#4e523e" if long else "#78745d"
        d.add(line(x+rin*cos(a),y+rin*sin(a),x+(r+19)*cos(a),y+(r+19)*sin(a),
                   col,2.0 if long else 1.15))
    d.add(circle(x+2,y+4,r+2,"#4a4631",opacity=.34),
          circle(x,y,r+1,"#3c3a2d",stroke="#322c20",stroke_width=2),
          circle(x,y,r-2,"url(#metal)"),
          circle(x,y,r-9,"#252b25"),
          circle(x,y,r-12,"url(#slate)",stroke="#cfc3a3",stroke_width=1.5))
    teeth = 12 if selector else 24
    for n in range(teeth):
        a = n*2*pi/teeth
        dx,dy = cos(a), sin(a)
        d.add(line(x+dx*(r-11),y+dy*(r-11),x+dx*(r-4),y+dy*(r-4),"#342e23",2.0))
    if angle is not None:
        a=angle*pi/180
        dx,dy=cos(a),sin(a)
        d.add(path([(x+dx*(r-3),y+dy*(r-3)), (x+dx*(r*.24)-dy*3.6,y+dy*(r*.24)+dx*3.6),
                    (x+dx*(r*.24)+dy*3.6,y+dy*(r*.24)-dx*3.6)],"#f1d795"))
    d.add(circle(x,y,3.5,"#a78c62"))



@lru_cache(maxsize=None)
def selector_art():
    art=(PANEL / "src/art.rs").read_text()
    waves=dict(re.findall(r'const (\w+): &str = "(M -[^"]+)";', art))
    angles=[float(a) for a in re.search(r"const SIX: .*?= \[(.*?)\];",art)[1].split(",")]
    sets={}
    for name in ("RANGES","WAVES12","WAVES3","WAVES3_CONTINUOUS","POLES","MODES"):
        values=re.search(rf"const {name}: .*?= \[(.*?)\];",art)[1]
        sets[name]=[v.strip(' "') for v in values.split(",")]
    return waves,angles,sets


def selector_ink(d,id,x,y,state):
    waves,angles,sets=selector_art()
    if id.endswith("_range"):
        labels="RANGES"
    elif id=="filter_poles":
        labels="POLES"
    elif id=="filter_mode":
        labels="MODES"
    elif id=="osc3_waveform":
        labels="WAVES3_CONTINUOUS" if state=="continuous" else "WAVES3"
    else:
        labels="WAVES12"
    for a,value in zip(angles,sets[labels]):
        a=a*pi/180
        px,py=x+89*sin(a),y-89*cos(a)
        if value in waves:
            d.add(tag("path",d=waves[value],fill="none",stroke=INK,stroke_width=1.9,
                      transform=f"translate({fmt(px)} {fmt(py)}) scale(.75)"))
        elif value:
            d.text(px+5 if a< -1.4 else px,py,value,17,limit=26)

def cap(d, box, *, active=False, depressed=False, frame=True):
    x,y,r,b=box
    face = (x+5, y+(7 if depressed else 3), r-5, b-(6 if depressed else 9))
    if frame:
        d.add(rect(box,"#514b37",radius=6,stroke="#a48961",stroke_width=2))
    d.add(rect(face,"#a48756" if active else "url(#slate)",radius=4,
               stroke="#bba77f",stroke_width=1))
    d.add(line(x+9,face[1]+2,r-9,face[1]+2,"#f3dfae",1,opacity=.54),
          line(x+8,face[3]-1,r-8,face[3]-1,"#1c2723",2,opacity=.7))


def jack(d,x,y,r,*,dim=False,hexnut=True):
    d.add(f'<g opacity="{.5 if dim else 1}">')
    if hexnut:
        d.add(path([(x+r*cos(pi/3*n),y+r*sin(pi/3*n)) for n in range(6)],
                   "url(#metal)",stroke="#60533b",stroke_width=1.5))
    d.add(circle(x,y,r*.63,"#242620",stroke="#b9a789",stroke_width=2),
          circle(x,y,r*.33,"#111713",stroke="#363c31",stroke_width=1.3),"</g>")


def glass(d, box):
    x,y,r,b=box
    d.add(rect(box,"url(#glass)",radius=6,stroke="#897d60",stroke_width=2),
          line(x+6,y+3,r-6,y+3,"#b8a986",1.3,opacity=.45))


def toggle(d, x, y, w, h, across, state):
    d.add(circle(x,y,min(w,h)*.27,"url(#metal)",stroke="#635b46",stroke_width=2),
          circle(x,y,min(w,h)*.18,"#292e26"))
    dx,dy = ((state*31,0) if across else (0,state*29))
    d.add(line(x,y,x+dx,y+dy,"#3b3d31",14),
          line(x-1,y-1,x+dx-1,y+dy-1,"#a8a089",6),
          circle(x+dx,y+dy,10,"url(#metal)",stroke="#6f6651",stroke_width=2))


def wheel(d,box):
    x,y,r,b=box
    d.add(rect(box,"#252c24",radius=15,stroke="#857155",stroke_width=2),
          rect((x+12,y+12,r-12,b-13),"url(#slate)",radius=14))
    for at in range(int(y+18),int(b-14),13):
        d.add(line(x+19,at,r-19,at,"#809088",2,opacity=.47))
    d.add(line(x+17,(y+b)/2,r-17,(y+b)/2,"#d4b77c",3))


@lru_cache(maxsize=None)
def artwork(name):
    return base64.b64encode((ASSETS / name).read_bytes()).decode("ascii")


def quality(d,x,y,state):
    d.add(circle(x,y,56,"#584c36",stroke="#ead3a3",stroke_width=2),
          circle(x,y,51,"url(#glass)",stroke="#a0875d",stroke_width=2))
    choices = {"LO":"hamster-wheel.png","HI":"ultra-lens-on.png","ULTRA":"tesla-lens-on.png"}
    if state in choices:
        name=choices[state]
        d.add(f'<image x="{x-44}" y="{y-44}" width="88" height="88" '
              f'xlink:href="data:image/png;base64,{artwork(name)}"/>')


def key(d, box, black, pressed=False):
    x,y,r,b=box
    travel = 8 if pressed else 0
    d.add(rect((x+2,y,r-2,b),"#333c31",radius=4),
          rect((x+3,y+3+travel,r-3,b-9+travel),
               "url(#slate)" if black else "url(#key-ivory)",radius=4,
               stroke="#655c48",stroke_width=1.4))
    d.add(line(x+6,b-11+travel,r-6,b-11+travel,"#819189" if black else "#fff1d1",2))


def short(c):
    name=c["id"]
    if name in CAPTIONS:
        return CAPTIONS[name]
    if m:=re.fullmatch(r"osc([123])_(.*)",name):
        return {"range": "RANGE", "frequency": "FREQUENCY", "waveform": "WAVEFORM",
                "volume": "VOLUME", "on": "IN", "shape_mod": "MOD",
                "timed": "TIMED"}.get(m[2], c["label"])
    if m:=re.fullmatch(r"lfo[1-4]_(.*)",name):
        return {"polarity":"UNI","level":"OUT","mode":"MODE","timed":"TIMED"}.get(m[1],m[1].upper())
    return c["label"].split(" (")[0].upper()


def part(d,c,kit,segments,*,state="",value=None,static=False):
    id,kind,surface = (c[k] for k in ("id","kind","surface"))
    x,y=c["pos"]
    box=tuple(c["hit"])
    l,t,r,b=box
    w,h=r-l,b-t
    text=short(c)
    d.parts[id] = [x,y,box]
    d.add(f'<g id="{id.replace(".","-")}" data-kind="{kind}">')
    if kind in ("knob","selector"):
        rad = min(w,h)/2-12
        if not static:
            angle = (-106.75 if id in ("filter_mode","filter_poles") else -140.25) if kind=="selector" else -118
            dial(d,x,y,rad,angle,kind=="selector")
        label_y = t-21
        if surface == "upper" and kind == "selector":
            label_y = y+66 if id.startswith("filter_") else t-49
            selector_ink(d, id, x, y, state)
            if id.startswith(("osc2_", "osc3_")):
                text = ""  # A common heading serves each aligned oscillator column.
        if surface not in ("macro", "fx_pins"):
            if id=="filter_poles":
                text="POLES"
                label_y-=8
            d.text(x,label_y,text,24,limit=162 if id=="contour_amount" else 185)
    elif kind in ("switch","button","tab"):
        facing_box=(l+3,t+3,r-3,b-3)
        if kind=="switch" and h>w:
            if not static:
                cap(d,facing_box,active=state=="on",depressed=state=="pressed")
            d.text(x-27 if id=="osc3_control" else x-28 if id=="noise_type" else x,
                   b+18,text,21,limit=128)
        else:
            if not static:
                cap(d,facing_box,active=state in ("on","selected"),depressed=state=="pressed")
            if surface=="wheels":
                d.text(161 if id=="retrigger" else 156,y,text,21,limit=96)
            elif not static:
                d.text((l+r)/2,(t+b)/2-1,text,27 if h>39 else 23,limit=w-15,
                       fill="#f3e8ce",weight="Bold")
            elif surface=="upper" and kind=="switch":
                d.text(x,y,text,22,limit=w)
    elif kind=="toggle":
        if not static:
            toggle(d,x,y,w,h,w>h,{"low":-1,"high":1}.get(state,0))
        d.text(x-7,t-12,text,23,limit=128)
    elif kind=="wheel":
        if not static:
            wheel(d,(l+7,t+5,r-7,b-6))
        d.text(x,b+17,text,22,limit=113)
    elif kind=="jack":
        inert=id in ("phones","glide_jack","decay_jack")
        if not static or inert:
            jack(d,x,y,min(w,h)/2-(0 if inert else 8),dim=inert,hexnut=id!="phones")
        if id not in ("glide_jack","decay_jack") and surface not in ("macro",):
            d.text(x,t-11,text,19,limit=125)
    elif kind=="lamp":
        if id=="quality_indicator":
            if not static:
                quality(d,x,y,state)
        elif not static:
            if id.startswith("velocity_lamp"):
                d.add(rect(box,"url(#dome)" if state=="lit" else "#564836",radius=3))
            else:
                d.add(circle(x,y,min(w,h)*.42,"url(#metal)"),
                      circle(x,y,min(w,h)*.31,"url(#dome)" if state=="lit" else "#492e22"))
                if text:
                    d.text(x-16 if id=="overload" else x,b+15,text,19,limit=116)
    elif kind=="display":
        if not static:
            glass(d,box)
            if id.endswith((".scope","voice_field",".response")):
                d.add(line(l+9,y,r-9,y,"#927b51",1,opacity=.5))
                if id=="global.voice_field":
                    for i in range(1,12):
                        xx=l+i*w/12
                        d.add(line(xx,t+9,xx,b-9,"#665e45",1,opacity=.52))
                if value:
                    pts = [(l+14+i*(w-28)/119,y+sin(i/119*4*pi)*(h*.31)) for i in range(120)]
                    d.add(path(pts,stroke=AMBER,stroke_width=2.4))
            elif value is not None:
                if id.endswith(".readout") or id.startswith("global.") and id!="global.voice_field":
                    segment_ink(d,box,value,segments)
                else:
                    dot_ink(d,box,value,kit)
    elif kind in ("white_key","black_key") and not static:
        key(d,box,kind=="black_key",state=="pressed")
    elif kind=="grip":
        for i in range(3):
            d.add(line(r-10-9*i,b-5,r-5,b-10-9*i,"#4c5343",2))
            d.add(line(r-10-9*i,b-7,r-7,b-10-9*i,"#e0c69c",1))
    elif kind in ("row","field"):
        glass(d,box) if kind=="field" else plate(d,box)
        if kind=="field":
            dot_ink(d,box,value or text,kit,max_pitch=4)
        else:
            d.text(x,y,text,28,limit=w-20)
    d.add("</g>")


class Panels:
    def __init__(self, kit):
        self.kit = kit
        self.segments = (PANEL / "src/strip/worn.rs").read_text()
        self.groups = defaultdict(list)
        self.items = {}
        for item in tomllib.loads(MANIFEST.read_text())["controls"]:
            self.groups[item["surface"]].append(item)
            self.items[item["id"]] = item
        self.dim, _, self.rails = source_geometry()

    def draw(self,d,item,**kwargs):
        part(d,item,self.kit,self.segments,**kwargs)

    def surface(self,d,surface,*,static=False,enabled=True,example=False,quality_state="HI"):
        if surface=="keys":
            order = ["white_key","black_key","button","display"]
            items = sorted(self.groups[surface],key=lambda c: order.index(c["kind"]))
        else:
            items = self.groups[surface]
        for c in items:
            name=c["id"]
            if surface=="upper" and not enabled and (name.endswith("_timed") or name.endswith("_shape_mod")):
                continue
            if surface=="global" and name=="global.voice_field":
                plate(d,(1000,1488,2330,1714))
            value=None
            state=""
            if surface=="macro" and name.endswith(".name"):
                value=name.split(".")[0].upper().replace("MACRO","MACRO ")
            if c["kind"]=="display" and example:
                value = {
                    "keyboard_range":"F2 - C6", "exp.input":"CHANNEL", "exp.last":"NONE",
                    "exp.modulates":"NONE", "global.voices":"8", "global.auto":"ON",
                    "global.drive":"7.5", "global.level":"28", "global.detune":"3.5",
                    "global.width":"50", "global.inner":"25", "global.entropy":"16",
                    "arp_rate.readout":"8", "arp_octaves.readout":"2", "arp_swing.readout":"0",
                    "arp_gate.readout":"50",
                }.get(name,"70" if name.endswith(".readout") else None)
                if name.endswith((".scope",".response")):
                    value="trace"
                if name.startswith("fx.slot") and name.endswith(".name"):
                    value="EMPTY"
            if enabled and surface=="upper" and name=="osc3_waveform":
                state="continuous"
            if example and name=="key.8":
                state="pressed"
            if example and name=="quality_indicator":
                state=quality_state
            if example and name=="quality":
                state={"LO":"low","ULTRA":"high"}.get(quality_state,"")
            if example and name=="power_lamp":
                state="lit"
            if example and name.startswith("velocity_lamp") and int(name.split(".")[-1]) <= 4:
                state="lit"
            if surface == "fx_pins" and name.endswith(".menu"):
                c = c | {"label":"..."}
            self.draw(d,c,state=state,value=value,static=static)

    def rail(self,d,edition,page,static):
        rail = self.rails[edition]
        for c in self.groups["rail"]:
            name=c["id"]
            if name=="rail.name":
                left=262
                right=1844 if edition=="standalone" else 1944
                item=c | {"pos":[(left+right)/2,980],"hit":[left,955,right,1005]}
                self.draw(d,item,value="ALPINE SURVEY",static=static)
            elif name in rail:
                x,w=rail[name]
                label={"rail.prev":"", "rail.next":"", "rail.star":"", "rail.settings":"",
                       "rail.panel":"PANEL"}.get(name,c["label"])
                c=c | {"pos":[x,980],"hit":[x-w/2,949,x+w/2,1011],"label":label}
                self.draw(d,c,state="selected" if not static and name=="rail."+page else "",static=static)
                if name in ("rail.prev", "rail.next"):
                    direction = -1 if name == "rail.prev" else 1
                    d.add(path([(x-10*direction,969),(x+10*direction,980),
                                (x-10*direction,991)], "#f4e5c6"))
                elif name == "rail.star":
                    points = [(x+(13 if i%2==0 else 5)*sin(i*pi/5),
                               980-(13 if i%2==0 else 5)*cos(i*pi/5)) for i in range(10)]
                    d.add(path(points+[points[0]], "none", stroke="#f4e5c6", stroke_width=2.4))
                elif name == "rail.settings":
                    d.add(circle(x,980,10,"none",stroke="#f4e5c6",stroke_width=2.8))
                    for index in range(8):
                        a=index*pi/4
                        d.add(line(x+9*cos(a),980+9*sin(a),x+14*cos(a),980+14*sin(a),"#f4e5c6",3))

    def face(self,page="global",*,edition="plugin",static=False,collapsed=False,
             macros=False,enabled=False,example=True,overlay=None,quality_state="HI",
             standalone_without_fx=False):
        standalone = edition=="standalone" or standalone_without_fx
        d=Drawing(BAY if collapsed else HEIGHT)
        cabinet(d,not collapsed,standalone)
        self.surface(d,"upper",static=static,enabled=enabled,example=example,quality_state=quality_state)
        if standalone:
            for c in self.groups["standalone"]:
                self.draw(d,c,value="120 BPM" if c["kind"]=="display" else None,static=static)
        self.rail(d,edition,page,static)
        if collapsed:
            c=self.items["resize_grip"] | {"pos":[3086,BAY-22],"hit":[3064,BAY-44,3108,BAY]}
            self.draw(d,c,static=static)
            return d
        if page=="presets":
            plate(d,(18,BAY,3090,1766))
            self.surface(d,"presets",example=True)
            self.preset_rows(d)
        else:
            if macros:
                plate(d,(18,BAY+2,363,1768))
                self.surface(d,"macro",example=example)
            else:
                self.surface(d,"wheels",static=static,example=example)
            # ARP and FX cover the top of the right-hand bay, leaving the lower GLOBAL row visible.
            if page in ("arp","fx","fx_pins","fx_browser"):
                bottom = {"arp":1306, "fx":1211, "fx_pins":1411, "fx_browser":1455}[page]
                self.lower(d,"global",static,example,after=bottom)
                plate(d,(371,BAY+3,3078,bottom))
                self.surface(d,"arp" if page=="arp" else "fx",example=True)
                if page=="fx_pins":
                    self.surface(d,"fx_pins",example=True)
                if page=="fx_browser":
                    self.fx_rows(d)
            else:
                self.lower(d,page,static,example)
        self.draw(d,self.items["resize_grip"],static=static)
        if overlay:
            overlay(d)
        return d

    def lower(self,d,page,static,example,after=BAY):
        if page=="global":
            for x,r in [(373,973),(979,2367),(2373,3079)]:
                plate(d,(x,after+3,r,1763))
            if after < 1095:
                for x,text in [(673,"VOICES"),(1673,"STEREO"),(2740,"OUTPUT")]:
                    d.text(x,1085,text,29,weight="Bold")
        elif page=="lfo":
            for i in range(4):
                x=370+i*677.5
                plate(d,(x+3,BAY+2,x+674,1763))
        else:
            plate(d,(373,BAY+2,3081,1763))
        if after > BAY:
            for c in self.groups["global"]:
                if c["hit"][1]>=after:
                    self.draw(d,c,value="0" if c["kind"]=="display" else None,static=static)
        else:
            self.surface(d,page,static=static,example=example)

    def preset_rows(self,d):
        # The row count and lanes are templates; names here are sample data.
        d.text(1400,1067,"PRESET LIBRARY",28,weight="Bold")
        left_top=(67,1145,2315,1738)
        right_top=(2337,1290,3062,1655)
        glass(d,left_top)
        glass(d,right_top)
        for i,value in enumerate(["ALPINE SURVEY","BIRCH RIDGE","CONTOUR BASS","SUMMIT LEAD",
                                  "VALLEY STRINGS","VEYRON PAD","WIND CHANNEL"]):
            y=1171+i*41
            if i==0:
                d.add(rect((76,y-18,2306,y+17),"#4e442c",radius=4))
            dot_ink(d,(88,y-15,128,y+15),"*" if i==0 else " ",self.kit)
            dot_ink(d,(150,y-15,745,y+15),value,self.kit,max_pitch=3.65)
            if i==0:
                dot_ink(d,(1570,y-15,2286,y+15),"BASS · MONO",self.kit,max_pitch=3.65)
        for n,label in enumerate(("BASS","LEAD","PAD","KEYS")):
            dot_ink(d,(2362,1304+n*54,2734,1346+n*54),label,self.kit,max_pitch=4)
        dot_ink(d,(2370,1606,3027,1640),"PRESET TAGS",self.kit,max_pitch=4)

    def fx_rows(self,d):
        plate(d,(403,1170,1980,1618))
        d.text(1190,1200,"EFFECTS",32,weight="Bold")
        glass(d,(441,1230,1942,1293))
        dot_ink(d,(456,1230,1928,1293),"SEARCH EFFECTS",self.kit)
        for i,label in enumerate(("NAME","MAKER","TYPE","RECENT")):
            box=(443+369*i,1310,795+369*i,1355)
            cap(d,box,active=i==0)
            d.text((box[0]+box[2])/2,1331,label,25,fill="#f3e8ce")
        for i,label in enumerate(("COMPRESSION","DELAY","FILTER","REVERB")):
            box=(446,1368+i*54,1938,1418+i*54)
            glass(d,box)
            dot_ink(d,(462,box[1],1017,box[3]),label,self.kit,max_pitch=4)


def audio_midi(panels,d,focus,list_state=None,issue=None):
    d.captions.clear()
    a = dialog_geometry()
    for item in panels.groups["standalone_settings"]:
        if ".menu_" not in item["id"]:
            d.parts[item["id"]] = [*item["pos"],item["hit"]]
    x,y,w,h=(a[k] for k in ("X","Y","WIDTH","HEIGHT"))
    d.add(rect((0,0,WIDTH,HEIGHT),"#101915",opacity=.66))
    plate(d,(x,y,x+w,y+h))
    d.text(x+55,y+65,"Audio & MIDI",55,align="left",weight="Bold")
    d.text(x+55,y+143,"ALSA  ·  Click a value to choose. Tab selects a setting. Enter opens its list.",
           31,align="left",limit=w-110)
    values = ("System default (Interface 1)","Stereo 1 / 2","Disabled","Input is disabled",
              "Device default","256 frames","Automatic (first available)","All","120 BPM")
    for i,((id,label),value) in enumerate(zip(a["rows"],values)):
        row=panels.items[f"standalone_settings.{id}"]
        l,t,r,b=row["hit"]
        colour="#d3b67d" if focus==i else "#ede3cc"
        d.add(rect((l+35,t,r-35,b-12),colour,radius=7,stroke="#a5906a",stroke_width=1.3))
        d.text(l+65,t+39,label,31,align="left",limit=480)
        d.text(a["VALUE_X"],t+39,value,32,align="left",limit=1530)
        d.add(path([(r-112,t+31),(r-88,t+31),(r-100,t+47)],RIVER))
    sy=a["status_y"]
    d.text(x+55,sy,"RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms",
           34,align="left",limit=w-110,fill=RIVER)
    if issue:
        d.text(x+55,sy+67,issue,31,align="left",limit=w-110,fill="#893d25")
    d.text(x+55,sy+135,"External input is adapted to the output clock. Changing settings briefly interrupts sound.",
           27,align="left",limit=w-110)
    for i,name in enumerate(("refresh","cancel","apply_done")):
        item=panels.items["standalone_settings."+name]
        cap(d,item["hit"],active=focus==i+len(values))
        label="APPLY" if issue and name=="apply_done" else item["label"]
        d.text(*item["pos"],label,34,fill="#fff1d8",weight="Bold")
        if focus==i+len(values):
            d.add(rect(item["hit"],"none",radius=5,stroke=RIVER,stroke_width=4))
    if list_state:
        row,first,highlight,total=list_state
        visible=min(int(a["MENU_LIMIT"]),total-first)
        l,t,r,b=menu(a,row,visible)
        foot=b-a["MENU_FOOT_H"]
        # Obscured lines are not visible and don't participate in the optical gap audit.
        d.captions=[cap for cap in d.captions
                    if not (cap[1][0] >= l and cap[1][2] <= r and cap[1][1] >= t and cap[1][3] <= b)]
        plate(d,(l,t,r,b))
        for i in range(visible):
            yy=t+i*a["MENU_ROW_H"]
            if i+first==highlight:
                d.add(rect((l+4,yy+2,r-4,yy+a["MENU_ROW_H"]-2),"#c8ac72",radius=4))
            label="System default" if first+i==0 else f"Interface {first+i:02d}"
            d.text(l+85,yy+32,label,32,align="left",limit=r-l-120)
        d.add(line(l,foot,r,foot,"#746647",2),line((l+r)/2,foot,(l+r)/2,b,"#746647",2))
        split = (l+r)/2
        for control, bounds in (
            ("choice", (l,t,r,t+a["MENU_ROW_H"])),
            ("previous", (l,foot,split,b)), ("next", (split,foot,r,b)),
        ):
            x0,y0,x1,y1 = bounds
            d.parts[f"standalone_settings.menu_{control}"]=[(x0+x1)/2,(y0+y1)/2,bounds]
        for text,px in [("Previous page",(3*l+r)/4),("Next page",(l+3*r)/4)]:
            d.text(px,foot+36,text,30,fill=RIVER)


def ultra_notice(d,split):
    d.captions.clear()
    source=(PLUGIN/"editor.rs").read_text().split("fn ultra_note_lines(")[1].split("fn power_switched",1)[0]
    once,rest=source.split("if splits {",1)
    parallel,rest=rest.split("} else {",1)
    serial,tail=rest.split("lines.extend([",1)[1].split("lines.extend([",1)
    strings=re.findall(r'"([^"\n]+)"\s*,\s*Tone::',once+(parallel if split else serial)+tail)
    l,r,t=1238,2940,170
    b=t+106+len(strings)*47
    d.captions=[cap for cap in d.captions if not (
        cap[1][0]>=l and cap[1][2]<=r and cap[1][1]>=t and cap[1][3]<=b)]
    plate(d,(l,t,r,b))
    for i,text in enumerate(strings):
        d.text(l+38,t+55+i*47,text,31 if i else 36,align="left",limit=r-l-76,
               fill=RIVER if i in (0,len(strings)-1) else INK)
    d.parts["notices.ultra_first_use_dismiss"]=[WIDTH/2,d.height/2,[0,0,WIDTH,d.height]]


OVERLAYS = {
    "settings": "Settings menu", "settings_submenu": "Settings and MIDI submenus",
    "parameter_menu": "Oscillator, glide and pitch bend menus", "lfo_menu": "LFO context menus",
    "modulation_overlay": "Modulation and value entry", "preset_list": "Preset list templates",
    "preset_edit": "Preset edit, save and delete", "midi_list": "MIDI assignment list",
    "fx_browser": "Effects browser and parameter templates", "notices": "Informational notices",
}


def template_sheet(panels):
    d=Drawing(1600)
    d.add(rect((0,0,WIDTH,d.height),"url(#birch)"))
    d.text(73,68,"CA-72  /  CONDITIONAL SURFACE TEMPLATES",45,align="left",weight="Bold")
    for i,(surface,title) in enumerate(OVERLAYS.items()):
        column,row=i%2,i//2
        l,t=60+column*1515,130+row*290
        r=l+1458
        plate(d,(l,t,r,t+264))
        d.text(l+26,t+36,title,34,align="left",weight="Bold")
        items=[c for c in panels.groups[surface] if c["kind"]!="dismiss"]
        rows=(len(items)+5)//6
        for j,c in enumerate(items):
            x=l+22+(j%6)*237
            y=t+68+(j//6)*min(49,185/rows)
            box=(x,y,x+225,y+38)
            item=c|{"pos":[x+112.5,y+19],"hit":box}
            if item["kind"] not in ("button","field","row","display"):
                item=item|{"kind":"row"}
            panels.draw(d,item,value=c["label"] if item["kind"]=="display" else None)
    return d


def studies(panels):
    d=Drawing(1250)
    d.add(rect((0,0,WIDTH,d.height),"url(#birch)"))
    relief(d,0,1250,(1350,800),(1400,550),25)
    d.text(75,66,"CA-72  /  ALPINE CARTOGRAPHY  /  PART AND TRAVEL STUDIES",42,align="left",weight="Bold")
    for j,(name,first,second) in enumerate([
        ("Vernier dial","minimum","maximum"),("Selector","first detent","last detent"),
        ("Rocker","released","pressed"),("Rail key","released","pressed"),
        ("White key","released","depressed"),("Black key","released","depressed"),
        ("Priority lever","low","high"),("Modulation wheel","detent","travel"),
        ("Jack","active","passive"),("Indicator","off","bright"),
        ("Preset matrix","blank","Alpine Survey"),("Readout glass","blank","-3.2"),
        ("QUALITY","LO","HI"),("QUALITY","ULTRA","shutter closed"),
        ("Hardware","screw","resize grip"),
    ]):
        x=65+j%5*600
        y=115+j//5*370
        plate(d,(x,y,x+570,y+335))
        d.text(x+285,y+43,name,37,weight="Bold")
        for i,state in enumerate((first,second)):
            cx,cy=x+148+i*272,y+175
            b=(cx-76,cy-29,cx+76,cy+29)
            if j in (0,1):
                angle = (120,420)[i] if j==0 else (selector_art()[1][i*5]-90)
                dial(d,cx,cy,61 if j==0 else 57,angle,j==1)
            elif j in (2,3):
                cap(d,b,depressed=i==1,active=i==1)
            elif j in (4,5):
                key(d,(cx-45,cy-87,cx+45,cy+86),j==5,i==1)
            elif j==6:
                toggle(d,cx,cy,110,86,True,(-1,1)[i])
            elif j==7:
                wheel(d,(cx-54,cy-85,cx+54,cy+86))
                if i:
                    d.add(line(cx-37,cy+32,cx+37,cy+32,"#edd099",4))
            elif j==8:
                jack(d,cx,cy,31,dim=i==1)
            elif j==9:
                d.add(circle(cx,cy,34,"url(#metal)"),
                      circle(cx,cy,26,"url(#dome)" if i else "#492e22"))
            elif j in (10,11):
                glass(d,(cx-113,cy-43,cx+113,cy+43))
                if i and j==10:
                    dot_ink(d,(cx-113,cy-43,cx+113,cy+43),state,panels.kit,max_pitch=3)
                if i and j==11:
                    segment_ink(d,(cx-113,cy-43,cx+113,cy+43),state,panels.segments)
            elif j in (12,13):
                quality(d,cx,cy,state)
                if state=="shutter closed":
                    for n in range(6):
                        a=n*pi/3
                        d.add(line(cx,cy,cx+51*cos(a),cy+51*sin(a),"#6c6550",2))
            elif i==0:
                screw(d,cx,cy,30)
            else:
                for n in range(3):
                    d.add(line(cx-60+18*n,cy+32,cx+13,cy-40+18*n,"#635c45",4))
            d.text(cx,y+287,state.upper(),28,limit=248)
    return d


def optical_gaps(d):
    gaps = []
    for (a,(l,t,r,b),cap_a),(c,(ll,tt,rr,bb),cap_c) in itertools.combinations(d.captions,2):
        gap=hypot(max(0,l-rr,ll-r),max(0,t-bb,tt-b))
        minimum=max(cap_a,cap_c)/2
        if gap < minimum:
            gaps.append((round(gap,2),round(minimum,2),a,c))
    return sorted(gaps)


def write(d, name, out, widths):
    svg = out / f"{name}-3840.svg"
    svg.write_text(d.svg(3840))
    for width in widths:
        file = out / f"{name}-{width}.png"
        height = round(d.height * width / WIDTH)
        subprocess.run(["rsvg-convert","--width",str(width),"--height",str(height),
                        "--output",str(file),str(svg)],check=True)
        with Image.open(file) as image:
            assert image.size==(width,height), (file,image.size)
    gaps=optical_gaps(d)
    print(f"{name}: {len(d.parts)} placed elements, {len(d.captions)} serif captions, "
          f"{len(gaps)} pairs below half a cap height.")
    for gap in gaps[:25]:
        print("  gap", gap)
    return {"parts":d.parts,"caption_count":len(d.captions),"short_gaps":gaps}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--plugin-kit-source",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--hero-only",action="store_true")
    args=parser.parse_args()
    assert not args.out.resolve().is_relative_to(ROOT), "Use an evidence directory outside Git"
    args.out.mkdir(parents=True,exist_ok=True)
    panels=Panels(args.plugin_kit_source.read_text())
    views = {"hero":panels.face()}
    if not args.hero_only:
        for page in ("keys","lfo","exp","arp","presets"):
            views[page]=panels.face(page)
        views["macro"]=panels.face(macros=True)
        for page in ("global","keys","lfo","exp","arp","fx","fx_pins","fx_browser"):
            views["standalone-"+page.replace("_","-")]=panels.face(page,edition="standalone")
        views["standalone-no-fx"]=panels.face(standalone_without_fx=True)
        views["standalone-macro"]=panels.face(edition="standalone",macros=True)
        views["standalone-presets"]=panels.face("presets",edition="standalone")
        for edition in ("plugin","standalone"):
            views[f"{edition}-collapsed"]=panels.face(edition=edition,collapsed=True)
        views["conditional-oscillators"]=panels.face(enabled=True)
        views["standalone-conditional-oscillators"]=panels.face(edition="standalone",enabled=True)
        views["quality-lo"]=panels.face(quality_state="LO")
        views["quality-ultra-read"]=panels.face(quality_state="ULTRA")
        views["static-global-plate"]=panels.face(static=True,example=False)
        for name,focus,state,issue in [
            ("refresh-focus",9,None,None),
            ("devices-first",0,(0,0,0,27),None),
            ("devices-paged",0,(0,1,10,27),None),
            ("devices-end",0,(0,17,26,27),None),
            ("apply-issue",11,None,"Audio device is unavailable"),
        ]:
            views["audio-midi-"+name]=panels.face(edition="standalone",
                overlay=lambda d: audio_midi(panels,d,focus,state,issue))
        for edition,collapsed in itertools.product(("plugin","standalone"),(True,False)):
            for split in (False,True):
                name=f"ultra-{edition}-{'collapsed' if collapsed else 'expanded'}-{'split' if split else 'whole'}"
                d=panels.face(edition=edition,collapsed=collapsed,quality_state="ULTRA")
                ultra_notice(d,split)
                views[name]=d
        views["overlay-templates"]=template_sheet(panels)
        views["part-studies"]=studies(panels)
    report = {}
    for name,d in views.items():
        report[name]=write(d,name,args.out,(3840,1380,860))
    (args.out/"drawing-audit.json").write_text(json.dumps(report,indent=2)+"\n")

    if not args.hero_only:
        for name, (view, x, y, r, b) in {
            "oscillator":("hero",520,180,1120,630), "filter":("hero",1812,180,2573,620),
            "passive-left":("hero",22,1154,371,1472), "wheel-and-keys":("keys",27,1445,815,1765),
            "readouts":("hero",2410,1232,3060,1680),
            "device-paging":("audio-midi-devices-paged",888,1297,2728,1510),
        }.items():
            with Image.open(args.out/f"{view}-3840.png") as image:
                image.crop(tuple(round(v*3840/WIDTH) for v in (x,y,r,b))).save(args.out/f"crop-{name}.png")


if __name__=="__main__":
    main()
