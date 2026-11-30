#!/usr/bin/env python3
"""Compose the concept plates, live ink and same-scale review crops."""

from collections import Counter, defaultdict
from functools import lru_cache
from math import hypot, pi, sin
from io import BytesIO
import subprocess
import json
from pathlib import Path
import sys
import tomllib
from xml.etree import ElementTree

from PIL import Image, ImageChops, ImageDraw, ImageFont

from clearance import Clearance

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
W, H = 3840, 2193
SCALE = W / 3108
FONT = ROOT / "third_party/urw-gothic"
RAIL_Y = 925
BAY_Y = 1041
INK = "#f2e4ca"
BRASS = "#aa8052"
IRON = "#292721"
WINDOW = "#1c201a"
WOOD = "#40271e"
RULE = "#6b5239"
AMBER = "#eba353"

MANIFEST = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
BY_ID = {c["id"]: c for c in MANIFEST}
SURFACES = defaultdict(list)
for entry in MANIFEST:
    SURFACES[entry["surface"]].append(entry)

(OUT / "plates").mkdir(exist_ok=True)
(OUT / "default").mkdir(exist_ok=True)
(OUT / "crops").mkdir(exist_ok=True)
CENTERING = []
INK_ISOLATION = []


def px(value):
    return round(value * SCALE)


def pixel_box(box):
    return tuple(px(v) for v in box)


def xy(entry):
    return BY_ID[entry]["pos"]


@lru_cache(None)
def font(size, bold=True):
    name = "Demi" if bold else "Book"
    return ImageFont.truetype(str(FONT / f"URWGothic-{name}.otf"), px(size))


def caption(image, at, words, size, color=INK, bold=True, width=None, align="center"):
    draw = ImageDraw.Draw(image)
    x, y = map(px, at)
    f = font(size, bold)
    if width:
        while size > 11 and draw.textlength(words, font=f) > px(width):
            size -= 1
            f = font(size, bold)
    l,t,r,b = draw.textbbox((0,0), words, font=f)
    if align == "left":
        x = x - l
    else:
        x = round(x - (l+r)/2)
    draw.text((x, round(y-(t+b)/2)), words, font=f, fill=color)


def box(image, rect, fill, outline=None, radius=5):
    ImageDraw.Draw(image).rounded_rectangle(pixel_box(rect), radius=px(radius), fill=fill,
                                          outline=outline, width=max(1,px(1.3)))


def line(image, points, fill=RULE, width=1.3):
    ImageDraw.Draw(image).line([tuple(map(px, p)) for p in points], fill, max(1,px(width)))


def glass(image, rect):
    box(image, rect, BRASS, radius=6)
    x0,y0,x1,y1 = rect
    box(image, (x0+3,y0+3,x1-3,y1-3), WINDOW, "#3b3123", radius=4)


@lru_cache(None)
def native_asset(filename):
    asset = Image.open(OUT / "native-art" / filename).convert("RGBA")
    alpha = asset.getchannel("A")
    return asset.crop(alpha.getbbox())


def ink_asset(image, filename, rect, name=None, inset=8, height=None):
    """Align the resampled alpha field itself inside the actual glass rectangle."""
    a, b, c, d = pixel_box(rect)
    art = native_asset(filename).copy()
    max_h = min(d-b-2*px(inset), px(height) if height is not None else d-b)
    if max_h < 1 or c-a <= 2*px(inset):
        raise ValueError(f"glass is too small: {name or filename}")
    factor = min((c-a-2*px(inset))/art.width, max_h/art.height)
    art = art.resize((round(art.width*factor), round(art.height*factor)), Image.Resampling.LANCZOS)
    art = art.crop(art.getchannel("A").getbbox())
    left = round((a+c-art.width)/2)
    top = round((b+d-art.height)/2)
    image.alpha_composite(art, (left,top))
    if name:
        err_x = left + art.width/2 - (a+c)/2
        err_y = top + art.height/2 - (b+d)/2
        assert max(abs(err_x),abs(err_y)) <= 0.5
        CENTERING.append((name, a,b,c,d, left,top,art.width,art.height,err_x,err_y))


def inset(rect, n):
    a,b,c,d = rect
    return (a+n,b+n,c-n,d-n)


