#!/usr/bin/env python3
"""Generate Memphis vectors and placement evidence with CPython and Pillow."""

import csv
from functools import lru_cache
import html
from itertools import combinations
import json
from math import cos, hypot, radians, sin
from pathlib import Path
import random
import re
import sys
import tomllib

from PIL import ImageFont

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
PROOFS = DESIGN / "proofs"
PANEL = ROOT / "crates/ca72-panel"
WIDTH = 3108
INK = "#29203e"
PORCELAIN = "#f4e8d4"
GLASS = "#241f36"
AMBER = "#ff8c3a"
PLATE = (2762, 14)
# Left, right, top, label, laminate, cap.
TERRACES = (
    (352, 991, 284, "OSCILLATORS", "#f6b8a4", "#c45a5e"),
    (999, 1594, 238, "MIXER", "#f6d77e", "#cd8743"),
    (1602, 2221, 192, "FILTER", "#a9dccb", "#408677"),
    (2229, 2614, 146, "AMPLIFIER", "#c5b7e9", "#7962a5"),
    (2622, 3086, 100, "OUTPUT", "#aecdea", "#537ea6"),
)
FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"
OFFICIAL = PANEL / "packs/official/layout.toml"
GRIP_COMPACT = (3064, 997, 3108, 1041)

SHORT = {
    "bar": {"rail.settings": "SET", "rail.prev": "‹", "rail.next": "›", "rail.star": "★"},
    "wheels": {"note_priority": "PRIORITY", "mod_wheel": "MOD", "velocity_jack": "VEL"},
    "global": {"global.stereo_mode.scatter": "SCATTER", "global.auto_gain.on": "ON"},
    "fx": {"fx.lock": "LOCK"},
    "presets": {"presets.midi_learn": "MIDI LEARN"},
}

def inputs():
    with (DESIGN / "placements.tsv").open() as file:
        placements = {row["id"]: (int(row["x"]), int(row["y"]), row["caption"])
                      for row in csv.DictReader(file, delimiter="\t")}
    return placements, tomllib.loads(OFFICIAL.read_text())


def reposition(control, x, y):
    old_x, old_y = control["pos"]
    old = control["hit"]
    control["hit"] = [round(v + (x-old_x if i % 2 == 0 else y-old_y), 8)
                      for i, v in enumerate(old)]
    control["pos"] = [x, y]


def build_manifest(seed, placements):
    data = tomllib.loads(seed.read_text())
    for control in data["controls"]:
        key = control["id"]
        if key in placements:
            reposition(control, *placements[key][:2])
        if key == "phones":
            x, y = control["pos"]
            control["hit"] = [x-34, y-34, x+34, y+34]
        if key.startswith("standalone."):
            screen_x, screen_y = WIDTH - PLATE[0] - 261 / 2, PLATE[1] + 41
            x = (screen_x if key.endswith(".tempo") else
                 screen_x + 261 / 2 + 14 + 43 +
                 ["typing", "midi", "panic"].index(key.split(".")[-1]) * 100)
            reposition(control, x, screen_y)
    with (DESIGN / "controls.toml").open("w") as file:
        file.write("# Memphis Terraces concept placement and state inventory.\n[excluded]\n")
        for key, value in data["excluded"].items():
            file.write(f"{key} = {json.dumps(value, ensure_ascii=False)}\n")
        for c in data["controls"]:
            file.write("\n[[controls]]\n")
            for k, v in c.items():
                file.write(f"{k} = {json.dumps(v, ensure_ascii=False)}\n")


def bounds(c):
    left, top, right, bottom = c["hit"]
    return left, top, right-left, bottom-top


def write_pack(source, placements):
    def position(key):
        x, y, _ = placements[key]
        return [x, y - 130]

    out = ["# Generated from design/placements.tsv and the official CA-72 layout.",
           "format = 1", "controls = 8", "", "[fixtures]"]
    for key, id_ in {"power":"power", "lamp":"power_lamp", "overload":"overload",
                     "ultra":"quality_indicator", "phones":"phones"}.items():
        value = position(id_)
        out.append(f"{key} = {value + [34] if key == 'phones' else value}")
    out.append(f"plate = {[PLATE[0], PLATE[1]-130]}")
    out.append("screws = [[28, -101, 7], [3080, -101, 7], [28, 757, 7], [3080, 757, 7]]")
    for control in source["control"]:
        out.extend(("", "[[control]]"))
        for key, value in control.items():
            if key == "at":
                value = position(control["param"])
            out.append(f"{key} = {json.dumps(value)}")
    # The arranger owns dials and switch hit targets. The artwork supplies terrace edges.
    for id_, (x,y,caption) in placements.items():
        if caption and id_ not in ACTIONS:
            out.extend(("", "[[text]]", f"text = {json.dumps(caption)}",
                        f"at = {[x, caption_y(id_, y)-130]}", f"size = {caption_size(id_)}"))
    (DESIGN / "pack/layout.toml").write_text("\n".join(out) + "\n")


