"""Render alternate physical states in the same studio as the Atomic Utility hero."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from hero import (
    Parts, SCALE, box, disk, materials, pilot, quality_window, rounded_box, studio,
    studio_rig, text, point,
)
from lower_left import build_wheel


KEYS = (("key-light", "natural", .088, .0175),
        ("key-dark", "sharp", .057, .0118))
FRONT_TRAVEL = .003


def place_key(parts, key, name, centre, depressed):
    part, _, length, _ = key
    return parts.place(part, name, centre, (1, 1, 1),
                       pitch=math.asin(FRONT_TRAVEL / length) if depressed else 0,
                       hinge=length / 2, height=.0045)


def render_hinge_profiles(args):
    """Use one side camera per key type. Only the hinge angle changes between poses."""
    scene, backend = studio_rig.reset_scene(samples=args.samples)
    mats = materials()
    mats["KeyLight"] = mats["bay"]
    mats["KeyDark"] = mats["socket"]
    parts = Parts(args.parts, mats)
    box("Section of keybed", 1554, 505, 480, 400, 0, .017, mats["bay"], .0006)
    studio(scene)
    camera = studio_rig.make_ortho_cam(scene, 0, 0, 1100, 320, 1100 / .114)
    camera.location = (-.74, -.06, .19)
    camera.rotation_euler = (Vector((0, 0, .004)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    args.profiles.mkdir(parents=True, exist_ok=True)
    for key in KEYS:
        _, title, length, _ = key
        for pose, depressed in (("released", False), ("depressed", True)):
            root = place_key(parts, key, f"{title}-{pose}", (1554, 505), depressed)
            scene.render.filepath = str(args.profiles / f"{title}-{pose}.png")
            bpy.ops.render.render(write_still=True)
            for obj in root.children:
                obj.hide_render = True
        print(f"{backend}: {title} hinge fixed, {FRONT_TRAVEL * 1000:g} mm front travel over "
              f"{length * 1000:g} mm", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", type=Path, required=True)
    parser.add_argument("--stock-art", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--width", type=int, default=3840)
    parser.add_argument("--profiles", type=Path, help="Also render low side views of both key poses.")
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

    for x, key in zip((895, 1123), KEYS):
        _, title, length, physical_width = key
        for offset, pressed in ((0, False), (100, True)):
            # Set the rear hinge at the same y and z in both states. The 3 mm
            # front travel follows the stock lower-keyboard export.
            centre = (x + offset, 329 + length / (2 * SCALE))
            rounded_box("Key well", *centre, physical_width / SCALE + 8, length / SCALE + 9, 8,
                        .0003, .0006, mats["divider"])
            place_key(parts, key, f"{title} {'depressed' if pressed else 'released'}", centre, pressed)
        label("UP", x, 705, 21)
        label("DOWN", x + 100, 705, 21)
        label(title.upper(), x + 50, 755)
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
    if args.profiles:
        render_hinge_profiles(args)


if __name__ == "__main__":
    main()