def braided_lead(image, points, colors):
    """Round sheath with opposed helical stitches and a cast shadow."""
    samples = [points[0]]
    for i, (b, c) in enumerate(zip(points, points[1:])):
        a, d = points[max(0,i-1)], points[min(i+2,len(points)-1)]
        count = max(8, int(hypot(c[0]-b[0],c[1]-b[1])/2))
        for n in range(1,count+1):
            t = n/count
            samples.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+
                (2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+
                (-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in (0,1)))
    draw = ImageDraw.Draw(image)
    coords = lambda ps: [tuple(map(px,p)) for p in ps]
    draw.line(coords([(x+2,y+3.5) for x,y in samples]), fill=(22,17,14,185), width=px(11), joint="curve")
    draw.line(coords(samples), fill="#3b2d24", width=px(9), joint="curve")
    draw.line(coords(samples), fill=colors[0], width=px(6.7), joint="curve")
    length = 0
    next_stitch = 0
    for a,b in zip(samples,samples[1:]):
        distance = hypot(b[0]-a[0],b[1]-a[1])
        if distance == 0:
            continue
        dx,dy = (b[0]-a[0])/distance,(b[1]-a[1])/distance
        while next_stitch <= length + distance:
            along = next_stitch-length
            x,y = a[0]+dx*along,a[1]+dy*along
            sign = 1 if round(next_stitch/5.0)%2 else -1
            draw.line(coords([(x+dy*2.9-dx*2.4,y-dx*2.9-dy*2.4),
                              (x+dx*2.4-dy*2.9,y+dy*2.4+dx*2.9)]),
                      fill=colors[1] if sign > 0 else "#92765c", width=max(1,px(1.2)))
            next_stitch += 5.0
        length += distance
    for x,y in (points[0],points[-1]):
        draw.ellipse(pixel_box((x-5,y-5,x+5,y+5)),fill="#302b25",outline="#af8a64",width=px(1.5))

def status_lamp(image, center, value):
    # Compact linear-light falloff atop the physical lens. A separate layer retains the bezel.
    x,y = map(px,center)
    radius = px(14)
    for row in range(y-radius,y+radius+1):
        for col in range(x-radius,x+radius+1):
            d = hypot(col-x,row-y)/SCALE
            if d > 14:
                continue
            r,g,b,a = image.getpixel((col,row))
            k = value * (0.76 if d < 4 else 0.2/(1+((d-4)/2.1)**2.25))
            base = (r,g,b)
            rgb = tuple(round(255 * min(1.0, (1-k)*(old/255)**2.2 + k*glow)**(1/2.2))
                        for old, glow in zip(base,(1.0,.47,.12)))
            image.putpixel((col,row), (*rgb,max(a,round(255*k))))


def route(*segments, ports=(), tint=("#806349","#ceb898")):
    layer = Image.new("RGBA",(W,H))
    for points in segments:
        braided_lead(layer, points, tint)
    for label,x,y in ports:
        box(layer,(x-11,y-10,x+11,y+10),"#382b22",BRASS,radius=4)
        caption(layer,(x,y),label,13)
    return layer


def braids():
    # M joins the Mod Mix branches behind the face. One branch reaches OSC MOD,
    # the second reappears at FILTER MOD. The V pair carries the Velocity assignment.
    return {
        "mod-mix": route([(370,849),(407,861),(464,858),(506,845),(535,844)],
                         [(463,858),(480,842),(484,818)],
                         [(1836,551),(1855.5,546.5),(1875,544)],
                         ports=(("M",484,818),("M",1836,551))),
        "filter-contour": route([(2057,651),(2055,618),(2056,551),(2058,512),(2041,490)]),
        "loudness-contour": route([(2424,324),(2446,318),(2452,302),(2447,287)]),
        "velocity": route([(91,1375),(83,1367),(82,1352),(91,1341)],
                          [(1465,477),(1470,476),(1484,475)],
                          ports=(("V",91,1341),("V",1465,477)),tint=("#806052","#d4b298")),
    }


def hero_layers(hosted=False, quality="hi"):
    raw = Image.open(OUT / ("cycles-hosted.png" if hosted else "cycles-hero.png")).convert("RGBA")
    assert raw.size == (W,H)
    layer = Image.new("RGBA", (W,H))
    ink_asset(layer, "display-preset.png", (262,955,1944 if hosted else 1844,1005),
              "host preset" if hosted else "preset", height=34)
    if not hosted:
        ink_asset(layer, "display-tempo.png", BY_ID["standalone.tempo"]["hit"], "tempo", height=32)
    ink_asset(layer, "display-range.png", BY_ID["keyboard_range"]["hit"], "keyboard range",
              inset=3, height=22)
    x,y = xy("quality_indicator")
    ink_asset(layer, f"quality-{quality}.png", (x-45,y-45,x+45,y+45), inset=1)
    status_lamp(layer, xy("power_lamp"), .97)
    for i in range(1,7):
        status_lamp(layer, xy(f"velocity_lamp.{i}"), .42)
    return raw, layer


def compose_hero(hosted=False):
    raw, layer = hero_layers(hosted)
    cables = visible_routes("hero",(W,H))
    dynamic = Image.alpha_composite(layer,cables)
    dynamic.save(OUT / ("hosted-ink.png" if hosted else "dynamic-ink.png"))
    result = Image.alpha_composite(raw, layer)
    proof = Image.alpha_composite(result,cables)
    proof.convert("RGB").save(OUT / ("hero-hosted.png" if hosted else "hero.png"))
    view = "hosted hero" if hosted else "standalone hero"
    AUDIT.check(view,cables.getchannel("A"),hosted)
    r,g,b = ImageChops.difference(raw.convert("RGB"),proof.convert("RGB")).split()
    changed = ImageChops.lighter(ImageChops.lighter(r,g),b)
    outside = dynamic.getchannel("A").point(lambda value: 0 if value else 255)
    assert ImageChops.multiply(changed,outside).getbbox() is None, view
    INK_ISOLATION.append(view)
    return result


