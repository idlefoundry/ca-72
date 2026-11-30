#!/usr/bin/env python3
"""Render the Brass Orrery concept in the shared Pneumatic Works studio."""
import csv
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "concept"))
import hero as rig


def painted_face(material, texture):
    mat = material.copy()
    mat.name += ".engraved"
    graph = mat.node_tree
    shader = graph.nodes.get("Principled BSDF")
    base = shader.inputs["Base Color"]
    original = base.links[0].from_socket if base.is_linked else None
    geom = graph.nodes.new("ShaderNodeNewGeometry")
    stretch = graph.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1/.680, 1/(rig.DRAW_HEIGHT * rig.SCALE), 0)
    graph.links.new(geom.outputs["Position"], stretch.inputs[0])
    origin = graph.nodes.new("ShaderNodeVectorMath")
    origin.operation = "ADD"
    origin.inputs[1].default_value = (.5, .5, 0)
    graph.links.new(stretch.outputs["Vector"], origin.inputs[0])
    ink = graph.nodes.new("ShaderNodeTexImage")
    ink.image = bpy.data.images.load(str(texture), check_existing=True)
    ink.extension = "CLIP"
    graph.links.new(origin.outputs["Vector"], ink.inputs["Vector"])
    mix = graph.nodes.new("ShaderNodeMixRGB")
    if original:
        graph.links.new(original, mix.inputs[1])
    else:
        mix.inputs[1].default_value = base.default_value
    graph.links.new(ink.outputs["Alpha"], mix.inputs[0])
    graph.links.new(ink.outputs["Color"], mix.inputs[2])
    graph.links.new(mix.outputs[0], base)
    # Ink on the bezel or glass stays opaque across the metal/glass boundary.
    for name in ("Metallic", "Transmission Weight"):
        shading = shader.inputs[name]
        if shading.default_value:
            cutout = graph.nodes.new("ShaderNodeMath")
            cutout.operation = "MULTIPLY_ADD"
            cutout.inputs[1].default_value = -shading.default_value
            cutout.inputs[2].default_value = shading.default_value
            graph.links.new(ink.outputs["Alpha"], cutout.inputs[0])
            graph.links.new(cutout.outputs[0], shading)
    return mat


def ring(name, x, y, inner, outer, z, material):
    return rig.turned(name, x, y, [
        (inner, z-.0006), (outer, z-.0006), (outer, z-.00018),
        (outer-.8, z), (inner+.8, z), (inner, z-.00018),
    ], material, 256, closed=True)


def socket(name, x, y, radius, nut, passive):
    spec = bpy.data.materials["Orrery socket steel" + (".dim" if passive else "")]
    if nut:
        rig.turned(name + ".hex", x, y, [
            (radius*.74, 0), (radius*1.22, 0), (radius*1.20, .0007),
            (radius*.74, .0007),
        ], spec, 6, closed=True)
    ring(name, x, y, radius*.33, radius, .00135, spec)
    rig.turned(name + ".bore", x, y, [
        (0, .00015), (radius*.35, .00015), (radius*.35, .00025), (0, .00025),
    ], rig.gasket)


def caption_on_cap(cap, label, x, y, z, size, width):
    rotation = cap.rotation_euler.copy()
    cap.rotation_euler = (0, 0, 0)
    obj = rig.type_on_face(cap.name + ".caption", label, x, y, size, z, ink=rig.black_ink,
                           center=True, limit=width)
    bpy.context.view_layer.update()
    obj.parent = cap
    obj.matrix_parent_inverse = cap.matrix_world.inverted()
    cap.rotation_euler = rotation


