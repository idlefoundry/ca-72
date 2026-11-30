"""Regenerate the flat placement drawings. Run from the CA-72 root."""
from collections import Counter
from functools import lru_cache
from html import escape
from pathlib import Path
import math
import re
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HOME = Path.home()
INPUT = HOME / "plugin-ui-themes/inputs/inventories/ca-72.toml"
rows = tomllib.loads(INPUT.read_text())["controls"]
by_id = {row["id"]: row for row in rows}
OUT = Path("design/proofs")
W, UPPER, RAIL, FULL = 3108, 925, 1041, 1775
BONE, ORANGE, INK, GLASS, AMBER = "#e7d9c0", "#d66232", "#302521", "#221a17", "#ffad58"

# Use the repo font's outlines to give the same placement in every SVG viewer.
font = TTFont("third_party/urw-gothic/URWGothic-Demi.otf")
glyphs, cmap, units = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm


def n(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def rect(x, y, w, h, fill, radius=0, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{radius}" fill="{fill}" {extra}/>'


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" {extra}/>'


def path(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


@lru_cache
def outline(caption):
    x = 0
    paths = []
    limits = []
    for char in caption:
        pen = SVGPathPen(glyphs)
        bounds = BoundsPen(glyphs)
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(pen)
        glyph.draw(bounds)
        if bounds.bounds:
            x0, y0, x1, y1 = bounds.bounds
            limits.append((x + x0, y0, x + x1, y1))
            paths.append(path(pen.getCommands(), "currentColor", f'transform="translate({n(x)})"'))
        x += glyph.width
    box = tuple(fn(box[i] for box in limits) for i, fn in enumerate((min, min, max, max)))
    return "".join(paths), box


def legend(caption, x, y, size=23, color=INK, align="middle"):
    shapes, (l, b, r, t) = outline(caption)
    scale = float(n(size / units))
    anchor = (l + r) / 2 if align == "middle" else l
    return (f'<g aria-label="{escape(caption)}" color="{color}" '
            f'transform="translate({n(x - anchor * scale)} {n(y + (b + t) * scale / 2)}) '
            f'scale({n(scale)} {n(-scale)})">{shapes}</g>')


def ink_box(caption, x, y, size):
    _, (l, b, r, t) = outline(caption)
    # Match legend()'s serialized scale.
    scale = float(n(size / units))
    half_w = (r - l) * scale / 2
    half_h = (t - b) * scale / 2
    return (x - half_w, y - half_h, x + half_w, y + half_h)


def wrap_group(label, body):
    return f'<g data-layer="{escape(label)}">\n{body}</g>\n'


def save(name, width, height, size, description, *parts):
    logical_h = round(height * size / width)
    document = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{logical_h}" '
        f'viewBox="0 0 {width} {height}" role="img">\n'
        f'<title>{escape(name.replace("-", " ").title())}</title>'
        f'<desc>{escape(description)}</desc>\n'
        + "\n".join(parts) + "\n</svg>\n"
    )
    (OUT / f"{name}.svg").write_text(document)


def body(kind, x, y, w, h):
    if kind in {"knob", "selector"}:
        radius = min(w, h) / 2 - 8
        return (circle(x, y, radius + 10, "#bba58a") +
                circle(x, y, radius, "#392c27") + circle(x, y, radius * .73, "#594439"))
    if kind in {"lamp", "jack"}:
        radius = min(w, h) / 2 - 4
        return (circle(x, y, radius, "#563d30") +
                circle(x, y, radius * .62, "#583021" if kind == "lamp" else "#211714"))
    if kind == "toggle":
        return (rect(x - 23, y - 26, 46, 52, "#472f25", 16) +
                circle(x, y, 12, "#b09580"))
    if kind == "display":
        return rect(x - w / 2, y - h / 2, w, h, GLASS, 8)
    return (rect(x - w / 2, y - h / 2, w, h, "#6a4735", min(h / 3, 12)) +
            rect(x - w / 2 + 4, y - h / 2 + 5, w - 8, h - 10, "#513b31", min(h / 3, 9)))


# Format: (new centre x, new centre y, fixed caption). Snapshots supply a
# provisional source role. Upper target sizes are widened against stock hit rules.
placements = {}
for i, y in enumerate((210, 412, 614), 1):
    placements[f"osc{i}_range"] = (193, y, "RANGE")
    placements[f"osc{i}_waveform"] = (687, y, "WAVEFORM")
    placements[f"osc{i}_shape_mod"] = (687, y + 96, "MOD")
    if i > 1:
        placements[f"osc{i}_frequency"] = (440, y, "FREQ")
        placements[f"osc{i}_timed"] = (193, y + 96, "TIMED")

for ident, title, y in (
    ("osc1", "OSC 1", 184), ("osc2", "OSC 2", 319), ("osc3", "OSC 3", 454),
    ("noise", "NOISE", 589), ("ext", "EXT INPUT", 724),
):
    placements[f"{ident}_volume"] = (1040, y, title)
    placements[f"{ident}_on"] = (1220, y, "ON")

placements.update({
    "osc3_control": (445, 826, "OSC 3 CONTROL"), "noise_type": (839, 644, "NOISE TYPE"),
    "tune": (190, 826, "TUNE"), "glide": (635, 826, "GLIDE"),
    "mod_mix": (852, 826, "MOD MIX"), "osc_mod": (1050, 832, "OSC MOD"),
    "a440": (1240, 832, "A-440"), "overload": (1410, 585, "OVERLOAD"),
    "feedback": (1410, 749, "FEEDBACK"), "cutoff": (1601, 217, "CUTOFF"),
    "emphasis": (1822, 217, "EMPHASIS"), "contour_amount": (2043, 217, "CONTOUR AMOUNT"),
    "filter_mode": (1601, 398, "FILTER MODE"), "filter_poles": (1822, 398, "POLES"),
    "filter_mod": (1601, 590, "FILTER MOD"), "keyboard_control_1": (1822, 590, "KEY CONTROL 1"),
    "keyboard_control_2": (2043, 590, "KEY CONTROL 2"),
    "filter_attack": (1601, 773, "ATTACK"), "filter_decay": (1822, 773, "DECAY"),
    "filter_sustain": (2043, 773, "SUSTAIN"), "loudness_attack": (2257, 567, "ATTACK"),
    "loudness_decay": (2471, 567, "DECAY"), "loudness_sustain": (2371, 753, "SUSTAIN"),
    "volume": (2747, 345, "VOLUME"), "main_output": (2930, 345, "MAIN OUT"),
    "quality": (2645, 810, "QUALITY"), "quality_indicator": (2800, 810, ""),
    "power": (2942, 809, "POWER"), "power_lamp": (3025, 809, ""),
    # Dormant PHONES gets a separate study.
    "phones": (2930, 585, "PHONES"),
})

shell = ("M72 231 C76 104 149 33 335 29 C620 2 780 65 970 68 "
         "C1160 71 1255 22 1472 23 C1681 24 1815 51 2022 68 "
         "C2272 91 2400 48 2672 64 C2909 78 3030 125 3062 263 "
         "C3094 403 3057 545 3076 699 C3095 835 3071 915 2927 918 "
         "C2730 921 2560 902 2330 892 C2114 883 1891 901 1665 893 "
         "C1489 888 1320 906 1131 909 C945 911 819 865 686 882 "
         "C463 913 335 926 202 911 C68 897 52 800 67 657 "
         "C82 505 47 384 72 231 Z")

# The fields are negative relief in the one moulding.
fields = [
    "M115 203 C126 135 226 126 389 136 S782 119 811 195 Q824 328 652 331 H219 Q99 319 115 203 Z",
    "M107 403 C116 335 269 336 385 340 S775 331 815 392 Q832 535 651 535 H221 Q101 526 107 403 Z",
    "M111 610 C119 542 265 542 382 541 S772 533 811 589 Q835 726 647 731 H221 Q102 719 111 610 Z",
    "M957 147 Q981 102 1287 117 C1372 130 1344 292 1367 415 Q1372 748 1291 804 H992 Q937 802 943 637 Z",
    "M1489 224 C1480 120 1577 108 1721 115 C1989 123 2133 108 2150 247 "
    "Q2171 394 2148 615 Q2195 856 2005 859 H1646 Q1483 857 1491 692 Z",
    "M2169 467 Q2198 391 2347 416 Q2513 423 2541 503 Q2588 751 2463 846 "
    "Q2363 880 2214 820 Q2155 719 2169 467 Z",
    "M2602 303 Q2604 198 2737 188 Q2994 163 3014 264 Q3030 411 2965 447 "
    "Q2770 479 2646 418 Q2605 397 2602 303 Z",
]

channel = (
    "M767 210 C842 210 846 184 972 184 M1282 184 C1338 184 1331 340 1332 464 "
    "M767 412 C856 412 851 319 972 319 M1282 319 C1318 319 1332 372 1332 464 "
    "M767 614 C893 614 856 454 972 454 M1282 454 Q1305 454 1332 464 "
    "M1282 589 C1310 589 1333 554 1332 464 M1282 724 C1331 724 1334 648 1332 464 "
    "M1332 464 C1436 464 1450 506 1530 509 C1793 517 1901 498 2070 503 "
    "C2177 506 2234 458 2407 457 C2514 455 2511 291 2617 280 C2753 267 2901 257 3017 259"
)

stock = {c["param"]: c for c in tomllib.loads(
    Path("crates/ca72-panel/packs/official/layout.toml").read_text())["control"]}


def upper_hit(ident):
    row = by_id[ident]
    l, t, r, b = row["hit"]
    x, y = row["pos"]
    if ident == "quality":
        return -58, -64, 28, 64
    if ident.endswith(("_timed", "_shape_mod")):
        return -36, -18, 69, 18
    if "size" in stock.get(ident, {}):
        w, h = stock[ident]["size"]
        return -w / 2 - 4, -h / 2 - 4, w / 2 + 4, h / 2 + 4
    return l - x, t - y, r - x, b - y


headings = [
    ("CA-72", 239, 79, 56), ("IDLE FOUNDRY", 447, 80, 27),
    ("OSCILLATORS", 490, 114, 28), ("MIXER", 1157, 89, 30),
    ("FILTER", 1819, 95, 34), ("LOUDNESS", 2355, 405, 26),
    ("OUTPUT", 2800, 158, 28), ("FILTER CONTOUR", 1822, 655, 26),
]


def upper():
    art = [path(shell, ORANGE), path(shell, BONE,
          'transform="translate(25 16) scale(.984 .953)" stroke="#c28d67" stroke-width="3"')]
    art += [path(d, "#cfb89a", 'stroke="#bda383" stroke-width="3"') for d in fields]
    art.extend([
        path(channel, "none", 'stroke="#ac876c" stroke-width="24" stroke-linecap="round"'),
        path(channel, "none", 'stroke="#a54223" stroke-width="10" stroke-linecap="round"'),
        path("M1472 489 l23 15 -26 9 Z M2123 484 l27 8 -22 16 Z M2558 323 l25 -15 -4 25 Z",
             "#a54223"),
        circle(1332, 464, 14, "#a54223"),
    ])
    labels = list(headings)
    centred_caps = []
    hardware = []
    for ident, (x, y, caption) in placements.items():
        if ident == "phones":
            continue
        l, t, r, b = upper_hit(ident)
        kind = by_id[ident]["kind"]
        hardware.append(wrap_group(ident, body(kind, x, y, r - l, b - t)))
        if caption:
            if ident in {"osc3_control", "noise_type", "overload", "quality", "power"}:
                labels.append((caption, x, y + b + 14, 19))
            elif kind == "button" or ident.endswith("_on") or ident in {"main_output", "a440", "osc_mod"}:
                centred_caps.append((caption, x, y, 19))
                hardware.append(legend(caption, x, y, 19, BONE))
            else:
                labels.append((caption, x, y + t - 17, 21))
    return (wrap_group("moulded plate", "".join(art) + "".join(legend(*label) for label in labels)),
            wrap_group("neutral placement silhouettes", "".join(hardware)), labels + centred_caps)


def rail(standalone=False):
    art = [rect(29, UPPER, 3050, RAIL - UPPER, ORANGE, 29),
           rect(38, 938, 3032, 85, "#c2a789", 21)]
    for row in filter(lambda r: r["surface"] == "rail", rows):
        ident = row["id"].split(".")[-1]
        if ident == "fx" and not standalone:
            continue
        x, y = row["pos"]
        l, t, r, b = row["hit"]
        if not standalone and ident in {"prev", "next", "save", "panel", "global", "keys", "lfo", "arp"}:
            x += 100
        if ident == "name":
            art.append(rect(262, 955, 1582 if standalone else 1682, 50, GLASS, 9))
        else:
            art.append(body("button", x, y, r - l, b - t))
            caption = {"star": "☆", "prev": "‹", "next": "›", "settings": "SET"}.get(ident, row["label"])
            if caption == "☆":
                art.append(path("M192 964 l4 11 12 0 -10 7 4 12 -10 -7 -10 7 4 -12 -10 -7 12 0 Z",
                                "none", f'stroke="{BONE}" stroke-width="2"'))
            else:
                art.append(legend(caption, x, y, 22, BONE))
    return wrap_group("preset rail", "".join(art))


def grip(y):
    return path(f"M3072 {y - 11} l12 -12 m-3 16 l10 -10 m-1 13 l8 -8",
                "none", 'stroke="#e7d9c0" stroke-width="3" stroke-linecap="round"')


def lower_shell():
    return (rect(29, RAIL, 3050, FULL - RAIL, ORANGE, 28) +
            rect(49, 1053, 3010, 702, "#c3ad91", 19) +
            path("M371 1066 V1742", "none", 'stroke="#a98972" stroke-width="3"'))


def lower_page(name, left="wheels"):
    art = [lower_shell()]
    if name == "global":
        for label, x in (("VOICES", 673), ("STEREO", 1673), ("OUTPUT", 2720)):
            art.append(legend(label, x, 1082, 30))
    selected = [item for item in rows if item["surface"] in (name, left)]
    if name == "keys":
        selected.sort(key=lambda item: item["kind"] == "black_key")
    for item in selected:
        ident, label, kind = (item[field] for field in ("id", "label", "kind"))
        x, y = item["pos"]
        l, t, r, b = item["hit"]
        if ident.startswith("velocity_lamp."):
            art.append(rect(l, t, r - l, b - t, "#583021", 3))
            continue
        if kind == "white_key":
            i = int(ident.split(".")[-1])
            left_key, right_key = by_id.get(f"key.{i - 1}"), by_id.get(f"key.{i + 1}")
            stem_l = left_key["hit"][2] + 3 if left_key and left_key["kind"] == "black_key" else l
            stem_r = right_key["hit"][0] - 3 if right_key and right_key["kind"] == "black_key" else r
            notch = 1122 + 606 * .66 + 5
            art.append(path(
                f"M{n(stem_l)} {n(t)} H{n(stem_r)} V{n(notch)} H{n(r)} V{n(b)} H{n(l)} V{n(notch)} H{n(stem_l)} Z",
                "#f3e8d3", 'stroke="#6e5445" stroke-width="1.5"'))
            continue
        if kind == "black_key":
            art.append(rect(l, t, r - l, b - t, "#342a27", 4))
            continue
        if kind == "wheel":
            art.append(rect(l, t, r - l, b - t, "#352824", 33))
            art.append(rect(l + 19, t + 13, r - l - 38, b - t - 26, "#62483b", 24))
            art.append(legend("MOD" if ident == "mod_wheel" else "PITCH", x, b + 17, 17))
            continue
        if b - t < 10 or r - l < 10:
            continue
        art.append(body(kind, x, y, r - l, b - t))
        if kind in {"display", "lamp"} or ident.startswith("macro") or ident.startswith("fx."):
            continue
        label = {"octave_down": "−", "octave_up": "+", "note_priority": "PRIORITY",
                 "velocity_jack": "VELOCITY"}.get(ident, label)
        label = label.split(" (")[0]
        if kind in {"row", "button", "tab", "field"}:
            width = ink_box(label, x, y, 20)[2] - ink_box(label, x, y, 20)[0]
            art.append(legend(label, x, y, 20 if width < r - l - 7 else 15, BONE))
        elif item["surface"] == "wheels" and kind == "switch":
            art.append(legend(label, 133, y, 19))
        elif kind in {"knob", "selector", "switch", "toggle", "jack"}:
            art.append(legend(label, x, t - 15, 18))
    art.append(grip(FULL))
    return wrap_group(name + " with " + left, "".join(art))


def compare_upper(labels):
    assert set(placements) == {item["id"] for item in rows if item["surface"] == "upper"}
    active = [(ident, (x + l, y + t, x + r, y + b))
              for ident, (x, y, _) in placements.items() if ident != "phones"
              for l, t, r, b in [upper_hit(ident)]]
    assert all(0 <= l < r <= W and 0 <= t < b <= UPPER for _, (l, t, r, b) in active)
    for i, (ident, (l, t, r, b)) in enumerate(active):
        for other, (ol, ot, or_, ob) in active[:i]:
            assert max(l, ol) >= min(r, or_) or max(t, ot) >= min(b, ob), (ident, other)
    boxes = [(text, ink_box(text, x, y, size)) for text, x, y, size in labels]
    distances = []
    for i, (text, (l, t, r, b)) in enumerate(boxes):
        for other, (ol, ot, or_, ob) in boxes[:i]:
            gap = math.hypot(max(l - or_, ol - r, 0), max(t - ob, ot - b, 0))
            distances.append((gap / max(b - t, ob - ot), text, other))
    tightest = min(distances)
    assert tightest[0] >= .5, tightest
    print(f"Upper snapshot roles: {len(placements)}. In-frame neutral rectangles: {len(active)}. Pairwise overlaps: 0.")
    print(f"Upper fixed caption gap minimum: {tightest[0]:.2f} cap heights ({tightest[1]} / {tightest[2]}).")
    for size in (1380, 860):
        print(f"Width {size}: 124-unit standard knob hit -> {size * 124 / W:.1f} px, "
              f"120-unit selector centre -> {size * 120 / W:.1f} px.")
    with (OUT / "upper-placements.tsv").open("w") as table:
        print("id", "x", "y", "left", "top", "right", "bottom", "caption", sep="\t", file=table)
        for ident, (x, y, label) in placements.items():
            l, t, r, b = upper_hit(ident)
            print(ident, x, y, x + l, y + t, x + r, y + b, label or "-", sep="\t", file=table)

# Read the source dot data from the exact plugin-kit revision in Cargo.toml.
kit_path, = (HOME / ".cargo/git/checkouts").glob(
    "plugin-kit-*/91faf69/crates/plugin-kit-materials/src/lib.rs")
matrix = kit_path.read_text().split("const ASCII:", 1)[1].split("const DESCENDING", 1)[0]
dot_rows = [
    [int(token, 16) for token in re.findall(r"0x[0-9A-Fa-f]+", line.split("//", 1)[0])]
    for line in matrix.splitlines() if re.match(r"\s*\[0x", line)
][:95]
assert len(dot_rows) == 95 and all(len(row) == 7 for row in dot_rows)


def dots(text, x, y, pitch=4):
    assert all(" " <= c <= "~" for c in text), text
    return (f'<g aria-label="{escape(text)}">' + "".join(
        circle(x + (6 * i + j) * pitch, y + k * pitch, pitch * .31, AMBER)
        for i, char in enumerate(text) for k, bits in enumerate(dot_rows[ord(char) - 32])
        for j in range(5) if bits & (16 >> j)
    ) + "</g>")


segment_source = Path("crates/ca72-panel/src/strip/worn.rs").read_text()
segment_map = dict(re.findall(r"""\('([^'])', "([a-g]*)"\)""",
                              segment_source.split("const SEGS:", 1)[1].split("];", 1)[0]))
assert len(segment_map) == 18


def seven(text, x, y, w, h, cells=3):
    pitch, height = 44, 84 * .64
    digit_w, t = pitch * .68, pitch * .19
    hx = t / 2 + 1.3
    top1, top2 = t / 2 + 1.2, height / 2 - 1.2
    bot1, bot2 = height / 2 + 1.2, height - t / 2 - 1.2
    segments = {
        "a": (hx, 0, digit_w - 2 * hx, t),
        "g": (hx, height / 2 - t / 2, digit_w - 2 * hx, t),
        "d": (hx, height - t, digit_w - 2 * hx, t),
        "f": (0, top1, t, top2 - top1), "b": (digit_w - t, top1, t, top2 - top1),
        "e": (0, bot1, t, bot2 - bot1), "c": (digit_w - t, bot1, t, bot2 - bot1),
    }
    x0, y0 = x + w - 12 - pitch * cells + (pitch - digit_w) / 2, y + (h - height) / 2
    return "".join(
        f'<g aria-label="{char}" transform="translate({n(x0 + i * pitch)} {n(y0)}) skewX(-7)">' +
        "".join(rect(*box, AMBER, t / 2, 'opacity=".05"' if seg not in segment_map[char] else "")
                for seg, box in segments.items()) + "</g>"
        for i, char in enumerate(text.rjust(cells))
    )


def key(x, y, w, h, caption):
    return (rect(x, y, w, h, "#513b31", 10, 'stroke="#a07659" stroke-width="2"') +
            legend(caption, x + w / 2, y + h / 2, 21, BONE))


def caption_lines(captions, x, y, step, size=24, color=BONE):
    return "".join(legend(caption, x, y + i * step, size, color, "start")
                   for i, caption in enumerate(captions))


DRAWER_H = FULL - RAIL


def presets(midi=False, save=False):
    art = [rect(29, RAIL, 3050, DRAWER_H, ORANGE, 25),
           rect(44, RAIL + 8, 3020, DRAWER_H - 16, "#bda184", 18)]
    # drawer.rs windows, in drawer coordinates. FOOT = DRAWER_H - 27.
    for x, y, w, h in ((63, 51, 687, 47), (63, 110, 687, DRAWER_H - 137),
                       (814, 51, 1476, DRAWER_H - 78), (2354, 244, 678, DRAWER_H - 271)):
        art.append(rect(x, RAIL + y, w, h, GLASS, 9))
    for text, x in (("FIND", 63), ("MIDI MAPPINGS" if midi else "PRESETS", 814), ("PRESET", 2354)):
        art.append(legend(text, x, RAIL + 27, 25, INK, "start"))
    art.append(dots("SEARCH", 82, RAIL + 61, 4.5))
    for item in (r for r in rows if r["surface"] == "presets" and r["kind"] == "button"):
        l, t, r, b = item["hit"]
        art.append(key(l, t, r - l, b - t, item["label"]))
    if midi:
        art.append(dots("CC 74    CUTOFF", 852, RAIL + 150))
        art.append(dots("FIND    EDIT    REMOVE", 1770, RAIL + 150))
    else:
        art.append(dots("ALL     FACTORY     MINE     FAVORITES", 834, RAIL + 58))
        art.append(dots("BASS", 93, RAIL + 145))
        art.append(dots("BONE CURRENT", 868, RAIL + 163))
        art.append(dots("BONE CURRENT", 2379, RAIL + 267))
        if save:
            art.append(dots("NAME  BONE CURRENT", 2379, RAIL + 383))
            art.append(dots("TAGS  BASS", 2379, RAIL + 437))
    return wrap_group("MIDI list" if midi else "preset drawer", "".join(art))


def menu(title, items, x, y, w, row=57):
    return (rect(x, y, w, (len(items) + 1) * row, "#322520", 11,
                 'stroke="#9b674b" stroke-width="3"') +
            rect(x + 4, y + 4, w - 8, row - 5, "#221a17", 7) +
            legend(title, x + 21, y + row / 2, 23, AMBER, "start") +
            caption_lines(items, x + 22, y + row * 1.5, row, 21))


def settings():
    source_groups = [
        ("LOOK", ("REALISTIC", "CLASSIC", "INSTALLED LOOK")),
        ("LETTERING", ("STANDARD", "LARGE")),
        ("PRINT", ("STANDARD", "QUIET")),
        ("DIALS", ("HARDWARE", "SEMITONES")),
        ("WINDOW SIZE", ("FIT TO SCREEN", "100%")),
        ("CONTROL", ("WHEEL SOURCE", "MPE OPTIONS", "AUDIO & MIDI")),
        ("AGENTS", ("AGENTS OFF", "AGENTS ALLOW", "AGENT STATUS", "AGENT SETUP")),
        ("HELP", ("WHAT'S NEW", "HOVER CABLES")),
    ]
    art = [rect(0, 0, W, RAIL, "#130c09", extra='opacity=".24"')]
    for i in range(0, len(source_groups), 2):
        x, y = 82 + (i // 2) * 745, 689
        title, a = source_groups[i]
        title2, b = source_groups[i + 1]
        art.append(menu(title, a + (title2,) + b, x, y, 708, 41))
    return wrap_group("compact settings overlay spacing study", "".join(art))


def dialog(title, lines, footer, compact):
    h = RAIL if compact else FULL
    top, bottom = (60, h - 55) if compact else (155, h - 140)
    art = [rect(0, 0, W, h, "#130c09", extra='opacity=".55"'),
           rect(360, top, 2380, bottom - top, "#322520", 20,
                'stroke="#a07659" stroke-width="3"'),
           legend(title, 413, top + 74, 48, AMBER, "start"),
           caption_lines(lines, 420, top + 176, 64, 31),
           key(2375, bottom - 125, 315, 75, footer)]
    if title == "WHAT'S NEW":
        art.extend((rect(2692, top + 190, 10, bottom - top - 357, "#221a17", 4),
                    rect(2692, top + 194, 10, 150, "#a07659", 4)))
    return wrap_group(title, "".join(art))


def source_size(item):
    l, t, r, b = item["hit"]
    return r - l, b - t


def part_study():
    parts = [
        ("POT", "knob", 130, 130), ("SELECTOR", "selector", 125, 125),
        ("ROCKER", "switch", 108, 50), ("3-WAY TOGGLE", "toggle", 86, 128),
        ("PUSHBUTTON", "button", 120, 56), ("WHEEL", "wheel", 88, 148),
        ("UNLIT LAMP", "lamp", 66, 66), ("SOCKET", "jack", 58, 58),
        ("GLASS", "display", 168, 84), ("FASTENER", "fastener", 34, 34),
    ]
    art = [rect(12, 12, 1466, 612, BONE, 40),
           legend("PARTS AND TRAVEL", 68, 65, 33, INK, "start")]
    for i, (caption, kind, w, h) in enumerate(parts):
        x, y = 140 + i * 134, 242
        if kind == "wheel":
            art.append(rect(x - w / 2, y - h / 2, w, h, "#4b362e", 28))
            for d in range(-48, 49, 16):
                art.append(rect(x - 23, y + d, 46, 4, "#785940", 2))
        elif kind == "fastener":
            art.append(circle(x, y, 17, "#8e7969"))
            art.append(rect(x - 10, y - 2, 20, 4, "#483930", 1))
        else:
            # Fit the glass card inside its column.
            art.append(body(kind, x, y, min(125, w), h))
        art.append(legend(caption, x, 341, 16))
    variants = [
        ("WHITE RELEASED", "#f3e8d3", 120), ("WHITE DEPRESSED", "#f3e8d3", 106),
        ("BLACK RELEASED", "#3d302a", 81), ("BLACK DEPRESSED", "#3d302a", 70),
    ]
    for i, (caption, color, length) in enumerate(variants):
        x = 152 + i * 220
        art.append(rect(x, 392, 119, 135, "#3b302b", 10))
        art.append(rect(x + 13, 396, 93, length, color, 9))
        art.append(rect(x + 18, 393 + length, 83, 5, "#a88769", 2))
        art.append(legend(caption, x + 59.5, 554, 17))
    art.append(grip(613).replace("3072", "1244"))
    art.append(legend("RESIZE GRIP", 1267, 554, 17))
    return "".join(art)


def dormant():
    return (rect(12, 12, 876, 276, BONE, 30) +
            body("jack", 450, 122, 64, 64) +
            legend("PHONES", 450, 192, 26) +
            legend("DORMANT FIXTURE", 450, 246, 22))


def plot():
    plate, neutral, labels = upper()
    compare_upper(labels)
    hit_guides = []
    for ident, (x, y, _) in placements.items():
        if ident != "phones":
            l, t, r, b = upper_hit(ident)
            hit_guides.append(rect(x + l, y + t, r - l, b - t, "none", 0,
                                   'stroke="#ffe5a9" stroke-width="2" stroke-dasharray="8 4"'))
    save("upper-hit-overlay", W, UPPER, 1380, "Proposal's hit rectangle guides, in source drawing units.",
         plate, neutral, wrap_group("hit rectangle guides", "".join(hit_guides)))
    save("upper-placement-3840", W, UPPER, 3840, "4K vector placement coordinate proof.", plate, neutral)
    save("full-default", W, FULL, 1380, "Stock logical width. Blank screen glass. GLOBAL with wheels.",
         plate, neutral, rail(), lower_page("global"))
    save("compact", W, RAIL, 1380, "Stock compact height. Resize grip moves onto the rail.",
         plate, neutral, rail(), grip(RAIL))
    save("compact-minimum", W, RAIL, 860, "Same placement at the editor's minimum width.",
         plate, neutral, rail(), grip(RAIL))
    standalone_corner = wrap_group("standalone corner",
        rect(613, 39, 249, 70, GLASS, 8) + dots("120 BPM", 636, 57, 5) +
        key(882, 42, 86, 62, "TYPE") + key(982, 42, 86, 62, "MIDI") +
        key(1082, 42, 86, 62, "PANIC"))
    save("lower-rail", W, FULL - UPPER, 1380, "Source standalone rail and themed GLOBAL bay.",
         f'<g transform="translate(0 {-UPPER})">{rail(True)}{lower_page("global")}</g>')
    save("standalone-top", W, 127, 1380, "Standalone tempo and controls, over the upper brow.",
         plate, standalone_corner)
    for page, left in (("keys", "wheels"), ("lfo", "wheels"), ("global", "macro"),
                       ("exp", "wheels"), ("arp", "wheels")):
        save(page + "-lower", W, FULL - UPPER, 1380, f"{page.upper()} in its lower bay with {left}.",
             f'<g transform="translate(0 {-UPPER})">{rail()}{lower_page(page, left)}</g>')
    key_l, key_t, _, _ = by_id["keyboard_range"]["hit"]
    save("keys-range-overlay", W, FULL - UPPER, 1380, "Live range sample behind the KEYS aperture.",
         f'<g transform="translate(0 {-UPPER})">{rail()}{lower_page("keys")}'
         f'{dots("F2 - C6", key_l + 83, key_t + 5, 3.5)}</g>')
    save("modulation-overlay", W, FULL, 1380, "Live VELOCITY cable and CUTOFF modulation ring over the layout.",
         plate, neutral, rail(), lower_page("lfo"),
         path("M88 1428 C102 1676 1540 1310 1601 289", "none",
              'stroke="#b93e20" stroke-width="7" stroke-linecap="round"'),
         circle(88, 1428, 13, "#b93e20"),
         path("M1551 261 A67 67 0 0 0 1663 236", "none",
              'stroke="#b93e20" stroke-width="6" stroke-linecap="round"'))
    source_readout = by_id["global.voices"]["hit"]
    l, t, r, b = source_readout
    save("readout-overlay", W, FULL - UPPER, 1380, "Source glyph study with sample live values.",
         f'<g transform="translate(0 {-UPPER})">{rail()}{lower_page("global")}'
         f'{wrap_group("live example", dots("BONE CURRENT", 290, 965, 5) + seven("8", l, t, r - l, b - t))}</g>')
    for key_name, overlay in (("preset-drawer", presets()), ("preset-save", presets(save=True)),
                              ("midi-list", presets(midi=True))):
        save(key_name, W, FULL, 1380, "Overlay placed in the actual lower drawer window.",
             plate, neutral, rail(), overlay)
    save("compact-settings", W, RAIL, 1380, "Source menu labels over the available compact viewport.",
         plate, neutral, rail(), grip(RAIL), settings())
    save("control-menu", W, FULL, 1380, "Context menu overlays the upper FILTER stage, attached to CUTOFF.",
         plate, neutral, rail(), lower_page("lfo"),
         circle(1601, 217, 68, "none", 'stroke="#a54223" stroke-width="5"'),
         menu("CUTOFF", ("ENTER VALUE", "MIDI LEARN", "MODULATION"), 1685, 262, 650))
    save("release-notes", W, RAIL, 1380, "Compact modal occupies source inset and dims the editor.",
         plate, neutral, rail(), dialog("WHAT'S NEW", ("INSTALLED VERSION", "Release notes appear here."), "GOT IT", True))
    save("audio-midi", W, FULL, 1380, "Standalone full-view modal with source panel dimensions.",
         plate, neutral, rail(True), lower_page("global"), dialog("AUDIO & MIDI",
         ("OUTPUT DEVICE", "OUTPUT CHANNELS", "EXTERNAL INPUT", "INPUT CHANNELS",
          "SAMPLE RATE", "BUFFER REQUEST", "MIDI INPUTS", "MIDI CHANNEL", "TEMPO"), "DONE", False))
    fx = lower_page("fx", "wheels")
    for i in range(1, 5):
        for p in range(1, 5):
            item = by_id[f"fx.slot{i}.pin{p}"]
            x, y = item["pos"]
            w, h = source_size(item)
            fx += body("knob", x, y, w, h)
    list_left = by_id["fx.slot2.name"]["hit"][0] - 20
    save("fx-browser", W, FULL, 1380, "Standalone slots and a browser hanging from the second slot.",
         plate, neutral, rail(True), fx,
         rect(list_left, 1211, 1480, 540, "#453228", 14),
         rect(list_left + 20, 1231, 1440, 500, GLASS, 9),
         dots("FIND    PARAMETERS    ALL    PINNED", list_left + 30, 1250),
         dots("NAME                     MAKER          TYPE       FMT", list_left + 30, 1310),
         dots("BYPASS", list_left + 78, 1370))
    save("parts-travel", 1490, 636, 1050, "Flat construction and travel drawing, no studio lighting.", part_study())
    save("dormant-fixtures", 900, 300, 540, "Dormant hardware isolated from the main surface.", dormant())
    counts = Counter(item["surface"] for item in rows)
    print(f"Planning snapshot: {len(rows)} IDs on {len(counts)} surface groups, {len(by_id)} unique.")
    print("Source glyphs: 95 printable ASCII dot masks from plugin-kit and 18 segment masks from CA-72.")


if __name__ == "__main__":
    plot()
