"""Lagos Sign Shop vector proposals in stock CA-72 drawing coordinates."""
import argparse
import base64
import collections
from functools import lru_cache
import math
from pathlib import Path
import re
import subprocess
import tomllib
from xml.sax.saxutils import escape

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

from source_replay import PANEL, PLUGIN, ROOT, body, rail_variant

W, H, TOP = 3108, 1775, 1041
CREAM, BLUE, RED = "#f4e8cc", "#233d9f", "#b82e26"
INK, WHITE, AMBER = "#202a39", "#fff6df", "#ffac5d"
STOCK = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
ITEMS = {c["id"]: c for c in STOCK}
SURFACES = collections.defaultdict(list)
for item in STOCK:
    SURFACES[item["surface"]].append(item)
ART = (PANEL / "art.rs").read_text()
RAIL = (PANEL / "strip.rs").read_text()
SPECS = tomllib.loads((PANEL.parent / "packs/official/layout.toml").read_text())
SIZES = (860, 1380, 3840)
FONT = TTFont(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf")
GLYPHS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()
UPEM = FONT["head"].unitsPerEm
DEFS = """
<linearGradient id="steel" x2=".32" y2="1">
 <stop stop-color="#fff6df"/><stop offset=".35" stop-color="#f6e9ce"/>
 <stop offset="1" stop-color="#ded3b9"/>
</linearGradient>
<linearGradient id="blue" x2=".3" y2="1">
 <stop stop-color="#3152bd"/><stop offset=".49" stop-color="#233d9f"/><stop offset="1" stop-color="#172b77"/>
</linearGradient>
<linearGradient id="red" x2=".3" y2="1">
 <stop stop-color="#d24432"/><stop offset=".48" stop-color="#b82e26"/><stop offset="1" stop-color="#8c2527"/>
</linearGradient>
<linearGradient id="nickel" x1="0" y1="0" x2=".68" y2="1">
 <stop stop-color="#f6eee0"/><stop offset=".26" stop-color="#a3a6a4"/>
 <stop offset=".54" stop-color="#515a62"/><stop offset=".82" stop-color="#777f82"/>
 <stop offset="1" stop-color="#d4c5a9"/>
</linearGradient>
<linearGradient id="cap" x1=".1" y1="0" x2=".7" y2="1">
 <stop stop-color="#535b64"/><stop offset=".39" stop-color="#343e45"/><stop offset="1" stop-color="#1b222b"/>
</linearGradient>
<linearGradient id="glass" x2="0" y2="1"><stop stop-color="#392821"/><stop offset=".22" stop-color="#17151a"/><stop offset="1" stop-color="#241c1b"/></linearGradient>
<linearGradient id="whitekey" x2="0" y2="1"><stop stop-color="#ddd0b8"/><stop offset=".25" stop-color="#f9efd8"/><stop offset="1" stop-color="#fff8e9"/></linearGradient>
<linearGradient id="shadow" x2="0" y2="1"><stop stop-color="#30303a" stop-opacity=".35"/><stop offset="1" stop-color="#30303a" stop-opacity="0"/></linearGradient>
<radialGradient id="lens" cx=".36" cy=".30" r=".76"><stop stop-color="#886c43"/><stop offset=".53" stop-color="#574129"/><stop offset="1" stop-color="#251f21"/></radialGradient>
<radialGradient id="lit" cx=".42" cy=".40" r=".63"><stop stop-color="#ffe8a4"/><stop offset=".46" stop-color="#f2a043"/><stop offset="1" stop-color="#a03526"/></radialGradient>
<pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r="1.12" fill="#61452f" opacity=".44"/></pattern>
"""
# Original broad brush lettering. Coordinates are deliberately shared with no external typeface.
BRUSH = {
    "&": "M8 11 2 4 Q-1 0 3 0 Q7 0 4.7 3.7 L1 6 Q-2 9 2 11 Q5 12 8 6",
    "A": "M0 11 4 0 8 11 M1.8 7 H6.7", "B": "M0 11 V0 H4 Q8 0 6.7 3.5 Q6 5 2 5 H4 Q9 5 7 9.5 Q6 11 0 11",
    "C": "M8 1.3 Q6 -1.1 2.8 1 Q0 3 0 7 Q0 11 4.6 11 Q7 11 8 9",
    "D": "M0 11 V0 H2 Q8 0 8 5 Q8 11 2 11 Z",
    "E": "M7 0 H0 V11 H7 M0 5.25 H5.6", "F": "M0 11 V0 H7 M0 5 H5.8",
    "G": "M8 1 Q6 -1 2.8 1 Q0 3 0 7 Q0 11 4.6 11 Q7 11 8 9 V6 H4.8",
    "H": "M0 0 V11 M8 0 V11 M0 5.2 H8", "I": "M2 0 H6 M4 0 V11 M2 11 H6",
    "J": "M7 0 V8 Q7 12 3 11 Q0 11 0 8", "K": "M0 0 V11 M7.6 0 0 6 8 11",
    "L": "M0 0 V11 H7", "M": "M0 11 V0 L4 6.9 8 0 V11", "N": "M0 11 V0 L8 11 V0",
    "O": "M4 0 Q0 0 0 5.7 Q0 11 4 11 Q8 11 8 5.4 Q8 0 4 0 Z",
    "P": "M0 11 V0 H3.9 Q8 0 7.7 3 Q7.6 5.8 3.6 5.8 H0",
    "Q": "M4 0 Q0 0 0 5.7 Q0 11 4 11 Q8 11 8 5.4 Q8 0 4 0 Z M5.3 8.4 8.4 11.5",
    "R": "M0 11 V0 H4 Q8 0 8 3 Q8 6 4 6 H0 M4 6 8 11",
    "S": "M7.7 1.4 Q5 -1 1.7 1 Q-1 3 1.3 4.3 L6.4 6.2 Q9 7.5 7.3 9.6 Q4.5 12.5 0 9.4",
    "T": "M0 0 H8 M4 0 V11", "U": "M0 0 V7.6 Q0 11 3.8 11 Q8 11 8 7.8 V0",
    "V": "M0 0 4 11 8 0", "W": "M0 0 1.8 11 4 4.4 6.2 11 8 0",
    "X": "M0 0 8 11 M8 0 0 11", "Y": "M0 0 4 6 8 0 M4 6 V11",
    "Z": "M0 0 H8 L0 11 H8",
}


@lru_cache
def outline(ch):
    glyph = GLYPHS[CMAP.get(ord(ch), CMAP[ord("?")])]
    path = SVGPathPen(GLYPHS)
    bounds = BoundsPen(GLYPHS)
    glyph.draw(path)
    glyph.draw(bounds)
    return path.getCommands(), bounds.bounds, glyph.width


@lru_cache
def run(text):
    paths, bounds = [], []
    advance = 0
    for ch in text:
        d, box, width = outline(ch)
        if box:
            paths.append(f'<path transform="translate({advance} 0)" d="{d}"/>')
            bounds.append((box[0] + advance, box[1], box[2] + advance, box[3]))
        advance += width
    return "".join(paths), tuple(f(box[i] for box in bounds) for i, f in enumerate((min,min,max,max)))


class Drawing:
    def __init__(self, height=H):
        self.height = height
        self.parts = []
        self.ink = []
        self.ids = []

    def add(self, xml):
        self.parts.append(xml)

    def rect(self, x, y, w, h, color, attrs=""):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{color}" {attrs}/>')

    def path(self, d, fill="none", stroke="none", width=1, attrs=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:g}" {attrs}/>')

    def circle(self, x, y, r, fill, attrs=""):
        self.add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" {attrs}/>')

    def text(self, text, x, y, cap=24, color=INK, *, anchor="center", max_width=10000, audit=True):
        paths, (l, b, r, t) = run(text)
        s = cap / outline("H")[1][3]
        sx = min(s, max_width / (r-l))
        dx = x - (l if anchor == "left" else (l+r)/2) * sx
        dy = y + (b+t)/2 * s
        self.add(f'<g aria-label="{escape(text, {chr(34): "&quot;"})}" fill="{color}" transform="translate({dx:g} {dy:g}) scale({sx:g} {-s:g})">{paths}</g>')
        box = (dx + l*sx, dy - t*s, dx + r*sx, dy - b*s)
        if audit:
            self.ink.append((text, box, cap))
        return box

    def brush(self, word, x, y, height, color=WHITE):
        s = height / 11
        for i, ch in enumerate(word):
            if ch == " ":
                continue
            self.add(f'<g transform="translate({x+i*11.2*s:g} {y+(i%3-1)*.8:g}) scale({s:g}) skewX(-9)">')
            self.path(BRUSH[ch], stroke=color, width=2.30, attrs='stroke-linecap="square" stroke-linejoin="round"')
            self.add("</g>")

    def band(self, x, y, w, h, word, color="blue", cap=31):
        self.path(f"M{x} {y+3} Q{x+w*.38:g} {y-2} {x+w:g} {y+1} l-3 {h-3} "
                  f"Q{x+w*.55:g} {y+h+2} {x+2} {y+h} Z", f"url(#{color})")
        self.path(f"M{x+4} {y+h-5} Q{x+w*.7:g} {y+h-8} {x+w-4:g} {y+h-5}",
                  stroke=WHITE, width=1.6, attrs='opacity=".36"')
        self.brush(word, x+18, y+(h-cap)/2, cap)

    def arrow(self, path, color=BLUE):
        self.path(path, stroke=color, width=7, attrs='stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arrow)"')

    def cover_ink(self, box):
        l,t,r,b=box
        self.ink=[(label,ink,cap) for label,ink,cap in self.ink
                  if not (ink[0]<r and ink[2]>l and ink[1]<b and ink[3]>t)]

    def svg(self, width, name):
        height = round(self.height * width / W)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                f'viewBox="0 0 {W} {self.height}" preserveAspectRatio="none"><title>{name}</title>'
                f'<defs>{DEFS}<marker id="arrow" viewBox="0 0 12 12" refX="10" refY="6" '
                'markerWidth="2.8" markerHeight="2.8" orient="auto-start-reverse">'
                '<path d="M0 0 12 6 0 12 3 6Z" fill="context-stroke"/></marker></defs>'
                + "".join(self.parts) + "</svg>")


