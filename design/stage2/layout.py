"""Stage 2 geometry shared by the Blender exporter, the pack builder and the tests (no bpy).

The Stage 1 scene (design/concept/hero.py) is drawn in design units on a 1500 x 765 face,
header to resize grip. Stage 2 renders it through the Stage 1 front camera at 3840 pixels wide,
so one design unit is K pixels. Every sprite is rendered through a window of that same pixel
grid. Knobs and selectors of one model share an atlas rendered at a representative control of
their light zone; every other moving part is rendered in place, one atlas per control.
"""

import importlib.util
import sys
from math import ceil
from pathlib import Path

CONCEPT = Path(__file__).resolve().parents[1] / "concept"
sys.path.insert(0, str(CONCEPT))
# The concept drawing module is also called layout; load it under its own name.
_spec = importlib.util.spec_from_file_location("concept_layout", CONCEPT / "layout.py")
concept = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(concept)
CONTROLS, body_radius, dial_marks, switch_size = (
    concept.CONTROLS, concept.body_radius, concept.dial_marks, concept.switch_size)
H, W = concept.H, concept.W
SOURCE = sys.modules["placement"].SOURCE      # the live editor inventory, design/controls.toml

FACE_W = 3840
K = FACE_W / W
FACE_H = round(H * K)

KNOB_FRAMES = 49
KNOB_SWEEP = (-150.0, 150.0)       # hero.knob: a = -150 + 300 * sample
WHEEL_FRAMES = 25
# Moving parts and the shadow they cast, in design units past the part's own extent.
ROTARY_PAD = 40
SWITCH_PAD = 30
BUTTON_PAD = 24
# Knob light zones by x: performance, oscillators and mixer, filter, loudness and output.
KNOB_ZONES = (300, 760, 1090)

# The runtime draws these live, so the face carries their housings only.
DYNAMIC = {"rail.name": "display", "power_lamp": "lamp", "overload": "lamp",
           "quality_indicator": "quality_opening",
           **{f"velocity_lamp.{i}": "lamp" for i in range(1, 11)}}
STATIC = {"nameplate", "resize_grip", "glide_jack", "decay_jack", "phones", "velocity_jack"}


def to_px(x, y):
    """Design units to face pixels. The Stage 1 front camera is centred on the design centre."""
    return (x - W / 2) * K + FACE_W / 2, (y - H / 2) * K + FACE_H / 2


def even8(n):
    return int(ceil(n / 8.0) * 8)


def linspace(a, b, n):
    return [round(a + (b - a) * i / (n - 1), 4) for i in range(n)]


def by_id():
    return {c["id"]: c for c in CONTROLS}


def group_key(c):
    kind = c["kind"]
    if kind == "knob":
        zone = ("west", "mixer", "filter", "east")[sum(c["pos"][0] >= e for e in KNOB_ZONES)]
        return f"knob{body_radius(c)}_{zone}"
    if kind == "selector":
        return f"selector{len(c['states'])}"
    if kind in {"rocker", "toggle", "wheel", "button"}:
        return f"{kind}_{c['id'].replace('.', '_')}"
    return None


def runtime_kind(c):
    return {"knob": "knob", "selector": "selector", "toggle": "toggle", "rocker": "rocker",
            "button": "button", "wheel": "wheel"}[c["kind"]]


def extent(c):
    """Width and height of the part itself, in design units."""
    if c["kind"] in {"knob", "selector"}:
        r = body_radius(c)
        return 2 * r, 2 * r
    if c["kind"] == "rocker":
        return switch_size(c)
    if c["kind"] == "toggle":
        return 20, 20
    if c["kind"] == "wheel":
        return 46, 99
    return tuple(c["hit"])


def pad_for(c):
    kind = c["kind"]
    if kind in {"knob", "selector"}:
        return ROTARY_PAD
    if kind == "button":
        return BUTTON_PAD
    return SWITCH_PAD


def cell_for(c):
    w, h = extent(c)
    pad = pad_for(c)
    return even8((w + 2 * pad) * K), even8((h + 2 * pad) * K)


def stage1_angle(c):
    if c["kind"] == "selector":
        return dial_marks(c)[round((len(c["states"]) - 1) * c["sample"])][0]
    return -150 + 300 * c["sample"]


def frames_for(c):
    """Frame values and the Stage 1 base angle (rotary parts only)."""
    kind = c["kind"]
    if kind == "knob":
        return linspace(*KNOB_SWEEP, KNOB_FRAMES), stage1_angle(c)
    if kind == "selector":
        return [round(m[0], 4) for m in dial_marks(c)], stage1_angle(c)
    if kind == "toggle":
        return [0.0, 0.5, 1.0], None
    if kind == "wheel":
        return linspace(0.0, 1.0, WHEEL_FRAMES), None
    return [0.0, 1.0], None


def stage1_value(c):
    """The normalised value the Stage 1 scene shows, as the runtime stores it."""
    kind = c["kind"]
    if kind == "button":
        return 1.0 if c["sample"] == 1 else 0.0
    if kind == "rocker":
        return 1.0 if c["sample"] else 0.0
    if kind == "selector":
        n = len(c["states"]) - 1
        return round(c["sample"] * n) / n
    return float(c["sample"])


def groups(controls=None):
    """Sprite groups in a stable order: {key: {kind, runtime, rep, members, cell, frames, base_angle}}."""
    controls = controls or by_id()
    members = {}
    for c in controls.values():
        key = group_key(c)
        if key:
            members.setdefault(key, []).append(c)
    out = {}
    for key in sorted(members):
        cs = members[key]
        mx = sum(c["pos"][0] for c in cs) / len(cs)
        my = sum(c["pos"][1] for c in cs) / len(cs)
        rep = min(cs, key=lambda c: ((c["pos"][0] - mx) ** 2 + (c["pos"][1] - my) ** 2, c["id"]))
        frames, base = frames_for(rep)
        out[key] = {
            "kind": rep["kind"],
            "runtime": runtime_kind(rep),
            "rep": rep["id"],
            "members": sorted(c["id"] for c in cs),
            "cell": list(cell_for(rep)),
            "frames": frames,
            "base_angle": base,
        }
    return out


def classify(controls=None):
    """Every upper control is a sprite, a live overlay, or static face."""
    controls = controls or by_id()
    out = {}
    for c in controls.values():
        if group_key(c):
            out[c["id"]] = "sprite"
        elif c["id"] in DYNAMIC:
            out[c["id"]] = "dynamic_" + DYNAMIC[c["id"]]
        elif c["id"] in STATIC:
            out[c["id"]] = "static"
        else:
            raise ValueError(f"unclassified upper control {c['id']} ({c['kind']})")
    return out