def build_face(out):
    texture = out / "materials/face-ink.png"
    steel = rig.finish("orrery.steel.blued", "#202c38", .48, .70, grain=(
        (750, 2600, 900), "#111923", "#263747"), bump=.000012)
    velvet = rig.finish("orrery.velvet.ring", "#482b36", .90, grain=(
        (4900, 4900, 2000), "#291c28", "#573741"), bump=.000024)
    rig.finish("Orrery socket steel", "#888883", .47, .78)
    rig.finish("Orrery socket steel.dim", "#514f49", .55, .55)
    rig.blued = rig.finish("orrery.steel.blackened", "#161b22", .52, .73)
    painted = painted_face(steel, texture)
    printed_brass = painted_face(rig.brass, texture)
    printed_glass = painted_face(rig.glass, texture)
    printed_velvet = painted_face(velvet, texture)
    rig.block("continuous steel casting", 777, 443.75, 1554, 887.5, .020, -.010, painted, .0024)
    for x in (7.5, 1546.5):
        rig.block("turned side trim", x, 443.75, 15, 887.5, .007, -.0012, steel, .0013)
        for y in (32.5, 451, 871):
            rig.mark("case fastener", x + (7 if x < 777 else -7), y)
    rig.block("rail trim", 777, 490, 1524, 57, .0026, .0008, steel, .0015)
    for y in (64.5, 462.25, 519.5):
        rig.tube("satin inlay", [(15, y, .0005), (1539, y, .0005)], .32, rig.brass)
    for x in (8, 192.5, 1546):
        rig.tube("lower divider", [(x, 526, .00015), (x, 875, .00015)], .34, rig.brass)

    # Keep the original vector centres. The perimeter is terraced into the casting,
    # allowing the glass bevel to catch light without placing glass over any controls.
    for name, x, y, inner, outer, z, material in [
        ("aperture outer brass", 845.5, 259.5, 185, 190, .0018, printed_brass),
        ("aperture velvet collar", 845.5, 259.5, 175, 185, .0011, printed_velvet),
        ("aperture bevelled glass", 845.5, 259.5, 171.5, 175.5, .0016, printed_glass),
        ("aperture glass backing", 845.5, 259.5, 171.5, 175.5, .00065, rig.brass),
    ]:
        ring(name, x, y, inner, outer, z, material)
    for n in range(126):
        angle = n * 2 * pi / 126
        cx, cy = cos(angle), sin(angle)
        length = 3.4 if n % 7 == 0 else 1.4
        rig.tube("engraved aperture register", [
            (845.5 + 181*cx, 259.5 + 181*cy, .00123),
            (845.5 + (181-length)*cx, 259.5 + (181-length)*cy, .00123),
        ], .28, rig.brass)
    curve = [((428.5,93), (281,71), (112.5,108), (99,210)),
             ((99,210), (82.5,320.5), (243.5,396), (394.5,387.5))]
    for material, name, offset, width in [(printed_velvet, "orbit velvet inlay", 0, 4.5),
                                           (printed_brass, "orbit brass inlay", -.9, .48)]:
        points = []
        for a,b,c,d in curve:
            for i in range(65):
                t = i / 64
                u = 1-t
                x,y = [u**3*a[k] + 3*u*u*t*b[k] + 3*u*t*t*c[k] + t**3*d[k] for k in (0,1)]
                points.append((x + offset, y + 4*offset, .0004))
        rig.tube(name, points, width, material)
        # The broad liner is shallow relative to its width and sits within the casting.
        obj = bpy.data.objects[name]
        obj.scale.z = .13
        obj.location.z = .00042

    rig.block("foundry nameplate", 292.75, 32.5, 130.5, 41, .0021, .001,
              printed_brass, .0011)
    for x in (234, 351.5):
        rig.mark("badge rivet", x, 32.5, .00255)


def upright(name, x, y, w, h):
    rig.block(name+".seat", x,y,w,h,.002,.00085,rig.brass,.0012)
    rig.block(name+".slot", x,y,w-4,h-5,.0014,.00185,rig.gasket,.0011)
    stem = rig.block(name+".stem", x,y,w*.26,h*.30,.003,.0025,rig.blued,.0006)
    radius = min(w*.28, 9)
    cap = rig.turned(name, x,y, [(0,.004),(radius,.004),(radius,.0057),
                     (radius-1,.0063),(0,.0063)], rig.cap_brass)
    stem.parent = cap
    stem.matrix_parent_inverse = cap.matrix_world.inverted()
    return cap


