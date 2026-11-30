#!/usr/bin/env python3
"""Generate the Celadon Kiln SVGs and static source replay. Requires Python 3.11+ and hb-shape."""
import argparse
from collections import Counter
from functools import lru_cache
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
OUT = ROOT / "design"
CLAY, SLIP, COBALT, GLASS, AMBER = "#705342", "#e4cdb0", "#193c55", "#211e1b", "#ff7028"
PALE, GREEN, CORK = "#c3d3ba", "#83a992", "#a97146"
W, H, SPLIT, RAIL_Y = 3108, 1775, 1041, 980
SOURCE = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"


def rect(x, y, w, h, fill, rx=0, **attrs):
    extra = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rx}" fill="{fill}" {extra}/>'


def circle(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


@lru_cache(maxsize=None)
def glyph_box(word, size):
    raw = subprocess.check_output(
        ["hb-shape", "-O", "json", "--show-extents", str(FONT), word], text=True
    )
    x = 0
    boxes = []
    for g in json.loads(raw):
        if g["w"] or g["h"]:
            left = x + g["dx"] + g["xb"]
            top = g["dy"] + g["yb"]
            boxes.append((left, top + g["h"], left + g["w"], top))
        x += g["ax"]
    s = size / 1000
    return (
        (min(a[0] for a in boxes) - x / 2) * s,
        min(a[1] for a in boxes) * s,
        (max(a[2] for a in boxes) - x / 2) * s,
        max(a[3] for a in boxes) * s,
    )


def caption(word, x, cy, size=24, fill=COBALT):
    icons = {"◀": "M7 -10L-7 0 7 10Z", "▶": "M-7 -10L7 0 -7 10Z",
             "☆": "M0 -11L3 -4 11 -3 5 2 7 10 0 6 -7 10 -5 2 -11 -3 -3 -4Z",
             "⚙": "M-9 -8H9V8H-9ZM-4 -4H4V4H-4Z",
             "⌨": "M-12 -8H12V8H-12ZM-7 3H7V5H-7Z",
             "▾": "M-8 -5H8L0 5Z", "−": "M-8 -1.5H8V1.5H-8Z"}
    if word in icons:
        return (f'<path aria-label="{word}" d="{icons[word]}" transform="translate({x} {cy})" '
                f'fill="{fill}" fill-rule="evenodd"/>')
    _, bottom, _, top = glyph_box(word, size)
    return (f'<text x="{x:.3f}" y="{cy + (top + bottom) / 2:.3f}" font-size="{size}" '
            f'fill="{fill}">{escape(word)}</text>')


def panel_item(item, labels=True):
    x, y = item["pos"]
    l, t, r, b = item["hit"]
    kind, label = item["kind"], item["label"]
    if kind in ("knob", "selector"):
        radius = min(r - l, b - t) / 2 - 8
        shape = circle(x, y, radius, CLAY) + circle(x, y, radius * .69, CORK, "#503b31")
        return shape + (caption(label, x, t - 12, 21) if labels and label else "")
    if kind == "display" or kind == "field":
        shape = rect(l, t, r-l, b-t, CLAY, 7) + rect(l+5, t+5, r-l-10, b-t-10, GLASS, 4)
        return shape
    if kind == "jack":
        return circle(x, y, min(r-l, b-t)*.38, "#535650") + circle(x, y, min(r-l, b-t)*.23, GLASS)
    if kind == "lamp":
        return circle(x, y, min(r-l, b-t)*.41, GLASS) + circle(x, y, min(r-l, b-t)*.29, "#685950")
    if kind == "wheel":
        return rect(l, t, r-l, b-t, GLASS, 12) + rect(x-26, t+9, 52, b-t-18, CORK, 8)
    if kind == "white_key" and "stem" in item:
        sl, sr = item["stem"]
        notch = t+(b-t)*.66+5
        path = f"M{sl} {t}H{sr}V{notch}H{r}V{b}H{l}V{notch}H{sl}Z"
        return f'<path d="{path}" fill="#f4e9d2" stroke="{CLAY}" stroke-width="1.5"/>'
    if kind == "grip":
        return '<path d="M3040 1762l55-36m-38 36 38-24m-20 24 20-13" stroke="#193c55" stroke-width="4"/>'
    fill = SLIP if kind != "black_key" else "#334741"
    shape = rect(l, t, r-l, b-t, CLAY, 6) + rect(l+4, t+4, r-l-8, b-t-8, fill, 5)
    if labels and label and kind not in ("black_key", "white_key"):
        size = 21
        while len(label) > 1 and glyph_box(label, size)[2] - glyph_box(label, size)[0] > r-l-13 and size > 13:
            size -= 1
        shape += caption(label, (l+r)/2, (t+b)/2, size)
    return shape


def placement(id_, kind, label, x, y, w, h):
    return {"id": id_, "kind": kind, "label": label, "pos": [x, y],
            "hit": [x-w/2, y-h/2, x+w/2, y+h/2]}


def document(name, body, y=0, height=H, width=W, logical_width=1380):
    description = f"Celadon Kiln — {name}. Flat placement proof with inactive hardware and blank live fields."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{logical_width}" height="{round(height*logical_width/width)}" '
        f'viewBox="0 {y} {width} {height}"><title>{escape(description)}</title>'
        '<g font-family="URW Gothic, sans-serif" font-weight="600" text-anchor="middle">\n'
        + "\n".join(body) + "\n</g></svg>\n"
    )


