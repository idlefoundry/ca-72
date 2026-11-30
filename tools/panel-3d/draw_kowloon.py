#!/usr/bin/env python3
"""Draw the Kowloon Street-Deck CPU vector proof and representative source views."""

import argparse
import base64
import html
import math
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel"
ART = (PANEL / "src/art.rs").read_text()
STYLE = (PANEL / "src/strip/worn.rs").read_text()
DATA = tomllib.loads((ROOT / "design/controls.toml").read_text())
CONTROLS = {entry["id"]: entry for entry in DATA["controls"]}
LAYOUT = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
WIDTH, FULL, COMPACT = 3108, 1775, 1041
IVORY, DIM, GOLD, CYAN, PINK, AMBER = "#f3e7d0", "#bac3c7", "#cfa65b", "#5eeef0", "#ee589a", "#ff7028"

DEFS = """
<defs>
  <linearGradient id="smoke" x2="0.15" y2="1">
    <stop stop-color="#29323c"/><stop offset=".53" stop-color="#181f27"/>
    <stop offset="1" stop-color="#101318"/>
  </linearGradient>
  <linearGradient id="edge" x2="0" y2="1">
    <stop stop-color="#48515a"/><stop offset=".12" stop-color="#222a32"/>
    <stop offset=".85" stop-color="#141a20"/><stop offset="1" stop-color="#3a444c"/>
  </linearGradient>
  <linearGradient id="pot" x2=".18" y2="1">
    <stop stop-color="#454c54"/><stop offset=".28" stop-color="#30383e"/>
    <stop offset=".82" stop-color="#23292f"/><stop offset="1" stop-color="#15191d"/>
  </linearGradient>
  <linearGradient id="glass" x2=".12" y2="1">
    <stop stop-color="#303a3e"/><stop offset=".12" stop-color="#101519"/>
    <stop offset=".89" stop-color="#0b0e10"/><stop offset="1" stop-color="#212628"/>
  </linearGradient>
  <linearGradient id="white" x2="0" y2="1">
    <stop stop-color="#bcb8ad"/><stop offset=".23" stop-color="#e0dbcc"/>
    <stop offset=".97" stop-color="#f3e7d0"/><stop offset="1" stop-color="#ad9e85"/>
  </linearGradient>
  <linearGradient id="black" x2="0" y2="1">
    <stop stop-color="#15191e"/><stop offset=".8" stop-color="#30353d"/>
    <stop offset="1" stop-color="#0c0d10"/>
  </linearGradient>
</defs>
"""

# Quarter note outline from the repository's FreeSerif-notes.otf (GPL with font exception).
# The outline can be reproduced with Pango/Cairo SVG export at 30 px.
QUARTER_NOTE = ("M 1.140625 -1.765625 C 1.140625 -0.546875 2.34375 0.296875 3.625 0.296875 "
                "C 5.84375 0.296875 8.34375 -1.265625 8.34375 -3.59375 "
                "L 8.34375 -23.015625 L 7.6875 -23.015625 L 7.6875 -5.25 "
                "C 7.234375 -5.546875 6.546875 -5.765625 5.90625 -5.765625 "
                "C 3.71875 -5.765625 1.140625 -3.9375 1.140625 -1.765625 Z")


def rect(x, y, w, h, fill, stroke="none", radius=0, width=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
            f'stroke="{stroke}" rx="{radius}" stroke-width="{width}"/>')


