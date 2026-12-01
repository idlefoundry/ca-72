"""Secondary editor surfaces. Fixed hardware uses its source arrangement; menus use row templates."""
import math

from placement import INVENTORY, LOWER_TOP, W, fixture, upper_set

TITLES = {
    "global": "GLOBAL  /  VOICES, STEREO & OUT",
    "keys": "KEYS  /  NOTE RANGE",
    "lfo": "LFO  /  FOUR MODULATION LANES",
    "exp": "EXP  /  EXPRESSION RESPONSE",
    "arp": "ARP  /  ARPEGGIATOR",
    "presets": "PRESETS  /  PATCH LIBRARY",
    "preset_list": "PRESET RESULTS",
    "macro": "MACRO  /  ASSIGNABLE CONTROLS",
    "standalone_settings": "AUDIO & MIDI  /  DEVICE SETTINGS",
    "fx": "FX  /  STANDALONE CHAIN",
}
FIXED = {"global", "keys", "lfo", "exp", "arp", "macro", "fx", "presets", "standalone"}
RENDER = ("global","keys","lfo","macro","exp","arp","presets","settings","standalone_settings","fx")
SAMPLE = {
    "rail.name": "INIT PATCH", "exp.input": "PRESSURE", "exp.last": "CH 01",
    "arp_gate.readout": "68%", "arp_octaves.readout": "2", "arp_rate.readout": "1/8",
    "arp_swing.readout": "56%", "pressure_filter.readout": "0.42", "pressure_mod.readout": "0.00",
    "timbre_filter.readout": "0.30", "timbre_mod.readout": "0.15",
    "velocity_curve.readout": "1.0", "velocity_floor.readout": "0.08",
    "fx.slot1.name": "TAPE DELAY", "fx.slot2.name": "EMPTY", "fx.slot3.name": "EMPTY",
    "fx.slot4.name": "EMPTY", "keyboard_range": "F2 – C6", "global.voices": "4",
    "global.width": "40", "global.drive": "0.0", "global.level": "0.0",
    "global.inner": "28", "global.detune": "12", "global.entropy": "33",
    "global.auto": "ON", "global.voice_field": "4 VOICES  •  EVEN",
    "presets.search": "SEARCH PATCHES", "preset_list.preset_name": "Init Patch",
    "preset_list.preset_tags": "Factory", "standalone.tempo": "120",
    "modulation_overlay.tooltip": "CUTOFF FREQUENCY  −0.50",
    "notices.realtime": "4 IN REAL TIME  •  EXPECT DROPOUTS",
    "standalone_settings.sample_rate": "48,000 Hz",
    "standalone_settings.buffer_request": "256 frames",
    "standalone_settings.midi_channel": "ALL",
    "standalone_settings.tempo": "120 BPM",
}


def page_name(name):
    return TITLES.get(name, name.replace("_"," ").upper())


def label_for(c):
    id, label = c["id"], c["label"]
    if id.startswith("key."):
        return ""
    if id.startswith("lfo") and c["surface"]=="lfo":
        if "." in id:
            return id.split(".")[-1].upper()
        short = id.split("_",1)[-1]
        return {"waveform":"WAVE", "timed":"TIME / SYNC", "level":"LEVEL / OUT"}.get(short, short.upper())
    for raw, draw in [("WAVEFORM","WAVE"), ("FREQUENCY","FREQ")]:
        label = label.replace(raw,draw)
    return "" if id.endswith(".readout") else label.upper()


def page_controls():
    groups = {}
    main = upper_set()
    for c in INVENTORY:
        if c["id"] in main:
            continue
        groups.setdefault(c["surface"], []).append(c)
    return {name: (in_bay(name, mapped_page(name, controls)) if name in RENDER
                   else mapped_page(name, controls)) for name, controls in groups.items()}