def upper():
    moving, conditionals, caps = set(), {}, {}
    for row in rig.SCENE_MAP:
        if row["surface"] != "upper":
            continue
        name, kind = row["id"], row["kind"]
        x,y = rig.convert_position(row)
        l,t,r,b = row["hit"]
        w,h = (r-l)/2, (b-t)/2
        before = set(bpy.data.objects)
        if kind in ("knob", "selector"):
            radius = min(w,h) * .41
            if name in ("filter_mode", "filter_poles"):
                radius *= .81
            rig.knob(name, x, y, radius, selector=kind=="selector")
            moving.update(set(bpy.data.objects) - before)
        elif kind in ("button", "switch", "toggle"):
            cap = (upright(name,x,y,w-7,h-7) if name in {"power","quality"}
                   else rig.rocker(name, x, y, w-5, h-5, vertical=h>w))
            caps[name] = cap
            if name.endswith(("_timed", "_shape_mod")):
                caption_on_cap(cap, "TIMED" if name.endswith("_timed") else "MOD",
                               x, y, .00443, 10.5, w-10)
                conditionals[name] = set(bpy.data.objects) - before
            moving.update({cap, *cap.children})
        elif name == "quality_indicator":
            rig.gland(name, x, y, 24)
        elif kind == "lamp":
            radius = min(w,h)*.31
            rig.gland(name, x, y, radius+2)
            rig.turned(name+".glass", x, y, [(0,.0015),(radius,.0015),(radius,.0027),
                       (radius*.78,.0043),(0,.0056)], rig.amber_glass)
        elif kind == "jack":
            socket(name, x, y, 17, nut=False, passive=True)
    return moving, conditionals, caps


def build_keys(out):
    before = set(bpy.data.objects)
    data = json.loads((out / "source-layout/page-keys.json").read_text())
    shapes = {}
    rig.block("recessed keybed", 864, 713, 1336, 329, .0028, .0006, rig.gasket, .0027)
    for key in data["controls"]:
        kind = key["kind"]
        if kind not in ("white_key", "black_key"):
            continue
        note = int(key["param"])
        if kind == "white_key":
            points = " ".join(f"{x/2},{(y+925)/2}"
                              for x,y in dict.fromkeys(map(tuple, key["shape"])))
            child = ET.Element(rig.SVG+"polygon", {"id":f"key-{note}", "points":points})
        else:
            x,y,w,h = (key[k] for k in ("x","y","w","h"))
            child = ET.Element(rig.SVG+"rect", {k:str(v) for k,v in {
                "id":f"key-{note}", "x":(x-w/2)/2, "y":(y+925-h/2)/2,
                "width":w/2, "height":h/2,
            }.items()})
        _, shapes[note] = rig.key_mesh(child)
    x,y = rig.positions["keyboard_range"]
    rig.window("keyboard_range", x, y, 174, 16.5)
    for name, label in [("octave_down", "–"), ("octave_up", "+")]:
        x,y = rig.positions[name]
        cap = rig.block(name, x, y, 25, 18, .003, .0015, rig.brass)
        caption_on_cap(cap, label, x, y, .0031, 12, 19)
    assert len(shapes) == 44
    return set(bpy.data.objects)-before, shapes


def build_wheels():
    for name in ("glide_jack", "decay_jack", "velocity_jack"):
        socket(name, *rig.positions[name], 11, nut=True, passive=name != "velocity_jack")
    for name in ("pitch_wheel", "mod_wheel"):
        x,y = rig.positions[name]
        rig.block(name + ".well", x, y, 60, 131, .003, .0008, rig.gasket, .0012)
        rig.block(name, x, y, 49, 108, .0074, .004, rig.iron, .002)
        for dy in range(-45, 46, 8):
            rig.tube(name+".flute", [(x-21,y+dy,.0077),(x+21,y+dy,.0077)], .65, rig.blued)
        rig.type_on_face(name+".legend", "PITCH" if name == "pitch_wheel" else "MODULATION",
                         x, y+77, 10, center=True)
    for name, label in [("glide_on","GLIDE"),("decay_on","DECAY"),("retrigger","RETRIG"),
                        ("note_priority","PRIORITY")]:
        x,y = rig.positions[name]
        rig.rocker(name,x,y,44,20)
        rig.type_on_face(name+".legend", label, x, y+23, 9.2, center=True)
    for i in range(1,11):
        x,y = rig.positions[f"velocity_lamp.{i}"]
        rig.block(f"velocity_lamp/{i}", x, y, 5, 5, .0025, .0012, rig.amber_glass, .0004)


