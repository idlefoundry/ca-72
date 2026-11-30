"""Replay Basalt Strata's SVG drawings from the stock geometry and pinned display glyphs."""
import argparse
from collections import Counter
from functools import lru_cache
from html import escape
from math import cos, hypot, radians, sin
from pathlib import Path
import re
import tomllib
from xml.etree import ElementTree

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
PANEL = ROOT / "crates/ca72-panel"
W, H, FOOT, DRAWER = 3108, 1775, 925, 1041
PRINT, MINT, AMBER, DARK = "#f4ecdd", "#a7d9c4", "#ffbe70", "#1d2327"
MATERIALS = tomllib.loads((DESIGN / "materials.toml").read_text())
LAYERS = [(layer["left"], layer["right"], layer["srgb"], layer["label"])
          for layer in MATERIALS["layer"]]
STOCK = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
ART = (PANEL / "src/art.rs").read_text()
WORN = (PANEL / "src/strip/worn.rs").read_text()
SEGMENTS = dict(re.findall(r"\('(.{1})', \"([a-g]*)\"\)", WORN.split("const SEGS:", 1)[1].split("];", 1)[0]))
WAVES = dict(re.findall(r'const (\w+): &str = "(M -?\d[^"]*)";', ART))

# Centres in the editor's drawing coordinates. Lower surfaces retain their original coordinates.
UPPER = {
    "tune": (245, 831), "glide": (630, 831), "a440": (1114, 831),
    "mod_mix": (1440, 831), "quality": (2300, 849), "osc_mod": (1890, 831),
    "osc3_control": (107, 660), "noise_type": (936, 650),
    "ext_volume": (1565, 327), "ext_on": (1360, 327),
    "noise_volume": (1565, 541), "noise_on": (1360, 541),
    "feedback": (1565, 674), "filter_mod": (1810, 738),
    "keyboard_control_1": (2015, 738), "keyboard_control_2": (2220, 738),
    "filter_mode": (1915, 618), "filter_poles": (2115, 618),
    "cutoff": (1824, 283), "emphasis": (2015, 283), "contour_amount": (2220, 291),
    "filter_attack": (1810, 478), "filter_decay": (2015, 478), "filter_sustain": (2220, 478),
    "loudness_attack": (2507, 288), "loudness_decay": (2507, 464),
    "loudness_sustain": (2507, 652), "volume": (2894, 271), "main_output": (2894, 452),
    "osc2_frequency": (496, 432), "osc3_frequency": (496, 644),
    "osc2_timed": (245, 530), "osc3_timed": (245, 731),
}
for n, y in enumerate((247, 432, 644), 1):
    UPPER.update({
        f"osc{n}_range": (245, y), f"osc{n}_waveform": (748, y),
        f"osc{n}_shape_mod": (748, (345, 530, 731)[n - 1]),
        f"osc{n}_volume": (1155, (225, 426, 656)[n - 1]),
        f"osc{n}_on": (1360, (225, 426, 656)[n - 1]),
    })
UPPER["osc1_shape_mod"] = (907, 338)
FIXTURES = {"power": (2980, 835), "lamp": (2785, 835), "overload": (1600, 198),
            "ultra": (2530, 848), "phones": (2894, 645)}
LABELS = {
    "tune": ("TUNE",), "osc_mod": ("OSCILLATOR MODULATION",), "glide": ("GLIDE",),
    "mod_mix": ("MODULATION MIX",), "osc3_control": ("OSC. 3", "CONTROL"),
    "ext_volume": ("EXTERNAL", "INPUT VOLUME"), "noise_volume": ("NOISE VOLUME",),
    "feedback": ("FEEDBACK",), "filter_mode": ("FILTER MODE",), "filter_poles": ("POLES",),
    "filter_mod": ("FILTER", "MODULATION"), "keyboard_control_1": ("KEYBOARD", "CONTROL 1"),
    "keyboard_control_2": ("KEYBOARD", "CONTROL 2"), "cutoff": ("CUTOFF FREQUENCY",),
    "emphasis": ("EMPHASIS",), "contour_amount": ("AMOUNT OF", "CONTOUR"),
    "volume": ("VOLUME",), "main_output": ("MAIN OUTPUT",), "a440": ("A–440",),
    "osc2_frequency": ("FREQUENCY",), "osc3_frequency": ("FREQUENCY",),
}
for stage in ("filter", "loudness"):
    for param, label in (("attack", "ATTACK TIME"), ("decay", "DECAY TIME"), ("sustain", "SUSTAIN LEVEL")):
        LABELS[f"{stage}_{param}"] = (label,)
for n in range(1, 4):
    LABELS.update({f"osc{n}_range": ("RANGE",), f"osc{n}_waveform": ("WAVEFORM",),
                   f"osc{n}_volume": (f"OSCILLATOR –{n}", "VOLUME")})
LABELS.update({p: ("ON",) for p in ("osc1_on", "osc2_on", "osc3_on", "ext_on", "noise_on")})

FONT_DIR = ROOT / "third_party/urw-gothic"
FONTS = [TTFont(FONT_DIR / f"URWGothic-{weight}.otf") for weight in ("Book", "Demi")]
GLYPHS = [font.getGlyphSet() for font in FONTS]
CMAPS = [font.getBestCmap() for font in FONTS]
UPM = FONTS[0]["head"].unitsPerEm
DOTS = []
CAPTIONS = []
STATS = {}


def rect(x, y, w, h, fill, stroke="none", r=0):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def circle(x, y, r, fill, stroke="none"):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def path(d, color, width=2, fill="none"):
    return f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width:g}"/>'


@lru_cache
def glyph(letter, bold):
    name = CMAPS[bold].get(ord(letter), CMAPS[bold][ord("?")])
    shape = GLYPHS[bold][name]
    svg, bounds = SVGPathPen(GLYPHS[bold]), BoundsPen(GLYPHS[bold])
    shape.draw(svg)
    shape.draw(bounds)
    return svg.getCommands(), bounds.bounds, shape.width


