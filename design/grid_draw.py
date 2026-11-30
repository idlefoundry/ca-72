"""Draw scaled, front-on concept proofs from controls.toml. No runtime or renderer needed."""
from collections import defaultdict
from functools import lru_cache
from html import escape
from itertools import combinations
import json
from pathlib import Path
import math
import re
import tomllib
from PIL import ImageFont

from grid_layout import AUDIO_ROWS, COMPACT, DEFAULT, DESIGN, FOLD, HEIGHT, PANEL, ROOT, SHORT, WIDTH, around, size

FACE, DARK, PANEL_INK = "#3d655d", "#15312d", "#31574f"
IVORY, GOLD, MINT = "#f6e9d2", "#f1cb72", "#b5dfd1"
STEEL, BLACK, GLASS, AMBER = "#a8b8ad", "#282f32", "#131d1b", "#ff7028"
FONT = ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"
INDEX = defaultdict(list)
for row in tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]:
    INDEX[row["surface"]].append(row)
HOST_RAIL = json.loads((DESIGN / "host-rail.json").read_text())


ANGLES = {
    "osc2_frequency": -24, "osc3_frequency": -7, "cutoff": 25, "emphasis": -42,
    "osc1_volume": 62, "osc2_volume": 5, "volume": 50, "osc1_range": 0,
    "osc2_range": 0, "osc3_range": -30, "filter_poles": 45,
}