def rect(x, y, w, h, fill, radius=0, stroke="none", sw=1):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def circle(x, y, r, fill, stroke="none", sw=1):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def path(d, fill="none", stroke=INK, width=3, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


@lru_cache
def font(size):
    return ImageFont.truetype(str(FONT), size*8)


class Drawing:
    def __init__(self, title):
        self.title = title
        self.parts = []
        self.captions = []

    def add(self, value):
        self.parts.append(value)

    def text(self, x, y, value, size=28, ink=INK, align="middle"):
        if not value:
            return
        f = font(size)
        w = f.getlength(value)/8
        if align == "middle":
            x -= w/2
        l, t, r, b = (v/8 for v in f.getbbox(value, anchor="ls"))
        baseline = y - (t+b)/2
        self.captions.append((value, (x+l, baseline+t, x+r, baseline+b)))
        self.add(f'<text x="{x:.2f}" y="{baseline:.2f}" font-size="{size}" fill="{ink}">{html.escape(value)}</text>')

    def save(self, name, view, width=1380, clearance=False):
        x, y, w, h = view
        if clearance:
            gaps = []
            for (a, (al, at, ar, ab)), (b, (bl, bt, br, bb)) in combinations(self.captions, 2):
                dx = max(al-br, bl-ar, 0)
                dy = max(at-bb, bt-ab, 0)
                cap = max(ab-at, bb-bt, 1)
                gaps.append((hypot(dx, dy)/cap, a, b))
            worst = sorted(gaps)[:1]
            print(f"{name} caption gap/cap: {worst}")
            assert all(ratio >= 0.5 for ratio, _, _ in gaps), f"{name}: {sorted(gaps)[:10]}"
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{round(h*width/w)}" '
                f'viewBox="{x} {y} {w} {h}" font-family="URW Gothic" font-weight="700">\n'
                f'<title>{html.escape(self.title)}</title>\n')
        (PROOFS / f"{name}.svg").write_text(head + "\n".join(self.parts) + "\n</svg>\n")


def terrazzo(d, x, y, w, h, count, seed):
    d.add(rect(x, y, w, h, PORCELAIN))
    scatter = random.Random(seed)
    for _ in range(count):
        cx, cy = scatter.uniform(x+8, x+w-8), scatter.uniform(y+8, y+h-8)
        r = scatter.uniform(2, 7)
        colour = scatter.choice(("#a88494", "#d19582", "#7d9d98", "#d1ab68", "#aea2bc"))
        d.add(path(f"M{cx:.1f},{cy-r:.1f} l{r:.1f},{r*.6:.1f} l{-r*.4:.1f},{r:.1f} l{-r:.1f},{-r*.4:.1f}Z", colour, "none"))


def upper_shell(d):
    terrazzo(d, 0, 0, WIDTH, 925, 470, 72)
    d.add(rect(1045, 24, 468, 121, INK, 27))
    d.text(1279, 83, "CA-72", 70, PORCELAIN)
    d.text(1542, 73, "MEMPHIS TERRACES", 38, INK, "start")
    d.add(path("M1542 109 h362", stroke="#976481", width=7))
    d.add(path("M629 203 c18 -55 42 -55 61 -8 s45 57 62 -3 s44 -59 63 -10",
               stroke="#bc6d74", width=10))
    d.add(path("M861 145 l48 -58 l39 63 z", "#7962a5", "none"))
    d.add(circle(974, 173, 13, "#4a7b81"))
    d.add(rect(22, 106, 322, 177, "#f2cbd0", 18))
    d.add(rect(22, 284, 322, 622, "#aa7b98", 18))
    d.add(rect(22, 284, 322, 611, "#f2cbd0", 18))
    d.text(183, 304, "PERFORMANCE", 30)
    for left, right, top, label, tint, _ in TERRACES:
        d.add(rect(left, top+9, right-left, 914-top, "#887180", 14))
        d.add(rect(left, top, right-left, 906-top, tint, 14))
        d.text(left+28, top+31, label, 41, align="start")
    # The main audio line has increasing x and one vertical riser per stage boundary.
    for i, (left,right,top,*_) in enumerate(TERRACES):
        y = top + 59
        d.add(circle(left+25, y, 7, INK))
        d.add(path(f"M {left+25} {y} H {right-16}", width=6))
        if i < len(TERRACES)-1:
            nx, _, nt, *_ = TERRACES[i+1]
            d.add(path(f"M {right-16} {y} H {right+4} V {nt+59} H {nx+25}", width=6))
        else:
            d.add(path(f"M {right-38} {y-13} L {right-15} {y} L {right-38} {y+13}", width=6))
    for x in (29, 3079):
        for y in (29, 887):
            d.add(circle(x,y,8,"#a58278",INK,1.5))
            d.add(path(f"M{x-3} {y+3}l6 -6",width=2))


ACTIONS = {f"osc{i}_shape_mod" for i in range(1,4)} | {"osc2_timed","osc3_timed"}
LOW_CAPTIONS = {"osc3_control", "filter_mode", "filter_poles", "overload",
                "keyboard_control_1", "keyboard_control_2"}
def caption_size(key):
    return 24 if key in LOW_CAPTIONS else 28