def rect(d, box, color, attrs=""):
    l,t,r,b = box
    d.rect(l,t,r-l,b-t,color,attrs)


def inset(box, x, y=None):
    l,t,r,b = box
    y = x if y is None else y
    return (l+x,t+y,r-x,b-y)


def art_crop(d, name, box):
    data = (PANEL.parent / "assets/worn" / (name + ".png")).read_bytes()
    l,t,r,b = box
    d.add(f'<image href="data:image/png;base64,{base64.b64encode(data).decode()}" x="{l}" y="{t}" width="{r-l}" height="{b-t}" preserveAspectRatio="none"/>')


def screw(d, x, y, r=7):
    d.circle(x+1,y+1,r+1,"#837d76")
    d.circle(x,y,r,"url(#nickel)")
    d.path(f"M{x-r*.55:g} {y+2:g} l{r*1.12:g} -4", stroke=INK,width=2)


def knob(d, x,y,r, *, selector=False, angle=None):
    d.circle(x+4,y+6,r+2,"#3030392b")
    d.circle(x,y,r,"url(#cap)", 'stroke="#141923" stroke-width="2"')
    if selector:
        d.circle(x,y,r-6,"#121923")
        d.circle(x,y,r-12,"url(#cap)")
    else:
        for i in range(32):
            a = i * math.tau / 32
            ux,uy = math.cos(a),math.sin(a)
            d.path(f"M{x+ux*(r-8):g} {y+uy*(r-8):g} L{x+ux*(r-2):g} {y+uy*(r-2):g}",
                   stroke="#767b7e" if i>=16 else "#161e29", width=1.8)
        d.circle(x,y,r*.71,"url(#cap)", 'stroke="#899195" stroke-width="1"')
    if angle is not None:
        d.add(f'<g transform="translate({x} {y}) rotate({angle})">')
        if selector:
            d.path(f"M-7 8 -5 {-r+14:g} 0 {-r+5:g} 5 {-r+14:g} 7 8Z", WHITE)
        else:
            d.rect(-3,-r*.72,6,r*.31,WHITE,'rx="2"')
        d.add("</g>")


def button(d, box, caption="", *, fill="url(#cap)", pressed=False, focus=False, cap=23):
    l,t,r,b=box
    rect(d,box,"#272934",'rx="6"')
    rect(d,(l+3,t+3,r-3,b-3),"#52515a",'rx="5"')
    face = (l+5,t+(8 if pressed else 4),r-5,b-(4 if pressed else 8))
    rect(d,face,fill,'rx="4"' + (' stroke="#ffb676" stroke-width="3"' if focus else ''))
    if caption:
        d.text(caption, (l+r)/2, (face[1]+face[3])/2, cap, WHITE, max_width=r-l-18)


def rocker(d, box, *, color=BLUE, pressed=False):
    l,t,r,b=box
    rect(d,box,"#242630",'rx="6"')
    inner = inset(box,5)
    rect(d,inner,color,'rx="4"')
    if r-l > b-t:
        hinge = l+(r-l)*(.64 if pressed else .52)
        rect(d,(l+5,t+5,hinge,b-5),"#ffffff20",'rx="4"')
        rect(d,(hinge,t+5,r-5,b-5),"#171f352e",'rx="4"')
    else:
        hinge = t+(b-t)*(.64 if pressed else .52)
        rect(d,(l+5,t+5,r-5,hinge),"#ffffff20",'rx="4"')
        rect(d,(l+5,hinge,r-5,b-5),"#171f352e",'rx="4"')


def jack(d,x,y,r, *, inert=False, hex_nut=True):
    if inert:
        d.add('<g opacity=".5">')
    if hex_nut:
        pts = " ".join(f"{x+r*math.cos(n*math.pi/3):g},{y+r*math.sin(n*math.pi/3):g}" for n in range(6))
        d.add(f'<polygon points="{pts}" fill="url(#nickel)" stroke="#2c343b" stroke-width="2"/>')
    else:
        d.circle(x,y,r,"url(#nickel)")
    d.circle(x,y,r*.53,"#313036")
    d.circle(x,y,r*.35,"#0f1118")
    if inert:
        d.add("</g>")


def toggle(d,x,y,across=False,direction=0):
    d.add(f'<g transform="translate({x} {y}) rotate({90 if across else 0})">')
    d.circle(2,3,23,"#34344233")
    d.circle(0,0,23,"url(#nickel)",'stroke="#3c4254" stroke-width="2"')
    d.circle(0,0,11,"#30313c")
    d.path(f"M-7 1 L-5 {direction*30-12} Q0 {direction*30-19} 5 {direction*30-12} L7 1Z","url(#nickel)","#41464d",1.2)
    d.add("</g>")


def lamp(d,x,y,r,level=0):
    d.circle(x,y,r,"#34353e")
    d.circle(x,y,r*.82,"url(#nickel)")
    d.circle(x,y,r*.67,"url(#lens)")
    if level:
        d.circle(x,y,r*.66,"url(#lit)",f'opacity="{level:g}"')
    d.circle(x-r*.18,y-r*.24,r*.09,WHITE,'opacity=".48"')


def glass(d, box, *, grid=False):
    rect(d,box,"#595760",'rx="8"')
    rect(d,inset(box,3),"url(#glass)",'rx="6"')
    if grid:
        rect(d,inset(box,7),"url(#dots)",'rx="3"')
    l,t,r,b=box
    d.path(f"M{l+9:g} {t+8:g}H{r-9:g}",stroke="#dab487",width=1,attrs='opacity=".35"')


def dot(d, text, x, y, pitch=5, anchor="center", color=AMBER):
    dots = [(i*6+col,row) for i,ch in enumerate(text) for row,bits in enumerate(DOT[ch])
            for col in range(5) if bits & (1 << (4-col))]
    if not dots:
        return
    xs,ys=zip(*dots)
    ox=x-(min(xs) if anchor=="left" else (min(xs)+max(xs))/2)*pitch
    oy=y-(min(ys)+max(ys))/2*pitch
    for a,b in dots:
        d.circle(ox+a*pitch,oy+b*pitch,pitch*.36,color)
    rr=pitch*.36
    d.ink.append((text,(ox+min(xs)*pitch-rr,oy+min(ys)*pitch-rr,ox+max(xs)*pitch+rr,oy+max(ys)*pitch+rr),pitch*6.72))