def emit(name, body, **view):
    (OUT / "proofs" / f"{name}.svg").write_text(document(name, body, **view))


def upper_controls(snapshot):
    rows = []
    for c in SOURCE["control"]:
        id_ = c["param"]
        x, y = c["at"]
        kind = snapshot[id_]["kind"]
        if kind == "knob":
            w = h = 146 if c.get("big") else 124
        elif kind == "selector":
            w = h = 120
        elif kind == "button":
            w, h = 60, 24  # the cap, not the larger shared note/MOD hit region
        else:
            w, h = c["size"]
        label = "MOD" if "_shape_mod" in id_ else ""
        rows.append(placement(id_, kind, label, x, y+130, w, h))
    fx = SOURCE["fixtures"]
    for key, kind, w, h in (("power", "switch", 52, 128), ("lamp", "lamp", 80, 80),
                            ("overload", "lamp", 48, 48), ("ultra", "display", 116, 96)):
        x, y = fx[key]
        rows.append(placement(key, kind, "", x, y+130, w, h))
    return rows


def print_upper(themed=True):
    labels = []
    for c in SOURCE["text"]:
        x, y = c["at"]
        if c["text"] == "PHONES":
            continue  # a separate dormant fixture study
        cy = y+130
        if themed and c["text"] == "FILTER MODE":
            cy = 520
        if themed and c["text"] in ("RANGE", "WAVEFORM", "POLES"):
            cy -= 5
        labels.append((c["text"], x, cy, c.get("size", 19)))
    for c in SOURCE["title"]:
        a, b = c["span"]
        labels.append((c["text"], (a+b)/2, c["baseline"]+120, 31))
    if not themed:
        return labels
    labels.sort(key=lambda entry: entry[2])
    # Spread two lines whose glyph boxes have less than a half-cap of clearance.
    for i, (word, x, y, size) in enumerate(labels):
        for previous, px, py, ps in labels[:i]:
            l, bottom, r, top = glyph_box(word, size)
            pl, pb, pr, pt = glyph_box(previous, ps)
            clearance = max(top-bottom, pt-pb)*.5
            dx = max(x+l, px+pl)-min(x+r, px+pr)
            dy = y-py-(top-bottom+pt-pb)/2
            if dx < clearance and abs(y-py) < 34 and dy < clearance:
                y += clearance - dy + .1
        labels[i] = (word, x, y, size)
    return labels


def selector_marks(controls):
    art = (PANEL / "src/art.rs").read_text()
    parts = []
    for item in controls:
        key = item["id"]
        if item["kind"] != "selector":
            continue
        if key.endswith("_range"):
            set_ = "RANGES"
        elif key == "filter_mode":
            set_ = "MODES"
        elif key == "filter_poles":
            set_ = "POLES"
        else:
            set_ = "WAVES3" if key == "osc3_waveform" else "WAVES12"
        row = re.search(rf"const {set_}: .*?= \[([^\]]+)\]", art)[1]
        cx, cy = item["pos"]
        for i, token in enumerate(row.split(", ")):
            if token == '""':
                continue
            a = radians(-83.75 + 33.5*i)
            x, y = cx+92*sin(a), cy-92*cos(a)
            parts.append(f'<path d="M{cx+61*sin(a):.3f} {cy-61*cos(a):.3f} '
                         f'L{cx+70*sin(a):.3f} {cy-70*cos(a):.3f}" stroke="{COBALT}" stroke-width="3"/>')
            if token.startswith('"'):
                parts.append(caption(token.strip('"'), x, y, 15))
            else:
                path = re.search(rf'const {token}: &str = "([^"]+)"', art)[1]
                parts.append(f'<path d="{path}" transform="translate({x:.3f} {y:.3f}) scale(.75)" '
                             f'fill="none" stroke="{COBALT}" stroke-width="3.5"/>')
    return parts