def visible_routes(name, size):
    layer = Image.new("RGBA", size)
    foreground = FOREGROUND.get(name,())
    for ident, cable in CABLES.items():
        if ident == "velocity" and name != "wheels":
            continue
        alpha = cable.getchannel("A")
        # Leave room for the editor-width image's Lanczos filter around the foreground.
        if any(alpha.crop(pixel_box(inset(rect,-8))).getbbox() for rect in foreground):
            # A contextual view can cover a lead or its feedthrough. Show a coherent
            # state by suppressing that whole connection while its controls are obscured.
            continue
        layer.alpha_composite(cable.crop((0,0,*size)))
    return layer


def paint_field(image, entry, words, size=21, *, selected=False):
    rect = inset(entry["hit"], 3)
    cx,cy = entry["pos"]
    if entry["kind"] in {"display","field"}:
        glass(image, rect)
        ink = AMBER
    else:
        box(image, rect, ("#8a6140" if selected else "#473626"), BRASS)
        ink = INK
    max_size = max(13, int((rect[3]-rect[1])*.58))
    caption(image,(cx,cy),words,min(size,max_size),ink,width=rect[2]-rect[0]-14)


def pot(image, entry, caption_text):
    x,y = entry["pos"]
    l,t,r,b = entry["hit"]
    radius = min(r-l,b-t)*.42
    draw = ImageDraw.Draw(image)
    draw.ellipse(pixel_box((x-radius,y-radius,x+radius,y+radius)), fill="#1d1c19",
                 outline=BRASS,width=px(2))
    cap = radius*.73
    draw.ellipse(pixel_box((x-cap,y-cap,x+cap,y+cap)),fill="#644b32")
    line(image, ((x,y-cap+3),(x,y-cap+13)), "#e7d0aa", 3)
    if caption_text:
        caption(image,(x,y-radius-16),caption_text,18,width=160)


def scope(image, entry, i):
    rect = inset(entry["hit"],2)
    glass(image,rect)
    a,b,c,d = inset(rect,9)
    line(image,((a,(b+d)/2),(c,(b+d)/2)), "#664f37",1)
    if entry["id"] == "exp.response":
        # The input/output velocity curve rises monotonically from the chosen floor.
        pts = [(a+(c-a)*j/100, d-(d-b)*(.10+.9*(j/100)**1.5)) for j in range(101)]
    else:
        pts = [(a+(c-a)*j/100, (b+d)/2 + (d-b)*.38*sin(j*pi*(2+i%3)/50)) for j in range(101)]
    line(image,pts,"#cba37a",1.8)


ACTIVE_RAIL = {"keys":"keys", "plugin":"keys", "global":"global", "lfo":"lfo", "exp":"exp",
               "arp":"arp", "fx":"fx", "fx-pins":"fx", "fx-browser":"fx", "macro":"macro",
               "presets":"name", "preset-list":"name", "preset-edit":"name", "midi-list":"name",
               "settings":"settings", "settings-submenu":"settings", "compact":"panel",
               "standalone":"keys", "wheels":"keys"}


def rail_state(image, target, hosted=False):
    if target == "name":
        box(image,(286,996,1820,1002),"#9e6840",radius=2)
        return
    x,y = (2512+100,980) if hosted and target == "keys" else xy("rail."+target)
    # The light is in the upper lip, leaving both the real engraving and the face visible.
    box(image,(x-27,y-28,x+27,y-17),"#624129",radius=3)
    box(image,(x-18,y-25,x+18,y-18),"#f6c183",radius=2)
    if target in {"fx","arp","macro"}:
        x2,y2 = xy("rail.keys")
        box(image,(x2-20,y2-25,x2+20,y2-18),
            "#f6c183" if target == "macro" else "#9a7251",radius=2)


def save(image, name):
    image = image.copy()
    if name in ACTIVE_RAIL:
        rail_state(image,ACTIVE_RAIL[name],hosted=name=="plugin")
    cables = visible_routes(name,image.size)
    AUDIT.check(name,cables.getchannel("A"),name=="plugin",FOREGROUND.get(name,()))
    image = Image.alpha_composite(image,cables).convert("RGB")
    image.save(OUT / "plates" / f"{name}.png", compress_level=4)
    size = (1380, round(image.height*1380/image.width))
    image.resize(size, Image.Resampling.LANCZOS).save(OUT / "default" / f"{name}.png", compress_level=6)


def panel(image, name, x0=370, top=BAY_Y, bottom=1769):
    result = image.copy()
    box(result, (x0,top,3093,bottom), IRON, RULE, radius=7)
    if name:
        line(result,((x0+12,bottom-22),(3078,bottom-22)),RULE)
        caption(result,(x0+20,bottom-11),name,15,"#bda182",align="left")
    return result


