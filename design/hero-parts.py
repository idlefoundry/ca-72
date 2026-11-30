"""Render shared key hardware in the Atomic Utility ’58 studio on the render host."""
import argparse
import sys
from pathlib import Path

import bpy

from hero import Parts, SCALE, box, materials, studio_rig


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    scene, _ = studio_rig.reset_scene(samples=24)
    mats = materials()
    mats["KeyLight"] = mats["paper"]
    mats["KeyDark"] = mats["Body"]
    box("Cream enamel key bed", 1554, 505, 590, 510, 0, .014, mats["cream"], .0024)
    parts = Parts(args.parts, mats)
    parts.place("key-light", "Ivory natural", (1464, 505), (1, 1, 1))
    parts.place("key-dark", "Bakelite sharp", (1644, 505), (1, 1, 1))
    parts.validate_positions()
    studio_rig.setup_studio_lights(scene)
    scene.objects["KeySoftbox"].data.color = (1.0, .92, .78)
    studio_rig.make_ortho_cam(scene, 0, 0, 1180, 1020, 1180 / (590 * SCALE))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