def upper(snapshot, themed=True, standalone=False, conditional=False):
    face = [rect(0, 0, W, 925, CLAY), rect(15, 14, W-30, 101, "#ac8265", 12)]
    face += [rect(15, 130, W-30, 795, SLIP if themed else "#c4bcaf")]
    if themed:
        for left, right, fill in ((28, 448, "#dbc5a9"), (455, 1120, "#e7d5b7"),
                                  (1128, 1811, "#d8dbc0"), (1819, 2572, PALE),
                                  (2580, 2957, GREEN), (2965, 3080, PALE)):
            face += [rect(left, 138, right-left, 730, fill, 34)]
        face += [f'<path fill="none" stroke="{COBALT}" stroke-width="7" '
                 'd="M640 893 Q875 882 1124 893 T1640 893 T2170 893 T2775 893"/>']
        for x, word in ((720, "SOURCES"), (1330, "MIXER"), (1910, "FILTER"),
                        (2350, "AMPLIFIER"), (2780, "OUTPUT")):
            face.append(rect(x-125, 874, 250, 38, PALE if x<2500 else GREEN, 15))
            face.append(caption(word, x, 893, 25))
        for x in (1090, 1620, 2130, 2560):
            face.append(f'<path d="M{x-18} 882l18 11-18 11z" fill="{COBALT}"/>')
    else:
        face += [f'<path d="M{x} 143V910" stroke="#807a6b" stroke-width="3"/>' for x in (445,1122,1908,2578)]
    face += [panel_item(c) for c in upper_controls(snapshot)
             if conditional or not c["id"].endswith(("_shape_mod", "_timed"))]
    face += selector_marks(upper_controls(snapshot))
    face += [caption(*row) for row in print_upper(themed)]
    x, y = SOURCE["fixtures"]["plate"]
    face += [rect(x, y+130, 261, 82, SLIP, 12), caption("CA-72", x+130.5, y+171, 41)]
    face += [circle(x, y+130, r, "#585049") for x,y,r in SOURCE["fixtures"]["screws"]]
    if standalone:
        x = W - SOURCE["fixtures"]["plate"][0] - 261
        y = SOURCE["fixtures"]["plate"][1]+130+41
        face += [panel_item(placement("tempo", "display", "", x+130.5, y, 261, 82))]
        face += [panel_item(placement(word, "button", word, x+318+i*100, y, 86, 62))
                 for i, word in enumerate(("⌨", "MIDI", "PANIC"))]
    return face


def rail(standalone=False):
    source = (PANEL / "src/strip.rs").read_text()
    table = source.split("const KEYS_FX:" if standalone else "const KEYS:")[1].split("];")[0]
    words = {"Keyboard": "KEYS", "Mpe": "EXP", "Prev": "◀", "Next": "▶", "Star": "☆",
             "Settings": "⚙"}
    parts = [rect(0, 925, W, 116, "#b4c4ab"), rect(15, 928, W-30, 5, CLAY)]
    parts += [panel_item(placement("name", "display", "", 262+w/2, RAIL_Y, w, 50))
              for w in [1582 if standalone else 1682]]
    for x, w, target in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", table):
        parts.append(panel_item(placement(target, "button", words.get(target, target.upper()),
                                          float(x), RAIL_Y, float(w), 62)))
    return parts