def grip(y):
    before = set(bpy.data.objects)
    for i in range(3):
        x = 1527+6*i
        rig.tube("resize_grip" if i==0 else "grip notch", [(x,y,.0006),(x+7,y-7,.0006)], .56, rig.brass)
    return set(bpy.data.objects)-before


def check_scene(out):
    modeled = {"upper", "keys", "rail", "standalone", "window", "wheels"}
    with (out/"checks/native-scene.tsv").open("w") as file:
        lines = csv.writer(file, delimiter="\t", lineterminator="\n")
        lines.writerow(["surface", "id", "scene element"])
        for row in rig.SCENE_MAP:
            if row["surface"] in modeled:
                assert row["element"] in bpy.data.objects, row
                lines.writerow([row["surface"], row["id"], row["element"]])

    bpy.context.view_layer.update()
    with (out/"checks/native-captions.tsv").open("w") as file:
        lines = csv.writer(file, delimiter="\t", lineterminator="\n")
        lines.writerow(["part", "caption", "ink midpoint error px at 3840", "ink height px at 3840"])
        for obj in bpy.data.objects:
            if obj.type != "FONT" or not obj.parent:
                continue
            pixels_per_meter = rig.WIDTH / .680
            bounds = [(obj.matrix_world @ Vector(corner)).y for corner in obj.bound_box]
            error = abs((min(bounds)+max(bounds))/2-obj.parent.matrix_world.translation.y)
            error *= pixels_per_meter
            lines.writerow([obj.parent.name, obj.data.body, round(error,3),
                            round((max(bounds)-min(bounds))*pixels_per_meter,3)])
            assert error <= 1.0, (obj.name, error)


