#!/usr/bin/env python3
"""Draw the Clear Shell '99 orthographic concept and measure its raster captions."""

import argparse
import csv
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import math
import re

from PIL import Image, ImageDraw, ImageFont

from inventory import AUDIO, CLOSED, DESIGN, HEIGHT, PANEL, ROOT, WIDTH, load, upper_design

INK = "#f4e8fd"
DARK = "#201832"
LILAC = "#b5a0d9"
DECK = "#4d4266"
AUDIO_INK = "#a8dbd9"
AMBER = "#f7c46a"
CORD = "#dcabff"
CYAN = "#8bedcf"
HOST_SHIFT = {"prev", "next", "save", "panel", "global", "keys", "lfo", "arp"}
STAGE = [(57, "OSCILLATORS"), (1048, "MIXER"), (1794, "LADDER"), (2410, "VCA"), (2720, "OUTPUT")]
OVERLAYS = {
    "parameter_menu": "Parameter options", "lfo_menu": "LFO waveform options",
    "midi_list": "MIDI mapping", "settings": "Settings",
    "settings_submenu": "Settings options", "notices": "Notices and release notes",
    "preset_edit": "Save preset", "fx_browser": "Effects and parameter browser",
    "modulation_overlay": "Modulation assignment",
}
PANEL_NAMES = {"global": "Global", "keys": "Keyboard", "macro": "Macros", "lfo": "LFO",
               "exp": "Expression", "arp": "Arpeggiator", "fx": "Effects"}
UPPER = upper_design()
FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"
CONTROLS = load(DESIGN / "controls.toml")["controls"]
INDEX = {c["id"]: c for c in CONTROLS}


@lru_cache
def font(size):
    return ImageFont.truetype(str(FONT), size)


@lru_cache
def digits():
    source = (PANEL / "strip/worn.rs").read_text().split("const SEGS:", 1)[1].split("\n    ];", 1)[0]
    return dict(re.findall(r"\('(.+?)', \"(\w*)\"\)", source))


def dot_rows(plugin_kit_font):
    ascii_ = plugin_kit_font.read_text().split("const ASCII:", 1)[1].split("\n    ];", 1)[0]
    rows = re.findall(r"\[((?:0x[0-9A-F]{2}(?:, )?){7})\]", ascii_)
    assert len(rows) == 95
    glyphs = {chr(32 + i): [int(x, 16) for x in row.split(", ")] for i, row in enumerate(rows)}
    presets = (PANEL / "presets.rs").read_text()
    for name, sign in (("HOLLOW","☆"), ("STAR","★")):
        row = re.search(rf"const {name}:.*?= \[([^\]]+)\]", presets)[1]
        glyphs[sign] = [int(x,16) for x in row.split(", ")]
    return glyphs


