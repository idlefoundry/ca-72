"""Write a 2D proof from the same layout data used for the Blender concept."""
from html import escape
from pathlib import Path
import sys

from layout import (
    CONTROLS, FOOTAGE_SIZE, H, MAKER_SIZE, OUT, PALETTE, PERCENT_SIZE, READOUTS, SLIDERS, SPEC, W,
    dashed, dial_ticks, face_text, hardware, offset, percent, pointer_angle, polyline, switches_on, waves,
)

P = PALETTE
parts = []


def line(points, color, width):
    pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" '
                 f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')


def rect(x, y, w, h, fill, r=4, stroke="none"):
    parts.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" '
                 f'rx="{r}" fill="{fill}" stroke="{stroke}"/>')


def disc(x, y, radius, fill):
    parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>')


def text(label, x, y, size, align="center", color=P["ink"]):
    anchor = {"left": "start", "center": "middle"}[align]
    parts.append(f'<text x="{x}" y="{y + 0.35*size}" font-size="{size}" '
                 f'text-anchor="{anchor}" fill="{color}">{escape(label)}</text>')


def arrow(x, y, color, direction=1):
    line([(x-5*direction, y-4), (x, y), (x-5*direction, y+4)], color, 1.5)


output = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
output.mkdir(parents=True, exist_ok=True)
parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+110}" '
             f'viewBox="0 0 {W} {H+110}"><g font-family="TeX Gyre Adventor, DejaVu Sans" font-weight="bold">')
rect(W/2, H/2+55, W, H+110, "#F7F3E8", 0)
rect(W/2, H/2, W, H, P["ivory"], 23)
for rule in SPEC["rules"]:
    line(rule, "#A79F86", 1.2)
for route in [*SPEC["lanes"], SPEC["trunk"]]:
    line(polyline(route), P["cobalt"], 27)
    line(polyline(route), P["channel"], 12)
for x, y in SPEC["arrows"]:
    arrow(x, y, P["ivory"])
for x, y in SPEC["filter_brackets"]:
    for direction in (-1, 1):
        rect(x, y+direction*15.4, 13.2, 12.5, P["silver"], 3)
for paths in (SPEC["feeds"], SPEC["feedback"]):
    for route in paths:
        for dash in dashed(polyline(route)):
            line(dash, P["cobalt"], 1.7)
line(SPEC["feed_arrow"], P["cobalt"], 1.7)
line(SPEC["return_arrow"], P["cobalt"], 1.7)
disc(*SPEC["ball"], 16, P["silver"])

for control in CONTROLS:
    x, y = control["pos"]
    w, h = hardware(control)
    kind = control["kind"]
    ident = control["id"]
    if kind in ("knob", "selector"):
        if kind == "knob":
            for a, b in dial_ticks(control):
                line([a, b], P["ink"], 1.3)
        for lx, ly, mark in waves(control):
            if isinstance(mark, str):
                text(mark, lx, ly, FOOTAGE_SIZE)
            else:
                line(mark, P["ink"], 1.4)
        disc(x, y, w/2, P["skirt"])
        disc(x, y, w/2-5, P["vermilion"])
        angle = pointer_angle(control)
        line([offset(x, y, w/2-14, angle), offset(x, y, w/2-4, angle)], P["ivory"], 2.3)
    elif kind in ("rocker", "wheel", "button"):
        rect(x, y, w, h, P["steel"], 4)
        rect(x, y, w-8, h-8, P["vermilion"] if kind == "rocker" else P["channel"], 3)
        if kind == "rocker":
            dx, dy = (w*.24, 0) if w > h else (0, -h*.24)
            selected = 1 if switches_on(control) else -1
            disc(x+selected*dx, y+selected*dy, 6, P["ink"])
            marks = ("W", "P") if ident == "noise_type" else ("O", "I")
            text(marks[selected == 1], x+selected*dx, y+selected*dy, 11,
                 color=P["ivory"])
        if kind == "wheel":
            for yy in range(int(y-h/2+15), int(y+h/2-10), 11):
                line([(x-15, yy), (x+15, yy)], P["silver"], 1.1)
    elif kind == "lamp":
        disc(x, y, 13, P["steel"])
        disc(x, y, 8, P["amber"])
    elif kind == "slider":
        line([(x-w/2, y), (x+w/2, y)], P["steel"], 5)
        rect(x+w*(SLIDERS[ident]-0.5), y, 14, 22, P["vermilion"], 3)
        value, px, py = percent(control)
        text(value, px, py, PERCENT_SIZE)
    elif kind == "display":
        value, size = READOUTS[ident]
        rect(x, y, w, h, P["ink"])
        text(value, x, y, size, color=P["ivory"])
    elif kind == "plate":
        rect(x, y, w, h, P["ivory"], 6, P["cobalt"])
    elif kind == "grip":
        for a in [10, 20, 30]:
            line([(x+14-a, y+12), (x+14, y+12-a)], P["ink"], 1.3)

for label, x, y, size, align in face_text():
    color = P["ivory"] if label in ("+", "−") else P["ink"]
    text(label, x, y, size, align, color)

text("NAMEPLATE REVERSE", 52, H+30, 13, "left")
rect(154, H+70, 213, 52, P["ivory"], 6, P["cobalt"])
text("Model DEEZ", 154, H+63, 18)
text("IDLE FOUNDRY", 154, H+84, MAKER_SIZE)
text("CONTROL TOOLTIP", 313, H+30, 13, "left")
rect(443, H+67, 260, 28, P["ink"], 4)
text("CUTOFF FREQUENCY: 2.00", 443, H+67, 13, color=P["ivory"])
parts.append("</g></svg>")
(output / "layout-proof.svg").write_text("\n".join(parts))