def circle(x, y, r, fill, stroke="none", width=1):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def path(d, stroke, width, fill="none", attrs=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round" {attrs}/>')


def label(x, y, message, size=25, color=IVORY, anchor="middle", weight=600):
    # Gothic capital ink is centred on the part's own y. Preserve source centre coordinates.
    return (f'<text x="{x}" y="{y + .36*size}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{html.escape(message)}</text>')


def raster(name, x, y, w, h):
    contents = base64.b64encode((PANEL / "assets/worn" / name).read_bytes()).decode("ascii")
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{contents}"/>'


def bits(source, const):
    match = re.search(rf"const {const}: .*? = \[(.*?)\];", source, re.S)
    return [int(v, 16) for v in re.findall(r"0x[\da-fA-F]+", match[1])]


class Proof:
    def __init__(self, material_source):
        table = bits(material_source, "ASCII")
        assert len(table) == 95 * 7
        self.font = {chr(32+i): table[7*i:7*i+7] for i in range(95)}
        for name in ("DESCENDING", "MORE"):
            block = re.search(rf"const {name}: .*? = \[(.*?)\];", material_source, re.S)[1]
            for char, rows in re.findall(r"\('([^']+)', \[([^\]]+)\]\)", block):
                if char.startswith(r"\u{"):
                    char = chr(int(char[3:-1], 16))
                self.font[char] = [int(value, 16) for value in rows.split(",")]
        self.segments = dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", STYLE))

    def matrix(self, x, y, message, pitch=4.8, color=AMBER, off=False, anchor="middle"):
        dots = []
        left = x - (6*len(message)-2)*pitch/2 if anchor=="middle" else x
        for i, ch in enumerate(message):
            rows = self.font.get(ch, self.font["?"])
            for j, row in enumerate(rows):
                for k in range(5):
                    lit = row & (1 << (4-k))
                    if lit or off:
                        dots.append(circle(left+(6*i+k)*pitch, y+(j-3)*pitch, pitch*.34,
                                           color if lit else "#312820"))
        return "".join(dots)

    @staticmethod
    def sign(x, y, key):
        # Worn's vector rail marks precede the lit overlays in strip/worn.rs.
        if key=="rail.settings":
            coords = []
            for index in range(8):
                angle = math.tau*index/8
                for offset, radius in [(-.2,10.8),(-.13,15),(.13,15),(.2,10.8)]:
                    coords.append(f"{x+radius*math.cos(angle+offset)} {y+radius*math.sin(angle+offset)}")
            teeth = "M "+" L ".join(coords)+" Z"
            bore = f"M {x-5.1} {y} a 5.1 5.1 0 1 0 10.2 0 a 5.1 5.1 0 1 0 -10.2 0 Z"
            return path(teeth+" "+bore,"none",0,IVORY,'fill-rule="evenodd"')
        if key=="rail.star":
            offset = 7*(1-math.cos(math.pi/5))
            points = []
            for i in range(10):
                radius = 14 if i%2==0 else 6
                angle = i*math.pi/5
                points.append(f"{x+radius*math.sin(angle)} {y+offset-radius*math.cos(angle)}")
            return path("M "+" L ".join(points)+" Z",IVORY,2.5)
        direction = -1 if key=="rail.prev" else 1
        return path(f"M {x-6*direction} {y-11} L {x+7*direction} {y} L {x-6*direction} {y+11}",IVORY,4)

    def seven(self, x, y, w, h, value):
        # Geometry and segment membership follow strip/worn.rs::seven.
        cells = 4 if w >= 195 else 3
        shown = [(" ", False)]*cells
        for ch in value:
            if ch == ".":
                shown[-1] = (shown[-1][0], True)
            else:
                shown.append((ch,False))
        pitch, cw, ch, t = 44, 44*.68, 84*.64, 44*.19
        hx, y1, y2, y3, y4 = t/2+1.3, t/2+1.2, ch/2-1.2, ch/2+1.2, ch-t/2-1.2
        shapes = {"a": (hx,0,cw-2*hx,t), "g": (hx,ch/2-t/2,cw-2*hx,t),
                  "d": (hx,ch-t,cw-2*hx,t), "f": (0,y1,t,y2-y1),
                  "b": (cw-t,y1,t,y2-y1), "e": (0,y3,t,y4-y3), "c": (cw-t,y3,t,y4-y3)}
        result = []
        for i,(character,decimal) in enumerate(shown[-cells:]):
            cx = x + w - 12 - pitch*cells + (pitch-cw)/2 + pitch*i
            result.append(f'<g transform="translate({cx} {y+(h-ch)/2}) skewX(-7)">')
            for key, shape in shapes.items():
                result.append(rect(*shape, AMBER if key in self.segments[character] else "#302019", radius=t/2))
            result += [circle(cw+4.5,ch-3,t*.55,AMBER if decimal else "#302019"),"</g>"]
        return "".join(result)

    def display(self, bounds, value="", numeric=False, color=AMBER, pitch=None):
        x,y,r,b = bounds
        w,h = r-x,b-y
        ink = self.seven(x,y,w,h,value) if numeric else (
            self.matrix((x+r)/2,(y+b)/2,value,pitch or min(5.5,h/10,w/(6*max(1,len(value))+2)),color)
            if value else "")
        return rect(x,y,w,h,"url(#glass)","#4a545d",6,2)+ink

    def keycap(self, x, y, w, h, message, selected=False, depressed=False, dim=False, matrix=False):
        fill = "#253f45" if selected else "url(#pot)"
        edge = CYAN if selected else "#505860"
        press = 3 if depressed else 0
        parts = [rect(x-w/2,y-h/2,w,h,"#0c1014","#111519",6,3),
                 rect(x-w/2+2,y-h/2+2+press,w-4,h-4-press,fill,edge,5,2)]
        if message:
            if matrix:
                parts.append(self.matrix(x,y+press/2,message,min(4.3,(w-10)/(6*len(message))),AMBER))
            else:
                size = min(24, (w-8)/(.62*len(message)), h*.54)
                parts.append(label(x,y+press/2,message,size,DIM if dim else IVORY))
        return "".join(parts)

    def selector(self, x, y, key, continuous=False):
        table = "MODES" if key=="filter_mode" else "POLES" if key=="filter_poles" else (
            "RANGES" if key.endswith("_range") else "WAVES3_CONTINUOUS" if key.startswith("osc3") and continuous
            else "WAVES3" if key.startswith("osc3") else "WAVES12")
        raw = re.search(rf"const {table}: .*? = \[(.*?)\];",ART,re.S)[1]
        names = re.findall(r'"[^"]*"|[A-Z][A-Z_]+',raw)
        paths = dict(re.findall(r'const (\w+): &str = "(M [^"]+)";', ART))
        result = []
        compact = table in {"MODES","POLES"}
        tick_scale = .75 if compact else 1
        label_radius = 92-70*(1-tick_scale)
        for degrees, name in zip((-83.75,-50.25,-16.75,16.75,50.25,83.75),names,strict=True):
            if name=='""':
                continue
            a = math.radians(degrees)
            dx,dy = math.sin(a), -math.cos(a)
            start,end = 61*tick_scale,70*tick_scale
            result.append(path(f"M {x+start*dx} {y+start*dy} L {x+end*dx} {y+end*dy}",GOLD,2.8))
            lx,ly = x+label_radius*dx,y+label_radius*dy
            if name in paths:
                result.append(path(paths[name],IVORY,2,attrs=f'transform="translate({lx} {ly}) scale(.75)"'))
            else:
                result.append(label(lx,ly,name.strip('"'),17))
        if continuous:
            result.append(path(f'M {x-66} {y-7} A 66 66 0 1 1 {x+38} {y+54}',IVORY,2))
        return "".join(result)

    def part(self, entry, *, value="", selected=False, depressed=False, dim=False, effects=False, continuous=False):
        key, kind = entry["id"], entry["kind"]
        x,y = entry.get("effects_pos",entry["pos"]) if effects else entry["pos"]
        l,t,r,b = entry.get("effects_hit",entry["hit"]) if effects else entry["hit"]
        w,h = r-l,b-t
        name = entry["label"].upper()
        if kind in {"knob","selector"}:
            radius = 53 if kind=="selector" else 54 if w<=124 else 65
            if key in {"filter_mode","filter_poles"}:
                radius *= .75
            dish = circle(x,y+3,radius+2,"#0a0d10","#313b40",2)
            top = circle(x,y,radius*.79,"url(#pot)","#596169",2)
            grip = circle(x,y,radius*.93,"none","#42494d",3)
            witness = path(f"M {x} {y-radius*.54} v -{radius*.19}",DIM if dim else IVORY,5)
            if kind=="selector":
                print_ = self.selector(x,y,key,continuous)
            else:
                print_ = "".join(path(f'M {x} {y-radius-8} v -5',GOLD,2,
                                      attrs=f'transform="rotate({a} {x} {y})"')
                                 for a in range(-150,151,30))
            result = print_+dish+grip+top+witness
        elif kind in {"button","tab","switch"}:
            if key.startswith("rail.") or key.startswith("standalone."):
                w,h = w-8,h-12
            elif key.startswith("lfo") or key in {"osc2_timed","osc3_timed","osc1_shape_mod","osc2_shape_mod","osc3_shape_mod"}:
                w,h = 60,24
            elif key=="power":
                w,h = 46,116
            elif kind=="switch":
                w,h = w-8,h-8
            else:
                h -= 6
            if key.startswith('rail.'):
                name = {"rail.exp":"EXP","rail.settings":"⚙"}.get(key,key.split(".")[1].upper())
            outside = entry["surface"] in {"upper","wheels"} or key.startswith("lfo")
            show_mark = key in {"rail.star","rail.prev","rail.next","standalone.typing","rail.settings"}
            if key=="standalone.typing":
                glyph = rect(x-23,y-14,46,28,"none",IVORY,4,2.6)
                glyph += "".join(rect(x-17+6*i,y-8+7*j,3,3,IVORY) for i in range(6) for j in range(2))
                glyph += rect(x-12,y+7,24,2,IVORY)
            elif show_mark:
                glyph = self.sign(x,y,key)
            else:
                glyph = ""
            result = self.keycap(x,y,w,h,"" if outside or show_mark else name,selected,depressed,dim) + glyph
            if kind=="switch":
                divider = path(f'M {x-w*.38} {y} h {w*.76}',"#181c22",2) if h>w else (
                    path(f'M {x} {y-h*.38} v {h*.76}',"#181c22",2))
                result += divider
            if entry["surface"]=="wheels":
                result += label(x-98,y,name,23,DIM if dim else IVORY)
            if key.endswith("_timed"):
                result += path(QUARTER_NOTE,IVORY,.45,IVORY,attrs=f'transform="translate({x+38} {y+11.36})"')
            elif (key.startswith("lfo") and not key.endswith("_on")) or key.startswith("osc") and kind=="button":
                names = {"polarity":"UNI","shape_mod":"MOD"}
                word = next((v for k,v in names.items() if key.endswith(k)),key.split("_")[-1].upper())
                result += label(x+39,y,word,19,DIM if dim else IVORY,"start")
        elif kind=="toggle":
            result = circle(x,y,22,"#14191d","#69747b",3)
            if key=="quality":
                dy = {"hi":0,"ultra":-31}.get(value,31)
                dx = 0
            else:
                dx,dy = -31,0
            result += path(f'M {x} {y} l {dx} {dy}',"#9ca4a7",13)+circle(x+dx,y+dy,9,"#b3bfc6")
            if key=="note_priority":
                result += label(148,y,"NOTE PRIORITY",17) + label(x,y-51,"LAST",18)
                result += label(x-49,y+31,"LOW",17) + label(x+51,y+31,"HIGH",17)
            if key.startswith("lfo"):
                result += label(x,y-49,"RETRIG",19)
                result += label(x-53,y+29,"FREE",17) + label(x+51,y+29,"ENV",17)
        elif kind=="wheel":
            result = rect(x-52,y-123,104,246,"#0e1317","#57616a",12,2)
            result += rect(x-47,y-107,94,214,"url(#pot)","#4d5962",13,2)
            for sy in range(-84,90,14):
                result += path(f'M {x-33} {y+sy} h 66',"#161c22",3)
            result += label(x,y+133,"PITCH" if key=="pitch_wheel" else "MODULATION",19)
        elif kind=="jack":
            radius = 34 if key=="phones" else min(22,w/2-5)
            result = circle(x,y,radius+3,"#292f34", "#788087" if not dim else "#465057",2)
            result += circle(x,y,radius*.6,"#090b0e","#534f43",2)
        elif kind=="lamp":
            if key.startswith("velocity_lamp"):
                result = rect(l,t,w,h,"#c17449" if selected else "#382923","#665340",2)
            else:
                radius = 47 if key=="quality_indicator" else min(w/2,h/2)-3
                result = circle(x,y,radius+4,"#15191d","#60666a",2)
                if key=="quality_indicator":
                    result += circle(x,y,radius-1,"#151820","#3a444d",2)
                    if value=="lo":
                        result += raster("hamster-wheel.png",x-43,y-43,86,86)
                        result += raster("hamster-asleep.png",x-18,y-17,36,34)
                else:
                    result += circle(x,y,radius-1, AMBER if selected else "#422e2a","#693f36",2)
        elif kind=="display" or kind=="field":
            numeric = (key.startswith("global.") and key!="global.voice_field") or key.endswith(".readout")
            bounds = [l,t,r,b]
            if key=="rail.name":
                bounds = [l,t+12,r,b-12]
            if key=="standalone.tempo":
                bounds = [l+6,t+6,r-6,b-6]
            if key.endswith(".scope"):
                result = self.display(bounds)
                for dx in range(1,8):
                    result += path(f'M {l+dx*w/8} {t+18} V {b-18}',"#23424b",1)
                for dy in range(1,4):
                    result += path(f'M {l+18} {t+dy*h/4} H {r-18}',"#23424b",1)
                if value:
                    points = [f'{l+20+i*(w-40)/36},{y-38*math.sin(i*math.tau/36)}' for i in range(37)]
                    result += path("M "+" L ".join(points),CYAN,3)
            else:
                result = self.display(bounds,value,numeric)
        elif kind in {"white_key","black_key"}:
            if kind=="white_key":
                points = entry["polygon"]
                d = "M "+" L ".join(f"{a} {z}" for a,z in points)+" Z"
                result = path(d,"#7e7769",1,"url(#white)")
            else:
                result = rect(l,t,w,h,"url(#black)","#080b0f",3,2)
            if depressed:
                strip = rect(l+2,b-18,w-4,17,"#14181c")
                result = f'<g transform="translate(0 -10)">{result}</g>'+strip
        elif kind=="grip":
            result = "".join(path(f"M {r-k} {b-15} L {r-15} {b-k}","#768187",3) for k in (23,31,39))
        elif kind=="screw":
            result = circle(x,y,w/2,"#3b454b","#14191d",2)+path(f"M {x-4} {y} h 8 M {x} {y-4} v 8","#14191d",1.2)
        elif kind=="plate":
            result = rect(l,t,w,h,"url(#edge)","#687480",5,2)+label(x,y,name,40)
        else:
            result = self.keycap(x,y,w,h,name,selected,depressed,dim)
        if dim:
            result = '<g opacity=".51">'+result+'</g>'
        return f'<g data-control="{key}">{result}</g>'

    def routing(self):
        # Draw only the serial audio path. The sidechain, feedback and A-440 are explained in
        # the source-route study, where their tap points can be drawn unambiguously.
        line = "M 545 863 H 2827"
        feeders = "M 1282 829 H 1400 Q 1422 829 1422 850 V 863 M 1540 829 H 1490 Q 1468 829 1468 850 V 863"
        parts = [path(line+" "+feeders,"#3a2a1a",21),path(line+" "+feeders,GOLD,12),
                 path(line+" "+feeders,"#f0c786",2)]
        for cx in (1128,1749,2174,2537):
            parts += [path(f'M {cx-11} 853 L {cx} 863 L {cx-11} 873',"#152b31",11),
                      path(f'M {cx-11} 853 L {cx} 863 L {cx-11} 873',CYAN,4)]
        for x,word in [(782,"OSCILLATORS"),(1437,"MIXER"),(1950,"FILTER"),(2342,"LOUDNESS VCA"),(2735,"OUTPUT")]:
            parts.append(label(x,893,word,28,GOLD))
        parts += [label(1233,829,"EXT IN",21),label(1592,829,"NOISE",21),label(230,893,"CONTROLLERS",26)]
        return "".join(parts)

    def cabinet(self, compact=False):
        height = COMPACT if compact else FULL
        layers = [rect(0,0,WIDTH,height,"#101318"),rect(10,8,3088,height-16,"url(#edge)","#414d55",15,3),
                  rect(28,16,3052,103,"url(#edge)","#555d63",10,2),
                  rect(28,132,3052,784,"url(#smoke)","#4a545c",14,3),
                  rect(28,928,3052,102,"url(#edge)","#525d65",12,2)]
        if not compact:
            layers.append(rect(28,1044,3052,712,"url(#smoke)","#484f56",12,2))
            layers += [path("M 365 1060 V 1730","#414c50",2),path("M 45 1747 H 3055","#252f37",2)]
        for x in (56,3052):
            layers += [path(f"M {x} 151 V 883","#43304a",7),path(f"M {x} 151 V 883",PINK,2)]
            layers.append(path(f"M {x} 152 V 239","#fa85bb",2.8))
        for x in (446,1122,1815,2552,2935):
            layers.append(path(f"M {x} 150 V 801","#4a545b",2,attrs='opacity=".55"'))
        layers.append(path("M 1993 602 H 2514","#4a545b",2,attrs='opacity=".62"'))
        layers += [label(1230,69,"KOWLOON STREET-DECK",62,IVORY,"start"),
                   self.routing()]
        for item in LAYOUT["text"]:
            x,y = item["at"]
            word = item["text"]
            # Captions shift away from selector legends and each other without moving hits.
            if word in {"RANGE","WAVEFORM","POLES","LOUDNESS CONTOUR"}:
                y -= 13
            if word=="FILTER" and y < 120:
                y -= 13
            if (word,y) in {("OSCILLATOR",212),("EXTERNAL",144),("FILTER",408),("KEYBOARD",603)}:
                y -= 6
            if word=="CONTROL" and x>1800:
                y += 5
            layers.append(label(x,y+130,word,item.get("size",19)))
        return layers

    def full(self, page="global", *, compact=False, standalone=False, plate=False, conditional=False, macro=False,
             quality="lo"):
        layers = self.cabinet(compact)
        if plate:
            for key in ("fixture.nameplate","fixture.screw.1","fixture.screw.2","fixture.screw.3",
                        "fixture.screw.4","phones","fixture.glide_jack","fixture.decay_jack"):
                layers.append(self.part(CONTROLS[key],dim=key.endswith("_jack") or key=="phones"))
            return layers
        for entry in CONTROLS.values():
            key, surface = entry["id"],entry["surface"]
            if surface=="upper":
                if entry["kind"]=="button" and not conditional:
                    continue
            elif surface=="rail":
                if key=="rail.fx" and not standalone:
                    continue
            elif surface=="standalone":
                if not standalone:
                    continue
            elif compact or surface=="presets" or surface not in {page,"window","macro" if macro else "wheels"}:
                continue
            value = self.value(entry,page)
            if key in {"quality","quality_indicator"}:
                value = quality
            if key=="quality_indicator" and quality=="hidden":
                continue
            selected = (not compact and key in {"rail.panel",f"rail.{page}"}) or key in {
                "global.voice_mode.mono","global.stereo_mode.scatter"}
            if conditional and key=="osc3_timed":
                selected = True
            dim = key in {"phones","fixture.glide_jack","fixture.decay_jack","voices","double","feedback"} or (
                conditional and key=="osc3_control") or key.startswith("macro") and key.endswith((".jack",".name"))
            layers.append(self.part(entry,value=value,selected=selected,dim=dim,effects=standalone,
                                    continuous=conditional and key in {"osc1_waveform","osc2_waveform","osc3_waveform"}))
        if compact:
            layers.append(path("M 3075 1029 l 17 -17 M 3083 1029 l 9 -9","#7c8b91",3))
        if not compact and not macro and page not in {"presets","fx"}:
            layers += [label(237,1417,"VELOCITY",18),path("M 53 1457 H 328","#3a4851",2)]
        if page=="global" and not compact:
            for x,y,word in [(673,1091,"VOICE MODE"),(1418,1091,"VOICES PLAYED AS"),
                             (1922,1091,"PLACEMENT"),(2641,1091,"AUTO GAIN"),
                             (589,1288,"VOICES"),(589,1512,"ENTROPY"),(1159,1288,"WIDTH"),
                             (1589,1288,"INNER"),(2019,1288,"DETUNE"),
                             (2641,1288,"DRIVE"),(2641,1512,"LEVEL")]:
                layers.append(label(x,y,word,23))
            for x,word in ((673,"VOICES"),(1673,"STEREO"),(2725,"OUTPUT")):
                layers.append(label(x,1715,word,34,GOLD))
        if page=="lfo" and not compact:
            for i in range(1,5):
                center = 370 + 677.5*(i-.5)
                for dx,y,word in [(-212,1256,"WAVEFORM"),(0,1256,"RATE"),(212,1256,"PHASE"),
                                  (-212,1503,"FADE"),(-66,1548,"OUT"),(146,1548,"MODULATES")]:
                    layers.append(label(center+dx,y,word,24))
                layers.append(label(center,1725,f"LFO {i}",28,GOLD))
                if i<4:
                    layers.append(path(f"M {center+338.75} 1060 V 1743","#46545c",2))
        if page in {"arp","exp"} and not compact:
            groups = {
                "arp": ["arp_rate","arp_octaves","arp_gate","arp_swing"],
                "exp": ["pressure_mod","pressure_filter","timbre_mod","timbre_filter","velocity_curve","velocity_floor",
                        "exp.input","exp.last","exp.response","exp.modulates"],
            }
            words = {"pressure_mod":"MODULATION","timbre_mod":"MODULATION","pressure_filter":"CUTOFF",
                     "timbre_filter":"CUTOFF","velocity_curve":"CURVE","velocity_floor":"FLOOR"}
            for key in groups[page]:
                e = CONTROLS[key]
                x,y = e["pos"]
                layers.append(label(x,y-(106 if e["kind"]=="knob" else 96 if key=="exp.response" else 55),
                                    words.get(key,e["label"]),24))
            if page=="arp":
                for x,word in [(555,"ARP"),(1114,"DIRECTION")]:
                    layers.append(label(x,1100,word,26,GOLD))
                layers.append(path("M 384 1305 H 3068","#515f64",2))
            else:
                for x,word in [(1310,"PRESSURE"),(2500,"TIMBRE")]:
                    layers.append(label(x,1373,word,32,GOLD))
                layers += [label(2511,1715,"VELOCITY",32,GOLD),
                           path("M 706 1062 V 1360 M 1920 1062 V 1730 M 390 1398 H 3068","#47565d",2),
                           path("M 855 1633 L 1263 1485","#5aa6a7",2)]
        if page=="fx" and not compact:
            for i in range(1,5):
                x,_ = CONTROLS[f"fx.slot{i}.name"]["pos"]
                layers.append(label(x,1070,f"SLOT {i}",23,GOLD))
        if page=="arp" and not compact:
            for entry in CONTROLS.values():
                if entry["surface"]=="global" and entry["pos"][1]>=1306:
                    key = entry["id"]
                    layers.append(self.part(entry,value=self.value(entry,"global"),
                                            dim=key in {"global.voices","voices","double"}))
        return layers

    @staticmethod
    def value(entry, page):
        key=entry["id"]
        if key=="rail.name":
            return "INIT"
        if key=="standalone.tempo":
            return "120 BPM"
        if key=="keyboard_range":
            return "F2 - C6"
        if key=="exp.input":
            return "MPE"
        if re.fullmatch(r"macro\d\.name",key):
            return key.split(".")[0].replace("macro","MACRO ")
        if key.endswith(".modulates"):
            return "NONE"
        if key.endswith(".scope"):
            return "wave"
        if key.startswith("global.") and entry["kind"]=="display":
            return {"global.voices":"", "global.detune":"OFF", "global.auto":"", "global.voice_field":"",
                    "global.inner":"OFF", "global.width":"OFF", "global.entropy":"OFF"}.get(key,"0.0")
        if key.endswith(".readout"):
            return "16" if key.startswith("arp_rate") else "0.0"
        if entry["surface"]=="fx" and key.endswith(".name"):
            return "+ ADD EFFECT"
        return ""


def write_svg(out, name, parts, height=FULL):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
           f'width="{WIDTH}" height="{height}"><g font-family="URW Gothic">{DEFS}'+
           "".join(parts)+'</g></svg>')
    (out/f"{name}.svg").write_text(svg)