def text(label, x, y, size=23, color=PRINT, bold=False, align="center", check=False):
    """Outline URW Gothic and centre the actual ink bounds on the optical baseline."""
    pen_x, outlines, ink = 0, [], []
    for letter in label:
        _, bounds, advance = glyph(letter, bold)
        if bounds:
            outlines.append(f'<use x="{pen_x}" xlink:href="#glyph-{int(bold)}-{ord(letter)}"/>')
            a, b, c, e = bounds
            ink.append((a + pen_x, b, c + pen_x, e))
        pen_x += advance
    if not ink:
        return ""
    a, b, c, d = (min(p[0] for p in ink), min(p[1] for p in ink),
                  max(p[2] for p in ink), max(p[3] for p in ink))
    scale = size / UPM
    origin = x - ({"center": (a + c) / 2, "left": a, "right": c}[align]) * scale
    if check:
        CAPTIONS.append((label, origin + a * scale, y - (d - b) * scale / 2,
                         origin + c * scale, y + (d - b) * scale / 2))
    return (f'<g aria-label="{escape(label, quote=True)}" fill="{color}" '
            f'transform="translate({origin:.4f} {y + (b+d)*scale/2:.4f}) scale({scale:.5f} {-scale:.5f})">'
            f'{"".join(outlines)}</g>')


def dots(label, x, y, pitch=4, align="center"):
    assert all(32 <= ord(letter) < 127 for letter in label), label
    if align == "center":
        x -= (len(label) * 6 - 2) * pitch / 2
    return "".join(circle(x + (i * 6 + c) * pitch, y + (r - 3) * pitch, pitch * .36, AMBER)
                   for i, letter in enumerate(label) for r, bits in enumerate(DOTS[ord(letter) - 32])
                   for c in range(5) if bits & (16 >> c))


def glass(x, y, w, h):
    return rect(x, y, w, h, "#15181a", "#7c827b", 7)


def seven(label, x, y, w, h):
    pitch, cw, ch, t = 44, 44 * .68, 84 * .64, 44 * .19
    hx = t / 2 + 1.3
    y1, y2, y3, y4 = t / 2 + 1.2, ch / 2 - 1.2, ch / 2 + 1.2, ch - t / 2 - 1.2
    geometry = [(hx, 0, cw-2*hx, t), (cw-t, y1, t, y2-y1), (cw-t, y3, t, y4-y3),
                (hx, ch-t, cw-2*hx, t), (0, y3, t, y4-y3), (0, y1, t, y2-y1),
                (hx, ch/2-t/2, cw-2*hx, t)]
    cells = round((w-22)/pitch)
    return "".join(rect(x+w-12-pitch*(cells-i)+(pitch-cw)/2+dx, y+(h-ch)/2+dy, sw, sh,
                        AMBER if segment in SEGMENTS[letter] else "#302921", r=2)
                   for i, letter in enumerate(label.rjust(cells))
                   for segment, (dx, dy, sw, sh) in zip("abcdefg", geometry))


def button(label, x, y, w, h, color=PRINT):
    advance = sum(glyph(ch, True)[2] for ch in label) / UPM
    size = min(25, h * .8, (w - 12) / advance) if label else 0
    return (rect(x-w/2, y-h/2, w, h, "#232c31", "#707977", 6)
            + text(label, x, y, size, color, True))


def knob(x, y, r=54):
    return circle(x, y, r, "#111619", "#78807c") + circle(x, y, r*.73, "#252d31", "#434c4e")


def jack(x, y, r=20):
    return circle(x, y, r, "#75818a") + circle(x, y, r*.57, "#12171a")


def polar(r, angle):
    return r * sin(radians(angle)), -r * cos(radians(angle))


def dial(x, y, r, selector=None):
    out = knob(x, y, r)
    for i, angle in enumerate((-83.75, -50.25, -16.75, 16.75, 50.25, 83.75) if selector else range(-150, 151, 30)):
        if selector in ("filter_mode", "filter_poles") and i in (0, 5):
            continue
        dx, dy = polar(r+12, angle)
        ex, ey = polar(r+19, angle)
        out += path(f"M{x+dx:g} {y+dy:g}L{x+ex:g} {y+ey:g}", "#d2cbbe", 2.5)
        dx, dy = polar(r+37, angle)
        if selector and ("waveform" in selector or selector == "filter_mode"):
            forms = ("LOWPASS", "LOWPASS", "BANDPASS", "HIGHPASS", "NOTCH", "NOTCH") if selector == "filter_mode" else (
                "TRIANGLE", "REVERSE" if selector.startswith("osc3") else "SHARK",
                "SAWTOOTH", "SQUARE", "WIDE", "NARROW")
            out += f'<g transform="translate({x+dx:g} {y+dy:g})">{path(WAVES[forms[i]], PRINT, 2)}</g>'
        elif selector:
            labels = ("LO", "32'", "16'", "8'", "4'", "2'") if "range" in selector else ("", "1", "2", "3", "4", "")
            out += text(labels[i], x+dx, y+dy, 20)
    return out


def frame(h):
    return rect(0, 0, W, h, "#11171a") + rect(15, 0, W-30, h, DARK)


