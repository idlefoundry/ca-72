"""Flat concept proofs and print texture from the checked skin layout and live inventory."""
import argparse
from html import escape
import json
from math import cos, pi, sin
from pathlib import Path
import subprocess
import tomllib

DESIGN = Path(__file__).resolve().parents[1]
WIDTH = 3108
PANEL_FOOT = 925  # ca72_panel::art::PANEL_H, the origin of the existing lower strip
HEIGHT = 1775
INK = "#ede5d1"
AMBER = "#e0aa47"
EDGE = "#879f9f"
ENAMEL = "#3d5466"
DARK = "#26353b"
GRAPHITE = "#263743"
MODULATION = "#92bfd0"


def inputs():
    layout = tomllib.loads((DESIGN / "pack/layout.toml").read_text())
    controls = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
    return layout, controls


def white_key_shapes(output):
    """Read the existing 3D exporter's notched key outlines in global drawing coordinates."""
    page = json.loads((output / "source-layout/page-keys.json").read_text())
    keys = [c for c in page["controls"] if c["kind"] == "white_key"]
    root = min(int(c["param"]) for c in keys)
    return {
        f"key.{1 + int(c['param']) - root}": [(x, y + PANEL_FOOT) for x, y in c["shape"]]
        for c in keys
    }


def drawing_top(layout):
    return PANEL_FOOT - layout["panel"]["face"] - layout["panel"]["wood"]


def line(x1, y1, x2, y2, width=2, colour=EDGE):
    return f'<path d="M{x1} {y1}L{x2} {y2}" fill="none" stroke="{colour}" stroke-width="{width}"/>'


