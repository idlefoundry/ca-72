#!/usr/bin/env python3
"""Verify the CPU-only Red Diagonal proofs. Requires rsvg-convert and Pillow."""

from itertools import combinations
import math
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image, ImageFont

PROOFS = Path(__file__).resolve().parent / "proofs"
SVG = "{http://www.w3.org/2000/svg}"


def upper_captions(root):
    measurements = []
    font_path = subprocess.check_output(
        ["fc-match", "-f", "%{file}", "Liberation Sans:style=Bold"], text=True
    )
    for group in root.iter(SVG + "g"):
        match = re.fullmatch(r"translate\((\S+) (\S+)\)", group.get("transform", ""))
        if not match:
            continue
        x, y = map(float, match.groups())
        for text in group.findall(SVG + "text"):
            if not text.text or y >= 925:
                continue
            size = float(text.get("font-size"))
            font = ImageFont.truetype(font_path, round(size * 10))
            spacing = float(text.get("letter-spacing"))
            width = font.getlength(text.text) / 10 + spacing * (len(text.text) - 1)
            _, top, _, bottom = font.getbbox(text.text, anchor="ls")
            left = x - {"start": 0, "middle": width/2, "end": width}[text.get("text-anchor")]
            baseline = y + float(text.get("y"))
            bounds = (left, baseline + top/10, left + width, baseline + bottom/10)
            measurements.append((text.text, bounds))
    return measurements


def gap(a, b):
    _, (x, y, r, z) = a
    _, (xx, yy, rr, zz) = b
    distance = math.hypot(max(0, xx-r, x-rr), max(0, yy-z, y-zz))
    half_cap = max(z-y, zz-yy) / 2
    return distance, half_cap


def main():
    default = ET.parse(PROOFS / "default.svg").getroot()
    large = ET.parse(PROOFS / "default-3840-vector.svg").getroot()
    large.set("width", default.get("width"))
    large.set("height", default.get("height"))
    assert ET.tostring(default).replace(b"Default</", b"Default 3840 Vector</", 1) == ET.tostring(large)
    print("Default and 3,840-wide SVG share identical artwork and viewBox.")
    captions = upper_captions(ET.parse(PROOFS / "compact.svg").getroot())
    assert captions
    for a, b in combinations(captions, 2):
        distance, half_cap = gap(a,b)
        assert distance >= half_cap, (a[0],b[0],distance,half_cap)
    print(f"{len(captions)} upper captions clear one half of the larger glyph box height.")
    with tempfile.TemporaryDirectory(prefix="ca72-red-svg-") as tmp:
        raster = Path(tmp) / "proof.png"
        for svg in sorted(PROOFS.glob("*.svg")):
            root = ET.parse(svg).getroot()
            subprocess.run(["rsvg-convert", "-o", raster, svg], check=True)
            with Image.open(raster) as image:
                expected = (int(root.get("width")), int(root.get("height")))
                assert image.size == expected, svg
                assert image.convert("RGB").getextrema() != ((0,0),(0,0),(0,0)), svg
            print(f"Rasterized {svg.name} at {expected[0]} × {expected[1]}.")
    print("SVG verification PASS. Native render and live source replay pending.")


if __name__ == "__main__":
    main()
