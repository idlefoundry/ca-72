"""Render the Pneumatic Works Stage 2 pack from the approved Stage 1 scene.

blender -b --factory-startup -t 8 --python-exit-code 1 -P design/stage2/export_stage2.py -- \
    --out RAW --assets SOURCE [--samples 64] [--only backdrop,truth,sprites] [--groups a,b]

The scene comes from design/hero.py unchanged (same models, materials, studio lights, AgX look and
exposure). This script only hides, poses and frames it:

- backdrop.png: the 3840-px main face with every moving part hidden, the pilot jewel unlit, the
  display ink and the stock QUALITY insert removed. The runtime draws those live.
- truth.png: the same face with every control at its Stage 1 pose, for the seam audit.
- sprites/<key>/NN-full.png and NN-hold.png: one control per atlas rendered in place through a
  pixel-aligned orthographic window of the face camera, first with the scene visible, then with the
  scene as a holdout. build_pack.py mattes the pair against backdrop.png.
"""

import argparse
import json
import math
import re
import runpy
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent
sys.path.insert(0, str(HERE))
from layout import FACE_H, FACE_W, K, groups, to_px  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--assets", type=Path, required=True)
parser.add_argument("--samples", type=int, default=64)
parser.add_argument("--sprite-samples", type=int, default=64)
parser.add_argument("--only", default="backdrop,truth,sprites")
parser.add_argument("--groups", default="")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
only = set(args.only.split(","))
args.out.mkdir(parents=True, exist_ok=True)

# Build the approved Stage 1 main board exactly as hero.py does, without rendering.
sys.argv = ["hero.py", "--", "--out", str(args.out / "stage1-check"), "--assets", str(args.assets),
            "--check-only"]
hero = runpy.run_path(str(DESIGN / "hero.py"), run_name="pneumatic_stage1")
fns = hero["rocker"].__globals__          # the live module namespace hero's functions use
artwork = sys.modules["artwork"]
scene = bpy.context.scene
S = hero["S"]


def base(name):
    return re.sub(r"\.\d{3}$", "", name)


CONTROLS = {c["id"]: c for c in artwork.page_controls("main")}
STATIC_ROTARY = {"Filled scale tick", "Filled waveform legend", "Panel ferrule", "Even detent tick"}
LIVE_INK = {"Stock CA-72 display ink", "Original stock opening"}


def moving_parts(c):
    """Objects that belong to a control's sprite, not to the bare face."""
    kids = list(bpy.data.objects[c["element"]].children)
    kind = c["kind"]
    if kind in {"knob", "large_knob", "selector", "toggle"}:
        return [o for o in kids if base(o.name) not in STATIC_ROTARY and o.type != "FONT"]
    if kind == "gauge":
        return [o for o in kids if base(o.name) in {"Gauge needle", "Needle hub"}]
    if kind in {"switch", "vertical_switch", "button"}:
        return kids
    return []


# The runtime draws display ink, the QUALITY insert and the pilot lamp, so the face carries none.
for obj in scene.objects:
    if base(obj.name) in LIVE_INK:
        obj.hide_render = True
amber = bpy.data.materials["Amber glass pilot"].node_tree.nodes["Principled BSDF"]
amber.inputs["Emission Strength"].default_value = 0.0

# Everything except lights and cameras goes into one collection that can become a holdout.
stage = bpy.data.collections.new("Stage 2 face")
subject = bpy.data.collections.new("Stage 2 subject")
scene.collection.children.link(stage)
scene.collection.children.link(subject)
for obj in list(scene.collection.objects):
    if obj.type not in {"LIGHT", "CAMERA"}:
        stage.objects.link(obj)
        scene.collection.objects.unlink(obj)
layer = bpy.context.view_layer
stage_layer = layer.layer_collection.children[stage.name]

PARTS = {cid: moving_parts(c) for cid, c in CONTROLS.items()}


def show_moving(visible):
    for parts in PARTS.values():
        for obj in parts:
            obj.hide_render = not visible


# Cycles on the RTX 4080 with the Stage 1 colour pipeline left exactly as hero.py set it.
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
assert any(d.use for d in prefs.devices), "Stage 2 renders require an OptiX device"
scene.cycles.device = "GPU"
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .02
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.resolution_percentage = 100
assert scene.view_settings.view_transform == "AgX"


def ortho_camera(name, cx_px, cy_px, w_px, h_px):
    """A front camera whose pixels coincide with the face camera's pixel grid."""
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.ortho_scale = w_px / K * S
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = ((cx_px - FACE_W / 2) / K * S, -(cy_px - FACE_H / 2) / K * S, 1.1)
    obj.rotation_euler = (0, 0, 0)
    return obj


def render(camera, w, h, path, samples, transparent=False, holdout=False):
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.cycles.samples = samples
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    stage_layer.holdout = holdout
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    stage_layer.holdout = False


face_camera = ortho_camera("Stage 2 face", FACE_W / 2, FACE_H / 2, FACE_W, FACE_H)
meta = {"face": {"w": FACE_W, "h": FACE_H, "k": K, "samples": args.samples}, "groups": {}}

LEADS = [o for o in stage.objects if base(o.name) == "Cloth modulation lead"]

