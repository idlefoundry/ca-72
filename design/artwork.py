"""Common geometry and legends for the proof and Cycles concept."""
from dataclasses import dataclass
import json
import os
from math import cos, radians, sin
from pathlib import Path
import tomllib

from drawers import records

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
SPEC = json.loads((DESIGN / "spec.json").read_text())
WIDTH, HEIGHT = SPEC["panel"]
CONTROLS = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
LABEL_FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"
# Debian/Ubuntu fonts-dejavu path; hosts without it can point PNEUMATIC_TITLE_FONT at the same file.
TITLE_FONT = Path(os.environ.get("PNEUMATIC_TITLE_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"))
SURFACES = {c["surface"] for c in CONTROLS}
PRIMARY = {"upper", "standalone", "rail", "window"}
DRAWERS = {"presets","preset_list","preset_edit","settings","settings_submenu",
           "midi_list","modulation_overlay","parameter_menu","lfo_menu","fx_browser",
           "notices","standalone_menu","standalone_status"}
PAGE_TITLES = {"exp": "EXPRESSION", "arp": "ARPEGGIATOR", "keys": "KEYBOARD",
               "presets": "PRESET BROWSER", "fx": "STANDALONE EFFECTS",
               "macro": "MACRO CONTROLLERS", "wheels": "PERFORMANCE WHEELS"}

# Legend paths reproduce the six waveform shapes in ca72-panel/src/art.rs.
WAVEFORMS = (
    ((-11, 7), (0, -7), (11, 7)),
    ((-11, 7), (3, -7), (3, 0), (11, 7)),
    ((-10, 7), (10, -7), (10, 7)),
    ((-12, 7), (-12, -7), (0, -7), (0, 7), (12, 7)),
    ((-12, 7), (-12, -7), (-3, -7), (-3, 7), (12, 7)),
    ((-12, 7), (-12, -7), (-7, -7), (-7, 7), (12, 7)),
)
REVERSE_SAW = ((-10, 7), (-10, -7), (10, 7))


@dataclass(frozen=True)
class Legend:
    x: float
    y: float
    value: str
    size: float = 24
    title: bool = False


def polar(x, y, radius, angle):
    angle = radians(angle)
    return x + radius * sin(angle), y - radius * cos(angle)


def star_points(x,y,r):
    return [polar(x,y,r if i%2==0 else r*.46,36*i) for i in range(11)]


def hardware_size(control):
    l, t, r, b = control["hit"]
    return r - l, b - t


def knob_radius(kind):
    return {"knob": 49, "large_knob": 62, "selector": 47}[kind]


def shown_value(control):
    """Normalised witness values for the still, independent of plug-in defaults."""
    return {
        "osc1_range": .60, "osc2_range": .80, "osc3_range": .60,
        "osc1_waveform": .40, "osc2_waveform": .00, "osc3_waveform": .20,
        "tune": .50, "glide": .28, "mod_mix": .42, "osc2_frequency": .54,
        "osc3_frequency": .48, "osc1_volume": .76, "osc2_volume": .66,
        "osc3_volume": .31, "noise_volume": .14, "ext_volume": .39,
        "cutoff": .57, "emphasis": .34, "contour_amount": .59,
        "filter_attack": .19, "filter_decay": .43, "filter_sustain": .62,
        "loudness_attack": .10, "loudness_decay": .44, "loudness_sustain": .71,
        "volume": .73, "feedback": .24, "analog": .38, "spread": .62,
        "osc1_on": 1., "osc2_on": 1., "osc3_on": 0., "noise_on": 0., "ext_on": 1.,
        "power": 1., "main_output": 1., "a440": 0., "osc_mod": 0., "filter_mod": 1.,
        "keyboard_control_1": 1., "keyboard_control_2": 0.,
    }.get(control["id"], .48)


def dial_angle(control):
    value = shown_value(control)
    if control["kind"] == "selector":
        from math import atan2, degrees
        dx, dy = control["detents"][round(value * (len(control["detents"]) - 1))]
        return degrees(atan2(dx, -dy))
    return -132 + 264 * value


