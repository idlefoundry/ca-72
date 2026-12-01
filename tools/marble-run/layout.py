"""Geometry and labels shared by the orthographic proof and Cycles concept."""
import json
import math
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path.home() / "plugin-ui-renders/ca-72/marble-run/concept"
MANIFEST = tomllib.loads((ROOT / "design/controls.toml").read_text())
SPEC = json.loads((ROOT / "design/layout.json").read_text())
CONTROLS = MANIFEST["control"]
W, H = MANIFEST["size"]
PALETTE = SPEC["palette"]

RANGE = ("LO", "32′", "16′", "8′", "4′", "2′")
WAVES = [
    [(-7, 3), (0, -4), (7, 3)],
    [(-7, 3), (2, -4), (2, 0), (7, 3)],
    [(-7, 3), (7, -4), (7, 3)],
    [(-8, 3), (-8, -4), (0, -4), (0, 3), (8, 3)],
    [(-8, 3), (-8, -4), (3, -4), (3, 3), (8, 3)],
    [(-8, 3), (-8, -4), (-3, -4), (-3, 3), (8, 3)],
]
REVERSE = [(-7, 3), (-7, -4), (7, 3)]
READOUTS = {"voices": ("4", 23), "capacity": ("6 in real time here (256-sample blocks)", 12)}
SLIDERS = {"analog": 0.42, "spread": 0.60}
FOOTAGE_SIZE = 16
MAKER_SIZE = 15
PERCENT_SIZE = 15
KNOB_ANGLES = [-135, -90, -45, 0, 45, 90, 135]


def polyline(path):
    """Resolve SVG-like coordinates and cubic segments to a common sampled path."""
    points = [tuple(path[0])]
    for segment in path[1:]:
        if len(segment) == 2:
            points.append(tuple(segment))
            continue
        x, y = points[-1]
        c1x, c1y, c2x, c2y, ex, ey = segment
        for i in range(1, 41):
            t = i / 40
            u = 1 - t
            points.append((
                u**3*x + 3*u*u*t*c1x + 3*u*t*t*c2x + t**3*ex,
                u**3*y + 3*u*u*t*c1y + 3*u*t*t*c2y + t**3*ey,
            ))
    return points


def dashed(points, dash=5, gap=5):
    """Dash in distance along the path so straight and curved segments agree."""
    current = [points[0]]
    remaining = dash
    drawing = True
    for start, end in zip(points, points[1:]):
        length = math.dist(start, end)
        travelled = 0
        while length - travelled >= remaining:
            travelled += remaining
            point = tuple(a + (b-a)*travelled/length for a, b in zip(start, end))
            if drawing:
                yield current + [point]
                remaining = gap
            else:
                current = [point]
                remaining = dash
            drawing = not drawing
        remaining -= length - travelled
        if drawing:
            current.append(end)
    if drawing and len(current) > 1:
        yield current


def offset(x, y, radius, angle):
    theta = math.radians(angle)
    return x + radius*math.sin(theta), y - radius*math.cos(theta)


def hardware(control):
    """Footprint of the actual hardware within the larger pointer target."""
    kind = control["kind"]
    w, h = control["hit"]
    if kind == "knob":
        return (w - 10, h - 10)
    if kind == "selector":
        return (55, 55)
    if kind == "wheel":
        return (49, 120)
    if kind == "slider":
        return (w - 20, 13)
    if kind == "display":
        return (51, 33) if control["id"] == "voices" else (252, 29)
    if kind == "lamp":
        return (26, 26)
    return (w - 5, h - 5)


def caption(control):
    """The legend centre where the panel is viewed at 0 degrees."""
    kind = control["kind"]
    x, y = control["pos"]
    w, h = hardware(control)
    if kind == "plate":
        return x, y-7, 22
    if kind == "button":
        return x, y, 17
    if kind in ("slider", "display") or control["surface"] == "strip":
        return x, y - h/2 - 26, 13
    if kind == "rocker":
        return x, y + h/2 + 10, 12
    return x, y + h/2 + 8, 13


def percent(control):
    x, y = control["pos"]
    w, _ = hardware(control)
    return f'{round(100*SLIDERS[control["id"]])}%', x+w/2+25, y


def waves(control):
    for i, (x, y, _, _) in enumerate(control.get("legend_hits", [])):
        if control["id"].endswith("_range"):
            yield x, y, RANGE[i]
        else:
            shape = REVERSE if i == 1 and control["id"] == "osc3_waveform" else WAVES[i]
            yield x, y, [(x+dx, y+dy) for dx, dy in shape]


def dial_ticks(control):
    x, y = control["pos"]
    r = hardware(control)[0]/2 + 3
    for i, a in enumerate(KNOB_ANGLES):
        yield offset(x, y, r, a), offset(x, y, r + (5 if i % 3 == 0 else 3), a)


def pointer_angle(control):
    """Representative positions for the frozen photo, independent of editor defaults."""
    if control["kind"] == "selector":
        return (-83.75, -50.25, -16.75, 16.75, 50.25, 83.75)[
            2 if control["id"].endswith("_range") else 3
        ]
    # Space the visible pointers without giving the preview live parameter semantics.
    return [-130, -100, -65, -25, 0, 32, 77, 115][sum(map(ord, control["id"])) % 8]


def face_text():
    yield from SPEC["titles"]
    for control in CONTROLS:
        if not control["label"] or control["kind"] == "overlay":
            continue
        x, y, size = caption(control)
        yield control["label"], x, y, size, "center"
        if control["kind"] == "plate":
            yield "IDLE FOUNDRY", x, y+21, MAKER_SIZE, "center"


def switches_on(control):
    return control["id"] not in {
        "osc_mod", "glide_on", "osc3_control", "ext_on", "noise_on",
        "a440", "filter_mod", "keyboard_control_2",
    }
