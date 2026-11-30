#!/usr/bin/env python3
"""Render the Pneumatic Works concept and two physical travel specimens in Cycles."""

from math import cos, radians, sin
import csv
import json
from pathlib import Path
import re
import sys
import tomllib
import xml.etree.ElementTree as ET

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/panel-3d"))
from build_cabinet import beveled_box, lathe, mesh_object
from studio_rig import hex_to_lin, make_ortho_cam, reset_scene, setup_studio_lights

OUT = Path(sys.argv[-1])
DRAW_WIDTH, DRAW_HEIGHT = 1554, 887.5
SCALE = 0.680 / DRAW_WIDTH
WIDTH = 3840
HEIGHT = round(WIDTH * DRAW_HEIGHT / DRAW_WIDTH)
SVG = "{http://www.w3.org/2000/svg}"
FONT_DIR = ROOT / "third_party/urw-gothic"
PACK = tomllib.loads((ROOT / "design/pack/layout.toml").read_text())
SCENE_MAP = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
PROOF = ET.parse(ROOT / "design/layout-proof.svg").getroot()


def world(x, y, z=0.0):
    return ((x - DRAW_WIDTH / 2) * SCALE, (DRAW_HEIGHT / 2 - y) * SCALE, z)


def finish(name, tone, roughness, metal=0.0, *, grain=None, bump=0.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    graph = mat.node_tree
    shader = graph.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = hex_to_lin(tone)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Specular IOR Level"].default_value = 0.32
    shader.inputs["Transmission Weight"].default_value = transmission
    shader.inputs["IOR"].default_value = 1.46
    if grain:
        frequencies, dark, light = grain
        coord = graph.nodes.new("ShaderNodeNewGeometry")
        axes = graph.nodes.new("ShaderNodeVectorMath")
        axes.operation = "MULTIPLY"
        axes.inputs[1].default_value = frequencies
        graph.links.new(coord.outputs["Position"], axes.inputs[0])
        noise = graph.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 3.0
        noise.inputs["Roughness"].default_value = 0.7
        graph.links.new(axes.outputs["Vector"], noise.inputs["Vector"])
        tone_map = graph.nodes.new("ShaderNodeValToRGB")
        tone_map.color_ramp.elements[0].position = 0.22
        tone_map.color_ramp.elements[0].color = hex_to_lin(dark)
        tone_map.color_ramp.elements[1].position = 0.80
        tone_map.color_ramp.elements[1].color = hex_to_lin(light)
        graph.links.new(noise.outputs["Fac"], tone_map.inputs["Fac"])
        graph.links.new(tone_map.outputs["Color"], shader.inputs["Base Color"])
        if bump:
            normal = graph.nodes.new("ShaderNodeBump")
            normal.inputs["Strength"].default_value = 0.33
            normal.inputs["Distance"].default_value = bump
            graph.links.new(noise.outputs["Fac"], normal.inputs["Height"])
            graph.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return mat


def engraved_cast_face(base):
    face = base.copy()
    face.name = "pw.iron.engraved"
    graph = face.node_tree
    shader = graph.nodes.get("Principled BSDF")
    original = shader.inputs["Base Color"].links[0].from_socket
    geom = graph.nodes.new("ShaderNodeNewGeometry")
    stretch = graph.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1/.680, 1/(462.5*SCALE), 0)
    graph.links.new(geom.outputs["Position"], stretch.inputs[0])
    origin = graph.nodes.new("ShaderNodeVectorMath")
    origin.operation = "ADD"
    origin.inputs[1].default_value = (.5, 1-DRAW_HEIGHT/(2*462.5), 0)
    graph.links.new(stretch.outputs["Vector"], origin.inputs[0])
    mask = graph.nodes.new("ShaderNodeTexImage")
    mask.image = bpy.data.images.load(str(OUT / "native-art/panel-dials.png"))
    mask.extension = "CLIP"
    graph.links.new(origin.outputs["Vector"], mask.inputs["Vector"])
    color = graph.nodes.new("ShaderNodeMixRGB")
    color.inputs[2].default_value = hex_to_lin("#ddc6a4")
    graph.links.new(mask.outputs["Alpha"], color.inputs[0])
    graph.links.new(original, color.inputs[1])
    graph.links.new(color.outputs[0], shader.inputs["Base Color"])
    return face