def hardware_page(image, surface, shorts, values, title, *, x0=370, bottom=1769, original_print=None):
    result = panel(image,title,x0=x0,bottom=bottom)
    rows = SURFACES[surface]
    if surface == "fx_pins":
        rows = SURFACES["fx"] + rows
    for i,e in enumerate(rows):
        key = e["id"]
        kind = e["kind"]
        words = shorts.get(key,e["label"])
        if key in values and kind == "display":
            glass(result,inset(e["hit"],3))
            ink_asset(result,f"digits-{values[key]}.png",inset(e["hit"],3),key,inset=5,height=37)
        elif kind in {"knob","selector"}:
            pot(result,e,"" if original_print else words)
        elif surface == "lfo" and key.endswith("_mode"):
            x,y = e["pos"]
            box(result,(x-15,y-8,x+15,y+8),"#2a2118",BRASS)
            box(result,(x-4,y-7,x+8,y+6),BRASS)
        elif kind == "jack":
            x,y = e["pos"]
            draw = ImageDraw.Draw(result)
            draw.ellipse(pixel_box((x-14,y-14,x+14,y+14)),fill="#171512",outline=BRASS,width=px(3))
        elif key.endswith(".scope") or key == "exp.response":
            scope(result,e,i)
        elif key == "global.voice_field":
            glass(result,inset(e["hit"],3))
            x,y = e["pos"]
            left,_,right,_ = e["hit"]
            for n in range(8):
                dx = (n-3.5)*(right-left)/10
                r = 3+(n%3)*3
                ImageDraw.Draw(result).ellipse(pixel_box((x+dx-r,y-r,x+dx+r,y+r)),fill=AMBER)
        else:
            paint_field(result,e,words,selected=key in {"arp.up","arp.on","global.voice_mode.poly",
                        "global.stereo_mode.scatter","global.placement.even","global.auto_gain.on","fx.slot1.on"})
    if original_print:
        native = Image.open(OUT / "source-layout" / original_print).convert("RGBA")
        native = native.resize((W, H-px(RAIL_Y)),Image.Resampling.LANCZOS)
        masks = {"lower-print.png": (370,BAY_Y,3080,1750),
                 "page-lfo-print.png": (370,BAY_Y,3080,1768),
                 "page-expression-print.png": (370,BAY_Y,3080,1745)}
        if original_print in masks:
            a,b,c,d = pixel_box(masks[original_print])
            tile = native.crop((a,b-px(RAIL_Y),c,d-px(RAIL_Y)))
            # Native legends retain their own font and waveform icons.
            result.alpha_composite(tile,(a,b))
    return result


def deck(image, x0, x1, y0, y1, title):
    box(image,(x0,y0,x1,y1),"#332920",BRASS,radius=10)
    box(image,(x0+2,y0+2,x1-2,y0+50),"#584029",radius=8)
    caption(image,(x0+23,y0+25),title,25,align="left")


def overlay(image, name, label, columns):
    """Contextual concept popups over the panel that opens them."""
    x, y, max_width = {
        "settings": (1530,1023,1510), "settings-submenu": (1070,1023,1965),
        "parameter-menu": (426,490,1650), "lfo-menu": (455,1160,2050),
        "modulation-overlay": (740,420,1950), "fx-browser": (435,1160,2240),
        "preset-edit": (133,1080,2250), "preset-list": (130,1055,2440),
        "midi-list": (190,1055,1515), "notices": (420,572,2240),
    }[name]
    result = image.copy()
    if name == "notices":
        result.alpha_composite(Image.new("RGBA",result.size,(13,10,8,104)))
    w = max_width/len(columns)-12
    waveform = BY_ID["osc1_waveform"]["hit"]
    glide = BY_ID["glide"]["hit"]
    pitch = BY_ID["pitch_wheel"]["hit"]
    anchors = {
        "WAVEFORM 1–3": (waveform[2]+12, xy("osc1_waveform")[1]+27, 598),
        "GLIDE": (glide[0]-527, xy("glide")[1]+10, 505),
        "PITCH": (pitch[2]+14, xy("pitch_wheel")[1]-104, 560),
    }
    for heading, rows in columns:
        if name == "parameter-menu":
            x,y,w = anchors[heading]
        pitch = min(48, 500/len(rows))
        bottom = y+86+pitch*len(rows)
        FOREGROUND[name].append((x,y,x+w,bottom))
        deck(result,x,x+w,y,bottom,heading)
        for i,item in enumerate(rows):
            words,value = item if isinstance(item,tuple) else (item,"")
            yy = y+79+pitch*i
            if i % 2 == 0:
                box(result,(x+12,yy-pitch*.42,x+w-12,yy+pitch*.42),"#2b241d",radius=4)
            caption(result,(x+24,yy),words,23,bold=False,width=w*(.60 if value else .88),align="left")
            if value:
                caption(result,(x+w*.78,yy),value,19,AMBER,width=w*.41)
        x += w+12
    return result

def titles_for_lfo():
    labels = {}
    for i in range(1,5):
        for name in ("mode","mono","timed","on","polarity"):
            labels[f"lfo{i}_{name}"] = {"timed":"SYNC","polarity":"UNI"}.get(name,name.upper())
        labels[f"lfo{i}.modulates"] = f"MODULATES  {i if i < 3 else 0}"
    return labels


