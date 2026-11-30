"""Draw the Atomic Utility ’58 SVG concept from the placement draft.

Run from any directory with Python 3.11+. Without arguments, write the expanded
Global view to stdout. Pass a surface name to draw that surface below the rail.
"""
import argparse
from base64 import b64encode
from contextlib import redirect_stdout
from html import escape
from pathlib import Path
import sys
import tomllib

from upper_layout import (
    BAYS, FACE_LEGENDS, HEADER_CENTRE, HEADER_SIZE, KEY_CAP, KEY_RECESS, legend, meter_marks,
)

DESIGN = Path(__file__).resolve().parent
WIDTH = 3108
HEIGHT = 1860
INK = "#282f35"
CREAM = "#fff3cf"
TEAL = "#12646d"
DARK = "#373534"

with (DESIGN / "controls.toml").open("rb") as source:
    CONTROLS = tomllib.load(source)["controls"]
with (DESIGN / "preview-fixtures.toml").open("rb") as source:
    CONTROLS.extend(tomllib.load(source)["controls"])


def caption(x, y, label, size=24, color=INK, anchor="middle"):
    # URW Gothic Demi's cap ink bounds are -752..13 per 1000 em.
    baseline = y + size * .3695
    return (f'<text x="{x}" y="{baseline:g}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(label)}</text>')


def rect(x, y, width, height, color, radius=8, stroke="none"):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{color}" stroke="{stroke}" stroke-width="3"/>'
    )


def circle(x, y, r, color, stroke="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="3"/>'


def resize_handle(right, bottom, width, height):
    body = rect(right - width, bottom - height, width, height, DARK, 5)
    for offset in (9, 16, 23):
        body += (f'<path d="M{right-offset} {bottom-5} l{offset-5} {-offset+5}" '
                 f'stroke="{CREAM}" stroke-width="2.5"/>')
    return body


def meter(x, y, width, height):
    left, top = x - width / 2, y - height / 2
    pivot, ticks, headroom, tip = meter_marks(x, y, width, height)

    def line(points, colour, weight):
        pairs = " ".join(f"{u},{v}" for u, v in points)
        return f'<polyline points="{pairs}" fill="none" stroke="{colour}" stroke-width="{weight}"/>'

    return (
        rect(left, top, width, height, "#adadab", 14, INK)
        + rect(left + 7, top + 7, width - 14, height - 14, "#e7d29b", 11, "#9b8662")
        + "".join(line(tick, INK, 2) for tick in ticks)
        + line(headroom, "#9f3c30", 4)
        + line((pivot, tip), INK, 3)
        + circle(*pivot, 4, INK)
    )


def stock_image(path, x, y, w, h, circular=False):
    png = b64encode(path.read_bytes()).decode("ascii")
    clip = ' clip-path="url(#quality-glass)"' if circular else ""
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
            f'href="data:image/png;base64,{png}"{clip}/>')


