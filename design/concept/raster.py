"""Rasterize the drawing elevations and measure their actual caption ink."""
import argparse
import itertools
import json
import math
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


WIDTH = 3108
WIDTHS = {1380: "default", 860: "minimum", 3840: "4k"}


def png(svg, width, output):
    subprocess.run(["rsvg-convert", "-w", str(width), "-o", str(output), str(svg)],
                   check=True)


def ink_box(alpha, width, height, expected, scale):
    l, t, r, b = expected
    left = max(0, int(l * scale) - 2)
    top = max(0, int(t * scale) - 2)
    right = min(width, math.ceil(r * scale) + 2)
    bottom = min(height, math.ceil(b * scale) + 2)
    samples = [(x, y) for y in range(top, bottom) for x in range(left, right)
               if alpha[y * width + x] >= 128]
    assert samples, (width, expected)
    return (min(x for x, _ in samples), min(y for _, y in samples),
            max(x for x, _ in samples) + 1, max(y for _, y in samples) + 1)


def near(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0),
                      max(a[1] - b[3], b[1] - a[3], 0))


def measure(svg, captions, temp):
    source = svg.read_text()
    header = source.split("<title>")[0]
    groups = dict(re.findall(r'<g id="(ink-[0-9]+)"([^\n]*?)</g>', source))
    mask = temp / "mask.svg"
    white = 'fill="#fff"'
    mask.write_text(header + "\n".join(
        f'<g id="{key}"{groups[key].replace(color, white, 1)}</g>'
        for _, _, _, key in captions
        for color in [re.search(r'fill="[^"]+"', groups[key])[0]]
    ) + "\n</svg>\n")
    for width in WIDTHS:
        scale = width / WIDTH
        png_file = temp / "mask.png"
        png(mask, width, png_file)
        alpha = subprocess.check_output(
            ["magick", str(png_file), "-alpha", "extract", "-depth", "8", "gray:-"]
        )
        height, remainder = divmod(len(alpha), width)
        assert remainder == 0
        # One output pixel of rounding is permitted at either bounding edge.
        positions = []
        for label, box, cap, _ in captions:
            actual = ink_box(alpha, width, height, box, scale)
            assert max(abs(p - q * scale) for p, q in zip(actual, box)) <= 2.05, (
                width, svg.stem, label, actual, box)
            positions.append((label, actual, cap * scale))
        pairs = [(near(a, b) / min(ca, cb), near(a, b), la, lb)
                 for (la, a, ca), (lb, b, cb) in itertools.combinations(positions, 2)]
        ratio, gap, first, second = min(pairs)
        print(f"{svg.stem}\t{width}\t{gap:.3f}\t{ratio:.3f}\t{first} / {second}")
        if width in (1380, 3840):
            assert ratio >= .5, (svg.stem, width, first, second, gap, ratio)
        target = svg.parent / WIDTHS[width]
        target.mkdir(exist_ok=True)
        png(svg, width, target / f"{svg.stem}.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    captions = json.loads((args.directory / "caption-map.json").read_text())
    print("sheet\twidth\tgap-px\tgap-cap-height\tclosest pair")
    with TemporaryDirectory(prefix="exchange-caption-") as temp:
        for svg in sorted(args.directory.glob("*.svg")):
            measure(svg, captions[svg.stem], Path(temp))


if __name__ == "__main__":
    main()