def review_crops(image):
    for name, rect in [
        ("iron-and-flanged-mixer",(790,152,1282,901)),
        ("walnut-and-brass",(60,8,925,134)),
        ("manometer-and-feedback",(1194,604,1421,891)),
        ("quality-and-power",(2508,688,3080,924)),
        ("preset-dot-field",(850,944,1262,1016)),
        ("filter-and-cloth",(1420,349,2101,917)),
    ]:
        image.crop(pixel_box(rect)).save(OUT / "crops" / f"{name}.png")


def raster_captions():
    mask_file = OUT/"caption-ink-mask.png"
    with Image.open(mask_file) as frame:
        alpha = frame.getchannel("A").point(lambda v: 255 if v >= 48 else 0)
    with (OUT/"checks/caption-centering.tsv").open("w") as report:
        print("id\tdelta_x_4k\tdelta_y_4k\tink_height_4k",file=report)
        for entry in SURFACES["rail"] + SURFACES["standalone"]:
            if entry["kind"] != "button":
                continue
            x,y = entry["pos"]
            l,t,r,b = pixel_box(inset(entry["hit"],3))
            a,c,d,e = alpha.crop((l,t,r,b)).getbbox()
            dx = (l+(a+d)/2)-(x*SCALE)
            dy = (t+(c+e)/2)-(H/2+(y-1775/2)*SCALE)
            print(f"{entry['id']}\t{dx:.3f}\t{dy:.3f}\t{e-c}",file=report)
            assert max(abs(dx),abs(dy)) <= 1, (entry["id"],dx,dy)


raster_captions()
AUDIT = Clearance(OUT,MANIFEST,(W,H),3108)
FOREGROUND = defaultdict(list)
CABLES = braids()
visible_routes("hero",(W,H)).save(OUT/"modulation-upper-mask.png")
visible_routes("wheels",(W,H)).save(OUT/"modulation-wheels-mask.png")
image = compose_hero()
hosted = compose_hero(hosted=True)
save(image,"keys")
save(hosted,"plugin")
rail_states = image.copy()
with Image.open(OUT/"rail-held.png") as held:
    rail_states.paste(held, tuple(map(px,(2*1205,2*470))))
rail_state(rail_states,"keys")
x,y = xy("rail.lfo")
box(rail_states,(x-37,y-25,x+37,y+25),None,"#e7c49b",radius=4)
x,y = xy("rail.arp")
box(rail_states,(x-18,y-25,x+18,y-18),"#9a7251",radius=2)
save(rail_states,"rail-states")
compact = image.crop((0,0,W,px(BAY_Y)))
for n in range(3):
    x = 3071 + 7*n
    line(compact, ((x, BAY_Y-4), (x+15, BAY_Y-19)), BRASS, 2)
save(compact,"compact")
review_crops(Image.alpha_composite(image,visible_routes("hero",(W,H))))

global_values = {f"global.{k}":v for k,v in
    [("voices","8"),("entropy","36"),("width","65"),("inner","25"),
     ("detune","-3.2"),("drive","7.5"),("level","-12")]}
global_panel = hardware_page(image,"global",{
    "global.stereo_mode.double":"DOUBLE","global.stereo_mode.scatter":"SCATTER",
    "global.voice_mode.mono":"MONO","global.voice_mode.poly":"POLY","global.voice_mode.unison":"UNISON",
    "global.placement.center":"CENTER","global.placement.even":"EVEN","global.auto":"MEASURED",
    "global.auto_gain.on":"AUTO GAIN",
},global_values,"GLOBAL",original_print="lower-print.png")
save(global_panel,"global")
wheels = image.copy()
pitch_x,pitch_y = xy("pitch_wheel")
line(wheels,((pitch_x-32,pitch_y),(pitch_x+32,pitch_y)), "#d7b384",3)
velocity_tip = (387,1057,945,1109)
box(wheels,velocity_tip, "#36291f",BRASS)
caption(wheels,(410,1083),"VELOCITY   V → CUTOFF   +25%",19,AMBER,align="left")
FOREGROUND["wheels"] = [velocity_tip]
save(wheels,"wheels")

lfo = hardware_page(image,"lfo",titles_for_lfo(),{},"LFO",original_print="page-lfo-print.png")
save(lfo,"lfo")
macro_panel = image.copy()
box(macro_panel,(15,BAY_Y,366,1769),IRON,RULE)
for entry in SURFACES["macro"]:
    n = entry["id"][5]
    if entry["kind"] == "knob":
        pot(macro_panel,entry,"")
    elif entry["kind"] == "jack":
        x,y = entry["pos"]
        ImageDraw.Draw(macro_panel).ellipse(pixel_box((x-14,y-14,x+14,y+14)),fill=WINDOW,outline=BRASS,width=px(3))
    else:
        paint_field(macro_panel,entry,f"MACRO {n}",18)
save(macro_panel,"macro")

expr_names = {"exp.input":"MPE LOWER","exp.last":"CHANNEL 3","exp.modulates":"MODULATES   2"}
expr_values = {f"{k}.readout":v for k,v in
    [("pressure_filter","18"),("pressure_mod","25"),("timbre_filter","-12"),
     ("timbre_mod","-0.8"),("velocity_curve","50"),("velocity_floor","10")]}
