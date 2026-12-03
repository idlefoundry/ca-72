"""Render the Ligne Claire Explorer Stage 2 pack from the approved Stage 1 scene.

~/.local/bin/blender -b --factory-startup --python-exit-code 1 -P design/stage2/export_stage2.py -- \
    --out RAW [--samples 128] [--sprite-samples 64] [--only backdrop,truth,sprites] [--groups a,b]

The scene comes from design/concept/hero.py unchanged (models, materials, studio softboxes, AgX
look and exposure); hero.py stops before its own views with --scene-only. This script only
hides, poses and frames the upper instrument through the Stage 1 front camera's pixel grid:

- backdrop.png: the 3840-px upper face with every moving part hidden, every lamp lens unlit, the
  rail display ink and the QUALITY insert removed. The runtime draws those live.
- truth.png: the same face with every moving part at its Stage 1 pose, for the seam audit.
- sprites/<key>/back.png, NN-full.png and NN-hold.png: one control per atlas rendered in place
  through a window of the face camera, with the scene visible and then held out. build_pack.py
  mattes each pair against back.png.
"""

import argparse
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
HERO = HERE.parent / "concept" / "hero.py"
_spec = importlib.util.spec_from_file_location("stage2_layout", HERE / "layout.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--samples", type=int, default=128)
parser.add_argument("--sprite-samples", type=int, default=64)
parser.add_argument("--only", default="backdrop,truth,sprites")
parser.add_argument("--groups", default="")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
only = set(args.only.split(","))
args.out.mkdir(parents=True, exist_ok=True)

# Build the approved Stage 1 scene exactly as hero.py does, lights included, without rendering.
sys.modules.pop("layout", None)
sys.argv = ["hero.py", "--", str(args.out / "stage1-scene"), "--scene-only"]
G = {"__name__": "ligne_claire_stage1", "__file__": str(HERO)}
try:
    exec(compile(HERO.read_text(), str(HERO), "exec"), G)
except SystemExit:
    pass
scene = G["scene"]
S = G["S"]
G["page_y"] = 0
main = G["main"]
for bucket in [G["samples"], G["motion"], *G["pages"].values()]:
    bucket.hide_render = bucket.hide_viewport = True
scene.render.use_compositing = False      # the lamp glare only acts on lit lenses, drawn live


def base(name):
    return re.sub(r"\.\d{3}$", "", name)


CONTROLS = L.by_id()
SCENE_C = {c["id"]: c for c in G["CONTROLS"]}
GROUPS = L.groups(CONTROLS)
CLASSES = L.classify(CONTROLS)
PARTS = {cid: [bpy.data.objects[n] for n in bpy.data.objects[f"control.{cid}"]["fixture_parts"]]
         for cid in CONTROLS}

# The runtime draws the display ink, the QUALITY insert and every lamp, so the face carries none.
for obj in PARTS["rail.name"]:
    if base(obj.name) == "Live CA-72 display glyphs":
        obj.hide_render = True
for obj in PARTS["quality_indicator"]:
    if base(obj.name) == "CA-72 quality artwork" or obj.type == "FONT":
        obj.hide_render = True
unlit = G["lamp_glass"](0.0)
for cid, cls in CLASSES.items():
    if cls == "dynamic_lamp":
        for obj in PARTS[cid]:
            if base(obj.name) == "Smoked lamp lens":
                obj.data.materials[0] = unlit

# Everything except lights and cameras sits in the instrument collection, which can become a
# holdout; the part being rendered moves to its own collection.
for obj in list(scene.collection.objects):
    if obj.type not in {"LIGHT", "CAMERA"}:
        main.objects.link(obj)
        scene.collection.objects.unlink(obj)
subject = bpy.data.collections.new("Stage 2 subject")
scene.collection.children.link(subject)
main_layer = bpy.context.view_layer.layer_collection.children[main.name]
SPRITES = [cid for cid, cls in CLASSES.items() if cls == "sprite"]


def show_moving(visible):
    for cid in SPRITES:
        for obj in PARTS[cid]:
            obj.hide_render = not visible


prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
assert any(d.use for d in prefs.devices), "Stage 2 renders require an OptiX device"
scene.cycles.device = "GPU"
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.resolution_percentage = 100
assert scene.view_settings.view_transform == "AgX"


def ortho_camera(name, cx_px, cy_px, w_px):
    """A front camera whose pixels coincide with the Stage 1 front-4k camera's pixel grid."""
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.ortho_scale = w_px / L.K * S
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = ((cx_px - L.FACE_W / 2) / L.K * S, -(cy_px - L.FACE_H / 2) / L.K * S, 1.05)
    return obj