def control(c, dy=0, stock_art=None):
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    title = f'<title>{escape(c["id"])} • {escape(c["label"])}</title>'
    y, t, b = y + dy, t + dy, b + dy
    width, height = r - l, b - t
    kind = c["kind"]
    identifier = c["id"]
    surface = c["surface"]
    label = c["label"].upper()
    upper = surface == "upper"
    if kind in {"knob", "selector"}:
        radius = min(width, height) * .38
        body = circle(x, y, radius, DARK, "#201e1b")
        for index in range(12):
            body += (
                f'<path d="M{x} {y-radius+3} v7" stroke="#6d6051" stroke-width="3" '
                f'transform="rotate({index*30} {x} {y})"/>'
            )
        body += f'<path d="M{x} {y-radius+9} v{radius*.37}" stroke="{CREAM}" stroke-width="7" stroke-linecap="round"/>'
        if not upper:
            body += caption(x, b + 19, label.split(" ", 2)[2] if surface == "lfo" else label, 23)
    elif kind == "meter":
        body = meter(x, y, width, height)
    elif identifier == "quality_indicator":
        body = circle(x, y, 47, INK, "#aead9e")
        if stock_art is not None:
            body += stock_image(stock_art / "quality-hi.png", x - 48, y - 48, 96, 96, circular=True)
    elif kind == "lamp":
        radius = min(width, height) * .44
        body = circle(x, y, radius, INK, "#aead9e") + circle(x, y, radius * .62, "#59433a")
        if stock_art is not None and (identifier.startswith("pilot.stage") or identifier == "power_lamp"):
            body += circle(x, y, radius * .62, "url(#pilot-lit)")
        if surface == "wheels":
            body += caption(x, b + 12, label, 17)
    elif kind == "jack":
        radius = min(width, height) * .40
        body = circle(x, y, radius, "#adadab", INK) + circle(x, y, radius * .58, INK)
        if identifier == "velocity_jack":
            body += caption(x + 22, t - 9, "VELOCITY", 21)
        elif not upper:
            label = "OUT" if surface == "macro" else "LEVEL" if surface == "lfo" else label
            body += caption(x, b + 16, label, 22)
    elif kind in {"black_key", "white_key"}:
        body = rect(l, t, width, height, "#191917" if kind == "black_key" else CREAM, 4, "#807760")
    elif kind in {"display", "row"}:
        body = rect(l, t, width, height, "#192c30", 8, "#a5a79a")
        dot_matrix = {
            "rail.name": ("dot-matrix", 600, 46), "keyboard_range": ("key-range", 189, 29),
            "exp.input": ("input", 190, 37), "exp.last": ("last", 190, 37),
            "exp.modulates": ("modulates", 270, 39),
            "standalone.tempo": ("tempo", 234, 46),
        }
        if surface == "lfo" and identifier.endswith(".modulates"):
            dot_matrix[identifier] = ("modulates", 270, 39)
        if surface == "macro":
            dot_matrix[identifier] = ("macro-name", 138, 24)
        segments = {
            "arp_rate.readout": "sixteen", "arp_octaves.readout": "one",
            "arp_gate.readout": "fifty", "arp_swing.readout": "zero",
            "pressure_mod.readout": "half", "pressure_filter.readout": "zero",
            "timbre_mod.readout": "half", "timbre_filter.readout": "zero",
            "velocity_curve.readout": "one", "velocity_floor.readout": "zero",
            "global.auto": "on", "global.detune": "zero", "global.drive": "zero",
            "global.entropy": "zero", "global.inner": "zero", "global.level": "hundred",
            "global.voices": "four", "global.width": "fifty",
        }
        if stock_art is not None and identifier in dot_matrix:
            name, sample_w, sample_h = dot_matrix[identifier]
            body += stock_image(stock_art / f"{name}.png", x - sample_w / 2, y - sample_h / 2, sample_w, sample_h)
        elif stock_art is not None and identifier in segments:
            three = surface in {"arp", "global"}
            glass_width = 154 if three else 198
            sample_w = min(width - 10, (height - 8) * glass_width / 84)
            sample_h = sample_w * 84 / glass_width
            name = f"{'three' if three else 'seven'}-{segments[identifier]}.png"
            body += stock_image(stock_art / name, x - sample_w / 2, y - sample_h / 2, sample_w, sample_h)
            if identifier == "global.auto":
                body += caption(x, b + 13, label, 18)
        else:
            label = {"rail.name": "PRESET NAME", "keyboard_range": "KEY RANGE"}.get(identifier, label)
            body += caption(x, y, label, min(23, (width - 12) / (len(label) * .61)), "#ffbe67")
    elif kind == "wheel":
        body = rect(l + 4, t + 4, width - 8, height - 8, DARK)
        body += caption(x, b + 14, "MOD" if identifier == "mod_wheel" else label, 20)
    elif kind == "grip":
        body = resize_handle(r - 32, b - 30, 52, 27)
    elif identifier == "quality":
        body = circle(x, y, 23, "#adadab", INK) + circle(x, y, 16, INK)
        body += circle(x, y, 10, "#d6d0b7", "#666662")
    elif upper and kind == "button":
        w, h = KEY_RECESS
        body = rect(x - w / 2, y - h / 2, w, h, "#201e1b", 5)
        w, h = KEY_CAP
        body += rect(x - w / 2, y - h / 2, w, h, DARK, 4)
    elif upper and kind in {"switch", "toggle"}:
        w, h = width * .75, height * .75
        body = rect(x - w / 2, y - h / 2, w, h, "#adadab", 6, INK)
        body += rect(x - w * .36, y - h * .38, w * .72, h * .76, DARK, 4)
    else:
        shortcuts = {
            "octave_down": "−", "octave_up": "+", "note_priority": "PRIORITY",
            "standalone.typing": "TYPE", "rail.settings": "SETUP",
        }
        label = shortcuts.get(identifier, label)
        if surface == "lfo" and identifier.startswith("lfo") and "_" in identifier:
            label = label.split(" ", 2)[2].split(" (")[0]
        if identifier.endswith(".menu") and surface == "fx_pins":
            label = "⋯"
        pad = 2 if width < 110 else 4
        body = rect(l + pad, t + pad, width - pad * 2, height - pad * 2, DARK)
        if identifier in {"note_priority", "retrigger", "glide_on", "decay_on"}:
            body += caption(l - 13, y, label, 21, INK, "end")
        elif not upper:
            cap = 19 if surface == "presets" and kind == "tab" else 22
            size = min(cap, (width - 2 * pad - 10) / (len(label) * .64))
            body += caption((l + r) / 2, y, label, size, CREAM)
    if upper and not identifier.startswith("pilot.stage"):
        lx, ly, label, size = legend(c)
        body += caption(lx, ly, label, size, CREAM if kind == "button" else INK)
    return f'<g id="{escape(c["id"])}">{title}{body}</g>'


