"""Stage 2 geometry shared by the Blender exporter, the pack builder and the tests (no bpy).

The Stage 1 scene is drawn in design units on a WIDTH x HEIGHT face. Stage 2 renders it through
a flat orthographic camera at 3840 pixels wide, so one design unit is K pixels. Every sprite is
rendered through a window of that same pixel grid, centred on one representative control, and is
reused for every control of the same model.
"""

from math import atan2, ceil, degrees

WIDTH, HEIGHT = 3438, 1200
FACE_W = 3840
K = FACE_W / WIDTH
FACE_H = round(HEIGHT * K)

# Moving parts of a control and the shadow they cast. Pads are in design units.
ROTARY_PAD = 56
SWITCH_PAD = 48
BUTTON_PAD = 28
KNOB_FRAMES = 49
KNOB_SWEEP = (-132.0, 132.0)
GAUGE_FRAMES = 65
GAUGE_SWEEP = (-128.0, 128.0)
GAUGE_STAGE1_ANGLE = 60.0
GAUGE_DISC = 41.0          # inside the bezel wall; the needle and its shadow never leave it
QUALITY_ANGLES = (-60.0, 0.0, 60.0)
KNOB_ZONES = (700, 1600, 2300)
RADIUS = {"knob": 49, "large_knob": 62, "selector": 47, "toggle": 56}

# The runtime draws these live, so the face carries their housings only.
DYNAMIC = {"rail.name": "display", "standalone.tempo": "display",
           "power_lamp": "lamp", "quality_indicator": "quality_opening"}
STATIC = {"nameplate", "phones", "resize_grip"}


def to_px(x, y):
    """Design units to face pixels. The face camera is centred on the design centre."""
    return (x - WIDTH / 2) * K + FACE_W / 2, (y - HEIGHT / 2) * K + FACE_H / 2


def even8(n):
    return int(ceil(n / 8.0) * 8)


def size(c):
    l, t, r, b = c["hit"]
    return r - l, b - t


def linspace(a, b, n):
    return [round(a + (b - a) * i / (n - 1), 4) for i in range(n)]


def detent_angles(c):
    return [round(degrees(atan2(dx, -dy)), 3) for dx, dy in c["detents"]]


def stage1_value(c, shown_value):
    return shown_value(c)


def group_key(c):
    kind = c["kind"]
    w, h = size(c)
    if kind == "large_knob":
        return kind
    if kind == "knob":
        # The key light hangs left of centre; each zone renders its knob in its own light.
        x = c["pos"][0]
        zone = sum(x >= edge for edge in KNOB_ZONES)
        return "knob_" + ("west", "mixer", "filter", "east")[zone]
    if kind == "selector":
        return f"selector{len(c['detents'])}"
    if kind == "toggle":
        return "toggle_quality"
    if kind == "gauge":
        return "gauge_overload"
    if kind in {"switch", "vertical_switch"}:
        if c["id"] == "noise_type":
            return "switch_noise_type"
        return f"{'vswitch' if kind == 'vertical_switch' else 'switch'}_{w:g}x{h:g}"
    if kind == "button":
        label = c["id"].split(".")[-1] if c["surface"] in {"rail", "standalone"} else (
            "timed" if c["id"].endswith("timed") else "mod")
        return f"button_{c['surface']}_{label}"
    return None


def runtime_kind(c):
    return {"knob": "knob", "large_knob": "knob", "selector": "selector", "toggle": "toggle",
            "gauge": "meter", "switch": "rocker", "vertical_switch": "rocker",
            "button": "button"}[c["kind"]]


def cell_for(c):
    kind = c["kind"]
    w, h = size(c)
    if kind in RADIUS:
        side = even8(2 * (RADIUS[kind] + ROTARY_PAD) * K)
        return side, side
    if kind == "gauge":
        side = even8(2 * (54 + 8) * K)
        return side, side
    pad = SWITCH_PAD if kind in {"switch", "vertical_switch"} else BUTTON_PAD
    return even8((w + 2 * pad) * K), even8((h + 2 * pad) * K)


def frames_for(c, dial_angle):
    kind = c["kind"]
    if kind in {"knob", "large_knob"}:
        return linspace(*KNOB_SWEEP, KNOB_FRAMES), dial_angle(c)
    if kind == "selector":
        return detent_angles(c), dial_angle(c)
    if kind == "toggle":
        return list(QUALITY_ANGLES), 0.0
    if kind == "gauge":
        return linspace(*GAUGE_SWEEP, GAUGE_FRAMES), GAUGE_STAGE1_ANGLE
    return [0.0, 1.0], None


def groups(controls, dial_angle=None):
    """Sprite groups in a stable order: {key: {kind, rep, members, cell, frames, base_angle}}."""
    if dial_angle is None:
        import artwork
        dial_angle = artwork.dial_angle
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
        frames, base = frames_for(rep, dial_angle)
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


def classify(controls):
    """Every main-face control is a sprite, a live overlay, or static face."""
    out = {}
    for c in controls.values():
        if group_key(c):
            out[c["id"]] = "sprite"
        elif c["id"] in DYNAMIC:
            out[c["id"]] = "dynamic_" + DYNAMIC[c["id"]]
        elif c["id"] in STATIC:
            out[c["id"]] = "static"
        else:
            raise ValueError(f"unclassified main-face control {c['id']} ({c['kind']})")
    return out
