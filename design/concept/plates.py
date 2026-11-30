#!/usr/bin/env python3
"""Compose the concept plates, live ink and same-scale review crops."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from math import hypot, pi, sin
import json
from pathlib import Path
import sys
import tomllib

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
W, H = 3840, 2193
SCALE = W / 3108
FONT = ROOT / "third_party/urw-gothic"
PACK = tomllib.loads((ROOT / "design/pack/layout.toml").read_text())
RAIL_Y = 925
BAY_Y = 1041
INK = "#f5e5c5"
NICKEL = "#b8ada6"
PHENOLIC = "#49232f"
WINDOW = "#201114"
RAIL = "#2b1720"
RULE = "#896873"
AMBER = "#ff8c3a"
CAP = "#54333d"
SELECTED = "#77505b"

MANIFEST = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
BY_ID = {c["id"]: c for c in MANIFEST}
SURFACES = defaultdict(list)
for entry in MANIFEST:
    SURFACES[entry["surface"]].append(entry)

(OUT / "plates").mkdir(exist_ok=True)
(OUT / "default").mkdir(exist_ok=True)
(OUT / "crops").mkdir(exist_ok=True)
CENTERING = []
CAPTIONS = defaultdict(list)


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


def caption(image, at, words, size, color=INK, bold=True, width=None, align="center", audit=None):
    draw = ImageDraw.Draw(image)
    x, y = map(px, at)
    f = font(size, bold)
    if width:
        while size > 11 and draw.textlength(words, font=f) > px(width):
            size -= 1
            f = font(size, bold)
    mask, offset = f.getmask2(words, mode="L", anchor="ls")
    l,t,r,b = mask.getbbox() or (0,0,0,0)
    if l == r or t == b:
        return
    l,r = l+offset[0],r+offset[0]
    t,b = t+offset[1],b+offset[1]
    origin_x = x-l if align == "left" else round(x-(l+r)/2)
    origin_y = round(y-(t+b)/2)
    draw.text((origin_x,origin_y), words, font=f, fill=color, anchor="ls")
    if audit:
        assert abs(origin_y+(t+b)/2-y) <= .5
        CAPTIONS[audit].append((words,(origin_x+l,origin_y+t,origin_x+r,origin_y+b)))


def box(image, rect, fill, outline=None, radius=5):
    ImageDraw.Draw(image).rounded_rectangle(pixel_box(rect), radius=px(radius), fill=fill,
                                          outline=outline, width=max(1,px(1.3)))


def line(image, points, fill=RULE, width=1.3):
    ImageDraw.Draw(image).line([tuple(map(px, p)) for p in points], fill, max(1,px(width)))


def glass(image, rect):
    box(image, rect, NICKEL, radius=6)
    x0,y0,x1,y1 = rect
    box(image, (x0+3,y0+3,x1-3,y1-3), WINDOW, "#573b43", radius=4)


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


@lru_cache(None)
def dot_font():
    masks = {}
    for line in (OUT/"native-art/dot-font.tsv").read_text().splitlines():
        code,*rows = map(int,line.split())
        masks[chr(code)] = rows
    return masks


def dot_text(image, at, words, pitch=4.0, align="left", colour=AMBER):
    masks = dot_font()
    words = words.upper()
    dots = [(i*6+c,j) for i,ch in enumerate(words)
            for j,bits in enumerate(masks.get(ch,masks["?"]))
            for c in range(5) if bits & (16 >> c)]
    if not dots:
        return
    l,r = min(c for c,_ in dots),max(c for c,_ in dots)
    t,b = min(j for _,j in dots),max(j for _,j in dots)
    x,y = at
    x -= pitch*((l+r)/2 if align=="center" else l)
    y -= pitch*(t+b)/2
    radius = pitch*.30
    draw = ImageDraw.Draw(image)
    for c,j in dots:
        cx,cy = x+c*pitch,y+j*pitch
        draw.ellipse(pixel_box((cx-radius,cy-radius,cx+radius,cy+radius)),fill=colour)
    return pixel_box((x+l*pitch-radius,y+t*pitch-radius,x+r*pitch+radius,y+b*pitch+radius))


def inset(rect, n):
    a,b,c,d = rect
    return (a+n,b+n,c-n,d-n)


def linear(v):
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4


def srgb(v):
    return 12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055


def status_lamp(image, identifier, value, under=None):
    if not value:
        return
    entry = BY_ID[identifier]
    x,y = map(px,entry["pos"])
    l,t,r,b = entry["hit"]
    dome = .71*min(24,min(r-l,b-t)*.40)
    radius = px(dome)
    base = under if under is not None else image
    for row in range(y-radius,y+radius+1):
        for col in range(x-radius,x+radius+1):
            d = hypot(col-x,row-y)/(SCALE*dome)
            if d>=1:
                continue
            colour = base.getpixel((col,row))[:3]
            core = 1/(1+(d/.30)**2.25)
            scatter = (1-d*d)**.29
            k = value*(.30*scatter+.60*core)
            rgb = tuple(round(255*srgb((1-k)*linear(old/255)+k*glow))
                        for old,glow in zip(colour,(1.0,.46,.10)))
            image.putpixel((col,row),(*rgb,255))


def upper_ink(standalone, *, include_dials=True):
    layer = Image.new("RGBA", (W,H))
    native = recolour_native(OUT / "native-art/panel-dials.png")
    dials = native.resize((W,px(RAIL_Y)),Image.Resampling.LANCZOS)
    if include_dials:
        layer.alpha_composite(dials)
    label_group = "standalone upper" if standalone else "plug-in upper"
    for entry in PACK["text"]:
        x,y = entry["at"]
        caption(layer, (x,y+130), entry["text"], entry["size"], audit=label_group)
    for words, bounds in CAPTIONS[label_group]:
        if words not in {"OVERLOAD","MOD MIX"}:
            continue
        l,t,r,b = bounds
        margin = (b-t+1)//2
        nearby = dials.getchannel("A").crop((l-margin,t-margin,r+margin,b+margin))
        assert nearby.getextrema()[1] < 32, f"{words} must clear the source dial ink"
    if standalone:
        min_gap = min(
            max(a[0]-b[2],b[0]-a[2],a[1]-b[3],b[1]-a[3],0) / (a[3]-a[1])
            for words,a in CAPTIONS[label_group]
            if words in {"OSCILLATORS","MIXER","FILTER","AMPLIFIER","OUTPUT"}
            for b in (pixel_box(entry["hit"]) for entry in SURFACES["standalone"])
        )
        assert min_gap >= .5, "Standalone controls must clear the stage titles"
        with (OUT/"checks/standalone-title-fit.txt").open("w") as report:
            print(f"Nearest stage title to standalone glass or control: {min_gap:.3f} cap heights",file=report)
    caption(layer, (2935,36), "CA-72", 29, audit=label_group)
    line(layer,((2360,157),(2360,140)),NICKEL,1.8)
    line(layer,((2356,145),(2360,139),(2364,145)),NICKEL,1.8)
    return layer


def recolour_native(path):
    source = Image.open(path).convert("RGBA")
    result = Image.new("RGBA",source.size,INK)
    result.putalpha(source.getchannel("A"))
    return result


def cap_text(image, entries, group):
    for entry in entries:
        name = entry["id"]
        words = {"rail.star":"FAV","rail.prev":"<","rail.next":">","rail.settings":"SET",
                 "octave_up":"+","octave_down":"−"}.get(name,entry["label"].upper())
        draw_bounds = entry["hit"]
        transport = entry["surface"] == "standalone"
        caption(image, entry["pos"], words, 20 if transport else 22,
                width=draw_bounds[2]-draw_bounds[0]-(32 if transport else 13), audit=group)


def wheel_print(plate, audit=None):
    for identifier,label in (("note_priority","PRIORITY"),("retrigger","RETRIGGER"),
                             ("glide_on","GLIDE"),("decay_on","DECAY")):
        _,y = xy(identifier)
        passive = BY_ID.get(identifier.removesuffix("_on")+"_jack")
        left = passive["hit"][2]+15 if passive else 43
        caption(plate,(left,y),label,22,width=136,align="left",audit=audit)
        if not passive:
            line(plate,((178,y),(BY_ID[identifier]["hit"][0]-9,y)),RULE,1.5)
    x,_ = xy("velocity_lamp.1")
    xr,_ = xy("velocity_lamp.10")
    _,y = xy("velocity_jack")
    caption(plate,((x+xr)/2,y-13),"VELOCITY",18,audit=audit)
    for id,word in (("pitch_wheel","PITCH"),("mod_wheel","MOD")):
        x,_ = xy(id)
        caption(plate,(x,1475),word,20,audit=audit)


def compose_hero():
    raw = Image.open(OUT / "cycles-hero.png").convert("RGBA")
    assert raw.size == (W,H)
    print_layer = upper_ink(True)
    cap_text(print_layer, [e for e in SURFACES["rail"] if e["kind"]=="button"], "standalone rail")
    cap_text(print_layer, [BY_ID[k] for k in ("standalone.typing","standalone.midi","standalone.panic")], "transport")
    cap_text(print_layer, [BY_ID[k] for k in ("octave_up","octave_down")], "octave")
    for id, words in (("osc1_on","ON"),("osc2_on","ON"),("osc3_on","ON"),
                      ("noise_on","NOISE"),("ext_on","EXT IN")):
        caption(print_layer,xy(id),words,21,audit="mixer caps")
    wheel_print(print_layer,"left hand")
    print_layer.save(OUT / "static-print.png")
    raw = Image.alpha_composite(raw, print_layer)

    layer = Image.new("RGBA", (W,H))
    ink_asset(layer,"display-preset.png",(262,955,1844,1005),"preset",height=34)
    ink_asset(layer,"display-tempo.png",BY_ID["standalone.tempo"]["hit"],"tempo",height=32)
    ink_asset(layer,"display-range.png",BY_ID["keyboard_range"]["hit"],"keyboard range",inset=3,height=22)
    x,y = xy("quality_indicator")
    ink_asset(layer,"quality-hi.png",(x-39,y-34,x+39,y+34),"quality-hi",inset=1)
    status_lamp(layer,"power_lamp",.84,raw)
    status_lamp(layer,"overload",.26,raw)
    for i in range(1,7):
        status_lamp(layer,f"velocity_lamp.{i}",.52,raw)
    layer.save(OUT / "dynamic-ink.png")
    result = Image.alpha_composite(raw,layer)
    keys_light = BY_ID["rail.keys"]
    selected_rail(result,keys_light,"KEYS").convert("RGB").save(OUT / "hero.png")
    direct = Image.open(OUT/"cycles-default.png").convert("RGBA")
    assert direct.size == (1380,788)
    for overlay in (print_layer,layer):
        direct.alpha_composite(overlay.resize(direct.size,Image.Resampling.LANCZOS))
    active_keys = selected_rail(Image.new("RGBA",(W,H)),keys_light,"KEYS")
    direct.alpha_composite(active_keys.resize(direct.size,Image.Resampling.LANCZOS))
    direct.convert("RGB").save(OUT/"hero-default.png")

    bare = Image.open(OUT / "cycles-face.png").convert("RGBA")
    Image.alpha_composite(bare,upper_ink(False)).convert("RGB").save(OUT / "static-face.png")
    return result


def paint_field(image, entry, words, size=21, *, selected=False):
    rect = inset(entry["hit"], 3)
    cx,cy = entry["pos"]
    if entry["kind"] in {"display","field"}:
        glass(image, rect)
        pitch = min(4.5,(rect[2]-rect[0]-12)/max(1,len(words)*6), (rect[3]-rect[1]-8)/9)
        if pitch >= 1.5:
            dot_text(image,(cx,cy),words,pitch,align="center")
    else:
        box(image, rect, (SELECTED if selected else CAP), NICKEL)
        caption(image,(cx,cy),words,size,INK,width=rect[2]-rect[0]-10)


def scope(image, entry, i):
    rect = inset(entry["hit"],2)
    glass(image,rect)
    a,b,c,d = inset(rect,9)
    line(image,((a,(b+d)/2),(c,(b+d)/2)), "#754d59",1)
    if entry["id"] == "exp.response":
        # The input/output velocity curve rises monotonically from the chosen floor.
        pts = [(a+(c-a)*j/100, d-(d-b)*(.10+.9*(j/100)**1.5)) for j in range(101)]
    else:
        pts = [(a+(c-a)*j/100, (b+d)/2 + (d-b)*.38*sin(j*pi*(2+i%3)/50)) for j in range(101)]
    line(image,pts,"#e1c7b6",1.8)


def selected_rail(image, entry, words):
    l,t,r,b = entry["hit"]
    x,y = entry["pos"]
    tint = Image.new("RGBA",image.size)
    transport = entry.get("surface") == "standalone"
    half = 17 if transport else 21
    box(tint,(l+13,y-half,r-13,y+half),(167,90,49,101),radius=7)
    line(tint,((l+18,y+half-4),(r-18,y+half-4)),AMBER,2)
    caption(tint,(x,y),words,20 if transport else 22,AMBER,width=r-l-(32 if transport else 15))
    return Image.alpha_composite(image,tint)


def save(image, name):
    which = {"global":"global","keys":"keys","lfo":"lfo","lfo-pressed":"lfo","macro":"macro",
             "mixer-pressed":"keys","transport-pressed":"keys",
             "exp":"exp","arp":"arp","fx":"fx","fx-pins":"fx","settings":"settings"}
    if name in which:
        rail = which[name]
        image = selected_rail(image,BY_ID["rail."+rail],"SET" if rail=="settings" else rail.upper())
    image = image.convert("RGB")
    image.save(OUT / "plates" / f"{name}.png", compress_level=4)
    size = (1380, round(image.height*1380/image.width))
    image.resize(size, Image.Resampling.LANCZOS).save(OUT / "default" / f"{name}.png", compress_level=6)


def panel(image, left):
    result = image.copy()
    box(result,(left,BAY_Y,3093,1769),PHENOLIC,RULE,radius=7)
    return result


def paste_render(image, filename, rect):
    a,b,c,d = pixel_box(rect)
    tile = Image.open(OUT/filename).convert("RGBA")
    # Cycles border rounding may differ from source coordinates by one native pixel.
    assert abs(tile.width-(c-a)) <= 2 and abs(tile.height-(d-b)) <= 2, (filename,tile.size,(c-a,d-b))
    result = image.copy()
    result.alpha_composite(tile.resize((c-a,d-b),Image.Resampling.LANCZOS),(a,b))
    return result


def native_page(image,surface, *, pressed=False):
    extents = {
        "macro":(0,BAY_Y,370,1775),
        "arp":(370,BAY_Y,3108,BAY_Y+265),
        "fx":(370,BAY_Y,3108,BAY_Y+170),
        "fx_pins":(370,BAY_Y,3108,BAY_Y+370),
    }
    filename = f"cycles-page-{surface}{'-pressed' if pressed else ''}.png"
    return paste_render(image,filename,extents.get(surface,(370,BAY_Y,3108,1775)))


def hardware_page(image, surface, shorts, values, *, original_print=None, pressed=False):
    result = native_page(image,surface,pressed=pressed)
    rows = SURFACES[surface]
    if surface == "fx_pins":
        rows = SURFACES["fx"] + rows
    for i,e in enumerate(rows):
        key = e["id"]
        kind = e["kind"]
        x,y = e["pos"]
        words = shorts.get(key,e["label"])
        if key in values and kind == "display":
            ink_asset(result,f"digits-{values[key]}.png",inset(e["hit"],3),key,inset=5,height=37)
        elif kind in {"knob","selector"}:
            if not original_print and words:
                radius = (e["hit"][3]-e["hit"][1])*.401
                caption(result,(x,y-radius-28),words,23,width=160)
        elif kind == "jack":
            continue
        elif key.endswith(".scope") or key == "exp.response":
            scope(result,e,i)
        elif key == "global.voice_field":
            left,_,right,_ = e["hit"]
            for n in range(8):
                dx = (n-3.5)*(right-left)/10
                r = 3+(n%3)*3
                ImageDraw.Draw(result).ellipse(pixel_box((x+dx-r,y-r,x+dx+r,y+r)),fill=AMBER)
        elif kind in {"display","field"}:
            l,t,r,b = e["hit"]
            pitch = min(4.25,(r-l-12)/max(1,len(words)*6),(b-t-8)/9)
            if pitch >= 1.5:
                dot_text(result,(x,y),words,pitch,align="center")
        else:
            selected=key in {"arp.up","arp.on","global.voice_mode.poly",
                             "global.stereo_mode.scatter","global.placement.even","global.auto_gain.on","fx.slot1.on"}
            l,t,r,b = e["hit"]
            footer_key = surface == "lfo" and key.endswith(("_on","_polarity"))
            if footer_key:
                width = 32 if key.endswith("_on") else 60
                state = "pressed" if pressed else "released"
                caption(result,(x,y),words,18,AMBER if pressed else INK,width=width,
                        audit=f"lfo {state}")
            else:
                caption(result,(x,y),words,22,AMBER if selected else INK,width=r-l-16)
    if original_print:
        native = recolour_native(OUT / "source-layout" / original_print)
        native = native.resize((W,H-px(RAIL_Y)),Image.Resampling.LANCZOS)
        masks = {"lower-print.png": (370,BAY_Y,3080,1750),
                 "page-lfo-print.png": (370,BAY_Y,3080,1748),
                 "page-expression-print.png": (370,BAY_Y,3080,1745)}
        a,b,c,d = pixel_box(masks[original_print])
        tile = native.crop((a,b-px(RAIL_Y),c,d-px(RAIL_Y)))
        if surface == "lfo":
            source = json.loads((OUT/"source-layout/footer-hits.json").read_text())
            for bank in source["lfo"]:
                x,y,w,h = bank["title"]
                l,t,r,f = pixel_box((x-3,y-5,x+w+3,y+h+5))
                region = (l-a,t-b,r-a,f-b)
                ink = tile.crop(region)
                bounds = ink.getchannel("A").getbbox()
                assert bounds
                glyph = ink.crop(bounds)
                glyph = glyph.resize((round(glyph.width*.86),round(glyph.height*.86)),
                                     Image.Resampling.LANCZOS)
                # Keep the source lettering centred on its existing hit target.
                tile.paste((0,0,0,0),region)
                tile.alpha_composite(glyph,(round((l+r-glyph.width)/2)-a,
                                            round((t+f-glyph.height)/2)-b))
        result.alpha_composite(tile,(a,b))
        if not pressed:
            # Save the actual alpha that was composited in the reviewed footer.
            footer = Image.new("L",(W,px(1775)-px(1698)))
            footer.paste(tile.getchannel("A"),(a,b-px(1698)))
            footer.save(OUT/"checks"/f"{surface}-footer-ink.png")
    return result


def deck(image, x0, x1, y0, y1, title):
    box(image,(x0,y0,x1,y1),"#381e27",NICKEL,radius=10)
    box(image,(x0+2,y0+2,x1-2,y0+50),"#613542",radius=8)
    caption(image,(x0+23,y0+25),title,25,align="left")


def overlay(image, label, columns, spans=None):
    """A set of opened menu or dialog exemplars on the lower drawer area."""
    result = panel(image,16)
    spans = spans or [1]*len(columns)
    maxw = 2990
    x = 59
    for (heading, rows),span in zip(columns,spans):
        w = maxw*span/sum(spans)-20
        y = 1085
        deck(result,x,x+w,y,1707,heading)
        pitch = min(56, 541 / len(rows))
        for i,item in enumerate(rows):
            words,value = item if isinstance(item,tuple) else (item,"")
            yy = y+82+pitch*i
            if i % 2 == 0:
                box(result,(x+15,yy-pitch*.43,x+w-15,yy+pitch*.43),"#2b1720",radius=4)
            caption(result,(x+30,yy),words,24,bold=False,width=w*.62,align="left")
            if value:
                caption(result,(x+w*.81,yy),value,20,AMBER,width=w*.35)
        x += w+20
    caption(result,(61,1737),label,17,"#d4b8b0",align="left")
    return result


def titles_for_lfo():
    labels = {}
    for i in range(1,5):
        for name in ("mode","mono","timed","on","polarity"):
            labels[f"lfo{i}_{name}"] = {"timed":"SYNC","polarity":"UNI","mode":""}.get(name,name.upper())
        labels[f"lfo{i}.modulates"] = f"MODULATES  {i if i < 3 else 0}"
    return labels


if "--native-print-only" in sys.argv:
    fixed = upper_ink(False)
    wheel_print(fixed)
    fixed.save(OUT/"pack/upper-print.png")
    upper_ink(False,include_dials=False).save(OUT/"pack/fixture-print.png")
    sys.exit(0)

image = compose_hero()
save(image,"keys")
standalone_proof = image.copy()
entry = BY_ID["standalone.typing"]
standalone_proof = selected_rail(standalone_proof,entry,"TYPING")
save(standalone_proof,"standalone")
# The hosted body, cap and glass come from its own same-rig scene render.
hosted = Image.open(OUT/"cycles-plugin.png").convert("RGBA")
hosted_print = upper_ink(False)
# Component groups that are identical between host variants keep the measured print.
shared = Image.open(OUT/"static-print.png").convert("RGBA")
for rect in ((0,1060,3108,1775),(860,150,1440,722)):
    a,b,c,d = pixel_box(rect)
    hosted_print.paste(shared.crop((a,b,c,d)),(a,b))
hosted.alpha_composite(hosted_print)
hosted_live = Image.open(OUT/"dynamic-ink.png").convert("RGBA")
tempo_hit = BY_ID["standalone.tempo"]["hit"]
ImageDraw.Draw(hosted_live).rectangle(pixel_box(tempo_hit), fill=(0,0,0,0))
ImageDraw.Draw(hosted_live).rectangle(pixel_box((249,947,1963,1014)), fill=(0,0,0,0))
hosted.alpha_composite(hosted_live)
fixtures = json.loads((OUT/"source-layout/lower.json").read_text())["controls"]
for fixture in fixtures:
    if fixture["kind"] == "rail_key":
        x,y,w = fixture["x"],RAIL_Y+fixture["y"],fixture["w"]
        words = {"keyboard":"KEYS","mpe":"EXP","star":"FAV","prev":"<","next":">",
                 "settings":"SET"}.get(fixture["param"],fixture["param"].upper())
        caption(hosted,(x,y),words,22,INK,width=w-13,audit="plug-in rail")
    elif fixture.get("param") == "preset_name":
        x,y,w,h = (fixture[key] for key in ("x","y","w","h"))
        y += RAIL_Y
        rect = (x-w/2,y-h/2,x+w/2,y+h/2)
        ink_asset(hosted,"display-preset.png",rect,"host preset",height=34)
host_keys = next(item for item in fixtures if item.get("param")=="keyboard")
hx,hy = host_keys["x"],RAIL_Y+host_keys["y"]
host_hit = [hx-host_keys["w"]/2-4,hy-37,hx+host_keys["w"]/2+4,hy+37]
save(selected_rail(hosted,{"pos":[hx,hy],"hit":host_hit},"KEYS"),"plugin")
def compact_frame(image):
    compact = image.crop((0,0,W,px(BAY_Y)))
    for n in range(3):
        x = 3057 + 7*n
        line(compact, ((x,BAY_Y-9),(x+15,BAY_Y-24)),NICKEL,2)
    return compact


save(compact_frame(hosted),"compact")

for part,rect in (("mixer",(1115,542,1440,730)),("transport",(1195,22,1805,108))):
    region = pixel_box(rect)
    pose = paste_render(image,f"cycles-{part}-pressed.png",rect)
    for layer in ("static-print.png","dynamic-ink.png"):
        art = Image.open(OUT/layer).convert("RGBA").crop(region)
        pose.alpha_composite(art,region[:2])
    save(pose,f"{part}-pressed")

global_values = {f"global.{k}":v for k,v in
    [("voices","8"),("entropy","36"),("width","65"),("inner","25"),
     ("detune","-3.2"),("drive","7.5"),("level","-12")]}
global_panel = hardware_page(image,"global",{
    "global.stereo_mode.double":"DOUBLE","global.stereo_mode.scatter":"SCATTER",
    "global.voice_mode.mono":"MONO","global.voice_mode.poly":"POLY","global.voice_mode.unison":"UNISON",
    "global.placement.center":"CENTER","global.placement.even":"EVEN","global.auto":"MEASURED",
    "global.auto_gain.on":"AUTO GAIN",
},global_values,original_print="lower-print.png")
save(global_panel,"global")
wheels = image.copy()
for i in range(1,11):
    status_lamp(wheels,f"velocity_lamp.{i}",.75)
save(wheels,"wheels")

lfo = hardware_page(image,"lfo",titles_for_lfo(),{},original_print="page-lfo-print.png")
save(lfo,"lfo")
lfo_pressed = hardware_page(image,"lfo",titles_for_lfo(),{},original_print="page-lfo-print.png",pressed=True)
save(lfo_pressed,"lfo-pressed")
macro_panel = native_page(image,"macro")
for entry in SURFACES["macro"]:
    if entry["kind"] == "display":
        bounds = dot_text(macro_panel,entry["pos"],f"MACRO {entry['id'][5]}",3.15,align="center")
        CAPTIONS["macro glass"].append((entry["id"],bounds))
save(macro_panel,"macro")

expr_names = {"exp.input":"MPE LOWER","exp.last":"CHANNEL 3","exp.modulates":"MODULATES   2"}
expr_values = {f"{k}.readout":v for k,v in
    [("pressure_filter","18"),("pressure_mod","25"),("timbre_filter","-12"),
     ("timbre_mod","-0.8"),("velocity_curve","50"),("velocity_floor","10")]}
exp_panel = hardware_page(image,"exp",expr_names,expr_values,original_print="page-expression-print.png")
save(exp_panel,"exp")

for name,proof,rect in (
    ("global-footer",global_panel,(390,1595,3085,1775)),
    ("lfo-footer-pressed",lfo_pressed,(390,1660,3070,1775)),
    ("expression-footer",exp_panel,(640,1595,2710,1775)),
    ("macro-bottom-jacks",macro_panel,(19,1512,352,1775)),
    ("mixer-overload-clearance",image,(1104,553,1444,754)),
    ("transport-and-stage-titles",image,(990,0,1990,153)),
):
    proof.crop(pixel_box(rect)).save(OUT/"crops"/f"{name}.png")

arp_names = {"arp_up_down":"UP/DOWN","arp_rate":"RATE","arp_octaves":"OCTAVES","arp_gate":"GATE","arp_swing":"SWING",
             "arp.up_down":"UP/DOWN"}
arp_values = {f"arp_{k}.readout":v for k,v in [("rate","1-8"),("octaves","2"),("gate","65"),("swing","50")]}
save(hardware_page(image,"arp",arp_names,arp_values),"arp")
fx_names = {f"fx.slot{i}.name":name for i,name in enumerate(("TAPE DELAY","PLATE REVERB","EMPTY","EMPTY"),1)}
for i in range(1,5):
    fx_names[f"fx.slot{i}.on"] = "ON" if i == 1 else "OFF"
    for pin in range(1,5):
        fx_names[f"fx.slot{i}.pin{pin}.value"] = (("MIX","TIME","FEEDBACK","COLOR")[pin-1] if i == 1 else "-")
        fx_names[f"fx.slot{i}.pin{pin}.menu"] = "+"
        fx_names[f"fx.slot{i}.pin{pin}"] = ""
def post_output_ink(decorated):
    caption(decorated,(2643,1178),"SYNTH OUT  →  FX 1–4  →  STANDALONE OUT",18,NICKEL,width=775)
    return decorated


save(post_output_ink(hardware_page(image,"fx",fx_names,{})),"fx")
save(post_output_ink(hardware_page(image,"fx_pins",fx_names,{})),"fx-pins")


def preset_page(image, mode):
    result = panel(image,15)
    glasses = [tuple(map(float,line.split())) for line in (OUT/"native-art/preset-windows.tsv").read_text().splitlines()]
    for l,t,w,h in glasses:
        glass(result,(l,BAY_Y+t,l+w,BAY_Y+t+h))
    for title,x in (("FIND",407),("PRESETS",1552),("PRESET",2600)):
        caption(result,(x,BAY_Y+31),title,26)
    buttons = [e for e in SURFACES["presets"] if e["kind"]=="button" and e["id"]!="presets.update"]
    for entry in buttons:
        paint_field(result,entry,entry["label"],22,selected=False)
    dot_text(result,(76,1113),"SEARCH",4.5)
    dot_text(result,(824,1099+6),"ALL     FACTORY     MINE     FAVOURITES")
    if mode == "midi":
        dot_text(result,(76,1175),"MIDI LEARN")
        for i,(word,cc) in enumerate((("CUTOFF","CC 74"),("MOD WHEEL","CC 1"),("PRESET NEXT","----"))):
            y=1092+62+i*36
            dot_text(result,(896,y),word)
            dot_text(result,(1524,y),cc)
        for i,word in enumerate(("LEARN","CANCEL","REMOVE")):
            dot_text(result,(1950,1154+i*36),word,4)
        dot_text(result,(2366,1311),"MOVE A CONTROLLER")
    else:
        for i,word in enumerate(("BASS","LEAD","KEYS","SOFT","BRIGHT")):
            dot_text(result,(78,1169+i*36),word)
        for i,(name,tag) in enumerate((("EVENING BROADCAST","BASS"),("TUNING LEAD","LEAD"),
                                       ("DIAL KEYS","KEYS"),("NIGHT SIGNAL","BASS"))):
            y=1092+62+i*36
            if i==0:
                box(result,(819,y-16,2284,y+16),SELECTED,radius=4)
            dot_text(result,(836,y),">" if i==0 else ("*" if i==1 else " "))
            dot_text(result,(924,y),name)
            dot_text(result,(1746,y),tag)
        dot_text(result,(2366,1311),"READY")
        dot_text(result,(2366,1690),"CHECK FOR UPDATES")
    return result


preset = preset_page(image,"list")
save(preset,"presets")
save(preset_page(image,"midi"),"midi-list")


overlays = {
    "preset-edit": ("PRESET SAVE AND EDIT STATES", [
        ("SAVE AS",[("Name","Evening Broadcast"),("Tags","BASS"),("Cancel",""),("Save",""),("Status","Name available")]),
        ("RENAME AND TAGS",[("Name","Tuning Lead"),("Tags","LEAD"),("Cancel",""),("Confirm","")]),
        ("DELETE PRESET",[("Preset","Tuning Lead"),("Factory presets","Can be restored"),("Cancel",""),("Delete","")]),
    ]),
    "preset-list": ("PRESET ROW AND UPDATE STATES", [
        ("PRESET LIST",[("Evening Broadcast","SELECTED"),("Tuning Lead","FAVORITE"),("Filter","BASS"),("Tags","BASS · LEAD")]),
        ("UPDATE",[("Check for updates","Ready"),("Checking","In progress"),("Result","Up to date")]),
    ]),
    "settings-study": ("SETTINGS MENU", [
        ("APPEARANCE",[("Look","Streamline Broadcast"),("Built-in looks","Classic / Realistic"),("Lettering","Standard / Large"),("Print","Standard / Quiet"),("Dials","Hardware / Semitones")]),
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
        ("STATUS",["Real-time audio unavailable","ULTRA mode notice","Settings saved","MIDI assigned","Update available"]),
        ("STANDALONE ERROR",["Audio output couldn't open","Close"]),
    ]),

}
for name,(label,columns) in overlays.items():
    save(overlay(image,label,columns),name)


def source_settings(image):
    result = image.copy()
    x,y = 1195,1023
    deck(result,x,3055,y,1690,"SETTINGS · CA-72")
    sections = [
        [("LOOK", ["REALISTIC","CLASSIC","STREAMLINE BROADCAST"]),
         ("LETTERING",["STANDARD","LARGE"]),("TICKS & TITLES",["STANDARD","QUIET"])],
        [("FREQUENCY DIALS",["SEMITONES","HARDWARE"]),("WINDOW",["SIZE…","WHAT’S NEW…","HOVER CABLES"]),
         ("MOD WHEEL SOURCE",["CHOOSE SOURCE…"])],
        [("MPE",["INPUT & TIMBRE…"]),("STANDALONE",["AUDIO & MIDI…"]),
         ("AGENTS",["ALLOW","OFF","COPY SETUP…"])],
    ]
    for i,groups in enumerate(sections):
        left=x+18+i*616
        row=y+86
        for title,items in groups:
            box(result,(left,row-21,left+580,row+21),CAP,radius=5)
            caption(result,(left+14,row),title,24,NICKEL,align="left")
            row+=53
            for label in items:
                selected = label in {"STREAMLINE BROADCAST","SEMITONES","OFF"}
                caption(result,(left+36,row),label,25,AMBER if selected else INK,align="left")
                row+=53
    return result


save(source_settings(image),"settings")

def popup(image, at, width, title, rows):
    x,y = at
    result = image.copy()
    deck(result,x,x+width,y,y+50+52*len(rows),title)
    for i,words in enumerate(rows):
        caption(result,(x+22,y+76+52*i),words,25,align="left",width=width-44)
    return result


x,y = xy("osc1_waveform")
save(popup(image,(x-145,y+110),389,"OSC 1 · WAVEFORM",
           ["STEPPED","CONTINUOUS","MIDI LEARN"]),"parameter-menu-open")
x,y = xy("lfo1_waveform")
save(popup(lfo,(x-110,y-345),382,"LFO 1 · WAVEFORM",
           ["STEPPED","CONTINUOUS","REVERSE"]),"lfo-menu-open")

modulation = lfo.copy()
jx,jy = xy("lfo1_level")
tx,ty = xy("cutoff")
points = []
for step in range(97):
    t=step/96
    a,b,c,d=(1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3
    points.append((a*jx+b*(jx+300)+c*(tx-40)+d*tx,
                   a*jy+b*(jy+270)+c*(ty+550)+d*ty))
line(modulation,points,"#211318",8)
line(modulation,points,"#d47e68",5)
for x,y in ((jx,jy),(tx,ty)):
    ImageDraw.Draw(modulation).ellipse(pixel_box((x-58,y-58,x+58,y+58)),outline="#f4a88a",width=px(3))
save(modulation,"modulation-routed")


def fx_browser(image):
    result = post_output_ink(hardware_page(image,"fx",fx_names,{}))
    # Source browser attaches to a slot, below the FX strip.
    centre,width = BY_ID["fx.slot1.name"]["pos"][0],1480
    l,r = max(380,centre-220),max(380,centre-220)+width
    t,b = BAY_Y+170,BAY_Y+710
    box(result,(l,t,r,b),RAIL,NICKEL,10)
    glass(result,(l+20,t+20,r-20,b-20))
    dot_text(result,(l+45,t+51),"EFFECTS")
    for offset,label in ((670,"NAME"),(848,"MAKER"),(1042,"TYPE"),(1224,"RECENT")):
        dot_text(result,(l+offset,t+51),label,3.75)
    dot_text(result,(l+45,t+91),"FIND: DELAY")
    for i,(name,maker,category) in enumerate((
        ("TAPE DELAY","EXAMPLE","DELAY"),("STEREO ECHO","EXAMPLE","DELAY"),
        ("MODULATED DELAY","EXAMPLE","DELAY"))):
        cy=t+130+i*40
        if i==0:
            box(result,(l+28,cy-17,r-28,cy+17),SELECTED,radius=4)
        for x,text in ((l+61,name),(l+661,maker),(l+1021,category)):
            dot_text(result,(x,cy),text)
    return result


save(fx_browser(image),"fx-browser-open")

def standalone_settings(image, variant):
    proof = Image.alpha_composite(image,Image.new("RGBA",image.size,(15,8,13,185)))
    box(proof,(360,155,2740,1635),RAIL,NICKEL,20)
    caption(proof,(416,232),"AUDIO & MIDI",50,align="left")
    entries = SURFACES["standalone_settings"]
    values = {
        "output_device":"System default",
        "output_channels":"1 / 2",
        "external_input":"None",
        "input_channels":"Input is disabled",
        "sample_rate":"48 kHz",
        "buffer_size":"256 frames",
        "midi_inputs":"Automatic",
        "midi_channel":"ALL",
        "tempo":"120 BPM",
    }
    names = {"buffer_size":"BUFFER REQUEST"}
    for entry in entries:
        identifier = entry["id"].split(".")[-1]
        kind = entry["kind"]
        x,y = entry["pos"]
        if identifier in {"menu_previous","menu_next"}:
            continue
        if kind == "field":
            l,t,r,b = entry["hit"]
            box(proof,(395,t,2705,b-12),WINDOW,radius=8)
            caption(proof,(425,y-6),names.get(identifier,entry["label"]),30,align="left")
            caption(proof,(920,y-6),values[identifier],33,ink_for_values,align="left")
            ImageDraw.Draw(proof).polygon([tuple(map(px,point)) for point in
                                          ((2628,y-13),(2652,y-13),(2640,y+3))],fill=AMBER)
        elif kind == "button":
            words = ("APPLY" if variant == "apply" else "DONE") if identifier == "apply_done" else entry["label"]
            box(proof,entry["hit"],CAP,AMBER if variant=="refresh-focus" and identifier=="refresh" else NICKEL,8)
            caption(proof,(x,y),words,34,audit=f"standalone footer · {variant}")
        elif identifier == "audio_backend":
            caption(proof,(415,y),"ALSA · Select a value to open its list",31,align="left")
        elif identifier == "status":
            caption(proof,(415,y),"RUNNING   48 kHz · 256 frames",32,AMBER,align="left")
        elif identifier == "error" and variant == "apply":
            caption(proof,(415,y),"The selected audio configuration requires Apply",30,align="left")
    if variant == "chooser":
        # Output Device has three choices in this exemplar. It has no paging footer.
        l,t,r = 895,480,2705
        box(proof,(l,t,r,t+264),RAIL,NICKEL,8)
        for i,words in enumerate(("System default","Stereo output","Headphones")):
            caption(proof,(l+85,t+32+i*64),words,32,AMBER if i==0 else INK,align="left")
        caption(proof,(l+30,t+234),"Enter selects  ·  Escape closes",27,NICKEL,align="left")
    if variant == "tempo-pages":
        # The live Tempo menu opens with ten rows, followed by two independent targets.
        choice = BY_ID["standalone_settings.menu_choice"]
        previous = BY_ID["standalone_settings.menu_previous"]
        next_page = BY_ID["standalone_settings.menu_next"]
        l,t,r,b = choice["hit"]
        box(proof,(l,t,r,next_page["hit"][3]),RAIL,NICKEL,8)
        pitch = b-t
        for i,tempo in enumerate(range(75,125,5)):
            center=t+(i+.5)*pitch
            if tempo==120:
                box(proof,(l+4,center-pitch/2,r-4,center+pitch/2),SELECTED,radius=3)
            caption(proof,(l+85,center),f"{tempo} BPM",32,AMBER if tempo==120 else INK,align="left")
        for page in (previous,next_page):
            box(proof,inset(page["hit"],4),CAP,NICKEL,4)
            caption(proof,page["pos"],page["label"],26,audit="tempo paging")
    return proof


ink_for_values = "#eadbcc"
for variant in ("done","apply","chooser","refresh-focus","tempo-pages"):
    name = "standalone-settings" if variant == "done" else f"standalone-settings-{variant}"
    save(standalone_settings(image,variant),name)

def ultra_notice(image, note):
    result = image.copy()
    x,y = xy("quality_indicator")
    bounds = pixel_box((x-45,y-40,x+45,y+40))
    raw = Image.open(OUT/"cycles-hero.png").convert("RGBA")
    result.alpha_composite(raw.crop(bounds),bounds[:2])
    ink_asset(result,"quality-ultra.png",(x-39,y-34,x+39,y+34),"first-use ULTRA",inset=1)
    toggle = Image.open(OUT/"toggle-ultra.png").convert("RGBA")
    result.alpha_composite(toggle,(px(2630),px(673)))
    caption(result,(2690,685),"QUALITY",26)
    left,top = note["origin"]
    width,height = note["extent"]
    size = note["text_size"]
    if note["lines"]:
        box(result,(left-width/2,top,left+width/2,top+height),RAIL,NICKEL,12)
    for i,words in enumerate(note["lines"]):
        color = AMBER if i in {0,len(note["lines"])-1} else INK
        caption(result,(left,top+size*(.90+1.5*i)),words,round(size),color,bold=False,
                width=width-size*.80)
    return result


ultra_evidence = json.loads((OUT/"source-layout/ultra-first-use.json").read_text())
ultra_id = "notices.ultra_first_use_dismiss"
assert ultra_evidence["expanded_hit"] == BY_ID[ultra_id]["hit"]
assert ultra_evidence["compact_hit"][-1] == BAY_Y
whole,split = ultra_evidence["notes"]
whole_notice = ultra_notice(image,whole)
save(whole_notice,"ultra-first-use")
split_notice = ultra_notice(image,split)
save(compact_frame(split_notice),"ultra-first-use-compact")
# Closing the note leaves the same ULTRA selection and coil. The publisher's
# preview supplies the two independent layers from the same scenario.
dismissed = ultra_notice(image,{**whole,"lines":[],"extent":[0,0]})
save(dismissed,"ultra-first-use-dismissed")

# Each of the canonical source surfaces appears as its own plate or in an identified composition.
coverage = {
    "upper":"keys; compact; mixer-pressed", "wheels":"wheels", "keys":"keys", "global":"global",
    "lfo":"lfo; lfo-pressed", "macro":"macro", "exp":"exp", "arp":"arp", "fx":"fx", "fx_pins":"fx-pins",
    "rail":"keys; plugin; compact", "window":"keys; compact", "standalone":"standalone; transport-pressed",
    "presets":"presets", "preset_list":"preset-list; presets", "preset_edit":"preset-edit",
    "midi_list":"midi-list", "settings":"settings; settings-study", "settings_submenu":"settings-submenu",
    "parameter_menu":"parameter-menu; parameter-menu-open", "lfo_menu":"lfo-menu; lfo-menu-open", "modulation_overlay":"modulation-overlay; modulation-routed",
    "notices":"notices; ultra-first-use; ultra-first-use-compact; ultra-first-use-dismissed", "standalone_settings":"standalone-settings; standalone-settings-apply; standalone-settings-chooser; standalone-settings-refresh-focus; standalone-settings-tempo-pages", "fx_browser":"fx-browser; fx-browser-open",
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

for part in ("switch", "button", "keys", "panic", "navigation"):
    a = Image.open(OUT/f"{part}-released.png")
    b = Image.open(OUT/f"{part}-pressed.png")
    assert a.size == b.size and ImageChops.difference(a,b).getbbox()
    size = (2*a.width+20,a.height+42)
    pair = Image.new("RGB",size,"#281820")
    pair.paste(a,(0,42))
    pair.paste(b,(a.width+20,42))
    caption(pair,((a.width/2)/SCALE,21/SCALE),"RELEASED",18)
    caption(pair,((a.width+20+a.width/2)/SCALE,21/SCALE),"PRESSED",18)
    pair.save(OUT/f"travel-{part}.png")
    if part in {"button","panic"}:
        ratio = 1380/3840
        pair.resize(tuple(round(v*ratio) for v in pair.size),Image.Resampling.LANCZOS).save(
            OUT/f"travel-{part}-default.png")

# Use the stock live QUALITY states at one consistent physical aperture scale.
quality = Image.new("RGBA",(725,246),PHENOLIC)
for i,(state,label) in enumerate([("lo","LO"),("hi","HI"),("ultra","ULTRA")]):
    x=(i+.5)*725/3/SCALE
    caption(quality,(x,26),label,24)
    ink_asset(quality,f"quality-{state}.png",(x-73,44,x+73,184),inset=1)
quality.convert("RGB").save(OUT/"quality-states.png")

def state_strip(file_pattern, labels, name):
    images = [Image.open(OUT/file_pattern.format(label)).convert("RGB") for label in labels]
    tile_w,tile_h = images[0].size
    sheet = Image.new("RGB",(len(images)*(tile_w+16)-16,tile_h+45),RAIL)
    for i,(art,label) in enumerate(zip(images,labels)):
        x=i*(tile_w+16)
        sheet.paste(art,(x,45))
        caption(sheet,((x+tile_w/2)/SCALE,22/SCALE),label.upper(),17)
    sheet.save(OUT/name)


conditional = Image.open(OUT/"conditional-oscillator.png").convert("RGBA")
conditional.alpha_composite(recolour_native(OUT/"native-art/conditional-dials.png")
                            .resize(conditional.size,Image.Resampling.LANCZOS))
# Translate full-panel coordinates into the same native crop; the artwork uses stock glyphs.
left,top = px(48),px(295)
for identifier,label in (("osc2_timed","TIMED"),("osc2_shape_mod","MOD")):
    x,y=xy(identifier)
    caption(conditional,(x-left/SCALE,y-top/SCALE),label,15)
conditional.convert("RGB").save(OUT/"conditional-controls.png")

bank = Image.open(OUT/"conditional-bank.png").convert("RGBA")
bank.alpha_composite(recolour_native(OUT/"native-art/conditional-bank-ink.png")
                     .resize(bank.size,Image.Resampling.LANCZOS))
for identifier in ("osc1_shape_mod","osc2_timed","osc2_shape_mod","osc3_timed","osc3_shape_mod"):
    x,y = xy(identifier)
    label = "TIMED" if identifier.endswith("_timed") else "MOD"
    caption(bank,(x-28,y-111),label,15)
bank.convert("RGB").save(OUT/"conditional-bank-labelled.png")
bank.resize(tuple(round(v*1380/3840) for v in bank.size),Image.Resampling.LANCZOS).convert("RGB").save(
    OUT/"conditional-bank-default.png")

state_strip("knob-{}.png",("0","1","2"),"rotary-states.png")
state_strip("toggle-{}.png",("ultra","hi","lo"),"toggle-states.png")
state_strip("selector-{}.png",("low","band","high","notch"),"selector-states.png")
lamp_label = ("OFF","22%","55%","100%")
lamp_sheet = Image.new("RGBA",(588,168),RAIL)
x,y=xy("power_lamp")
src = Image.open(OUT/"cycles-hero.png").convert("RGBA")
for i,(value,label) in enumerate(zip((0.0,.22,.55,1.0),lamp_label)):
    light = src.copy()
    status_lamp(light,"power_lamp",value)
    tile = light.crop(pixel_box((x-41,y-41,x+41,y+41)))
    left=23+i*142
    lamp_sheet.alpha_composite(tile,(left,46))
    caption(lamp_sheet,((left+tile.width/2)/SCALE,23/SCALE),label,19)
lamp_sheet.convert("RGB").save(OUT/"lamp-states.png")

with (OUT/"checks/caption-clearance.tsv").open("w") as report:
    print("group	first	second	separation_cap_heights",file=report)
    for group,records in CAPTIONS.items():
        distances = []
        for (name,a),(other,b) in combinations(sorted(set(records)),2):
            dx=max(0,a[0]-b[2],b[0]-a[2])
            dy=max(0,a[1]-b[3],b[1]-a[3])
            distances.append((hypot(dx,dy)/max(a[3]-a[1],b[3]-b[1]),name,other))
        if distances:
            gap,name,other=min(distances)
            print(f"{group}	{name}	{other}	{gap:.3f}",file=report)
            assert gap >= .5, (group,name,other,gap)

(OUT/"checks/caption-boxes.json").write_text(json.dumps({
    name: list(dict.fromkeys(records)) for name,records in CAPTIONS.items()
    if name in {"standalone upper","transport","mixer caps","left hand","lfo released","lfo pressed","macro glass"}
},indent=2) + "\n")

expected = (len(MANIFEST),len({p for c in MANIFEST for p in c["param"]}),sum(not c["param"] for c in MANIFEST))
assert expected[0] == len(BY_ID) and expected[1] == 155
print(f"{expected} actual inventory; {len(coverage)} source surfaces; {len(CENTERING)} centred live ink samples.")
print("Non-parameter types:", dict(sorted(Counter(c["kind"] for c in MANIFEST if not c["param"]).items())))