def seven(d, box, value="", cells=3, scale=1.0):
    l,t,r,b=box
    pitch,height=44*scale,84*.64*scale
    cw,th=pitch*.68,pitch*.19
    hx=th/2+1.3*scale
    y1,y2=th/2+1.2*scale,height/2-1.2*scale
    y3,y4=height/2+1.2*scale,height-th/2-1.2*scale
    segs=dict(a=(hx,0,cw-2*hx,th),g=(hx,height/2-th/2,cw-2*hx,th),d=(hx,height-th,cw-2*hx,th),
              f=(0,y1,th,y2-y1),b=(cw-th,y1,th,y2-y1),e=(0,y3,th,y4-y3),c=(cw-th,y3,th,y4-y3))
    shown=re.findall(r"[^.]\.?",value.rjust(cells))[-cells:]
    shown=[" "]*(cells-len(shown))+shown
    for i,ch in enumerate(shown):
        x=r-12*scale-pitch*(cells-i)+(pitch-cw)/2
        d.add(f'<g transform="translate({x:g} {(t+b-height)/2:g}) skewX(-7)">')
        for k,(a,v,w,h) in segs.items():
            d.rect(a,v,w,h,AMBER,f'rx="{th/2:g}"' + ('' if k in SEG.get(ch[0],"") else ' opacity=".05"'))
        d.circle(cw+4.5*scale,height-3*scale,th*.55,AMBER,'' if ch.endswith(".") else 'opacity=".05"')
        d.add("</g>")


def load_glyphs(kit):
    src = kit.read_text()
    ascii_data = body(src,"const ASCII:", "const DESCENDING:")
    rows = re.findall(r"(?m)^\s*\[((?:0x[0-9A-Fa-f]{2},? ?){7})\],",ascii_data)
    assert len(rows)==95
    dots=collections.defaultdict(lambda: [0x0E,0x11,0x01,0x02,0x04,0,0x04])
    dots.update({chr(i+32):[int(n,16) for n in row.split(", ")] for i,row in enumerate(rows)})
    for ch,row in re.findall(r"\('([a-z])', \[([^]]+)\]\)",body(src,"const DESCENDING:", "const MORE:")):
        dots[ch]=[int(n,16) for n in row.split(", ")]
    for ch,row in re.findall(r"\('\\u\{([0-9a-f]+)\}', \[([^]]+)\]\)",body(src,"const MORE:", "fn plain(")):
        dots[chr(int(ch,16))]=[int(n,16) for n in row.split(", ")]
    for ch, name in (("★","STAR"),("☆","HOLLOW"),("▲","UP"),("▼","DOWN")):
        match=re.search(rf"const {name}: \[u8; 7\] = \[([^]]+)\]",(PANEL/"presets.rs").read_text())
        if match:
            dots[ch]=[int(n.strip(),0) for n in match[1].split(",") if n.strip()]
    dots["−"]=dots["-"]
    return dots


def name(item):
    return item["label"].upper()


def mark_dial(d,x,y,item,*,continuous=False):
    ident=item["id"]
    if item["kind"]=="selector":
        if ident.endswith("_range"):
            legends=("LO","32'","16'","8'","4'","2'")
        elif ident.endswith("_waveform") and ident.startswith("osc"):
            third=ident.startswith("osc3")
            second="REVERSE_SHARK" if third and continuous else "REVERSE" if third else "SHARK"
            legends=("TRIANGLE",second,"REVERSE" if third and continuous else "SAWTOOTH","SQUARE","WIDE","NARROW")
        elif ident=="filter_mode":
            legends=("", "LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH", "")
        elif ident=="filter_poles":
            legends=("", "1", "2", "3", "4", "")
        else:
            legends=()
    else:
        legends=()
    scale=.75 if ident in {"filter_mode","filter_poles"} else 1.0
    radius=70*scale if legends else 72 if "frequency" not in ident else 80
    if continuous and ident.endswith("_waveform"):
        d.path(f"M{x-65:g} {y-7:g} A66 66 0 0 1 {x+65:g} {y+7:g}",stroke=BLUE,width=1.8)
    count=len(legends) or 11
    for i in range(count):
        if legends and not legends[i]:
            continue
        a=math.radians(SIX[i] if legends else -130+i*26)
        ux,uy=math.sin(a),-math.cos(a)
        inside=radius-6 if legends or i%5==0 else radius-3
        d.path(f"M{x+ux*inside:g} {y+uy*inside:g} L{x+ux*radius:g} {y+uy*radius:g}",
               stroke=BLUE,width=2.4 if legends else 1.7)
        if legends:
            u,v=x+ux*(89*scale+5),y+uy*(89*scale+5)
            key=legends[i]
            if key in WAVES:
                d.path(WAVES[key],stroke=INK,width=2.7,attrs=f'transform="translate({u:g} {v:g}) scale(.78)"')
            else:
                d.text(key,u,v,13,BLUE)


def scaled_body(item, max_w, max_h):
    x,y=item["pos"]
    l,t,r,b=item["hit"]
    w,h=min(max_w,r-l-3),min(max_h,b-t-3)
    return (x-w/2,y-h/2,x+w/2,y+h/2)


def hardware(d,c, label=None, *, live=False, pressed=False, state="", caption=True):
    ident, kind = c["id"], c["kind"]
    x,y=c["pos"]
    l,t,r,b=c["hit"]
    label = name(c) if label is None else label
    d.ids.append(ident)
    if kind in {"knob","selector"}:
        rr = min(65 if "frequency" in ident else 42 if ident in {"filter_mode","filter_poles"} else 54, (r-l)/2-6)
        if c["surface"]=="upper":
            mark_dial(d,x,y,c,continuous=state=="continuous")
        angle = (SIX[0] if state=="lo" else SIX[3] if kind=="selector" else -47) if live else None
        knob(d,x,y,rr,selector=kind=="selector",angle=angle)
        if caption:
            d.text(label,x,y+rr+31,23,max_width=112 if ident=="contour_amount" else 175)
    elif kind=="switch":
        rocker(d,scaled_body(c,114,115),color=RED if any(s in ident for s in ("mod","keyboard","osc3_control")) else BLUE,pressed=pressed)
        if caption:
            d.text(label,x,b+18,22,max_width=168)
    elif kind=="toggle":
        toggle(d,x,y,ident=="note_priority",1 if pressed else 0)
        if caption:
            d.text(label,x,b+44,21,max_width=168)
    elif kind=="jack":
        inert = "inactive" in c["states"]
        jack(d,x,y,min((r-l)/2,26),inert=inert,hex_nut=ident!="phones")
        if caption:
            d.text(label,x,b+22,21,max_width=160)
    elif kind=="lamp":
        lamp(d,x,y,min((r-l)/2-2,27),float(live)*.8)
        if caption and not ident.startswith("velocity_lamp"):
            d.text(label,x,b+16,19,max_width=144)
    elif kind=="wheel":
        box=scaled_body(c,112,203)
        rect(d,box,"#303138",'rx="13"')
        rect(d,inset(box,10,8),"url(#cap)",'rx="18" stroke="#77838b"')
        for h in range(8):
            d.path(f"M{x-35:g} {y-66+h*19:g}h70",stroke="#8b8b88",width=2)
        if caption:
            d.text(label,x,1721,19,max_width=105)
    elif kind in {"button","tab"}:
        button(d,inset(c["hit"],2),label if caption else "",pressed=pressed,focus=state=="focus",
               fill="url(#blue)" if state=="selected" else "url(#cap)",cap=22)
    elif kind in {"display","field"}:
        is_number=ident.endswith(".readout") or (c["surface"]=="global" and ident!="global.voice_field")
        glass(d,c["hit"], grid=not is_number and not ident.endswith(".scope") and ident!="global.voice_field")
        if is_number:
            seven(d,c["hit"],state,4 if c["surface"]=="exp" else 3,.68 if c["surface"]=="exp" else 1)
        elif state:
            dot(d,state,x,y,min(5.4,(b-t)/8.4,(r-l)/(max(len(state),1)*6+2)))
        if caption:
            d.text(label,x,t-20,21,max_width=min(280,r-l+30))
    elif kind=="grip":
        d.path(f"M{r-47:g} {b-13:g}l30 -30 M{r-35:g} {b-13:g}l18 -18 M{r-23:g} {b-13:g}l6 -6",
               stroke=BLUE,width=3,attrs='stroke-linecap="round"')
    else:
        raise ValueError(ident)