save(hardware_page(image,"exp",expr_names,expr_values,"EXP",original_print="page-expression-print.png"),"exp")

arp_names = {"arp_up_down":"UP/DOWN","arp_rate":"RATE","arp_octaves":"OCTAVES","arp_gate":"GATE","arp_swing":"SWING",
             "arp.up_down":"UP/DOWN"}
arp_values = {f"arp_{k}.readout":v for k,v in [("rate","1-8"),("octaves","2"),("gate","65"),("swing","50")]}
save(hardware_page(image,"arp",arp_names,arp_values,"ARP",bottom=1306),"arp")
fx_names = {f"fx.slot{i}.name":name for i,name in enumerate(("TAPE DELAY","PLATE REVERB","EMPTY","EMPTY"),1)}
for i in range(1,5):
    fx_names[f"fx.slot{i}.on"] = "ON" if i == 1 else "OFF"
    for pin in range(1,5):
        fx_names[f"fx.slot{i}.pin{pin}.value"] = (("MIX","TIME","FEEDBACK","COLOR")[pin-1] if i == 1 else "-")
        fx_names[f"fx.slot{i}.pin{pin}.menu"] = "+"
        fx_names[f"fx.slot{i}.pin{pin}"] = ""
def post_output_pipe(frame):
    line(frame,((485,1183),(2962,1183)),"#151612",15)
    line(frame,((485,1183),(2962,1183)),"#5e5648",9)
    for x in (955,1574,2197,2807):
        box(frame,(x-6,1173,x+6,1193),BRASS,"#291e14",radius=2)
        line(frame,((x+29,1178),(x+36,1183),(x+29,1188)),BRASS,2)
    for x, label in ((475,"MAIN OUT"),(2991,"OUT")):
        box(frame,(x-52,1168,x+54,1198),"#27241f",RULE)
        caption(frame,(x+1,1183),label,15)
    return frame


fx = post_output_pipe(hardware_page(image,"fx",fx_names,{},"FX • STANDALONE",bottom=1220))
save(fx,"fx")
save(post_output_pipe(hardware_page(image,"fx_pins",fx_names,{},"FX • PINNED CONTROLS",bottom=1411)),"fx-pins")

preset = hardware_page(image,"presets",{
    "presets.search":"SEARCH", "presets.midi_learn":"MIDI MAP","presets.favourites":"FAVORITES",
    "presets.save_as":"SAVE AS","presets.update":"CHECK FOR UPDATES",
},{},"PRESETS",x0=15)
for i,(name,tag) in enumerate([("Workshop Bass","BASS"),("Copper Lead","LEAD"),("Valve Key","KEYS"),("Low Manifold","BASS")]):
    y=1290+i*78
    box(preset,(210,y,2267,y+59),("#57422d" if i == 0 else "#30271e"),RULE)
    caption(preset,(241,y+30),name,24,align="left")
    caption(preset,(1978,y+30),tag,18,AMBER)
    caption(preset,(2211,y+30),"FAV",17)
save(preset,"presets")