class Drawing:
    def __init__(self, width, height, dots):
        self.scale = width / WIDTH
        self.image = Image.new("RGB", (width, round(height * self.scale)), DARK)
        self.pen = ImageDraw.Draw(self.image)
        self.dots = dots
        self.captions = []
        self.audit_static = False

    def xy(self, *coords):
        return tuple(round(v * self.scale) for v in coords)

    def box(self, rect, fill, outline=None, radius=7, weight=2):
        self.pen.rounded_rectangle(self.xy(*rect), radius=round(radius * self.scale),
                                   fill=fill, outline=outline, width=max(1, round(weight * self.scale)))

    def oval(self, x, y, rx, ry, fill, outline=None, weight=2):
        self.pen.ellipse(self.xy(x-rx, y-ry, x+rx, y+ry), fill=fill, outline=outline,
                         width=max(1, round(weight * self.scale)))

    def line(self, points, color, weight=3):
        self.pen.line([self.xy(*point) for point in points], fill=color,
                      width=max(1, round(weight * self.scale)), joint="curve")

    def polygon(self, points, color, outline=None):
        self.pen.polygon([self.xy(*point) for point in points], fill=color, outline=outline)

    def text(self, caption, x, y, size=30, color=INK, align="center", limit=None, audit=False):
        px, py = self.xy(x, y)
        size_px = max(1, round(size * self.scale))
        while True:
            shape = font(size_px)
            l, t, r, b = shape.getbbox(caption)
            if limit is None or r-l <= limit*self.scale or size_px <= 6:
                break
            size_px -= 1
        # Center the ink instead of the font's line box.
        left = round(px-l-(r-l)/2) if align == "center" else px-l
        top = round(py-(t+b)/2)
        self.pen.text((left, top), caption, font=shape, fill=color)
        if audit or self.audit_static:
            self.captions.append((caption, (left+l, top+t, left+r, top+b), shape.getbbox("H")[3]-shape.getbbox("H")[1]))

    def lamp(self, x, y, radius, value=0):
        self.oval(x, y, radius, radius, "#201b2a", "#9682ad", 3)
        color = (87, 59, 50) if not value else tuple(
            round((a**2.2 * value + b**2.2 * (1-value))**(1/2.2))
            for a, b in zip((250, 186, 100), (87, 59, 50)))
        self.oval(x, y, radius*.73, radius*.73, color)
        self.oval(x-radius*.17, y-radius*.22, radius*.23, radius*.13, "#f8d1a0" if value else "#897161")

    def matrix(self, label, x, y, pitch=5):
        if not label:
            return
        left = x - (len(label)*6-2)*pitch/2
        for i, ch in enumerate(label):
            for j, bits in enumerate(self.dots[ch]):
                for col in range(5):
                    if bits >> (4-col) & 1:
                        self.oval(left+(i*6+col)*pitch, y+(j-3)*pitch, pitch*.33, pitch*.33, AMBER)

    def seven(self, label, x, y, scale=.85):
        pitch, width, height, thick = (44*scale, 29.92*scale, 53.76*scale, 8.36*scale)
        segments = {"a": (-width/2+thick/2, -height/2, width/2-thick/2, -height/2+thick),
                    "g": (-width/2+thick/2, -thick/2, width/2-thick/2, thick/2),
                    "d": (-width/2+thick/2, height/2-thick, width/2-thick/2, height/2),
                    "f": (-width/2, -height/2+thick/2, -width/2+thick, -1.2*scale),
                    "b": (width/2-thick, -height/2+thick/2, width/2, -1.2*scale),
                    "e": (-width/2, 1.2*scale, -width/2+thick, height/2-thick/2),
                    "c": (width/2-thick, 1.2*scale, width/2, height/2-thick/2)}
        for i, ch in enumerate(label):
            cx = x + (i-(len(label)-1)/2)*pitch
            for k, (l,t,r,b) in segments.items():
                self.polygon([(cx+sx-(sy+height/2)*.123, y+sy)
                              for sx, sy in ((l,t),(r,t),(r,b),(l,b))],
                             AMBER if k in digits()[ch] else "#3e2b36")

    def control(self, c, label=None, *, upper=False, active=False, pressed=False, hit=False):
        key, kind = c["id"], c["kind"]
        l, t, r, b = c["hit"]
        x, y = c["pos"]
        w, h = r-l, b-t
        has_title = upper and kind in ("knob", "selector", "lamp", "toggle", "jack")
        word = label if label is not None else c["label"]
        if kind in {"knob", "selector"}:
            radius = min(w, h)*.41
            self.oval(x+3, y+5, radius+5, radius+5, "#2b223e")
            for i in range(7):
                # Engraved scale, centred around the controls.
                angle = math.radians(135 + 45*i)
                v, u = math.cos(angle), math.sin(angle)
                self.line([(x+v*(radius+5), y+u*(radius+5)),
                           (x+v*(radius+11), y+u*(radius+11))], LILAC, 2)
            self.oval(x, y, radius, radius, "#2b2b40", "#aca3bd", 4)
            self.oval(x, y, radius*.83, radius*.83, "#46435b", "#757189", 2)
            if active:
                self.line([(x, y-radius*.2), (x+radius*.23, y-radius*.77)], AUDIO_INK, 6)
        elif key == "quality_indicator":
            self.box((l, t, r, b), "#201a29", "#9c83ae", 18, 3)
            if active:
                self.lamp(x, y, 27, .65)
        elif kind == "lamp":
            self.lamp(x, y, min(w,h)*.39, .55 if active else 0)
        elif kind == "jack":
            radius = min(w, h)*.40
            self.oval(x, y, radius, radius, "#b0a6bf", "#281e39", 3)
            self.oval(x, y, radius*.57, radius*.57, "#21182d")
            if active:
                self.oval(x, y, radius*.64, radius*.64, CYAN, "#4c5d62")
        elif kind == "wheel":
            self.box((l+10, t+4, r-10, b-4), "#252133", "#9a83b6", 32)
            self.box((l+24, t+18, r-24, b-18), "#4e4a5f", "#696278", 19)
            for offset in (-33,-22,-11,0,11,22,33):
                self.line([(l+30,y+offset),(r-30,y+offset)], "#292837", 4)
        elif kind == "grip":
            for offset in (0, 14, 28):
                self.line([(r-15-offset,b-8),(r-8,b-15-offset)], LILAC, 4)
        elif kind == "toggle" or key == "power":
            self.box((x-19, y-27, x+19, y+27), "#383045", "#9b89aa", 10, 3)
            if active:
                self.line([(x,y),(x-6,y-22)], "#d9d0e1", 11)
            self.oval(x, y, 10, 9, "#ada4b7", "#6c6377")
            if key == "power":
                self.text(word, x, t-14, 24, audit=upper)
        elif kind in {"display", "field"}:
            self.box((l,t,r,b), "#211929", "#9680ad", 10, 3)
            if active and word:
                if key.endswith(".scope") or key == "exp.response":
                    points = [(l+10+i*(w-20)/22, y + (h*.23)*wave) for i,wave in enumerate(
                        (0,-.4,-.7,-.9,-1,-.8,-.5,-.2,.15,.5,.8,1,.9,.6,.25,0,-.4,-.7,-.9,-.8,-.4,0,.2))]
                    self.line(points, AUDIO_INK, 4)
                elif (key.endswith(".readout") or key.startswith("global.")) and all(ch in digits() for ch in word):
                    self.seven(word, x, y, min(1,h/70))
                else:
                    word = word.upper()
                    self.matrix(word, x, y, min(5, (w-14)/(len(word)*6), h/9))
        else:
            margin = 4 if min(w,h)>30 else 1
            inset = 6 if pressed else 0
            self.box((l+margin, t+margin, r-margin, b-margin),
                     "#342940", "#9b82ac", min(11,h/4), 2)
            self.box((l+margin+3, t+margin+2+inset, r-margin-3,b-margin-6+inset),
                     "#706084" if not active else "#917061", "#ad98c2", min(8,h/4), 2)
            if word and key in {"noise_type", "osc3_control"}:
                self.text(word, x-105 if key == "noise_type" else x+112, y, 25, audit=True)
            elif word:
                self.text(word, (l+r)/2, y+inset-1, 23 if upper else 24,
                          limit=w-13, audit=upper)
        if has_title:
            self.text(word, x, b+20 if key not in {"quality", "quality_indicator"} else t-20,
                      25, audit=True)
        if hit:
            self.box((l,t,r,b), None, CYAN, 0, 1)


