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
LABEL_FONT = ROOT / "third_party/tex-gyre-adventor/texgyreadventor-bold.otf"
TITLE_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
assert {c["id"]: c["pos"] for c in CONTROLS} == SPEC["positions"], "Regenerate controls.toml"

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
        "osc3_on": 0., "noise_on": 0., "a440": 0., "osc_mod": 0.,
    }.get(control["id"], .7)


def dial_angle(control):
    value = shown_value(control)
    return -83.75 + 167.5 * value if control["kind"] == "selector" else -132 + 264 * value


def legends():
    yield Legend(1660, 101, "PNEUMATIC WORKS", 68, True)
    for title, x, _ in SPEC["stages"]:
        yield Legend(x, 181, title, 38, True)
    for x, y, value in SPEC["captions"]:
        yield Legend(x, y, value, 23)
    for c in CONTROLS:
        id_, kind = c["id"], c["kind"]
        x, y = c["pos"]
        label = SPEC["legends"].get(id_, c["label"].upper())
        if not label or id_ in {"analog", "spread"}:
            continue
        if kind == "wheel":
            yield Legend(x, y + 151, label, 20)
        elif id_ in {"glide_on", "decay_on"}:
            yield Legend(x - 26, y - 41, label, 23)
        elif id_ == "mod_mix":
            yield Legend(x - 112, y, label, 21)
        elif id_ == "osc3_control":
            yield Legend(x - 113, y, label, 21)
        elif id_ == "poly":
            yield Legend(x - 77, y, label, 23)
        elif id_ == "noise_type":
            yield Legend(x, y + 75, label, 20)
            yield Legend(x + 44, y - 40, "W", 20)
            yield Legend(x + 44, y + 39, "P", 20)
        else:
            dy = {
                "selector": 69, "knob": 79, "large_knob": 86, "switch": 54,
                "vertical_switch": 77, "socket": 64, "gauge": 73, "lamp": 48,
            }[kind]
            yield Legend(x, y + dy, label, 23)


def dial_marks(control):
    """Yield engraved tick segments, then either six names or six waveform paths."""
    kind = control["kind"]
    x, y = control["pos"]
    if kind == "selector":
        for i in range(6):
            angle = -83.75 + i * 33.5
            yield polar(x, y, 56, angle), polar(x, y, 68, angle)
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
        if range_selector:
            yield Legend(px, py, ("LO", "32′", "16′", "8′", "4′", "2′")[i], 20)
        else:
            wave = REVERSE_SAW if i == 1 and control["id"] == "osc3_waveform" else WAVEFORMS[i]
            yield [(px + 1.15 * u, py + 1.15 * v) for u, v in wave]


def readout(control):
    return {
        "voices": "6",
        "analog_value": "38 %",
        "spread_value": "62 %",
        "realtime_hint": "8 in real time here (256-sample blocks)",
        "tooltip": "Cutoff frequency · 0.6",
    }[control["id"]]