def draw(surface, stock_art=None):
    rail = [c for c in CONTROLS if c["surface"] == "rail"]
    lower = [c for c in CONTROLS if c["surface"] == surface]
    if surface not in {"compact", "upper"} and not lower:
        raise SystemExit(f"Unknown surface: {surface}")
    height = HEIGHT
    if surface == "upper":
        height = 1010
    elif surface in {"compact", "rail"}:
        height = 1106
    art = (DESIGN / "skin-pack/art/panel.svg").read_text(encoding="utf-8")
    print(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
          f'width="{WIDTH}" height="{height}" font-family="URW Gothic, Arial, Liberation Sans, sans-serif" font-weight="700">')
    print('<title>Atomic Utility ’58 • CA-72 placement draft</title>')
    # Stock art backs its fixed light print with teal. The concept uses dark ink on warm enamel.
    art = art.replace('stroke-width="14"', 'stroke-width="4"')
    inset = "".join(rect(left + 10, 249, right - left - 20, 566, "#eee3bd", 10)
                    for left, right, _ in BAYS)
    art = art.replace('  <rect id="setup-field"', inset + '\n  <rect id="setup-field"')
    art = art.replace('id="setup-field" x="56" y="824" width="2996" height="178" rx="13" fill="#133f46"',
                      'id="setup-field" x="56" y="824" width="2996" height="178" rx="13" fill="#e0d3aa"')
    quality = next(c for c in CONTROLS if c["id"] == "quality_indicator")
    print('<defs><clipPath id="quality-glass">' + circle(*quality["pos"], 47, "white")
          + '</clipPath><radialGradient id="pilot-lit">'
          '<stop offset="0" stop-color="#fff2bc"/><stop offset=".45" stop-color="#ffae42"/>'
          '<stop offset="1" stop-color="#75331d"/></radialGradient></defs>')
    print(art[art.index(">") + 1:art.rindex("</svg>")])
    for x, y, size, label, role in FACE_LEGENDS:
        print(caption(x, y, label, size, {"teal": TEAL, "ink": INK, "red": "#75473c"}[role]))
    for left, right, title in BAYS:
        print(caption((left + right) / 2, HEADER_CENTRE, title, HEADER_SIZE, CREAM))
    for c in CONTROLS:
        if c["surface"] == "upper":
            print(control(c, stock_art=stock_art))
    if surface != "upper":
        print(rect(0, 1010, WIDTH, 96, "#133f46", 0))
        for c in rail:
            print(control(c, stock_art=stock_art))
    if surface == "compact":
        print(resize_handle(3098, 1097, 28, 27))
    elif surface not in {"upper", "rail"}:
        print(rect(0, 1106, WIDTH, height - 1106, "#e0d3aa", 0))
        print(rect(24, 1125, WIDTH - 48, height - 1125 - 22, "#eee3bd", 16, TEAL))
        print(caption(52, 1145, surface.replace("_", " ").upper(), 28, TEAL, "start"))
        # The browser uses drawer-local coordinates. Standalone transport uses cabinet coordinates.
        dy = 1134 if surface == "presets" else 0
        if surface in {"global", "keys", "lfo", "exp", "arp"}:
            lower += [c for c in CONTROLS if c["surface"] == "wheels"]
        if surface in {"fx", "fx_pins"}:
            lower += [c for c in CONTROLS if c["surface"] == ("fx" if surface == "fx_pins" else "fx_pins")]
        lower.sort(key=lambda c: c["kind"] == "black_key")
        for c in lower:
            print(control(c, dy, stock_art))

    print("</svg>")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("surface", nargs="?", default="global")
    parser.add_argument("--export-dir", type=Path, help="Write compact, expanded and every surface SVG.")
    parser.add_argument("--stock-art", type=Path, help="Embed CA-72 display and QUALITY PNGs from this directory.")
    args = parser.parse_args()
    if args.export_dir is None:
        draw(args.surface, args.stock_art)
    else:
        args.export_dir.mkdir(parents=True, exist_ok=True)
        surfaces = {c["surface"] for c in CONTROLS} | {"compact"}
        for surface in sorted(surfaces):
            name = "expanded" if surface == "global" else surface
            with (args.export_dir / f"{name}.svg").open("w", encoding="utf-8", newline="\n") as proof:
                with redirect_stdout(proof):
                    draw(surface, args.stock_art)