def caption_y(key, y):
    if key == "quality":
        return y - 110
    if key == "power":
        return y - 80
    if key == "osc3_control":
        return y - 71
    if key == "overload":
        return y - 42
    if key in LOW_CAPTIONS:
        return y + (-59 if key in {"keyboard_control_1","keyboard_control_2"} else 76)
    if key.endswith("_on") or key in {"main_output","filter_mod","a440","osc_mod"}:
        return y - 51
    return y - 83


def ticks(d,x,y,r,angles):
    for a in angles:
        s,c = sin(radians(a)), cos(radians(a))
        d.add(path(f"M{x+s*r:.2f} {y-c*r:.2f}l{s*5:.2f} {-c*5:.2f}",width=2.1))


def button(d,x,y,w,h,label,tint,press=False,size=26):
    d.add(rect(x-w/2, y-h/2, w,h, INK, min(11,h/4)))
    while size > 13 and font(size).getlength(label)/8 > w-12:
        size -= 1
    inset = 4 if press else 2
    d.add(rect(x-w/2+inset,y-h/2+(5 if press else 1),w-inset*2,h-7,tint,min(9,h/4)))
    d.text(x,y+(-2 if not press else 1),label,size)


def hardware(d,c,*,label="",tint="#e7aa9d",on=False,live=True):
    key,kind=c["id"],c["kind"]
    x,y=c["pos"]
    l,t,w,h=bounds(c)
    d.add(f'<g data-control="{html.escape(key,quote=True)}">')
    if kind in ("knob","selector"):
        r=min(w,h)*.39
        selector=kind=="selector"
        if not selector:
            ticks(d,x,y,r+9,range(-135,136,27))
        if not live:
            d.add(circle(x,y,15,GLASS))
            d.add("</g>")
            return
        d.add(circle(x+2,y+5,r+3,"#51415a"))
        if selector:
            d.add(circle(x,y,r,INK))
            d.add(rect(x-r*.49,y-r*.81,r*.98,r*1.62,tint,14))
        else:
            d.add(circle(x,y,r,tint,INK,2))
            d.add(circle(x,y,r*.75,tint,"#574354",2))
            for a in (45,135,225,315):
                s,c0=sin(radians(a)),cos(radians(a))
                d.add(circle(x+r*.90*s,y+r*.90*c0,r*.09,INK))
        if live:
            d.add(path(f"M{x} {y-r*.51}v{-r*.2}",stroke=PORCELAIN,width=6))
    elif kind in ("switch", "toggle", "wheel"):
        bw,bh=w-10,h-11
        d.add(rect(x-bw/2,y-bh/2,bw,bh,INK,min(11,bw/5)))
        if kind=="wheel":
            d.add(rect(x-bw*.42,y-bh*.38,bw*.84,bh*.76,tint,13))
            for k in range(-4,5):
                d.add(path(f"M{x-bw*.34} {y+k*12}h{bw*.68}",stroke="#7e697b",width=4))
            if live:
                d.add(circle(x,y,5,INK) if key=="mod_wheel" else path(f"M{x-15} {y}h30",width=4))
        elif kind=="toggle":
            d.add(circle(x,y,17,"#ad99a4",GLASS,3))
            if live:
                d.add(path(f"M{x} {y}l{'9 20' if key == 'quality' else '13 -20'}",stroke=PORCELAIN,width=9))
        elif live:
            d.add(rect(x-bw*.43,y-bh*.43,bw*.86,bh*.86,tint,6))
            d.add(path(f"M{x-bw*.37} {y}h{bw*.74}",stroke="#74586a",width=3))
    elif kind=="lamp":
        if key=="quality_indicator":
            d.add(rect(l,t,w,h,INK,15))
            d.add(rect(l+8,t+8,w-16,h-16,"#422f3d",11))
        else:
            d.add(circle(x,y,min(w,h)*.36,INK))
            d.add(circle(x,y,min(w,h)*.24,AMBER if on else "#713f4d"))
    elif kind=="jack":
        d.add(circle(x,y,min(w,h)*.37,"#c8a9a6",INK,3))
        d.add(circle(x,y,min(w,h)*.21,GLASS))
    elif kind in ("display","field"):
        d.add(rect(l,t,w,h,INK,10))
        d.add(rect(l+5,t+4,w-10,h-8,"#312534",8))
    elif kind=="grip":
        for k in range(3):
            d.add(path(f"M{l+w*.14+k*w*.18} {t+h*.83}l{w*.40} {-h*.45}",stroke="#e1ac9c",width=4))
    elif key in ACTIONS:
        if live:
            button(d,x,y,60,24,label,"#fbd0bd",press=on,size=17)
        else:
            d.add(rect(x-30,y-12,60,24,INK,6))
    else:
        button(d,x,y,w,h,label,tint,press=on,size=min(28, max(17, int(h*.53))))
    d.add("</g>")

def stock_tables(plugin_kit):
    materials = plugin_kit.read_text()
    block = materials.split("const ASCII:",1)[1].split("];\n",1)[0]
    dots = [tuple(int(v, 16) for v in re.findall(r"0x[\da-fA-F]+", line))
            for line in block.splitlines() if line.lstrip().startswith("[0x")]
    assert len(dots) == 95, "Use the plugin-kit-materials source pinned in the panel crate"
    worn = (PANEL/"src/strip/worn.rs").read_text().split("const SEGS:",1)[1].split("];",1)[0]
    segs = dict(re.findall(r"""\('([^'])', "([^"]*)"\)""", worn))
    assert len(segs) == 18
    return dots,segs