def arrow(d, x, y, color=AUDIO_INK):
    d.polygon([(x,y-6),(x+13,y),(x,y+6)], color)


def deck(d, closed=False):
    end = CLOSED if closed else HEIGHT
    d.box((5,5,3103,end-5), "#564370", "#9b84b5", 52, 4)
    d.box((21,21,3087,end-19), "#392d52", "#715990", 39, 5)
    d.box((38,33,3070,end-33), DECK, "#8d79a7", 28, 3)
    d.line([(61,29),(3047,29)], "#b69cd1", 4)
    d.line([(84,38),(3024,38)], "#8b70a6", 3)
    d.line([(45,end-38),(3063,end-38)], "#67547e", 3)
    for i in range(8):
        color = ("#655479", "#78638f")[i%2]
        d.line([(65+i*20,43),(89+i*20,69),(133+i*20,69)], color, 4)
        d.line([(3043-i*20,43),(3019-i*20,69),(2975-i*20,69)], color, 4)
    for y in range(187, 856, 64):
        for x in (31, 3077):
            d.line([(x-6,y-19),(x+6,y-7),(x+6,y+12)], "#9a81b2", 4)
    for x in (52, 3056):
        d.oval(x,52,11,11,"#423551","#b5a0c7",3)
        d.line([(x-4,56),(x+4,48)],LILAC,2)
    d.box((36, 919, 3072, 1034), "#322840", "#8c78a4", 14, 3)
    if not closed:
        d.box((37, 1047, 3071, 1748), "#483b5e", "#8e789f", 16, 3)
        d.line([(378, 1060), (378, 1729)], "#8d7ba7", 3)
    d.line([(40, 97),(3068,97)], "#806999", 3)