def block(name, x, y, w, h, depth, z, material, radius=0.00045):
    return beveled_box(name, (w * SCALE, h * SCALE, depth), world(x, y, z), material, radius, 3)


def turned(name, x, y, profile, material, segments=48):
    obj = lathe(name, [(r * SCALE, z) for r, z in profile], material, segments=segments)
    obj.location = world(x, y)
    return obj


def tube(name, points, radius, material):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius * SCALE
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coord in zip(spline.points, points):
        point.co = (*world(*coord), 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def elbow(name, points, radius, z, material):
    """Round polyline bends without shifting its designed endpoints."""
    rounded = [Vector(points[0])]
    for before, bend, after in zip(points, points[1:], points[2:]):
        a, b, c = map(Vector, (before, bend, after))
        distance = min((b - a).length, (c - b).length, radius * 3) / 2
        start = b + (a - b).normalized() * distance
        end = b + (c - b).normalized() * distance
        for n in range(9):
            t = n / 8
            rounded.append((1 - t)**2 * start + 2 * (1 - t) * t * b + t**2 * end)
    rounded.append(Vector(points[-1]))
    return tube(name, [(p.x, p.y, z) for p in rounded], radius, material)


def type_on_face(name, words, x, y, size, z=0.00026, align="CENTER", ink=None, bold=True, *, center=False, limit=None):
    if not words:
        return
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = words
    curve.font = fonts[bold]
    curve.size = size * SCALE
    curve.align_x = align
    curve.align_y = "TOP_BASELINE"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = world(x, y, z)
    obj.data.materials.append(ink or ivory)
    if center:
        bpy.context.view_layer.update()
        bbox = obj.bound_box
        left, right = min(v[0] for v in bbox), max(v[0] for v in bbox)
        low, high = min(v[1] for v in bbox), max(v[1] for v in bbox)
        factor = min(1.0, limit * SCALE / (right-left)) if limit else 1.0
        obj.scale = (factor, factor, 1)
        if align == "CENTER":
            obj.location.x -= (left+right)*factor/2
        obj.location.y -= (low+high)*factor/2
        if name.endswith(".caption"):
            caption_sizes.append((name, words, round((high-low)*factor/SCALE * WIDTH/DRAW_WIDTH,3)))
    return obj


def mark(name, x, y, depth=0.0018):
    return turned(name, x, y, [(0, 0.001), (2, 0.001), (2, depth), (0, depth)], brass, 6)


def gland(name, x, y, radius):
    turned(name, x, y, [(0, 0), (radius, 0), (radius, 0.0009),
                      (radius - 1, 0.0012), (0, 0.0012)], brass)
    turned(name + ".insert", x, y, [(0, 0.00125), (radius - 2, 0.00125),
           (radius - 2, 0.0015), (0, 0.0015)], gasket)


def knob(name, x, y, radius, selector=False):
    (cap, shoulder) = (radius * .68, radius * .85)
    grip = lambda angle: shoulder * (1 + .055 * cos(18 * angle))
    obj = lathe(name, [(0, .0006), (radius * SCALE, .0006), (radius * SCALE, .0012),
                      (lambda a: grip(a) * SCALE, .0023), (lambda a: grip(a) * SCALE, .0072),
                      (cap * SCALE, .0082), (0, .0082)], iron, segments=72)
    obj.location = world(x, y)
    turned(name + ".cap", x, y, [(0, .00825), (cap, .00825), (cap, .0089),
           (cap - .8, .00915), (0, .00915)], cap_brass if not selector else blued)
    angle = radians({"mod_mix":-33, "cutoff":27, "feedback":-42, "volume":51,
                     "osc1_volume":42, "osc2_volume":-29, "osc3_volume":-52,
                     "osc2_frequency":15, "osc3_frequency":-21,
                     "osc2_waveform":50.25, "osc3_waveform":-50.25}.get(name, -16.75 if selector else 0))
    hand = block(name + ".index", x + (cap-5)*sin(angle), y - (cap-5)*cos(angle),
                 2, 6, .00048, .00935, ivory, .00015)
    hand.rotation_euler.z = -angle
    if name in {"osc2_range", "osc3_range"}:
        range_hands.append((hand, x, y, cap-5))


def rocker(name, x, y, w, h, vertical=False, pressed=False):
    block(name + ".seat", x, y, w + 3, h + 3, .0021, .0009, blued)
    obj = block(name, x, y, w - 5, h - 5, .0026, .0031, brass)
    if vertical:
        obj.rotation_euler.x = -0.09 if pressed else 0.09
    else:
        obj.rotation_euler.y = -0.09 if pressed else 0.09
    return obj


def gauge():
    x, y = positions["overload"]
    block("overload", x, y, 78, 27, .004, .0019, brass, .0018)
    block("manometer.dark_scale", x, y, 70, 20, .002, .00395, gasket, .0011)
    points = [(x - 28, y - 3), (x - 28, y + 5), (x + 28, y + 5), (x + 28, y - 3)]
    elbow("manometer.glass_tube", points, 1.65, .0062, glass)
    for u in range(-20, 21, 5):
        stroke = 3.4 if u % 10 == 0 else 2.0
        tube("manometer.graduation", [(x + u, y - 4, .0052), (x + u, y - 4 + stroke, .0052)],
             .32, ivory)
    for dx in (-32, 32):
        mark("manometer.collar", x + dx, y, .0063)


def window(name, x, y, w, h):
    block(name, x, y, w + 4, h + 4, .0028, .00135, brass, .0008)
    block(name + ".liner", x, y, w, h, .0017, .00255, gasket, .00065)
    block(name + ".glass", x, y, w - 3, h - 3, .0008, .0038, dark_glass, .00032)


def key_mesh(child):
    note = int(child.get("id").split("-")[1])
    if child.tag == SVG + "polygon":
        points = [tuple(map(float, p.split(","))) for p in child.get("points").split()]
        material = key_ivory
        top_z = .006
    else:
        x, y, w, h = (float(child.get(k)) for k in ("x", "y", "width", "height"))
        points = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
        material = blued
        top_z = .011
    cx = sum(x for x, _ in points) / len(points)
    hinge = min(y for _, y in points)
    n = len(points)
    local = [((x-cx)*SCALE, (hinge-y)*SCALE, z)
             for z in (-.003, 0.0) for x, y in points]
    faces = [tuple(range(n)), tuple(range(n, 2*n))]
    faces.extend((i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n))
    obj = mesh_object(f"key/{note-40}", local, faces, material)
    obj.location = world(cx, hinge, top_z)
    bevel = obj.modifiers.new("Rounded rim", "BEVEL")
    bevel.width = .00048
    bevel.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return note, obj


def convert_position(entry):
    return tuple(v / 2 for v in entry["pos"])


def draw_console():
    block("iron bed", 777, 444, 1554, 888, .021, -.011, iron, .003)
    block("upper casting", 777, 263.75, 1524, 397.5, .007, -.0035, engraved_cast_face(iron), .002)
    block("lower casting", 777, 704, 1524, 366.5, .007, -.0035, iron, .002)
    for y, h in [(32.5, 65), (491.5, 58)]:
        block("walnut cross rail", 777, y, 1524, h, .011, -.005, walnut, .002)
    for x in (9, 1545):
        block("walnut cheek", x, 444, 18, 886, .021, -.006, walnut, .0025)
    for x in (18, 1536):
        for y in (24, 448, 870):
            mark("case fastener", x, y)
    block("nameplate", 194, 32.5, 296, 39, .0022, .001, brass, .0012)
    type_on_face("nameplate.engraving", "CA-72   PNEUMATIC WORKS", 194, 38, 18, .0022, ink=black_ink)
    for x in (58, 330):
        mark("nameplate rivet", x, 33, .0028)

    paths = [
        ("oscillator 1", [(104,104),(104,132),(420,132)], 2.5),
        ("oscillator 2", [(188,104),(188,123),(419,123)], 2.5),
        ("oscillator 3", [(272,104),(272,114),(419,114)], 2.5),
        ("noise", [(356,104),(419,104)], 2.5),
        ("host auxiliary", [(520,101),(670,101),(670,125)], 2.5),
        ("feedback", [(1260,125),(1260,81),(670,81),(670,101)], 3.1),
        ("A-440", [(1225,294),(1249,294),(1249,125)], 2.6),
        ("main audio", [(423,125),(1521,125)], 6.6),
    ]
    for name, points, radius in paths:
        elbow("pipe." + name, points, radius, .004, pipe_iron)
    for a, b in zip(
        [(415, 119), (444, 125), (714, 125), (1050, 125), (1295, 125)],
        [(12, 42), (9, 20), (9, 20), (9, 20), (9, 20)],
    ):
        x, y = a
        w, h = b
        block("bolted flange", x, y, w, h, .009, .0041, brass, .001)
        for dx in (-w * .29, w * .29):
            for dy in (-h*.34, h*.34):
                turned("hex bolt", x + dx, y + dy,
                       [(0,.0085),(1.45,.0085),(1.45,.0095),(0,.0095)], blued, 6)
    for x in (452, 703, 1037, 1208, 1513):
        tube("direction of audio", [(x-3,128,.0071),(x+3,125,.0071),(x-3,122,.0071)], .5, brass)
    tube("A-440 inlet direction", [(1247,146,.0051),(1249,140,.0051),(1251,146,.0051)], .55, brass)
    tube("feedback return direction", [(1093,78,.0054),(1086,81,.0054),(1093,84,.0054)], .55, brass)
    for x in (415, 714, 1050, 1252):
        tube("engraved stage boundary", [(x,146,.0002),(x,447,.0002)], .35, pipe_iron)

    moving = []
    for entry in SCENE_MAP:
        if entry["surface"] != "upper":
            continue
        kind = entry["kind"]
        name = entry["id"]
        x, y = convert_position(entry)
        x1, y1, x2, y2 = entry["hit"]
        hit_w, hit_h = (x2-x1)/2, (y2-y1)/2
        first = set(bpy.data.objects)
        if kind in {"knob", "selector"}:
            radius = hit_w/2 - 4
            if name in {"filter_mode","filter_poles"}:
                radius *= .75
            gland(name + ".seat", x, y, radius + 1.3)
            first = set(bpy.data.objects)
            knob(name, x, y, radius, kind == "selector")
        elif kind in {"button", "switch", "toggle"}:
            if kind == "button":
                hit_w, hit_h = 33, 15
            elif kind == "toggle":
                hit_w = 14
            cap = rocker(name, x, y, hit_w - 4, hit_h - 4, hit_h > hit_w)
            switches[name] = cap
            first = set(bpy.data.objects) - {cap}
        elif name == "power_lamp":
            gland(name, x, y, 12)
            turned(name + ".glass", x, y, [(0,.0015),(9,.0015),(9,.0027),(7,.0043),(0,.0058)], amber_glass)
        elif name == "quality_indicator":
            gland(name, x, y, 28)
        elif name == "overload":
            gauge()
        elif kind == "jack":
            gland(name, x, y, 13)
        if kind in {"knob", "selector", "button", "switch", "toggle"}:
            moving.extend(set(bpy.data.objects) - first)
        if name in {"osc2_timed", "osc3_timed"}:
            # Seats and caps vanish outside the oscillator RANGE's LO detent.
            timed_parts.extend(o for o in (bpy.data.objects.get(name), bpy.data.objects.get(name+".seat")) if o)

    for legend in PACK["text"]:
        x, y = legend["at"]
        size = legend["size"] * .72
        type_on_face("face.caption", legend["text"], x/2, (y+130)/2, size, center=True)
    upper = PROOF.find(f"{SVG}g[@id='upper-controls']")
    for control in upper:
        name = control.get("id")
        x, y = positions[name]
        for caption in control.findall(SVG + "text"):
            words = " ".join(caption.itertext()).strip()
            dy = float(caption.get("y"))
            if name in {"quality_indicator", "keyboard_control_1", "keyboard_control_2"}:
                continue
            if name in switches and abs(dy) < 11 and words != "HI":
                cap = switches[name]
                rotation = cap.rotation_euler.copy()
                cap.rotation_euler = (0, 0, 0)
                ink = type_on_face(name + ".caption", words, x, y, 9.6, .00445,
                                   ink=black_ink, center=True, limit=25 if name.endswith("_timed") else 48)
                bpy.context.view_layer.update()
                ink.parent = cap
                ink.matrix_parent_inverse = cap.matrix_world.inverted()
                cap.rotation_euler = rotation
                moving.append(ink)
                if name in {"osc2_timed", "osc3_timed"}:
                    timed_parts.append(ink)
                continue
    return moving


def rail_console(hosted):
    preexisting = set(bpy.data.objects)
    caps = {}
    if hosted:
        fixtures = json.loads((OUT / "source-layout/lower.json").read_text())["controls"]
        screen = next(f for f in fixtures if f.get("param") == "preset_name")
        window("hosted/preset", screen["x"]/2, (925+screen["y"])/2, screen["w"]/2, screen["h"]/2)
        buttons = [(f["param"], f["x"]/2, f["w"]/2) for f in fixtures if f["kind"] == "rail_key"]
        names = {"keyboard":"keys","mpe":"exp"}
    else:
        window("rail/name", 526.5, 490, 791, 25)
        buttons = [(e["id"].split(".")[-1], e["pos"][0]/2, (e["hit"][2]-e["hit"][0])/2)
                   for e in SCENE_MAP if e["surface"] == "rail" and e["id"] != "rail.name"]
        names = {}
    prefix = "hosted/" if hosted else "rail/"
    for source, x, width in buttons:
        ident = names.get(source, source)
        words = {"star":"FAV","prev":"<","next":">","settings":"SET"}.get(ident, ident.upper())
        name = prefix + ident
        cap = block(name, x, 490, width, 29, .0030, .0015, brass, .0008)
        caps[ident] = cap
        caption = type_on_face(name + ".caption", words, x, 490, 12.4, .00312,
                               ink=black_ink, center=True, limit=width-8)
        bpy.context.view_layer.update()
        caption.parent = cap
        caption.matrix_parent_inverse = cap.matrix_world.inverted()
    return set(bpy.data.objects)-preexisting, caps


def lower_console():
    preexisting = set(bpy.data.objects)
    tempo = positions["standalone.tempo"]
    window("standalone/tempo", *tempo, 124.5, 35)
    for value in ("typing", "midi", "panic"):
        x, y = positions[f"standalone.{value}"]
        name = "standalone/" + value
        block(name + ".seat", x, y, 46, 34, .0015, .00045, blued, .0007)
        cap = block(name, x, y, 43, 31, .003, .0015, brass)
        caption = type_on_face(name + ".caption", value.upper(), x, y, 12.4, .00315,
                               ink=black_ink, center=True, limit=35)
        bpy.context.view_layer.update()
        caption.parent = cap
        caption.matrix_parent_inverse = cap.matrix_world.inverted()
        standalone_caps[value] = cap
    corner = set(bpy.data.objects)-preexisting
    window("keyboard_range", *positions["keyboard_range"], 174, 16.5)
    for name, sign in [("octave_down", "-"), ("octave_up", "+")]:
        x, y = positions[name]
        block(name, x, y, 27, 19, .0030, .0015, brass, .00075)
        type_on_face(name + ".caption", sign, x, y, 12.4, .0032, ink=black_ink, center=True)

    block("key bed", 862, 712, 1325, 315, .004, -.0008, gasket, .001)
    for child in PROOF.iter():
        if child.get("id", "").startswith("key-"):
            n, obj = key_mesh(child)
            keys[n] = obj
    type_on_face("left hand", "PERFORMANCE", 22, 540, 12, align="LEFT")
    for name in ("pitch_wheel", "mod_wheel"):
        x, y = positions[name]
        block(name + ".well", x, y, 60, 130, .003, .001, gasket, .0012)
        cap = block(name, x, y+5, 49, 99, .0074, .004, iron, .002)
        switches[name] = cap
        for dy in range(-36, 47, 8):
            flute = tube(name + ".flute", [(x-19,y+dy,.008),(x+19,y+dy,.008)], .65, pipe_iron)
            bpy.context.view_layer.update()
            flute.parent = cap
            flute.matrix_parent_inverse = cap.matrix_world.inverted()
        type_on_face(name + ".legend", name.split("_")[0].upper(), x, y+82, 10)
    for name in ("glide_on", "decay_on", "retrigger", "note_priority"):
        x, y = positions[name]
        switches[name] = rocker(name, x, y, 43, 21)
        type_on_face(name + ".legend", {"note_priority": "PRIORITY"}.get(name, name.split("_")[0].upper()), x, y+26, 9.2)
    for name in ("glide_jack", "decay_jack"):
        x, y = positions[name]
        # Oxidized inserts for the source editor's dim, inert sockets.
        turned(name, x, y, [(0, .0001), (11, .0001), (11, .0015), (9, .002),
                            (6, .002), (6, .001), (0, .001)], blued, segments=12)
        turned(name + ".well", x, y, [(0, .0011), (5.7, .0011), (5.7, .0014), (0, .0014)], gasket)
    gland("velocity_jack", *positions["velocity_jack"], 11)
    meter_x = (positions["velocity_lamp.1"][0] + positions["velocity_lamp.10"][0]) / 2
    type_on_face("velocity_jack.legend", "VELOCITY", meter_x,
                 positions["velocity_jack"][1] - 5.5, 9.2)
    for i in range(1,11):
        x, y = positions[f"velocity_lamp.{i}"]
        block(f"velocity_lamp/{i}", x, y, 5, 5, .0025, .0012, amber_glass, .0004)
    for n in range(3):
        x = 1529 + n*5
        tube("resize_grip" if n == 0 else "resize notch", [(x,880,.0005),(x+7,873,.0005)], .7, brass)
    return corner


def render(path, region=None, samples=32):
    scene.cycles.samples = samples
    scene.render.use_border = region is not None
    scene.render.use_crop_to_border = region is not None
    if region:
        x0, y0, x1, y1 = region
        scene.render.border_min_x = x0 / DRAW_WIDTH
        scene.render.border_max_x = x1 / DRAW_WIDTH
        scene.render.border_min_y = 1-y1 / DRAW_HEIGHT
        scene.render.border_max_y = 1-y0 / DRAW_HEIGHT
    scene.render.filepath = str(OUT / path)
    bpy.ops.render.render(write_still=True)


scene, device = reset_scene(32)
assert device in {"OPTIX", "CUDA"}, f"Expected the leased GPU, got {device}"
scene.cycles.adaptive_threshold = .025
print(f"Cycles {device}, native {WIDTH}x{HEIGHT}", flush=True)
setup_studio_lights(scene, center=(0.0, 0.0, 0.0))
bpy.context.preferences.filepaths.save_version = 0
make_ortho_cam(scene, 0, 0, WIDTH, HEIGHT, WIDTH/.680)
fonts = {bold: bpy.data.fonts.load(str(FONT_DIR / f"URWGothic-{name}.otf"))
         for bold, name in [(False, "Book"), (True, "Demi")]}
iron = finish("pw.iron.sandcast", "#211f1c", .82, .16,
              grain=((1250,1460,1180), "#181715", "#302c27"), bump=.00012)
pipe_iron = finish("pw.iron.pipe", "#292622", .61, .11,
                   grain=((1300,1500,1400), "#201e1c", "#38332d"), bump=.00011)
walnut = finish("pw.walnut.oiled", "#3c2319", .55,
                grain=((28,580,490), "#23130d", "#5b331e"), bump=.00015)
brass = finish("pw.brass.satin", "#ae904d", .42, 1.0)
brass.node_tree.nodes.get("Principled BSDF").inputs["Anisotropic"].default_value = .30
cap_brass = brass.copy()
cap_brass.name = "pw.brass.satin.turned"
nodes = cap_brass.node_tree
coord = nodes.nodes.new("ShaderNodeTexCoord")
radius = nodes.nodes.new("ShaderNodeVectorMath")
radius.operation = "LENGTH"
nodes.links.new(coord.outputs["Object"], radius.inputs[0])
bands = nodes.nodes.new("ShaderNodeMath")
bands.operation = "MULTIPLY"
bands.inputs[1].default_value = 13500
nodes.links.new(radius.outputs["Value"], bands.inputs[0])
sine = nodes.nodes.new("ShaderNodeMath")
sine.operation = "SINE"
nodes.links.new(bands.outputs[0], sine.inputs[0])
roughness = nodes.nodes.new("ShaderNodeMath")
roughness.operation = "MULTIPLY_ADD"
roughness.inputs[1].default_value = .025
roughness.inputs[2].default_value = .41
nodes.links.new(sine.outputs[0], roughness.inputs[0])
nodes.links.new(roughness.outputs[0], nodes.nodes.get("Principled BSDF").inputs["Roughness"])
blued = finish("pw.iron.burnished", "#252727", .46, .46)
gasket = finish("pw.glass.liner", "#171915", .55)
ivory = finish("pw.engraving.ivory", "#f2e4ca", .65)
black_ink = finish("pw.engraving.dark", "#21170f", .73)
key_ivory = finish("pw.key.ivory", "#e2d1b1", .57)
glass = finish("pw.glass.clear", "#f0e9df", .095, transmission=.96)
dark_glass = finish("pw.glass.smoked", "#242921", .21, transmission=.72)
amber_glass = finish("pw.lamp.amber.unlit", "#844b20", .23, transmission=.63)
positions = {entry["id"]: convert_position(entry) for entry in SCENE_MAP}
switches, keys, standalone_caps = {}, {}, {}
range_hands, timed_parts, caption_sizes = [], [], []
moving_controls = draw_console()
corner = lower_console()
standalone_rail, rail_caps = rail_console(False)
hosted_rail, _ = rail_console(True)

if "--native" in sys.argv:
    sys.path.insert(0, str(ROOT / "design/full"))
    from render_assets import export
    from loom import place
    cloth = finish("pw.modulation.cloth", "#544031", .86, grain=((2200, 1400, 2900),
                   "#33281e", "#87664c"), bump=.00016)
    thread = finish("pw.modulation.thread", "#c0a17d", .8)
    place(gland, elbow, cloth, thread, type_on_face)
    export(OUT, scene, SCENE_MAP, positions, switches, keys, corner, standalone_rail,
           hosted_rail, world, render, moving_controls, timed_parts)
    sys.exit(0)


def hide(objects, value):
    for obj in objects:
        obj.hide_render = value


hide(hosted_rail, True)
hide([*moving_controls, *keys.values(), *switches.values(), *timed_parts], True)
render("cycles-face.png", samples=22)
hide([*moving_controls, *keys.values(), *switches.values()], False)
hide(timed_parts, True)
render("cycles-hero.png", samples=44)

def alpha_mask(path, include):
    visibility = {obj: obj.hide_render for obj in bpy.data.objects}
    for obj, hidden in visibility.items():
        obj.hide_render = hidden or not include(obj)
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    render(path, samples=8)
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    for obj, hidden in visibility.items():
        obj.hide_render = hidden


def obstacle(obj):
    # Exclude only the substrate. All raised hardware and all modeled ink stay protected.
    return not obj.name.startswith(("iron bed", "upper casting", "lower casting",
                                    "walnut cross rail", "walnut cheek", "key bed"))


caps = {obj for obj in standalone_rail | corner if obj.name.endswith(".caption")}
alpha_mask("caption-ink-mask.png", caps.__contains__)
alpha_mask("standalone-obstacles.png", obstacle)
mixer = ("osc1_on", "osc2_on", "osc3_on", "noise_on")
alpha_mask("mixer-seat-mask.png", lambda obj: obj.name.startswith(mixer))
hide(standalone_rail | corner, True)
hide(hosted_rail, False)
render("cycles-hosted.png", samples=44)
alpha_mask("hosted-obstacles.png", obstacle)
hide(hosted_rail, True)
hide(standalone_rail | corner, False)

# One cap sample at a known state, with unchanged 4K scale and lighting.
part_region = (515, 153, 630, 221)
render("switch-released.png", part_region)
switches["osc1_on"].rotation_euler.y *= -1
render("switch-pressed.png", part_region)
switches["osc1_on"].rotation_euler.y *= -1
corner_region = (1205, 10, 1507, 60)
render("standalone-released.png", corner_region)
standalone_caps["panic"].location.z -= .00125
standalone_caps["panic"].rotation_euler.x = -.12
render("standalone-held.png", corner_region)
standalone_caps["panic"].location.z += .00125
standalone_caps["panic"].rotation_euler.x = 0
held_rail = rail_caps["keys"]
held_rail.location.z -= .0017
held_rail.rotation_euler.x = -.069
render("rail-held.png", (1205, 470, 1435, 512))
held_rail.location.z += .0017
held_rail.rotation_euler.x = 0

range_before = [(hand.location.copy(), hand.rotation_euler.copy()) for hand, *_ in range_hands]
for hand, x, y, r in range_hands:
    angle = radians(-83.75)
    hand.location = world(x + r*sin(angle), y - r*cos(angle), hand.location.z)
    hand.rotation_euler.z = -angle
hide(timed_parts, False)
render("oscillator-lo.png", (16, 219, 403, 385))
for (hand, *_), (location, rotation) in zip(range_hands, range_before):
    hand.location, hand.rotation_euler = location, rotation
hide(timed_parts, True)

key_region = (325, 552, 575, 873)
render("keys-released.png", key_region)
keys[46].rotation_euler.x = .068
keys[47].rotation_euler.x = .034
render("keys-pressed.png", key_region)

# A raking view shows the two physical heights. Only the camera moves.
camera = scene.camera
camera_location = camera.location.copy()
camera_rotation = camera.rotation_euler.copy()
camera_scale = camera.data.ortho_scale
scene.render.resolution_x, scene.render.resolution_y = 860, 545
look = Vector(world(431, 716, .002))
camera.location = look + Vector((.072, -.32, .38))
camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.ortho_scale = .14
render("keys-rake-pressed.png", samples=36)
for note in (46, 47):
    keys[note].rotation_euler.x = 0
render("keys-rake-released.png", samples=36)
scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
camera.location, camera.rotation_euler = camera_location, camera_rotation
camera.data.ortho_scale = camera_scale

surfaces = {"upper", "keys", "rail", "standalone", "wheels", "window"}
with (OUT / "checks/scene-elements.tsv").open("w") as file:
    report = csv.writer(file, delimiter="\t", lineterminator="\n")
    report.writerow(("surface", "control", "element", "present"))
    for item in SCENE_MAP:
        if item["surface"] in surfaces:
            found = item["element"] in bpy.data.objects
            report.writerow((item["surface"], item["id"], item["element"], found))
            assert found, item
with (OUT / "checks/caption-mesh.tsv").open("w") as file:
    report = csv.writer(file, delimiter="\t", lineterminator="\n")
    report.writerow(("element", "words", "ink_height_4k"))
    report.writerows(caption_sizes)

scene.render.use_border = False
scene.render.use_crop_to_border = False
scene.render.filepath = "//cycles-hero.png"
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "pneumatic-works.blend"))
