"""Flat concept proofs and print texture from the checked skin layout and live inventory."""
import argparse
import base64
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path
import subprocess
import tomllib

DESIGN = Path(__file__).resolve().parents[1]
WIDTH = 3108
PANEL_FOOT = 925  # ca72_panel::art::PANEL_H, the origin of the existing lower strip
HEIGHT = 1775
INK = "#f0e3c7"
AMBER = "#e9a132"
EDGE = "#879f9f"
ENAMEL = "#3d5466"
DARK = "#26353b"
GRAPHITE = "#263743"
MODULATION = "#92bfd0"
ACTIVE = {"osc1_on", "osc3_on", "ext_on", "filter_mod", "keyboard_control_2",
          "osc_mod", "main_output", "retrigger", "glide_on", "osc2_timed", "osc1_shape_mod"}
RED_SWITCHES = {"osc3_control", "osc_mod", "filter_mod", "keyboard_control_1",
                "keyboard_control_2", "retrigger", "glide_on", "decay_on"}
DOTS = {"rail.name": "preset", "keyboard_range": "range", "standalone.tempo": "tempo"}
SAMPLE = {"global.voices": "8", "global.entropy": "36", "global.width": "65",
          "global.detune": "0", "global.auto": "-3.2", "global.drive": "7.5",
          "global.level": "-0.8", "global.inner": "25", "arp_rate.readout": "1/8",
          "arp_octaves.readout": "2", "arp_gate.readout": "50", "arp_swing.readout": "0",
          "pressure_mod.readout": "25", "pressure_filter.readout": "18", "timbre_mod.readout": "-12",
          "timbre_filter.readout": "40", "velocity_curve.readout": "10", "velocity_floor.readout": "0"}
MACRO_NAMES = ("CUTOFF", "DETUNE", "CONTOUR", "DRIVE", "WIDTH", "GLIDE")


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


def stock_art(directory, name, x, y, w, h):
    png = (directory / "native-art" / f"{name}.png").read_bytes()
    data = base64.b64encode(png).decode()
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
            f'preserveAspectRatio="none" href="data:image/png;base64,{data}"/>')


def dot_dimensions(name, w, h):
    if name == "range":
        return w * .49, h * .67
    return w - 14, h - 8


def dot_vertical_offset(name):
    # Bright range glyphs occupy fewer descender rows than the surrounding dot field.
    return 2 if name == "range" else 0


def display_art(directory, control):
    x0, y0, x1, y1 = control["hit"]
    w, h = x1 - x0, y1 - y0
    identifier = control["id"]
    if identifier in DOTS:
        name = DOTS[identifier]
        art_w, art_h = dot_dimensions(name, w, h)
        return stock_art(directory, f"display-{name}", x0 + (w - art_w) / 2,
                         y0 + (h - art_h) / 2 + dot_vertical_offset(name), art_w, art_h)
    if identifier in SAMPLE:
        value = SAMPLE[identifier].replace("/", "-")
        return stock_art(directory, f"digits-{value}", x0 + 6, y0 + 4, w - 12, h - 8)
    return ""


def grip_marks(x=3062, y=1744):
    return [line(x + i, y + 16, x + 24, y - 8 + i, 5, EDGE) for i in (0, 8, 16)]


def velocity_label():
    return text(91, 1370, "VELOCITY", 23, MODULATION)


def performance_label(control):
    return control["label"].split(" (")[0].replace("MODULATION", "MOD")


def wheel_label(control):
    return text(control["pos"][0], control["hit"][3] + 13, performance_label(control), 23)


