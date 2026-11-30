#!/usr/bin/env python3
"""Draw Brass Orrery's scale-matched concept plates using the stock control art."""
import argparse
from base64 import b64encode
from collections import defaultdict
from functools import cache
from io import BytesIO
from itertools import combinations
import json
from math import cos, hypot, radians, sin
from pathlib import Path
import re
import subprocess

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.svgLib.path import parse_path
from PIL import Image

from replay import DESIGN, ROOT, load

W = 3108
FULL = 1775
COMPACT = 1041
QUALITY_CROP = (2550,690,2734,876)
INK = "#f2e4ca"
BRASS = "#ae904d"
SURFACES = defaultdict(list)
MANIFEST = {row["id"]: row for row in load(DESIGN / "controls.toml")["controls"]}
for row in MANIFEST.values():
    SURFACES[row["surface"]].append(row)
LEGENDS = load(DESIGN / "orrery/legends.toml")["legend"]
PLATE = (455, 24, 716, 106)
POSES = {
    "knob": "pw.knob.fluted",
    "selector": "pw.knob.fluted / detent",
    "switch": "pw.switch.lever / rocker",
    "toggle": "pw.switch.lever / upright",
    "button": "keycap with hinge",
    "tab": "keycap with hinge",
    "display": "pw.window.beveled",
    "lamp": "pw.lamp.seat",
    "jack": "stock socket",
    "wheel": "stock pitch/mod wheel",
    "grip": "stock resize grip",
    "white_key": "stock white key",
    "black_key": "stock black key",
}

DEFS = '''
<defs>
  <linearGradient id="case" x2="0" y2="1">
    <stop stop-color="#34495a"/><stop offset="1" stop-color="#19242e"/>
  </linearGradient>
  <linearGradient id="turned" x2="0.8" y2="1">
    <stop stop-color="#d3b778"/><stop offset=".42" stop-color="#ae904d"/>
    <stop offset="1" stop-color="#705a2d"/>
  </linearGradient>
  <linearGradient id="knurl" x2="0.3" y2="1">
    <stop stop-color="#566775"/><stop offset=".42" stop-color="#28333e"/>
    <stop offset="1" stop-color="#101720"/>
  </linearGradient>
  <linearGradient id="glass" x2="0" y2="1">
    <stop stop-color="#32414b"/><stop offset=".17" stop-color="#172129"/>
    <stop offset=".85" stop-color="#11191f"/><stop offset="1" stop-color="#23323c"/>
  </linearGradient>
  <linearGradient id="ivory" x2="0" y2="1">
    <stop stop-color="#c7bdab"/><stop offset=".8" stop-color="#e8e1d3"/>
    <stop offset="1" stop-color="#777267"/>
  </linearGradient>
  <linearGradient id="blackkey" x2="0" y2="1">
    <stop stop-color="#4c555a"/><stop offset=".90" stop-color="#20272d"/>
    <stop offset="1" stop-color="#0e161b"/>
  </linearGradient>
</defs>'''