def render(camera, w, h, path, samples, holdout=False):
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.cycles.samples = samples
    scene.render.film_transparent = holdout
    scene.render.image_settings.color_mode = "RGBA" if holdout else "RGB"
    main_layer.holdout = holdout
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    main_layer.holdout = False


face_camera = ortho_camera("Stage 2 face", L.FACE_W / 2, L.FACE_H / 2, L.FACE_W)
meta = {"face": {"w": L.FACE_W, "h": L.FACE_H, "k": L.K, "samples": args.samples},
        "groups": {}}

if "backdrop" in only:
    show_moving(False)
    render(face_camera, L.FACE_W, L.FACE_H, args.out / "backdrop.png", args.samples)
if "truth" in only:
    show_moving(True)
    render(face_camera, L.FACE_W, L.FACE_H, args.out / "truth.png", args.samples)


def move(objs, coll, hidden):
    for obj in objs:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        coll.objects.link(obj)
        obj.hide_render = hidden


def rebuild(cid, value):
    """Re-make a hinged or rolling part at another state with hero.py's own builder."""
    for obj in PARTS[cid]:
        bpy.data.objects.remove(obj, do_unlink=True)
    G["collection"], G["page_y"] = subject, 0
    before = set(bpy.data.objects.keys())
    G["fixture"](dict(SCENE_C[cid], sample=value))
    PARTS[cid] = [bpy.data.objects[n] for n in sorted(set(bpy.data.objects.keys()) - before)]
    return PARTS[cid]


def pivot_for(c, objs):
    pivot = bpy.data.objects.new(f"{c['id']} stage 2 pivot", None)
    subject.objects.link(pivot)
    pivot.location = G["point"](*c["pos"], 0)
    bpy.context.view_layer.update()
    for obj in objs:
        world = obj.matrix_world.copy()
        obj.parent = pivot
        obj.matrix_world = world
    return pivot


TRAVEL = {"Traveling button shoulder", "Chamfered button cap"}
PRESS = (11 - 4.8) * S          # hero.fixture: cap top at DECK+11 released, DECK+4.8 pressed

selected = set(filter(None, args.groups.split(",")))
if "sprites" in only:
    show_moving(False)
    for key, group in GROUPS.items():
        if selected and key not in selected:
            continue
        c = CONTROLS[group["rep"]]
        folder = args.out / "sprites" / key
        folder.mkdir(parents=True, exist_ok=True)
        cx, cy = L.to_px(*c["pos"])
        w, h = group["cell"]
        x0, y0 = round(cx - w / 2), round(cy - h / 2)
        cam = ortho_camera(f"{key} window", x0 + w / 2, y0 + h / 2, w)
        kind = group["kind"]
        render(cam, w, h, folder / "back.png", args.sprite_samples)
        objs = PARTS[c["id"]]
        move(objs, subject, False)
        rotating = kind in {"knob", "selector"}
        pivot = pivot_for(c, objs) if rotating else None
        travel = [o for o in objs if base(o.name) in TRAVEL or o.type == "FONT"]
        rest_z = {o.name: o.location.z for o in travel}
        for i, frame in enumerate(group["frames"]):
            if rotating:
                pivot.rotation_euler.z = -math.radians(frame - group["base_angle"])
            elif kind in {"rocker", "toggle", "wheel"}:
                objs = rebuild(c["id"], frame)
            elif kind == "button":
                for o in travel:
                    o.location.z = rest_z[o.name] - (PRESS if frame > .5 else 0)
            bpy.context.view_layer.update()
            render(cam, w, h, folder / f"{i:02d}-full.png", args.sprite_samples)
            render(cam, w, h, folder / f"{i:02d}-hold.png", args.sprite_samples, holdout=True)
        if rotating:
            pivot.rotation_euler.z = 0
        if kind in {"rocker", "toggle", "wheel"}:
            objs = rebuild(c["id"], SCENE_C[c["id"]]["sample"])
        for o in travel:
            o.location.z = rest_z[o.name]
        move(objs, main, True)
        meta["groups"][key] = dict(group, origin=[x0, y0], anchor=[cx - x0, cy - y0])
        print(f"Stage 2 sprite {key}: {len(group['frames'])} frames from {c['id']}", flush=True)

previous = args.out / "export.json"
if previous.exists():
    # Partial runs (--only, --groups) keep what earlier runs recorded.
    merged = json.loads(previous.read_text())
    merged["groups"].update(meta.pop("groups"))
    merged.update(meta)
    meta = merged
previous.write_text(json.dumps(meta, indent=1) + "\n")
print("Stage 2 export complete", flush=True)