def upper(source=False, standalone=False):
    out = frame(FOOT)
    if not source:
        for a, b, color, heading in LAYERS:
            out += rect(a, 130, b-a, 640, color)
            out += f'<g opacity=".18">{path(f"M{a+8} 134q4 115 1 212t3 220v199", "#78807c", 1)}</g>'
            out += text(heading, (a+b)/2, 155, 27, bold=True)
            if a != 15:
                out += path(f"M{a} 132V768", "#11191b", 3)
        out += text("PERFORMANCE", 407, 831, 20)
        for x, y, label in [(496, 260, "OSCILLATOR –1"), (496, 311, "OSCILLATOR –2"),
                            (496, 522, "OSCILLATOR –3"), (2015, 357, "FILTER CONTOUR"),
                            (2507, 176, "LOUDNESS CONTOUR")]:
            out += text(label, x, y, 21, MINT if "CONTOUR" in label else PRINT, True, check=True)
    else:
        for line in STOCK["line"]:
            x1,y1 = line["from"]; x2,y2 = line["to"]
            out += path(f"M{x1} {y1+130}L{x2} {y2+130}", "#707977", line["width"])
        for caption in STOCK["text"]:
            x, y = caption["at"]
            out += text(caption["text"], x, y+130, caption.get("size", 19))
        for caption in STOCK["title"]:
            out += text(caption["text"], sum(caption["span"])/2, caption["baseline"]+130, 26)
    for c in STOCK["control"]:
        p = c["param"]
        x, y = (c["at"][0], c["at"][1]+130) if source else UPPER[p]
        selector = p.endswith(("_range", "_waveform")) or p in ("filter_mode", "filter_poles")
        small = p in ("filter_mode", "filter_poles")
        if p == "quality":
            symbol = rect(x-12, y-33, 24, 66, "#656c6e", "#909a94", 9)
        elif "size" in c:
            symbol = button("", x, y, *c["size"], MINT)
        elif p.endswith(("_timed", "_shape_mod")):
            symbol = button("", x, y, 60, 24)
            symbol += text("TIMED" if p.endswith("_timed") else "MOD", x+42, y, 19, MINT, align="left", check=not source)
        else:
            symbol = dial(x, y, 38 if small else 50 if selector else 65 if c.get("big") else 54,
                          p if selector else None)
        out += f'<g id="{p}">{symbol}</g>'
        if not source:
            offset = 95 if selector else 94 if c.get("big") else 82
            offset = 38 if "size" in c else offset
            if selector and not small:
                offset = -61
            if p in ("cutoff", "emphasis", "filter_attack", "filter_decay", "filter_sustain"):
                offset = 94
            if p == "contour_amount":
                offset = 110
            if p in ("mod_mix", "tune", "glide"):
                offset = -76
            if p in ("ext_volume", "noise_volume", "feedback"):
                offset = -73 if p == "feedback" else 78 if p == "noise_volume" else -79
            if p.endswith("_volume") and p.startswith("osc"):
                offset = -79
            if p in ("filter_mod", "keyboard_control_1", "keyboard_control_2"):
                offset = 68
            if p == "osc3_control":
                offset = 88
            for j, label in enumerate(LABELS.get(p, ())):
                yy = y - offset + j*25
                out += text(label, x, yy, 21, MINT if ("mod" in p and p != "filter_mode") or
                            p.startswith(("keyboard_control", "filter_attack", "filter_decay", "filter_sustain",
                                          "loudness_")) or p == "contour_amount" else PRINT, check=True)
    for k in FIXTURES:
        x,y = STOCK["fixtures"][k][:2] if source else FIXTURES[k]
        y += 130 if source else 0
        if k in ("lamp", "overload"):
            out += circle(x, y, 12, "#3e3029", "#8c786a")
        elif k == "phones":
            if source:
                out += jack(x, y, 34)
        elif k == "ultra":
            out += glass(x-57, y-29, 114, 58)
        else:
            out += rect(x-22, y-48, 44, 96, "#151b20", "#75818a", 5)
        if not source and k in ("overload", "phones", "power"):
            out += text(k.upper(), x, y-25 if k == "overload" else y-67, 21, check=True)
    if not source:
        for label, x, y in [("WHITE",936,566),("PINK",936,734),("QUALITY",2300,782),
                            ("ULTRA",2350,815),("HI",2255,849),("LO",2340,892),
                            ("OSC. 3",1334,858),("NOISE",1545,858),("ON",1194,831),
                            ("ON",2983,452),("ON",3035,835)]:
            out += text(label, x, y, 21, check=True)
    px, py = STOCK["fixtures"]["plate"]
    out += rect(px, py+130, 261, 82, "#273035", "#75818a", 5) + text("CA-72", px+130.5, py+171, 47, bold=True)
    out += "".join(circle(x, y+130, r, "#22292d", "#75818a") for x,y,r in STOCK["fixtures"]["screws"])
    if standalone:
        x = W-px-261
        out += glass(x+6, py+136, 249, 70)
        for i, label in enumerate(("TYPING", "MIDI", "PANIC")):
            cx, cy = x+318+i*100, py+171
            out += button("" if i == 0 else label, cx, cy, 86, 62)
            if i == 0:
                out += rect(cx-23, cy-14, 46, 28, "none", PRINT, 4)
                out += "".join(rect(cx-17+c*6, cy-8+r*6, 3.4, 3.4, PRINT)
                               for r in range(2) for c in range(6))
                out += rect(cx-11, cy+5.5, 22, 3.4, PRINT)
    return out


def rail(standalone=False):
    src = (PANEL / "src/strip.rs").read_text()
    table = "KEYS_FX" if standalone else "KEYS"
    block = src.split(f"const {table}:", 1)[1].split("];", 1)[0]
    keys = re.findall(r"\((\d+).0, (\d+).0, BarTarget::(\w+)\)", block)
    labels = {"Prev": "‹", "Next": "›", "Star": "★", "Keyboard": "KEYS", "Mpe": "EXP", "Settings": "⚙"}
    out = rect(15, FOOT, W-30, DRAWER-FOOT, "#222b30")
    out += glass(262, 955, 1582 if standalone else 1682, 50)
    for x, w, name in keys:
        x, w = int(x), int(w)
        label = labels.get(name, name.upper())
        out += button("" if name in ("Prev", "Next", "Star", "Settings") else label, x, 980, w, 62)
        if name in ("Prev", "Next"):
            side = -1 if name == "Prev" else 1
            out += path(f"M{x-side*6:g} 968l{side*12:g} 12l{-side*12:g} 12", PRINT, 3)
        if name == "Star":
            points = [polar(14 if i % 2 == 0 else 6.5, i*36) for i in range(10)]
            out += path("M" + "L".join(f"{x+a:g} {980+b:g}" for a,b in points) + "Z", PRINT, 1.5)
        if name == "Settings":
            out += circle(x, 980, 13, "none", PRINT) + circle(x, 980, 4, "none", PRINT)
            for a in range(0, 360, 45):
                dx, dy = polar(17, a)
                out += circle(x+dx, 980+dy, 2.3, PRINT)
    STATS[f"{table} buttons"] = len(keys)
    return out