UPPER_LABELS = {
    "osc_mod":"OSC MOD", "mod_mix":"MOD MIX",
    "osc1_range":"RANGE", "osc2_range":"RANGE", "osc3_range":"RANGE",
    "osc1_waveform":"WAVEFORM", "osc2_waveform":"WAVEFORM", "osc3_waveform":"WAVEFORM",
    "osc2_frequency":"FREQUENCY", "osc3_frequency":"FREQUENCY",
    "osc2_timed":"TIMED", "osc3_timed":"TIMED",
    "osc1_shape_mod":"MOD", "osc2_shape_mod":"MOD", "osc3_shape_mod":"MOD",
    "osc1_volume":"OSC 1 LEVEL", "osc2_volume":"OSC 2 LEVEL", "osc3_volume":"OSC 3 LEVEL",
    "osc1_on":"OSC 1 ON", "osc2_on":"OSC 2 ON", "osc3_on":"OSC 3 ON",
    "osc3_control":"OSC 3 CONTROL", "ext_volume":"EXT INPUT", "ext_on":"EXT ON",
    "noise_volume":"NOISE LEVEL", "noise_type":"NOISE TYPE", "noise_on":"NOISE ON",
    "filter_mode":"MODE", "filter_poles":"POLES", "filter_mod":"FILTER MOD",
    "keyboard_control_1":"KEY CONTROL 1","keyboard_control_2":"KEY CONTROL 2",
    "cutoff":"CUTOFF","contour_amount":"CONTOUR",
    "filter_attack":"ATTACK", "filter_decay":"DECAY", "filter_sustain":"SUSTAIN",
    "loudness_attack":"ATTACK", "loudness_decay":"DECAY", "loudness_sustain":"SUSTAIN",
    "volume":"VOLUME", "main_output":"MAIN OUTPUT", "feedback":"FEEDBACK",
    "power":"POWER", "power_lamp":"", "quality":"QUALITY",
}


def upper(d, *, parts=True, live=False, mod=False, quality="", standalone=False):
    d.rect(0,0,W,925,"url(#steel)")
    d.rect(0,0,W,129,"url(#blue)")
    d.rect(0,126,W,4,RED)
    d.rect(0,0,15,925,"url(#nickel)")
    d.rect(W-15,0,15,925,"url(#nickel)")
    for x,y,r in SPECS["fixtures"]["screws"]:
        screw(d,x,y+130,r)
    d.text("CA-72",2708,58,53,WHITE)
    d.brush("LAGOS SIGN SHOP", 917, 41, 49)
    if standalone:
        standalone_corner(d, live)
    for x,y,width,caption,color in (
        (38,143,433,"CONTROLLERS","red"),
        (499,143,610,"OSCILLATORS","blue"),
        (1136,143,660,"MIXER","red"),
        (1821,143,711,"FILTER","blue"),
        (2012,591,522,"AMPLIFIER","red"),
        (2564,143,504,"OUTPUT","blue"),
    ):
        d.band(x,y,width,42 if caption=="AMPLIFIER" else 52,caption,color,24 if caption in {"OSCILLATORS","AMPLIFIER"} else 29)
    d.path("M1122 220V812 M1810 220V844 M2551 222V846 M466 219V347 M466 454V632",
           stroke="#735e53",width=2.4,attrs='opacity=".4"')
    # The top crossings and the return are the only fixed circuit lines.
    d.arrow("M1107 169H1130",BLUE)
    d.arrow("M1795 169H1816",RED)
    d.arrow("M2525 168H2544V598H2534",BLUE)
    d.arrow("M2533 624H2590V425H2730",RED)
    d.text("VOICE SUM",2736,425,18,RED,anchor="left")
    d.path("M2971 426H2940",stroke=RED,width=3)
    d.arrow("M2690 807V860H1510V426H1544",BLUE)
    # The return belongs to the voice, ahead of the sum/main gain.
    d.text("VOICE FEEDBACK TO EXT INPUT",2166,885,24,BLUE)
    d.text("LOUDNESS CONTOUR",2284,835,20,RED)
    d.text("FILTER CONTOUR",2290,169,22,WHITE)
    d.text("WHITE",1765,530,15,BLUE)
    d.text("PINK",1765,706,15,RED)
    d.text("LO",2992,461,17,BLUE)
    d.text("HI",3039,461,17,BLUE)
    d.text("ULTRA",3022,314,17,RED)
    d.text("OSC 1",820,273,26,BLUE)
    d.text("OSC 2",820,402,25,BLUE)
    d.text("OSC 3",820,614,24,BLUE)
    for c in SURFACES["upper"]:
        ident=c["id"]
        label=UPPER_LABELS.get(ident,name(c))
        keyed=ident.endswith(("_shape_mod","_timed"))
        if keyed and not mod:
            continue
        if parts and keyed:
            x,y=c["pos"]
            d.ids.append(ident)
            button(d,(x-30,y-12,x+30,y+12),fill="#b67938" if ident=="osc3_timed" else "url(#cap)",
                   pressed=ident=="osc3_timed")
            if ident.endswith("_timed"):
                note_sign(d,x+39,y)
            else:
                d.text("MOD",x+39,y,17,BLUE,anchor="left")
            continue
        if ident=="quality_indicator":
            if parts:
                quality_art(d,*c["pos"],mode=quality)
                d.ids.append(ident)
            continue
        if parts:
            if ident=="osc3_control" and mod:
                d.add('<g opacity=".5">')
            hardware(d,c,label,live=live and c["kind"]!="lamp",
                     caption=bool(label) and ident not in {"osc2_range","osc3_range","osc2_frequency","osc3_frequency","osc3_control","noise_type","filter_attack","filter_decay","filter_sustain","osc1_waveform","osc2_waveform","osc3_waveform"},
                     state="continuous" if mod and ident.endswith("_waveform") else "lo" if mod and ident.endswith("_range") else "")
            if ident=="osc3_control" and mod:
                d.add("</g>")
        elif c["kind"] in {"knob","selector"}:
            mark_dial(d,*c["pos"],c)
            x,y=c["pos"]
            if ident not in {"osc2_range","osc3_range","osc2_frequency","osc3_frequency","filter_attack","filter_decay","filter_sustain","osc1_waveform","osc2_waveform","osc3_waveform"}:
                d.text(label,x,y+85,23,max_width=112 if ident=="contour_amount" else 175)
        elif c["kind"] in {"lamp","switch","toggle","jack"} and label and ident not in {"osc3_control","noise_type"}:
            # Fixed plate ink. Button-cap ink is painted by its own part.
            x,y=c["pos"]
            d.text(label,x,c["hit"][3]+(22 if c["kind"]=="jack" else 16 if c["kind"]=="lamp" else 44 if c["kind"]=="toggle" else 18),
                   21,max_width=168)
    for x,label in ((2080,"ATTACK"),(2281,"DECAY"),(2483,"SUSTAIN")):
        d.text(label,x,566,20)
    d.text("FREQ",852,169,22,WHITE)
    d.text("WAVEFORM",1010,169,22,WHITE)
    d.text("OSC / NOISE / EXT",1612,169,21,WHITE)
    d.text("OSC 3 CONTROL",332,735,20,INK,max_width=188)



def note_sign(d,x,y):
    f=TTFont(ROOT/"third_party/gnu-freefont/FreeSerif-notes.otf")
    gs=f.getGlyphSet()
    path,bounds=SVGPathPen(gs),BoundsPen(gs)
    glyph=gs[f.getBestCmap()[0x1D15F]]
    glyph.draw(path)
    glyph.draw(bounds)
    l,b,_,t=bounds.bounds
    k=.048
    d.path(path.getCommands(),INK,INK,.45/k,attrs=f'transform="translate({x-l*k:g} {y+(b+t)/2*k:g}) scale({k} {-k})"')



def standalone_corner(d, live):
    d.band(45,38,200,52,"TEMPO","red",27)
    c=ITEMS["standalone.tempo"]
    d.ids.append(c["id"])
    glass(d,c["hit"],grid=True)
    if live:
        dot(d,"120 BPM",*c["pos"],5)
    for label in ("TYPING","MIDI","PANIC"):
        c=ITEMS[f"standalone.{label.lower()}"]
        d.ids.append(c["id"])
        b=inset(c["hit"],4,6)
        if label=="TYPING":
            button(d,b)
            x,y=c["pos"]
            d.rect(x-22,y-13,44,26,"none",'rx="3" stroke="#f9ebd1" stroke-width="2"')
            for i in range(5):
                for j in range(2):
                    d.rect(x-16+i*7,y-8+j*6,4,3,WHITE)
            d.rect(x-10,y+5,20,3,WHITE)
        else:
            button(d,b,label)