def moved(control, pos, size=None):
    x, y = pos
    sx, sy = control["pos"]
    l, t, r, b = control["hit"]
    hit = [x + l - sx, y + t - sy, x + r - sx, y + b - sy]
    if size:
        w, h = size
        hit = [x-w/2,y-h/2,x+w/2,y+h/2]
    result = {**control, "pos": [x, y], "hit": hit}
    if "polygon" in control:
        result["polygon"] = [[px+x-sx, py+y-sy] for px,py in control["polygon"]]
    return result


def rail_controls(y):
    x = 120
    additions = {"rail.macro":54, "rail.global":39, "rail.settings":80}
    for c in sorted((c for c in CONTROLS if c["surface"]=="rail"),key=lambda c:c["pos"][0]):
        w,h = hardware_size(c)
        w += additions.get(c["id"],0)
        yield moved(c,(x+w/2,y),(w,h))
        x += w+10


def keyboards(c):
    if c["kind"].endswith("_key"):
        sx,sy = c["pos"]
        l,t,r,b = c["hit"]
        def at(x,y):
            return 150+(x-414)*1.195, 350+(y-1122)*1.10
        return {**c,"pos":at(sx,sy),"hit":[*at(l,t),*at(r,b)],
                **({"polygon":[at(x,y) for x,y in c["polygon"]]} if "polygon" in c else {})}
    x,w,h = {
        "octave_down":(1185,240,85), "keyboard_range":(1719,730,92), "octave_up":(2253,240,85)
    }[c["id"]]
    return moved(c,(x,252),(w,h))