def grip(expanded):
    width, height, bottom = (90, 60, H) if expanded else (44, 44, DRAWER)
    x = W-width
    return "".join(path(f"M{x+width-d} {bottom-4}l{d-4} {-min(height-8, d-4)}", "#b4b8ad", 2)
                   for d in (10, 19, 28))


def lower(groups, page, macros=False):
    out = rect(15, DRAWER, W-30, H-DRAWER, DARK)
    spans = {
        "global": [(370, 976, "VOICES"), (976, 2370, "STEREO"), (2370, 3080, "OUTPUT")],
        "keys": [(370, 3093, "")],
        "lfo": [(370+i*677.5, 370+(i+1)*677.5, "") for i in range(4)],
        "exp": [(370, 700, ""), (700, 1920, "PRESSURE"), (1920, 3080, "TIMBRE")],
    }
    for i, (x, end, label) in enumerate(spans[page]):
        out += rect(x, DRAWER, end-x-2, 728, ("#2e3b38", "#29343a", "#303b39", "#28343a")[i])
        if label:
            out += text(label, (end+x)/2, 1731 if page == "global" else 1352, 31, MINT, True)
    if page == "global":
        for x, name in [(673, "MODE"), (1418, "VOICES PLAYED AS"), (1928, "PLACEMENT"), (2736, "AUTO GAIN")]:
            out += text(name, x, 1080, 25)
    if page == "exp":
        out += text("VELOCITY", 2500, 1413, 31, MINT, True)
    left = "macro" if macros else "wheels"
    out += parts(groups[left] + ([] if page == "keys" else groups[page]), left + " " + page)
    if page == "keys":
        out += keyboard()
        out += parts([item for item in groups["keys"] if item["id"] in ("keyboard_range", "octave_down", "octave_up")], "keys")
    return out


def keyboard():
    width = (3038-414)/26
    blacks = {1: -.12, 3: .12, 6: -.15, 8: 0, 10: .15}
    white_parts, black_parts = [], []
    pos = 414
    for note in range(41, 85):
        if note % 12 in blacks:
            mid = pos-1+blacks[note % 12]*width
            black_parts.append(rect(mid-width/4, 1122, width/2, 606*.66, "#20272b", "#0a0e10", 3))
        else:
            white_parts.append(rect(pos, 1122, width-2, 606, "#e5ded1", "#81847e", 2))
            pos += width
    assert len(white_parts) == 26 and len(black_parts) == 18
    return rect(403, 1110, 2646, 630, "#111619", "#78807c", 3) + "".join(white_parts + black_parts)


def parts(items, name):
    out = []
    for item in items:
        k, kind, label = (item[key] for key in ("id", "kind", "label"))
        x, y = item["pos"]
        label = {"octave_down": "−", "octave_up": "+"}.get(k, label)
        a,b,c,d = item["hit"]
        w,h = c-a,d-b
        if kind == "display":
            draw = glass(a,b,w,h)
            if label in ("MODULATES", "INPUT", "LAST"):
                draw += text(label, x, b-21, 22, MINT)
        elif kind in ("knob", "selector"):
            draw = dial(x, y, 50 if kind == "selector" else 54, "osc1_waveform" if kind == "selector" else None)
            label = re.sub(r"^LFO \d ", "", label).partition(" (")[0]
            if not k.startswith("macro"):
                draw += text(label, x, y-(109 if name.endswith(("lfo", "exp", "arp")) else 90), 24, MINT if "lfo" in name else PRINT)
        elif kind == "wheel":
            draw = rect(a,b,w,h,"#131819","#707977",12)
            draw += "".join(path(f"M{a+12:g} {row:g}H{c-12:g}", "#596366", 3)
                            for row in range(int(b+20), int(d-12), 15))
            draw += text("MOD." if k == "mod_wheel" else "PITCH", x, d+22, 21)
        elif kind == "jack":
            draw = jack(x, y, 14 if k.startswith("macro") else 20)
            if k.startswith("lfo"):
                draw += text("OUT", x, y-44, 20, MINT)
            if k == "velocity_jack":
                draw += text("VELOCITY", 206, y-24, 22, MINT)
        elif kind == "lamp":
            draw = circle(x,y,7,"#42362d","#7e756a")
        elif k == "note_priority":
            draw = button("",x,y,w,h)
            draw += text("PRIORITY", 113, y, 20) + text("LAST", x, y-39, 20)
            draw += text("LOW", x-66, y+33, 19) + text("HIGH", x+60, y+33, 19)
        elif k in ("retrigger", "glide_on", "decay_on"):
            draw = button("",x,y,w,h) + text(label, 123, y, 21) + text("ON", x+57, y+26, 19)
        else:
            label = re.sub(r"^LFO \d ", "", label).partition(" (")[0]
            if k.endswith("_polarity"):
                label = "UNI"
            if k.endswith("_mode") and k.startswith("lfo"):
                draw = button("", x,y,w,h) + text("FREE", x, y-42, 18, MINT)
                draw += text("RETRIG", x-28, y+43, 18, MINT) + text("ENV", x+48, y+43, 18, MINT)
            else:
                draw = button(label, x,y,w,h)
            if k.endswith("_on") and k.startswith("lfo"):
                draw = button("",x,y,60,24) + text("LFO " + k[3],x+104,y,24,MINT,True)
        out.append(f'<g id="{escape(k)}">{draw}</g>')
    return "".join(out)