def quality_art(d,x,y,mode=""):
    box=(x-56,y-45,x+56,y+45)
    rect(d,box,"#34313b",'rx="9"')
    rect(d,inset(box,5),"url(#nickel)",'rx="6"')
    rect(d,inset(box,11),"#221d23",'rx="6"')
    if mode=="HIDDEN":
        rect(d,inset(box,5),"url(#steel)",'rx="6"')
    elif mode=="LO":
        art_crop(d,"hamster-wheel",inset(box,12))
        art_crop(d,"hamster-asleep",inset(box,14))
    elif mode=="HI":
        art_crop(d,"ultra-lens-on",inset(box,11))
    elif mode=="ULTRA":
        art_crop(d,"tesla-lens-on",inset(box,11))
    else:
        rect(d,inset(box,12),"url(#glass)",'rx="5"')


def rail(d, *, fx=False, active="", live=False):
    d.rect(0,925,W,116,"url(#blue)")
    d.rect(15,933,W-30,2,"#c9b798")
    d.rect(15,1029,W-30,2,"#c9b798")
    d.rect(0,925,15,116,"url(#nickel)")
    d.rect(W-15,925,15,116,"url(#nickel)")
    for key,x,w in rail_variant(RAIL,"effects" if fx else "plugin"):
        d.ids.append(f"rail.{key}")
        cap="" if key in ("prev","next","star","settings") else key.upper()
        button(d,(x-w/2,949,x+w/2,1011),cap,
               fill="url(#red)" if key==active else "url(#cap)",
               cap=21)
        if key in {"prev","next"}:
            sign=-1 if key=="prev" else 1
            d.path(f"M{x-6*sign:g} 967l{13*sign} 11l{-13*sign} 11",stroke=WHITE,width=4)
        elif key=="star":
            dot(d,"★",x,978,4)
        elif key=="settings":
            ring=" ".join(f"{x+(15 if i%4 in (1,2) else 11)*math.cos(i*math.tau/32):g},"
                          f"{978+(15 if i%4 in (1,2) else 11)*math.sin(i*math.tau/32):g}" for i in range(32))
            d.add(f'<polygon points="{ring}" fill="{WHITE}"/>')
            d.circle(x,978,5,"#343e45")
    d.ids.append("rail.name")
    box=(262,955,1844 if fx else 1944,1005)
    glass(d,box,grid=True)
    if live:
        dot(d,"Init",301,980,5,anchor="left")


def lower_panel(d):
    d.rect(0,TOP,W,H-TOP,"url(#steel)")
    d.rect(0,TOP,15,H-TOP,"url(#nickel)")
    d.rect(W-15,TOP,15,H-TOP,"url(#nickel)")
    d.rect(15,TOP, W-30,12,"url(#shadow)")
    d.path("M370 1043V1762",stroke="#9b8f76",width=3)
    d.path("M15 1762H3093",stroke="#9b8f76",width=3)
    hardware(d,ITEMS["resize_grip"])


def left_hand(d, macro=False, live=False):
    if macro:
        for c in SURFACES["macro"]:
            hardware(d,c,caption=False,live=live,
                     state=f"MACRO {c['id'][5]}" if c["kind"]=="display" and live else "")
        return
    for c in SURFACES["wheels"]:
        ident = c["id"]
        hardware(d,c,live=False,caption=ident in {"pitch_wheel","mod_wheel"},
                 label={"pitch_wheel":"PITCH","mod_wheel":"MODULATION"}.get(ident))
    for label, yy in (("PRIORITY",1098),("RETRIGGER",1188),("GLIDE",1268),("DECAY",1348),
                      ("VELOCITY",1411)):
        d.text(label,158 if label=="RETRIGGER" else 163,yy,19,max_width=90 if label=="RETRIGGER" else 103)
    d.text("ON",258,1301,15,RED)
    d.text("ON",258,1381,15,RED)


def page_global(d,live):
    for x0,x1,label in ((396,960,"VOICES"),(991,2348,"STEREO"),(2389,3056,"OUTPUT")):
        d.band(x0,1059,x1-x0,54,label,cap=28)
    for c in SURFACES["global"]:
        ident=c["id"]
        hardware(d,c,caption=c["kind"] in {"tab","knob"},live=live,
                 state=("4" if ident=="global.voices" else "0.0") if live and c["kind"]=="display" and ident!="global.voice_field" else "")
    if live:
        x,y=ITEMS["global.voice_field"]["pos"]
        for i in range(5):
            d.circle(x+(i-2)*101,y+math.sin(i*2)*24,7,AMBER)


def page_keys(d,live, pressed=()):
    bed=[c for c in SURFACES["keys"] if c["id"].startswith("key.")]
    white=sorted([c for c in bed if c["kind"]=="white_key"],key=lambda c:c["pos"][0])
    black=sorted([c for c in bed if c["kind"]=="black_key"],key=lambda c:c["pos"][0])
    rect(d,(403,1110,3049,1740),"#272c38",'rx="8"')
    d.band(426,1054,499,48,"KEYBOARD",cap=27)
    for c in white:
        l,t,r,b=c["hit"]
        near=[k for k in black if k["hit"][2]>l and k["hit"][0]<r]
        sl=max((k["hit"][2]+3 for k in near if k["pos"][0] < (l+r)/2),default=l)
        sr=min((k["hit"][0]-3 for k in near if k["pos"][0] >= (l+r)/2),default=r)
        n=near[0]["hit"][3]+5 if near else t+405
        end=b-10 if c["id"] in pressed else b
        d.path(f"M{sl:g} {t:g}H{sr:g}V{n:g}H{r:g}V{end-8:g}q0 8 -5 8H{l+5:g}q-5 0 -5 -8V{n:g}H{sl:g}Z",
               "url(#whitekey)","#b2a48e",1)
        d.path(f"M{l+3:g} {end-8:g}H{r-3:g}",stroke="#c2ad8d",width=5)
        d.ids.append(c["id"])
    for c in black:
        l,t,r,b=c["hit"]
        dy=11 if c["id"] in pressed else 0
        d.path(f"M{l:g} {t:g}H{r:g}V{b+dy-13:g}L{r-7:g} {b+dy:g}H{l+7:g}L{l:g} {b+dy-13:g}Z",
               "url(#cap)","#0d1520",1)
        d.path(f"M{l+5:g} {t+5:g}H{r-5:g}V{b+dy-18:g}H{l+5:g}Z","none","#788088",1.6)
        d.ids.append(c["id"])
    for c in SURFACES["keys"]:
        if c["id"].startswith("octave_"):
            hardware(d,c,"+" if c["id"]=="octave_up" else "−")
        elif c["id"]=="keyboard_range":
            hardware(d,c,caption=False,state="F2 - C6" if live else "")


def page_lfo(d,live):
    lfo_labels={"on":"ON","timed":"TIMED","mono":"MONO","polarity":"BI / UNI","mode":"MODE",
                "waveform":"WAVEFORM","modulates":"MODULATES","scope":"","level":"LEVEL / OUT"}
    for i in range(4):
        cx=370+(i+.5)*677.5
        if i:
            d.path(f"M{cx-338.75:g} 1056V1752",stroke="#a39882",width=2)
        d.band(cx-314,1706,150,44,"LFO",cap=21)
        d.text(str(i+1),cx-201,1728,21,WHITE)
    for c in SURFACES["lfo"]:
        ident=c["id"]
        suffix=ident[5:]
        label=lfo_labels.get(suffix,suffix.upper())
        hardware(d,c,label,caption=bool(label) and suffix not in {"modulates","mode","fade","rate"},live=live,
                 state="CUTOFF" if live and suffix=="modulates" else "")
        if suffix in {"fade","rate"}:
            x,y=c["pos"]
            d.text(label,x,y+76,23)
        if suffix=="mode":
            d.text("MODE",936.75+(int(ident[3])-1)*677.5,1097,19,BLUE)
        if live and suffix=="scope":
            x,y=c["pos"]
            d.path(f"M{x-190:g} {y:g} q47 -55 95 0 t95 0 t95 0 t95 0",stroke=AMBER,width=3.2)


def page_exp(d,live):
    for x,w,label in ((410,850,"PRESSURE"),(1302,850,"TIMBRE"),(2194,848,"VELOCITY")):
        d.band(x,1058,w,58,label,"blue",29)
    for c in SURFACES["exp"]:
        ident=c["id"]
        caption=not ident.endswith(".readout")
        hardware(d,c,caption=caption,live=live,
                 state=("0" if ident.endswith(".readout") else "MPE") if live and c["kind"]=="display" else "")