def audio_dialog(proof, mode):
    layers = proof.full(standalone=True)
    layers += [rect(0,0,WIDTH,FULL,"#08090b",width=0).replace("/>",' opacity=".72"/>'),
               rect(360,155,2380,1480,"#171e25","#87939b",20,3),
               label(415,223,"AUDIO & MIDI",52,IVORY,"start"),
               label(415,294,"Audio backend · Click a value to choose",31,DIM,"start")]
    rows = [
        ("OUTPUT DEVICE","System default"), ("OUTPUT CHANNELS","Stereo 1 / 2"),
        ("EXTERNAL INPUT","DISABLED"), ("INPUT CHANNELS","Input is disabled"),
        ("SAMPLE RATE","Device default"), ("BUFFER REQUEST","256 frames"),
        ("MIDI INPUTS","Automatic"), ("MIDI CHANNEL","ALL"),
        ("TEMPO","120 BPM (applied at once)"),
    ]
    for i,(name,value) in enumerate(rows):
        y = 390+90*i
        layers += [rect(395,y,2310,78,"#202d34" if i==8 else "#10161c","#2e3941",8),
                   label(425,y+39,name,30,DIM,"start"),label(920,y+39,value,33,IVORY,"start"),
                   path(f"M 2628 {y+31} h 24 l -12 16 Z","none",0,GOLD)]
    layers.append(label(415,1240,"RUNNING   48000 Hz · actual callback 256 frames · buffer duration 5.33 ms",34,GOLD,"start"))
    if mode=="issue":
        layers += [label(415,1302,"Could not apply audio settings",27,PINK,"start"),
                   label(415,1341,"Audio thread has ordinary priority",24,GOLD,"start"),
                   label(415,1378,"Check operating system real-time scheduling",24,GOLD,"start")]
    layers.append(label(415,1420 if mode=="issue" else 1385,
                        "External input is adapted to the output clock. Changing settings briefly interrupts sound.",27,DIM,"start"))
    for x,w,name in [(405,285,"REFRESH"),(2030,305,"CANCEL"),(2375,315,"APPLY" if mode=="issue" else "DONE")]:
        layers.append(proof.keycap(x+w/2,1547.5,w,75,name,selected=name=="REFRESH"))
    if mode.startswith("tempo"):
        top, left, w = 783,895,1810
        values = list(range(40,90,5)) if mode=="tempo-first" else list(range(195,245,5))
        layers.append(rect(left,top,w,712,"#172129","#82939a",8,4))
        for i,value in enumerate(values):
            y=top+64*i
            if i==(0 if mode=="tempo-first" else 9):
                layers.append(rect(left+4,y,w-8,64,"#28434a",radius=3))
            layers.append(label(left+85,y+32,str(value)+" BPM",32,IVORY,"start"))
        layers += [path("M 1800 1423 v 72","#45545e",2),
                   label(925,1459,"↑ Previous page",27,DIM,"start"),
                   label(2675,1459,"Next page ↓",27,DIM,"end")]
    return layers


