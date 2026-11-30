#!/usr/bin/env python3
"""Compose the concept plates, live ink and same-scale review crops."""

from collections import Counter, defaultdict
from functools import lru_cache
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
    for a,b in zip(points,points[1:]):
        length = hypot(b[0]-a[0],b[1]-a[1])
        if length == 0:
            continue
        line(image,(a,b),colors[0],3.5)
        for step in range(0,round(length),7):
            start = step / length
            end = min(1,(step+4)/length)
            def at(t):
                return (a[0] + t*(b[0]-a[0]), a[1] + t*(b[1]-a[1]))
            line(image,(at(start),at(end)),colors[1],1.5)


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


def compose_hero():
    raw = Image.open(OUT / "cycles-hero.png").convert("RGBA")
    assert raw.size == (W,H)
    layer = Image.new("RGBA", (W,H))
    ink_asset(layer, "display-preset.png", (262, 955, 1844, 1005), "preset", height=34)
    ink_asset(layer, "display-tempo.png", BY_ID["standalone.tempo"]["hit"], "tempo", height=32)
    ink_asset(layer, "display-range.png", BY_ID["keyboard_range"]["hit"], "keyboard range",
              inset=3, height=22)
    x,y = xy("quality_indicator")
    ink_asset(layer, "quality-hi.png", (x-45,y-45,x+45,y+45), inset=1)
    status_lamp(layer, xy("power_lamp"), .97)
    for i in range(1,7):
        status_lamp(layer, xy(f"velocity_lamp.{i}"), .42)

    # The cloth lead crosses only the modulation lane, below the cast audio manifold.
    colors = ("#57473d", "#c9aa86")
    braided_lead(layer, [(334,820),(343,860),(552,860),(552,845)], colors)
    braided_lead(layer, [(343,860),(351,917),(2083,917),(2083,550),(2021,550)], colors)
    braided_lead(layer, [(2061,674),(2061,394),(2036,394)], colors)
    braided_lead(layer, [(2444,348),(2450,348),(2450,273)], colors)
    layer.save(OUT / "dynamic-ink.png")
    Image.alpha_composite(raw, layer).convert("RGB").save(OUT / "hero.png")
    return Image.open(OUT / "hero.png").convert("RGBA")


def paint_field(image, entry, words, size=21, *, selected=False):
    rect = inset(entry["hit"], 3)
    cx,cy = entry["pos"]
    if entry["kind"] in {"display","field"}:
        glass(image, rect)
        ink = AMBER
    else:
        box(image, rect, ("#8a6140" if selected else "#473626"), BRASS)
        ink = INK
    caption(image,(cx,cy),words,size,ink,width=rect[2]-rect[0]-10)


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


def save(image, name):
    image = image.convert("RGB")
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


def overlay(image, label, columns, spans=None):
    """A set of opened menu or dialog exemplars on the lower drawer area."""
    result = panel(image,"",x0=16)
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
                box(result,(x+15,yy-pitch*.43,x+w-15,yy+pitch*.43),"#2b241d",radius=4)
            caption(result,(x+30,yy),words,24,bold=False,width=w*.62,align="left")
            if value:
                caption(result,(x+w*.81,yy),value,20,AMBER,width=w*.35)
        x += w+20
    caption(result,(61,1737),label,17,"#c8ab87",align="left")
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
        ("iron-and-flanged-mixer",(790,152,1450,538)),
        ("walnut-and-brass",(60,8,925,134)),
        ("manometer-and-feedback",(1194,604,1421,891)),
        ("quality-and-power",(2508,688,3080,924)),
        ("preset-dot-field",(852,944,1262,1016)),
        ("filter-and-cloth",(1420,349,2101,917)),
    ]:
        image.crop(pixel_box(rect)).save(OUT / "crops" / f"{name}.png")


image = compose_hero()
save(image,"keys")
compact = image.crop((0,0,W,px(BAY_Y)))
for n in range(3):
    x = 3071 + 7*n
    line(compact, ((x, BAY_Y-4), (x+15, BAY_Y-19)), BRASS, 2)