def voice(d, plate_only, hit=False):
    d.text("CA-72", 1554, 67, 60)
    d.text("CLEAR SHELL ’99", 2810, 65, 31, align="center")
    for y, no in ((244,1),(434,2),(624,3)):
        d.box((54,y-73,1371,y+100), "#5d4e75", "#746287", 26, 3)
        d.text(str(no), 111, y, 64, LILAC)
        d.line([(935,y),(1030,y)], AUDIO_INK, 5)
        arrow(d, 1010, y)
        d.line([(1167,y),(1211,y)], AUDIO_INK, 5)
        d.line([(1342,y),(1390,y)], AUDIO_INK, 5)
    d.box((1380,173,1731,713), "#4b405f", "#7e6d94", 15, 3)
    d.box((1788,172,2362,772), "#54466d", "#7e6d94", 15, 3)
    d.box((2400,172,2691,741), "#58496e", "#7e6d94", 15, 3)
    d.box((2710,172,3057,715), "#58496e", "#7e6d94", 15, 3)
    d.box((67,756,1698,909), "#514367", "#82709b", 22, 3)
    d.box((2420,750,3057,908), "#514367", "#82709b", 22, 3)
    for x, name in STAGE:
        d.text(name, x, 137, 36, AUDIO_INK, "left", audit=True)
    for x in (1390,1749):
        d.line([(x,172),(x,625)], AUDIO_INK, 5)
    for y in (250, 505):
        d.line([(1718,y),(1749,y)], AUDIO_INK, 5)
    d.line([(1390,172),(1390,159),(1749,159),(1749,172)], AUDIO_INK, 5)
    d.line([(1749,159),(3030,159)], AUDIO_INK, 5)
    for x in (1762,2376,2695,3012):
        arrow(d, x, 159)
    for x in (1855,2470,2820):
        d.line([(x,159),(x,172)], AUDIO_INK, 5)
    d.text("FILTER CONTOUR", 2045, 590, 28, LILAC, audit=True)
    d.text("LOUDNESS CONTOUR", 2545, 337, 27, LILAC, audit=True)
    d.text("PERFORMANCE", 105, 770, 25, LILAC, "left", audit=True)
    return_ink = "#a994bf"
    d.line([(2700,160),(2700,740),(2380,740),(2380,845),(1749,845),
            (1749,735),(1418,735),(1418,641),(1435,641)], return_ink, 4)
    d.line([(1435,641),(1418,641),(1418,482),(1432,482)], return_ink, 4)
    arrow(d, 1430, 482, return_ink)
    d.text("VOICE FEEDBACK TO EXT", 2051, 870, 24, LILAC, audit=True)
    for key, (x,y,word) in UPPER.items():
        if key == "phones":
            continue
        c = INDEX[key]
        if plate_only:
            if c["kind"] in ("knob", "selector", "lamp", "toggle") and key != "power":
                d.oval(x,y,8,8,"#302541")
                l,t,r,b = c["hit"]
                d.text(word,x,b+20 if key not in {"quality","quality_indicator"} else t-20,25)
            else:
                l,t,r,b = c["hit"]
                d.box((l+8,t+4,r-8,b-4), "#3b304e", "#7a688e", 7)
            continue
        shown = c if c["kind"] != "button" else dict(c, hit=[x-49,y-18,x+49,y+18])
        d.control(shown, word, upper=True, hit=hit)
        if hit and shown is not c:
            d.box(c["hit"], None, CYAN, 0, 1)


def rail(d, standalone, active=None, hit=False, preset=""):
    names = {"settings": "SET", "star": "★", "name": preset, "panel": "PANEL"}
    for c in CONTROLS:
        if c["surface"] != "rail":
            continue
        suffix = c["id"].split(".")[1]
        if not standalone:
            if suffix == "fx":
                continue
            if suffix in HOST_SHIFT:
                x, y = c["pos"]
                l,t,r,b = c["hit"]
                c = dict(c, pos=[x+100,y], hit=[l+100,t,r+100,b])
            if suffix == "name":
                l,t,r,b = c["hit"]
                c = dict(c, pos=[c["pos"][0]+50,c["pos"][1]], hit=[l,t,r+100,b])
        l,t,r,b = c["hit"]
        display = dict(c, hit=[l,t+12,r,b-12]) if suffix == "name" else dict(c, hit=[l+4,t+6,r-4,b-6])
        d.control(display, names.get(suffix, c["label"]), active=suffix == active or suffix == "name")
        if suffix == "star":
            d.matrix("☆", *c["pos"], 4.4)
        if hit:
            d.box(c["hit"], None, CYAN, 0, 1)


def keys(d, active=False, hit=False):
    rows = sorted((c for c in CONTROLS if c["id"].startswith("key.")),
                  key=lambda c: int(c["id"].split(".")[1]))
    for i,c in enumerate(rows):
        l,t,r,b = c["hit"]
        if c["kind"] != "white_key":
            continue
        left = rows[i-1]["hit"][2]+3 if i and rows[i-1]["kind"] == "black_key" else l
        right = rows[i+1]["hit"][0]-3 if i+1<len(rows) and rows[i+1]["kind"] == "black_key" else r
        cut = 1122+606*.66+5
        y0 = t+10 if active and i==0 else t
        d.polygon([(left,y0),(right,y0),(right,cut),(r,cut),(r,b),(l,b),(l,cut),(left,cut)],
                  "#dfd8e7", "#9387a2")
        d.line([(l+1,b-9),(r-1,b-9)], "#a99caf" if not active or i else "#6b5b81", 6)
        if hit:
            d.box(c["hit"],None,"#65a19e",0,1)
    for c in rows:
        if c["kind"] == "black_key":
            l,t,r,b = c["hit"]
            d.box((l,t,r,b), "#322a42", "#79718d", 7, 3)
            d.box((l+5,t+4,r-5,b-26), "#4c4264", "#5f5675", 6)
    for key, label in (("octave_down","−"),("keyboard_range","F2 - C6"),("octave_up","+")):
        d.control(INDEX[key], label, active=active and key=="keyboard_range", hit=hit)


