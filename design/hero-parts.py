"""Render alternate physical states in the same studio as the Atomic Utility hero."""
import argparse
import math
import sys
from pathlib import Path

import bpy

from hero import (
    Parts, SCALE, box, disk, materials, pilot, quality_window, rounded_box, studio,
    studio_rig, text, point,
)
from lower_left import build_wheel


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", type=Path, required=True)
    parser.add_argument("--stock-art", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--width", type=int, default=3840)
    args = parser.parse_args(argv)
    scene, backend = studio_rig.reset_scene(samples=args.samples)
    mats = materials()
    mats["KeyLight"] = mats["bay"]
    mats["KeyDark"] = mats["socket"]
    box("Cream enamel study bed", 1554, 505, 1680, 650, 0, .014, mats["cream"], .0024)
    font_file = Path(__file__).resolve().parents[1] / "third_party/urw-gothic/URWGothic-Demi.otf"
    font = bpy.data.fonts.load(str(font_file))

    def label(caption, x, y, size=24):
        text(caption, caption, x, y, size, .00035, mats["Well"], font)

    parts = Parts(args.parts, mats)
    label("KEY TRAVEL", 1130, 234, 33)
    label("STAGE PILOT", 1930, 234, 33)
    label("STOCK QUALITY", 1930, 505, 33)
    for x, drive, caption in zip((1630, 1830, 2030, 2230), (0, .55, 1.25, 3.8),
                                 ("OFF", "DIM", "MID", "BRIGHT")):
        disk("Pilot mounting plate", x, 336, 49, .002, .002, mats["Trim"])
        pilot(parts, mats, "Pilot " + caption, x, 336, 37, drive, mounted=.002)
        label(caption, x, 416)

    for x, state, caption in zip((1630, 1830, 2030, 2230),
                                 ("lo", "hi-off", "hi", "ultra"),
                                 ("LO", "HI AT REST", "HI ACTIVE", "ULTRA")):
        disk("QUALITY surround", x, 615, 50, .0025, .0045, mats["socket"])
        quality_window("Stock QUALITY " + state, x, 615, args.stock_art / f"quality-{state}.png")
        label(caption, x, 700)

    for x, part, length in ((895, "key-light", .088), (1123, "key-dark", .057)):
        for offset, pressed in ((0, False), (100, True)):
            # Set the rear hinge at the same y and z in both states. The 3 mm
            # front travel follows the stock lower-keyboard export.
            centre = (x + offset, 329 + length / (2 * SCALE))
            rounded_box("Key well", *centre, 76, length / SCALE + 12, 9,
                        .0012, .0016, mats["Well"])
            parts.place(part, f"{part} {'depressed' if pressed else 'released'}", centre, (1, 1, 1),
                        pitch=math.asin(.003 / length) if pressed else 0,
                        hinge=length / 2, height=.0045)
        label("UP", x, 705, 21)
        label("DOWN", x + 100, 705, 21)
        label("NATURAL" if part == "key-light" else "SHARP", x + 50, 755)
    build_wheel({"w": 106, "h": 257, "param": "pitch_wheel"}, SCALE,
                {"rim": mats["Trim"], "lining": mats["socket"],
                 "ivory": mats["Body"], "index": mats["Index"]}, point(1410, 470, 0))
    label("PITCH WHEEL", 1410, 632)

    parts.validate_positions()
    studio(scene)
    width = args.width
    studio_rig.make_ortho_cam(scene, 0, 0, width, round(width * 650 / 1680), width / (1680 * SCALE))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.output.resolve())
    print(f"{backend}, {width}px width, {args.samples} samples, 3 mm key travel", flush=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
