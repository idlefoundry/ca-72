"""Build the Pneumatic Works concept and render the two review cameras in Cycles."""
import argparse
from math import cos, pi, radians, sin
from pathlib import Path
import os
import subprocess
import sys
import time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artwork import (  # noqa: E402
    CONTROLS, HEIGHT, LABEL_FONT, SPEC, TITLE_FONT, WIDTH, Legend,
    dial_angle, dial_marks, hardware_size, knob_radius, legends, readout,
    polar, selector_legends, shown_value,
)

S = SPEC["metres_per_unit"]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--samples", type=int, default=32)
parser.add_argument("--scale", type=int, default=100, help="Resolution percentage")
parser.add_argument("--check-only", action="store_true", help="Build and check the scene without rendering")
parser.add_argument("--wait-for-gpu", action="store_true", help="Wait until other GPU batches exit")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
args.out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def xyz(x, y, z=0):
    return Vector(((x - WIDTH / 2) * S, (HEIGHT / 2 - y) * S, z * S))


def rgb(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in channels)


def material(name, value, metal=0, rough=.52):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb(value), 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return mat, bsdf


def grained(name, dark, light, metal, rough, grain, coarse_scale, fine_scale, depth):
    mat, bsdf = material(name, dark, metal, rough)
    tree = mat.node_tree
    nodes, link = tree.nodes, tree.links.new
    coords = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = grain
    link(coords.outputs["Object"], stretch.inputs[0])

    coarse = nodes.new("ShaderNodeTexNoise")
    coarse.inputs["Scale"].default_value = coarse_scale
    coarse.inputs["Detail"].default_value = 4
    coarse.inputs["Roughness"].default_value = .64
    link(stretch.outputs["Vector"], coarse.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .22
    ramp.color_ramp.elements[1].position = .78
    ramp.color_ramp.elements[0].color = (*rgb(dark), 1)
    ramp.color_ramp.elements[1].color = (*rgb(light), 1)
    link(coarse.outputs["Fac"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    roughness = nodes.new("ShaderNodeMapRange")
    roughness.inputs["To Min"].default_value = max(.15, rough - .12)
    roughness.inputs["To Max"].default_value = min(.95, rough + .12)
    link(coarse.outputs["Fac"], roughness.inputs["Value"])
    link(roughness.outputs["Result"], bsdf.inputs["Roughness"])
    fine = nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = fine_scale
    fine.inputs["Detail"].default_value = 2
    link(stretch.outputs["Vector"], fine.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .32
    bump.inputs["Distance"].default_value = depth
    link(fine.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


iron = grained("Sand-cast iron, rubbed", "202120", "343632", .24, .71, (1,1,1), 52, 4200, .00013)
pipe_iron = grained("Pipe iron and mill scale", "35322c", "6b6253", .78, .44, (1,1,1), 115, 2800, .00010)
walnut = grained("Oiled American black walnut", "1e100a", "56301d", 0, .48, (.27, 17, 14), 38, 170, .00015)
brass = grained("Tarnished yellow brass", "624320", "ac8044", .84, .42, (1,1,1), 190, 3400, .00006)
brass_rim = grained("Handled brass edges", "806033", "c9a261", .83, .32, (1,1,1), 167, 3600, .00003)
black = grained("Blackened lever and wheel metal", "151311", "2b251d", .38, .49, (1,1,1), 175, 3000, .00009)
braid = grained("Oiled cloth braid", "364335", "7f8e78", .02, .81, (1.5, 1.5, 1), 96, 4800, .00021)
ivory, _ = material("Ivory-filled iron legends", "ded1ae", .08, .65)
soot, _ = material("Darkened engraved cuts", "18150f", .12, .74)
paper, _ = material("Yellowed gauge paper", "ddc390", 0, .79)
needle_red, _ = material("Lead-red scale mark", "9d341f", .18, .44)
glass, glass_shader = material("Clear gauge glass", "fff8e6", 0, .055)
glass_shader.inputs["Transmission Weight"].default_value = 1.0
glass_shader.inputs["IOR"].default_value = 1.48
amber, amber_shader = material("Amber glass pilot", "b46b25", .08, .23)
amber_shader.inputs["Transmission Weight"].default_value = .33
amber_shader.inputs["Emission Color"].default_value = (*rgb("f3a551"), 1)
amber_shader.inputs["Emission Strength"].default_value = 1.05

label_font = bpy.data.fonts.load(str(LABEL_FONT))
title_font = bpy.data.fonts.load(str(TITLE_FONT))


def finish(obj, name, mat, parent=None):
    obj.name = name
    obj.data.materials.append(mat)
    if parent:
        # Parent carries the control identity. Its transform is the scene origin.
        obj.parent = parent
    return obj


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Machined edge", "BEVEL")
    mod.width = width * S
    mod.segments = segments
    mod = obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    mod.keep_sharp = True


def box(name, x, y, z, w, h, d, mat, edge=2, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz(x, y, z))
    obj = bpy.context.object
    obj.scale = (w * S, h * S, d * S)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if edge:
        bevel(obj, edge)
    return finish(obj, name, mat, parent)


def metal_round(name, x, y, z, r, depth, mat, axis=(0, 0, 1), sides=64, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r*S, depth=depth*S,
                                       location=xyz(x, y, z))
    obj = bpy.context.object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4 and sides > 12
    bevel(obj, min(1.3, depth * .22), 3)
    return finish(obj, name, mat, parent)


def trace(name, points, r, mat, parent=None, smooth=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r * S
    curve.bevel_resolution = 3 if r < 2 else 5
    curve.use_fill_caps = True
    if smooth:
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for point, (x, y, z) in zip(spline.bezier_points, points):
            point.co = xyz(x, y, z)
            point.handle_left_type = point.handle_right_type = "AUTO"
    else:
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for point, (x, y, z) in zip(spline.points, points):
            point.co = (*xyz(x, y, z), 1)
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    return finish(obj, name, mat, parent)


def mark(name, points, z, r, mat, parent=None):
    return trace(name, [(x, y, z) for x, y in points], r, mat, parent)


def lettering(legend, z, mat, parent=None):
    data = bpy.data.curves.new(legend.value, "FONT")
    data.body = legend.value
    data.font = title_font if legend.title else label_font
    data.size = legend.size * S
    data.space_character = 1.09 if legend.title else 1.0
    obj = bpy.data.objects.new(legend.value, data)
    scene.collection.objects.link(obj)
    obj.parent = parent
    bpy.context.view_layer.update()
    bounds = obj.bound_box
    x = (min(p[0] for p in bounds) + max(p[0] for p in bounds)) / 2
    y = (min(p[1] for p in bounds) + max(p[1] for p in bounds)) / 2
    obj.location = xyz(legend.x, legend.y, z) - Vector((x, y, 0))
    data.materials.append(mat)
    return obj


def screw(x, y, z, r=8, tilt=24, parent=None):
    metal_round("Slotted screw", x, y, z, r, r*.60, brass, parent=parent)
    v = (r * .7 * cos(radians(tilt)), r * .7 * sin(radians(tilt)))
    mark("Slot", [(x - v[0], y - v[1]), (x + v[0], y + v[1])], z + r*.31,
         r*.11, soot, parent)


def lathe(name, x, y, profile, mat, parent, lobes=0, phase=0, annular=False):
    """Closed turned mesh. Shallow flutes are cut into the gripping rings."""
    sides = lobes * 6 if lobes else 96
    verts = []
    for r, z, cut in profile:
        for i in range(sides):
            angle = 2*pi*i/sides
            radius = r - cut * (0.5 + 0.5*cos(lobes*angle))**2 if lobes else r
            verts.append((S*radius*cos(angle + phase), S*radius*sin(angle + phase), S*z))
    rings = len(profile)
    quads = [(ring*sides + i, ring*sides + (i+1)%sides,
              ((ring+1)%rings)*sides + (i+1)%sides, ((ring+1)%rings)*sides + i)
             for ring in range(rings if annular else rings-1) for i in range(sides)]
    caps = [] if annular else [tuple(reversed(range(sides))), tuple(range((rings-1)*sides, rings*sides))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], quads + caps)
    mesh.update()
    for face in mesh.polygons[:len(quads)]:
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = xyz(x, y)
    return finish(obj, name, mat, parent)


def rotary(c, parent):
    x, y = c["pos"]
    kind = c["kind"]
    r = knob_radius(kind)
    angle = dial_angle(c)
    metal_round("Panel ferrule", x, y, 3, r*.78, 6, black, parent=parent)
    lathe("Turned stepped skirt", x, y, [
        (r*.91, 4, 0), (r, 7, 0), (r, 13, 0), (r*.96, 18, 0), (r*.77, 22, 0),
    ], brass_rim, parent)
    if kind == "selector":
        blade = box("Detent selector lever", x, y, 39, 37, 76, 38, black, 7, parent)
        blade.rotation_euler.z = -radians(angle)
        a, b = polar(x, y, 25, angle)
        mark("Ivory selector witness", [(x,y),(a,b)], 58.5, 2.6, ivory, parent)
    else:
        lathe("Fluted turned brass grip", x, y, [
            (r*.76, 16, 0), (r*.80, 22, 0), (r*.80, 25, 3.3), (r*.80, 47, 3.3),
            (r*.78, 51, 0), (r*.72, 54, 0),
        ], brass, parent, lobes=36, phase=-radians(angle))
        metal_round("Recessed blackened cap", x, y, 52, r*.64, 5, black, parent=parent)
        mark("Inlaid witness", [polar(x,y,r*.29,angle), polar(x,y,r*.67,angle)],
             55.2, 2.5, ivory, parent)
    for start, end in dial_marks(c):
        mark("Filled scale tick", [start, end], .62, 1.4, ivory, parent)
    if kind == "selector":
        for item in selector_legends(c):
            if isinstance(item, Legend):
                lettering(item, 1, ivory, parent)
            else:
                mark("Filled waveform legend", item, .6, 1.12, ivory, parent)


def rocker(c, parent):
    x, y = c["pos"]
    hit_w, hit_h = hardware_size(c)
    w, h = hit_w - 5, hit_h - 5
    vertical = c["kind"] == "vertical_switch"
    on = shown_value(c) > .5
    if c["id"] == "noise_type":
        on = False
    box("Cast switch frame", x, y, 5, w, h, 10, brass, 6, parent)
    box("Recess under lever", x, y, 10.1, w-15, h-14, 2, soot, 4, parent)
    lever = box("Pivoted switch lever", x, y, 17, w-26, h-22, 17, black, 4, parent)
    tilt = radians(12) * (1 if on else -1)
    if vertical:
        lever.rotation_euler.x = tilt
        line_y = y + (.28 if on else -.28)*h
        mark("Switch witness", [(x-6,line_y),(x+6,line_y)], 29, 1.5, brass_rim, parent)
    else:
        lever.rotation_euler.y = -tilt
        line_x = x + (.28 if on else -.28)*w
        mark("Switch witness", [(line_x,y-6),(line_x,y+6)], 31, 1.55, brass_rim, parent)


def wheel(c, parent):
    x, y = c["pos"]
    box("Cast wheel surround", x, y, 5, 113, 242, 10, brass, 8, parent)
    box("Wheel recess", x, y, 10.3, 94, 220, 2, soot, 8, parent)
    # The wheel crown is an actual arc in section, with ribs crossing the rim.
    metal_round("Wheel", x, y, -88, 132, 80, black, axis=(1,0,0), parent=parent)
    for i in range(-6, 7):
        angle = radians(i * 8)
        py = y + 133*sin(angle)
        z = -88 + 133*cos(angle)
        mark("Wheel grip rib", [(x-36, py),(x+36,py)], z, 2.7, black, parent)
    if c["id"] == "pitch_wheel":
        mark("Pitch centre witness", [(x-20,y),(x+20,y)], 46, 1.5, ivory, parent)
    else:
        metal_round("Modulation wheel witness", x, y - 25, 43, 4, 3, brass_rim, parent=parent)


def gauge(x, y, parent):
    lathe("Manometer bezel", x, y, [
        (48, 0, 0), (54, 4, 0), (54, 16, 0), (52, 21, 0), (49, 25, 0), (43, 26, 0),
        (42, 24, 0), (42, 6, 0), (36, 4, 0),
    ], brass_rim, parent, annular=True)
    metal_round("Gauge dial", x, y, 9, 42, 5, paper, parent=parent)
    for i in range(17):
        angle = -128 + 16*i
        mat = needle_red if i >= 13 else soot
        mark("Gauge graduation", [polar(x,y,34,angle), polar(x,y,27 if i % 4 == 0 else 30,angle)],
             12, 1.1, mat, parent)
    for label, angle in (("0",-122), ("5",0), ("10",118)):
        a, b = polar(x, y, 20, angle)
        lettering(Legend(a, b, label, 9), 12.4, soot, parent)
    end = polar(x, y, 32, 60)
    tail = polar(x, y, 9, 240)
    mark("Gauge needle", [tail, end], 15, 1.45, needle_red, parent)
    metal_round("Needle hub", x, y, 15.8, 5, 3, black, parent=parent)
    metal_round("Gauge glass", x, y, 22.5, 43, 1.8, glass, parent=parent)


def build_control(c):
    x, y = c["pos"]
    w, h = hardware_size(c)
    kind = c["kind"]
    parent = bpy.data.objects.new(c["element"], None)
    assert parent.name == c["element"]
    scene.collection.objects.link(parent)
    parent["states"] = " | ".join(c["states"])
    parent["source"] = c.get("param", c["id"])
    if kind in {"knob", "large_knob", "selector"}:
        rotary(c, parent)
    elif kind in {"switch", "vertical_switch"}:
        rocker(c, parent)
    elif kind == "wheel":
        wheel(c, parent)
    elif kind == "gauge":
        gauge(x, y, parent)
    elif kind == "socket":
        r = min(w, h) / 2
        metal_round("Socket nut", x, y, 5, r*.88, 10, brass, sides=6, parent=parent)
        metal_round("Socket lip", x, y, 11, r*.65, 6, black, parent=parent)
        metal_round("Socket opening", x, y, 14, r*.47, .8, soot, parent=parent)
    elif kind == "lamp":
        metal_round("Pilot screw ring", x, y, 7, 25, 14, brass, parent=parent)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1,
                                             location=xyz(x,y,15))
        obj = bpy.context.object
        obj.scale = (18*S,18*S,13*S)
        for face in obj.data.polygons:
            face.use_smooth = True
        finish(obj, "Amber glass jewel", amber, parent)
    elif kind == "slider":
        box("Machined slider bed", x, y, 3, w-20, 28, 6, brass, 4, parent)
        box("Slider travel slot", x, y, 6.1, w-32, 9, 1.8, soot, 3, parent)
        hx = x + (shown_value(c) - .5) * (w - 48)
        box("Slider thumb", hx, y, 12, 23, h-7, 22, brass_rim, 4, parent)
        for d in (-5, 0, 5):
            mark("Thumb grip", [(hx+d,y-14),(hx+d,y+14)], 23.3, .8, soot, parent)
    elif kind == "grip":
        box("Recessed grip fitting", x, y, 2, w, h, 4, black, 5, parent)
        for d in (-11, 0, 11):
            mark("Grip flute", [(x-10+d,y+9),(x+10+d,y-9)], 5, 1.8, brass_rim, parent)
    elif kind == "plate":
        box("Reversible brass plaque", x, y, 4, w, h, 8, brass, 5, parent)
        for side in (-1, 1):
            screw(x+side*(w/2-19),y,9,6, parent=parent)
        lettering(Legend(x,y,"CA-72",54,True),8.2,soot,parent)
    elif kind in {"display", "tooltip", "button"}:
        button = kind == "button"
        box("Inset frame", x,y, 3, w, h, 6, brass, 4, parent)
        box("Inset surface", x,y, 7 if button else 6, w-7, h-7, 9 if button else 3,
            black, 3, parent)
        content = c["label"] if button else readout(c)
        lettering(Legend(x,y,content,31 if button else 29),12 if button else 8,ivory,parent)
    else:
        raise ValueError(kind)
    return parent


def pipework():
    mark("Main audio trunk", SPEC["pipe"], 22, 16, pipe_iron)
    for x in SPEC["flanges"]:
        for dx in (-7, 7):
            metal_round("Audio union flange", x+dx, 223, 22, 26, 9, pipe_iron, axis=(1,0,0))
        for dy in (-20, 20):
            metal_round("Union bolt", x,223+dy,31,5,28,brass, axis=(1,0,0), sides=6)
        box("Pipe mounting saddle", x, 223, 4, 47, 65, 8, black, 5)
        for dy in (-27, 27):
            screw(x, 223+dy, 9, 4)
    # The larger iron barrels keep the transfer line continuous through the filter and VCA.
    for x in (2029, 2635):
        metal_round("Inline cast housing", x,223,25,22,140,pipe_iron, axis=(1,0,0))
        for end in (-65, 65):
            metal_round("Inline housing rim", x+end,223,25,25,9,brass, axis=(1,0,0))
    for x in SPEC["flow_arrows"]:
        box("Flow index", x-4,223,40,48,18,4,brass_rim,3)
        mark("Raised arrow", [(x-13,216),(x+3,223),(x-13,230)], 42.4, 1.85, soot)
    mark("Mixer input collector", SPEC["mixer_feed"], 11, 8, pipe_iron)
    metal_round("Collector tee", 1690,223,19,18,20,pipe_iron)
    for x, y in SPEC["mixer_branches"]:
        mark("Source inlet", [(x,y),(1690,y)], 9, 5.5, pipe_iron)
        metal_round("Branch ferrule", x,y,9,8,12,brass,axis=(1,0,0))
        metal_round("Branch tee", 1690,y,10,10,16,pipe_iron)
    mark("External feed", SPEC["external_feed"], 10, 6.6, brass)
    # Lift the return over the cloth crossing, leaving clearance around both fittings.
    route = [(x,y,11) for x,y in SPEC["return"][:-2]]
    route.extend([(1136,1004,17),(1125,993,24),(1125,972,24),(1125,957,11)])
    route.append((*SPEC["return"][-1],11))
    trace("Feedback return", route, 7.0, brass)
    metal_round("Voice output tee", 2838,223,24,16,24,pipe_iron)
    for x in (1222, 1286, 1655, 2340, 2825):
        y = 946 if x == 1222 else 1019
        metal_round("Return union", x,y,11,11,11,brass_rim,axis=(1,0,0))
    for x in (1380, 2210):
        box("Return flow index", x+6,1019,19,38,16,4,brass_rim,3)
        mark("Return arrow", [(x+12,1014),(x,1019),(x+12,1024)], 21.4, 1.6, soot)
    for points in SPEC["modulation"]:
        trace("Cloth modulation lead", [(x,y,7) for x,y in points], 4.1, braid, smooth=True)
        for x, y in (points[0], points[-1]):
            metal_round("Braid ferrule", x,y,5,7.3,10,brass)


def stage_labels():
    for legend in legends():
        if legend.title and legend.y == 181:
            width = max(140, 28 * len(legend.value))
            box("Engraved station plaque", legend.x, legend.y, 2.4, width, 42, 4.8, brass, 4)
            for side in (-1, 1):
                screw(legend.x + side*(width/2-11),legend.y,6,4.3)
            lettering(legend, 5.1, soot)
        else:
            lettering(legend, 1.0, ivory)


box("Oiled walnut case", WIDTH/2, HEIGHT/2, -63, WIDTH, HEIGHT, 126, walnut, 25)
box("Single cast-iron face", WIDTH/2, HEIGHT/2, -5.2, WIDTH-62, HEIGHT-68, 10.4, iron, 3)
for x in (54, WIDTH-54):
    for y in (62, 992, 1143):
        screw(x, y, 1.8, 8, -33 if x == 54 else 24)
for _, _, x in SPEC["stages"][:-1]:
    mark("Scribed vertical guide", [(x,273),(x,933)], .09, .7, pipe_iron)
mark("Scribed rail break", [(66,1051),(3372,1051)], .2, 1, brass)
pipework()
parents = {c["id"]: build_control(c) for c in CONTROLS}
stage_labels()

# Each manifest item must resolve to hardware at its orthographic centre. The floating
# tooltip has its own witness in the proof and is hidden for the representative still.
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for c in CONTROLS:
    parent = parents[c["id"]]
    assert bpy.data.objects.get(c["element"]) == parent and parent.children
    found, _, _, _, obj, _ = scene.ray_cast(depsgraph, xyz(*c["pos"], 200), Vector((0, 0, -1)))
    assert found and obj.parent == parent, f'{c["id"]} centre hits {obj.name if found else "nothing"}'
    if c["kind"] == "tooltip":
        for child in parent.children:
            child.hide_render = True
print(f"Verified {len(parents)} named scene elements and centre rays", flush=True)

if args.check_only:
    sys.exit(0)

floor, _ = material("Workshop backdrop", "292b2b", 0, .89)
box("Studio tabletop", WIDTH/2,HEIGHT/2,-135, 14000, 14800, 16, floor, edge=0)

world = bpy.data.worlds.new("Workshop ambient")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.28,.31,.34,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .26
scene.world = world


def area(name, location, target, power, size, height, color):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size, height
    data.energy, data.color = power, color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()


area("Warm workshop key", (-.24,.39,.50), (-.02,0,0), 34, .67,.30, (1,.85,.67))
area("Overhead reflected fill", (.24,-.28,.59), (.03,0,0), 16, .82,.40, (.85,.90,1))
area("Soft rim on iron and walnut", (.44,.33,.29), (.22,0,0), 10, .56,.12, (1,.89,.76))


def camera(name, position, target, width):
    data = bpy.data.cameras.new(name)
    data.type, data.ortho_scale = "ORTHO", width
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    z = (obj.location - Vector(target)).normalized()
    x = Vector((0,1,0)).cross(z).normalized()
    y = z.cross(x)
    obj.rotation_euler = Matrix((x,y,z)).transposed().to_euler()
    return obj


front = camera("Front orthographic", (0,0,1.1), (0,0,0), WIDTH*S*1.06)
angled = camera("Angled orthographic", (.19,-.51,1.18), (0,0,-.004), WIDTH*S*1.09)
scene.render.engine = "CYCLES"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .05
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
def wait_for_gpu():
    if not args.wait_for_gpu:
        return
    announced = False
    while True:
        processes = subprocess.check_output(
            ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"], text=True
        ).split()
        if all(pid == str(os.getpid()) for pid in processes):
            return
        if not announced:
            print("GPU busy with another batch; waiting for it to finish", flush=True)
            announced = True
        time.sleep(2)


wait_for_gpu()
prefs = bpy.context.preferences.addons["cycles"].preferences
if any(kind[0] == "OPTIX" for kind in prefs.get_device_types(bpy.context)):
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if any(device.use for device in prefs.devices):
        scene.cycles.device = "GPU"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -1.45
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.resolution_x, scene.render.resolution_y = 3840, 1512
scene.render.resolution_percentage = args.scale

scene.camera = front
if args.scale == 100:
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "pneumatic-works.blend"))
wait_for_gpu()
for cam, filename in ((front,"hero.png"), (angled,"hero-angled.png")):
    scene.camera = cam
    scene.render.filepath = str(args.out / filename)
    bpy.ops.render.render(write_still=True)
