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
    return {name: mapped_page(name, controls) for name, controls in groups.items()}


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