def quality_art(output, control, state):
    x, y = control["pos"]
    return stock_art(output, f"quality-{state}", x - 43, y - 43, 86, 86)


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
        feedback = width == 3 and (x1 >= 1285 and y1 >= 650 or (x1, y1) == (3008, 110))
        if (x1, y1) in {(1509, 652), (2175, 360)} or feedback:
            route = MODULATION
        mark = line(x1, y1 + face_top, x2, y2 + face_top, width, route)
        if feedback and abs(x1-x2) + abs(y1-y2) > 35:
            mark = mark.replace("/>", ' stroke-dasharray="12 8"/>')
        marks.append(mark)
    for caption in layout["text"]:
        x, y = caption["at"]
        title = caption["text"]
        size = caption["size"]
        marks.append(text(x, y + face_top, title, size, AMBER if size in {22, 25, 29} else INK))
    for c in controls:
        if c["surface"] != "upper" or c["kind"] not in {"knob", "selector"}:
            continue
        x, y = c["pos"]
        radius = (c["hit"][2] - c["hit"][0]) * .41 + 7
        if c["kind"] == "selector":
            prefix = f"{c['param'][0]}:"
            ticks = sum(state.startswith(prefix) for state in c["states"])
        else:
            ticks = 11
        for i in range(ticks):
            fraction = i / (ticks - 1)
            angle = radians(-102 + 204 * fraction)
            dx, dy = sin(angle), cos(angle)
            a = radius
            b = radius + (6 if i in {0, ticks // 2, ticks - 1} else 3)
            marks.append(line(x + dx * a, y - dy * a, x + dx * b, y - dy * b, 2.5, INK))
    return marks


def face_control(c, artwork=None):
    x, y = c["pos"]
    x0, y0, x1, y1 = c["hit"]
    w, h = x1 - x0, y1 - y0
    kind = c["kind"]
    if kind in {"knob", "selector"}:
        r = min(w, h) * .40
        return dot(x, y, r, GRAPHITE, "#9caaa9") + line(x, y - r * .8, x, y - r * .36, 4, INK)
    if c["id"] == "quality_indicator" and artwork:
        return box(x - 54, y - 45, 108, 90, "#201e18", EDGE, 6) + quality_art(artwork, c, "hi")
    if kind == "lamp":
        r = min(w, h) * .32
        colour = "#a34f3a" if c["id"] == "power_lamp" else "#674735"
        return dot(x, y, r + 4, "#9caaa9") + dot(x, y, r, colour)
    if kind == "jack":
        r = min(w, h) * .4
        return dot(x, y, r, "#9caaa9") + dot(x, y, r * .6, "#111717")
    if kind == "toggle" or c["id"] == "power":
        return box(x - w * .37, y - h * .36, w * .74, h * .72, GRAPHITE, EDGE, 4) + line(x, y + 10, x + 8, y - 19, 10, INK)
    if kind == "button" and c["surface"] == "upper":
        return box(x - 30, y - 12, 60, 24, AMBER if c["id"] in ACTIVE else "#473c2b", EDGE, 3)
    if kind == "switch":
        active = c["id"] in ACTIVE
        if w > h:
            a, b = x + w * (.2 if active else -.2), y
        else:
            a, b = x, y + h * (.2 if active else -.2)
        light = ("#c97258" if c["id"] in RED_SWITCHES else AMBER) if active else "#46403a"
        return (box(x - w * .40, y - h * .4, w * .8, h * .8, GRAPHITE, EDGE, 5)
                + dot(a, b, min(w, h) * .12, light))
    return box(x - w * .4, y - h * .4, w * .8, h * .8, GRAPHITE, EDGE, 5) + line(x - w * .2, y - 1, x + w * .2, y - 1, 2, INK)


def rail(controls, selected, artwork):
    marks = [box(24, 944, 3060, 72, DARK, EDGE, 5)]
    for c in controls:
        if c["surface"] != "rail":
            continue
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w = x1 - x0
        if c["id"] == "rail.name":
            marks.extend([box(x0, y0, w, y1 - y0, "#211b15", "#7f7969", 5),
                          display_art(artwork, c)])
            continue
        word = c["id"].split(".")[1].upper()
        word = {"PREV": "‹", "NEXT": "›", "STAR": "★", "SETTINGS": "⚙"}.get(word, word)
        fill = "#796342" if c["id"] == f"rail.{selected}" else "#35454b"
        marks.extend([box(x0, y0, w, y1 - y0, fill, EDGE, 5), text(x, y, word, 19)])
    return marks


def bay_parts(controls, surfaces, key_shapes, artwork):
    marks = []
    last_keys = []
    if "wheels" in surfaces:
        marks.append(velocity_label())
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
            value = display_art(artwork, c)
            if c["id"].endswith(".scope"):
                samples = [f"{x0+18+i*(w-36)/64:.1f},{y+sin(i/64*12.57)*h*.23:.1f}" for i in range(65)]
                marks.append(f'<polyline points="{" ".join(samples)}" fill="none" stroke="{MODULATION}" stroke-width="3.5"/>')
                value = text(x0 + 24, y0 + 26, f"LFO {c['id'][3]}", 28, MODULATION, left=True)
            elif c["id"].endswith(".modulates"):
                value = text(x, y, "CUTOFF" if c["id"].startswith("lfo1") else "UNASSIGNED", 25, AMBER)
            elif c["id"].startswith("fx.slot") and c["id"].endswith(".name"):
                name = ("HALL", "DELAY", "CHORUS", "LIMITER")[int(c["id"].split(".")[1][-1]) - 1]
                value = text(x, y, name, 26, AMBER)
            elif c["surface"] == "macro":
                index = int(c["id"][5]) - 1
                value = text(x, y, MACRO_NAMES[index], 22, AMBER)
            elif c["surface"] == "fx_pins":
                value = text(x, y, ("MIX", "TIME", "TONE", "LEVEL")[int(c["id"].split(".")[2][-1])-1], 20, AMBER)
            marks.append(value or text(x, y, c["label"], min(26, 1.5 * w / max(2, len(c["label"]))), AMBER))
        elif kind in {"button", "tab", "row"}:
            label = {"octave_up": "+", "octave_down": "−"}.get(c["id"], c["label"])
            if c["surface"] == "lfo":
                label = {"polarity": "BI / UNI", "on": "ON", "mono": "MONO", "timed": "SYNC"}[c["id"].split("_")[-1]]
            if c["id"].startswith("fx.slot") and c["id"].endswith(".menu"):
                label = "▾"
            marks.append(box(x0, y0, w, h, DARK, EDGE, 4))
            marks.append(text((x0 + x1) / 2, (y0 + y1) / 2, label, min(27, 1.65 * w / max(2, len(label)))))
        elif kind == "wheel":
            marks.extend([box(x0, y0, w, h, GRAPHITE, EDGE, 6),
                          line(x0 + 15, y, x1 - 15, y, 5, AMBER),
                          wheel_label(c)])
        else:
            marks.append(face_control(c))
            if c["surface"] == "lfo" and c["id"].endswith("_mode"):
                marks.append(text(x, y0 - 22, "MODE · FREE", 24))
            elif c["surface"] == "lfo" and c["id"].endswith("_level"):
                marks.append(text(x, y1 + 16, "OUT", 22))
            elif kind not in {"lamp", "jack", "button"} and c["surface"] not in {"macro", "fx_pins"}:
                if c["surface"] == "lfo":
                    label = c["id"].split("_", 1)[-1].upper()
                else:
                    label = performance_label(c)
                if c["surface"] == "exp":
                    label = {"pressure_mod": "PRESSURE MOD", "pressure_filter": "PRESSURE CUTOFF",
                             "timbre_mod": "TIMBRE MOD", "timbre_filter": "TIMBRE CUTOFF",
                             "velocity_curve": "VELOCITY CURVE", "velocity_floor": "VELOCITY FLOOR"}[c["id"]]
                size = 25 if c["surface"] in {"wheels", "exp"} else min(26, 2.1 * w / max(2, len(label)))
                marks.append(text(x, y1 + 15, label, size))
    return [*marks, *last_keys]


def bay(controls, surfaces, selected, key_shapes, artwork):
    marks = [box(26, 1045, 3056, 706, ENAMEL, EDGE, 7), *rail(controls, selected.split("-")[0], artwork)]
    depth = {"arp": 265, "fx": 170, "fx-pins": 370}.get(selected)
    if depth:
        marks.extend(bay_parts(controls, {"keys", "wheels"}, key_shapes, artwork))
        marks.extend([box(369, 1041, 2711, depth, "#314a52", EDGE, 6),
                      line(386, 1100, 3059, 1100)])
        if selected == "arp":
            marks.extend([text(552, 1075, "ARP CONTROL", 26),
                          text(1112, 1075, "DIRECTION", 26),
                          text(2268, 1075, "TIMING", 26)])
        else:
            marks.append(text(402, 1069, "EFFECTS", 26, left=True))
    marks.extend(bay_parts(controls, surfaces, key_shapes, artwork))
    return marks


def preset_bay(controls, output, key_shapes, midi=False, with_status=True):
    """Use the existing browser window geometry with theme print and example rows."""
    source = json.loads((output / "source-layout/page-presets.json").read_text())
    windows = {c["param"]: c for c in source["controls"] if c.get("role") == "preset"}
    marks = [box(26, 1045, 3056, 706, "#314a52", EDGE, 7), *rail(controls, "presets", output)]
    examples = {
        "tags": ["FACTORY", "BASS", "LEAD", "PERCUSSIVE", "SEQUENCE"],
        "list": ["CARRIER TONE", "NIGHT WATCH", "CONTROL CHECK", "SHIFT LOG"],
        "status": ["NIGHT WATCH", "YOURS  /  PAD", "SAVED"],
    }
    if midi:
        examples["list"] = [("PARAMETER", "CONTROLLER", "ACTION"),
                            ("Cutoff", "CC 74 · Brightness", "REMOVE"),
                            ("Volume", "CC 7 · Channel volume", "REMOVE"),
                            ("Tune", "Unassigned", "LEARN"),
                            ("Mod Mix", "Waiting for a MIDI message", "CANCEL")]
    for role, entries in examples.items():
        if role == "status" and not with_status:
            continue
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
            if role == "list" and midi:
                for dx, entry in zip((36, 580, 1190), value, strict=True):
                    marks.append(text(x0 + dx, y, entry, 29, AMBER if i == 0 else INK, left=True))
            elif role == "list":
                marks.extend([text(x0 + 42, y, "★" if i == 1 else "☆", 26, AMBER),
                              text(x0 + 91, y, value, 29, AMBER, left=True),
                              text(x0 + 1115, y, ("BASS", "PAD", "SEQUENCE", "LEAD")[i], 26, left=True)])
            else:
                marks.append(text(x0 + 31, y, value, 29, AMBER, left=True))
    available = controls if with_status else [c for c in controls if c["id"] != "presets.update"]
    marks.extend(bay_parts(available, {"presets"}, key_shapes, output))
    return marks


def hero_ink(layout, controls, output):
    """Write the same caption geometry used by both the proof and the Cycles shader."""
    top = drawing_top(layout)
    ink = print_layers(layout, controls)
    ink.extend([line(30, PANEL_FOOT + 1, WIDTH - 30, PANEL_FOOT + 1, 4),
                line(30, 1034, WIDTH - 30, 1034, 3),
                text(110, 1078, "PERFORMANCE", 22), velocity_label()])
    for c in controls:
        x, y = c["pos"]
        if c["surface"] == "rail" and c["id"] != "rail.name":
            word = c["id"].split(".")[1].upper()
            ink.append(text(x, y + 43, word, min(19, (c["hit"][2] - c["hit"][0]) / 5)))
        if c["surface"] == "wheels":
            if c["kind"] == "wheel":
                ink.append(wheel_label(c))
            elif c["kind"] in {"toggle", "switch"}:
                label = performance_label(c)
                ink.append(text(x, c["hit"][3] + 17, label, 20))
    captions = [mark for mark in ink if mark.startswith("<text")]
    cut_edges = []
    for caption in captions:
        shadow = caption.replace("fill=", 'stroke-width="2.4" stroke="#18262d" fill=')
        rim = caption.replace("fill=", 'stroke-width="1.0" stroke="#938c78" fill=')
        cut_edges.extend([f'<g transform="translate(0 -1.8)">{shadow}</g>',
                          f'<g transform="translate(0 1.1)">{rim}</g>'])
    save(output, "hero-ink", svg(HEIGHT - top, [*cut_edges, *ink], top), 6216)
    save(output, "hero-engraving", svg(HEIGHT - top, captions, top), 6216)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    layout, controls = inputs()
    top = drawing_top(layout)
    key_shapes = white_key_shapes(options.output)
    marks = print_layers(layout, controls)
    hero_ink(layout, controls, options.output)
    upper = [box(0, top, WIDTH, PANEL_FOOT - top, ENAMEL),
             box(0, top, WIDTH, layout["panel"]["wood"], DARK),
             *marks, *(face_control(c, options.output) for c in controls if c["surface"] == "upper")]
    save(options.output, "face-ink", svg(PANEL_FOOT - top, marks, top), 6216)
    save(options.output, "layout-proof", svg(HEIGHT - top, [*upper, *bay(controls, {"keys", "wheels"}, "keys", key_shapes, options.output), *grip_marks()], top), 3840)
    for name, surfaces in [
        ("global", {"global", "wheels"}),
        ("lfo", {"lfo", "wheels"}),
        ("macro", {"keys", "macro"}),
        ("arp", {"arp"}),
        ("exp", {"exp", "wheels"}),
        ("fx", {"fx"}),
        ("fx-pins", {"fx", "fx_pins"}),
    ]:
        save(options.output, f"layout-{name}", svg(HEIGHT - PANEL_FOOT, bay(controls, surfaces, name, key_shapes, options.output), PANEL_FOOT), 3840)
    for midi, name in [(False, "presets"), (True, "midi-list")]:
        drawing = preset_bay(controls, options.output, key_shapes, midi)
        save(options.output, f"layout-{name}", svg(HEIGHT - PANEL_FOOT, drawing, PANEL_FOOT), 3840)
    import overlays

    output = options.output
    full = [*upper, *bay(controls, {"keys", "wheels"}, "keys", key_shapes, output), *grip_marks()]
    lfo = [*upper, *bay(controls, {"lfo", "wheels"}, "lfo", key_shapes, output)]
    fx = [*upper, *bay(controls, {"fx", "fx_pins"}, "fx-pins", key_shapes, output)]
    presets = [*upper, *preset_bay(controls, output, key_shapes, with_status=False)]
    by_id = {c["id"]: c for c in controls}
    for name, background, overlay in [
        ("settings", full, overlays.settings()), ("settings-submenu", full, overlays.mpe_settings()),
        ("quality-menu", full, overlays.quality_menu()),
        ("update-notice", presets, overlays.update_notice()),
        ("wheel-source", full, overlays.wheel_settings()), ("window-size", full, overlays.window_settings()),
        ("parameter-menu", full, overlays.cutoff_menu()), ("waveform-menu", full, overlays.waveform()),
        ("modulation", lfo, overlays.modulation(by_id)),
        ("fx-browser", fx, overlays.fx_browser()), ("fx-parameters", fx, overlays.fx_browser(parameters=True)),
        ("preset-edit", presets, overlays.preset_edit()), ("preset-delete", presets, overlays.preset_edit(delete=True)),
        ("notices", full, overlays.release_notes()), ("standalone-error", full, overlays.audio_error()),
        ("standalone-settings", full, overlays.audio_dialog()),
    ]:
        save(output, f"layout-{name}", svg(HEIGHT - top, [*background, *overlay], top), 3840)
    save(output, "layout-collapsed", svg(1026 - top, [*upper, *rail(controls, "panel", output), *grip_marks(3062, 990)], top), 3840)
    quality = [box(0, 0, WIDTH, 375, ENAMEL)]
    for x, state in [(705, "lo"), (1554, "hi"), (2403, "ultra")]:
        quality.extend([
            box(x - 176, 34, 352, 266, DARK, EDGE, 9),
            stock_art(output, f"quality-{state}", x - 102, 52, 204, 204),
            text(x, 272, state.upper(), 35),
        ])
    save(output, "quality-states", svg(375, quality), 3840)
    standalone = [box(0, top, WIDTH, layout["panel"]["wood"], DARK), *marks[:4]]
    for c in controls:
        if c["surface"] != "standalone":
            continue
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        standalone.extend([
            box(x0, y0, x1 - x0, y1 - y0, "#211b15", EDGE, 4),
            display_art(options.output, c) or text(x, y, c["label"], 22, AMBER),
        ])
    save(options.output, "layout-standalone", svg(layout["panel"]["wood"], standalone, top), 3840)
    default = output / "default"
    default.mkdir(exist_ok=True)
    for path in sorted(output.glob("layout-*.svg")):
        subprocess.run(["rsvg-convert", "-w", "1380", "-o", str(default / f"{path.stem}.png"), str(path)], check=True)


if __name__ == "__main__":
    main()
