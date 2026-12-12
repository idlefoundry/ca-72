"""Project vector type and etched instrument divisions at 2x the print resolution."""

import functools
import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
work = Path(os.environ["ORRERY_WORK"])
work.mkdir(exist_ok=True)
s = json.loads(Path("spec.json").read_text())
C = s["controls"]
Q = s["texture_scale"]
W, H = s["width"] * Q, s["height"] * Q
# Index 0 is bare stock, other indices are filled intaglio, inlaid metal or ink.
ink = Image.new("L", (W, H))
D = ImageDraw.Draw(ink)
F = "/System/Library/Fonts/Supplemental/"
fonts = [
    F + "DIN Alternate Bold.ttf",
    F + "Baskerville.ttc",
    str(ROOT.parents[1] / "third_party/jost/Jost-600-Semi.ttf"),
    F + "Georgia.ttf",
]


@functools.lru_cache(None)
def font(face, size):
    return ImageFont.truetype(fonts[face], round(size * Q))


def p(x, y, r, a):
    return x + math.sin(math.radians(a)) * r, y - math.cos(math.radians(a)) * r


def line(pts, t=2, col=1):
    D.line([(round(x * Q), round(y * Q)) for x, y in pts], fill=col, width=round(t * Q), joint="curve")


def radial(x, y, r, R, a, t=2, col=1):
    line([p(x, y, r, a), p(x, y, R, a)], t, col)


def text(value, x, y, size, col=1, face=0, spacing=1.6, angle=0, maxw=None):
    f = font(face, size)
    adv = [f.getlength(ch) for ch in value]
    w = sum(adv) + (len(value) - 1) * spacing * Q
    if maxw and w > Q * maxw:
        return text(value, x, y, size - 1, col, face, spacing, angle, maxw)
    u = Image.new("L", (math.ceil(w + 12 * Q), size * Q * 2))
    dr = ImageDraw.Draw(u)
    xx = 6 * Q
    for a, ch in zip(adv, value):
        dr.text((xx, size * Q), ch, fill=255, font=f, anchor="lm")
        xx += a + spacing * Q
    u = u.crop(u.getbbox())
    if angle:
        u = u.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=True)
    # Keep anti-aliased typography in separate print layers for the map conversion.
    mask = layers[col]
    mask.paste(255, (round(x * Q - u.width / 2), round(y * Q - u.height / 2)), u)


layers = {i: Image.new("L", ink.size) for i in (1, 2, 3, 4)}


def arcwords(st, x, y, r, mid, size, col, step, face=0, rev=False):
    for j, ch in enumerate(st):
        if ch == " ":
            continue
        a = mid + (j - (len(st) - 1) * 0.5) * step * (-1 if rev else 1)
        text(ch, *p(x, y, r, a), size, col, face, 0, a - (180 if rev else 0))


def heading(st, x, y, span):
    text(st, x, y, 36, 2, 0, 4)
    w = font(0, 36).getlength(st) / Q / 2 + len(st) * 2 + 27
    for side in [-1, 1]:
        line([(x + side * w, y), (x + side * span, y)], 2, 2)
        a = x + side * w
        D.polygon(
            [(a * Q, (y - 5) * Q), ((a + 6) * Q, y * Q), (a * Q, (y + 5) * Q), ((a - 6) * Q, y * Q)], fill=2
        )


for h, x, y, span in [
    ("OSCILLATOR  I", 642, 198, 410),
    ("OSCILLATOR  II", 1920, 161, 475),
    ("OSCILLATOR  III", 3198, 198, 410),
    ("MIXER", 642, 739, 411),
    ("TUNING  &  MODULATION", 642, 1174, 440),
    ("PERFORMANCE", 642, 1574, 430),
    ("FILTER CONTOUR", 3196, 915, 420),
    ("LOUDNESS CONTOUR", 3196, 1271, 420),
    ("VCA   /   OUTPUT", 3196, 1620, 420),
]:
    heading(h, x, y, span)