def main(out):
    rig.setup(out)
    build_face(out)
    moving, conditionals, caps = upper()
    key_group, keys = build_keys(out)
    before = set(bpy.data.objects)
    build_wheels()
    wheels = set(bpy.data.objects)-before
    standalone, _ = rig.rail_console(False, rig.blued, rig.ivory)
    hosted, _ = rig.rail_console(True, rig.blued, rig.ivory)
    corner = set()
    for row in rig.SCENE_MAP:
        if row["surface"] != "standalone":
            continue
        name = row["element"]
        x,y = rig.convert_position(row)
        before = set(bpy.data.objects)
        l,t,r,b = row["hit"]
        w,h = (r-l)/2-6, (b-t)/2-6
        if row["kind"] == "display":
            rig.window(name,x,y,w,h)
        else:
            cap = rig.block(name,x,y,w,h,.003,.0015,rig.blued)
            if not name.endswith("/typing"):
                obj = rig.type_on_face(name+".caption", row["label"], x,y,12,.0031,
                                       center=True,limit=w-4)
                obj.parent = cap
                obj.matrix_parent_inverse = cap.matrix_world.inverted()
            else:
                # Source icon relative to the centre of the Typing key.
                for dy in (-3,0):
                    for dx in (-6,-3,0,3,6):
                        dot = rig.block(name+".key",x+dx,y+dy,1.2,1.2,.00015,.0031,rig.ivory)
                        dot.parent = cap
                        dot.matrix_parent_inverse = cap.matrix_world.inverted()
                rig.tube(name+".space", [(x-4,y+3,.0032),(x+4,y+3,.0032)], .47, rig.ivory)
        corner.update(set(bpy.data.objects)-before)
    grip_full, grip_compact = grip(879), grip(515)
    conditional = set().union(*conditionals.values())
    rig.hide(hosted | conditional | grip_compact, True)

    def pair(name, height=1775, samples=32):
        camera = rig.scene.camera
        center_y = rig.world(777,height/4)[1]
        camera.location.y = center_y
        for width, directory in [(3840,"native-4k"),(1380,"native-default")]:
            rig.scene.render.resolution_x = width
            rig.scene.render.resolution_y = round(width*height/3108)
            rig.render(f"{directory}/{name}.png", samples=samples)
        camera.location.y = 0
        rig.scene.render.resolution_x, rig.scene.render.resolution_y = rig.WIDTH,rig.HEIGHT

    # Leave all stateful hardware away from the bare casting export.
    rail_caps = {obj for obj in standalone if not obj.name.startswith("rail/name")}
    hidden_static = moving | conditional | rail_caps | key_group | wheels | corner | grip_full
    rig.hide(hidden_static, True)
    pair("static-face", samples=24)
    rig.hide(hidden_static-conditional, False)
    pair("standalone-keys", samples=44)
    rig.hide(key_group, True)
    pair("standalone-console", samples=30)
    rig.hide(key_group, False)
    rig.hide(standalone | corner, True)
    rig.hide(hosted, False)
    pair("hosted-keys", samples=36)
    rig.hide(key_group, True)
    pair("hosted-console", samples=30)
    rig.hide(key_group, False)

    rig.hide(key_group | wheels | grip_full, True)
    rig.hide(grip_compact, False)
    pair("hosted-compact", 1041)
    rig.hide(hosted, True)
    rig.hide(standalone | corner, False)
    pair("standalone-compact", 1041)
    rig.hide(key_group | wheels | grip_full, False)
    rig.hide(grip_compact, True)

    for ids, name in [(("_shape_mod",), "oscillators-continuous"),
                      (("_timed",), "oscillators-low-range")]:
        visible = set().union(*(objs for id, objs in conditionals.items() if id.endswith(ids)))
        rig.hide(visible, False)
        if name == "oscillators-low-range":
            angle = radians(-83.75)
            for hand, x, y, radius in rig.range_hands:
                hand.location = rig.world(x+radius*sin(angle), y-radius*cos(angle), hand.location.z)
                hand.rotation_euler.z = -angle
        pair(name, samples=24)
        rig.hide(visible, True)
    for hand, x, y, radius in rig.range_hands:
        angle = radians(-16.75)
        hand.location = rig.world(x+radius*sin(angle), y-radius*cos(angle), hand.location.z)
        hand.rotation_euler.z = -angle

    for name, entry in {
        "01-aperture": (652,70,1038,451),
        "02-orbit-and-selectors": (32,70,608,412),
        "03-power-and-phones": (1260,315,1530,449),
        "04-wheel-and-jacks": (18,571,184,866),
        "05-glass-and-rail-seam": (310,437,613,518),
        "06-keybed": (300,555,565,874),
    }.items():
        rig.render(f"native-crops/{name}.png", entry, samples=44)
    quality = caps["quality"]
    rest = quality.location.y
    for state, travel in [("hi",0),("lo",-15),("ultra",15)]:
        quality.location.y = rest + travel * rig.SCALE
        rig.render(f"native-crops/quality-lever-{state}.png", (1275,345,1367,438), samples=42)
    quality.location.y = rest
    for pressed in (False, True):
        if pressed:
            keys[41].rotation_euler.x = .068
            keys[42].rotation_euler.x = .034
            caps["osc1_on"].rotation_euler.y *= -1
        state = "depressed" if pressed else "released"
        rig.render(f"native-crops/key-travel-{state}.png", (197,549,442,873), samples=42)
        x,y = rig.positions["osc1_on"]
        rig.render(f"native-crops/rocker-travel-{state}.png", (x-35,y-23,x+35,y+23), samples=42)
    keys[41].rotation_euler.x = keys[42].rotation_euler.x = 0
    caps["osc1_on"].rotation_euler.y *= -1
    check_scene(out)
    rig.scene.render.use_border = rig.scene.render.use_crop_to_border = False
    rig.scene.render.filepath = "//native-4k/standalone-keys.png"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "brass-orrery.blend"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