def matrix(d, c, message, dots, pitch=5):
    x,y=c["pos"]
    l,t,w,h=bounds(c)
    assert pitch*(6*len(message)-1) <= w and pitch*7 <= h, (c["id"], message)
    x0=x-(len(message)*6-2)*pitch/2
    d.add(f'<g data-live-glyph="stock-dot-matrix" aria-label="{html.escape(message,quote=True)}">')
    for i,char in enumerate(message):
        for row,bits in enumerate(dots[ord(char)-32]):
            for col in range(5):
                if bits & (16>>col):
                    d.add(circle(x0+(6*i+col)*pitch, y+(row-3)*pitch, pitch*.36, AMBER))
    d.add("</g>")


def seven(d,c,value,segs):
    # Geometry from strip/worn.rs::seven. The value is an illustrative runtime layer.
    x,y,w,h=bounds(c)
    pitch,ch=44,84*.64
    cw,t=pitch*.68,pitch*.19
    hx=t/2+1.3
    y1,y2,y3,y4=t/2+1.2,ch/2-1.2,ch/2+1.2,ch-t/2-1.2
    shapes={"a":(hx,0,cw-2*hx,t),"g":(hx,ch/2-t/2,cw-2*hx,t),
            "d":(hx,ch-t,cw-2*hx,t),"f":(0,y1,t,y2-y1),"b":(cw-t,y1,t,y2-y1),
            "e":(0,y3,t,y4-y3),"c":(cw-t,y3,t,y4-y3)}
    cells=round((w-22)/pitch)
    digits=list(value.replace(".","").rjust(cells))
    point=cells-len(value.split(".")[-1])-1 if "." in value else -1
    d.add(f'<g data-live-glyph="stock-seven-segment" aria-label="{value}">')
    for i,char in enumerate(digits):
        cx=x+w-12-pitch*cells+(pitch-cw)/2+i*pitch
        d.add(f'<g transform="translate({cx:.2f} {y+(h-ch)/2:.2f}) skewX(-7)">')
        for k,(sx,sy,sw,sh) in shapes.items():
            d.add(rect(sx,sy,sw,sh,AMBER if k in segs[char] else "#49303e",t/2))
        d.add(circle(cw+t*.79,ch-t/2,t*.41,AMBER if i==point else "#49303e"))
        d.add("</g>")
    d.add("</g>")


ART = (PANEL/"src/art.rs").read_text()
PICTOGRAMS = dict(re.findall(r'const (\w+): &str = "(M [^"]+)";', ART))

def selector_legends(d,c):
    key=c["id"]
    x,y=c["pos"]
    if key in ("filter_mode","filter_poles"):
        entries=(("LOWPASS","BANDPASS","HIGHPASS","NOTCH") if key=="filter_mode"
                 else ("1","2","3","4"))
        angles=(-50.25,-16.75,16.75,50.25)
        radius=79
    else:
        entries=(("TRIANGLE","REVERSE" if key=="osc3_waveform" else "SHARK",
                  "SAWTOOTH","SQUARE","WIDE","NARROW") if key.endswith("waveform")
                 else ("LO","32'","16'","8'","4'","2'"))
        angles=(-83.75,-50.25,-16.75,16.75,50.25,83.75)
        radius=89
    ticks(d,x,y,radius-19,angles)
    for angle,entry in zip(angles,entries):
        lx,ly=x+sin(radians(angle))*radius,y-cos(radians(angle))*radius
        if entry in PICTOGRAMS:
            d.add(path(PICTOGRAMS[entry],width=3.5,extra=f'transform="translate({lx:.2f} {ly:.2f})"'))
        else:
            d.text(lx,ly,entry,19)


def upper(d, index, placements, *, live=True, standalone=False, dots=None):
    upper_shell(d)
    for x,label in ((468,"RANGE"),(639,"FREQUENCY"),(890,"WAVEFORM")):
        d.text(x,365,label,25)
    for x,y,label in ((594,433,"OSC 1"),(622,549,"OSC 2"),(622,728,"OSC 3")):
        d.text(x,y,label,26)
    d.text(1453,873,"WHITE / PINK",24)
    d.text(1740,672,"FILTER CONTOUR",29)
    d.text(2422,260,"LOUDNESS CONTOUR",29)
    d.text(2877,756,"TO EXTERNAL INPUT",26)
    d.text(2877,820,"MAIN OUT",31)
    for key, (x,y,caption) in placements.items():
        if key=="phones":
            continue
        c=index[key]
        tint=next((t[5] for t in TERRACES if t[0]<=x<t[1]), "#c67888")
        if c["kind"]=="selector":
            selector_legends(d,c)
        hardware(d,c,label=caption if key in ACTIONS else "",tint=tint,live=live)
        if key not in ACTIONS:
            d.text(x,caption_y(key,y),caption,caption_size(key))
    for x,y,value in ((117,721,"ULTRA"),(49,794,"HI"),(116,867,"LO")):
        d.text(x,y,value,21)
    if standalone:
        for key,c in index.items():
            if key.startswith("standalone."):
                hardware(d,c,label=c["label"],tint="#edb4a6")
                if key.endswith(".tempo"):
                    matrix(d,c,"120 BPM",dots)