def preset_drawer(proof, mode):
    layers = proof.full("presets")
    layers.append(rect(30,1041,3048,714,"url(#smoke)","#545f66",10,2))
    for x,y,w,h in [(63,1092,687,47),(63,1151,687,597),(814,1092,1476,656),(2354,1285,678,463)]:
        layers.append(proof.display([x,y,x+w,y+h]))
    for x,caption in [(406,"FIND"),(1552,"PRESETS"),(2693,"PRESET")]:
        layers.append(label(x,1072,caption,26))
    for x,text in [(836,"ALL"),(946,"FACTORY"),(1135,"MINE"),(1250,"FAVOURITES")]:
        layers.append(proof.matrix(x,1110,text,4,color=AMBER,anchor="start"))
    options = ["INIT", "Init Lead", "Init Bass"]
    if mode=="midi":
        options = ["MIDI LEARN", "CUTOFF                 CC 74", "RESONANCE              CC 71",
                   "Select a control and move a MIDI controller."]
    for i,text in enumerate(options):
        layers.append(proof.matrix(832,1152+36*i,text,4,anchor="start"))
    state = {
        "preset-edit":"SAVE AS", "preset-delete":"DELETE THIS PRESET?",
        "midi":"LEARN · REMOVE · CANCEL",
        "presets":"INIT",
    }[mode]
    for key in ("init","rename","tags_button","delete","revert","save_as","restore","midi_learn","close"):
        entry = CONTROLS["presets."+key]
        x,y = entry["pos"]
        l,t,r,b = entry["hit"]
        word = "SAVE AS" if key=="save_as" else "MIDI LEARN" if key=="midi_learn" else entry["label"]
        layers.append(proof.keycap(x,y,r-l-8,b-t-8,word,selected=key=="midi_learn" and mode=="midi"))
    layers.append(proof.matrix(2368,1310,state,4,anchor="start"))
    return layers


