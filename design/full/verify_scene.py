"""Check native sprite bindings against the saved Blender objects."""

import json
from pathlib import Path
import sys
import tomllib

import bpy

out = Path(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=str(out/"pneumatic-works.blend"))
manifest = json.loads((out/"pack/manifest.json").read_text())
entries = tomllib.loads(Path("design/controls.toml").read_text())["controls"]
by_id = {control["id"]: control for control in entries}
by_id.update({control["element"]: control for control in entries})
with (out/"checks/scene-states.tsv").open("w") as report:
    print("element", "model", "atlas", "native_frames", sep=chr(9), file=report)
    for control in manifest["controls"]:
        name = control["param"]
        entry = by_id[name]
        element = entry["element"]
        assert element in bpy.data.objects, (name, element)
        assert bpy.data.objects[element].type in {"MESH","CURVE"}, element
        sprite = manifest["sprites"][control["sprite"]]
        png = out / "pack" / sprite["file"]
        assert png.is_file(), png
        print(element, bpy.data.objects[element].type, sprite["file"], sprite["frames"],
              sep=chr(9), file=report)
    print(f"{len(manifest['controls'])} named physical bodies in {len(bpy.data.objects)} scene objects")