def rail(d,index,dots,*,effects=False,active=None,live=True):
    terrazzo(d,0,925,WIDTH,116,128,12)
    d.add(rect(22,936,3064,87,INK,16))
    plugin_shift={"prev":100,"next":100,"save":100,"panel":100,
                  "global":100,"keys":100,"lfo":100,"arp":100}
    for key,control in index.items():
        if control["surface"]!="rail" or (key=="rail.fx" and not effects):
            continue
        c=dict(control)
        sub=key.split(".")[1]
        if not effects and sub in plugin_shift:
            reposition(c,c["pos"][0]+plugin_shift[sub],c["pos"][1])
        if not effects and sub=="name":
            c["hit"]=[262,955,1944,1005]
            c["pos"]=[1103,980]
        label=SHORT["bar"].get(key,c["label"])
        tint="#f6d77e" if key==active and live else "#efa99a"
        if sub in ("prev","next"):
            x,y=c["pos"]
            lead=8 if sub=="prev" else -8
            hardware(d,c,tint=tint,live=live)
            d.add(path(f"M{x+lead} {y-12} L{x-lead} {y-2} L{x+lead} {y+8}",width=5))
        else:
            hardware(d,c,label=label,tint=tint,live=live)
        if live and sub=="name":
            matrix(d,c,"INIT",dots)


def lower_frame(d, *, page=None):
    d.add(rect(0,1041,WIDTH,734,INK))
    d.add(rect(17,1050,3074,708,"#a27690",18))
    d.add(rect(24,1050,3060,704,GLASS,17))
    if page:
        d.add(rect(29,1056,327,695,"#f2cbd0",13))
        if page == "global":
            for l,r,title,tint in ((367,964,"VOICES","#f6d77e"), (976,2353,"STEREO","#c5b7e9"),
                                   (2365,3077,"OUTPUT","#aecdea")):
                d.add(rect(l,1056,r-l,690,tint,13))
                d.text((l+r)/2,1087,title,31)
        elif page == "lfo":
            for i in range(4):
                d.add(rect(377+i*677,1056,668,690,("#a9dccb","#bfdfd4")[i%2],13))
        elif page in ("keys","macro"):
            d.add(rect(367,1056,2710,690,"#d9cbec",13))