def browser(midi=False, edit=False):
    out = rect(15, DRAWER, 3078, H-DRAWER, "#293238")
    for x, y, w, h, label in [(63,51,687,47,"FIND"), (63,110,687,597,""),
                               (814,51,1476,656,"MIDI LEARN" if midi else "PRESETS"),
                               (2354,244,678,463,"")]:
        out += glass(x,DRAWER+y,w,h)
        if label:
            out += text(label,x+8,DRAWER+31,26,align="left",bold=True)
    out += text("PRESET",2354,DRAWER+31,26,align="left",bold=True)
    for col,row,label in [(0,0,"INIT"), (1,1,"RENAME"), (2,1,"TAGS"), (3,1,"DELETE"), (4,1,"REVERT"),
                          (1,2,"SAVE AS"), (2,2,"RESTORE"), (3,2,"MIDI LEARN"), (4,2,"CLOSE")]:
        x = 2965 if col == 0 else (2422,2603,2784,2965)[col-1]
        y = DRAWER + (31,99,197)[row]
        out += button(label,x,y,164 if col else 127,61 if col else 42)
    if midi:
        for n, (label, cc) in enumerate([("TUNE",""), ("GLIDE","CC 05"), ("CUTOFF FREQUENCY","CC 74"), ("PRESET NEXT","")]):
            y = DRAWER+51+(11+9*n+3)*4
            out += dots(label,822,y,4,"left") + dots(cc,1494,y,4,"left")
        out += dots("LEARN",2370,DRAWER+310,4,"left") + dots("REMOVE",2370,DRAWER+350,4,"left")
    else:
        for label,x in [("ALL",827),("FACTORY",946),("MINE",1210),("FAVOURITES",1360)]:
            out += dots(label,x,DRAWER+67,4,"left")
        for n, label in enumerate(("Bass", "Lead", "Pad")):
            out += dots(label.upper(),75,DRAWER+167+n*36,4,"left")
        for n, label in enumerate(("INIT", "HORN BLOOM")):
            out += dots(label, 918, DRAWER+107+n*36, 4,"left")
        if edit:
            out += dots("SAVE AS",2366,DRAWER+265,4,"left") + dots("NAME: HORN BLOOM",2366,DRAWER+305,4,"left")
            out += dots("ENTER TO SAVE",2366,DRAWER+345,4,"left") + dots("ESC TO CANCEL",2366,DRAWER+385,4,"left")
    return out


def menu(x, y, title, columns, size=31.08, right=True, bottom=H):
    """Apply the source row and anchor rules to fixed specimen content."""
    widths = [max((sum(glyph(c, False)[2] for c in row.lstrip("@")) for row in col),default=0)*size/UPM
              + 3.2*size for col in columns]
    widths[-1] += max(0, sum(glyph(c,True)[2] for c in title)*size/UPM-sum(widths))
    w,h = sum(widths), size*(2*(max(map(len, columns))+1)+.4)
    x = min(max(0, x-w if right else x), W-w)
    y = min(y, bottom-h)
    out = rect(x,y,w,h,"#232b2e","#7e786b",6)
    out += rect(x,y,w,2*size,"#15181a","none",6)
    out += text(title,x+size*.8,y+size,size*.82,AMBER,True,"left")
    for width, column in zip(widths, columns):
        for i,label in enumerate(column,1):
            head = label.startswith("@")
            out += text(label.lstrip("@"),x+(0.8 if head else 1.45)*size,y+(2*i+1)*size,
                        size*(.8 if head else 1), "#b8c8c0" if head else PRINT,head,"left")
        x += width
        if x < W:
            out += path(f"M{x:g} {y+2*size:g}V{y+h:g}", "#555c58", 1)
    return out


def fx(pins=False, listing=False, parameters=False):
    out = rect(372,DRAWER,2708,370 if pins else 170,"#343e43")
    for i in range(4):
        mid = 372+(3080-372-205)/4*(i+.5)
        x = mid-285
        out += glass(x,1096,400,50) + button("ON", x+495,1121,150,60)
        out += text(f"SLOT {i+1}", x+200,1070,23)
        if pins:
            for p in range(4):
                cx = x+570/4*(p+.5)
                out += glass(cx-570/8,1217,570/4,40) + knob(cx,1329,45)
                out += path(f"M{cx+48:g} 1234l6 6 6 -6", PRINT, 2)
    out += button("LOCK",2980,1121,150,60)
    if listing:
        x,y = 380,1211
        out += rect(x,y,1480,540,"#252f33","#747b72",7) + glass(x+20,y+20,1440,500)
        lines = ("PARAMETERS", "FIND                                       ALL   PINNED", "MIX", "DECAY") if parameters else (
            "ADD EFFECT", "FIND                         NAME MAKER TYPE RECENT",
            "NAME                     MAKER          TYPE       FMT",
            "REVERB                   EXAMPLE        REVERB     CLAP")
        for row,s in enumerate(lines):
            out += dots(s,x+32,y+50+40*row,4,"left")
    return out