def group(d, surface, active=False, hit=False):
    if surface == "keys":
        keys(d, active, hit)
        return
    for c in CONTROLS:
        if c["surface"] != surface:
            continue
        key = c["id"]
        word = c["label"]
        x,y = c["pos"]
        l,t,r,b = c["hit"]
        if surface == "lfo":
            word = word.split(" ",2)[-1] if word.startswith("LFO ") else word
        if surface == "arp":
            word = word.split(" ",1)[-1] if word.startswith("ARP ") else word
        if c["kind"] in {"display","field"}:
            word = {"global": {"global.voices": "6", "global.auto": "OFF",
                               "global.voice_field": "STEREO FIELD"}.get(key, "0"),
                    "macro": f"MACRO {key[5:6]}", "exp": "0" if key.endswith(".readout") else "CUTOFF",
                    "arp": "16t" if "rate" in key else "50", "fx": "EMPTY"}.get(surface, word)
        if c["kind"] in {"knob","selector","wheel","toggle"}:
            short = word.split(" (")[0].replace("VELOCITY ", "").replace("NOTE PRIORITY", "PRIORITY")
            if key == "note_priority":
                d.text(short, 107, y, 24)
            elif c["kind"] == "wheel":
                d.text(short, x, b+12, 22, limit=130)
            elif surface == "lfo" and c["kind"] == "toggle":
                d.text(short, x-75, y, 23, limit=52)
            elif surface != "macro":
                d.text(short, x, b+14 if b+20 < 1742 else t-14, 24, limit=160)
        if key.endswith("_polarity"):
            word = "BI / UNI"
        if key.endswith(".menu") and surface == "fx_pins":
            word = "+"
        if surface == "fx_pins" and c["kind"] == "field":
            word = ""
        if c["kind"] == "jack":
            word = ""
        d.control(c, word, active=active and (key.endswith(".readout") or c["kind"] in {"display","field"}
                                             or key in {"arp.on", "arp.up", "global.voice_mode.poly"}),
                  pressed=active and key=="arp.on", hit=hit)


def panel(d, surface="global", *, standalone=False, closed=False, active=False, hit=False, plate=False):
    deck(d, closed)
    voice(d, plate, hit)
    if plate:
        return
    rail(d, standalone, surface if active else None, hit, "INIT PATCH" if active else "")
    if standalone:
        for c in CONTROLS:
            if c["surface"] == "standalone":
                d.control(c, "120 BPM" if c["id"] == "standalone.tempo" else c["label"],
                          active=active, hit=hit)
    grip = INDEX["resize_grip"]
    if closed:
        d.control(dict(grip, hit=[3064,997,3108,1041]), hit=hit)
    else:
        group(d, "macro" if surface == "macro" else "wheels", active, hit)
        group(d, "keys" if surface == "macro" else surface, active, hit)
        if surface == "fx":
            group(d, "fx_pins", active, hit)
        d.control(grip, hit=hit)