def lower(snapshot, page="global", left="wheels"):
    parts = [rect(0, SPLIT, W, H-SPLIT, CLAY),
             rect(15, SPLIT, W-30, H-SPLIT-15, PALE, 12),
             rect(29, 1054, 326, 696, "#d9c3a6", 18)]
    basins = {"global": (370, 976, 2370, 3080), "lfo": (370, 1047.5, 1725, 2402.5, 3080),
              "exp": (370, 700, 1920, 3080), "keys": (370, 3080)}
    for i, (a, b) in enumerate(zip(basins[page], basins[page][1:])):
        parts.append(rect(a+4, 1051, b-a-8, 706, ("#ced9bf", "#b9ceaf", "#a8c4a6")[i%3], 15))
    for surface in (left, page):
        items = [c for c in snapshot.values() if c["surface"] == surface]
        # Accidentals have source hit priority. Paint the naturals first.
        for item in sorted(items, key=lambda c: c["kind"] == "black_key"):
            label = item["label"]
            id_ = item["id"]
            if id_.startswith("lfo"):
                label = re.sub(r"^LFO \d ", "", label).split(" (")[0]
                if id_.endswith("_polarity"):
                    label = "BI / UNI"
            if id_ in ("octave_down", "octave_up"):
                label = "−" if id_ == "octave_down" else "+"
            if id_ == "double":
                label = "DETUNE"
            if id_ in ("note_priority", "retrigger"):
                label = ""
            if surface == "macro":
                label = ""
            if item["kind"] == "white_key":
                n = int(id_.split(".")[1])
                before, after = (snapshot.get(f"key.{neighbour}") for neighbour in (n-1,n+1))
                l,_,r,_ = item["hit"]
                left_edge = before["hit"][2]+3 if before and before["kind"] == "black_key" else l
                right_edge = after["hit"][0]-3 if after and after["kind"] == "black_key" else r
                item = dict(item, stem=(left_edge, right_edge))
            parts.append(panel_item(dict(item, label=label)))
    if left == "wheels":
        parts.extend(caption(word, x, y, 21) for word,x,y in (
            ("NOTE PRIORITY",256,1139), ("LOW / LAST / HIGH",256,1057), ("RETRIGGER",126,1188),
            ("VELOCITY",198,1395),
            ("PITCH",124,1742), ("MODULATION",246,1742)))
    if page == "global":
        for x, word in ((673, "VOICES"), (1673, "STEREO"), (2725, "OUTPUT")):
            parts.append(caption(word,x,1716,31))
        for x, word in ((673,"MODE"), (1418,"VOICES PLAYED AS"), (1928,"PLACEMENT"),
                        (2641,"AUTO GAIN")):
            parts.append(caption(word,x,1094))
    if page == "lfo":
        for i in range(4):
            parts.append(caption(f"LFO {i+1}",722.75+i*677.5,1725))
    if page == "exp":
        for id_ in ("exp.input","exp.last","exp.response","exp.modulates"):
            c = snapshot[id_]
            parts.append(caption(c["label"],c["pos"][0],c["hit"][1]-19))
        for x, word in ((1180,"PRESSURE"), (2371,"TIMBRE"), (2360,"VELOCITY")):
            parts.append(caption(word,x,1308 if word!="VELOCITY" else 1700,30))
    parts.append(panel_item(snapshot["resize_grip"]))
    return parts


def drawer(snapshot, with_midi=False):
    parts = [rect(0, SPLIT, W, H-SPLIT, CLAY), rect(15,SPLIT,W-30,H-SPLIT-13,PALE,15)]
    for x, y, w, h in ((63,51,687,47),(63,110,687,597),
                        (814,51,1476,656),(2354,244,678,463)):
        parts.append(panel_item(placement("glass","display","",x+w/2,SPLIT+y+h/2,w,h)))
    for x, word in ((122,"FIND"), (903,"PRESETS"), (2421,"PRESET")):
        parts.append(caption(word,x,SPLIT+31,26))
    for item in snapshot.values():
        if item["surface"] == "presets" and item["kind"] == "button" and item["id"] != "presets.update":
            parts.append(panel_item(item))
    if with_midi:
        parts.extend(dots(word, x, y, 4) for word,x,y in (
            ("MIDI ASSIGNMENTS",823,1100), ("RESERVED",75,1161),
            ("LEARN",75,1201), ("REMOVE",75,1237), ("CANCEL",75,1273)))
    else:
        x = 830
        for word in ("ALL","FACTORY","MINE","FAVORITES"):
            parts.append(dots(word,x,1100,4))
            x += (len(word)+3)*24
    return parts