if "backdrop" in only:
    # The bare face carries no cables. The runtime draws the cloth modulation leads as a live
    # layer, matted from leads.png (leads shown, controls hidden) and leads-hold.png.
    show_moving(False)
    for obj in LEADS:
        obj.hide_render = True
    render(face_camera, FACE_W, FACE_H, args.out / "backdrop.png", args.samples)
    for obj in LEADS:
        obj.hide_render = False
    render(face_camera, FACE_W, FACE_H, args.out / "leads.png", args.samples)
    for obj in LEADS:
        stage.objects.unlink(obj)
        subject.objects.link(obj)
    render(face_camera, FACE_W, FACE_H, args.out / "leads-hold.png", args.samples,
           transparent=True, holdout=True)
    for obj in LEADS:
        subject.objects.unlink(obj)
        stage.objects.link(obj)
    meta["leads"] = len(LEADS)
if "truth" in only:
    show_moving(True)
    render(face_camera, FACE_W, FACE_H, args.out / "truth.png", args.samples)

shown_value = fns["shown_value"]


def pivot_for(c, objs):
    x, y = c["pos"]
    pivot = bpy.data.objects.new(f"{c['id']} stage 2 pivot", None)
    stage.objects.link(pivot)
    pivot.location = hero["xyz"](x, y, 0)
    bpy.context.view_layer.update()
    for obj in objs:
        world = obj.matrix_world.copy()
        obj.parent = pivot
        obj.matrix_world = world
    return pivot


def to_subject(objs):
    for obj in objs:
        for coll in list(obj.users_collection):
            coll.objects.unlink(obj)
        subject.objects.link(obj)
        obj.hide_render = False


def to_stage(objs):
    for obj in objs:
        for coll in list(obj.users_collection):
            coll.objects.unlink(obj)
        stage.objects.link(obj)
        obj.hide_render = True


def rebuild_rocker(c, value):
    parent = bpy.data.objects[c["element"]]
    for obj in list(parent.children):
        bpy.data.objects.remove(obj, do_unlink=True)
    fns["shown_value"] = lambda cc: value if cc["element"] == c["element"] else shown_value(cc)
    try:
        if c["id"] == "noise_type" and value > .5:
            # Stage 1 keeps the O grip mark on this W/P lever; flip only the lever.
            hero["rocker"](dict(c, id="noise_type_pink"), parent)
            for obj in parent.children:
                if obj.type == "FONT":
                    obj.data.body = "O"
        else:
            hero["rocker"](c, parent)
    finally:
        fns["shown_value"] = shown_value
    objs = list(parent.children)
    to_subject(objs)
    PARTS[c["id"]] = objs
    return objs


selected = set(filter(None, args.groups.split(",")))
if "sprites" in only:
    show_moving(False)
    ink = bpy.data.materials["Amber display filament"]
    for key, group in groups(CONTROLS).items():
        if selected and key not in selected:
            continue
        c = CONTROLS[group["rep"]]
        folder = args.out / "sprites" / key
        folder.mkdir(parents=True, exist_ok=True)
        cx, cy = to_px(*c["pos"])
        x0, y0 = round(cx - group["cell"][0] / 2), round(cy - group["cell"][1] / 2)
        w, h = group["cell"]
        cam = ortho_camera(f"{key} window", x0 + w / 2, y0 + h / 2, w, h)
        objs = PARTS[c["id"]]
        kind = group["kind"]
        rotating = kind in {"knob", "large_knob", "selector", "toggle", "gauge"}
        # The same window with the subject hidden: build_pack.py mattes each frame against it.
        render(cam, w, h, folder / "back.png", args.sprite_samples)
        to_subject(objs)
        if rotating:
            pivot = pivot_for(c, objs)
        for i, frame in enumerate(group["frames"]):
            if rotating:
                pivot.rotation_euler.z = -math.radians(frame - group["base_angle"])
            elif kind in {"switch", "vertical_switch"}:
                objs = rebuild_rocker(c, frame)
            elif kind == "button":
                down = frame > .5
                for obj in objs:
                    name = base(obj.name)
                    if name == "Inset amber glass or cap" or obj.type == "FONT":
                        obj.location.z = obj["stage1_z"] if "stage1_z" in obj else obj.location.z
                        obj["stage1_z"] = obj.location.z
                        if down:
                            obj.location.z -= 2.5 * S
                    if obj.type == "FONT":
                        if "stage1_mat" not in obj:
                            obj["stage1_mat"] = obj.data.materials[0].name
                        obj.data.materials[0] = ink if down else bpy.data.materials[obj["stage1_mat"]]
            bpy.context.view_layer.update()
            render(cam, w, h, folder / f"{i:02d}-full.png", args.sprite_samples)
            if kind != "gauge":   # the gauge glass covers its needle: build_pack cuts a disc
                render(cam, w, h, folder / f"{i:02d}-hold.png", args.sprite_samples,
                       transparent=True, holdout=True)
        if kind in {"switch", "vertical_switch"}:
            objs = rebuild_rocker(c, shown_value(c))
        if rotating:
            pivot.rotation_euler.z = 0
        if kind == "button":
            for obj in objs:
                if "stage1_z" in obj:
                    obj.location.z = obj["stage1_z"]
                if "stage1_mat" in obj:
                    obj.data.materials[0] = bpy.data.materials[obj["stage1_mat"]]
        to_stage(objs)
        meta["groups"][key] = dict(group, origin=[x0, y0], anchor=[cx - x0, cy - y0])
        print(f"Stage 2 sprite {key}: {len(group['frames'])} frames from {c['id']}", flush=True)
previous = args.out / "export.json"
if previous.exists():
    # Partial runs (--only, --groups) keep what earlier runs recorded.
    merged = json.loads(previous.read_text())
    merged["groups"].update(meta.pop("groups"))
    merged.update(meta)
    meta = merged
(args.out / "export.json").write_text(json.dumps(meta, indent=1) + "\n")
print("Stage 2 export complete", flush=True)