overlays = {
    "preset-edit": ("PRESET SAVE AND EDIT STATES", [
        ("SAVE AS",[("Name","Workshop Bass"),("Tags","BASS"),("Cancel",""),("Save",""),("Status","Name available")]),
        ("RENAME AND TAGS",[("Name","Copper Lead"),("Tags","LEAD"),("Cancel",""),("Confirm","")]),
        ("DELETE PRESET",[("Preset","Copper Lead"),("Factory presets","Can be restored"),("Cancel",""),("Delete","")]),
    ]),
    "preset-list": ("PRESET ROW AND UPDATE STATES", [
        ("PRESET LIST",[("Workshop Bass","SELECTED"),("Copper Lead","FAVORITE"),("Filter","BASS"),("Tags","BASS · LEAD")]),
        ("UPDATE",[("Check for updates","Ready"),("Checking","In progress"),("Result","Up to date")]),
    ]),
    "midi-list": ("PRESET DRAWER · MIDI MAP", [
        ("CONTROLLER ASSIGNMENTS",[("Cutoff","CC 74"),("Mod Wheel","CC 1"),("Reserved","CC 123"),("Preset Next","Waiting"),("Learn",""),("Cancel",""),("Remove",""),("Status","Move a controller")]),
    ]),
    "settings": ("SETTINGS MENU", [
        ("APPEARANCE",[("Look","Pneumatic Works"),("Built-in looks","Classic / Realistic"),("Lettering","Standard / Large"),("Print","Standard / Quiet"),("Dials","Hardware / Semitones")]),
        ("WINDOW AND INPUT",[("Window size","Fit to screen"),("Hover cables","On"),("Wheel source","CC 1"),("MPE options","Lower zone"),("What's New","")]),
        ("STANDALONE",[("Audio & MIDI",""),("Agents","Allow / Off"),("Agent setup",""),("Agent status","Available")]),
    ]),
    "settings-submenu": ("SETTINGS AND CONTEXT SUBMENUS", [
        ("WINDOW SIZE",["Fit to Screen","100%","125%","150%"]),
        ("MOD WHEEL SOURCE",["CC 1 · Mod Wheel","CC 2 · Breath","Other CC…"]),
        ("MPE",[("Input","Lower Zone"),("Timbre Rest","64")]),
        ("QUALITY / MIDI",["Show indicator","Hide indicator","Learn","Cancel","Remove","MIDI list"]),
    ]),
    "parameter-menu": ("UPPER CONTROL CONTEXT MENUS", [
        ("WAVEFORM 1–3",[("Waveform","Stepped"),("Waveform","Continuous"),("MIDI Learn","")]),
        ("GLIDE",[("Range","Normal"),("Range","Long"),("MIDI Learn","")]),
        ("PITCH",[("MIDI Bend Range","2 semitones"),("Value entry","2")]),
    ]),
    "lfo-menu": ("CONTEXT MENU · EACH LFO HAS THE SAME OPTIONS", [
        ("WAVE",["Stepped","Continuous","Reverse"]),
        ("MODULATES",["Cutoff","Depth…","Remove","Remove All"]),
        ("APPEARANCE",["Color","Edges"]),
    ]),
    "modulation-overlay": ("MODULATION · SOURCE AND TARGET STATES", [
        ("ASSIGNMENT",[("Source","LFO 1"),("Target","Cutoff"),("Depth","25%"),("Remove",""),("Remove All",""),("Hover","Source to target")]),
        ("SOURCE",[("LFO","Color / Edges"),("Macro","Color / Rename"),("Velocity","Modulates"),("MIDI Map","Waiting for CC")]),
        ("VALUE ENTRY",[("Value","-3.2"),("Invalid value","Out of range"),("Tooltip","Cutoff"),("Assignment ring","1 source")]),
    ]),
    "fx-browser": ("STANDALONE FX · SEARCH AND PARAMETER ACTIONS", [
        ("EFFECTS",[("Search","delay"),("Sort","Name / Maker / Type / Recent"),("Tape Delay","Ready"),("Replace",""),("Remove",""),("Retry",""),("Status","Effect ready")]),
        ("PARAMETERS",[("All / Pinned","All"),("Mix","25%"),("Sync","Stepped"),("Pin",""),("Repin",""),("Unpin",""),("Confirm","Replace effect?")]),
    ]),
    "notices": ("EDITOR NOTICES AND MODAL STATES", [
        ("WHAT'S NEW",["Release notes","Scroll","Close"]),
        ("STATUS",["Real-time audio unavailable","Settings saved","MIDI assigned","Update available"]),
        ("STANDALONE ERROR",["Audio output couldn't open","Close"]),
    ]),

}
for name,(label,columns) in overlays.items():
    base = lfo if name == "lfo-menu" else fx if name == "fx-browser" else image
    save(overlay(base,name,label,columns),name)


def svg_layer(svg):
    png = subprocess.check_output(["rsvg-convert","--width",str(W),"--height",str(H)],input=svg.encode())
    with Image.open(BytesIO(png)) as layer:
        return layer.convert("RGBA")


ultra = Image.alpha_composite(*hero_layers(quality="ultra"))
for variant, name in (("split", "ultra-notice"), ("whole", "ultra-notice-compact")):
    layer = svg_layer((OUT/"native-dialog"/f"ultra-notice-{variant}.svg").read_text())
    FOREGROUND[name] = [tuple(v/SCALE for v in layer.getchannel("A").getbbox())]
    stage = Image.alpha_composite(ultra, layer)
    if variant == "whole":
        stage = stage.crop((0,0,W,px(BAY_Y)))
    save(stage,name)
save(ultra,"ultra-notice-dismissed")


def standalone_dialog(state):
    """Use the product's checked modal SVG and its real positions, dressed in the theme palette."""
    svg = (OUT/"native-dialog"/f"{state}.svg").read_text()
    for native,pneumatic in {
        "#08090b":"#100d09","#1f2228":"#2e261e","#4a4640":"#9d764f","#f0a030":"#e5ae6d",
        "#15171b":"#211b16","#3a3022":"#55402d","#82715c":"#aa8052","#a6a5a1":"#c0aa90",
    }.items():
        svg = svg.replace(native,pneumatic)
    return Image.alpha_composite(image,svg_layer(svg))


dialogs = {
    "standalone-settings": "refresh-focus",
    "standalone-settings-menu": "tempo-list",
    "standalone-settings-error": "apply-error",
    "standalone-settings-realtime": "realtime-warning",
    "standalone-settings-realtime-error": "realtime-and-issue",
}
for view, state in dialogs.items():
    FOREGROUND[view] = [(360,155,2740,1635)]
    save(standalone_dialog(state),view)