def settings(base, compact=False):
    # Same key anchor and viewport fit as the editor. Column widths are proof measurements.
    groups = (("LOOK","REALISTIC","CLASSIC","LETTERING","STANDARD","LARGE"),
              ("TICKS & TITLES","STANDARD","QUIET","FREQUENCY DIALS","SEMITONES","HARDWARE"),
              ("WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: OFF",
               "MOD WHEEL SOURCE","MOD WHEEL…","MPE","INPUT & TIMBRE…"))
    size, row, column = 26, 52, 520
    w = len(groups)*column
    h = (max(map(len,groups))+1)*row+10
    x, y = 3055-w, (SPLIT-h if compact else 1017)
    parts = base + [rect(x,y,w,h,GLASS,17,stroke=CLAY,stroke_width=4),
                    caption("SETTINGS · CA-72",x+w/2,y+row/2,27,SLIP)]
    for i, group in enumerate(groups):
        for j, word in enumerate(group):
            parts.append(caption(word,x+(i+.5)*column,y+(j+1.5)*row,size,SLIP))
    return parts


def lower_drawer(snapshot, base, surface):
    depth = {"arp":265, "fx":170, "fx-pins":370}[surface]
    parts = base + [rect(372,SPLIT,2708,depth,"#afc4a8",14,stroke=CLAY,stroke_width=4)]
    if surface == "arp":
        parts += [caption("ARPEGGIATOR",610,1273,29), caption("DIRECTION",1100,1100)]
    wanted = {"fx","fx_pins"} if surface == "fx-pins" else {surface}
    for item in snapshot.values():
        if item["surface"] not in wanted:
            continue
        if item["surface"] == "fx_pins" and item["id"].endswith(".menu"):
            # The disclosure is part of the same display.
            x,y = item["pos"]
            parts.append(caption("▾",x,y,21,SLIP))
        else:
            parts.append(panel_item(item, labels=item["surface"] != "fx_pins"))
        if item["surface"] == "fx" and item["id"].endswith(".name"):
            x,_ = item["pos"]
            slot = item["id"][7]
            parts.append(caption(f"FX {slot}",x,1070))
    return parts


def audio_midi(base):
    parts = base + [rect(0,0,W,H,"#211e1b",opacity=".72"),
                    rect(360,155,2380,1480,GLASS,20,stroke=CLAY,stroke_width=4),
                    caption("AUDIO & MIDI",1550,220,52,SLIP)]
    rows = ("OUTPUT DEVICE","OUTPUT CHANNELS","EXTERNAL INPUT","INPUT CHANNELS","SAMPLE RATE",
            "BUFFER REQUEST","MIDI INPUTS","MIDI CHANNEL","TEMPO")
    for i, word in enumerate(rows):
        y = 390+i*90
        parts += [caption(word,645,y+38,31,SLIP),rect(920,y,1720,74,"#423831",8),
                  caption("▾",2605,y+38,25,SLIP)]
    parts += [panel_item(placement(word,"button",word,x+w/2,1547.5,w,75))
              for word,x,w in (("REFRESH",405,285),("CANCEL",2030,305),("DONE",2375,315))]
    return parts


def release_notes(base, compact=False):
    height = SPLIT if compact else H
    top, bottom = (60,height-55) if compact else (155,height-140)
    parts = base + [rect(0,0,W,height,GLASS,opacity=".72"),
                    rect(360,top,2380,bottom-top,GLASS,20,stroke=CLAY,stroke_width=4),
                    caption("WHAT’S NEW",1550,top+80,52,SLIP),
                    rect(400,top+180,2270,bottom-top-333,"#2e2925",8),
                    rect(2692,top+180,10,bottom-top-333,"#6b5141",3)]
    parts.append(panel_item(placement("close","button","GOT IT",2532.5,bottom-87.5,315,75)))
    return parts


def startup_error():
    body = [rect(0,0,720,186,GLASS),
            caption("CA-72 could not finish",160,39,26,SLIP),
            panel_item(placement("close","button","CLOSE",620,147,136,38))]
    return document("standalone startup error", body, height=186, width=720, logical_width=720)


def value_entry(base):
    x, y, size = 2081, 300, 28
    w, h = size*8, size*2.2
    return base + [rect(x-w/2,y-h/2,w,h,GLASS,6,stroke=AMBER,stroke_width=2),
                   dots("440",x-w/2+size*.6,y-h/2+size*.55,4),
                   caption("Hz",x+w/2-37,y+7,22,SLIP)]


