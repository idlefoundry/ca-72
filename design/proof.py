"""Draw the flat layout and a tooltip witness from the checked layout."""
from html import escape
from pathlib import Path
import sys

from artwork import (
    CONTROLS, HEIGHT, SPEC, WIDTH, Legend, dial_angle, dial_marks,
    hardware_size, knob_radius, legends, polar, readout, selector_legends, shown_value,
)

elements = []


def rect(x, y, w, h, fill, stroke="none", radius=0, weight=2):
    elements.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')


def circle(x, y, r, fill, stroke="none"):
    elements.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def run(points, stroke, width, dash="none"):
    points = " ".join(f"{x:g},{y:g}" for x, y in points)
    elements.append(f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dash}"/>')


def text(legend, fill="#f1dfb4"):
    style = "serif" if legend.title else "sans-serif"
    # SVG uses an em box. Blender sizes these measured glyphs by its curve font metric.
    size = legend.size if legend.title else legend.size * .84
    elements.append(f'<text x="{legend.x:g}" y="{legend.y + size * .34:g}" text-anchor="middle" font-family="{style}" font-size="{size:g}" font-weight="bold" fill="{fill}">{escape(legend.value)}</text>')


rect(0, 0, WIDTH, HEIGHT, "#653e28", radius=26)
rect(27, 32, WIDTH - 54, HEIGHT - 64, "#303331", "#141715", 15)
run([(44, 1051), (3394, 1051)], "#8d7656", 2)
for _, _, x in SPEC["stages"][:-1]:
    run([(x, 262), (x, 947)], "#555247", 2)

run(SPEC["pipe"], "#b8996b", 26)
for x in SPEC["flanges"]:
    rect(x - 11, 200, 22, 46, "#b8996b", "#201b15", 4)
    for y in (204, 242):
        circle(x, y, 3.5, "#34271d")
for x in SPEC["flow_arrows"]:
    run([(x - 14, 215), (x, 223), (x - 14, 231)], "#241f16", 4)
run(SPEC["mixer_feed"], "#a28c67", 13)
for x, y in SPEC["mixer_branches"]:
    run([(x, y), (1690, y)], "#a28c67", 9)
    circle(1690, y, 8, "#c3a578")
run(SPEC["return"], "#b08a58", 12)
run(SPEC["external_feed"], "#b08a58", 12)
for x in (1380, 2210):
    run([(x + 13, 1011), (x, 1019), (x + 13, 1027)], "#211c14", 3.5)
for points in SPEC["modulation"]:
    run(points, "#a2a98c", 6, "4 5")

for c in CONTROLS:
    x, y = c["pos"]
    id_, kind = c["id"], c["kind"]
    w, h = hardware_size(c)
    if kind in {"knob", "large_knob", "selector"}:
        for start, end in dial_marks(c):
            run([start, end], "#d8c5a1", 2.5)
        r = knob_radius(kind)
        circle(x, y, r, "#95744b", "#e1c598")
        circle(x, y, r * .78, "#534332", "#382c20")
        angle = dial_angle(c)
        run([polar(x, y, r * .35, angle), polar(x, y, r * .84, angle)], "#f0dfb8", 5)
        if kind == "selector":
            for item in selector_legends(c):
                if isinstance(item, Legend):
                    text(item)
                else:
                    run(item, "#f1dfb4", 2)
    elif kind in {"button", "switch", "vertical_switch", "wheel"}:
        w, h = w - 10, h - 10
        if kind == "wheel":
            w, h = 103, 229
        rect(x - w / 2, y - h / 2, w, h, "#6b5138", "#ad9066", 8)
        if kind == "wheel":
            rect(x - 38, y - 100, 76, 200, "#1d2522", "#ac9166", 12)
            for py in range(-80, 85, 13):
                run([(x - 27, y + py), (x + 27, y + py)], "#6a6350", 2)
        elif kind == "button":
            text(Legend(x, y, c["label"], 29))
        else:
            horizontal = kind == "switch"
            hx, hy = (20, 14) if horizontal else (13, 26)
            x += (1 if shown_value(c) > .5 else -1) * (w * .22 if horizontal else 0)
            y += (h * .21 if shown_value(c) > .5 else -h * .21) if not horizontal else 0
            rect(x - hx, y - hy, 2 * hx, 2 * hy, "#211e18", "#c0a17a", 5)
    elif kind in {"lamp", "socket", "gauge"}:
        r = {"lamp": 22, "socket": min(w, h) / 2, "gauge": 53}[kind]
        circle(x, y, r, "#a4855d", "#dcc399")
        circle(x, y, r * .80, {"lamp": "#d49a4e", "socket": "#1b1714", "gauge": "#e8d2aa"}[kind])
        if kind == "gauge":
            for i in range(9):
                angle = -130 + 32.5 * i
                run([polar(x, y, 30, angle), polar(x, y, 37, angle)], "#3a3022", 2)
            run([(x, y), polar(x, y, 34, 44)], "#9d311c", 4)
    elif kind == "slider":
        rect(x - w / 2 + 13, y - 6, w - 26, 12, "#181916", "#af946f", 6)
        thumb = x + (shown_value(c) - .5) * (w - 30)
        rect(thumb - 12, y - 21, 24, 42, "#b08a58", "#e6c59b", 4)
    elif kind in {"display", "tooltip", "plate"}:
        rect(x - w / 2, y - h / 2, w, h, "#9f7b50" if kind == "plate" else "#20231d", "#ab916a", 5)
        text(Legend(x, y, "CA-72" if kind == "plate" else readout(c),
                    50 if kind == "plate" else 20, kind == "plate"),
             "#231a12" if kind == "plate" else "#f1dfb4")
    elif kind == "grip":
        for d in (-12, 0, 12):
            run([(x - 12 + d, y + 12), (x + 12 + d, y - 12)], "#b2a17f", 3)
    else:
        raise ValueError(f"Unknown part: {kind}")

for legend in legends():
    text(legend)
out = Path(sys.argv[1])
out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">\n'
               + "\n".join(elements) + '\n</svg>\n')