def preset_browser(d, editing=False):
    d.box((45,1044,3063,1748), "#342943", "#9e8ab5", 17, 3)
    for x, title in ((65,"FIND"), (815,"PRESETS"), (2340,"PRESET")):
        d.text(title, x, 1072, 27, AUDIO_INK, "left")
    d.control(INDEX["presets.search"], "BASS" if not editing else "", active=True)
    for key in ("all","factory","mine","favourites"):
        d.control(INDEX[f"presets.{key}"], active=key=="all")
    d.box((63,1151,750,1748), "#271e34", "#857299", 10)
    for i, name in enumerate(("BASS","LEADS","PADS","BRASS","EFFECTS")):
        d.matrix(name,224,1196+i*65,4.4)
    d.box((814,1140,2290,1748), "#271e34", "#857299", 10)
    records = ("INIT PATCH","ROUND BASS","SUB BASS","SOFT TRIANGLE","SHORT BASS")
    if not editing:
        for i, name in enumerate(records):
            y = 1181+i*67
            if i == 0:
                d.box((826,y-25,2278,y+25), "#514369", "#6c5b84", 5)
            d.matrix("★" if i==0 else "☆",864,y,4.4)
            d.matrix(name,1040+len(name)*13,y,4.4)
            d.matrix("FACTORY",1845,y,4.4)
    for key in ("init","rename","tags","delete","revert","save_as","restore","midi_learn","close"):
        c = INDEX[f"presets.{key}"]
        d.control(c, c["label"].replace("_"," "))
    d.box((2354,1285,3032,1748), "#271e34", "#857299", 10)
    if editing:
        d.matrix("SAVE AS",2515,1332,4.4)
        for y, title, value in ((1412,"NAME","SHELL BASS"), (1536,"TAGS","BASS")):
            d.text(title,2380,y-31,21,LILAC,"left")
            d.box((2380,y-4,2997,y+65), "#43344f","#857299",7)
            d.matrix(value,2620,y+30,4.4)
        d.text("ENTER TO SAVE  /  ESC TO CANCEL", 2673,1652,22,LILAC)
    else:
        d.matrix("INIT PATCH",2666,1355,4.4)
        d.matrix("FACTORY PRESET",2675,1455,3.6)


def overlay(d, surface, title, active=False):
    if surface in {"presets", "preset_list", "preset_edit", "fx_browser", "midi_list", "notices", "modulation_overlay"}:
        bounds = (53, 1045, 3054, 1744)
    else:
        bounds = (53, 1045, 3054, 1594)
    if surface in {"presets","preset_edit"}:
        preset_browser(d,surface=="preset_edit")
        return
    d.box(bounds, "#32283f", "#ac99be", 16, 4)
    d.text(title.upper(), 91, 1089, 35, AUDIO_INK, "left")
    group(d, surface, active)
    info = {"modulation_overlay": "LFO 1 OUT → CUTOFF   ·   DEPTH +35%",
            "fx_browser": "NO EFFECT SELECTED  ·  SELECT A PLUG-IN TO ASSIGN PINS",
            "midi_list": "CC 74   →   CUTOFF",
            "parameter_menu": "OSC 2 WAVEFORM  /  CONTINUOUS",
            "lfo_menu": "LFO 1  /  WAVE MODE",
            "settings_submenu": "HOVER CABLES  /  SHOW ASSIGNMENTS ON HOVER"}
    if surface in info:
        d.text(info[surface], 1554, 1505, 30, CORD)


def dialog(d, mode):
    shade = Image.new("RGB", d.image.size, "#20192c")
    d.image.paste(Image.blend(d.image, shade, .75))
    d.box((360,155,2740,1635), "#3e3352", "#b5a0d9", 20, 4)
    d.text("AUDIO & MIDI", 415, 240, 55, AUDIO_INK, "left")
    d.text("ALSA   ·   TAB SELECTS A SETTING   ·   ENTER OPENS ITS LIST", 415, 308, 27, LILAC, "left")
    values = {"output_device": "System default", "output_channels": "1 / 2",
              "external_input": "Disabled", "input_channels": "Input is disabled",
              "sample_rate": "48000 Hz", "buffer_size": "256 frames",
              "midi_inputs": "Automatic", "midi_channel": "All", "tempo": "120 BPM"}
    for key, value in values.items():
        c = INDEX[AUDIO + key]
        l,t,r,b = c["hit"]
        y = c["pos"][1]
        d.box((l+35,t+6,r-35,b-6), "#4b3e60", "#665779", 9)
        d.text("BUFFER REQUEST" if key=="buffer_size" else c["label"], 425, y, 31, INK, "left")
        d.text(value, 920, y, 33, INK, "left")
        d.polygon([(2625,y-3),(2648,y-3),(2636,y+9)], AMBER)
    d.text("TEMPO APPLIES IMMEDIATELY", 415, 1270, 31, LILAC,"left")
    for key, label in (("refresh","REFRESH"),("cancel","CANCEL"),("apply_done","DONE")):
        c = INDEX[AUDIO+key]
        d.control(c, label)
        if mode=="refresh-focused" and key=="refresh":
            d.box(c["hit"],None,AMBER,8,3)
    if mode == "audio-selection":
        # Source's Sample Rate menu after four rows, with four example items.
        d.box((895,840,2730,1168),"#271e34",LILAC,9,4)
        for i, label in enumerate(("Device default","44100 Hz","48000 Hz","96000 Hz")):
            y=840+64*i
            if i==2:
                d.box((904,y+3,2721,y+61),"#584565",AMBER,5)
            d.text(label,930,y+32,29,INK,"left")
        d.text("↓   ↑", 1800, 1129, 23, AMBER)


