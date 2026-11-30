"""Check the exact identities in the Cycles model, including each passive socket."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import tomllib

import bpy


out = Path(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=str(out / "pneumatic-works.blend"))
manifest = json.loads((out / "pack/manifest.json").read_text())
entries = tomllib.loads(Path("design/controls.toml").read_text())["controls"]
moving_kinds = {"knob", "selector", "switch", "toggle", "button"}
wheel_parts = {"pitch_wheel", "mod_wheel", "glide_on", "decay_on", "retrigger", "note_priority"}
physical = {
    c["element"]: c for c in entries
    if (c["surface"] == "upper" and c["kind"] in moving_kinds)
    or (c["surface"] == "keys" and c["kind"] in {"white_key", "black_key"})
    or c["id"] in wheel_parts
}
passive = {
    c["element"]: c for c in entries
    if c["surface"] == "wheels" and c["kind"] == "jack" and c["states"] == ["inactive"]
}
velocity = {"velocity_jack": next(c for c in entries if c["id"] == "velocity_jack")}
models = {obj.name: obj for obj in bpy.data.objects if obj.type in {"MESH", "CURVE"}}


def validated_rows(pack, model):
    registered = {}
    for control in pack["controls"]:
        name = control["param"]
        if name in registered:
            raise ValueError(f"duplicate atlas binding: {name}")
        registered[name] = control
    if set(registered) != set(physical):
        raise ValueError(f"atlas list missing {sorted(set(physical) - set(registered))}"
                         f" and extra {sorted(set(registered) - set(physical))}")
    missing = (set(physical) | set(passive) | set(velocity)) - model.keys()
    if missing:
        raise ValueError(f"scene missing {sorted(missing)}")
    for name, control in registered.items():
        try:
            sprite = pack["sprites"][control["sprite"]]
        except KeyError as error:
            raise ValueError(f"{name} has no named sprite") from error
        png = out / "pack" / sprite["file"]
        if not png.is_file():
            raise ValueError(f"missing native atlas for {name}: {png}")
        if sprite["frames"] != len(sprite["angles_deg"]) or sprite["frames"] < 2:
            raise ValueError(f"incomplete authored states for {name}")
        x, y = physical[name]["pos"]
        if any(abs(a - b * 3840 / 3108) > .01 for a, b in zip(control["pos"], (x, y))):
            raise ValueError(f"registered centre does not match the themed layout for {name}")
        yield name, model[name].type, sprite["file"], sprite["frames"]
    for name, control in (passive | velocity).items():
        assert control["param"] == []
        yield name, model[name].type, "face.png", 1


def rejected(pack, model, text):
    try:
        list(validated_rows(pack, model))
    except ValueError as error:
        if text in str(error):
            return str(error)
        raise
    raise AssertionError(f"negative scene probe accepted: {text}")


rows = list(validated_rows(manifest, models))
with (out / "checks/scene-states.tsv").open("w") as report:
    print("element", "model", "atlas_or_face", "native_frames", sep="\t", file=report)
    for row in rows:
        print(*row, sep="\t", file=report)
with (out / "checks/scene-negative.tsv").open("w") as report:
    first = next(iter(physical))
    missing = deepcopy(manifest)
    missing["controls"] = [c for c in missing["controls"] if c["param"] != first]
    print("omitted binding", rejected(missing, models, first), sep="\t", file=report)
    duplicate = deepcopy(manifest)
    duplicate["controls"].append(duplicate["controls"][0])
    print("duplicate binding", rejected(duplicate, models, "duplicate"), sep="\t", file=report)
    absent_model = models.copy()
    del absent_model[next(iter(passive))]
    print("omitted passive model", rejected(manifest, absent_model, "scene missing"),
          sep="\t", file=report)
    absent_sprite = deepcopy(manifest)
    del absent_sprite["sprites"][absent_sprite["controls"][0]["sprite"]]
    print("omitted sprite", rejected(absent_sprite, models, "no named sprite"), sep="\t", file=report)
print(f"{len(physical)} moving bodies, {len(passive)} passive sockets and the Velocity jack "
      f"in {len(bpy.data.objects)} scene objects")