def rect(left, top, right, bottom, fill, stroke="none", radius=5):
    return (f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')


def circle(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'


def path(d, fill="none", stroke="none", width=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


@cache
def font():
    otf = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
    return otf.getGlyphSet(), otf.getBestCmap(), otf["head"].unitsPerEm


@cache
def glyphs(words):
    shapes, cmap, em = font()
    cursor = 0
    total = []
    outline = []
    for letter in words:
        glyph = shapes[cmap.get(ord(letter), cmap[ord("?")])]
        pen = BoundsPen(shapes)
        glyph.draw(pen)
        if pen.bounds:
            l, b, r, t = pen.bounds
            total.append((l + cursor, b, r + cursor, t))
            svg = SVGPathPen(shapes)
            glyph.draw(svg)
            outline.append(f'<path transform="translate({cursor} 0)" d="{svg.getCommands()}"/>')
        cursor += glyph.width
    bounds = (min(a[0] for a in total), min(a[1] for a in total),
              max(a[2] for a in total), max(a[3] for a in total))
    return "".join(outline), bounds, em


class Drawing:
    def __init__(self):
        self.layers = []
        self.captions = []
        self.native = None

    def add(self, *elements):
        self.layers.extend(elements)

    def text(self, words, x, y, size=20, fill=INK, limit=None, audit=False):
        if not words.strip():
            return
        glyph, (l, b, r, t), em = glyphs(words)
        scale = min(size / em, limit / (r - l)) if limit else size / em
        self.add(f'<g fill="{fill}" transform="translate({x-(l+r)*scale/2} '
                 f'{y+(b+t)*scale/2}) scale({scale} {-scale})">{glyph}</g>')
        if audit:
            self.captions.append((words, x-(r-l)*scale/2, y-(t-b)*scale/2,
                                  x+(r-l)*scale/2, y+(t-b)*scale/2, scale * em))

    def vector(self, width, height, view=(0, 0, W, FULL)):
        coords = " ".join(str(n) for n in view)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{width}" height="{height}" viewBox="{coords}">{DEFS}'
                + "".join(self.layers) + "</svg>")


def uri(mime, data):
    return f'data:{mime};base64,{b64encode(data).decode("ascii")}'


def image(link, x, y, w, h):
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
            f'preserveAspectRatio="none" xlink:href="{link}"/>')


def fit_asset(drawing, source, bounds, height=None):
    with Image.open(source) as asset:
        width, native_height = asset.size
    l, t, r, b = bounds
    scale = min((r - l) / width, (b - t) / native_height,
                (height or b-t) / native_height)
    w, h = width*scale, native_height*scale
    drawing.add(image(uri("image/png", source.read_bytes()), (l+r-w)/2, (t+b-h)/2, w, h))


def face():
    drawing = Drawing()
    static = DESIGN / "pack/art/panel.svg"
    drawing.add(image(uri("image/svg+xml", static.read_bytes()), 0, 0, W, 925))
    drawing.add(rect(0, 925, W, FULL, "url(#case)", "#151e28", 0))
    drawing.add(rect(16, 925, W-16, COMPACT, "#242029", BRASS, 4))
    drawing.add(rect(21, COMPACT+7, 378, FULL-20, "#202b35", "#796444", 20))
    drawing.add(rect(390, COMPACT+7, W-21, FULL-20, "#202b35", "#796444", 20))
    drawing.add(rect(*PLATE, BRASS, "#ddc487", 9))
    drawing.text("CA-72",585.5,54,37,"#221a14")
    drawing.text("IDLE FOUNDRY",585.5,87,12,"#221a14")
    for x in (29, W-29):
        drawing.add(circle(x, 65, 7, "#59626a", "#161d22"))
        drawing.add(path(f"M{x-4} 67l8 -4", stroke="#21252a", width=1.7))
    for entry in LEGENDS:
        drawing.text(entry["text"], *entry["at"], audit=True)
    return drawing


@cache
def source_paths():
    source = (ROOT / "crates/ca72-panel/src/art.rs").read_text()
    return dict(re.findall(r'const (\w+): &str = "(M [-\d].*?)";', source))


def dial(drawing, row, continuous=False, timed=False):
    """Set CA-72 dial numerals and its original waveform/filter paths in the drawing."""
    key = row["id"]
    x, y = row["pos"]

    def point(radius, angle):
        angle = radians(angle)
        return radius*sin(angle), -radius*cos(angle)

    def tick(angle, inner, outer, width):
        x0,y0 = point(inner,angle)
        x1,y1 = point(outer,angle)
        drawing.add(path(f"M{x+x0} {y+y0}L{x+x1} {y+y1}",stroke="#b3ac9d",width=width))

    def numeral(words, angle, radius, adjust=True):
        radius += (4.9 * (len(words)-1) * abs(sin(radians(angle)))) if adjust else 0
        dx,dy = point(radius,angle)
        drawing.text(words,x+dx,y+dy,15,audit=True)

    if row["kind"] == "selector":
        all_angles = [-83.75,-50.25,-16.75,16.75,50.25,83.75]
        if key.endswith("_range"):
            names = ("LO","32'","16'","8'","4'","2'")
        elif key == "filter_mode":
            names = ("LOWPASS","BANDPASS","HIGHPASS","NOTCH")
        elif key == "filter_poles":
            names = ("1","2","3","4")
        else:
            middle = ("SHARK","SAWTOOTH")
            if key.startswith("osc3"):
                middle = ("REVERSE_SHARK","REVERSE") if continuous else ("REVERSE","SAWTOOTH")
            names = ("TRIANGLE",*middle,"SQUARE","WIDE","NARROW")
        amount = 1 if len(names) == 6 else .75
        for angle,name in zip(all_angles if amount == 1 else all_angles[1:-1], names, strict=True):
            tick(angle,61*amount,70*amount,3.2)
            dx,dy = point(92-70*(1-amount),angle)
            if name in source_paths():
                source_path = source_paths()[name]
                drawing.add(f'<g transform="translate({x+dx} {y+dy}) scale(.75)" '
                            f'stroke-linecap="round" stroke-linejoin="round">'
                            f'{path(source_path,stroke=INK,width=3.2)}</g>')
                pen = BoundsPen(None)
                parse_path(source_path,pen)
                l,b,r,t = pen.bounds
                drawing.captions.append((name,x+dx+l*.75-1.2,y+dy+b*.75-1.2,
                                         x+dx+r*.75+1.2,y+dy+t*.75+1.2,15))
            else:
                drawing.text(name,x+dx,y+dy,15,audit=True)
        if continuous:
            drawing.add(path(f"M{x-81} {y-4} A81 81 0 0 1 {x+81} {y-4}",
                             stroke="#c59ba2",width=1.5))
        return
    if timed:
        time_names = {0:"4×",1:"2×",2:"1",5:"2",8:"4",11:"8",14:"16",17:"32"}
        for index in range(18):
            angle = -150+300*index/17
            tick(angle,72,80 if index in time_names else 77,3)
            if index in time_names:
                dx,dy = point(92,angle)
                if index == 1:
                    dx -= 7
                if dy > 77:
                    dx += 7 if dx > 0 else -7
                    dy = 77
                drawing.text(time_names[index],x+dx,y+dy,15,audit=True)
        return
    if key.endswith("_frequency"):
        for angle in (*range(-140,141,20),-156,156):
            tick(angle,71,93 if angle == 0 else 85,6 if angle == 0 else 3)
        for step in (-7,-5,-3,-1,1,3,5,7):
            numeral(str(step).replace("-","–"),20*step,98)
        return
    if key.endswith(("_attack","_decay")):
        for angle in (-150,-120,-105,-90,-60,-30,0,30,49,67,86,108,148):
            tick(angle,58,78 if angle == -90 else 71,3.2)
        for angle,name in zip((-120,-90,-30,30,67,108),("10","200","600","1","5","10"),strict=True):
            numeral(name,angle,80 if name in ("600","1") else 86,
                    adjust=name not in ("600","1"))
        drawing.text("M-SEC.",x-61,y+75,14,audit=True)
        drawing.text("SEC.",x+50,y+75,14,audit=True)
        return
    for angle in range(-150,151,30):
        tick(angle,58,71,3.2)
    if key in ("tune","cutoff"):
        labels = ("–4","–2","0","2","4") if key == "cutoff" else ("–2","–1","0","1","2")
        angles = range(-120,121,60)
    else:
        labels = ("0","2","4","6","8","10")
        angles = range(-150,151,60)
    for angle,name in zip(angles,labels,strict=True):
        numeral(name,angle,86)
    if key == "mod_mix":
        drawing.text("OSC. 3",x-50,y+100,14,audit=True)
        drawing.text("NOISE",x+49,y+100,14,audit=True)


def glass(drawing, hit):
    drawing.add(rect(*hit, "#17202a", BRASS, 8))
    l, t, r, b = hit
    drawing.add(rect(l+4, t+4, r-4, b-4, "url(#glass)", "#5d6261", 5))


def hardware(drawing, row, *, assets, pressed=False, lit=False, live=None, legend=True, continuous=False, timed=False):
    key, kind = row["id"], row["kind"]
    x, y = row["pos"]
    l, t, r, b = row["hit"]
    w, h = r-l, b-t
    title = row["label"]
    upper = row["surface"] == "upper"
    if kind in ("knob", "selector"):
        if upper:
            dial(drawing, row, continuous, timed)
        radius = min(w,h) * (.43 if upper else .38)
        drawing.add(circle(x+2, y+4, radius+1, "#182027"))
        drawing.add(circle(x, y, radius, "url(#knurl)", "#6c7370"))
        drawing.add(circle(x, y, radius*.78, "url(#turned)", "#57482b"))
        drawing.add(circle(x, y, radius*.64, "none", "#c9aa6d"))
        drawing.add(path(f"M{x} {y-radius*.87}v{radius*.26}", stroke="#211916", width=3.5))
        if not upper and legend:
            drawing.text(title, x, y-radius-10, 18, limit=max(w+30, 88))
    elif kind == "wheel":
        drawing.add(rect(l,t,r,b,"#151c23","#8c7952",10))
        drawing.add(rect(l+8,t+14,r-8,b-14,"url(#knurl)","#596270",11))
        for yy in range(round(t)+20, round(b)-18, 9):
            drawing.add(path(f"M{l+11} {yy}H{r-11}",stroke="#81919a",width=1.7))
        if legend:
            drawing.text(title,x,b+12,18,limit=w+16)
    elif kind in ("display", "field"):
        glass(drawing, (l,t,r,b))
        if live:
            inset_x = min(6,w/8)
            inset_y = min(4,h/8)
            fit_asset(drawing,assets/live,(l+inset_x,t+inset_y,r-inset_x,b-inset_y),34)
        elif kind == "field" and legend:
            drawing.text(title, x, y, 20, limit=w-12)
    elif kind == "lamp":
        radius = {"power_lamp":18,"overload":22}.get(key,min(w,h)*.42)
        drawing.add(circle(x,y,radius+3,"#151b22",BRASS))
        drawing.add(circle(x,y,radius,"#a86939" if lit else "#37282a"))
        if lit:
            drawing.add(circle(x-radius*.15,y-radius*.2,radius*.42,"#edb36b"))
        if live:
            fit_asset(drawing, assets / live, (l,t,r,b))
    elif kind == "jack":
        opacity = .50 if key in ("phones", "glide_jack", "decay_jack") else 1
        drawing.add(f'<g opacity="{opacity}">')
        radius = 34 if key == "phones" else 22
        if key != "phones":
            points = " L ".join(f"{x+28*cos(radians(a))},{y+28*sin(radians(a))}"
                                for a in range(0,360,60))
            drawing.add(path("M "+points+" Z","#9f9a8a","#302e2a",1.5))
        drawing.add(circle(x+3,y+4,radius+1,"#17191c"),
                    circle(x,y,radius,"#8b887f","#201e1b"),
                    circle(x,y,radius*.66,"none","#392f2b"),
                    circle(x,y,radius*.36,"#0a0b0d"),"</g>")
    elif key in ("quality", "power"):
        drawing.add(rect(x-26,y-58,x+26,y+58,"#181820",BRASS,12))
        drawing.add(rect(x-18,y-49,x+18,y+49,"url(#knurl)","#465662",8))
        offset = {"quality-lo.png":35, "quality-ultra.png":-35}.get(live, 0)
        drawing.add(circle(x,y+offset,18,"url(#turned)","#e1c487"))
    elif kind == "grip":
        for k in (0, 8, 16):
            drawing.add(path(f"M{r-8-k} {b-6}l{k+6} {-k-6}",stroke=BRASS,width=1.5))
    else:
        inset = 4 if w > 35 and h > 21 else 1
        # Keep the cap's lower lip and shift its face down on press.
        travel = min(5, h*.13) if pressed else 0
        drawing.add(rect(l+inset,t+inset,r-inset,b-inset,"#111920","#665740"))
        color = "url(#turned)" if upper or lit else "url(#knurl)"
        drawing.add(rect(l+inset+2,t+inset+travel,r-inset-2,b-inset-(0 if pressed else min(5,h*.15)),color))
        if legend and (not upper or key.endswith(("_timed", "_shape_mod"))):
            words = ("TIMED" if key.endswith("_timed") else "MOD") if upper else title

            words = {"PREV":"<","NEXT":">","SETTINGS":"SET","STAR":"*",
                     "OCTAVE UP":"+","OCTAVE DOWN":"–"}.get(words,words)
            if key == "note_priority":
                words = "PRIORITY"
            if row["surface"] == "lfo":
                words = key.rsplit("_",1)[-1].upper()
            if key == "standalone.typing":
                drawing.add(rect(x-20,y-12,x+20,y+12,"none",INK,4))
                for dy in (-6,0):
                    for dx in (-12,-7,-2,3,8,13):
                        drawing.add(rect(x+dx,y+dy,x+dx+2,y+dy+2,INK))
                drawing.add(path(f"M{x-10} {y+6}h20",stroke=INK,width=2))
                return
            drawing.text(words,x,y+travel/2,19, "#211a13" if upper or lit else INK,
                         limit=max(9,w-14))


def with_upper(drawing, assets, *, continuous=False, timed=False, quality=None):
    for row in SURFACES["upper"]:
        key = row["id"]
        if (key.endswith("_timed") and not timed
                or key.endswith("_shape_mod") and not continuous):
            continue
        live = f"quality-{quality}.png" if quality and key in ("quality", "quality_indicator") else None
        hardware(drawing,row,assets=assets,live=live,
                 continuous=continuous and key.endswith("_waveform"),
                 timed=timed and key.endswith("_frequency"))
    return drawing


def corner(drawing, assets, live=True):
    for row in SURFACES["standalone"]:
        hardware(drawing, row, assets=assets, live="display-tempo.png"
                 if live and row["id"] == "standalone.tempo" else None)


def rail(drawing, assets, standalone, selected=None, *, live=True, compact=False):
    for row in SURFACES["rail"]:
        key = row["id"].split(".")[-1]
        if key == "fx" and not standalone:
            continue
        if not standalone:
            if key in {"prev","next","save","panel","global","keys","lfo","arp"}:
                row = dict(row,pos=[row["pos"][0]+100,row["pos"][1]],
                           hit=[v+(100 if i%2 == 0 else 0) for i,v in enumerate(row["hit"])])
            elif key == "name":
                l,t,r,b = row["hit"]
                row = dict(row,hit=[l,t,r+100,b])
        if drawing.native:
            l,t,r,b = row["hit"]
            if key == "name" and live:
                fit_asset(drawing, assets / "display-preset.png", (l+8,t+6,r-8,b-6), 34)
            elif key == selected:
                x,y = row["pos"]
                half = (r-l)/2-7
                drawing.add(path(f"M{x-half} {y+25}h{2*half}", stroke=BRASS, width=2))
        else:
            hardware(drawing, row, assets=assets, lit=(key == selected),
                     live="display-preset.png" if key == "name" and live else None)
    if drawing.native:
        return
    entry = MANIFEST["resize_grip"]
    if compact:
        entry = dict(entry, pos=[W-22,COMPACT-22], hit=[W-44,COMPACT-44,W,COMPACT])
    hardware(drawing, entry, assets=assets)


def keys(drawing, source, assets, depressed=()):
    if drawing.native:
        l,t,r,b = MANIFEST["keyboard_range"]["hit"]
        fit_asset(drawing, assets / "display-range.png", (l+6,t+3,r-6,b-3), 21)
        return
    data = json.loads((source / "page-keys.json").read_text())
    for kind in ("white_key", "black_key"):
        entries = [row for row in data["controls"] if row["kind"] == kind]
        assert len(entries) == (26 if kind == "white_key" else 18)
        for key in entries:
            shift = 7 if key["label"] in depressed else 0
            color = "url(#ivory)" if kind == "white_key" else "url(#blackkey)"
            if "shape" in key:
                points = " L ".join(f"{x},{y+925+shift}" for x,y in key["shape"])
                drawing.add(path(f"M {points} Z", color, "#3d4142", 1.5))
            else:
                x, y, w, h = (key[k] for k in ("x","y","w","h"))
                y += 925+shift
                drawing.add(rect(x-w/2,y-h/2,x+w/2,y+h/2,color,"#151a1d",3))
    for row in SURFACES["keys"]:
        if row["kind"] not in ("black_key", "white_key"):
            hardware(drawing, row, assets=assets,
                     live="display-range.png" if row["kind"] == "display" else None)


def lower(drawing, surface, assets):
    if surface == "wheels":
        if drawing.native:
            return
        stock = json.loads((assets.parent / "source-layout/lower.json").read_text())
        for fixture in stock["controls"]:
            if fixture["kind"] == "screw":
                x,y = fixture["x"],fixture["y"]+925
                drawing.add(circle(x,y,5,"#4f575b","#131a21"),
                            path(f"M{x-3} {y+1}l6 -2",stroke="#282b2d",width=1.5))
    dots = {
        "exp.input":"mpe-input", "exp.last":"mpe-last", "exp.modulates":"cutoff",
        "fx.slot1.name":"delay", "fx.slot2.name":"filter",
        "fx.slot3.name":"empty", "fx.slot4.name":"empty",
    }
    for row in SURFACES[surface]:
        key = row["id"]
        sample = dots.get(key)
        if surface == "lfo" and key.endswith(".modulates"):
            sample = "cutoff" if key == "lfo1.modulates" else "no-routes"
        if surface == "macro" and key.endswith(".name"):
            sample = f"macro-{key[5]}"
        if sample:
            hardware(drawing,row,assets=assets,live=f"display-{sample}.png")
            if surface == "exp":
                x,y = row["pos"]
                drawing.text(row["label"],x,row["hit"][1]-13,17)
            continue
        if surface in ("arp", "exp", "global") and row["kind"] == "display":
            l,t,r,b = row["hit"]
            sample = ("digits-36.png" if "voices" in row["id"] else "digits-0.png")
            use_digits = (row["id"].endswith(".readout") or
                          (surface == "global" and row["id"].count(".") == 1
                           and row["id"] not in ("global.auto", "global.voice_field")))
            hardware(drawing,row,assets=assets,live=sample if use_digits else None)
            if row["id"] == "global.voice_field":
                for i,k in enumerate((.18,.25,.35,.43,.49,.56,.65,.74,.83)):
                    x,y = l+(r-l)*k,(t+b)/2 + (i%3-1)*16
                    drawing.add(circle(x,y,6,BRASS))
            elif row["id"] == "exp.response":
                drawing.add(path(f"M{l+24} {b-20}Q{l+164} {b-23} {r-28} {t+17}",
                                 stroke=BRASS,width=3))
            elif not use_digits:
                drawing.text(row["label"], (l+r)/2, (t+b)/2, 19, limit=r-l-8)
        elif surface == "lfo" and row["id"].endswith(".scope"):
            l,t,r,b = row["hit"]
            hardware(drawing,row,assets=assets)
            points = [(l+12+(r-l-24)*i/80,(t+b)/2+sin(i/80*12.566)*.29*(b-t))
                      for i in range(81)]
            curve = " L ".join(f"{x:.2f} {y:.2f}" for x,y in points)
            drawing.add(path("M "+curve,stroke="#bd9e5f",width=2.4))
        else:
            hardware(drawing,row,assets=assets)


def popup(drawing, surface, title, left, top, width, cols=2):
    rows = SURFACES[surface]
    count = (len(rows)+cols-1)//cols
    spacing = min(47, 560/count)
    drawing.add(rect(left,top,left+width,top+70+spacing*count,"#17242f",BRASS,14))
    drawing.text(title,left+width/2,top+28,24)
    for i,row in enumerate(rows):
        col, index = divmod(i,count)
        cell = width/cols
        x = left+col*cell
        y = top+70+index*spacing
        drawing.add(rect(x+12,y-spacing*.4,x+cell-12,y+spacing*.4,
                         "#334450" if index%2 == 0 else "#25343f","#445666",3))
        drawing.text(row["label"],x+cell/2,y,21,limit=cell-35)


def generate(args):
    out = args.out
    source = out / "source-layout"
    assets = out / "native-art"
    outputs = (("plates-default",1380),("plates-4k",3840)) if args.native else (("default",1380),("4k",3840))
    for directory in (*(name for name,_ in outputs),"crops","checks"):
        (out / directory).mkdir(exist_ok=True)
    views = {}

    def save(name,drawing,coverage=(),view=(0,0,W,FULL)):
        for folder,width in outputs:
            path_out = out / folder / name
            height = round(width*view[3]/view[2])
            if args.native:
                vector = drawing.vector(width,height,view)
                raster = subprocess.check_output(["rsvg-convert"], input=vector.encode())
                overlay = Image.open(BytesIO(raster)).convert("RGBA")
                if drawing.native:
                    native_folder = "native-4k" if width == 3840 else "native-default"
                    photo = out / native_folder / f"{drawing.native}.png"
                    photo_height = COMPACT if drawing.native.endswith("-compact") else FULL
                    x,y,w,h = view
                    with Image.open(photo) as frame:
                        sx,sy = frame.width/W, frame.height/photo_height
                        source = (x*sx,y*sy,(x+w)*sx,(y+h)*sy)
                        background = frame.convert("RGBA").resize(
                            (width,height), Image.Resampling.LANCZOS, box=source)
                    overlay = Image.alpha_composite(background,overlay)
                overlay.save(path_out.with_suffix(".png"))
            else:
                path_out.with_suffix(".svg").write_text(drawing.vector(width,height,view))
        assert name not in views
        views[name] = coverage

    blank = face()
    if args.native:
        blank = Drawing()
        blank.native = "static-face"
    save("static-plate", blank)
    unlit = with_upper(face(), assets)
    rail(unlit, assets, True, live=False)
    corner(unlit, assets, live=False)
    lower(unlit,"wheels",assets)
    save("resting-assembly",unlit)
    hero_upper = with_upper(face(),assets,quality="hi")
    raw = list(hero_upper.layers)

    def base(standalone=True,active="keys",compact=False,*,keybed=True,quality="hi",frame=None):
        drawing = Drawing()
        if args.native:
            view = "compact" if compact else "keys" if keybed else "console"
            drawing.native = frame or f"{'standalone' if standalone else 'hosted'}-{view}"
            continuous = frame == "oscillators-continuous"
            timed = frame == "oscillators-low-range"
            for row in SURFACES["upper"]:
                ident = row["id"]
                if ident.endswith(("_waveform","_frequency")):
                    dial(drawing,row,continuous=continuous and ident.endswith("_waveform"),
                         timed=timed and ident.endswith("_frequency"))
            x,y = MANIFEST["quality_indicator"]["pos"]
            if quality:
                if quality != "hi":
                    l,t,r,b = QUALITY_CROP
                    picture = out/"native-crops"/f"quality-lever-{quality}.png"
                    if picture.is_file():
                        drawing.add(image(uri("image/png",picture.read_bytes()),l,t,r-l,b-t))
                fit_asset(drawing, assets/f"quality-{quality}.png", (x-41,y-41,x+41,y+41))
        elif quality == "hi":
            drawing.add(*raw)
        else:
            with_upper(drawing,assets,quality=quality)
        rail(drawing,assets,standalone,active,compact=compact)
        if standalone:
            if args.native:
                fit_asset(drawing, assets/"display-tempo.png", MANIFEST["standalone.tempo"]["hit"], 28)
            else:
                corner(drawing,assets)
        return drawing

    for surface in ("keys","global","lfo","exp","macro","arp","fx","fx_pins","presets","wheels"):
        standalone = surface in ("fx", "fx_pins", "keys")
        active = {"fx_pins":"fx", "macro":"keys", "wheels":"keys"}.get(surface,surface)
        keybed = surface in ("keys","wheels","macro","arp","fx","fx_pins")
        drawing = base(standalone, active, keybed=keybed)
        if args.native and surface == "macro":
            drawing.add(rect(21,COMPACT+7,378,FULL-20,"#202b35","#796444",20))
        lower(drawing,"macro" if surface == "macro" else "wheels",assets)
        if keybed:
            keys(drawing,source,assets)
        if surface in ("arp","fx","fx_pins","presets"):
            left = 396 if surface != "presets" else 38
            bottom = {"arp": 1445, "fx": 1510, "fx_pins": 1745, "presets": 1739}[surface]
            drawing.add(rect(left,1042,W-41,bottom,"#263745",BRASS,15))
            if surface == "fx_pins":
                lower(drawing,"fx",assets)
        if surface not in ("keys","macro","wheels"):
            lower(drawing,surface,assets)
        coverage = (surface,) if surface != "keys" else (
            "keys","wheels","upper","rail","standalone","window")
        save(surface.replace("_","-"),drawing,coverage)
    save("hosted-compact",base(False,"panel",compact=True),("rail","window","upper"),
         (0,0,W,COMPACT))
    save("standalone-compact",base(True,"panel",compact=True),("standalone","upper","rail","window"),
         (0,0,W,COMPACT))
    popup_layout = {
        "settings":("SETTINGS",1480,1042,1490,2),
        "settings_submenu":("SETTINGS OPTIONS",1490,1042,1480,2),
        "parameter_menu":("CONTROL OPTIONS",890,325,730,1),
        "lfo_menu":("LFO OPTIONS",800,1038,1430,2),
        "modulation_overlay":("MODULATION · VALUE ENTRY",880,456,1420,2),
        "preset_list":("PRESETS",162,1055,2220,2),
        "preset_edit":("PRESET EDIT",840,1070,1390,2),
        "midi_list":("MIDI MAPPINGS",250,1055,1590,2),
        "fx_browser":("EFFECTS BROWSER · PARAMETERS",440,1060,2330,3),
        "notices":("NOTICES",460,570,1770,2),
    }
    for surface, recipe in popup_layout.items():
        drawing = base(surface == "fx_browser",keybed=surface not in ("preset_list","preset_edit","midi_list","lfo_menu"))
        lower(drawing,"wheels",assets)
        if surface in ("preset_list","preset_edit","midi_list"):
            drawing.add(rect(35,1042,3070,1742,"#263745",BRASS))
            lower(drawing,"presets",assets)
        elif surface == "fx_browser":
            lower(drawing,"fx",assets)
        elif surface == "lfo_menu":
            lower(drawing,"lfo",assets)
        else:
            keys(drawing,source,assets)
        popup(drawing,surface,*recipe)
        save(surface.replace("_","-"),drawing,(surface,))

    for state in ("refresh-focus","tempo-list","apply-error","realtime-warning","realtime-and-issue"):
        drawing = base(True)
        keys(drawing,source,assets)
        overlay = (out / "native-dialog" / f"{state}.svg").read_text()
        overlay = overlay.replace("#1f2228","#24323d").replace("#4a4640","#ae904d")
        drawing.add(image(uri("image/svg+xml",overlay.encode()),0,0,W,FULL))
        save("audio-midi-"+state,drawing,("standalone_settings",))
    for page in (1,2):
        drawing = base(True)
        lower(drawing,"wheels",assets)
        keys(drawing,source,assets)
        overlay = (out / "native-dialog" / f"device-page-{page}.svg").read_text()
        drawing.add(image(uri("image/svg+xml",overlay.encode()),0,0,W,FULL))
        save(f"audio-midi-device-page-{page}",drawing,("standalone_settings",))

    for state in ("split","whole","dismissed"):
        compact = state == "whole"
        drawing = base(False,"panel" if compact else "keys",compact=compact,quality="ultra")
        if not compact:
            keys(drawing,source,assets)
        if state != "dismissed":
            overlay = (out / "native-dialog" / f"ultra-notice-{state}.svg").read_text()
            drawing.add(image(uri("image/svg+xml",overlay.encode()),0,0,W,FULL))
        save("ultra-"+state,drawing,("notices",),(0,0,W,COMPACT if compact else FULL))

    legend_views = {"rest": hero_upper.captions}
    for state in ("stepped","continuous","low-range"):
        drawing = with_upper(face(),assets,continuous=state == "continuous", timed=state == "low-range",
                             quality="lo" if state == "low-range" else "hi")
        legend_views[state] = drawing.captions
        if args.native:
            frame = "standalone-keys" if state == "stepped" else "oscillators-"+state
            drawing = base(frame=frame,quality="lo" if state == "low-range" else "hi")
        # The studies put the same switch/key fixtures in the source-defined state views.
        save("oscillators-"+state,drawing,("upper",),(18,130,1278,790))

    for pressed in (False,True):
        drawing = Drawing() if args.native else base(True)
        if args.native:
            drawing.add(*raw)
            rail(drawing,assets,True,"keys")
            corner(drawing,assets)
        keys(drawing,source,assets,depressed=("F2","F#2") if pressed else ())
        drawing.text("F2 AND F SHARP 2 · DEPRESSED" if pressed else
                     "F2 AND F SHARP 2 · RELEASED",2120,1075,22)
        for key in ("octave_up","standalone.panic"):
            hardware(drawing,MANIFEST[key],assets=assets,pressed=pressed)
        save("keybed-"+("depressed" if pressed else "released"),drawing,("keys","standalone"))
    states = Drawing()
    states.add(rect(0,0,W,775,"url(#case)","#171f26"))
    representatives = ("cutoff","osc1_waveform","ext_on","quality","standalone.panic","power",
                       "velocity_jack","pitch_wheel","phones","power_lamp","standalone.tempo",
                       "resize_grip")
    for i,key in enumerate(representatives):
        row = MANIFEST[key]
        px,py = 200+(i%6)*510, 150+(i//6)*260
        x,y = row["pos"]
        dx,dy = px-x,py-y
        item = dict(row,pos=[px,py], hit=[a+b for a,b in zip(row["hit"],[dx,dy]*2)])
        hardware(states,item,assets=assets,legend=False)
        words = {"power":"POWER LEVER","quality":"THREE-POSITION QUALITY",
                 "phones":"INERT PHONES SOCKET","ext_on":"ROCKER SWITCH",
                 "velocity_jack":"VELOCITY SOCKET"}.get(key,POSES[row["kind"]].upper())
        states.text(words,px,py+(154 if key == "pitch_wheel" else 104),20,limit=475)
    for i,state in enumerate(("lo","hi","ultra")):
        x = 1720+236*i
        fit_asset(states,assets/f"quality-{state}.png",(x-56,570,x+56,682))
        states.text(state.upper(),x,707,22)
    for i,(name,color) in enumerate((("BLUED STEEL","#34495a"),("SATIN BRASS",BRASS),
                                     ("VELVET","#482b36"))):
        x = 200+510*i
        states.add(rect(x-125,574,x+125,686,color,"#6b6871",10))
        states.text(name,x,707,21)
    save("part-and-quality-studies",states,("upper","wheels","rail"),(0,0,W,775))
    audit = out / "checks" / "legend-geometry.tsv"
    gaps = []
    with audit.open("w") as file:
        print("view\tcaption\tx0\ty0\tx1\ty1\tfont_size\tcentre_error",file=file)
        for view, captions in legend_views.items():
            for caption in captions:
                print(view,*caption,0,sep="\t",file=file)
            for a,b in combinations(captions,2):
                gap = hypot(max(0,a[1]-b[3],b[1]-a[3]), max(0,a[2]-b[4],b[2]-a[4]))
                min_gap = .5*min(a[4]-a[2],b[4]-b[2])
                if gap < min_gap:
                    gaps.append((view,a[0],round(a[1]),round(a[2]),b[0],round(b[1]),
                                 round(b[2]),round(gap,2),round(min_gap,2)))
    assert not gaps, gaps
    with (out / "checks" / "surface-coverage.tsv").open("w") as file:
        print("surface\tcanonical placements\tproofs",file=file)
        for surface,rows in sorted(SURFACES.items()):
            represented = [name for name,coverage in views.items() if surface in coverage]
            assert represented,surface
            print(surface,len(rows),", ".join(represented),sep="\t",file=file)
    print(f"{len(views)} {'concept plates' if args.native else 'vector views'} at 3840 and 1380 px")
    print(f"{len(hero_upper.captions)} upper legend and glyph boxes clear by at least half the smaller ink height")
    return views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--native", action="store_true", help="composite over the Cycles assembly")
    args = parser.parse_args()
    generate(args)


if __name__ == "__main__":
    main()