shapes = [
    [(0, 10), (13, -9), (26, 10)],
    [(0, 10), (13, -9), (13, 0), (26, 10)],
    [(0, 10), (26, -9), (26, 10)],
    [(0, 10), (0, -9), (13, -9), (13, 10), (26, 10)],
    [(0, 10), (0, -9), (8, -9), (8, 10), (26, 10)],
    [(0, 10), (0, -9), (5, -9), (5, 10), (26, 10)],
]
for id, c in C.items():
    x, y = c["pos"]
    w, h = c["size"]
    r = w / 2
    label = c.get("caption", c["label"])
    if c["kind"] == "selector":
        for i, d in enumerate(c["detents"]):
            a = d["angle"]
            u, v = d["pos"]
            radial(x, y, r + 4, r + 13, a, 3, 2)
            if "waveform" in id:
                pattern = [(0, 10), (0, -9), (26, 10)] if id == "osc3_waveform" and i == 1 else shapes[i]
                line([(u + dx - 13, v + dy) for dx, dy in pattern], 3)
            else:
                text(d["state"].replace("′", "'"), u, v, 25, 1, 0, 0.3)
        text(label, x, y + (125 if y == 379 else 106), 30, 1)
    if c["kind"] == "knob" and id != "cutoff":
        for n in range(31):
            a = -140 + n * 280 / 30
            radial(
                x,
                y,
                r + 5,
                r + (19 if n % 3 == 0 else 12),
                a,
                3 if n % 3 == 0 else 1.7,
                1 if n % 3 == 0 else 2,
            )
        if not id.startswith("osc"):
            for a, v in [(-135, "0"), (135, "10")]:
                text(v, *p(x, y, r + 33, a), 18, 2, 0, 0.5)
        text(label, x, y + (125 if y == 379 else 106 if y == 305 else r + 44), 30, 1, 0, 1.3)
    if c["kind"] == "switch":
        if id in ("osc_mod", "osc3_control", "a440", "main_output"):
            text(label, x - 199, y, 28, 1, 0, 1.8, maxw=234)
        elif id == "noise_type":
            text("WHITE", x - 135, y, 26)
            text("PINK", x + 128, y, 26)
        elif id == "power":
            text("POWER", x, y + 68, 27)
        elif id == "poly":
            text("POLY", 233, y, 32, 1, 2, 2)
        elif id.endswith("_on") and id.startswith(("spread", "analog")):
            text("ON", x, y - 67, 24, 2, 2)
        elif id in ("decay_on", "glide_on"):
            text(label, x, y + 77, 30)
        elif id.startswith("keyboard") or id == "filter_mod":
            text(label, x, y + 68, 28)
        else:
            text(
                "ON" if id == "ext_on" else label, x, y + (125 if y == 379 else 106 if y == 305 else 124), 30
            )
    if c["kind"] == "wheel":
        text(label, x, y + 189, 30)
    if id == "phones":
        text(label, x, 1894, 30)
    if id == "overload":
        text("OVERLOAD", 446, y, 29)
    if c["kind"] == "slider":
        text(label, x - 336, y, 31, 1, 2)
        for n in range(21):
            xx = x - 190 + 19 * n
            line([(xx, y - 36), (xx, y - 36 - (17 if n % 5 == 0 else 8))], 2.6, 2)
    if c["kind"] == "button":
        text(label, x, y, 45, 3, 2, 0)
text("VOICES", 560, 2171, 28, 1, 2)
text("CA-72", 1334, 1934, 58, 3, 1, 3)
text("BRASS ORRERY", 1920, 1949, 72, 3, 1, 6)
text("IDLE  FOUNDRY", 1920, 1896, 22, 3, 0, 6)
for sign in [-1, 1]:
    line([(1920 + sign * 146, 1896), (1920 + sign * 288, 1896)], 1.8, 3)
x, y = C["cutoff"]["pos"]
for n in range(360):
    radial(x, y, 591, 612 if n % 5 == 0 else 601, n, 3.4 if n % 15 == 0 else 2 if n % 5 == 0 else 1.5, 3)
    if n % 15 == 0:
        text(f"{n:03d}", *p(x, y, 631, n), 27, 3, 0, 1.4, n)
# Ten vernier graduations span nine whole degrees of the chapter ring.
vernier = s["mechanism"]["vernier"]
for n in range(vernier["first"], vernier["last"] + 1):
    a = n * vernier["division_deg"]
    radial(
        x,
        y,
        560 if n == 0 else 567 if n % 5 == 0 else 574,
        583,
        a,
        3 if n % 5 == 0 else 2,
        1 if n == 0 else 2,
    )
for n in range(81):
    a = -136 + n * 3.4
    radial(
        x,
        y,
        164,
        187 if n % 8 == 0 else 179 if n % 4 == 0 else 173,
        a,
        4 if n % 8 == 0 else 2,
        1 if n % 4 == 0 else 2,
    )
    if n % 8 == 0:
        text(str(n // 8), *p(x, y, 208, a), 29, 1, 3, 1)
arcwords("FILTER", x, y, 174, 180, 24, 2, 6.8, 0, True)
arcwords("CUTOFF", x, y, 204, 180, 32, 1, 7.8, 0, True)
# Compose separate colour, microroughness and height maps. No lighting or silhouettes.
from PIL import ImageChops

rgb = Image.new("RGB", ink.size, (0, 0, 0))
rough = Image.new("L", ink.size, 0)
bump = Image.new("L", ink.size, 128)
mask = Image.new("L", ink.size)
for i, (tone, rgh, z) in enumerate(
    [("#fff2cf", 86, 85), ("#f9cd80", 102, 72), ("#1d130c", 150, 22), ("#bbd7de", 96, 82)], 1
):
    layer = ImageChops.lighter(layers[i], ink.point(lambda v, index=i: 255 if v == index else 0))
    rgb.paste(tone, (0, 0, W, H), layer)
    rough.paste(rgh, (0, 0, W, H), layer)
    bump.paste(z, (0, 0, W, H), layer)
    mask = ImageChops.lighter(mask, layer)
rgb.putalpha(mask)
for name, im in [("albedo", rgb), ("roughness", rough), ("bump", bump)]:
    im.save(work / (name + ".png"), compress_level=2)
