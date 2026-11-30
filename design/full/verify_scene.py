"""Verify named scene objects and associated atlas paths on the saved pack."""

import csv
import json
from pathlib import Path
import sys
import tomllib

import bpy

OUT = Path(sys.argv[-1])
source = tomllib.loads(Path("design/controls.toml").read_text())["controls"]
by_element = {e["element"]:e for e in source}
runtime = json.loads((OUT/"pack/manifest.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(OUT/"streamline-broadcast.blend"))
with (OUT/"checks/scene-elements.tsv").open() as stream:
    scene_index = {row["id"]:row for row in csv.DictReader(stream, delimiter="\t")}
assert set(scene_index)=={e["id"] for e in source}
atlases = {c["param"]:runtime["sprites"][c["sprite"]] for c in runtime["controls"]}
assert len(atlases)==len(runtime["controls"]) and set(atlases)<=set(by_element)
with (OUT/"checks/scene-bindings.tsv").open("w") as stream:
    print("id", "element", "scene", "drawing", "frames", "source_states",sep="\t",file=stream)
    for entry in source:
        ident,element = entry["id"],entry["element"]
        row = scene_index[ident]
        assert row["element"]==element
        obj = bpy.data.objects.get(element)
        if row["concept layer"]=="mesh/physical":
            assert obj and obj.type in {"MESH","CURVE"}, (ident,element)
        frame_count = 0
        atlas = atlases.get(element)
        if atlas:
            assert obj, (ident,element)
            frame_count = atlas["frames"]
            assert (OUT/"pack"/atlas["file"]).stat().st_size, (ident,atlas["file"])
        print(ident,element,obj.type if obj else "source layer",
              atlas["file"] if atlas else "backing or native compositor",
              frame_count,"; ".join(entry["states"]),sep="\t",file=stream)
print(f"{len(source)} source bindings, {len(atlases)} registered atlases")