def keyboard(d,controls,dots):
    keys={int(c["id"].split(".")[-1]):c for c in controls if c["id"].startswith("key.")}
    for i,c in keys.items():
        if c["kind"]!="white_key":
            continue
        l,t,w,h=bounds(c)
        left,right=keys.get(i-1),keys.get(i+1)
        sl=left["hit"][2]+3 if left and left["kind"]=="black_key" else l
        sr=right["hit"][0]-3 if right and right["kind"]=="black_key" else l+w
        notch=t+606*.66+5
        cap="#fff0d8" if (i//7)%2 == 0 else "#fae4ce"
        d.add(f'<g data-control="{c["id"]}">')
        d.add(path(f"M{sl} {t} H{sr} V{notch} H{l+w} V{t+h} H{l} V{notch} H{sl}Z",cap,GLASS,1.4))
        d.add(rect(l+2,t+h-19,w-4,15,"#d9b8ae",3))
        d.add("</g>")
    for c in controls:
        if c["kind"]=="black_key":
            l,t,w,h=bounds(c)
            d.add(f'<g data-control="{c["id"]}">')
            d.add(rect(l,t,w,h,INK,6))
            d.add(rect(l+4,t+4,w-8,h-27,"#574361",5))
            d.add("</g>")
        if c["id"] in ("octave_down","octave_up","keyboard_range"):
            hardware(d,c,label={"octave_down":"−","octave_up":"+"}.get(c["id"],""))
            if c["id"]=="keyboard_range":
                matrix(d,c,"F2-C6",dots,pitch=4.5)


def lower_controls(d, by_surface, surface, dots, segs):
    if surface=="keys":
        keyboard(d,by_surface[surface],dots)
        return
    ink=INK if surface in ("wheels","global","lfo") else PORCELAIN
    colour={"wheels":"#be7b87","global":"#e6ae91","lfo":"#98cbbe",
            "macro":"#c5b7e9","exp":"#aecdea","arp":"#f6d77e",
            "fx":"#e6ae91","fx_pins":"#d7c0df"}.get(surface,"#ddaebb")
    for c in by_surface[surface]:
        key,kind=c["id"],c["kind"]
        l,t,w,h=bounds(c)
        x,y=c["pos"]
        label=SHORT.get(surface,{}).get(key,c["label"])
        if surface=="lfo":
            label=re.sub(r"^LFO \d ", "", label).split(" (",1)[0]
        if kind in ("display","field","knob","selector","wheel","toggle","switch","lamp","jack"):
            button_label=""
        else:
            button_label=label
        if surface=="fx_pins" and key.endswith(".menu"):
            hardware(d,c,tint=colour)
            for step in (-6,0,6):
                d.add(circle(x+step,y-3,1.9,INK))
            continue
        if surface=="fx_pins" and kind=="button":
            button_label=""
        hardware(d,c,label=button_label,tint=colour)
        if kind in ("knob","selector","wheel","toggle","switch"):
            if surface=="macro":
                continue
            lift=10 if surface=="lfo" else 18
            target_y=t-lift
            # Page overlays are drawn against plum. The keyboard/wheel bay is pink.
            if key=="note_priority":
                d.text(52,y,"PRIORITY",21,ink,align="start")
                d.text(52,y+30,"LOW / LAST / HIGH",15,ink,align="start")
            elif kind=="wheel":
                d.text(x,1742,label,23,ink)
            else:
                d.text(x,target_y,label,22 if surface in ("lfo","wheels") else 26,ink)
        if kind in ("display","field"):
            if surface=="macro":
                matrix(d,c,f"M{key[5]}",dots,pitch=3.25)
            elif key=="global.voice_field":
                d.add(path(f"M{l+36} {y} H{l+w-36}",stroke="#765269",width=2))
                for ratio in (.18,.36,.57,.77):
                    cx=l+w*ratio
                    d.add(path(f"M {cx} {y-19} q -28 38 0 38 q 28 0 0 -38Z",
                               "#da8c61","none"))
            elif key.endswith(".scope") or key=="exp.response":
                d.add(path(f"M{l+14} {y} q{(w-28)/4} {-h*.35} {(w-28)/2} 0t{(w-28)/2} 0",
                           stroke="#d6a693",width=2))
            elif surface=="arp" or (surface=="exp" and key.endswith(".readout")) or (
                surface=="global" and key not in ("global.auto","global.voice_field")):
                seven(d,c,"4" if key.endswith("voices") else "0.0",segs)
            else:
                text=label[:max(1,int((w-12)//27))]
                matrix(d,c,text,dots,pitch=min(4.5,(h-5)/7))
        if kind=="jack" and surface!="macro":
            d.text(x,t-10,"OUT" if surface=="lfo" else "VEL",21,ink)

def grip(d, index, collapse=False):
    c=dict(index["resize_grip"])
    if collapse:
        c["hit"]=GRIP_COMPACT
    hardware(d,c)


def source_comparison(src,index,placements):
    d=Drawing("CA-72 upper placements at the same scale")
    terrazzo(d,0,0,3108,1982,210,19)
    d.text(1554,42,"OFFICIAL / CONTROL CENTRES",34)
    d.text(1554,1019,"MEMPHIS TERRACES / CONTROL CENTRES",34)
    d.add(rect(15,72,3078,919,"#d8d0dd",15))
    out=["id\tstock_x\tstock_y\ttheme_x\ttheme_y\tstock_width\tstock_height\ttheme_width\ttheme_height"]
    native={p["param"]:(p["at"][0],p["at"][1]+130) for p in src["control"]}
    for orig,key in {"power":"power","lamp":"power_lamp","overload":"overload",
                     "ultra":"quality_indicator","phones":"phones"}.items():
        a=src["fixtures"][orig]
        native[key]=(a[0],a[1]+130)
    for key,(x,y,_) in placements.items():
        c=index[key]
        _,_,w,h=bounds(c)
        ow,oh=(68,68) if key=="phones" else (w,h)
        # Arrangement's bounding box excludes parts of a few interactive envelopes.
        if key=="quality":
            ow,oh=w,h=86,128
        ox,oy=native[key]
        out.append(f"{key}\t{ox}\t{oy}\t{x}\t{y}\t{ow:.3f}\t{oh:.3f}\t{w:.3f}\t{h:.3f}")
        for px,py,fill in ((ox,oy+68,"#654d70"),(x,y+1051,"#98536b")):
            d.add(rect(px-w/2,py-h/2,w,h,fill,10))
            label=key.replace("keyboard_control_","track_").replace("loudness_","amp_")
            d.text(px,py,label.replace("_"," ").upper(),15,PORCELAIN)
    (DESIGN/"placement-comparison.tsv").write_text("\n".join(out)+"\n")
    d.save("source-comparison",(0,0,3108,1982))

def overlays(d, by_surface, group, dots):
    lower_frame(d)
    if group == "presets":
        d.add(rect(29,1056,3050,686,"#a9dccb",12))
        d.add(rect(76,1208,2240,501,GLASS,12))
        d.add(rect(2328,1094,711,505,"#d8c8e9",12))
        for c in by_surface["presets"]:
            hardware(d,c,label=c["label"],tint="#f6d77e")
            if c["id"]=="presets.search":
                matrix(d,c,"SEARCH PRESETS",dots,pitch=4)
        for row,(name,tags) in enumerate((("INIT","UTILITY"),("SOFT TRIANGLE","KEYS"),("WIDE PULSE","BASS"))):
            y=1256+row*91
            d.add(rect(104,y-33,2185,66,"#382d46" if row else "#57415b",7))
            d.text(151,y,"★" if row==1 else "☆",36,PORCELAIN)
            for label,x,w in ((name,680,840),(tags,1720,840)):
                c={"id":"preset_list.row","pos":[x,y],"hit":[x-w/2,y-30,x+w/2,y+30]}
                matrix(d,c,label,dots,pitch=5)
        return
    titles={
        "preset_edit":"PRESET EDIT", "settings":"SETTINGS", "settings_submenu":"SETTINGS OPTIONS",
        "standalone_settings":"AUDIO / MIDI", "notices":"MESSAGES", "midi_list":"MIDI MAP",
        "parameter_menu":"PARAMETER OPTIONS", "lfo_menu":"LFO WAVE OPTIONS",
        "modulation_overlay":"MODULATION", "fx_browser":"EFFECTS BROWSER",
    }
    d.add(rect(61,1070,2986,646,"#d8c8e9",16))
    d.text(94,1109,titles[group],35,align="start")
    entries=by_surface[group]
    # Conditional rows share the same native space. This proof presents the available
    # states in a single sheet, ordered by task, so repeated targets can be read.
    if group=="modulation_overlay":
        d.add(path("M171 1518 C459 1480 430 1647 703 1588",
                   stroke="#7062b4",width=13))
        for x,y,label in ((171,1518,"LFO OUT"),(703,1588,"CUTOFF")):
            d.add(circle(x,y,24,GLASS,"#7062b4",6))
            d.text(x+77,y+52,label,24)
    for i,c in enumerate(entries):
        col,row=i%4,i//4
        x,y=457+col*732,1181+row*91
        if group=="fx_browser" and c["kind"] in ("display","field"):
            w,h=650,62
            d.add(rect(x-w/2,y-h/2,w,h,GLASS,8))
            screen={"id":c["id"],"pos":[x,y],"hit":[x-w/2,y-h/2,x+w/2,y+h/2]}
            matrix(d,screen,c["label"].replace("/"," ")[:25],dots,4)
        else:
            d.add(f'<g data-control="{c["id"]}">')
            button(d,x,y,650,64,c["label"],"#f6d77e" if row%2==0 else "#aecdea",size=33)
            d.add("</g>")


def parts_study(index,dots,segs):
    d=Drawing("Memphis Terraces construction and travel studies")
    terrazzo(d,0,0,3108,1020,260,71)
    tiles=(
        ("cutoff","KNOB / MOLDED NYLON"),("osc1_range","DETENT / FLATTENED WEDGE"),
        ("osc1_on","ROCKER / HINGED CAP"),("quality","TOGGLE / METAL LEVER"),
        ("osc2_timed","BUTTON / AMBER DIFFUSER"),("pitch_wheel","WHEEL / ACETAL"),
        ("power_lamp","LAMP / DIE AND BEZEL"),("macro1.jack","JACK / SEATED BORE"),
        ("quality_indicator","QUALITY / STOCK INSERTS"),("keyboard_range","MATRIX / SMOKED GLASS"),
        ("global.voices","SEGMENTS / SMOKED GLASS"),("resize_grip","GRIP / MACHINED SLOTS"),
    )
    for i,(key,label) in enumerate(tiles):
        x=280+(i%6)*508
        y=167+(i//6)*302
        tint=TERRACES[i%5][4]
        d.add(rect(x-235,y-127,470,268,tint,15))
        c=dict(index[key])
        reposition(c,x,y-26 if key=="pitch_wheel" else y-8)
        if key=="pitch_wheel":
            bx,by=c["pos"]
            c["hit"]=[bx+(v-bx)*.73 if j%2==0 else by+(v-by)*.73 for j,v in enumerate(c["hit"])]
        hardware(d,c,tint=TERRACES[i%5][5],on=key=="power_lamp")
        if key=="keyboard_range":
            matrix(d,c,"F2-C6",dots,4.5)
        if key=="global.voices":
            seven(d,c,"4",segs)
        d.text(x,y+106,label,25)
    for x,label,pressed in ((411,"KEY / RELEASED",False),(1228,"KEY / DEPRESSED",True)):
        d.add(rect(x-365,662,730,316,"#c5b7e9",17))
        d.add(path(f"M{x-258} 804 H{x+257} V893 H{x-258}Z","#7c6694","none"))
        p0=f"M{x-237} 756"
        shape=(f"{p0} L{x+239} 804 V828 L{x-237} 782 Z" if pressed else
               f"{p0} H{x+239} V780 H{x-237}Z")
        d.add(path(shape,"#fff0d8",INK,4))
        d.add(circle(x-224,779,13,"#ac9261",INK,3))
        d.text(x,925,label,30)
    for y,text,tint in ((745,"HPL / 0.8 MM", "#a9dccb"),
                        (799,"CORE / BONDED CARRIER", "#e5bb9c"),
                        (853,"MACHINED MINERAL TRIM", "#f4e8d4")):
        d.add(rect(1710,y-22,463,43,tint,4,INK,2))
        d.text(2210,y,text,28,align="start")
    d.save("parts",(0,0,3108,1020),clearance=True)

    d=Drawing("Dormant PHONES fixture")
    terrazzo(d,0,0,1160,390,62,9)
    d.add(rect(36,36,1088,318,"#aecdea",28))
    phone=dict(index["phones"])
    reposition(phone,220,205)
    hardware(d,phone,live=False)
    d.text(358,166,"PHONES",38,align="start")
    d.text(358,235,"DORMANT FIXTURE",28,align="start")
    d.save("dormant-phones",(0,0,1160,390),580,clearance=True)


def routing_study():
    d=Drawing("CA-72 audio, modulation and return")
    terrazzo(d,0,0,3108,1000,148,23)
    d.text(76,79,"AUDIO ROUTE",49,align="start")
    for i, (_,_,_,label,tint,_) in enumerate(TERRACES):
        x,y=90+i*600,365-i*48
        d.add(rect(x,y-57,520,114,tint,21))
        d.text(x+260,y,label,37)
        if i<4:
            d.add(path(f"M{x+520} {y}h40v-48h40",width=7))
            d.add(path(f"M{x+582} {y-58}l17 10l-17 10",width=5))
    for x,y,line1,line2 in (
        (350,474,"OSCILLATOR 1–3","Range, frequency and waveform"),
        (950,474,"NOISE + EXT INPUT","Join the audio at the mixer"),
        (1550,474,"FILTER CONTOUR","Sets cutoff alongside key tracking"),
        (2150,474,"LOUDNESS CONTOUR","Drives VCA. A-440 joins at amp"),
        (2750,474,"MAIN OUTPUT","Synth out, then FX on standalone"),
    ):
        d.text(x,y,line1,30)
        d.text(x,y+50,line2,25)
    for y,tint,heading,description in (
        (638,"#f2cbd0","MODULATION","OSC 3 / noise → MOD MIX → wheel → enabled pitch, cutoff and waveform destinations"),
        (766,"#aecdea","FEEDBACK","Voice output → FEEDBACK → external preamp → mixer, with External Input on"),
        (894,"#c5b7e9","STANDALONE FX","Synth output and meters → optional effects chain → audio device"),
    ):
        d.add(rect(90,y-48,2928,96,tint,12))
        d.text(135,y,heading,31,align="start")
        d.text(630,y,description,29,align="start")
    d.save("routing",(0,0,3108,1000),clearance=True)


def draw(seed,plugin_kit):
    placements,source=inputs()
    build_manifest(seed,placements)
    write_pack(source,placements)
    data=tomllib.loads((DESIGN/"controls.toml").read_text())
    index={c["id"]:c for c in data["controls"]}
    surfaces={}
    for c in data["controls"]:
        surfaces.setdefault(c["surface"],[]).append(c)
    dots,segs=stock_tables(plugin_kit)
    source_comparison(source,index,placements)
    for name,width,active in (("default",1380,"rail.global"),("compact",860,"rail.global"),
                              ("layout-3840",3840,"rail.global"),("collapsed",860,None),
                              ("static-upper",1380,None),("standalone",1380,"rail.fx")):
        d=Drawing(f"CA-72 Memphis Terraces / {name}")
        upper(d,index,placements,live=name!="static-upper",standalone=name=="standalone",dots=dots)
        height=925
        if name!="static-upper":
            rail(d,index,dots,effects=name=="standalone",active=active)
            if name=="collapsed":
                grip(d,index,collapse=True)
                height=1041
            else:
                lower_frame(d,page="global" if name!="standalone" else "wheels")
                lower_controls(d,surfaces,"wheels",dots,segs)
                lower_controls(d,surfaces,"global" if name!="standalone" else "fx",dots,segs)
                grip(d,index)
                height=1775
        d.save(name,(0,0,WIDTH,height),width,clearance=True)
    d=Drawing("CA-72 rails / plug-in above, standalone below")
    rail(d,index,dots,active="rail.keys")
    d.add('<g transform="translate(0 132)">')
    old_captions=d.captions.copy()
    rail(d,index,dots,effects=True,active="rail.fx")
    d.add("</g>")
    d.captions=old_captions+[(tag,(l,t+132,r,b+132)) for tag,(l,t,r,b) in d.captions[len(old_captions):]]
    d.save("rail",(0,925,WIDTH,248),clearance=True)
    for name in ("keys","lfo","macro","exp","arp","fx"):
        d=Drawing(f"CA-72 Memphis Terraces / {name}")
        rail(d,index,dots,effects=name=="fx",active=f"rail.{name}")
        lower_frame(d,page=name if name in ("keys","macro","lfo") else "wheels")
        lower_controls(d,surfaces,"macro" if name=="macro" else "wheels",dots,segs)
        lower_controls(d,surfaces,"keys" if name=="macro" else name,dots,segs)
        if name=="fx":
            lower_controls(d,surfaces,"fx_pins",dots,segs)
        grip(d,index)
        d.save(name,(0,925,WIDTH,850),clearance=True)
    for name in ("presets","preset_edit","lfo_menu","fx_browser","settings","settings_submenu",
                 "standalone_settings","notices","midi_list","parameter_menu","modulation_overlay"):
        d=Drawing(f"CA-72 Memphis Terraces / {name.replace('_',' ')}")
        rail(d,index,dots,effects=name.startswith(("fx","standalone")))
        overlays(d,surfaces,name,dots)
        d.save(name,(0,925,WIDTH,850),clearance=True)
    parts_study(index,dots,segs)
    routing_study()


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: draw.py SNAPSHOT_TOML PLUGIN_KIT_MATERIALS_LIB_RS")
    PROOFS.mkdir(exist_ok=True)
    draw(Path(sys.argv[1]),Path(sys.argv[2]))