def ultra_note(proof, split, compact):
    layers = proof.full(compact=compact,quality="ultra")
    lines = [
        "ULTRA · HIGH FIDELITY",
        "THE CIRCUIT'S MODEL, WITHIN -120 dBFS OF ITS NUMERICAL REFERENCE.",
        "ON MEASURED PATHS; CHAOTIC FEEDBACK CAN DIVERGE.",
    ]
    if split:
        lines += ["ON THIS COMPUTER ONE VOICE IS SPREAD OVER SIX THREADS AND",
                  "CAN BE PLAYED LIVE. WITH MULTIPLE VOICES OR TOO SMALL OF A BUFFER,",
                  "IT MAY DROP OUT.",
                  "IT IS MEANT FOR OFFLINE RENDERS (EXPORT, BOUNCE, FREEZE) AND SMALL",
                  "PROJECTS ON POWERFUL COMPUTERS."]
    else:
        lines += ["ONE VOICE TAKES UP TO A WHOLE CORE OF A FAST COMPUTER.",
                  "IT IS MEANT FOR OFFLINE RENDERS (EXPORT, BOUNCE, FREEZE) AND SMALL",
                  "PROJECTS ON POWERFUL COMPUTERS. PLAYED LIVE, IT MAY DROP OUT."]
    lines += ["RIGHT-CLICK QUALITY'S SWITCH TO HIDE ITS INDICATOR, OR SHOW IT.",
              "CLICK TO CLOSE"]
    x,y = CONTROLS["quality_indicator"]["pos"]
    layers += [raster("tesla-bezel-on.png",x-58,y-58,116,116),
               raster("tesla-lens-on.png",x-36,y-36,72,72),
               rect(1430,170,1510,37*len(lines)+18,"#131b21",GOLD,8,2)]
    for i,line in enumerate(lines):
        layers.append(label(2185,193+37*i,line,24,GOLD if i==0 else DIM if i>=len(lines)-2 else IVORY))
    return layers


