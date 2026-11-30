"""Measure concept render geometry and extract full-resolution review crops."""
import argparse
from itertools import combinations
from math import ceil, hypot
from pathlib import Path

from PIL import Image, ImageChops, ImageFont, ImageStat

from draw import BAY_BOTTOM, DESIGN, HEIGHT, PANEL_FOOT, TRACK_HALF_WIDTH, WIDTH, dial_radius, dial_ticks, drawing_top, inputs, tracks


def caption_boxes(layout):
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
    return glyphs


def caption_spacing(layout, scale):
    glyphs = caption_boxes(layout)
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


def track_clearance(layout, upper):
    """Gap from actual rail radius to physical bounds and the stock Demi print metrics."""
    face_top = PANEL_FOOT - layout["panel"]["face"]
    samples = []
    for path in tracks(face_top):
        for (x, y), (u, v) in zip(path, path[1:]):
            steps = max(1, ceil(hypot(x-u, y-v)))
            samples.extend((x+(u-x)*i/steps, y+(v-y)*i/steps) for i in range(steps))
        samples.append(path[-1])

    # Sampling at unit spacing may overestimate clearance by at most half a unit.
    offset = TRACK_HALF_WIDTH + .5
    measured = []

    def rect(label, l, t, r, b):
        distance = min(hypot(max(l-u, 0, u-r), max(t-v, 0, v-b)) for u, v in samples)
        measured.append((distance - offset, label))

    for c in upper:
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        w, h = r-l, b-t
        identifier, kind = c["id"], c["kind"]
        if kind in {"knob", "selector"}:
            distance = min(hypot(u-x, v-y) for u, v in samples)
            measured.append((distance - dial_radius(c) - offset, identifier + " sweep"))
            for x1, y1, x2, y2 in dial_ticks(c):
                rect(identifier + " tick", min(x1,x2)-1.25, min(y1,y2)-1.25,
                     max(x1,x2)+1.25, max(y1,y2)+1.25)
        elif kind == "button":
            rect(identifier, x-33, y-17, x+33, y+17)
        else:
            rect(identifier, x-w*.47, y-h*.46, x+w*.47, y+h*.46)

    mixer_labels = {"NOISE LEVEL", "NOISE TYPE", "EXT LEVEL"}
    for label, (l, t, r, b) in caption_boxes(layout):
        rect(label, l, t+face_top, r, b+face_top)
        if label in mixer_labels:
            assert l > 980 and r < 1458 and b < 998, (label,l,t,r,b)
    measured.sort()
    gap, label = measured[0]
    assert gap >= 12.5, measured[:8]
    print(f"Track clearance · minimum conservative gap {gap:.1f} design units ({label})")
    for needle in ("noise_on", "ext_on", "osc1_volume", "osc2_timed", "filter_mode", "filter_poles"):
        value = min(gap for gap, label in measured if label.startswith(needle))
        print(f"  {needle}: {value:.1f} design units")


def display_centers(image, top, by_id, description, identifiers):
    scale = image.width / WIDTH
    for name in identifiers:
        x, y = by_id[name]["pos"]
        l, t, r, b = by_id[name]["hit"]
        face = (round((l+4)*scale), round((t-top+3)*scale),
                round((r-4)*scale), round((b-top-3)*scale))
        glass = image.crop(face).convert("RGB")
        mask = Image.new("L", glass.size)
        mask.putdata([int(red > 135 and red-green > 27 and red-blue > 58)*255
                      for red, green, blue in glass.getdata()])
        active = mask.getbbox()
        assert active, (description, name)
        dx = face[0] + (active[0]+active[2])/2 - x*scale
        dy = face[1] + (active[1]+active[3])/2 - (y-top)*scale
        margin = min(active[0], active[1], glass.width-active[2], glass.height-active[3])
        # A mask quantized to pixels can round each edge by half a pixel.
        assert abs(dx) <= 1.25 and abs(dy) <= 1.25 and margin >= 1, (description,name,dx,dy,margin)
        print(f"{description} {name} · lit center Δ ({dx:+.2f}, {dy:+.2f}) px; minimum glass margin {margin} px")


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

    crop("oscillator", 297, -32, 958, 860)
    crop("mixer", 947, -31, 1496, 921)
    crop("filter", 1480, 16, 2125, 794)
    crop("output", 2450, 77, 3075, 909)
    crop("rail-and-range", 20, 947, 2075, 1113)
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
    track_clearance(layout, upper)

    for name in ("osc1_range", "osc1_on", "cutoff", "phones", "power_lamp", "rail.name", "key.1", "mod_wheel"):
        x, y = by_id[name]["pos"]
        box = bounds(x - 6, y - 6, x + 6, y + 6)
        difference = ImageChops.difference(hero.crop(box), static.crop(box))
        assert max(ImageStat.Stat(difference).mean) > 15, name
    print("Composited centers differ from the bare plate at eight representative controls including PHONES.")

    for kind, a, b in (("white-key", "released", "depressed"), ("black-key", "released", "depressed"),
                       ("rocker", "off", "on"),
                       ("button", "released", "pressed")):
        released = Image.open(out / f"study-{kind}-{a}.png").convert("RGB")
        pressed = Image.open(out / f"study-{kind}-{b}.png").convert("RGB")
        assert released.size == pressed.size
        delta = ImageChops.difference(released, pressed)
        change = sum(sum(color) > 45 for color in delta.getdata())
        assert change > 100, kind
        print(f"{kind.capitalize()} state pair · {change} pixels changed by more than 45 RGB levels")

    for kind in ("power", "overload", "velocity"):
        values = []
        for state in ("off", "dim", "mid", "bright"):
            image = Image.open(out / f"study-{kind}-{state}.png").convert("RGB")
            x, y = image.width//2, image.height//2
            values.append(ImageStat.Stat(image.crop((x-3,y-3,x+3,y+3))).mean[0])
        assert all(a < b for a, b in zip(values, values[1:])), (kind, values)
        print(f"{kind} lens center red channel for off/dim/mid/bright: " +
              ", ".join(f"{value:.1f}" for value in values))

    for image, label in ((hero, "4K hero"), (default, "1380 px hero")):
        display_centers(image, top, by_id, label, ("rail.name", "keyboard_range", "standalone.tempo"))
    for path, label in ((out / "layout-proof.png", "4K layout"),
                        (out / "default/layout-proof.png", "1380 px layout")):
        display_centers(Image.open(path), top, by_id, label, ("rail.name", "keyboard_range"))

    for identifier in ("pitch_wheel", "mod_wheel"):
        print_bottom = by_id[identifier]["hit"][3] + 18 + 23*.4
        assert print_bottom + 12 < BAY_BOTTOM
    for c in controls:
        if c["surface"] == "lfo":
            assert c["hit"][3] + 20 < BAY_BOTTOM, c["id"]
    print("Bay proof backing covers the full stock lower content with measured bottom clearance.")

    for axis in (4, 10):
        a = ImageStat.Stat(static.crop(bounds(1605, PANEL_FOOT-axis-2, 1745, PANEL_FOOT-axis))).mean
        b = ImageStat.Stat(static.crop(bounds(1605, PANEL_FOOT+axis, 1745, PANEL_FOOT+axis+2))).mean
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