def audio(choices=False):
    out = rect(0,0,W,H,"#0b1013")[:-2] + ' opacity=".72"/>'
    out += rect(360,155,2380,1480,"#243036","#71807c",20)
    out += text("AUDIO & MIDI",415,240,52,AMBER,True,"left")
    out += text("Click a value to choose; Tab selects a setting; Enter opens its list",415,308,31,PRINT,False,"left")
    for i, (label, value) in enumerate([
        ("OUTPUT DEVICE","System default"), ("OUTPUT CHANNELS","1 / 2"),
        ("EXTERNAL INPUT","DISABLED"), ("INPUT CHANNELS","Input is disabled"), ("SAMPLE RATE","Device default"),
        ("BUFFER REQUEST","256 frames"), ("MIDI INPUTS","Automatic"), ("MIDI CHANNEL","ALL"), ("TEMPO","120 BPM"),
    ]):
        y = 390+90*i
        out += rect(395,y,2310,78,"#15181a","none",8) + text(label,425,y+39,30,"#b7c5bf",False,"left")
        out += text(value,920,y+39,33,PRINT,False,"left") + path(f"M2628 {y+31}h24l-12 16Z", AMBER, 1, AMBER)
    out += text("RUNNING",415,1250,34,AMBER,True,"left")
    for x, width, name in ((405,285,"REFRESH"),(2030,305,"CANCEL"),(2375,315,"DONE")):
        out += rect(x,1510,width,75,"#3a3022","#7e786b",8)
        out += text(name,x+44,1547.5,35,AMBER,False,"left")
    if choices:
        out += rect(895,480,1810,264,"#283034","#71807c",8)
        for i, item in enumerate(("System default", "Built-in Output", "USB Audio")):
            out += text(item,921,512+i*64,30,PRINT,False,"left")
    return out


def study():
    out = rect(20,18,3068,614,"#2d3d37","#75818a",8)
    out += text("PARTS AND DISPLAY STATES · VECTOR STUDY",80,65,29,bold=True,align="left")
    for x, label, drawing in [
        (165,"POT",dial(165,200,54)), (465,"SELECTOR",dial(465,200,50,"osc1_waveform")),
        (765,"ROCKER",button("ON",765,200,108,50)), (1065,"TOGGLE",path("M1065 222l15 -48",PRINT,12)),
        (1365,"TIMED / MOD KEY",button("",1365,200,60,24)), (1665,"TAB",button("GLOBAL",1665,200,104,62)),
        (1965,"JACK",jack(1965,200,24)), (2265,"LAMP",circle(2265,200,22,"#ab672c","#554437")),
        (2565,"SCREW",circle(2565,200,20,"#454f52","#86908c")+path("M2555 200h20m-10 -10v20",PRINT)),
        (2865,"WHEEL",rect(2820,147,90,106,"#242929","#818782",18)+path("M2827 197h76",PRINT,3)),
    ]:
        out += drawing+text(label,x,288,23)
    for x,y,label,fill in [(175,360,"WHITE RELEASED","#e5ded1"),(490,371,"WHITE DEPRESSED","#d9cfbf"),
                           (805,360,"BLACK RELEASED","#232a2e"),(1120,371,"BLACK DEPRESSED","#232a2e")]:
        out += rect(x-30,y,110,185-(y-360),fill,"#7c827b",3) + text(label,x+25,585,22)
    out += glass(1320,400,310,70) + dots("F2 - C6",1475,435,5)
    out += text("DOT MATRIX",1475,539,23)
    out += glass(1710,393,154,84) + seven("120",1710,393,154,84)
    out += text("SEVEN SEGMENT",1787,539,23)
    out += glass(2030,393,360,84) + text("QUALITY OPENING",2210,539,23)
    out += circle(2100, 431, 22, "none", "#b09166") + path("M2078 431h44m-22 -22v44", "#b09166", 2)
    out += circle(2210, 431, 13, "#9b6738", "#ce9359")
    out += path("M2300 451v-39m-16 4h32m-32 9h32m-32 9h32m-32 9h32", "#8ea4c1", 3)
    for x, mode in ((2100, "LO"), (2210, "HI"), (2300, "ULTRA")):
        out += text(mode, x, 492, 20, AMBER)
    out += jack(2695,432,34) + text("PHONES · DORMANT",2695,539,23)
    return out


def draw(root, name, body, desc, h=H, top=0, width=1380):
    height = round(width*h/W)
    # Reuse the shipped font's outlines within each self-contained drawing.
    used = sorted({(int(b), int(code)) for b, code in re.findall(r"#glyph-([01])-(\d+)", body)})
    definitions = "".join(f'<path id="glyph-{bold}-{code}" d="{glyph(chr(code), bool(bold))[0]}"/>'
                          for bold, code in used)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 {top} {W} {h}">\n'
           f'<title>CA-72 Basalt Strata · {escape(name)}</title>\n<desc>{escape(desc)}</desc>\n<defs>{definitions}</defs>\n{body}\n</svg>\n')
    (root / f"{name}.svg").write_text(svg)


def upper_hits():
    areas = []
    for item in STOCK["control"]:
        key = item["param"]
        x, y = UPPER[key]
        radius = 0
        if key == "quality":
            x0, y0, x1, y1 = x-58, y-64, x+28, y+64
        elif "size" in item:
            w, h = item["size"]
            x0, y0, x1, y1 = x-w/2-4, y-h/2-4, x+w/2+4, y+h/2+4
        elif key.endswith(("_timed", "_shape_mod")):
            x0, y0, x1, y1 = x-36, y-18, x+69, y+18
        else:
            radius = (60 if key.endswith(("_range", "_waveform")) or key in ("filter_mode", "filter_poles")
                      else 73 if item.get("big") else 62)
            x0, y0, x1, y1 = x-radius, y-radius, x+radius, y+radius
        areas.append((key, (x0, y0, x1, y1), radius))
    x, y = FIXTURES["power"]
    areas.append(("power", (x-26, y-64, x+26, y+64), 0))
    for i, (key, box, rad) in enumerate(areas):
        x0, y0, x1, y1 = box
        assert 15 <= x0 < x1 <= W-15 and 130 <= y0 < y1 <= FOOT, (key, box)
        for other, (a,b,c,d), r in areas[:i]:
            if max(a,x0) >= min(c,x1) or max(b,y0) >= min(d,y1):
                continue
            if rad and r:
                assert hypot((x0+x1-a-c)/2, (y0+y1-b-d)/2) >= rad+r, (key, other)
            elif rad or r:
                ax, ay, cx, cy = (a,b,c,d) if rad else box
                px, py = (x0+rad,y0+rad) if rad else (a+r,b+r)
                assert hypot(max(ax-px,0,px-cx), max(ay-py,0,py-cy)) >= rad+r, (key, other)
            else:
                raise AssertionError((key, other, "rectangular overlap"))
    print(f"upper hit bodies: {len(areas)} source-shaped areas inside the face; 0 body overlaps")