def mapped_page(name, controls):
    # A menu is a scrollable row template. Gate and label stay on the same row.
    is_fixed = name in FIXED
    is_dialog = name=="standalone_settings"
    columns = 4 if len(controls) > 26 else 3 if len(controls)>12 else 2
    result = []
    for i,c in enumerate(controls):
        l,t,r,b = c["hit"]
        x,y = c["pos"]
        label = label_for(c)
        if is_fixed:
            scale = .465 if name != "macro" else .57
            tx = 24 if name != "macro" else 525
            pos = tx+x*scale, 190+(y-LOWER_TOP)*scale
            if name in ("standalone","fx"):
                pos = tx+x*scale, 210+(y-min(k["pos"][1] for k in controls))*scale
            hit = max(5,(r-l)*scale), max(5,(b-t)*scale)
        elif is_dialog:
            pos = (x-155)*.48, 153+(y-140)*.36
            hit = min(980,(r-l)*.48), (b-t)*.36
            if c["kind"]=="field":
                pos = (770, pos[1])
                hit = (665, 24)
            key = c["id"].split(".")[-1]
            if key in ("audio_backend","status","error"):
                pos=(765, {"audio_backend":167,"status":587,"error":617}[key])
                hit=(350,23)
            if key.startswith("menu_"):
                pos=(1275,{"menu_choice":350,"menu_previous":391,"menu_next":425}[key])
                hit=(235,25)
        else:
            col,row = i%columns, i//columns
            pitch = (W-115)/columns
            pos = 58+pitch*(col+.5), 191+row*43
            hit = pitch-22, 28
        if name=="lfo" and c["id"].endswith("_mono"):
            pos=(pos[0]-14,pos[1]+4)
            hit=(hit[0]*.8,hit[1]*.76)
        if name=="macro" and c["kind"]=="jack":
            pos=(pos[0]+26,pos[1]+4)
        f = fixture(c,pos,hit,label)
        f["page"] = True
        f["label"] = label
        f["sample"] = SAMPLE.get(c["id"], .45)
        if c["kind"] in ("display","field","row"):
            f["sample"] = SAMPLE.get(c["id"], display_sample(c))
        if c["kind"] in ("knob","selector"):
            f["radius"] = min(20,max(12,hit[0]*.33))
        if c["kind"]=="selector":
            f["states"] = [s.split(": ",1)[-1] for s in c["states"] if ": " in s][:8]
            if len(f["states"]) < 2:
                f["states"] = ["A","B"]
        if c["kind"]=="button" and c["id"]=="octave_down":
            f["label"]="−"
        if c["kind"]=="button" and c["id"]=="octave_up":
            f["label"]="+"
        if c["kind"] in ("white_key","black_key"):
            f["pos"] = [24+(l+r)*.465/2,190+((t+b)/2-LOWER_TOP)*.465]
            f["sample"] = 0
            if c.get("polygon"):
                f["polygon"] = [(24+x*.465,190+(y-LOWER_TOP)*.465) for x,y in c["polygon"]]
        result.append(f)
    return sorted(result, key=lambda c: {"white_key":0,"black_key":1}.get(c["kind"],2))


def display_sample(c):
    id = c["id"]
    if id.endswith(".scope") or id=="exp.response":
        return ""
    if id.endswith(".modulates"):
        return "MODULATES   0"
    if id.startswith("global."):
        return "0.0"
    if c["kind"]=="field" and c["surface"]=="standalone_settings":
        return "SYSTEM DEFAULT"
    return label_for(c)


def trace_points(x,y,w,h,graph=False):
    return [(x-w*.43+i*w*.86/64,
             y+h*(.27-(i/64)**.72*.55) if graph else y+h*.25*math.sin(i*math.tau/64))
            for i in range(65)]

# Lower bay coordinates start under the rail. Source hit boxes are scaled by the
# same factor as the upper face, then expanded where the bay gives room.
BAY = 420
STOCK_SCALE = W / 3108
ARP_MODES = ("up", "down", "up_down", "random", "order")
ARP_AMOUNTS = ("rate", "swing", "gate", "octaves")