def overlay_arp(d,live):
    d.rect(372,TOP,2708,265,"url(#steel)")
    d.rect(372,1301,2708,10,"url(#shadow)")
    d.band(412,1061,680,52,"ARPEGGIATOR","red",27)
    for c in SURFACES["arp"]:
        hardware(d,c,caption=not c["id"].endswith(".readout"),live=live,
                 state="16t" if live and c["id"]=="arp_rate.readout" else "")


def overlay_fx(d,live=False, variant=""):
    depth=370 if variant else 170
    d.rect(372,TOP,2708,depth,"url(#steel)")
    d.rect(372,TOP+depth,2708,10,"url(#shadow)")
    labels=("DELAY","CHORUS","REVERB","COMPRESSOR")
    for c in SURFACES["fx"]:
        ident=c["id"]
        idx=int(ident[7])-1 if ident.startswith("fx.slot") else -1
        hardware(d,c,"ON" if ident.endswith(".on") else "LOCK" if idx<0 else "",
                 caption=c["kind"]!="display",state=labels[idx] if variant and c["kind"]=="display" else "")
        if c["kind"]=="display":
            d.text(f"FX {idx+1}",c["pos"][0],1070,22,BLUE)
    if variant:
        for c in SURFACES["fx_pins"]:
            ident=c["id"]
            pin=int(ident[12])
            if pin==1:
                hardware(d,c, "⌄" if ident.endswith(".menu") else "",
                         caption=ident.endswith(".menu"),live=True,
                         state="MIX" if ident.endswith(".value") else "")
            elif pin==2 and not ident.endswith(".menu") and c["kind"]=="field":
                hardware(d,c,caption=False,state="+ PIN")
            elif c["kind"]=="field":
                hardware(d,c,caption=False)


def overlay_presets(d,variant):
    d.rect(15,TOP,W-30,H-TOP,"url(#steel)")
    for x,w,n in ((63,687,"FIND"),(814,1476,"PRESETS"),(2354,678,"PRESET")):
        d.band(x,1050,w if n!="PRESET" else 496,46,n,cap=25)
    for box in ((63,1092,750,1139),(63,1151,750,1748),(814,1092,2290,1748),(2354,1285,3032,1748)):
        glass(d,box,grid=True)
    for c in SURFACES["presets"]:
        ident=c["id"]
        if c["kind"]=="field" or ident=="presets.update":
            continue
        if c["kind"]=="tab":
            if variant!="midi":
                d.ids.append(ident)
                dot(d,name(c),*c["pos"],4)
        else:
            hardware(d,c)
    if variant=="midi":
        dot(d,"RESERVED CONTROLLERS",90,1197,4.2,anchor="left")
        dot(d,"CC 1    MOD WHEEL",97,1252,4.2,anchor="left")
        for i,value in enumerate(("CUTOFF               CC 74                  REMOVE",
                                  "EMPHASIS             CC 71                  LEARN",
                                  "MOD WHEEL            CC 1                   CANCEL")):
            dot(d,value,849,1190+58*i,4.35,anchor="left")
        dot(d,"MOVE A CONTROLLER",2390,1399,4.05,anchor="left")
    else:
        dot(d,"BASS",88,1116,4.2,anchor="left")
        for i,value in enumerate(("+ Bass", "  Lead", "  Factory")):
            dot(d,value,88,1197+52*i,4.2,anchor="left")
        for i,value in enumerate(("★   Init                    Utility",
                                  "☆   Warm Bass               Bass",
                                  "☆   Narrow Pulse            Lead")):
            dot(d,value,847,1192+58*i,4.35,anchor="left")
        if variant=="edit":
            for y,value in ((1340,"SAVE AS"),(1402,"Warm Bass_"),(1464,"Bass, Keys"),(1545,"ENTER TO SAVE"),(1607,"ESC TO CANCEL")):
                dot(d,value,2387,y,4.15,anchor="left")
        elif variant=="delete":
            for y,value in ((1340,"DELETE WARM BASS?"),(1402,"ENTER TO DELETE"),(1464,"ESC TO CANCEL")):
                dot(d,value,2387,y,4.15,anchor="left")
        elif variant=="update":
            dot(d,"UPDATE AVAILABLE",2387,1570,4.15,anchor="left")
            dot(d,"OPEN RELEASES",2387,1624,4.15,anchor="left")
        else:
            dot(d,"Init",2387,1352,4.7,anchor="left")


def audio_dialog(d, variant):
    d.rect(0,0,W,H,"#121a35", 'opacity=".72"')
    d.cover_ink((360,155,2740,1635))
    rect(d,(360,155,2740,1635),"url(#steel)",'rx="20" stroke="#534a4c" stroke-width="4"')
    d.band(392,174,2312,85,"AUDIO & MIDI",cap=42)
    d.text("ALSA · Click a value to choose; Tab selects a setting; Enter opens its list",415,308,26,INK,anchor="left")
    values=("System default (Built-in Audio)", "1–2", "DISABLED", "Input is disabled",
            "Device default", "256 frames", "Automatic (first available; 12 detected)", "ALL",
            "120 BPM (the arpeggiator’s; applied at once)")
    if variant=="page":
        values=(*values[:6],"1 selected · MIDI Port 3",*values[7:])
    fields=sorted((c for c in SURFACES["standalone_settings"] if c["kind"]=="field"),key=lambda c:c["pos"][1])
    for c,value in zip(fields,values,strict=True):
        x,y,r,_=c["hit"]
        d.rect(x+35,y,r-x-70,78,"#d8cbb3" if variant!="page" or c!=fields[6] else "#f0b69d",'rx="8"')
        d.text(name(c),425,y+39,25,BLUE,anchor="left")
        d.text(value,920,y+39,28,INK,anchor="left")
        d.path(f"M2628 {y+31:g}h24l-12 16Z",RED)
        d.ids.append(c["id"])
    for suffix in ("refresh","cancel","apply_done"):
        c=ITEMS["standalone_settings."+suffix]
        dirty=variant in {"issue","applying"}
        button(d,c["hit"],"APPLY" if suffix=="apply_done" and dirty else name(c),
               cap=29,focus=(variant=="focus" and suffix=="refresh"),
               pressed=variant=="press" and suffix=="refresh",
               fill="url(#blue)" if suffix=="refresh" else "#555053" if dirty else "url(#cap)")
        d.ids.append(c["id"])
    status={"issue":"RECOVERING · Audio has not started","applying":"STARTING · Audio has not started"}.get(
        variant,"RUNNING · 48000 Hz · actual callback 256 frames · buffer duration 5.33 ms")
    d.text(status,415,1239,28,RED,anchor="left")
    if variant=="issue":
        d.text("The selected output device is unavailable. Choose another device.",415,1306,25,INK,anchor="left")
    d.text("External input is adapted to the output clock. Changing settings briefly interrupts sound.",
           415,1390,24,INK,anchor="left")
    if variant=="page":
        l,r=895,2705
        d.cover_ink((895,783,2705,1495))
        # Ten visible device choices, anchored to MIDI INPUTS and clamped above buttons.
        top=max(155+190,min(1020,1510-712-15))
        rect(d,(l,top,r,top+712),"url(#steel)",'rx="8" stroke="#4e505c" stroke-width="4"')
        for i in range(10):
            y=top+64*i
            if i==8:
                rect(d,(l+4,y,r-4,y+64),"#ebc5aa")
            if i==1:
                d.path(f"M923 {y+31}l11 11 22 -25",stroke=RED,width=5)
            d.text(f"MIDI Port {i+2}",980,y+32,28,INK,anchor="left")
        label_y=top+640+36
        d.path(f"M1800 {top+640}v72",stroke=BLUE,width=2)
        d.text("↑  PREVIOUS PAGE",1347,label_y,27,BLUE)
        d.text("NEXT PAGE  ↓",2253,label_y,27,BLUE)


def menu(d, box, title, labels, selected=-1):
    l,t,r,b=box
    d.cover_ink(box)
    row_h=(b-t-58)/len(labels)
    rect(d,box,"#202837",'rx="11" stroke="#a89580" stroke-width="3"')
    d.rect(l+4,t+4,r-l-8,50,"url(#blue)",'rx="7"')
    d.text(title,l+24,t+29,25,WHITE,anchor="left",max_width=r-l-45)
    for i,label in enumerate(labels):
        y=t+58+i*row_h
        if i==selected:
            d.rect(l+5,y,r-l-10,row_h,RED)
        d.text(label,l+26,y+row_h/2,min(25,row_h*.55),WHITE,anchor="left",max_width=r-l-52)