def verify_svg(root):
    drawings = sorted(root.glob("*.svg"))
    for drawing in drawings:
        svg = ElementTree.parse(drawing).getroot()
        view = list(map(float, svg.attrib["viewBox"].split()))
        assert svg.attrib["width"] == "1380"
        assert round(1380*view[3]/view[2]) == int(svg.attrib["height"])
        ids = [el.attrib["id"] for el in svg.iter() if "id" in el.attrib]
        assert len(ids) == len(set(ids)), drawing
        for el in svg.iter():
            reference = el.get("{http://www.w3.org/1999/xlink}href")
            if reference:
                assert reference[1:] in ids, (drawing, reference)
    print(f"SVG proofs: {len(drawings)} XML documents and local references OK")

def main(args):
    global DOTS
    font = args.dot_source.read_text()
    block = font.split("const ASCII:",1)[1].split("= [",1)[1].split("];",1)[0]
    DOTS = [[int(v, 16) for v in line.split(", ")] for line in re.findall(r"\[((?:0x[0-9A-F]{2}, ){6}0x[0-9A-F]{2})\]",block)]
    assert len(DOTS) == 95 and len(SEGMENTS) == 18
    snapshot = tomllib.loads(args.inventory.read_text())
    groups = {name: [c for c in snapshot["controls"] if c["surface"] == name]
              for name in {c["surface"] for c in snapshot["controls"]}}
    assert len(snapshot["controls"]) == 449
    assert len({c["id"] for c in snapshot["controls"]}) == 449
    assert set(UPPER) == {c["param"] for c in STOCK["control"]}
    root = args.output
    root.mkdir(parents=True, exist_ok=True)
    upper_hits()
    face = upper()
    ratios = []
    for i, (a,x0,y0,x1,y1) in enumerate(CAPTIONS):
        for b,l,t,r,bot in CAPTIONS[:i]:
            gap = max(t-y1,y0-bot,l-x1,x0-r)
            ratio = gap / min(y1-y0, bot-t)
            assert ratio >= .5, (a,b,gap)
            ratios.append(ratio)
    print(f"tracked upper captions: {len(CAPTIONS)}; minimum box gap {min(ratios):.3f} cap heights")
    plugin, standalone = face+rail(), upper(standalone=True)+rail(True)
    global_page = lower(groups, "global")
    base = plugin+global_page+grip(True)
    draw(root,"default",base,"Expanded plug-in with GLOBAL and wheels. Face uses five adjacent audio-stage bands. Wells left blank.")
    draw(root,"compact",plugin+grip(False),"Rail retained; lower surfaces clipped at y=1041; compact grip at drawing x=3064.",DRAWER)
    draw(root,"standalone",standalone+global_page+grip(True),"Standalone tempo corner and FX rail; same lower geometry.")
    for page in ("keys","lfo","exp"):
        body = plugin+lower(groups,page,page == "lfo")+grip(True)
        draw(root,page,body,"LFO specimen demonstrates local MACRO swap." if page == "lfo" else "Stock lower geometry; live wells blank.")
    draw(root,"arp",base+rect(372,1041,2708,265,"#37423e")+text("ARP",555,1074,22)+text("DIRECTION",1114,1074,22)+parts(groups["arp"],"arp"),
         "ARP drops from the rail over GLOBAL; left column stays visible.")
    for name,midi,edit in [("presets",False,False),("midi-list",True,False),("preset-edit",False,True)]:
        draw(root,name,base+browser(midi,edit),"Settled preset drawer. Dot-matrix values are study content.")
    settings = [["@LOOK","REALISTIC","CLASSIC","@LETTERING","STANDARD","LARGE","@TICKS & TITLES","STANDARD","QUIET"],
                ["@FREQUENCY DIALS","SEMITONES","HARDWARE","@WINDOW","SIZE…","WHAT'S NEW…","HOVER CABLES: ON"],
                ["@MOD WHEEL SOURCE","MOD WHEEL…","@MPE","INPUT & TIMBRE…"]]
    draw(root,"settings",base+menu(3055,1017,"SETTINGS · CA-72 0.3.2",settings),
         "Full settings menu on a stock expanded plug-in. Anchored below the rail's settings key; font-dependent widths.")
    draw(root,"standalone-settings",standalone+global_page+menu(3055,1017,"SETTINGS · CA-72 0.3.2",
         settings+[["@STANDALONE","AUDIO & MIDI…","@AGENTS","ALLOW","OFF",
                    "COPY SETUP: CLAUDE CODE","COPY SETUP: JSON FOR OTHER APPS"]]),
         "Standalone settings specimen with source-dependent production and agent sections.")
    draw(root,"settings-wheel",base+menu(3055,1017,"MOD WHEEL SOURCE · ALL CHANNELS",[
         ["CC 1 · MODULATION WHEEL","CC 2 · BREATH","CC 4 · FOOT","CC 11 · EXPRESSION",
          "CC 74 · TIMBRE / MPE Y","CHANNEL AFTERTOUCH","POLYPHONIC AFTERTOUCH · MAX HELD","OTHER…"]]),
         "Mod wheel source menu. OTHER opens controller ranges and then eligible or reserved CC rows.")
    draw(root,"compact-settings",plugin+grip(False)+menu(3055,1017,"SIZE",[["75%","100%","125%","150%","200%","FIT TO SCREEN"]], bottom=DRAWER),
         "Compact menu specimen showing the clamped SIZE submenu against the rail foot.",DRAWER)
    draw(root,"parameter-menu",base+menu(748,432,"OSCILLATOR-2 WAVEFORM · NO MIDI CONTROLLER",
         [["MIDI LEARN","REMOVE MIDI ASSIGNMENT","MIDI ASSIGNMENTS…","@WAVEFORM","STEPPED","CONTINUOUS"]], right=False),"Context menu beside the relocated waveform selector.")
    popup = rect(1749.2,369,149.6,184.8,"#263337","#789b8d",6)+knob(1824,454.8,41.8)+text("+25%",1824,516,24,MINT)
    draw(root,"modulation-drag",base+path("M88 1428C128 1308 1634 935 1894 421",MINT,4)+circle(1824,283,68,"none",MINT),
         "VELOCITY cord drag over CUTOFF. Drawn only during the patch gesture.")
    draw(root,"modulation-depth",base+circle(1824,283,68,"none",MINT)+popup,
         "One-dial depth popup for an assigned VELOCITY source. Anchored under the relocated knob.")
    draw(root,"value-entry",base+glass(1732,259,184,48)+dots("440",1790,283,4)+text("Hz",1885,283,17),
         "Numeric entry replaces the cutoff knob's floating centre field. Sample value belongs to the overlay.")
    draw(root,"fx",standalone+global_page+fx(True),"Four standalone effects and pin fields. Empty fields show geometry only.")
    draw(root,"fx-browser",standalone+global_page+fx(listing=True),"Effect list hangs from slot one at y=1211. Rows illustrate the source's list.")
    draw(root,"fx-parameters",standalone+global_page+fx(listing=True,parameters=True),
         "Slot-one PARAMETERS specimen with the same hanging list envelope as the effect browser.")
    draw(root,"settings-mpe",base+menu(3055,1017,"MPE",
         [["@MPE INPUT","AUTO","LOWER ZONE","OFF","@TIMBRE REST","CENTERED ON 64","FROM 0","FROM THE NOTE'S START"]]),
         "MPE submenu opened below the same settings anchor.")
    draw(root,"audio-midi-choices",standalone+global_page+audio(choices=True),
         "Example output-device list on the first Audio & MIDI row; actual rows depend on backend inventory.")
    draw(root,"audio-midi",standalone+global_page+audio(),"Standalone modal with dimmed editor, nine capability rows and footer. Illustrative device values.")
    notice = rect(360,155,2380,1480,"#253035","#70807a",18)+text("WHAT'S NEW",425,237,48,AMBER,True,"left")
    notice += rect(400,310,2312,1110,"#15181a")+rect(2692,340,10,240,"#82715c")+button("CLOSE",2532.5,1510,315,75)
    draw(root,"notices",base+rect(0,0,W,H,"#10171c")[:-2]+' opacity=".55"/>'+notice,
         "Release notes modal specimen. Scroll well, thumb and close action. Native standalone startup error is inventoried separately.")
    CAPTIONS.clear()
    stock = (upper(source=True)+rail()).replace('id="', 'id="stock-')
    theme = face+rail()
    draw(root,"source-comparison",stock+f'<g transform="translate(0 {DRAWER+65})">{theme}</g>'
         + text("STOCK GEOMETRY ABOVE · BASALT STRATA BELOW",1554,DRAWER+32.5,24,bold=True),
         "Same coordinate scale. Live source position above and proposed position below. Complete movement table in placement.tsv.",2*DRAWER+65)
    draw(root,"part-study",study(),"Unlit plate parts and illustrative dynamic variants. Geometry sketches for later same-rig studies.",650)
    with (root / "placement.tsv").open("w") as f:
        print("id\tstock_x\tstock_y\tbasalt_x\tbasalt_y\tdx\tdy\thit_basis", file=f)
        for c in STOCK["control"]:
            k = c["param"]
            x,y = c["at"]
            y += 130
            a,b = UPPER[k]
            basis = ("toggle bbox" if k == "quality" else "rocker bbox +4" if "size" in c else
                     "asymmetric key bbox" if k.endswith(("_timed","_shape_mod")) else
                     "selector body + legend hits" if k.endswith(("_range","_waveform")) or k in ("filter_mode","filter_poles") else
                     f'circle radius {73 if c.get("big") else 62}')
            print(k,x,y,a,b,a-x,b-y,basis,sep="\t",file=f)
        for k,(a,b) in FIXTURES.items():
            x,y = STOCK["fixtures"][k][:2]
            y += 130
            print(k,x,y,a,b,a-x,b-y,"fixture" if k != "power" else "52 × 128 rectangle",sep="\t",file=f)
        for key in ("plate", "screws"):
            rows = STOCK["fixtures"][key] if key == "screws" else [STOCK["fixtures"][key]]
            for i, row in enumerate(rows,1):
                x,y = row[:2]
                print(f"{key}.{i}",x,y+130,x,y+130,0,0,"static fixture",sep="\t",file=f)
    print(f"upper: {len(UPPER)} stock ids, {len(FIXTURES)+5} fixture placements; 0 missing, 0 extra")
    print("rails:", STATS)
    print("lower planning records:", dict(sorted(Counter(c["surface"] for page in
          ("global","wheels","keys","lfo","exp","macro","arp") for c in groups[page]).items())))
    print("44 keyboard keys: 26 white and 18 black, including source offsets")
    verify_svg(root)
    print("stock width 1380; expanded height 788; compact height 462")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--dot-source", required=True, type=Path)
    parser.add_argument("--output", default=DESIGN / "proofs", type=Path)
    main(parser.parse_args())