def dialog_notices():
    # The production SVG supplies the lines and coordinates for each read-only state.
    rows = []
    for state, expected in (("refresh-focus", [67,135]), ("apply-error", [67,135]),
                            ("realtime-warning", [67,101,135]),
                            ("realtime-and-issue", [67,101,135,169])):
        tree = ElementTree.parse(OUT/"native-dialog"/f"{state}.svg")
        messages = []
        for item in tree.iter("{http://www.w3.org/2000/svg}text"):
            words = item.text or ""
            if item.get("fill") == "#e5b94d" or words.startswith("External input is adapted"):
                messages.append((float(item.get("y")), words))
        status_y = next(float(item.get("y")) for item in tree.iter("{http://www.w3.org/2000/svg}text")
                        if (item.text or "").startswith(("STOPPED   ","RUNNING   ","ERROR   ","STARTING   ","RECOVERING   ")))
        assert [y-status_y for y, _ in messages] == expected, (state,status_y,messages)
        rows.extend((state, y, words) for y, words in messages)
    with (OUT/"checks/dialog-read-only.tsv").open("w") as report:
        print("state", "baseline_y", "text", sep=chr(9), file=report)
        for row in rows:
            print(*row, sep=chr(9), file=report)


dialog_notices()

standalone = image.copy()
with Image.open(OUT/"standalone-held.png") as held:
    # Native OptiX crop of the held PANIC cap and surrounding case, aligned to its source bounds.
    standalone.paste(held, tuple(map(px,(2*1205,2*10))))
ink_asset(standalone,"display-tempo.png",BY_ID["standalone.tempo"]["hit"],"tempo held",height=32)
x,y = xy("standalone.panic")
box(standalone,(x-19,y+20,x+19,y+25),"#e9b675",radius=3)
FOREGROUND["standalone"] = [(2350,145,3020,406)]
deck(standalone,2350,3020,145,406,"TEMPO")
for i, text in enumerate(("120 BPM","Modulates: none","Available sources")):
    caption(standalone,(2390,231+55*i),text,22,align="left")
save(standalone,"standalone")

# Each of the canonical source surfaces appears as its own plate or in an identified composition.
coverage = {
    "upper":"keys; compact", "wheels":"wheels", "keys":"keys", "global":"global",
    "lfo":"lfo", "macro":"macro", "exp":"exp", "arp":"arp", "fx":"fx", "fx_pins":"fx-pins",
    "rail":"keys; plugin; compact; rail-states", "window":"keys; compact", "standalone":"standalone",
    "presets":"presets", "preset_list":"preset-list; presets", "preset_edit":"preset-edit",
    "midi_list":"midi-list", "settings":"settings", "settings_submenu":"settings-submenu",
    "parameter_menu":"parameter-menu", "lfo_menu":"lfo-menu", "modulation_overlay":"modulation-overlay; keys",
    "notices":"notices; ultra-notice; ultra-notice-compact; ultra-notice-dismissed",
    "standalone_settings":"; ".join(dialogs), "fx_browser":"fx-browser",
}
assert set(coverage) == set(SURFACES), set(SURFACES) ^ set(coverage)
with (OUT / "checks/plate-coverage.tsv").open("w") as report:
    print("surface\tplacement templates\tproof plate",file=report)
    for surface, names in sorted(coverage.items()):
        print(f"{surface}\t{len(SURFACES[surface])}\t{names}",file=report)
with (OUT / "checks/dot-centering.tsv").open("w") as report:
    print("name\tglass_l\tglass_t\tglass_r\tglass_b\tink_l\tink_t\tink_w\tink_h\tdelta_x_px\tdelta_y_px",file=report)
    for row in CENTERING:
        print(*row,sep="\t",file=report)
with (OUT / "checks/ink-isolation.tsv").open("w") as report:
    print("surface\tpixels_changed_outside_dynamic_ink",file=report)
    for view in INK_ISOLATION:
        print(view,0,sep="\t",file=report)

for part in ("switch", "keys", "keys-rake", "standalone"):
    a = Image.open(OUT/f"{part}-released.png")
    b = Image.open(OUT/("standalone-held.png" if part == "standalone" else f"{part}-pressed.png"))
    assert a.size == b.size and ImageChops.difference(a,b).getbbox()
    size = (2*a.width+20,a.height+42)
    pair = Image.new("RGB",size,"#261e17")
    pair.paste(a,(0,42))
    pair.paste(b,(a.width+20,42))
    caption(pair,((a.width/2)/SCALE,21/SCALE),"RELEASED",18)
    caption(pair,((a.width+20+a.width/2)/SCALE,21/SCALE),"PRESSED",18)
    pair.save(OUT/f"travel-{part}.png")

# Use the stock live QUALITY states at one consistent physical aperture scale.
quality = Image.new("RGBA",(725,246),IRON)
for i,(state,label) in enumerate([("lo","LO"),("hi","HI"),("ultra","ULTRA")]):
    x=(i+.5)*725/3/SCALE
    caption(quality,(x,26),label,24)
    ink_asset(quality,f"quality-{state}.png",(x-73,44,x+73,184),inset=1)
quality.convert("RGB").save(OUT/"quality-states.png")

AUDIT.finish()
counts = (len(MANIFEST),len({p for c in MANIFEST for p in c["param"]}),sum(not c["param"] for c in MANIFEST))
assert len(BY_ID) == counts[0]
assert BY_ID["notices.ultra_notice_dismiss"]["kind"] == "action"
print(f"{counts} actual inventory; {len(coverage)} source surfaces; {len(CENTERING)} centred live ink samples.")
print("Non-parameter types:", dict(sorted(Counter(c["kind"] for c in MANIFEST if not c["param"]).items())))
