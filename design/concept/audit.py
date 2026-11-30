"""Measure concept render geometry and extract full-resolution review crops."""
import argparse
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageChops, ImageFont, ImageStat

from draw import DESIGN, HEIGHT, PANEL_FOOT, WIDTH, drawing_top, inputs


def caption_spacing(layout, scale):
    # Measure the actual source Demi outlines at high resolution to avoid integer rounding.
    face = DESIGN.parent / "third_party/urw-gothic/URWGothic-Demi.otf"
    glyphs = []
    for caption in layout["text"]:
        label, size = caption["text"], caption["size"]
        font = ImageFont.truetype(face, size * 10)
        l, t, r, b = font.getbbox(label, anchor="ms")
        x, y = caption["at"]
        glyphs.append((label, (x + l * .091, y + size * .351 + t * .1,
                               x + r * .091, y + size * .351 + b * .1)))
    margin = float("inf")
    pair = ()
    for (name, a), (other, b) in combinations(glyphs, 2):
        dx = max(b[0] - a[2], a[0] - b[2], 0)
        dy = max(b[1] - a[3], a[1] - b[3], 0)
        clearance = (dx*dx + dy*dy)**.5
        cap = min(a[3] - a[1], b[3] - b[1])
        if clearance - cap / 2 < margin:
            margin = clearance - cap / 2
            pair = (name, other, clearance, cap)
    assert margin >= 0, f"less than half a cap of separation: {pair}"
    name, other, clearance, cap = pair
    print(f"Upper print · {len(glyphs)} captions · nearest to limit: {name} / {other}, "
          f"{clearance*scale:.1f} px gap / {cap*scale:.1f} px smaller ink height at 4K")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    layout, controls = inputs()
    top = drawing_top(layout)
    scale = 3840 / WIDTH
    hero = Image.open(out / "cycles-hero.png").convert("RGB")
    default = Image.open(out / "default-hero.png").convert("RGB")
    static = Image.open(out / "static-plate.png").convert("RGB")
    assert hero.size == static.size == (3840, round(scale * (HEIGHT - top)))
    assert default.size == (1380, round(1380 / WIDTH * (HEIGHT - top)))
    print(f"Independent orthographic renders · {hero.size} native and {default.size} default")

    def bounds(l, t, r, b):
        return tuple(round(v * scale) for v in (l, t - top, r, b - top))

    by_id = {c["id"]: c for c in controls}
    comparison = hero.resize(default.size, Image.Resampling.LANCZOS)
    default_scale = default.width / WIDTH
    comparisons = []
    for name in ("osc2_frequency", "osc3_on", "cutoff", "quality", "rail.name", "key.1"):
        x, y = by_id[name]["pos"]
        x, y = round(x * default_scale), round((y - top) * default_scale)
        area = (x - 31, y - 31, x + 31, y + 31)
        delta = ImageChops.difference(comparison.crop(area), default.crop(area))
        comparisons.append(max(ImageStat.Stat(delta).mean))
    assert max(comparisons) < 12, comparisons
    print(f"Default placement agrees in six control regions · "
          f"largest mean RGB difference from the downsampled 4K comparison {max(comparisons):.1f}/255")

    def crop(name, l, t, r, b):
        hero.crop(bounds(l, t, r, b)).save(out / f"crop-{name}.png")

    crop("oscillator", 297, -32, 943, 455)
    crop("mixer", 947, -31, 1496, 785)
    crop("filter", 1480, 16, 2125, 684)
    crop("output", 2592, 77, 3075, 909)
    crop("rail-and-range", 100, 946, 1520, 1065)
    crop("performance", 27, 1050, 386, 1771)

    upper = [c for c in controls if c["surface"] == "upper"]
    for c in upper:
        l, t, r, b = c["hit"]
        assert 0 <= l < r <= WIDTH and top <= t < b <= PANEL_FOOT, c["id"]
    for a, b in combinations(upper, 2):
        al, at, ar, ab = a["hit"]
        bl, bt, br, bb = b["hit"]
        assert max(al, bl) >= min(ar, br) or max(at, bt) >= min(ab, bb), (a["id"], b["id"])
    print(f"Upper geometry · {len(upper)} in-face hit bounds · zero rectangular overlaps")
    caption_spacing(layout, scale)

    for name in ("osc1_range", "osc1_on", "cutoff", "power", "rail.name", "key.1", "mod_wheel"):
        x, y = by_id[name]["pos"]
        box = bounds(x - 6, y - 6, x + 6, y + 6)
        difference = ImageChops.difference(hero.crop(box), static.crop(box))
        assert max(ImageStat.Stat(difference).mean) > 15, name
    print("Composited centers differ from the bare plate at seven representative controls.")

    for kind, a, b in (("key", "released", "depressed"), ("rocker", "off", "on"),
                       ("button", "released", "pressed")):
        released = Image.open(out / f"study-{kind}-{a}.png").convert("RGB")
        pressed = Image.open(out / f"study-{kind}-{b}.png").convert("RGB")
        assert released.size == pressed.size
        delta = ImageChops.difference(released, pressed)
        change = sum(sum(color) > 45 for color in delta.getdata())
        assert change > 100, kind
        print(f"{kind.capitalize()} state pair · {change} pixels changed by more than 45 RGB levels")

    for axis in (4, 10):
        a = ImageStat.Stat(hero.crop(bounds(1605, PANEL_FOOT-axis-2, 1745, PANEL_FOOT-axis))).mean
        b = ImageStat.Stat(hero.crop(bounds(1605, PANEL_FOOT+axis, 1745, PANEL_FOOT+axis+2))).mean
        print(f"Main/rail seam ±{axis} units · sRGB channel averages "
              f"{tuple(round(x, 1) for x in a)} → {tuple(round(x, 1) for x in b)}")

    for path in sorted(out.glob("layout-*.png")):
        full = Image.open(path)
        companion = Image.open(out / "default" / path.name)
        assert companion.width == 1380
        assert abs(full.height / full.width - companion.height / companion.width) < .002
    print(f"All {len(list(out.glob('layout-*.png')))} surface proofs have a 1380 px companion.")


if __name__ == "__main__":
    main()