def page_controls(page):
    if page == "main":
        for c in CONTROLS:
            if c["surface"] in {"upper","window","standalone"}:
                yield moved(c,SPEC["positions"][c["id"]],(191,128) if c["id"]=="quality" else None)
        yield from rail_controls(SPEC["rail"])
        return
    entries = [c for c in CONTROLS if c["surface"]==page]
    if page in DRAWERS:
        by_id = {c["id"]:c for c in entries}
        for token,label,kind,pos,size in records(page):
            id_ = token if token in by_id else f"{page}.{token}"
            yield moved({**by_id.pop(id_),"kind":kind,"label":label,"caption":label},pos,size)
        assert not by_id, (page,list(by_id))
        return

    wheel_layout = {
        "pitch_wheel":(615,616,290,520), "mod_wheel":(1060,616,290,520),
        "note_priority":(1710,431,178,116), "retrigger":(1710,692,192,80),
        "glide_on":(2160,432,192,80), "decay_on":(2760,432,192,80),
        "glide_jack":(2160,722,92,92), "decay_jack":(2760,722,92,92),
        "velocity_jack":(1690,974,86,86),
    }
    for c in entries:
        id_ = c["id"]
        x,y = c["pos"]
        if page == "keys":
            yield keyboards(c)
        elif page == "wheels":
            if id_.startswith("velocity_lamp."):
                i = int(id_.rsplit(".",1)[1])
                yield moved(c,(1960+(i-1)*114,974),(70,33))
            else:
                x,y,w,h = wheel_layout[id_]
                yield moved(c,(x,y),(w,h))
        elif page == "macro":
            i = int(id_[5])-1
            x,y = 730+(i%3)*980,400+(i//3)*480
            if id_.endswith(".jack"):
                yield moved(c,(x+194,y),(77,77))
            elif id_.endswith(".name"):
                names = ("Brightness","Sweep","Body","Drift","Space","Motion")
                yield moved({**c,"caption":names[i]},(x,y-171),(440,70))
            else:
                yield moved({**c,"kind":"large_knob","radius":101},(x,y),(220,220))
        elif page == "arp":
            groups = ("arp.on","arp.hold","arp.up","arp.up_down","arp.down","arp.order","arp.random")
            if id_ in groups:
                i = groups.index(id_)
                yield moved(c,(366+i*451,347),(330,94))
            else:
                stem = id_.split(".")[0]
                col = ("arp_rate","arp_gate","arp_swing","arp_octaves").index(stem)
                x = 550+col*779
                if id_.endswith(".readout"):
                    yield moved(c,(x,934),(352,115))
                else:
                    yield moved({**c,"kind":"large_knob","radius":106},(x,656),(232,232))
        elif page == "fx":
            if id_ == "fx.lock":
                yield moved(c,(1719,1040),(440,92))
            else:
                i = int(id_[7])-1
                x = 555+i*775
                y = 476 if id_.endswith(".name") else 756
                size = (570,151) if id_.endswith(".name") else (320,108)
                names = ("Room Echo","Spring Tank","Tape Colour","Empty")
                yield moved({**c,"caption":names[i] if id_.endswith(".name") else
                             ("Bypassed" if i==3 else "Enabled")},(x,y),size)
        elif page == "standalone_settings":
            fields = sorted((c for c in entries if c["kind"]=="field"),key=lambda c:c["pos"][1])
            pos = (WIDTH/2,208+fields.index(c)*96) if c["kind"]=="field" else (x+165,1090)
            yield moved(c,pos)
        else:
            if page == "lfo" and id_.endswith("_mono"):
                y += 15
            yield moved(c,(x+165,y-842))


def control_legend(c):
    id_, kind, (x,y) = c["id"],c["kind"],c["pos"]
    default = c["label"].upper()
    if c["surface"] == "wheels":
        labels = {"pitch_wheel":("PITCH",294), "mod_wheel":("MODULATION",294),
                  "note_priority":("NOTE PRIORITY",98),"retrigger":("RETRIGGER",75),
                  "glide_on":("GLIDE",75),"decay_on":("DECAY",75),
                  "glide_jack":("GLIDE PEDAL",78),"decay_jack":("DECAY PEDAL",78),
                  "velocity_jack":("VELOCITY IN",79)}
        if id_ in labels:
            label,dy=labels[id_]
            return Legend(x,y+dy,label,33)
        return None
    if c.get("radius"):
        return Legend(x,y+c["radius"]+44,default.replace("ARP ",""),34)
    if c["surface"] in DRAWERS and id_!="modulation_overlay.depth":
        return None
    if kind in {"button","tab","display","field","row","action","plate","white_key","black_key","grip","tooltip","quality"}:
        return None
    label = "VOICES" if id_ == "voices" else SPEC["legends"].get(id_, default)
    if c["surface"] == "rail" or not label or id_.startswith("velocity_lamp."):
        return None
    if id_ == "mod_mix":
        return Legend(x-106,y,label,27)
    if id_ == "osc3_control":
        return Legend(x-116,y,label,26)
    if id_ == "overload":
        return Legend(x-106,y+23,"OVERLOAD",25)
    if id_ == "noise_type":
        return Legend(x,y+75,label,23)
    if id_ in {"filter_mod","keyboard_control_1","keyboard_control_2"}:
        return Legend(x,y+48,label,23)
    dy = {"selector": 68,"knob": 80,"large_knob": 85,"switch":53,
          "vertical_switch":79,"jack":49,"gauge":62,"lamp":48,"wheel":146,"toggle":84}[kind]
    if c["surface"] == "lfo":
        label, dy = id_.split("_",1)[-1].upper(), min(dy, 56)
    return Legend(x,y+dy,label,25)


def legends(page, controls):
    if page == "main":
        yield Legend(1660, 101, "PNEUMATIC WORKS", 68, True)
        for title, x, _ in SPEC["stages"]:
            yield Legend(x, SPEC["stage_y"], title, 38, True)
        for x, y, value in SPEC["captions"]:
            yield Legend(x, y, value, 26)
        yield Legend(1650, 730, "W", 20)
        yield Legend(1650, 796, "P", 20)
    else:
        yield Legend(WIDTH/2, 110, PAGE_TITLES.get(page, page.replace("_"," ").upper()), 66, True)
    if page == "wheels":
        yield Legend(2450,889,"VELOCITY METER",35)
    if page == "arp":
        yield Legend(593,228,"PLAYBACK",32)
        yield Legend(2315,228,"DIRECTION",32)
    for c in controls:
        if page == "lfo" and c["id"].endswith(".scope"):
            yield Legend(c["pos"][0],186,c["id"][:3].upper()+" "+c["id"][3],31)
        if mark := control_legend(c):
            yield mark


def cap_label(control):
    ident = control["id"]
    if "caption" in control:
        return control["caption"]
    replacement = {
        "global.auto_gain.on":"AUTO GAIN", "rail.prev":"<", "rail.next":">", "rail.star":"FAV", "rail.name":"Init CA-72",
        "standalone.tempo":"120 BPM", "octave_up":"+ OCT", "octave_down":"− OCT",
        "keyboard_range":"F2 – C6", "fx.lock":"LOCK", "standalone_settings.apply_done":"APPLY / DONE",
        "notices.ultra_notice_dismiss":"ULTRA · HIGH FIDELITY",
        "modulation_overlay.tooltip":"Cutoff frequency  ·  0.6"
    }
    if control["surface"] == "lfo" and ident.split("_")[-1] in {"mono","on","timed","polarity"}:
        return {"mono":"MONO","on":"ON","timed":"SYNC","polarity":"BIPOLAR"}[ident.split("_")[-1]]
    if ident.endswith("_shape_mod"):
        return "MOD"
    if ident.endswith("_timed"):
        return "TIMED"
    if ident.startswith("standalone_settings."):
        return replacement.get(ident, control["label"].upper())
    return replacement.get(ident, control["label"].upper())


SEGMENT_VALUES = {
    "global.voices": "6", "global.auto": "-2.4", "global.drive": "12",
    "global.detune": "8", "global.entropy": "12", "global.level": "8.4",
    "global.width": "85", "global.inner": "24", "arp_rate.readout": "16",
    "arp_gate.readout": "50", "arp_swing.readout": "12", "arp_octaves.readout": "2",
    "pressure_filter.readout": "3.2", "pressure_mod.readout": "15",
    "timbre_filter.readout": "-1.8", "timbre_mod.readout": "42",
    "velocity_floor.readout": "8", "velocity_curve.readout": "60",
}


def display_ink(control):
    """Return the stock display font and witness text placed inside the modeled bezel."""
    if control["kind"] != "display":
        return None
    id_, surface = control["id"], control["surface"]
    if id_ in SEGMENT_VALUES:
        return ("mpe" if surface == "exp" else "seven", SEGMENT_VALUES[id_])
    if id_ != "global.voice_field" and not id_.endswith(".scope"):
        return "matrix", cap_label(control)
    return None


def display_glass_size(control):
    w, h = hardware_size(control)
    if control["surface"] == "arp":
        # Center the stock three-cell window within the wider ARP bezel.
        w = min(w, 156)
    return w - 6, h - 6


def dial_marks(control):
    """Yield engraved tick segments, then either six names or six waveform paths."""
    kind = control["kind"]
    x, y = control["pos"]
    if control["id"] == "quality":
        for angle in (-60,0,60):
            yield polar(x,y,65,angle), polar(x,y,78,angle)
        return
    if kind == "selector":
        from math import atan2, degrees
        for dx,dy in control["detents"]:
            angle = degrees(atan2(dx,-dy))
            dist = (dx*dx+dy*dy)**.5
            yield polar(x,y,55,angle), polar(x,y,min(65,dist-13),angle)
        return
    r = control.get("radius",knob_radius(kind))
    for i in range(11):
        angle = -132 + i * 26.4
        yield polar(x, y, r + 9, angle), polar(x, y, r + (19 if i % 5 == 0 else 14), angle)


def selector_legends(control):
    x, y = control["pos"]
    range_selector = control["id"].endswith("_range")
    for i, (dx, dy) in enumerate(control["detents"]):
        px, py = x + dx, y + dy
        if control["id"] in {"filter_mode","filter_poles"}:
            labels = ("LO","BP","HP","N") if control["id"] == "filter_mode" else ("1","2","3","4")
            yield Legend(px,py,labels[i],17)
        elif range_selector:
            yield Legend(px, py, ("LO", "32′", "16′", "8′", "4′", "2′")[i], 20)
        elif control["id"].endswith("_waveform") and len(control["detents"]) == 6:
            wave = REVERSE_SAW if i == 1 and control["id"] == "osc3_waveform" else WAVEFORMS[i]
            yield [(px + 1.15 * u, py + 1.15 * v) for u, v in wave]


if __name__ == "__main__":
    for page in ("main", *sorted(SURFACES - PRIMARY)):
        for control in page_controls(page):
            if not (ink := display_ink(control)):
                continue
            kind, value = ink
            w, h = display_glass_size(control)
            scale = 1.0
            if kind == "matrix":
                # Fit the text to the width. The stock overlay fits the grid to the height.
                nominal = 1.8 if page in {"keys", "fx", "macro"} else 1.0
                scale = min(nominal, w / (30 * len(value) + 16))
            print(control["id"], kind, round(w * 4), round(h * 4), scale * 4, value, sep="\t")
