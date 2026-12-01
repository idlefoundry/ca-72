"""Common geometry and legends for the proof and Cycles concept."""
from dataclasses import dataclass
import json
from math import cos, radians, sin
from pathlib import Path
import tomllib

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
SPEC = json.loads((DESIGN / "spec.json").read_text())
WIDTH, HEIGHT = SPEC["panel"]
CONTROLS = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
LABEL_FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"
TITLE_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
SURFACES = {c["surface"] for c in CONTROLS}
PRIMARY = {"upper", "standalone", "rail", "window"}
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


def page_controls(page):
    if page == "main":
        for c in CONTROLS:
            if c["surface"] in {"upper", "window", "standalone"}:
                yield moved(c, SPEC["positions"][c["id"]])
            elif c["surface"] == "rail":
                yield moved(c, (c["pos"][0]+100, SPEC["rail"]))
        return
    entries = [c for c in CONTROLS if c["surface"] == page]
    if page in {"global","keys","lfo","exp","arp","fx","fx_pins","presets","macro","wheels"}:
        for c in entries:
            x,y = c["pos"]
            if page == "wheels":
                x = WIDTH/2+(x-170)*2.6
                if c["id"] == "velocity_jack":
                    x -= 62
            elif page == "macro":
                # Keep each knob, name and source socket together on a 3 × 2 bay.
                i = int(c["id"][5])-1
                centre = 730+(i%3)*980
                row = 352+(i//3)*460
                x, y = (centre,row+842)
                if c["id"].endswith(".jack"):
                    x += 110
                elif c["id"].endswith(".name"):
                    y -= 132
            else:
                x += 165
            if page == "lfo" and c["id"].endswith("_mono"):
                y += 15
            yield moved(c,(x,y-842))
    elif page == "standalone_settings":
        fields = sorted((c for c in entries if c["kind"] == "field"), key=lambda c:c["pos"][1])
        for i,c in enumerate(fields):
            yield moved(c, (WIDTH/2, 208+i*96))
        for c in entries:
            if c["kind"] == "button":
                yield moved(c,(c["pos"][0]+165,1090))
    else:
        for i,c in enumerate(entries):
            if c["id"] == "modulation_overlay.tooltip":
                yield moved({**c,"kind":"tooltip"}, (WIDTH/2, 886), (580,96))
                continue
            x = 420 + (i % 4) * 865
            y = 250 + (i // 4) * 177
            yield moved(c, (x,y), (680,82))


def control_legend(c):
    id_, kind, (x,y) = c["id"],c["kind"],c["pos"]
    default = c["label"].upper()
    if kind in {"button","tab","display","field","row","action","plate","white_key","black_key","grip","tooltip","quality"}:
        return None
    label = "VOICES" if id_ == "voices" else SPEC["legends"].get(id_, default)
    if c["surface"] == "rail" or not label or id_.startswith("velocity_lamp."):
        return None
    if id_ == "mod_mix":
        return Legend(x-106,y,label,27)
    if id_ == "osc3_control":
        return Legend(x-116,y,label,26)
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
    for c in controls:
        if page == "lfo" and c["id"].endswith(".scope"):
            yield Legend(c["pos"][0],186,c["id"][:3].upper()+" "+c["id"][3],31)
        if mark := control_legend(c):
            yield mark


def cap_label(control):
    ident = control["id"]
    replacement = {
        "global.auto_gain.on":"AUTO GAIN", "rail.prev":"<", "rail.next":">", "rail.star":"FAV", "rail.name":"INIT CA-72",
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


def is_segment(control):
    id_, surface = control["id"], control["surface"]
    return (surface == "global" and id_ not in {"global.voice_field"}
            or id_.endswith(".readout"))


def segment_marks(value, x, y, unit):
    # Segment order and glyph table from ca72-panel/src/strip/worn.rs::seven.
    digits = dict(zip("0123456789", ("abcdef","bc","abged","abgcd","fgbc",
                  "afgcd","afgedc","abc","abcdefg","abcdfg")))
    edges = {"a":((-1,-2),(1,-2)), "b":((1,-1.7),(1,-.3)),
             "c":((1,.3),(1,1.7)), "d":((-1,2),(1,2)),
             "e":((-1,.3),(-1,1.7)), "f":((-1,-1.7),(-1,-.3)), "g":((-1,0),(1,0))}
    for i,digit in enumerate(value):
        cx = x + (i-(len(value)-1)/2)*3*unit
        for label, points in edges.items():
            if label in digits.get(digit,""):
                yield tuple((cx + dx*unit-dy*unit*.12, y+dy*unit) for dx,dy in points)


def dot_marks(font, value, x, y, pitch):
    for i, letter in enumerate(value):
        for row,bits in enumerate(font.get(letter, ())):
            for col in range(5):
                if bits & (1 << (4-col)):
                    yield x + (i*6 + col -(len(value)*6-2)/2)*pitch, y + (row-3)*pitch


def dial_marks(control):
    """Yield engraved tick segments, then either six names or six waveform paths."""
    kind = control["kind"]
    x, y = control["pos"]
    if kind == "selector":
        from math import atan2, degrees
        for dx,dy in control["detents"]:
            angle = degrees(atan2(dx,-dy))
            dist = (dx*dx+dy*dy)**.5
            yield polar(x,y,55,angle), polar(x,y,min(65,dist-13),angle)
        return
    r = knob_radius(kind)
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