def kit_font(kit):
    path = kit / "crates/plugin-kit-materials/src/lib.rs"
    source = path.read_text().split("const ASCII:")[1].split("= [",1)[1].split("];",1)[0]
    arrays = re.findall(r"\[((?:0x[\da-fA-F]+,? ?){7})\]",source)
    if len(arrays) != 95:
        raise ValueError(f"Expected 95 ASCII glyphs in {path}, got {len(arrays)}")
    return {chr(32+i): [int(n,16) for n in re.findall(r"0x[\da-fA-F]+",seq)]
            for i,seq in enumerate(arrays)}


def dots(word,x,y,pitch):
    parts = []
    for i, ch in enumerate(word):
        for row,bits in enumerate(FONT_DOTS[ch]):
            for col in range(5):
                if bits & (16 >> col):
                    parts.append(circle(x+pitch*(6*i+col),y+pitch*row,pitch*.38,AMBER))
    return f'<g aria-label="{escape(word)}">'+ "".join(parts) + "</g>"


def seven(x,y,lit):
    # Worn compositor proportions and skew. Lit characters are only used in the study.
    w, h, t = 44*.68, 84*.64, 44*.19
    hx, y1, y2, y3, y4 = t/2+1.3,t/2+1.2,h/2-1.2,h/2+1.2,h-t/2-1.2
    segments = {"a":(hx,0,w-2*hx,t),"g":(hx,h/2-t/2,w-2*hx,t),"d":(hx,h-t,w-2*hx,t),
                "f":(0,y1,t,y2-y1),"b":(w-t,y1,t,y2-y1),
                "e":(0,y3,t,y4-y3),"c":(w-t,y3,t,y4-y3)}
    return f'<g transform="translate({x} {y}) skewX(-7)">'+"".join(
        rect(*box, AMBER if key in lit else "#41352e", t/2) for key,box in segments.items())+"</g>"


