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
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'text-anchor="{anchor}" dominant-baseline="central">{escape(label)}</text>'
    )


def rect(x, y, width, height, color, radius=8, stroke="none"):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{color}" stroke="{stroke}" stroke-width="3"/>'
    )


def circle(x, y, r, color, stroke="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="3"/>'


def meter(x, y, width, height):
    half = width / 2
    top = y - height / 2
    return (
        rect(x - half, top, width, height, "#adadab", 14, INK)
        + rect(x - half + 9, top + 9, width - 18, height - 18, CREAM)
        + f'<path d="M{x-half*.72} {y+height*.04} Q{x} {y-height*.62} {x+half*.72} {y+height*.04}" '
        f'fill="none" stroke="{INK}" stroke-width="3"/>'
        + f'<path d="M{x+half*.42} {y-height*.1} Q{x+half*.60} {y-height*.05} {x+half*.72} {y+height*.04}" '
        'fill="none" stroke="#9f3c30" stroke-width="5"/>'
        + f'<path d="M{x} {y+height*.30} L{x-half*.25} {y-height*.20}" stroke="{INK}" stroke-width="4"/>'
        + circle(x, y + height * .30, 5, INK)
    )


def stock_image(path, x, y, w, h):
    png = b64encode(path.read_bytes()).decode("ascii")
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
            f'href="data:image/png;base64,{png}"/>')


def control(c, dy=0, stock_art=None):
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    title = f'<title>{escape(c["id"])} • {escape(c["label"])}</title>'
    y, t, b = y + dy, t + dy, b + dy
    width, height = r - l, b - t
    kind = c["kind"]
    label = {"mod_mix": "MOD MIX", "osc_mod": "OSC MOD"}.get(c["id"], c["label"])
    if kind in {"knob", "selector"}:
        radius = min(width, height) * .38
        body = circle(x, y, radius, DARK, "#201e1b")
        for index in range(12):
            body += (
                f'<path d="M{x} {y-radius+3} v7" stroke="#6d6051" stroke-width="3" '
                f'transform="rotate({index*30} {x} {y})"/>'
            )
        body += f'<path d="M{x} {y-radius+9} v{radius*.37}" stroke="{CREAM}" stroke-width="7" stroke-linecap="round"/>'
        if c["id"] == "feedback":
            body += caption(x + 86, y, label, anchor="start")
        else:
            caption_x, caption_y = (318, 670) if c["id"] == "osc3_range" else (
                x, t - 19 if kind == "selector" else b + 12
            )
            body += caption(caption_x, caption_y, label, 28)
    elif kind == "meter":
        body = meter(x, y, width, height) + caption(x, b + 12, label, 21)
    elif c["id"] == "quality_indicator" and stock_art is not None:
        body = stock_image(stock_art / "quality-hi.png", l, t, width, height)
        body += caption(x, b + 12, "QUALITY · HI", 24)
    elif kind == "lamp":
        radius = min(width, height) * .44
        body = circle(x, y, radius, INK, "#aead9e") + circle(x, y, radius * .62, "#80512c")
        if not c["id"].startswith("pilot."):
            body += caption(x, b + 12, label, 21)
    elif kind == "jack":
        body = circle(x, y, width * .40, "#adadab", INK) + circle(x, y, width * .23, INK)
        body += caption(x, b + 13, label, 21)
    elif kind in {"black_key", "white_key"}:
        body = rect(l, t, width, height, DARK if kind == "black_key" else CREAM, 4, "#807760")
    elif kind in {"display", "row"}:
        body = rect(l, t, width, height, "#192c30", 8, "#a5a79a")
        samples = {
            "rail.name": ("dot-matrix.png", 260, 50),
            "pressure_mod.readout": ("seven-segment.png", 170, 62),
        }
        if stock_art is not None and c["id"] in samples:
            name, sample_w, sample_h = samples[c["id"]]
            body += stock_image(stock_art / name, x - sample_w / 2, y - sample_h / 2, sample_w, sample_h)
        else:
            body += caption(x, y, "PRESET NAME" if c["id"] == "rail.name" else label, 23, "#ffbe67")
    else:
        pad = 4
        body = rect(l + pad, t + pad, width - pad * 2, height - pad * 2, DARK)
        if c["surface"] == "upper" and kind in {"switch", "toggle"}:
            body += rect(x - width * .23, y - height * .34, width * .46, height * .52, "#7a6d58", 5)
            body += caption(x, b + 12, label, 28)
        else:
            body += caption(x, y, label, 22, CREAM)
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
    art = art.replace('id="bay-fields" fill="#133f46"', 'id="bay-fields" fill="#eee3bd"')
    art = art.replace('id="setup-field" x="56" y="824" width="2996" height="178" rx="13" fill="#133f46"',
                      'id="setup-field" x="56" y="824" width="2996" height="178" rx="13" fill="#e0d3aa"')
    print(art[art.index(">") + 1:art.rindex("</svg>")])
    print(caption(1554, 49, "ATOMIC UTILITY ’58", 69, TEAL))
    print(caption(2828, 53, "CA-72", 42, TEAL))
    for x, title in [(439, "01  SOURCES"), (1124, "02  MIXER"), (1756, "03  FILTER"),
                     (2357, "04  AMPLIFIER"), (2840, "05  OUTPUT")]:
        print(caption(x, 175, title, 39, CREAM))
    for y, name in [(335, "OSC 1"), (514, "OSC 2"), (615, "OSC 3")]:
        print(caption(89, y, name, 22, anchor="start"))
    print(caption(1829, 472, "FILTER CONTOUR", 21, TEAL))
    print(caption(2357, 472, "LOUDNESS CONTOUR", 21, TEAL))
    print(caption(2215, 786, "PER-VOICE FEEDBACK RETURN", 26, "#75473c"))
    print(caption(1470, 876, "SETUP", 28, TEAL))
    for c in CONTROLS:
        if c["surface"] == "upper":
            print(control(c, stock_art=stock_art))
    if surface != "upper":
        print(rect(0, 1010, WIDTH, 96, "#133f46", 0))
        for c in rail:
            print(control(c, stock_art=stock_art))
    if surface == "compact":
        print(rect(3068, 1066, 40, 40, "#adadab", 2))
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
        print(rect(3058, 1808, 42, 44, "#adadab", 5, INK))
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