def bay_pose(name, c, i):
    id = c["id"]
    x, y = c["pos"]
    w, h = c["hit"]
    if name == "keys":
        return ((x-217)*1.081+53, y-102), (w*1.081, h)
    if name == "arp":
        if id in ("arp.on", "arp.hold"):
            return (131 if id.endswith(".on") else 288, 110), (132, 40)
        if id.startswith("arp."):
            return (100 + 104*ARP_MODES.index(id[4:]), 240), (94, 43)
        n = ARP_AMOUNTS.index(id.split(".")[0][4:])
        col, row = n%2,n//2
        return (700 + 384*col + (136 if id.endswith(".readout") else 0), 128+164*row), (96,48) if id.endswith(".readout") else (72,72)
    if name == "macro":
        n = int(id[5])-1
        return (149+240*n, 110 if id.endswith(".name") else 316 if id.endswith(".jack") else 209), (144,40) if id.endswith(".name") else (w,h)
    if name == "fx":
        if id=="fx.lock":
            return (1380,44), (100,35)
        n = int(id[7])-1
        return (207+362*n, 251 if id.endswith(".on") else 148), (122,45) if id.endswith(".on") else (258,49)
    if name == "global":
        return ((x-220)*1.17+80, (y-236)*1.22+108-(14 if y>430 else 0)), (w,h)
    if name == "exp":
        return ((x-205)*1.15+96, (y-256)*1.24+120), (w,h)
    if name == "lfo":
        lane = int(id[3])-1
        x0 = 196+315.04*lane
        y = 98 + (y-234)*1.02
        if id.endswith(".scope"):
            y += 17
        if id.endswith("_timed"):
            y += 3
        if id.endswith("_mono"):
            return (39+355*lane+279, 156), (w,h)
        return (39+355*lane+(x-x0)*1.09, y), (w,h)
    if name == "presets":
        if id[8:] in ("all","factory","mine","favourites"):
            n=("all","factory","mine","favourites").index(id[8:])
            return (438+n*151,73), (max(122,w),34)
        if id=="presets.search":
            return (x,73), (w,34)
        if id=="presets.init":
            return (x,73), (w,34)
        if id=="presets.update":
            return (1283,350), (110,34)
        return (x,(y-198)*1.21+147), (w,max(h,30))
    if name == "settings":
        return (x,93+((i//3)*47)), (w,36)
    if name == "standalone_settings":
        rows = ("output_device","output_channels","external_input","input_channels",
                "sample_rate","buffer_request","midi_inputs","midi_channel","tempo")
        key = id.split(".")[-1]
        if key in rows:
            n=rows.index(key)
            return (559, 69+34*n), (min(w,635), 28)
        positions = {"audio_backend":(1190,72), "status":(1190,123), "error":(1190,174),
                     "menu_choice":(1190,224), "menu_previous":(1093,274), "menu_next":(1290,274),
                     "refresh":(1030,345), "cancel":(1200,345), "apply_done":(1370,345)}
        widths={"menu_choice":455,"audio_backend":455,"status":455,"error":455}
        return positions[key], (widths.get(key,151), 35)
    return (x,y), (w,h)


def in_bay(name, controls):
    result = []
    for i,c in enumerate(controls):
        f = dict(c)
        pos,hit = bay_pose(name,c,i)
        l,t,r,b = next_hit[c["id"]]
        # The tall, notched front keys preserve the original footprint as a polygon.
        f["pos"] = list(pos)
        f["hit"] = [max(hit[0],(r-l)*STOCK_SCALE), max(hit[1],(b-t)*STOCK_SCALE)]
        if name=="standalone_settings" and f["kind"]=="readout":
            # Dialog rows are mutually exclusive with the device picker. The study reflows
            # these destinations alongside the settings rather than layering the open chooser.
            f["hit"] = list(hit)
        if name=="keys" and c["id"].startswith("key."):
            # Keep the entire source travel rectangle, including the black-key overlap.
            def key_y(y):
                return 108+(y-119.62)*STOCK_SCALE/.465
            f["pos"][1] = key_y(pos[1])
            if "polygon" in c:
                f["polygon"] = [((x-217)*1.081+53,key_y(y-102)) for x,y in c["polygon"]]
        if f["id"]=="global.auto_gain.on":
            f["label"]="AUTO GAIN"
        if f["kind"] in ("knob","selector"):
            f["radius"] = min(26,max(20,f["hit"][0]*.34))
        result.append(f)
    return result


next_hit = {c["id"]: c["hit"] for c in INVENTORY}


def page_ink(pen, name, controls):
    """Same print pass in the vector proofs and on the enamel."""
    from layout import ACCENTS, arrow
    cool = ACCENTS[2]

    def heading(x,y,text):
        pen.text(x,y,text,14,title=True,color=cool)

    def border(x0,y0,x1,y1):
        pen.line([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)],1.05,cool)

    heading(750,26,page_name(name))
    pen.line([(35,45),(1465,45)],1.5,cool)
    if name=="global":
        for a,b,title in [(47,420,"VOICE BANK"),(434,1133,"STEREO FIELD"),(1147,1452,"OUTPUT")]:
            heading((a+b)/2,65,title)
            border(a,80,b,400)
    if name=="lfo":
        for i in range(4):
            a=38+i*355
            heading(a+175,56,f"LFO {i+1}")
            border(a,65,a+350,397)
            cs={c["id"].split("_")[-1]: c for c in controls if c["id"].startswith(f"lfo{i+1}")}
            x,y=cs["level"]["pos"]
            arrow(pen,[(x,y+25),(x,y+43),(a+338,y+43),(a+338,y+13)],width=1.2,color=cool)
    if name=="macro":
        for i in range(6):
            x=149+i*240
            border(x-107,60,x+107,364)
            heading(x,78,f"MACRO {i+1}")
            heading(x,373,"MODULATION OUT")
            arrow(pen,[(x,249),(x,288)],width=1.2,color=cool)
    if name=="arp":
        border(44,64,580,379)
        heading(312,77,"GATE CONTROL")
        heading(312,191,"PLAY ORDER")
        arrow(pen,[(94,310),(520,310)],width=1.4,color=cool)
        heading(307,337,"HELD NOTES  /  PATTERN")
        border(607,64,1448,379)
        heading(1028,78,"CLOCK & ARTICULATION")
        pen.line([(620,200),(1433,200)],1.25,cool)
        pen.line([(1026,96),(1026,364)],1.25,cool)
    if name=="fx":
        for i in range(4):
            x=207+i*362
            border(x-161,78,x+161,356)
            heading(x,103,f"SLOT {i+1}")
            heading(x,303,"POST-SYNTH")
        for i in range(3):
            x=365+i*362
            arrow(pen,[(x,215),(x+40,215)],width=1.55,color=cool)
    if name=="exp":
        border(48,64,827,380)
        border(842,64,1452,380)
        heading(438,79,"PRESSURE & RESPONSE")
        heading(1147,79,"TIMBRE & VELOCITY")
        pen.line([(862,205),(1437,205)],1.1,cool)
        arrow(pen,[(519,392),(813,392),(813,369)],width=1.2,color=cool)
    if name=="presets":
        border(47,101,1098,392)
        border(1107,101,1456,392)
        heading(570,121,"PATCH RESULTS")
        heading(1280,121,"LIBRARY ACTIONS")
    if name=="keys":
        heading(1175,92,"44 KEYS")
        pen.line([(54,122),(1407,122)],1.35,cool)
    if name=="settings":
        for x in (59,520,981):
            border(x,63,x+450,397)
    if name=="standalone_settings":
        border(42,49,900,385)
        border(923,49,1450,385)