def fx_browser(d,variant):
    # Physical list panel is below the slot name. The effect and parameter lists share glass.
    l,t,r,b=379.875,1211,1859.875,1751
    d.cover_ink((l,t,r,b))
    rect(d,(l,t,r,b),"url(#steel)",'rx="14" stroke="#4e505c" stroke-width="3"')
    glass(d,(l+20,t+20,r-20,b-20),grid=True)
    if variant=="parameters":
        for y,value in ((1261,"PARAMETERS"),(1301,"FIND: MIX          ALL   PINNED"),(1341,"DRY/WET MIX                  35 %   PIN"),
                        (1381,"EARLY REFLECTIONS            40 %   PIN"),(1421,"TAIL                         72 %   REPIN"),
                        (1461,"DECAY                       0.6 S   UNPIN"),(1540,"1 OF 4 PINNED")):
            dot(d,value,l+40,y,3.9,anchor="left")
    else:
        for y,value in ((1261,"FIND EFFECT"),(1301,"NAME      TYPE      MAKER      RECENT"),(1341,"ECHO ROOM          DELAY"),
                        (1381,"TAPE DELAY         DELAY"),(1421,"SHORT ROOM         REVERB"),(1461,"WIDE CHORUS        MODULATION"),
                        (1540,"REPLACE       REMOVE       RETRY")):
            dot(d,value,l+40,y,3.9,anchor="left")


def ultra_note(d,splits):
    excerpt=body((PLUGIN/"editor.rs").read_text(),"fn ultra_note_lines(", "#[cfg(test)]")
    sections=excerpt.split("    if splits {",1)
    split, follow=sections[1].split("    } else {",1)
    whole, tail=follow.split("    }\n    lines.extend",1)
    text=re.findall(r'"([^"\n]+)"\s*,\s*Tone::',sections[0]+(split if splits else whole)+tail)
    l,r,t=1664,2940,170
    b=t+len(text)*44+40
    d.cover_ink((l,t,r,b))
    rect(d,(l,t,r,b),"#23283a",'rx="13" stroke="#a78e68" stroke-width="4"')
    for i,label in enumerate(text):
        d.text(label,l+28,t+35+i*44,23,AMBER if i==0 else WHITE,anchor="left",max_width=r-l-56)


def overlay(d, name):
    if name=="settings":
        menu(d,(2301,1026,3065,1747),"SETTINGS",[
            "REALISTIC / CLASSIC / INSTALLED LOOK","LETTERING STANDARD / LARGE",
            "PRINT STANDARD / QUIET","DIALS SEMITONES / HARDWARE","WINDOW SIZE",
            "WHAT’S NEW","HOVER CABLES","MOD WHEEL SOURCE","EXPRESSION OPTIONS",
            "AUDIO & MIDI","AGENT ACCESS","AGENT STATUS / SETUP"],9)
    elif name=="mpe-settings":
        menu(d,(2301,1026,3065,1410),"EXPRESSION OPTIONS",
             ["MPE INPUT","TIMBRE REST","MOD WHEEL SOURCE","CC CHOICE"],0)
    elif name=="quality-menu":
        menu(d,(2325,433,3047,704),"QUALITY",["HIDE INDICATOR","MIDI LEARN","REMOVE ASSIGNMENT"])
    elif name=="lfo-context":
        menu(d,(432,1080,1315,1455),"LFO 1 WAVEFORM",
             ["STEPPED / CONTINUOUS","REVERSE","CABLE COLOUR","SLOW / FAST EDGES"],0)
    elif name=="wave-context":
        menu(d,(712,393,1420,715),"OSC 2 WAVEFORM",
             ["CONTINUOUS / STEPPED","MIDI LEARN","VALUE","GLIDE RANGE / BEND RANGE"])
    elif name=="midi-context":
        menu(d,(1912,362,2488,645),"CUTOFF",
             ["MIDI LEARN","CANCEL LEARNING","REMOVE ASSIGNMENT","MIDI LEARN LIST"],0)
        x,y=ITEMS["cutoff"]["pos"]
        d.circle(x,y,68,"none",'stroke="#b46033" stroke-width="4"')
    elif name=="modulation":
        x,y=ITEMS["lfo1.modulates"]["pos"]
        a,b=ITEMS["cutoff"]["pos"]
        d.path(f"M{x-68:g} {y:g} C{x-55:g} 1238 {a-214:g} 1366 {a:g} {b+40:g}",
               stroke="#38333f",width=13,attrs='stroke-linecap="round"')
        d.path(f"M{x-68:g} {y:g} C{x-55:g} 1238 {a-214:g} 1366 {a:g} {b+40:g}",
               stroke="#d75a46",width=8,attrs='stroke-linecap="round"')
        d.circle(a,b,68,"none",'stroke="#b46033" stroke-width="4"')
        menu(d,(1912,362,2420,630),"LFO 1 → CUTOFF",
             ["DEPTH","REMOVE","REMOVE ALL","ASSIGN"])
    elif name=="value-entry":
        d.cover_ink((1720,360,2220,480))
        rect(d,(1720,360,2220,480),"#242c3c",'rx="9" stroke="#d78e59" stroke-width="4"')
        d.text("CUTOFF",1742,388,21,WHITE,anchor="left")
        d.text("440 Hz_",1742,448,29,AMBER,anchor="left")
    elif name=="macro-rename":
        c=ITEMS["macro1.name"]
        l,t,r,b=c["hit"]
        d.cover_ink((l,t,r,b))
        glass(d,(l,t,r,b),grid=True)
        dot(d,"TONE_",*c["pos"],3.1)
    elif name=="release-notes":
        menu(d,(530,205,2580,1515),"WHAT’S NEW",
             ["CA-72 RELEASE NOTES","Scroll with arrows, Page Up or Page Down","Home / End","Enter / Esc to close"],-1)
    elif name in {"realtime","standalone-error","settings-status","tooltip"}:
        titles={"realtime":"REALTIME AUDIO","standalone-error":"STANDALONE AUDIO",
                "settings-status":"SETTINGS","tooltip":"CUT-OFF FREQUENCY"}
        lines={"realtime":["Audio is taking longer than the callback allows."],
               "standalone-error":["No output device opened.","Open Audio & MIDI to select a device."],
               "settings-status":["The selected look could not be opened."],"tooltip":["Drag or scroll to adjust. Double-click to type."]}
        menu(d,(2010,768,3035,768+58+58*len(lines[name])),titles[name],lines[name])


def part_study():
    d=Drawing(1010)
    d.rect(0,0,W,1010,"url(#steel)")
    d.band(28,30,3052,78,"PARTS AND TRAVEL",cap=41)
    xvals=(185,575,965,1355,1745,2135,2525,2915)
    labels=("STANDARD KNOB","LARGE KNOB","SELECTOR","ROCKER","BAT TOGGLE","WHEEL","LIVE JACK","INERT PHONES")
    for x,label in zip(xvals,labels,strict=True):
        d.text(label,x,200,26,BLUE)
    knob(d,185,314,54,angle=-47)
    knob(d,575,314,65,angle=-47)
    knob(d,965,314,54,selector=True,angle=40)
    rocker(d,(1298,289,1412,339))
    toggle(d,1745,314,direction=-1)
    d.add('<g transform="translate(1934 -1211)">')
    hardware(d,ITEMS["pitch_wheel"],caption=False)
    d.add("</g>")
    jack(d,2525,314,24)
    jack(d,2915,314,34,inert=True,hex_nut=False)
    d.band(28,460,3052,59,"CAPS AND GLASS","red",31)
    for x,label in zip(xvals,("MOUNTING SCREW","JEWEL DIM / LIT","RELEASED BUTTON","DEPRESSED BUTTON","DOT MATRIX","SEVEN SEGMENT","LO / HI / ULTRA","RESIZE GRIP"),strict=True):
        d.text(label,x,588,24,BLUE)
    screw(d,185,688,7)
    lamp(d,538,688,27)
    lamp(d,612,688,27,.9)
    button(d,(907,654,1023,719),"PANEL",cap=22)
    button(d,(1297,654,1413,719),"PANEL",pressed=True,cap=22)
    glass(d,(1631,655,1859,720),grid=True)
    dot(d,"Warm Bass",1745,688,3.8)
    glass(d,(2051,642,2219,733))
    seven(d,(2051,642,2219,733),"16t")
    for i,mode in enumerate(("LO","HI","ULTRA")):
        quality_art(d,2395+i*130,688,mode)
    d.path("M2897 703l42 -42 M2911 703l28 -28 M2925 703l14 -14",stroke=BLUE,width=4)
    for i,(label,level) in enumerate((("OFF",0),("DIM",.22),("MID",.55),("FULL",1))):
        x=528+i*129
        lamp(d,x,862,27,level)
        d.text(label,x,919,22,BLUE)
    d.text("LAMP DRIVE",175,862,26,BLUE)
    for i,(label,direction) in enumerate((("UP",-1),("CENTRE",0),("DOWN",1))):
        x=1773+i*140
        toggle(d,x,862,direction=direction)
        d.text(label,x,919,22,BLUE)
    d.text("TOGGLE TRAVEL",1401,862,26,BLUE)
    return d