def rect(x, y, w, h, fill, stroke="none", sw=0, radius=0):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def disk(x, y, r, fill, stroke="none", sw=0):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def path(d, stroke, w, *, fill="none", dash=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-dasharray="{dash}"/>'


def box(bounds, fill, stroke, sw=2, radius=5):
    x, y, _, _ = bounds
    return rect(x, y, *size(bounds), fill, stroke, sw, radius)


def control(id_, body):
    return f'<g data-control="{id_}">{body}</g>'


@lru_cache
def font(height):
    return ImageFont.truetype(str(FONT), height * 8)


def glyph_box(value, x, y, height, align):
    f = font(height)
    l, t, r, b = (n / 8 for n in f.getbbox(value, anchor="ls"))
    advance = f.getlength(value) / 8
    baseline = y - (t + b) / 2
    start = {"middle": x - advance / 2, "start": x, "end": x - advance}[align]
    return baseline, (start + l, baseline + t, start + r, baseline + b)


def label(value, x, y, height=26, color=IVORY, align="middle", audit=None):
    baseline, bounds = glyph_box(value, x, y, height, align)
    if audit is not None:
        audit.append((value, bounds, font(height).getbbox("H", anchor="ls")[1] / -8))
    return (f'<text x="{x}" y="{baseline:.4f}" text-anchor="{align}" font-family="URW Gothic" '
            f'font-weight="600" font-size="{height}" fill="{color}">{escape(value)}</text>')


def exact_glyphs():
    lock = (ROOT / "Cargo.lock").read_text()
    rev = re.search(r'plugin-kit\?rev=([0-9a-f]{40})', lock)[1]
    candidates = list((Path.home() / ".cargo/git/checkouts").glob(
        f"plugin-kit-*/{rev[:7]}/crates/plugin-kit-materials/src/lib.rs"))
    assert len(candidates) == 1, "Use the Cargo.lock plugin-kit checkout for matrix glyphs"
    text = candidates[0].read_text()
    rows = text.split("const ASCII: [[u8; 7]; 95] = [")[1].split("\n    ];")[0]
    matrix = [[int(value, 16) for value in re.findall(r"0x[0-9A-Fa-f]+", line.split("//")[0])]
              for line in rows.splitlines() if "[" in line]
    assert len(matrix) == 95 and all(len(g) == 7 for g in matrix)
    source = (PANEL / "src/strip/worn.rs").read_text()
    segments = source.split("const SEGS: [(char, &str); 18] = [")[1].split("];")[0]
    return matrix, dict(re.findall(r"\('([^'])', \"([a-g]*)\"\)", segments)), candidates[0]


MATRIX, SEGMENTS, DOT_SOURCE = exact_glyphs()


def dots(value, x, y, w, step=5):
    value = value.upper().translate(str.maketrans("♯–−", "#--"))
    value = value[:max(1, int((w - 12) // (step * 6)))]
    left = x - (len(value) * 6 - 2) * step / 2
    return "".join(disk(left + (j * 6 + c) * step, y + (r - 3) * step,
                        step * .36, AMBER)
                   for j, ch in enumerate(value)
                   for r, row in enumerate(MATRIX[ord(ch) - 32])
                   for c in range(5) if row & (16 >> c))


def seven(value, bounds, cells):
    x, y, r, b = bounds
    pitch, h = 44, 84 * .64
    w, t = pitch * .68, pitch * .19
    left, top = r - 12 - cells * pitch + (pitch - w) / 2, (y + b - h) / 2
    hx = t / 2 + 1.3
    arm_top, arm_bottom = t / 2 + 1.2, h / 2 + 1.2
    arm_height = h / 2 - 1.2 - arm_top
    parts = {"a": (hx, 0, w - 2 * hx, t), "g": (hx, h / 2 - t / 2, w - 2 * hx, t),
             "d": (hx, h - t, w - 2 * hx, t), "f": (0, arm_top, t, arm_height),
             "b": (w - t, arm_top, t, arm_height), "e": (0, arm_bottom, t, arm_height),
             "c": (w - t, arm_bottom, t, arm_height)}
    return "".join(f'<g transform="translate({left+i*pitch:.3f} {top:.3f}) skewX(-7)">' + "".join(
        rect(*p, AMBER if k in SEGMENTS.get(ch, "") else "#392923", radius=t / 2)
        for k, p in parts.items()) + "</g>" for i, ch in enumerate(value.rjust(cells)[-cells:]))


POWERED = {"osc1_on", "osc2_on", "main_output", "power", "power_lamp", "rail.global",
           "global.voice_mode.mono", "global.placement.even", "global.stereo_mode.scatter",
           "arp.on", "arp.up", "standalone.typing", "lfo1_on", "fx.slot1.on"}


def part(c, *, active=True, text=None, dark_context=False, energized=None):
    i, k, s = c["id"], c["kind"], c["surface"]
    x, y = c["pos"]
    hit = c["hit"]
    w, h = size(hit)
    caption = SHORT.get(i, c["label"])
    on = active and (i in POWERED if energized is None else energized)
    if i == "phones":
        return ""
    if i == "overload":
        # The moving coil and lamp share the same existing preamp overload envelope.
        return (rect(x-56, y-31, 112, 64, BLACK, STEEL, 2, 7)
                + rect(x-49, y-24, 98, 50, "#dfdbc3", radius=4)
                + path(f"M{x-39} {y-5} Q{x} {y-29} {x+39} {y-5}", DARK, 2)
                + "".join(path(f"M{x+dx} {y+dy} v7", DARK, 2)
                          for dx, dy in [(-35,-7),(-18,-14),(0,-17),(18,-14),(35,-7)])
                + (path(f"M{x} {y+20} L{x+19} {y-13}", "#a53530", 3) if active else "")
                + disk(x, y+20, 4, BLACK))
    if i == "quality_indicator":
        return (box(around(x, y, 106, 70), GLASS, STEEL)
                + (disk(x, y, 23, "#58432c", BLACK, 4) + disk(x, y, 14, "#ff9d36") if active else ""))
    if k in ("knob", "selector"):
        radius = min(w, h) * .32
        angle = ANGLES.get(i, -36 if active else 0)
        return (disk(x, y, radius+3, "#193833") + disk(x, y, radius, BLACK, STEEL, 2)
                + disk(x, y, radius-8, "#34413f", "#141c1a", 2)
                + f'<g transform="rotate({angle} {x} {y})">'
                + rect(x-3, y-radius+5, 6, radius*.52, IVORY if active else "#506661", radius=2)
                + "</g>")
    if k in ("switch", "toggle") or i == "power":
        vertical = h > w
        left, top = x - min(w-6, 108)/2, y - min(h-6, 104)/2
        if vertical:
            offset = -31 if on else (-17 if i == "quality" else -3)
            return (rect(left, top, min(w-6, 108), min(h-6, 104), BLACK, STEEL, 2, 5)
                    + rect(x-6, y+offset, 12, 34, IVORY if on else "#58746c", radius=3))
        return (rect(x-w*.43, y-19, w*.86, 38, BLACK, STEEL, 2, 5)
                + path(f"M{x-29} {y} H{x+29}" if on else f"M{x-29} {y+7} L{x+22} {y-9}",
                       GOLD if on else "#9ba99d", 6))
    if k == "wheel":
        return (rect(x-34, y-105, 68, 210, GLASS, STEEL, 2, 9)
                + rect(x-24, y-72, 48, 144, "#3d4b48", radius=6)
                + "".join(path(f"M{x-20} {y+off} h40", "#253431", 4) for off in range(-55, 56, 11))
                + path(f"M{x-17} {y} h34", IVORY, 4))
    if k == "lamp":
        radius = min(w, h)*.37
        lens = "#ffb758" if (on or active and i in {"velocity_lamp.1",
                                                  "velocity_lamp.2", "velocity_lamp.3"}) else "#4d3e2a"
        return disk(x, y, radius, BLACK, STEEL, 2) + disk(x, y, radius*.68, lens)
    if k == "jack":
        radius = min(w, h) * .46
        return disk(x, y, radius, BLACK, STEEL, 3) + disk(x, y, radius*.56, GLASS, "#596762", 3)
    if k in ("display", "field") or i == "standalone.tempo":
        value = text or ""
        result = box(hit, GLASS, "#748c80")
        if i.endswith(".readout") or s == "global" and i != "global.voice_field" or s == "fx_pins":
            cells = 4 if s == "exp" and not i.startswith("velocity_") else 3
            return result + seven(value, hit, cells)
        if i == "global.voice_field":
            return result + (disk(x, y, 9, AMBER) if active else "")
        if i.endswith(".scope"):
            wave = f"M{x-w*.43} {y} q{w*.11} {-h*.7} {w*.215} 0 t{w*.215} 0 t{w*.215} 0 t{w*.215} 0"
            return result + path(wave, AMBER, 4)
        if k == "field" and s != "fx_pins":
            return result + label(value or caption, x, y, 25, MINT)
        return result + dots(value, x, y, w, min(5, (h-8)/6)) if value else result
    if k == "key" or i.startswith("key."):
        return ""
    if i == "resize_grip":
        return "".join(path(f"M{x+d} {y+18} l{34-d} {-34+d}", STEEL, 3) for d in (0, 9, 18))
    if k in ("button", "tab") or s in {"rail", "standalone"}:
        if i.startswith("osc") and (i.endswith("_timed") or i.endswith("_shape_mod")):
            return rect(x-30, y-12, 60, 24, BLACK, STEEL, 2, 6)
        inset = 5 if s in ("rail", "standalone") else 2
        return (box([hit[0]+inset, hit[1]+inset, hit[2]-inset, hit[3]-inset],
                    "#725637" if on else "#233f38", GOLD if on else "#789087", 2)
                + label(caption, x, y, 23 if w < 115 else 26, GOLD if on else IVORY))
    return (box(hit, "#25433b" if dark_context else PANEL_INK, "#729084")
            + label(caption.replace("FX BROWSER ", ""), x, y, 26))


def stage(text, x, y, w, audit):
    return rect(x-w/2, y-22, w, 44, DARK, "#63877c", 2, 3) + label(text, x, y, 30, audit=audit)


def arrow(x, y, color=GOLD):
    return path(f"M{x-20} {y-12} L{x} {y} L{x-20} {y+12} Z", color, 1, fill=color)


def face(audit):
    o = [rect(0, 0, WIDTH, HEIGHT, DARK), rect(17, 12, 3074, 903, FACE, "#77998b", 3, 9),
         rect(17, 1049, 3074, 713, FACE, "#77998b", 3, 9),
         rect(17, 925, 3074, 116, "#203e37", "#63877c", 3),
         rect(27, 21, 3054, 74, "#274b43", "#7e9b8e", 2, 5)]
    o += [disk(x, y, 7, BLACK, STEEL, 2) + path(f"M{x-4} {y} h8", STEEL, 2)
          for x in (32, 3076) for y in (32, 890)]
    o += [label("IDLE FOUNDRY", 845, 61, 31, MINT, audit=audit),
          label("CA-72", 1200, 61, 65, audit=audit),
          label("GRID MIMIC BOARD", 1647, 61, 43, audit=audit),
          label("AUDIO", 2350, 61, 26, audit=audit), rect(2420, 56, 88, 10, GOLD),
          label("CONTROL", 2640, 61, 26, audit=audit),
          path("M2730 61 H2810", MINT, 6, dash="12 7")]
    for title, x, w in (("SOURCES", 376, 147), ("MIXER", 888, 166),
                        ("FILTER", 1475, 534), ("AMPLIFIER", 2040, 474)):
        o.append(stage(title, x, 141 if x > 1000 else 117, w if x > 1000 else w+21, audit))
    o += [stage("OUTPUT", 2815, 469, 456, audit)]
    for txt, cy in (("OSC 1", 185), ("OSC 2", 335), ("OSC 3", 485), ("NOISE", 635), ("EXT IN", 785)):
        o += [label(txt, 76, cy, 27, color=IVORY, audit=audit),
              path(f"M123 {cy} H1100", GOLD, 11)]
    o += [path("M1100 185 V785 M1100 335 H3025", GOLD, 13),
          *(disk(1100, cy, 13, GOLD) for cy in (185, 335, 485, 635, 785)),
          *(arrow(x, 335) for x in (1183, 1770, 2360, 2996)),
          path("M1967 307 h146 v56 h-146 Z", GOLD, 7, fill=DARK),
          label("VCA", 2040, 335, 30, GOLD, audit=audit),
          # A-440 enters the output amp after the loudness-controlled voice, before feedback tap.
          path("M2200 195 H2280 V335", GOLD, 6), arrow(2280, 335), disk(2280, 335, 10, GOLD),
          path("M2310 335 V875 H585 V785", GOLD, 6),
          disk(2310, 335, 10, GOLD), disk(585, 785, 10, GOLD),
          path("M712 863 L692 875 L712 887 Z", GOLD, 1, fill=GOLD),
          label("VOICE RETURN", 835, 852, 25, GOLD, audit=audit),
          path("M1280 679 V741 H1670 V679 M1475 741 V510 M1475 448 V399 H1280 V370",
               MINT, 5, dash="11 8"),
          path("M1850 528 V596 H2230 V528 M1850 596 H1795 V390 H2040 V363", MINT, 5, dash="11 8"),
          path("M1620 820 H1735 V794 H1750 V406 H1515", MINT, 4, dash="10 8"),
          path("M1375 820 H1620 M2450 782 V824 H2710", MINT, 4, dash="10 8")]
    o += [label("FILTER CONTOUR", 1475, 587, 31, MINT, audit=audit),
          label("LOUDNESS CONTOUR", 2040, 438, 31, MINT, audit=audit),
          label("PERFORMANCE", 2050, 672, 32, MINT, audit=audit),
          label("MODULATION", 2580, 672, 32, MINT, audit=audit),
          label("OSC 3 / NOISE → WHEEL → OSC / FILTER MOD", 2580, 865, 25, MINT, audit=audit),
          label("POST-VOICE FX IN STANDALONE", 2815, 531, 29, IVORY, audit=audit)]
    for c in INDEX["upper"]:
        i = c["id"]
        if i == "phones":
            continue
        x, y = c["pos"]
        w, h = size(c["hit"])
        dy = 53 if c["kind"] in ("knob", "selector") else 38
        if i == "power":
            dy = 63
        if i in ("osc3_control", "quality", "noise_type"):
            dy = 63
        if i == "osc3_control":
            dy = -67
        if i.endswith("_shape_mod") or i.endswith("_timed"):
            x += (39 if i.endswith("_timed") else 51)
            dy = 0
        if i == "quality_indicator":
            dy = 50
        if i == "feedback":
            dy = 56
            x -= 26
        o.append(label(SHORT.get(i, c["label"]), x, y-dy, 26, audit=audit,
                       align="start" if dy == 0 else "middle"))
    return "".join(o)


READINGS = {
    "rail.name": "INIT", "keyboard_range": "F2 - C6", "standalone.tempo": "120 BPM",
    "global.voices": "1", "global.width": "0", "global.auto": "OFF", "global.detune": "0",
    "global.drive": "0", "global.level": "0", "global.entropy": "0", "global.inner": "0",
    "exp.input": "MPE AUTO", "exp.last": "PRESSURE 24",
    "arp_rate.readout": "16t", "arp_octaves.readout": "2",
    "arp_gate.readout": "55", "arp_swing.readout": "0", "fx.slot1.name": "EFFECT",
}


def keyboard():
    controls = INDEX["keys"]
    whites = [c for c in controls if c["kind"] == "white_key"]
    blacks = [c for c in controls if c["kind"] == "black_key"]
    body = []
    actual_hits = {c["id"]: [c["hit"]] for c in blacks}
    for c in sorted(whites, key=lambda c: c["pos"][0]):
        x0, y0, x1, y1 = c["hit"]
        y_notch = blacks[0]["hit"][3] + 5
        left = max((k["hit"][2]+3 for k in blacks if k["hit"][0] < x0 < k["hit"][2]), default=x0)
        right = min((k["hit"][0]-3 for k in blacks if k["hit"][0] < x1 < k["hit"][2]), default=x1)
        assert left < right
        actual_hits[c["id"]] = [[left, y0, right, y_notch], [x0, y_notch, x1, y1]]
        pressed = c["id"] == "key.1"
        color = "#baac91" if pressed else "#e9dec3"
        body.append(control(c["id"],
            path(f"M{left} {y0} H{right} V{y_notch} H{x1} V{y1-4} H{x0} V{y_notch} H{left} Z",
                 "#1c352e", 2, fill=color)
            + rect(x0+2, y1-18+(9 if pressed else 0), x1-x0-4, 12-(6 if pressed else 0), "#aa9e82")))
    for c in blacks:
        body.append(control(c["id"], box(c["hit"], "#242b28", "#172621", 2, 3)))
    for a, b in combinations(actual_hits, 2):
        for l, t, r, btm in actual_hits[a]:
            for ll, tt, rr, bb in actual_hits[b]:
                assert min(r, rr) <= max(l, ll) or min(btm, bb) <= max(t, tt), (a, b)
    return "".join(body)


def page(surface, *, selected="global", show_fx=True):
    rows = INDEX[surface]
    context = surface in ("keys", "global", "wheels", "exp", "fx", "fx_pins", "arp", "lfo", "macro")
    result = [keyboard()] if surface == "keys" else []
    if surface == "macro":
        for i in range(6):
            x = 350 + i*480
            result += [stage(f"MACRO {i+1}", x, 1122, 279, None),
                       path(f"M{x} 1240 V1557", MINT, 7, dash="12 8")]
    if surface == "lfo":
        for x in (374, 1040, 1708, 2373, 3066):
            result.append(path(f"M{x} 1067 V1710", "#7a9c8c", 3))
    if surface == "global":
        for heading, x, width in (("VOICES", 675, 525), ("STEREO", 1673, 1160), ("OUTPUT", 2690, 630)):
            result.append(stage(heading, x, 1082, width, None))
    for c in rows:
        i, k = c["id"], c["kind"]
        if surface == "rail" and not show_fx:
            if i not in HOST_RAIL:
                continue
            l, t, r, b = HOST_RAIL[i]
            c = {**c, "hit": [l, t, r, b], "pos": [(l+r)/2, (t+b)/2]}
        x, y = c["pos"]
        w, h = size(c["hit"])
        if k.endswith("_key"):
            continue
        value = READINGS.get(i)
        if value is None and i.endswith(".readout"):
            value = "25"
        if i.endswith(".name") and surface == "macro":
            value = f"MACRO {i[5]}"
        energized = (i == f"rail.{selected}") if surface == "rail" else None
        result.append(control(i, part(c, text=value, dark_context=not context, energized=energized)))
        if k in ("knob", "selector", "wheel", "switch", "toggle") and h >= 40:
            cap = c["label"].split(" (")[0]
            cap = re.sub(r"^(?:LFO [1-4] |MACRO [1-6] )", "", cap)
            # Keep names inside their assigned drawing region on narrow interleaved pages.
            if surface != "fx_pins":
                if i == "note_priority":
                    result.append(label(cap, 190, y, 24, align="end"))
                elif i in ("pitch_wheel", "mod_wheel"):
                    result.append(label("PITCH" if i == "pitch_wheel" else "MOD", x, y+137, 24))
                else:
                    result.append(label(cap, x, y-h/2-13, 25))
    return "".join(result)


def header(width, height, vb):
    v = " ".join(str(n) for n in vb)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="{v}">'


def save(name, width, body, vb=(0, 0, WIDTH, HEIGHT)):
    _, _, w, h = vb
    height = round(h * width / w)
    (DESIGN / f"proofs/{name}.svg").write_text(header(width, height, vb) + body + "</svg>\n")


def state_study():
    body = [rect(0, 0, WIDTH, 750, FACE)]
    bodies = [
        ("LEVEL POT / SELECTOR", "volume", ("knob", "selector"), "continuous / detent"),
        ("FEEDER SEMAPHORE", "osc1_on", ("switch", "switch"), "open / closed"),
        ("POWER PILOT", "power_lamp", ("lamp", "lamp"), "dark / energized"),
        ("MIDI BUTTON", "standalone.midi", ("button", "button"), "released / depressed"),
        ("VELOCITY JACK", "velocity_jack", ("jack", "jack"), "socket / plug"),
    ]
    ids = {c["id"]: c for rows in INDEX.values() for c in rows}
    for i, (title, id_, kinds, sub) in enumerate(bodies):
        x = 340 + i*602
        body += [stage(title.upper(), x, 105, 515, None), label(sub, x, 322, 31, MINT)]
        for side, k in enumerate(kinds):
            at = x + (side*2 - 1)*123
            c = {**ids.get(id_, ids["volume"]), "pos": [at, 220],
                 "hit": around(at, 220, 108, 99 if k in ("knob", "selector") else 57), "kind": k}
            if k == "button" and side:
                c["hit"] = around(at, 224, 108, 49)
                c["pos"][1] = 224
            body.append(part(c, energized=bool(side)))
            if k == "jack" and side:
                body.append(disk(at, 220, 16, "#b8a17d", DARK, 3))
    for i, (title, shapes) in enumerate((
        ("WHITE KEY", ("#e9dec3", "#b8ab8e")), ("BLACK KEY", ("#303833", "#1c2521")),
    )):
        x = 440+710*i
        body.append(stage(title, x, 411, 540, None))
        for j, color in enumerate(shapes):
            px = x-150+j*175
            travel = j*11
            body += [rect(px, 472, 127, 156, DARK, STEEL, 2, 4),
                     rect(px+6, 478+travel, 115, 119+travel, color, BLACK, 3, 3),
                     rect(px+6, 597+2*travel, 115, 20-travel, "#746f5e", radius=3),
                     label(("RELEASED", "DEPRESSED")[j], px+64, 664, 25)]
    body += [stage("GLASS / METER / QUALITY", 2365, 411, 1110, None),
             rect(1860, 481, 400, 81, GLASS, STEEL, 2, 5), dots("120 BPM", 2060, 521, 400),
             rect(2300, 481, 156, 84, GLASS, STEEL, 2, 5), seven("55", [2300, 481, 2456, 565], 3),
             part({**ids["overload"], "pos": [2575, 523]}),
             part({**ids["quality_indicator"], "pos": [2750, 523]}, active=False),
             label("QUALITY aperture · reuse LO / HI / ULTRA source assets", 2365, 635, 29, MINT)]
    return "".join(body)


def audio_modal(open_picker=False):
    rows = {c["id"].partition(".")[2]: c for c in INDEX["standalone_settings"]}
    view = [rect(0, 0, WIDTH, HEIGHT, "#0c211dbd"),
            rect(360, 155, 2380, 1480, DARK, STEEL, 4, 18),
            label("AUDIO & MIDI", 415, 242, 52, IVORY, "start"),
            control(rows["audio_backend"]["id"], label("AUDIO BACKEND · SYSTEM DEFAULT", 415, 305, 30, MINT, "start"))]
    values = ("System default", "1 / 2", "Disabled", "Input is disabled", "Device default",
              "256 frames", "Automatic · first available", "All", "120 BPM · applied at once")
    for key, value in zip(AUDIO_ROWS, values):
        c = rows[key]
        l, t, r, b = c["hit"]
        _, y = c["pos"]
        view.append(control(c["id"],
            rect(l+35, t+4, r-l-70, b-t-12, PANEL_INK, "#5b8376", 2, 5)
            + label(c["label"], 425, y, 30, IVORY, "start")
            + label(value, 920, y, 30, MINT, "start")
            + path(f"M2628 {y-5} h24 l-12 13 Z", GOLD, 1, fill=GOLD)))
    view += [control(rows["tempo_source"]["id"], label(
                 "RUNNING · 48 kHz · ACTUAL CALLBACK 256 FRAMES", 415, 1259, 30, IVORY, "start")),
             control(rows["error"]["id"], label(
                 "Device scan · input capabilities unavailable", 415, 1321, 28, GOLD, "start"))]
    for key, caption in (("refresh", "REFRESH"), ("cancel", "CANCEL"), ("apply_done", "DONE")):
        c = rows[key]
        view.append(control(c["id"], part({**c, "kind": "button", "label": caption}, energized=(key == "refresh"))))
    if open_picker:
        l, t, r, _ = rows["menu_choice"]["hit"]
        menu = [rect(l, t, r-l, 264, DARK, STEEL, 3, 8)]
        for i, value in enumerate(("System default", "Interface A", "Interface B", "Earlier / later devices")):
            menu.append(label(value, l+36, t+35+64*i, 30, GOLD if i == 0 else IVORY, "start"))
        view.append(control(rows["menu_choice"]["id"], "".join(menu)))
    return "".join(view)


def finish():
    audited = []
    static = face(audited)
    plates = "".join(control(c["id"], part(c)) for c in INDEX["upper"] if c["id"] != "phones")
    rail = page("rail", show_fx=False)
    grip = page("window")
    host = static + plates + rail
    default = host + page("wheels") + page("global") + grip
    save("default-host", DEFAULT, default)
    save("compact-host", COMPACT, default)
    collapsed_grip = '<g transform="translate(0 -734)">' + grip + "</g>"
    save("collapsed-host", DEFAULT, host + collapsed_grip, (0, 0, WIDTH, FOLD))
    save("layout-3840", 3840, default)
    save("static-plate-default", DEFAULT, static, (0, 0, WIDTH, FOLD))
    save("static-plate-compact", COMPACT, static, (0, 0, WIDTH, FOLD))
    standalone = static + plates + page("standalone") + page("rail")
    save("standalone", DEFAULT, standalone + page("global") + page("wheels") + grip)
    save("upper", DEFAULT, host, (0, 0, WIDTH, FOLD))
    save("window", DEFAULT, host + collapsed_grip, (0, 0, WIDTH, FOLD))
    save("parts-and-states", DEFAULT, state_study(), (0, 0, WIDTH, 750))
    dormant = (rect(0, 0, 900, 340, FACE) + control("phones", disk(450, 138, 34, BLACK, "#728278", 4)
               + disk(450, 138, 15, "#182623")) + label("PHONES", 450, 225, 32)
               + label("Dormant former jack / feedback control is on the board", 450, 276, 24, MINT))
    save("dormant-phones", 600, dormant, (0, 0, 900, 340))
    for surface in INDEX:
        if surface in {"upper", "rail", "standalone", "window", "standalone_settings"}:
            continue
        merged = surface in {"fx", "fx_pins"}
        overlay = page(surface)
        if merged:
            overlay = page("fx") + page("fx_pins")
        if surface in {"global", "keys"}:
            overlay += page("wheels")
        selected = {"fx_pins": "fx", "fx_browser": "fx", "lfo_menu": "lfo"}.get(surface, surface)
        save(surface, DEFAULT, static + plates + page("rail", selected=selected,
             show_fx=surface.startswith("fx")) + overlay + grip)
    save("standalone_settings", DEFAULT, standalone + audio_modal())
    save("audio-and-midi-picker", DEFAULT, standalone + audio_modal(open_picker=True))
    routing = (static + plates + page("rail", selected="macro", show_fx=False) + page("macro")
               + path("M350 1520 C671 1458 744 1040 1236 351", "#182b25", 15)
               + path("M350 1520 C671 1458 744 1040 1236 351", MINT, 7)
               + disk(350, 1520, 16, STEEL, DARK, 4) + disk(1280, 335, 49, "none", MINT, 5))
    save("routing-active", DEFAULT, routing)
    save("rail", DEFAULT, rect(0, 925, WIDTH, 116, DARK) + page("rail"), (0, 925, WIDTH, 116))
    proof_hits = "".join(box(c["hit"], "none", "#eab4f2", 2, 0)
                         for s in ("upper", "global", "wheels", "window") for c in INDEX[s]
                         if c["id"] != "phones")
    proof_hits += "".join(box(hit, "none", "#eab4f2", 2, 0) for hit in HOST_RAIL.values())
    save("default-hit-boxes", DEFAULT, default + proof_hits)
    print(f"Glyph input: Cargo.lock plugin-kit {DOT_SOURCE.parents[3].name}, {DOT_SOURCE.relative_to(DOT_SOURCE.parents[3])}")
    print(f"{len(INDEX)} surface classes, full default {DEFAULT}×{round(HEIGHT*DEFAULT/WIDTH)}, "
          f"minimum {COMPACT}×{round(HEIGHT*COMPACT/WIDTH)}, folded {DEFAULT}×{round(FOLD*DEFAULT/WIDTH)}")
    print("Keyboard default root: 26 natural keys with source-width cut-outs, 18 accidental keys, no shape overlap.")
    for name, bounds, cap in audited:
        assert 0 <= bounds[0] < bounds[2] <= WIDTH and 0 <= bounds[1] < bounds[3] <= FOLD
    margins = []
    for (a, aa, ac), (b, bb, bc) in combinations(audited, 2):
        dx = max(aa[0]-bb[2], bb[0]-aa[2], 0)
        dy = max(aa[1]-bb[3], bb[1]-aa[3], 0)
        # Axis-separated ink boxes. The larger cap height sets the clearance.
        gap = math.hypot(dx, dy)
        margins.append((gap / max(ac, bc), gap, a, b))
    for ratio, gap, a, b in sorted(margins)[:12]:
        print(f"{a} / {b}: {gap * DEFAULT/WIDTH:.2f} px at stock, {gap * COMPACT/WIDTH:.2f} px at compact, {ratio:.2f} cap heights")
    assert all(ratio >= .5 for ratio, *_ in margins), sorted(margins)[:12]
    print(f"Measured {len(audited)} fixed plate captions / {len(margins)} pairs from pinned URW Gothic ink bounds.")


if __name__ == "__main__":
    finish()