def quality_view(proof, name):
    layers = proof.full(compact=True,quality=name)
    x,y = CONTROLS["quality_indicator"]["pos"]
    layers.append(circle(x,y,52,"#12151b","#767c80",3))
    pictures = {
        "lo": ("hamster-wheel.png", "hamster-asleep.png"),
        "hi": ("ultra-bezel-on.png", "ultra-lens-on.png"),
        "ultra": ("tesla-bezel-on.png", "tesla-lens-on.png"),
    }
    if name in pictures:
        rim, centre = pictures[name]
        inside = 34 if name=="lo" else 65
        layers += [raster(rim,x-50,y-50,100,100),raster(centre,x-inside/2,y-inside/2,inside,inside)]
    elif name=="closed":
        for i in range(6):
            layers.append(path(f"M {x-27} {y-24+10*i} h 54","#3a4249",4))
    return layers


def overlay_examples(proof, surface):
    if surface.startswith("settings"):
        standalone = surface in {"settings-standalone","settings-bend"}
        layers = proof.full(compact=True,standalone=standalone)
        group_rows = [
            ["LOOK","REALISTIC","CLASSIC","KOWLOON STREET-DECK","LETTERING","STANDARD","LARGE"],
            ["TICKS & TITLES","STANDARD","QUIET","FREQUENCY DIALS","SEMITONES","HARDWARE"],
            ["WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON","MOD WHEEL SOURCE","CHOOSE SOURCE…","MPE","INPUT & TIMBRE…"],
        ]
        if surface=="settings-standalone":
            group_rows.append(["STANDALONE","AUDIO & MIDI…","AGENTS","ALLOW","OFF","COPY SETUP: CLAUDE CODE"])
        submenus = {
            "settings-size":["SIZE","75%","100%","125%","150%","200%","FIT TO SCREEN"],
            "settings-wheel":["MOD WHEEL SOURCE","MOD WHEEL","OTHER MIDI CC…"],
            "settings-mpe":["MPE","INPUT","TIMBRE REST"],
            "settings-bend":["PITCH WHEEL","MIDI BEND RANGE"],
        }
        if surface in submenus:
            group_rows = [submenus[surface]]
        width = 30+393*len(group_rows)
        left = 3055-width
        layers.append(rect(left,622,width,395,"#151e25","#768287",8,3))
        for col,group in enumerate(group_rows):
            for i,word in enumerate(group):
                layers.append(label(left+28+393*col,657+44*i,word,26,GOLD if i==0 else IVORY,"start"))
        return layers, COMPACT
    if surface in {"parameter_menu","glide-menu","quality-menu"}:
        layers = proof.full(compact=True)
        x,y,head,items = {
            "parameter_menu":(1035,300,"OSCILLATOR-1 WAVEFORM",["STEPPED","CONTINUOUS"]),
            "glide-menu":(205,410,"GLIDE",["NORMAL","LONG (×5)"]),
            "quality-menu":(2375,388,"QUALITY",["SHOW INDICATOR","HIDE INDICATOR"]),
        }[surface]
        layers.append(rect(x,y,510,52*(len(items)+1),"#151e25","#768287",8,3))
        for i,word in enumerate([head]+items):
            layers.append(label(x+24,y+25+i*52,word,25,GOLD if i==0 else IVORY,"start"))
        return layers, COMPACT
    if surface in {"lfo_menu", "modulation_overlay"}:
        layers = proof.full("lfo")
        if surface=="lfo_menu":
            layers.append(rect(720,1050,530,270,"#151e25","#768287",8,3))
            for i,word in enumerate(["LFO 1","WAVEFORM: CONTINUOUS","REVERSE","COLOUR","EDGES"]):
                layers.append(label(750,1083+48*i,word,25,GOLD if i==0 else IVORY,"start"))
        else:
            layers += [path("M 642.75 1612 C 680 1780 2081 958 2081 300", CYAN,4),
                       circle(2081,300,69,"none",CYAN,4),
                       rect(2135,393,390,115,"#151e25",CYAN,8,3),
                       label(2152,421,"LFO 1 → CUTOFF",28,CYAN,"start"),
                       label(2152,470,"DEPTH  +0.25",26,IVORY,"start")]
        return layers,FULL
    if surface in {"notices","notices-compact"}:
        compact = surface=="notices-compact"
        layers = proof.full(compact=compact)
        height = COMPACT if compact else FULL
        top,bottom = (60,986) if compact else (155,1635)
        layers.append(f'<g opacity=".72">{rect(0,0,WIDTH,height,"#08090b")}</g>')
        layers += [rect(360,top,2380,bottom-top,"#151e25","#768287",20,4),
                   label(415,top+68,"WHAT'S NEW",52,GOLD,"start"),
                   label(415,top+141,"CA-72 · Release notes",31,DIM,"start"),
                   label(455,top+251,"CHANGES",36,GOLD,"start"),
                   label(455,top+319,"·  The lower panel and preset drawer fit the current window.",33,IVORY,"start"),
                   rect(2692,top+220,10,bottom-top-435,"#242f34",radius=5),
                   rect(2692,top+220,10,137,"#6b797f",radius=5),
                   proof.keycap(2532.5,bottom-87.5,315,75,"GOT IT")]
        return layers,height
    if surface=="standalone-error":
        x,y,h = 1194,380,210
        return [
            rect(0,0,WIDTH,COMPACT,"#101318"),
            rect(x,y,720,h,"#151e25","#768287",8,2),
            label(x+32,y+39,"CA-72 could not finish",26,IVORY,"start"),
            label(x+32,y+81,"No usable audio output is available.",18,DIM,"start"),
            label(x+32,y+105,"Check the system audio device and restart CA-72.",18,DIM,"start"),
            proof.keycap(x+620,y+h-39,136,38,"CLOSE"),
        ],COMPACT
    if surface=="fx_browser":
        layers = proof.full("fx",standalone=True)
        layers += [rect(410,1185,1480,510,"#151e25","#768287",8,3),
                   proof.display([430,1205,1870,1675])]
        for i,word in enumerate(["FIND", "NAME · MAKER · TYPE · RECENT", "No effects found", "RETRY"]):
            layers.append(proof.matrix(449,1228+40*i,word,4,anchor="start"))
        return layers,FULL
    if surface=="fx_pins":
        layers = proof.full("fx",standalone=True)
        layers.append(proof.display([405,1095,805,1147],"EFFECT"))
        for entry in CONTROLS.values():
            key = entry["id"]
            if key.startswith("fx.slot1.pin") and not key.endswith((".menu",".value")):
                x,y = entry["pos"]
                layers.append(proof.display([x-71,1217,x+71,1257],"GAIN"))
                layers.append(proof.part(entry))
                layers.append(proof.matrix(x,y+90,"0.0",4))
        return layers,FULL
    raise ValueError(surface)