def key_study(pressed):
    d=Drawing(1775)
    lower_panel(d)
    page_keys(d,False,pressed)
    return d


def render_view(view):
    collapsed=view.startswith("collapsed")
    d=Drawing(TOP if collapsed else H)
    standalone=view in {"standalone","fx-empty","fx-loaded","fx-browser","fx-parameters",
                        "audio-midi","audio-focus","audio-press","audio-device-page","audio-issue",
                        "audio-applying","standalone-error","settings","mpe-settings"}
    fx=view in {"standalone","fx-empty","fx-loaded","fx-browser","fx-parameters"}
    live=view not in {"upper","face","collapsed"} and not view.endswith("-plate")
    quality=("ULTRA" if view in {"ultra-split","ultra-whole","collapsed-ultra"} else
             view.removeprefix("quality-state-").upper() if view.startswith("quality-state-") else "")
    mod=view=="conditional"
    if view=="face":
        d.height=925
        upper(d,parts=False)
        return d
    if view=="upper":
        d.height=925
        upper(d,parts=True)
        return d
    upper(d,live=live,mod=mod,quality=quality,standalone=standalone)
    page={"keyboard":"keys","lfo":"lfo","lfo-context":"lfo","modulation":"lfo",
          "expression":"exp","mpe-settings":"exp","keyboard-plate":"keys","lfo-plate":"lfo","expression-plate":"exp"}.get(view,"global")
    active={"arp":"arp","fx-empty":"fx","fx-loaded":"fx","fx-browser":"fx","fx-parameters":"fx",
            "macro":"macro","macro-rename":"macro"}.get(view,page)
    rail(d,fx=fx,active="panel" if collapsed and live else active if live else "",live=live)
    if collapsed:
        hardware(d,dict(ITEMS["resize_grip"],hit=[3064,997,3108,1041]))
    elif view in {"presets","preset-edit","preset-delete","preset-update","midi-list"}:
        overlay_presets(d,{"preset-edit":"edit","preset-delete":"delete","preset-update":"update","midi-list":"midi"}.get(view,""))
    else:
        lower_panel(d)
        left_hand(d,view in {"macro","macro-rename","macro-plate"},live)
        if page=="keys":
            page_keys(d,live)
        elif page=="lfo":
            page_lfo(d,live)
        elif page=="exp":
            page_exp(d,live)
        else:
            # Use the drawer's clip to keep hidden components out of the visible view.
            clip_top=1306 if view=="arp" else 1211 if view=="fx-empty" else 1411 if view.startswith("fx-") else TOP
            if clip_top>TOP:
                d.add(f'<clipPath id="behind"><rect x="372" y="{clip_top}" width="2708" height="{H-clip_top}"/></clipPath><g clip-path="url(#behind)">')
            page_global(d,live)
            if clip_top>TOP:
                d.add("</g>")
                d.ink=[entry for entry in d.ink if entry[1][0]<372 or entry[1][1]>=clip_top or entry[1][3]<TOP]
            if view=="arp":
                overlay_arp(d,live)
            elif view.startswith("fx-"):
                overlay_fx(d,live,"" if view=="fx-empty" else "loaded")
                if view in {"fx-browser","fx-parameters"}:
                    fx_browser(d,"parameters" if view=="fx-parameters" else "list")
        if view.startswith("audio-"):
            audio_dialog(d,{"audio-focus":"focus","audio-press":"press","audio-device-page":"page",
                            "audio-issue":"issue","audio-applying":"applying"}.get(view,""))
        else:
            overlay(d,view)
    if view in {"ultra-split","ultra-whole","collapsed-ultra"}:
        ultra_note(d,view!="ultra-whole")
    return d


def raster(svg,png):
    subprocess.run(["rsvg-convert","-o",str(png),str(svg)],check=True)


def preview(out,name,d, widths=SIZES):
    for width in widths:
        folder=out/str(width)
        folder.mkdir(exist_ok=True)
        svg=folder/(name+".svg")
        png=folder/(name+".png")
        svg.write_text(d.svg(width,name))
        raster(svg,png)
        with Image.open(png) as image:
            assert image.size == (width,round(d.height*width/W))
            assert image.getbbox()
    return d


VIEWS=("face","upper","global","collapsed","standalone","keyboard","lfo","macro","expression","arp",
       "fx-empty","fx-loaded","fx-browser","fx-parameters","presets","preset-edit","preset-delete",
       "preset-update","midi-list","settings","mpe-settings","quality-menu","lfo-context","wave-context",
       "midi-context","modulation","value-entry","macro-rename","release-notes","realtime",
       "standalone-error","settings-status","tooltip","conditional","ultra-split","ultra-whole",
       "collapsed-ultra","audio-midi","audio-focus","audio-press","audio-device-page","audio-issue",
       "audio-applying","global-plate","keyboard-plate","lfo-plate","macro-plate","expression-plate",
       "quality-state-lo","quality-state-hi","quality-state-ultra","quality-state-hidden")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("materials_rs",type=Path)
    parser.add_argument("--view",action="append")
    args=parser.parse_args()
    global DOT, SEG, WAVES, SIX
    DOT=load_glyphs(args.materials_rs)
    SIX=tuple(map(float,re.search(r"pub const SIX: .*? = \[([^]]+)\]",ART)[1].split(", ")))
    SEG=dict(re.findall(r"\('(.+?)', \"([a-g]*)\"\)",body((PANEL/"strip/worn.rs").read_text(),"const SEGS:","let mut shown")))
    WAVES=dict(re.findall(r'const (\w+): &str = "(M [^"]+)";',ART))
    args.out.mkdir(parents=True,exist_ok=True)
    views=args.view or VIEWS
    log=args.out/"vector-geometry.tsv"
    with log.open("w") as report:
        print("view\tplacements_drawn\tmeasured_caption_pairs\tshort_gaps\tminimum_gap_ratio",file=report)
        for view in views:
            d=preview(args.out,view,render_view(view))
            pairs,short=check_ink(d)
            print(f"{view}\t{len(d.ids)}\t{len(pairs)}\t{len(short)}\t{min(pairs,default=1):.3f}",file=report)
            if short:
                print(view,short[:24])
    if not args.view:
        preview(args.out,"parts-and-travel",part_study())
        for state,pressed in (("released",()),("depressed",("key.2","key.5"))):
            d=preview(args.out,f"key-travel-{state}",key_study(pressed))
            crop(args.out,f"key-travel-{state}",(409,1114,730,1731),f"key-travel-{state}")
        for view,box,name in (
            ("global",(1135,139,1799,783),"mixing-stage"),
            ("upper",(1820,136,2558,850),"filter-and-amp"),
            ("standalone",(32,21,852,117),"standalone-corner"),
            ("upper",(2818,166,3075,323),"quality-aperture"),
            ("global",(43,1244,330,1384),"inert-glide-decay"),
            ("audio-focus",(377,1472,714,1609),"refresh-focus"),
        ):
            crop(args.out,view,box,name)


def crop(out,view,box,name):
    folder=out/"crops"
    folder.mkdir(exist_ok=True)
    with Image.open(out/"3840"/f"{view}.png") as image:
        image.crop(tuple(round(n*3840/W) for n in box)).save(folder/(name+".png"))


def check_ink(d):
    pairs,failed=[],[]
    for i,(a,box,cap) in enumerate(d.ink):
        l,t,r,b=box
        for z,other,size in d.ink[i+1:]:
            x,y,w,h=other
            dx,dy=max(x-r,l-w,0),max(t-h,y-b,0)
            if dx>35 or dy>35:
                continue
            ratio=math.hypot(dx,dy)/min(cap,size)
            pairs.append(ratio)
            if ratio<.5:
                failed.append((a,z,round(ratio,2)))
    return pairs,failed


if __name__=="__main__":
    main()