def cable_study(d):
    panel(d, "lfo", active=True)
    src = INDEX["lfo1_level"]["pos"]
    target = INDEX["cutoff"]["pos"]
    points = [tuple(src), (src[0]-13,src[1]-132), (630,1270), (1000,1250),
              (1041,1133), (1670,1040), (1753,891), (1769,642),
              (1776,396), (1769,312), (1785,249), tuple(target)]
    # Thin braid with a high-contrast boundary so it can cross the printed deck.
    d.line(points, "#292033", 21)
    d.line(points, CORD, 12)
    for (x,y),color in ((src,CYAN),(target,CORD)):
        d.oval(x,y,23,23,color,"#302642",4)
        d.oval(x,y,11,11,"#55435f")
    d.box((1060,1242,1641,1290), "#3c304e", "#9b84b5", 9)
    d.text("LFO 1 OUT → CUTOFF  ·  +35%", 1350, 1266, 27, CORD)


def velocity_study(d):
    panel(d, active=True)
    src, target = INDEX["velocity_jack"]["pos"], INDEX["cutoff"]["pos"]
    points = [tuple(src),(140,1409),(354,1395),(371,1158),(403,1048),
              (1175,1024),(1730,993),(1769,642),(1772,387),(1775,272),(1812,245),tuple(target)]
    d.line(points,"#292033",21)
    d.line(points,CORD,12)
    for (x,y),color in ((src,CYAN),(target,CORD)):
        d.oval(x,y,23,23,color,"#302642",4)
        d.oval(x,y,10,10,"#55435f")
    for i in range(1,8):
        x,y = INDEX[f"velocity_lamp.{i}"]["pos"]
        d.lamp(x,y,5.5,.55)
    d.box((1070,1218,1740,1271),"#3c304e","#9b84b5",9)
    d.text("VELOCITY → CUTOFF  ·  +25%",1405,1244,27,CORD)


def quality_study(d):
    d.box((55,50,3053,1260), DECK, "#ae98c3", 20)
    d.text("QUALITY INDICATOR  /  SOURCE ASSET AND LAMP STATES", 125, 126, 50, INK, "left")
    for i, (mode, label) in enumerate((("LO","HAMSTER WHEEL"),("HI","AMBER PILOT"),("ULTRA","TESLA COIL"))):
        x=590+964*i
        d.text(mode,x,355,54,AUDIO_INK)
        d.box((x-280,440,x+280,745), "#272030","#9984b1",28,4)
        if i==0:
            d.oval(x,586,93,93,None,"#a28bab",8)
            for a in range(0,360,36):
                angle=math.radians(a)
                d.line([(x+24*math.cos(angle),586+24*math.sin(angle)),
                        (x+91*math.cos(angle),586+91*math.sin(angle))], "#a28bab", 5)
        elif i==1:
            d.lamp(x,586,88,.65)
        else:
            for y in range(532,674,19):
                d.oval(x,y,53,13,None,CORD,5)
            d.line([(x,529),(x-47,485),(x+62,493),(x+80,462)], CYAN, 6)
        d.text(label,x,825,35,LILAC)
    for i,value in enumerate((0,.22,.55,1)):
        x = 1054+i*334
        d.lamp(x,1050,45,value)
        d.text(f"{round(value*100)}%",x,1144,28,LILAC)