def parts_study(snapshot):
    parts = [rect(0,0,W,570,PALE,18)]
    specimens = (("knob","tune","KNOB"),("selector","osc1_range","SELECTOR"),
                 ("switch","osc1_on","ROCKER"),("toggle","quality","TOGGLE"),
                 ("wheel","pitch_wheel","WHEEL"),("jack","velocity_jack","SOURCE JACK"),
                 ("lamp","lamp","LAMP"),("button","rail.save","BUTTON"),
                 ("display","global.width","SEVEN SEGMENTS"),("display","keyboard_range","DOT MATRIX"),
                 ("jack","phones","PHONES · DORMANT"))
    examples = snapshot | {c["id"]:c for c in upper_controls(snapshot)}
    for i,(kind,id_,word) in enumerate(specimens):
        x=160+(i%6)*550
        y=146+(i//6)*255
        label = "" if kind != "button" else "SAVE"
        l,t,r,b = examples[id_]["hit"]
        w,h=r-l,b-t
        if id_ == "keyboard_range":
            w,h=348,50
        parts.append(panel_item(placement(id_,kind,label,x,y,w,h)))
        parts.append(caption(word,x,y+max(76,h/2+20),25))
        if id_ == "global.width":
            parts.append(seven(x-27,y-27,"abgcd")+seven(x+17,y-27,"abcdef"))
        if id_ == "keyboard_range":
            parts.append(dots("F2 - C6", x-98,y-15,5))
    for x,word,dy in ((2820,"RELEASED",0), (2990,"DEPRESSED",13)):
        parts.append(rect(x-30,339,60,122,GLASS,6))
        parts.append(rect(x-28,341+dy,56,113-dy*1.5,SLIP,5))
        parts.append(rect(x-28,448-dy/2,56,6+dy/2,CORK,3))
        parts.append(caption(word,x,492,23))
    return parts


def fx_browser(base, parameters=False):
    x, y = 380, 1211 # slot 1, clamped to LEFT + 8; drawer foot
    parts = base + [rect(x,y,1480,540,PALE,13,stroke=CLAY,stroke_width=4),
                    rect(x+20,y+20,1440,500,GLASS,9)]
    header = "PARAMETERS" if parameters else "EFFECTS"
    parts.append(dots(header,x+30,y+37,4))
    for word,col in (("FIND",0),("ALL",34),("PINNED",42)) if parameters else (
        ("FIND",0),("NAME",34),("MAKER",40),("TYPE",47),("RECENT",53)):
        parts.append(dots(word,x+30+24*col,y+77,4))
    for i in range(10):
        parts.append(rect(x+30,y+114+i*40,1420,1,"#504037"))
    return parts


def contextual(base, snapshot):
    x,y = next(c["pos"] for c in upper_controls(snapshot) if c["id"] == "osc1_waveform")
    rows = ("OSCILLATOR-1 WAVEFORM", "MIDI LEARN", "REMOVE MIDI ASSIGNMENT",
            "MIDI ASSIGNMENTS…", "WAVEFORM", "STEPPED", "CONTINUOUS")
    parts = base + [rect(x,y,595,len(rows)*52+10,GLASS,12)]
    parts += [caption(word,x+297,y+(i+.5)*52,27,SLIP) for i,word in enumerate(rows)]
    return parts


def modulation(base):
    x,y,size = 2081,300,26
    w,h = 6.8*size,8.4*size
    top = y+54+18
    parts = base + [rect(x-w/2,top,w,h,GLASS,9,stroke=CLAY,stroke_width=3)]
    parts += [panel_item(placement("depth","knob","",x,top+3.9*size,114,114)),
              caption("LFO 1",x,top+7*size,21,SLIP)]
    return parts


def replay(snapshot, exclusions):
    text = (PLUGIN / "src/params.rs").read_text().split("pub struct Ca72Params {",1)[1].split("\n}",1)[0]
    lfo = (PLUGIN / "src/lfo.rs").read_text()
    field_ids = lambda src: re.findall(r'^\s*#\[id = "([^"]+)"\]',src,re.M)
    ids = field_ids(text)
    for prefix,ty in re.findall(r'\#\[nested\(id_prefix = "(lfo\d)"[^\n]+\n\s+pub \w+: crate::lfo::(\w+)',text):
        ids += [f"{prefix}_{id_}" for id_ in field_ids(lfo.split(f"pub struct {ty} {{",1)[1].split("\n}",1)[0])]
    mapped = [p for item in snapshot.values() for p in item["param"]]
    assert len(ids) == len(set(ids)), "Duplicate Rust parameter declarations"
    assert len(mapped) == len(set(mapped)), "Duplicate snapshot parameter owners"
    missing = set(ids) - set(mapped) - set(exclusions)
    extra = set(mapped) - set(ids)
    assert not (missing or extra), (sorted(missing),sorted(extra))
    assert set(exclusions) <= set(ids) and not set(exclusions)&set(mapped)
    panel_source = (PANEL / "src/controls.rs").read_text()
    count = int(re.search(r"pub const CONTROLS: \[Control; (\d+)\]",panel_source)[1])
    source_positions = {c["param"]: (c["at"][0], c["at"][1]+130) for c in SOURCE["control"]}
    proposed = {c["id"]:tuple(c["pos"]) for c in upper_controls(snapshot) if c["id"] in source_positions}
    assert proposed == source_positions
    assert len(source_positions) == len(SOURCE["control"])
    keys = [c for c in snapshot.values() if c["kind"] in ("white_key","black_key")]
    assert Counter(c["kind"] for c in keys) == {"white_key":26,"black_key":18}
    for match in ("[414.0, 1122.0, 3038.0, 1728.0]", "pub const KEYS: usize = 44", "root: 41"):
        assert match in (PANEL / "src/keyboard.rs").read_text()
    log = ["Static source replay from this checkout",
           f"Declared Params fields including nested LFOs: {len(ids)}",
           f"Snapshot parameter owners: {len(mapped)}; excluded: {', '.join(sorted(exclusions))}",
           "Static declaration comparison: 0 missing, 0 extra, 0 duplicate",
           f"Panel CONTROLS declaration: {count}",
           f"Snapshot: {len(snapshot)} placements, {len(mapped)} host-parameter owners, "
           f"{sum(not c['param'] for c in snapshot.values())} entries without a host parameter",
           "Snapshot entries include repeated and representative runtime rows, not a canonical hit inventory.",
           f"Official upper: {len(source_positions)} unchanged source centres, plus four fixtures.",
           f"Upper snapshot centres that differ from official: "
           f"{sum(tuple(snapshot[i]['pos']) != xy for i,xy in source_positions.items())}/{len(source_positions)}",
           "Keys: source confirms 44 keys; snapshot has 26 white and 18 black.",
           "Per-surface snapshot counts:"]
    log += [f"  {key}: {value}" for key,value in sorted(Counter(c["surface"] for c in snapshot.values()).items())]
    log += ["\nParameter declarations (sorted):",*sorted(ids)]
    (OUT/"evidence/source-replay.txt").write_text("\n".join(log)+"\n")
    (OUT/"evidence/upper-placement.csv").write_text("id,official_x,official_y,proof_x,proof_y,snapshot_x,snapshot_y\n"
        +"".join(f"{id_},{x},{y},{proposed[id_][0]},{proposed[id_][1]},"
                 f"{snapshot[id_]['pos'][0]},{snapshot[id_]['pos'][1]}\n"
                 for id_,(x,y) in source_positions.items()))


def check_captions():
    boxes = []
    for word,x,y,size in print_upper():
        l,b,r,t = glyph_box(word,size)
        h = t-b
        boxes.append((word,x+l,y-h/2,x+r,y+h/2,h))
    ratios = []
    for i,(word,l,t,r,b,h) in enumerate(boxes):
        for other,ol,ot,orr,ob,oh in boxes[:i]:
            dx = max(l,ol)-min(r,orr)
            dy = max(t,ot)-min(b,ob)
            if dx < 34 and dy < 34:
                ratios.append((max(dx,dy)/max(h,oh),word,other))
    minimum = min(ratios)
    assert minimum[0] >= .5, minimum
    (OUT/"evidence/caption-replay.txt").write_text(
        f"Official upper captions in themed proof: {len(boxes)}. "
        "HarfBuzz shaped the repository URW Gothic Demi font.\n"
        f"Minimum axis-aligned clearance: {minimum[0]:.3f} cap heights ({minimum[1]} / {minimum[2]}).\n"
        "Text baselines are centered on glyph ink height. The flat SVG uses stock 1380 logical px.\n"
        "This replay covers the upper official text/title block. Lower menus, dial marks, bitmap "
        "glass, and future shadowed and 4K captions require separate verification.\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("plugin_kit", type=Path, help="checkout at the Cargo.lock materials revision")
    args = parser.parse_args()
    data = tomllib.loads(args.snapshot.read_text())
    snapshot = {c["id"]:c for c in data["controls"]}
    assert len(snapshot) == len(data["controls"]), "Duplicate inventory IDs"
    global FONT_DOTS
    FONT_DOTS = kit_font(args.plugin_kit)
    replay(snapshot,data["excluded"])
    check_captions()
    head = upper(snapshot)+rail()
    short = head + ['<path d="M3070 1037l34-23m-24 23 24-16m-13 16 13-9" stroke="#193c55" stroke-width="3"/>']
    globe = lower(snapshot)
    emit("default",head+globe)
    emit("compact",short,height=SPLIT)
    emit("source-placement",upper(snapshot,themed=False,conditional=True)+rail(),height=SPLIT)
    emit("conditional-keys",upper(snapshot,conditional=True)+rail(),height=SPLIT)
    for page in ("keys","lfo","exp"):
        emit(page,head+lower(snapshot,page))
    emit("macro",head+lower(snapshot,left="macro"))
    emit("arp",lower_drawer(snapshot,head+globe,"arp"))
    standalone = upper(snapshot,standalone=True)+rail(standalone=True)+globe
    emit("standalone", standalone)
    for surface in ("fx","fx-pins"):
        emit(surface,lower_drawer(snapshot,standalone,surface))
    fx = lower_drawer(snapshot,standalone,"fx")
    emit("fx-browser",fx_browser(fx))
    emit("fx-parameters",fx_browser(fx,parameters=True))
    emit("presets",head+drawer(snapshot))
    emit("midi-assignments",head+drawer(snapshot,with_midi=True))
    emit("settings",settings(head+globe))
    emit("settings-compact",settings(short,compact=True),height=SPLIT)
    emit("context-menu",contextual(head+globe,snapshot))
    emit("modulation-depth",modulation(head+lower(snapshot,"lfo")))
    emit("audio-midi",audio_midi(standalone))
    emit("release-notes",release_notes(head+globe))
    emit("release-notes-compact",release_notes(short,compact=True),height=SPLIT)
    emit("value-entry",value_entry(head+globe))
    (OUT/"proofs/startup-error.svg").write_text(startup_error())
    emit("parts-study",parts_study(snapshot),height=570)


if __name__ == "__main__":
    main()