def parts_study(proof):
    parts = [rect(10,8,3088,FULL-16,"url(#smoke)","#414d55",15,3),
             label(62,82,"PARTS AND TRAVEL",54,IVORY,"start")]
    samples = [
        ("tune","ROTARY POT"), ("filter_mode","DETENT SELECTOR"), ("main_output","ROCKER"),
        ("quality","THREE-POSITION LEVER"), ("mod_wheel","WHEEL"), ("lfo1_level","ROUTING JACK"),
        ("phones","DIMMED PHONES"), ("power","POWER"), ("fixture.screw.1","SCREW"),
        ("resize_grip","RESIZE GRIP"), ("rail.save","RELEASED BUTTON"), ("rail.save","DEPRESSED BUTTON"),
        ("key.1","RELEASED NATURAL"), ("key.1","DEPRESSED NATURAL"),
        ("key.2","RELEASED SHARP"), ("key.2","DEPRESSED SHARP"),
        ("rail.name","DOT-MATRIX GLASS"), ("global.drive","SEVEN-SEGMENT GLASS"),
    ]
    for i,(key,caption) in enumerate(samples):
        x = 280+i%6*505
        y = (270,655,1130)[i//6]
        e=CONTROLS[key]
        sx,sy=e["pos"]
        scale = .42 if key.startswith("key.") else 1.2
        value = "INIT" if key=="rail.name" else "12.3" if key=="global.drive" else ""
        if key=="rail.name":
            art = proof.display([sx-172,sy-25,sx+172,sy+25],value,pitch=5)
        else:
            art = proof.part(e,depressed=caption.startswith("DEPRESSED"),value=value)
        parts += [f'<g transform="translate({x} {y}) scale({scale}) translate({-sx} {-sy})">{art}</g>',
                  label(x,y+200,caption,24,GOLD)]
    for x,name,assets in [(330,"LO · HAMSTER",["hamster-wheel.png","hamster-asleep.png"]),
                          (890,"HI · AMBER LAMP",["ultra-bezel-on.png","ultra-lens-on.png"]),
                          (1450,"ULTRA · TESLA COIL",["tesla-bezel-on.png","tesla-lens-on.png"])]:
        parts.append(circle(x,1537,98,"#0c1014","#61686b",4))
        for i,asset in enumerate(assets):
            size = 166 if i==0 else 62 if "hamster" in asset else 101
            parts.append(raster(asset,x-size/2,1537-size/2,size,size))
        parts.append(label(x,1675,name,27,GOLD))
    for i,drive in enumerate((0,22,55,100)):
        x=1990+246*i
        parts += [circle(x,1537,49,"#1a1d20","#536066",5),
                  circle(x,1537,35,("#302437","#654462","#be507d","#f985b6")[i]),
                  label(x,1675,f"LED {drive}%",27,GOLD)]
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materials-source", type=Path, required=True,
                        help="plugin-kit-materials src/lib.rs at the revision pinned in Cargo.lock")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rasterize", action="store_true")
    options = parser.parse_args()
    options.output.mkdir(parents=True,exist_ok=True)
    proof = Proof(options.materials_source.read_text())
    views = {}
    for page in ("global","keys","lfo","arp","exp","fx"):
        views[page] = proof.full(page,standalone=page=="fx"),FULL
    views["macro"] = proof.full("global",macro=True),FULL
    views["compact"] = proof.full(compact=True),COMPACT
    views["standalone-compact"] = proof.full(compact=True,standalone=True),COMPACT
    views["conditional-upper"] = proof.full(compact=True,conditional=True),COMPACT
    for state in ("lo","hi","ultra","closed"):
        views[f"quality-{state}"] = quality_view(proof,state),COMPACT
    views["quality-hidden"] = proof.full(compact=True,quality="hidden"),COMPACT
    views["static-plate"] = proof.full(plate=True),FULL
    views["ultra-single-core"] = ultra_note(proof,False,True),COMPACT
    views["ultra-split-voice"] = ultra_note(proof,True,False),FULL
    views["parts-travel"] = parts_study(proof),FULL
    for view in ("presets","preset-edit","preset-delete","midi"):
        views[view] = preset_drawer(proof,view),FULL
    for view in ("normal","issue","tempo-first","tempo-last"):
        views["audio-midi-"+view] = audio_dialog(proof,view),FULL
    for view in ("settings","settings-standalone","settings-size","settings-wheel","settings-mpe",
                 "settings-bend","quality-menu","glide-menu","parameter_menu","lfo_menu",
                 "modulation_overlay","notices","notices-compact","standalone-error","fx_browser","fx_pins"):
        views[view] = overlay_examples(proof,view)
    for name,(parts,height) in views.items():
        write_svg(options.output,name,parts,height)
        if options.rasterize:
            for width in (1380,3840):
                h=round(height*width/WIDTH)
                subprocess.run(["rsvg-convert","-w",str(width),"-h",str(h),
                                "-o",str(options.output/f"{name}-{width}.png"),
                                str(options.output/f"{name}.svg")],check=True)
        print(f"{name}: viewBox {WIDTH}×{height} | 1380×{round(height*1380/WIDTH)} | 3840×{round(height*3840/WIDTH)}")


if __name__ == "__main__":
    main()