def part_sheet(d, dormant=False):
    d.box((45,48,3063,1480), DECK, "#a995bd", 33, 4)
    d.text("PHONES FIXTURE" if dormant else "CLEAR SHELL ’99   |   PART AND STATE STUDIES",
           94, 105, 53, INK, "left")
    if dormant:
        c = INDEX["phones"]
        d.control(dict(c, pos=[1554,625], hit=[1334,405,1774,845]), "")
        d.text("Dormant socket · no parameter or audio endpoint", 1554, 1040, 54)
        return
    models = [("knob","POT"),("selector","DETENT"),("switch","ROCKER"),("toggle","BAT TOGGLE"),
              ("button","HINGED KEY"),("wheel","WHEEL"),("jack","PATCH JACK"),("lamp","PILOT"),
              ("display","DOT MATRIX"),("display","SEVEN SEGMENT")]
    for i, (kind, label) in enumerate(models):
        x, y = 331+(i%5)*610, 310+(i//5)*340
        d.text(label,x,y-120,34,LILAC)
        if label == "SEVEN SEGMENT":
            d.box((x-135,y-43,x+135,y+43),"#241a29",LILAC,15)
            d.seven("16t",x,y)
            continue
        for j in range(2 if kind not in {"wheel","display"} else 1):
            px = x + ((j-.5)*205 if kind not in {"wheel","display"} else 0)
            w,h = (300,76) if kind=="display" else (136,148) if kind=="wheel" else (150,114)
            c = {"id":"study", "kind":kind,"label":label,"pos":[px,y],
                 "hit":[px-w/2,y-h/2,px+w/2,y+h/2]}
            d.control(c, "INIT" if kind=="display" else "", active=j==1 or kind=="display", pressed=j==1)
    d.text("RELEASED", 565, 1090, 30, AUDIO_INK)
    d.text("DEPRESSED", 1940, 1090, 30, AUDIO_INK)
    for x, down in ((310, False),(1685,True)):
        for i, color in enumerate(("#dfd8e7", "#54476b")):
            ax, ay = x, 1180+i*138
            d.line([(ax,ay+50),(ax+530,ay+50)],"#221a31",10)
            dy = 35 if down else 0
            d.polygon([(ax,ay),(ax+510,ay+dy),(ax+510,ay+dy+22),(ax,ay+22)], color, "#9483a9")
            d.oval(ax,ay+12,9,9,"#241a29",LILAC)
            d.text("NATURAL" if i==0 else "ACCIDENTAL", ax+640,ay+18,25,LILAC,"left")


def check_captions(d):
    nearest = (float("inf"), None)
    for (a, ra, ha), (b, rb, hb) in combinations(d.captions, 2):
        dx = max(0, ra[0]-rb[2], rb[0]-ra[2])
        dy = max(0, ra[1]-rb[3], rb[1]-ra[3])
        gap = (dx*dx+dy*dy)**.5
        ratio = gap / max(ha,hb)
        if ratio < nearest[0]:
            nearest = ratio, (a,b,gap,max(ha,hb))
    assert nearest[0] >= .5, nearest
    return nearest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("plugin_kit_font", type=Path)
    args = parser.parse_args()
    directory = args.evidence
    directory.mkdir(parents=True, exist_ok=True)
    dots = dot_rows(args.plugin_kit_font)

    def draw(name, width=1380, height=HEIGHT):
        drawing = Drawing(width,height,dots)
        return drawing, directory / f"{name}.png"

    for name, width in (("default",1380),("compact",860),("layout-3840",3840)):
        d, path = draw(name,width)
        d.audit_static = True
        panel(d)
        ratio,(a,b,gap,cap) = check_captions(d)
        print(f"{name} {d.image.width}×{d.image.height}: {len(d.captions)} static captions, "
              f"minimum separation {gap:.2f}px / {cap}px cap ({ratio:.2f}×; {a} / {b})")
        with (directory / f"caption-boxes-{name}.tsv").open("w") as f:
            writer = csv.writer(f, delimiter="\t", lineterminator="\n")
            writer.writerow(("caption","left_px","top_px","right_px","bottom_px","cap_px"))
            writer.writerows((caption,*box,cap) for caption,box,cap in d.captions)
        d.image.save(path)
        # These identical-coordinate samples allow a direct visual comparison at each scale.
        if name != "compact":
            d.image.crop(d.xy(1770,116,2394,776)).save(directory / f"{name}-ladder.png")
        if name == "layout-3840":
            d.image.resize((1380,788),Image.Resampling.LANCZOS).save(directory / "3840-at-default.png")
    for name in ("collapsed","collapsed-compact","static-plate","hit-boxes","standalone"):
        closed = name.startswith("collapsed")
        d,path = draw(name,860 if name=="collapsed-compact" else 1380,
                      CLOSED if closed else HEIGHT)
        panel(d,closed=closed,standalone=name=="standalone",active=name=="standalone",
              hit=name=="hit-boxes",plate=name=="static-plate")
        d.image.save(path)
    for surface in PANEL_NAMES:
        d,path = draw(surface)
        panel(d,surface,active=True,standalone=surface=="fx")
        d.image.save(path)
    for surface,title in (("presets","Preset browser"), *OVERLAYS.items()):
        d,path = draw(surface)
        original = {"fx_browser":"fx", "lfo_menu":"lfo"}.get(surface,"global")
        panel(d,original,active=True,standalone=surface=="fx_browser")
        overlay(d,surface,title)
        d.image.save(path)
    for name, paint in (("parts",part_sheet),("dormant-phones",lambda d:part_sheet(d,True)),
                        ("routing",cable_study),("velocity-routing",velocity_study),("quality-states",quality_study)):
        d,path = draw(name)
        paint(d)
        d.image.save(path)
    for name in ("standalone_settings","refresh-focused","audio-selection"):
        d,path = draw(name)
        panel(d, standalone=True, active=True)
        dialog(d,name)
        d.image.save(path)


if __name__ == "__main__":
    main()