save(compact,"compact")
save(image,"standalone")

# The hosted instrument has the wider native preset window and no standalone corner or FX key.
hosted = image.copy()
hosted.paste(hosted.crop(pixel_box((1550, 8, 2228, 120))), pixel_box((2325,8,3003,120))[:2])
box(hosted,(15,RAIL_Y,3093,BAY_Y),WOOD,RULE,radius=2)
fixtures = json.loads((OUT/"source-layout/lower.json").read_text())["controls"]
for fixture in fixtures:
    if fixture["kind"] == "rail_key":
        x,y,w = fixture["x"],RAIL_Y+fixture["y"],fixture["w"]
        words = {"keyboard":"KEYS","mpe":"EXP","star":"FAV","prev":"<","next":">",
                 "settings":"SET"}.get(fixture["param"],fixture["param"].upper())
        box(hosted,(x-w/2,y-26,x+w/2,y+26),BRASS,RULE)
        caption(hosted,(x,y),words,18,"#241b14")
    elif fixture.get("param") == "preset_name":
        x,y,w,h = (fixture[key] for key in ("x","y","w","h"))
        y += RAIL_Y
        rect = (x-w/2,y-h/2,x+w/2,y+h/2)
        glass(hosted,rect)
        ink_asset(hosted,"display-preset.png",rect,"host preset",height=34)
save(hosted,"plugin")
review_crops(image)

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
save(global_panel,"wheels")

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
save(hardware_page(image,"fx",fx_names,{},"FX • STANDALONE",bottom=1212),"fx")
save(hardware_page(image,"fx_pins",fx_names,{},"FX • PINNED CONTROLS",bottom=1411),"fx-pins")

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
        ("STATUS",["Real-time audio unavailable","ULTRA mode notice","Settings saved","MIDI assigned","Update available"]),
        ("STANDALONE ERROR",["Audio output couldn't open","Close"]),
    ]),
    "standalone-settings": ("STANDALONE AUDIO & MIDI SETTINGS", [
        ("AUDIO",[("Backend","Default"),("Output Device","System default"),("Output Channels","1 / 2"),("External Input","None"),("Input Channels","1 / 2"),("Sample Rate","48 kHz"),("Buffer","256")]),
        ("MIDI AND CLOCK",[("MIDI inputs","Automatic"),("Channel","All"),("Tempo Source","Internal"),("Tempo","120 BPM"),("Status","Ready"),("Cancel",""),("Apply / Done","")]),
    ]),
}
for name,(label,columns) in overlays.items():
    save(overlay(image,label,columns),name)

# Each of the canonical source surfaces appears as its own plate or in an identified composition.
coverage = {
    "upper":"keys; compact", "wheels":"wheels", "keys":"keys", "global":"global",
    "lfo":"lfo", "macro":"macro", "exp":"exp", "arp":"arp", "fx":"fx", "fx_pins":"fx-pins",
    "rail":"keys; plugin; compact", "window":"keys; compact", "standalone":"standalone",
    "presets":"presets", "preset_list":"preset-list; presets", "preset_edit":"preset-edit",
    "midi_list":"midi-list", "settings":"settings", "settings_submenu":"settings-submenu",
    "parameter_menu":"parameter-menu", "lfo_menu":"lfo-menu", "modulation_overlay":"modulation-overlay; keys",
    "notices":"notices", "standalone_settings":"standalone-settings", "fx_browser":"fx-browser",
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

for part in ("switch", "keys"):
    a = Image.open(OUT/f"{part}-released.png")
    b = Image.open(OUT/f"{part}-pressed.png")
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

expected = (len(MANIFEST),len({p for c in MANIFEST for p in c["param"]}),sum(not c["param"] for c in MANIFEST))
assert expected == (449,155,310)
print(f"{expected} actual inventory; {len(coverage)} source surfaces; {len(CENTERING)} centred live ink samples.")
print("Non-parameter types:", dict(sorted(Counter(c["kind"] for c in MANIFEST if not c["param"]).items())))