def box(x, y, w, h, colour, border="none", radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{colour}" stroke="{border}" stroke-width="2"/>'


def dot(x, y, r, colour, border="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}" stroke="{border}" stroke-width="2"/>'


def text(x, y, words, size=24, colour=INK, *, left=False, bold=True):
    anchor = "start" if left else "middle"
    weight = "700" if bold else "400"
    return (
        f'<text x="{x}" y="{y + size * 0.351:.3f}" text-anchor="{anchor}" '
        f'transform="translate({x} 0) scale(.91 1) translate({-x} 0)" font-size="{size}" font-weight="{weight}" fill="{colour}">{escape(words)}</text>'
    )


def svg(height, drawing, y=0):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 {y} {WIDTH} {height}">'
        f'<g font-family="Liberation Sans, sans-serif">{"".join(drawing)}</g></svg>'
    )


def save(out, stem, data, width):
    path = out / f"{stem}.svg"
    path.write_text(data)
    subprocess.run(["rsvg-convert", "-w", str(width), "-o", str(out / f"{stem}.png"), str(path)], check=True)


def print_layers(layout, controls):
    """Vector ink alone, in the same drawing coordinates as the panel crate."""
    top = drawing_top(layout)
    mast = top + layout["panel"]["wood"] / 2
    face_top = PANEL_FOOT - layout["panel"]["face"]
    marks = [
        text(1554, mast, "FLIGHT DIRECTOR ’65", 51),
        line(1020, mast, 1255, mast, 3, AMBER),
        line(1853, mast, 2088, mast, 3, AMBER),
        line(40, face_top, 3068, face_top, 3),
    ]
    for rule in layout["line"]:
        x1, y1 = rule["from"]
        x2, y2 = rule["to"]
        width = rule["width"]
        route = AMBER if width >= 5 else EDGE
        if (x1, y1) in {(1509, 636), (2175, 360)}:
            route = MODULATION
        marks.append(line(x1, y1 + face_top, x2, y2 + face_top, width, route))
    for caption in layout["text"]:
        x, y = caption["at"]
        title = caption["text"]
        size = caption["size"]
        marks.append(text(x, y + face_top, title, size, AMBER if size in {22, 25, 29} else INK))
    for c in controls:
        if c["surface"] != "upper" or c["kind"] not in {"knob", "selector"}:
            continue
        x, y = c["pos"]
        radius = (c["hit"][2] - c["hit"][0]) / 2 + 1
        if c["kind"] == "selector":
            prefix = f"{c['param'][0]}:"
            ticks = sum(state.startswith(prefix) for state in c["states"])
        else:
            ticks = 11
        for i in range(ticks):
            fraction = i / (ticks - 1)
            angle = pi * (0.83 + 1.34 * fraction)
            dx, dy = sin(angle), cos(angle)
            a = radius
            b = radius + (9 if i % 5 == 0 else 4)
            marks.append(line(x + dx * a, y - dy * a, x + dx * b, y - dy * b, 2.5, INK))
    return marks


def face_control(c):
    x, y = c["pos"]
    x0, y0, x1, y1 = c["hit"]
    w, h = x1 - x0, y1 - y0
    kind = c["kind"]
    if kind in {"knob", "selector"}:
        r = min(w, h) * .40
        return dot(x, y, r, GRAPHITE, "#9caaa9") + line(x, y - r * .8, x, y - r * .36, 4, INK)
    if kind == "lamp":
        r = min(w, h) * .32
        return dot(x, y, r + 4, "#9caaa9") + dot(x, y, r, AMBER if c["id"] == "power_lamp" else "#674735")
    if kind == "jack":
        r = min(w, h) * .4
        return dot(x, y, r, "#9caaa9") + dot(x, y, r * .6, "#111717")
    if kind == "toggle":
        return box(x - w * .37, y - h * .36, w * .74, h * .72, GRAPHITE, EDGE, 4) + line(x, y + 10, x + 8, y - 19, 10, INK)
    if kind == "button" and c["surface"] == "upper":
        return box(x - 30, y - 12, 60, 24, "#6c502f", EDGE, 3)
    return box(x - w * .4, y - h * .4, w * .8, h * .8, GRAPHITE, EDGE, 5) + line(x - w * .2, y - 1, x + w * .2, y - 1, 2, INK)


def rail(controls, selected):
    marks = [box(24, 944, 3060, 72, DARK, EDGE, 5)]
    for c in controls:
        if c["surface"] != "rail":
            continue
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w = x1 - x0
        if c["id"] == "rail.name":
            marks.extend([box(x0, y0, w, y1 - y0, "#211b15", "#7f7969", 5),
                          text(x0 + 28, y, "PRESET  /  INITIAL PATCH", 25, AMBER, left=True)])
            continue
        word = c["id"].split(".")[1].upper()
        word = {"PREV": "‹", "NEXT": "›", "STAR": "★", "SETTINGS": "⚙"}.get(word, word)
        fill = "#796342" if c["id"] == f"rail.{selected}" else "#35454b"
        marks.extend([box(x0, y0, w, y1 - y0, fill, EDGE, 5), text(x, y, word, 19)])
    return marks


def bay_parts(controls, surfaces, key_shapes):
    marks = []
    last_keys = []
    for c in controls:
        if c["surface"] not in surfaces:
            continue
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w, h = x1 - x0, y1 - y0
        kind = c["kind"]
        if kind == "white_key":
            points = " ".join(f"{kx:.3f},{ky:.3f}" for kx, ky in key_shapes[c["id"]])
            marks.append(f'<polygon points="{points}" fill="#d8d0b7" stroke="#b1aa94" stroke-width="2"/>')
        elif kind == "black_key":
            last_keys.append(box(x0, y0, w, h, GRAPHITE, "#657174", 4))
        elif kind in {"display", "field"}:
            marks.append(box(x0, y0, w, h, "#211b15", EDGE, 4))
            value = {"arp_rate.readout": "1/8", "arp_octaves.readout": "2",
                     "arp_gate.readout": "50", "arp_swing.readout": "0",
                     "keyboard_range": "F2 — C6"}.get(c["id"], c["label"])
            marks.append(text(x, y, value, min(22, w / 9), AMBER))
        elif kind in {"button", "tab", "row"}:
            label = {"octave_up": "+", "octave_down": "−"}.get(c["id"], c["label"])
            if c["id"].startswith("fx.slot") and c["id"].endswith(".menu"):
                label = "▾"
            marks.append(box(x0, y0, w, h, DARK, EDGE, 4))
            marks.append(text(x, y, label, min(24, 1.48 * w / max(2, len(label)))))
        elif kind == "wheel":
            marks.extend([box(x0, y0, w, h, GRAPHITE, EDGE, 6),
                          line(x0 + 15, y, x1 - 15, y, 5, AMBER),
                          text(x, y0 - 14, c["label"].split(" ")[0], 18)])
        else:
            marks.append(face_control(c))
            if kind not in {"lamp", "jack", "button"}:
                marks.append(text(x, y1 + 13, c["label"], min(20, w / 6)))
    return [*marks, *last_keys]


def bay(controls, surfaces, selected, key_shapes):
    marks = [box(26, 1045, 3056, 706, ENAMEL, EDGE, 7), *rail(controls, selected.split("-")[0])]
    depth = {"arp": 265, "fx": 170, "fx-pins": 370}.get(selected)
    if depth:
        marks.extend(bay_parts(controls, {"keys", "wheels"}, key_shapes))
        marks.extend([box(369, 1041, 2711, depth, "#314a52", EDGE, 6),
                      line(386, 1100, 3059, 1100)])
        if selected == "arp":
            marks.extend([text(552, 1075, "ARP CONTROL", 26),
                          text(1112, 1075, "DIRECTION", 26),
                          text(2268, 1075, "TIMING", 26)])
        else:
            marks.append(text(402, 1069, "EFFECTS", 26, left=True))
    marks.extend(bay_parts(controls, surfaces, key_shapes))
    return marks


def preset_bay(controls, output, key_shapes, midi=False):
    """Use the existing browser window geometry with theme print and example rows."""
    source = json.loads((output / "source-layout/page-presets.json").read_text())
    windows = {c["param"]: c for c in source["controls"] if c.get("role") == "preset"}
    marks = [box(26, 1045, 3056, 706, "#314a52", EDGE, 7), *rail(controls, "presets")]
    examples = {
        "tags": ["FACTORY", "BASS", "LEAD", "PERCUSSIVE", "SEQUENCE"],
        "list": ["SHIFT LOG", "CARRIER TONE", "NIGHT WATCH", "CONTROL CHECK"],
        "status": ["SHIFT LOG", "FACTORY  /  LEAD", "SAVED"],
    }
    if midi:
        examples["list"] = ["CONTROL        CONTROLLER       COMMAND",
                            "CUTOFF          CC 74            REMOVE",
                            "TUNE            —                LEARN",
                            "MOD MIX         LISTENING        CANCEL"]
    for role, entries in examples.items():
        c = windows[role]
        x0, y0 = c["x"] - c["w"] / 2, c["y"] + PANEL_FOOT - c["h"] / 2
        marks.append(box(x0, y0, c["w"], c["h"], "#241f19", "#807768", 6))
        labels = {"tags": "TAGS", "list": "MIDI ASSIGNMENTS" if midi else "PRESETS", "status": "PRESET"}
        if role != "status":
            marks.append(text(x0 + 24, y0 - 22, labels[role], 23, left=True))
        first = y0 + (110 if role == "list" else 42)
        for i, value in enumerate(entries):
            y = first + i * 55
            if i == 1 and role == "list":
                marks.append(box(x0 + 18, y - 22, c["w"] - 36, 44, "#593e25", radius=4))
            marks.append(text(x0 + 33, y, value, 27, AMBER, left=True))
    marks.extend(bay_parts(controls, {"presets"}, key_shapes))
    return marks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    layout, controls = inputs()
    top = drawing_top(layout)
    key_shapes = white_key_shapes(options.output)
    marks = print_layers(layout, controls)
    upper = [box(0, top, WIDTH, PANEL_FOOT - top, ENAMEL),
             box(0, top, WIDTH, layout["panel"]["wood"], DARK),
             *marks, *(face_control(c) for c in controls if c["surface"] == "upper")]
    save(options.output, "face-ink", svg(PANEL_FOOT - top, marks, top), 6216)
    save(options.output, "layout-proof", svg(HEIGHT - top, [*upper, *bay(controls, {"keys", "wheels"}, "keys", key_shapes)], top), 3840)
    for name, surfaces in [
        ("global", {"global", "wheels"}),
        ("lfo", {"lfo", "wheels"}),
        ("macro", {"keys", "macro"}),
        ("arp", {"arp"}),
        ("exp", {"exp", "wheels"}),
        ("fx", {"fx"}),
        ("fx-pins", {"fx", "fx_pins"}),
        ("fx-browser", {"fx_browser"}),
        ("preset-edit", {"preset_edit"}),
        ("settings", {"settings"}),
        ("settings-submenu", {"settings_submenu"}),
        ("parameter-menu", {"parameter_menu"}),
        ("modulation", {"modulation_overlay"}),
        ("notices", {"notices"}),
        ("standalone-settings", {"standalone_settings"}),
    ]:
        save(options.output, f"layout-{name}", svg(HEIGHT - PANEL_FOOT, bay(controls, surfaces, name, key_shapes), PANEL_FOOT), 2500)
    for midi, name in [(False, "presets"), (True, "midi-list")]:
        drawing = preset_bay(controls, options.output, key_shapes, midi)
        save(options.output, f"layout-{name}", svg(HEIGHT - PANEL_FOOT, drawing, PANEL_FOOT), 2500)
    standalone = [box(0, top, WIDTH, layout["panel"]["wood"], DARK), *marks[:4]]
    for c in controls:
        if c["surface"] != "standalone":
            continue
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        standalone.extend([
            box(x0, y0, x1 - x0, y1 - y0, "#211b15", EDGE, 4),
            text(x, y, c["label"], 16, AMBER),
        ])
    save(options.output, "layout-standalone", svg(layout["panel"]["wood"], standalone, top), 2500)


if __name__ == "__main__":
    main()
