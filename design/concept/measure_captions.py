"""Measure isolated caption masks from the actual proof and hero artwork."""
import argparse
from collections import defaultdict
from functools import cache
from io import BytesIO
from math import ceil, floor
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")



def text_layers(root):
    labels = defaultdict(list)

    def read(node, transforms=()):
        if node.tag == f"{{{NS}}}text":
            key = (node.text, float(node.attrib["x"]), float(node.attrib["y"]))
            labels[key].append((ET.tostring(node, encoding="unicode"), transforms))
        elif node.tag in {f"{{{NS}}}svg", f"{{{NS}}}g"}:
            if "transform" in node.attrib:
                transforms = (*transforms, node.attrib["transform"])
            for child in node:
                read(child, transforms)

    read(root)
    return labels


@cache
def measure(layers, x, y, width, origin_y):
    """Rasterize just one caption on the parent image's pixel grid."""
    scale = width / 3108
    x0 = floor((x - 220) * scale)
    y0 = floor((y - origin_y - 40) * scale)
    w = ceil(440 * scale)
    h = ceil(70 * scale)
    image_y = y0 / scale + origin_y
    marks = []
    for label, transforms in layers:
        for transform in reversed(transforms):
            label = f'<g transform="{transform}">{label}</g>'
        marks.append(label)
    page = (
        f'<svg xmlns="{NS}" width="{w}" height="{h}" '
        f'viewBox="{x0/scale} {image_y} {w/scale} {h/scale}">'
        f'<g font-family="Liberation Sans, sans-serif">{"".join(marks)}</g></svg>'
    )
    png = subprocess.run(["rsvg-convert"], input=page.encode(), capture_output=True, check=True).stdout
    mask = Image.open(BytesIO(png)).convert("RGBA").getchannel("A")
    box = mask.point(lambda a: 255 if a >= 16 else 0).getbbox()
    if box is None or box[0] == 0 or box[1] == 0 or box[2] == w or box[3] == h:
        raise ValueError(f"Caption outside measurement window: {layers}")
    return (box[0] + x0, box[1] + y0, box[2] + x0, box[3] + y0)


def cap_height(box):
    return box[3] - box[1]


def distance(a, b):
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


def check(value, limit, title):
    print(f"{title}\t{value:g}\t{limit:g}")
    if value < limit:
        raise ValueError(f"{title}: {value:g} px < {limit:g} px")


def inspect(path, width):
    root = ET.parse(path).getroot()
    _, origin_y, _, frame_h = map(float, root.attrib["viewBox"].split())
    labels = text_layers(root)
    scale = width / 3108
    prefix = f"{path.stem}\t{width}"

    def bounds(name, select=lambda x: True, order=2):
        keys = sorted((key for key in labels if key[0] == name and select(key[1])),
                      key=lambda key: key[order])
        boxes = [measure(tuple(labels[key]), key[1], key[2], width, origin_y) for key in keys]
        for box in boxes:
            assert 0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= ceil(frame_h*scale), (path, name, box)
        return boxes

    def pairs(names, left, right):
        for index, (a, b) in enumerate(zip(left, right, strict=True), 1):
            check(distance(a, b), max(cap_height(a), cap_height(b)) / 2, f"{prefix}\t{names} {index}")

    if path.stem in {"hero-ink", "layout-proof"}:
        timed = bounds("TIMED")
        assert len(timed) == 2
        pairs("TIMED / FREQUENCY", timed, bounds("FREQUENCY"))
        pairs("TIMED / RANGE", timed, bounds("RANGE")[1:])
        pairs("QUALITY / STATUS", bounds("QUALITY"), bounds("STATUS"))
    decay = bounds("DECAY", lambda x: x < 369)
    velocity = bounds("VELOCITY")
    assert len(decay) == len(velocity) == 1
    pairs("DECAY / VELOCITY", decay, velocity)
    pitch, mod = bounds("PITCH"), bounds("MOD", lambda x: x < 369)
    assert len(pitch) == len(mod) == 1
    pairs("PITCH / MOD", pitch, mod)
    named = [("PITCH", pitch[0]), ("MOD", mod[0])]
    if path.stem in {"layout-lfo", "layout-modulation"}:
        on, polarity = bounds("ON", order=1), bounds("BI / UNI", order=1)
        assert len(on) == len(polarity) == 4
        pairs("ON / BI / UNI", on, polarity)
        named += [("LFO ON", b) for b in on] + [("LFO BI / UNI", b) for b in polarity]
    # Use the lower proof's inner frame edge for the hero too, a stricter boundary than 1775.
    inner_edge = floor((1750 - origin_y) * scale)
    for name, box in named:
        check(inner_edge - box[3], cap_height(box)/2, f"{prefix}\t{name} / lower frame")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    views = [
        path for path in sorted(args.evidence.glob("layout-*.svg"))
        if ">VELOCITY</text>" in path.read_text()
    ]
    views.append(args.evidence / "hero-ink.svg")
    print("view	width px	caption check	measured gap	required gap")
    for width in (1380, 3840):
        for path in views:
            inspect(path, width)
    print("All affected caption pairs and lower-frame clearances passed half-cap-height.")


if __name__ == "__main__":
    main()
