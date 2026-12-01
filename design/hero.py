"""Build the Pneumatic Works concept and render the two review cameras in Cycles."""
import argparse
from math import cos, pi, radians, sin
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artwork import (  # noqa: E402
    CONTROLS, DRAWERS, HEIGHT, LABEL_FONT, SPEC, TITLE_FONT, WIDTH, SURFACES, PRIMARY, Legend,
    cap_label, dial_angle, dial_marks, dot_marks, hardware_size, is_segment, knob_radius,
    legends, page_controls, polar, segment_marks, selector_legends, shown_value, star_points,
)

from editor_scene import build as build_editor_scene

S = SPEC["metres_per_unit"]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--samples", type=int, default=32)
parser.add_argument("--scale", type=int, default=100, help="Resolution percentage")
parser.add_argument("--check-only", action="store_true", help="Build and check the scene without rendering")
parser.add_argument("--wait-for-gpu", action="store_true", help="Wait until other GPU batches exit")
parser.add_argument("--pages", action="store_true", help="Render all concept surface witnesses")
parser.add_argument("--assets", type=Path, help="Folder from pneumatic_reference")
parser.add_argument("--page", action="append", default=[], choices=sorted(SURFACES - PRIMARY),
                    help="Re-render only the named surface (repeatable)")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
if args.pages and args.page:
    parser.error("--pages and --page are mutually exclusive")
args.out.mkdir(parents=True, exist_ok=True)
assets = args.assets or args.out
dot_font = {}
for line in (assets / "dot-font.txt").read_text().splitlines():
    char, *rows = map(int, line.split())
    dot_font[chr(char)] = rows
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ids = {entry["id"]: i for i,entry in enumerate(CONTROLS,1)}
visible_targets = {}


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


iron = grained("Sand-cast iron, rubbed", "1b1d1c", "30322e", .31, .73, (1,1,1), 71, 1090, .00053)
# Casting pits are large enough to survive native 4K sampling. The ambient-occlusion
# term and the locally burnished mask modulate the same iron across every zone.
cast = iron.node_tree
cast_bsdf = cast.nodes.get("Principled BSDF")
cast_tex = next(n for n in cast.nodes if n.bl_idname == "ShaderNodeTexCoord")
cast_base = cast_bsdf.inputs["Base Color"].links[0].from_socket
pores = cast.nodes.new("ShaderNodeTexVoronoi")
pores.inputs["Scale"].default_value = 1450
cast.links.new(cast_tex.outputs["Object"], pores.inputs["Vector"])
pore_ramp = cast.nodes.new("ShaderNodeValToRGB")
pore_ramp.color_ramp.elements[0].position = .19
pore_ramp.color_ramp.elements[0].color = (.11,.095,.08,1)
pore_ramp.color_ramp.elements[1].position = .49
pore_ramp.color_ramp.elements[1].color = (1,1,1,1)
cast.links.new(pores.outputs["Distance"], pore_ramp.inputs["Fac"])
pit_mix = cast.nodes.new("ShaderNodeMixRGB")
pit_mix.blend_type = "MULTIPLY"
pit_mix.inputs[0].default_value = .81
cast.links.new(cast_base, pit_mix.inputs[1])
cast.links.new(pore_ramp.outputs["Color"], pit_mix.inputs[2])
ao = cast.nodes.new("ShaderNodeAmbientOcclusion")
ao.samples = 8
ao.inputs["Distance"].default_value = .009
cast.links.new(pit_mix.outputs[0], ao.inputs["Color"])
cast.links.new(ao.outputs["Color"], cast_bsdf.inputs["Base Color"])
rough = cast.nodes.new("ShaderNodeMapRange")
rough.inputs["To Min"].default_value = .48
rough.inputs["To Max"].default_value = .88
cast.links.new(pores.outputs["Distance"], rough.inputs[0])
cast.links.new(rough.outputs[0], cast_bsdf.inputs["Roughness"])
pipe_iron = grained("Pipe iron and mill scale", "35322c", "6b6253", .78, .44, (1,1,1), 115, 2800, .00010)
walnut = grained("Oiled American black walnut", "1e100a", "56301d", 0, .48, (.27, 17, 14), 38, 170, .00015)
brass = grained("Tarnished yellow brass", "624320", "ac8044", .84, .42, (1,1,1), 190, 3400, .00006)
brass_rim = grained("Handled brass edges", "806033", "c9a261", .83, .32, (1,1,1), 167, 3600, .00003)
black = grained("Blackened lever and wheel metal", "151311", "2b251d", .38, .49, (1,1,1), 175, 3000, .00009)
braid = grained("Oiled cloth braid", "364335", "7f8e78", .02, .81, (1.5, 1.5, 1), 96, 4800, .00021)
ivory, _ = material("Ivory-filled iron legends", "ded1ae", .08, .65)
soot, _ = material("Darkened engraved cuts", "18150f", .12, .74)
paper, _ = material("Yellowed gauge paper", "ddc390", 0, .79)
key_white, _ = material("Honed key ivory", "e1cda5", 0, .47)
ebony, ebony_shader = material("Ebony key caps", "090806", 0, .59)
ebony_shader.inputs["Specular IOR Level"].default_value = .14
key_felt, _ = material("Black keybed felt", "18120f", 0, .88)
legend_glass, _ = material("Smoked glass for drawer readouts", "201a13", .06, .64)
screen_ink, light_shader = material("Amber display filament", "ff872e", 0, .57)
light_shader.inputs["Emission Color"].default_value = (*rgb("ff852b"), 1)
light_shader.inputs["Emission Strength"].default_value = 1.7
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


def lettering(legend, z, mat, parent=None, width=None):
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
    if width:
        actual = max(p[0] for p in bounds) - min(p[0] for p in bounds)
        if actual > width * S:
            ratio = width * S / actual
            obj.scale = (ratio, ratio, ratio)
            bounds = [tuple(n*ratio for n in p) for p in bounds]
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
    r = c.get("radius",knob_radius(kind))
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
    lever = box("Blackened pivoted lever",x,y,22,w-23,h-20,18,black,2.1,parent)
    tilt = radians(22) * (1 if on else -1)
    if vertical:
        lever.rotation_euler.x = -tilt
    else:
        lever.rotation_euler.y = -tilt
    witness = lettering(Legend(x,y,"I" if on else "O",23 if vertical else 25),
                        22,ivory,parent)
    position = (.24*w,0,9.15) if not vertical else (0,-.25*h,9.15)
    if not on:
        position = (-position[0],-position[1],position[2])
    local = witness.location - lever.location + Vector(position)*S
    witness.location = lever.location + lever.rotation_euler.to_matrix() @ local
    witness.rotation_euler = lever.rotation_euler


def wheel(c, parent):
    x,y = c["pos"]
    w,h = hardware_size(c)
    box("Cast wheel surround",x,y,5,w-12,h-32,10,brass,10,parent)
    box("Wheel recess",x,y,10.3,w-48,h-63,2,soot,8,parent)
    # The crown follows its cylindrical section. Only the working arc rises through the slot.
    radius = h*.52
    centre = -radius*.68
    metal_round("Wheel",x,y,centre,radius,w*.69,black,axis=(1,0,0),parent=parent)
    for i in range(-6,7):
        angle = radians(i*7)
        py = y+radius*sin(angle)
        z = centre+radius*cos(angle)
        mark("Machined grip rib",[(x-w*.305,py),(x+w*.305,py)],z,3.7,black,parent)
    z = radius+centre+4
    if c["id"] == "pitch_wheel":
        mark("Pitch centre witness",[(x-w*.18,y),(x+w*.18,y)],z,2.2,ivory,parent)
    else:
        metal_round("Modulation wheel witness",x,y-25,z,6,3,brass_rim,parent=parent)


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


def quality_witness(x,y,mode,parent):
    if mode == "hidden":
        return
    metal_round("Quality aperture rim",x,y,8,58,16,brass,parent=parent)
    metal_round("Shallow iron well",x,y,16,52,2,black,parent=parent)
    image = bpy.data.images.load(str(assets / f"quality-source-{mode}.png"), check_existing=True)
    mat, bsdf = material(f"{mode.upper()} stock insert", "aa947a", 0, .68)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    link(tex.outputs["Color"], bsdf.inputs["Base Color"])
    link(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = .65
    # Circular UV mesh leaves the flange and its contact shadow in the actual model.
    r = 50
    mesh = bpy.data.meshes.new("Circular quality insert")
    ring = [(cos(i*pi/32), sin(i*pi/32)) for i in range(64)]
    mesh.from_pydata([(u*r*S,v*r*S,0) for u,v in ring], [], [tuple(range(64))])
    uv = mesh.uv_layers.new()
    for loop in mesh.loops:
        u,v = ring[loop.vertex_index]
        uv.data[loop.index].uv = (.5 + u*.48,.5 + v*.48)
    obj = bpy.data.objects.new("Original stock opening",mesh)
    scene.collection.objects.link(obj)
    obj.location = xyz(x,y,18)
    finish(obj,"Original stock opening",mat,parent)


def pixel_filaments(positions,pitch,parent):
    vertices,faces = [],[]
    ring = [(cos(i*pi/4)*pitch*.37,sin(i*pi/4)*pitch*.37) for i in range(8)]
    for x,y in positions:
        start = len(vertices)
        vertices.extend(xyz(x+dx,y+dy,7.6) for dx,dy in ring)
        faces.append(tuple(reversed(range(start,start+8))))
    if not vertices:
        return
    mesh = bpy.data.meshes.new("Stock dot matrix")
    mesh.from_pydata(vertices,[],faces)
    obj = bpy.data.objects.new("Amber pixel filaments",mesh)
    scene.collection.objects.link(obj)
    finish(obj,"Amber pixel filaments",screen_ink,parent)


def drawer_affordance(c,parent,w,h):
    x,y = c["pos"]
    kind = c["kind"]
    text = cap_label(c)
    if kind == "ring":
        points = [polar(x,y,w/2-8,360*i/64) for i in range(65)]
        mark("Engraved assignment ring",points,3,4.6,screen_ink,parent)
    elif kind == "cable":
        trace("Connected braided modulation lead",[(638,442,21),(750,505,19),
              (970,571,13),(x,y,13),(1295,553,14),(1510,498,16),(1526,442,15)],
              6.3,braid,parent,smooth=True)
    elif kind == "scroll":
        box("Recessed scroll channel",x,y,2,w,h,4,soot,3,parent)
        box("Brass scroll thumb",x,y,6,w-7,h*.26,8,brass_rim,4,parent)
    elif kind in {"radio_on","radio_off"}:
        box("Recessed radio row",x,y,3,w,h,6,soot if kind=="radio_on" else iron,4,parent)
        metal_round("Engraved radio ring",x-w/2+38,y,6.8,12,1.5,brass,parent=parent)
        metal_round("Selected radio witness",x-w/2+38,y,8,7,2,
                    screen_ink if kind=="radio_on" else soot,parent=parent)
        lettering(Legend(x+20,y,text,35),7,ivory,parent,width=w-103)
    elif kind in {"search","field"}:
        box("Etched input lip",x,y,1.6,w,h,3.2,brass,4,parent)
        box("Recessed editable glass",x,y,3.1,w-5,h-5,2.6,soot,3,parent)
        lettering(Legend(x,y,text,35),5,ivory,parent,width=w-44)
    elif kind in {"star","chip"}:
        box("Favorite socket" if kind=="star" else "Brass tag",x,y,3,w,h,6,
            soot if kind=="star" else brass,8,parent)
        if kind=="star":
            mark("Favorite star",star_points(x,y,16),7,2.5,screen_ink,parent)
        else:
            lettering(Legend(x,y,text,33),6.5,soot,parent,width=w-20)
    elif kind in {"selected_button","button"}:
        box("Raised action key",x,y,5,w,h,10,brass,5,parent)
        box("Action key cap",x,y,10,w-7,h-7,4,
            brass_rim if kind=="selected_button" else black,3,parent)
        lettering(Legend(x,y,text,36),12.7,soot if kind=="selected_button" else ivory,
                  parent,width=w-26)
    else:
        # Flat rows, section captions, and status lamps keep separate silhouettes.
        dark = kind in {"selected_row","status","notice_line"}
        nested = c["id"] in {"preset_list.preset_name","preset_list.preset_tags"}
        z = 5.1 if nested else (2.5 if dark else 1.8)
        depth = .46 if nested else (5 if dark else 3.6)
        box("Recessed list row" if dark else "Inset text strip",x,y,z,
            w,h,depth,legend_glass if dark or nested else iron,4,parent)
        if kind in {"status","notice_line"}:
            metal_round("Status jewel",x-w/2+35,y,6,8,4,
                        screen_ink if kind=="notice_line" else brass,parent=parent)
        if kind=="menu":
            mark("Engraved row separator",[(x-w/2+12,y+h/2-4),(x+w/2-12,y+h/2-4)],
                 4.2,.9,brass,parent)
        if text:
            lettering(Legend(x,y,text,34 if kind!="section" else 39),5.6,ivory,
                      parent,width=w-(83 if kind in {"status","notice_line"} else 35))


def display(c,parent,w,h):
    x,y = c["pos"]
    id_,kind = c["id"],c["kind"]
    if kind == "tooltip":
        box("Aged ivory service tag",x,y,17,w,h,14,paper,8,parent)
        for side in (-1,1):
            screw(x+side*(w/2-25),y,25,8,parent=parent)
        lettering(Legend(x,y,cap_label(c),31),24.2,soot,parent,width=w-100)
        return
    raised = kind in {"button","tab","row","action"}
    box("Beveled inset rim",x,y,3,w,h,6,brass,4,parent)
    box("Inset amber glass or cap",x,y,8 if raised else 5.6,w-6,h-6,8 if raised else 3,
               black,3,parent)
    if kind == "display" and is_segment(c):
        unit = min(10,h*.13,w*.11)
        values = {"global.voices":"6","global.auto":"On","global.drive":"32",
                  "global.detune":"08","global.entropy":"12","global.level":"84","global.width":"85",
                  "global.inner":"24","arp_rate.readout":"1/16","arp_gate.readout":"50",
                  "arp_swing.readout":"12","arp_octaves.readout":"2",
                  "pressure_filter.readout":"32","pressure_mod.readout":"15",
                  "timbre_filter.readout":"-18","timbre_mod.readout":"42",
                  "velocity_floor.readout":"08","velocity_curve.readout":"60"}
        value = values[id_]
        if value in {"On","1/16"}:
            pitch = min(h/10,9)
            pixel_filaments(dot_marks(dot_font,value,x,y,pitch),pitch,parent)
        else:
            for points in segment_marks(value,x,y,unit):
                mark("Seven-segment filament",points,8,unit*.21,screen_ink,parent)
        return
    elif id_ == "global.voice_field":
        for i in range(6):
            dx = (.12*i-.30)*w
            dy = (i%2-.5)*h*.21
            metal_round("Amber voice-position drop",x+dx,y+dy,7.7,5+(i%3)*2,1,
                        screen_ink,sides=16,parent=parent)
    elif kind == "display" and c["surface"] in {"rail","standalone","macro","lfo","keys","fx","exp"}:
        title = cap_label(c).replace("–","-") if "scope" not in id_ else " "
        pitch = min(9.0 if c["surface"] in {"keys","fx","macro"} else 5.0,h/9,(w-14)/max(6*len(title),1))
        pixel_filaments(dot_marks(dot_font,title,x,y,pitch),pitch,parent)
        if "scope" in id_ or id_ in {"exp.response","global.voice_field"}:
            pts = [(x+w*(i/28-.5)*.87,y+sin(i*pi/7)*h*.30) for i in range(29)]
            mark("Oscillographic trace",pts,8,1.4,screen_ink,parent)
    else:
        text = cap_label(c)
        size = 31 if c["surface"]=="rail" else min(42,h*.63)
        lettering(Legend(x,y,text,size),12.3 if raised else 8,ivory,parent,width=w-25)


def keycap(c,parent):
    x,y = c["pos"]
    w,h = hardware_size(c)
    l,t,r,b = c["hit"]
    black_key = c["kind"]=="black_key"
    pressed = c["id"] in {"key.16","key.17"}
    angle = radians(2.8 if black_key else 1.9) if pressed else 0
    hinge = xyz(x,t,5)
    rotation = Matrix.Rotation(angle,3,"X")
    parent["witness"] = "pressed" if pressed else "rest"
    if black_key:
        obj=box("Chamfered ebony key",x,(t+b)/2,53,w-5,h-7,42,ebony,9,parent)
        obj.location = hinge + rotation @ (obj.location-hinge)
        obj.rotation_euler.x = angle
        return
    shell = c["polygon"]
    cx,cy = (l+r)/2,(t+b)/2
    shell = [(px*.952+cx*.048,py*.993+cy*.007) for px,py in shell]
    # The top overhangs a thicker ivory front tongue above the felt bed.
    vertices = []
    for z in (4,30,37):
        for px,py in shell:
            front = py>b-18
            offset = 3 if front and z in (30,37) else 0
            v = xyz(px,py+offset,z)
            vertices.append(hinge + rotation @ (v-hinge))
    n=len(shell)
    faces=[tuple(range(n)),tuple(reversed(range(2*n,3*n)))]
    for ring in (0,n):
        faces += [(ring+i,ring+i+n,ring+(i+1)%n+n,ring+(i+1)%n) for i in range(n)]
    mesh=bpy.data.meshes.new("Notched ivory key with front overhang")
    mesh.from_pydata(vertices,[],faces)
    obj=bpy.data.objects.new("Hinged ivory key",mesh)
    scene.collection.objects.link(obj)
    bevel(obj,2.4,3)
    finish(obj,"Hinged ivory key",key_white,parent)


def cut_grip(x,y,parent,plate):
    for i in (-16,0,16):
        cutter = box("Grip groove cutter",x+i,y,0.4,7,41,5,iron,2)
        cutter.rotation_euler.z = -.58
        cutter.hide_render = True
        cut = plate.modifiers.new("Cast-in grip groove","BOOLEAN")
        cut.object = cutter
        cut.operation = "DIFFERENCE"
        cut.solver = "EXACT"
        floor_ = box("Dark iron in grip groove",x+i,y,-2.3,6.5,37,.65,iron,.3,parent)
        floor_.rotation_euler.z = -.58


def build_control(c,plate):
    x, y = c["pos"]
    w, h = hardware_size(c)
    kind = c["kind"]
    parent = bpy.data.objects.new(c["element"], None)
    assert parent.name == c["element"]
    scene.collection.objects.link(parent)
    parent["states"] = " | ".join(c["states"])
    parent["source"] = ", ".join(c["param"]) or c["id"]
    if c["surface"] in DRAWERS and kind not in {"knob","jack","tooltip"}:
        drawer_affordance(c,parent,w,h)
    elif kind in {"knob", "large_knob", "selector"}:
        rotary(c, parent)
    elif kind in {"switch", "vertical_switch"}:
        rocker(c, parent)
    elif kind == "toggle":
        if c["id"]=="quality":
            lathe("Three-position brass selector",x,y,[(49,0,0),(56,5,0),(56,14,0),
                  (53,22,0),(41,25,0)],brass_rim,parent)
            box("HI index lever",x,y,41,34,78,35,black,6,parent)
            mark("HI witness",[(x,y),(x,y-31)],60,2.8,ivory,parent)
            for tick,(angle,label) in zip(dial_marks(c),((-60,"LO"),(0,"HI"),(60,"ULTRA"))):
                mark("Even detent tick",tick,1,2.1,ivory,parent)
                px,py=polar(x,y,106,angle)
                lettering(Legend(px,py,label,23),1,ivory,parent)
        else:
            radius=min(w,h)*.32
            metal_round("Toggle socket",x,y,5,radius,10,brass,parent=parent)
            metal_round("Blackened throw lever",x,y,24,9,35,black,axis=(.24,.48,1),parent=parent)
            metal_round("Turned handle tip",x+4,y-8,41,10,9,brass,parent=parent)
    elif kind == "wheel":
        wheel(c, parent)
    elif kind == "quality":
        quality_witness(x,y,"hi",parent)
    elif kind in {"white_key","black_key"}:
        keycap(c,parent)
    elif kind == "gauge":
        gauge(x, y, parent)
    elif kind == "jack":
        r = min(w, h) / 2
        metal_round("Socket nut", x, y, 5, r*.88, 10, brass, sides=6, parent=parent)
        metal_round("Socket lip", x, y, 11, r*.65, 6, black, parent=parent)
        metal_round("Socket opening", x, y, 14, r*.47, .8, soot, parent=parent)
    elif kind == "lamp" and c["id"].startswith("velocity_lamp."):
        box("Amber velocity scale cell",x,y,4,w,h,8,brass,4,parent)
        box("Velocity meter glass",x,y,8,w-8,h-8,3,
            screen_ink if int(c["id"].split(".")[-1])<=6 else black,3,parent)
    elif kind == "lamp":
        r = min(25,min(w,h)*.43)
        metal_round("Pilot screw ring", x, y, 5, r, 10, brass, parent=parent)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1,
                                             location=xyz(x,y,15))
        obj = bpy.context.object
        obj.scale = (r*.74*S,r*.74*S,r*.48*S)
        obj.location.z = (9 if r>12 else 6)*S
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
        cut_grip(x,y,parent,plate)
    elif kind == "plate":
        box("Reversible brass plaque", x, y, 4, w, h, 8, brass, 5, parent)
        for side in (-1, 1):
            screw(x+side*(w/2-19),y,9,6, parent=parent)
        lettering(Legend(x,y,"CA-72",54,True),8.2,soot,parent)
    elif kind in {"display","tooltip","button","tab","field","row","action"}:
        display(c,parent,w,h)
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
    for points in SPEC["mixer_branches"]:
        x,y = points[0]
        _,end_y = points[-1]
        mark("Mixer inlet branch",points,9,5.5,pipe_iron)
        metal_round("Branch ferrule",x,y,9,8,12,brass,axis=(1,0,0))
        metal_round("Branch tee",1690,end_y,10,10,16,pipe_iron)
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
        trace("Cloth modulation lead",[(x,y,22 if y==223 else 7) for x,y in points],
              4.1,braid,smooth=True)
    for x,y,role in SPEC["terminals"]:
        mount_z = 25 if y == 223 else 5
        metal_round(f"{role} fixed socket",x,y,mount_z,12,10,brass,sides=12)
        metal_round(f"{role} strain relief",x,y,mount_z+6,7.8,8,black)


def stage_labels(page, controls):
    for legend in legends(page,controls):
        if page == "main" and legend.title and legend.y == SPEC["stage_y"]:
            width = max(140,28*len(legend.value))
            box("Engraved station plaque",legend.x,legend.y,2.4,width,42,4.8,brass,4)
            for side in (-1,1):
                screw(legend.x+side*(width/2-11),legend.y,6,4.3)
            lettering(legend,5.1,soot,width=width-34)
        else:
            lettering(legend,2 if page=="modulation_overlay" else 1,ivory)


def local_rub(plate, controls):
    """Scatter finish wear at handled bosses using the panel's existing local UV space."""
    import numpy as np
    w,h = 1536,540
    xx, yy = np.meshgrid(np.linspace(31,WIDTH-31,w), np.linspace(HEIGHT-34,34,h))
    mask = np.zeros((h,w),dtype=np.float32)
    for c in controls:
        if c["kind"] not in {"knob","large_knob","selector"}:
            continue
        x,y = c["pos"]
        r = knob_radius(c["kind"]) + 5
        dist = np.hypot(xx-x,yy-y)
        asym = np.clip(.55+(xx-x)/(2*r),.12,1)
        mask = np.maximum(mask,np.exp(-((dist-r)/10)**2)*asym)
    pixels = np.ones((h,w,4),dtype=np.float32)
    pixels[:,:,:3] = mask[:,:,None]
    image = bpy.data.images.new("Fixed wear around control spindles",width=w,height=h,float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    mat = iron.copy()
    mat.name = "Cast iron with local burnish"
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    coords = next(n for n in tree.nodes if n.bl_idname=="ShaderNodeTexCoord")
    tree.links.new(coords.outputs["Generated"],tex.inputs[0])
    for key,target,factor in [("Base Color",(*rgb("47443b"),1),.40),("Roughness",.47,.58)]:
        previous = bsdf.inputs[key].links[0].from_socket
        strength = tree.nodes.new("ShaderNodeMath")
        strength.operation = "MULTIPLY"
        strength.inputs[1].default_value = factor
        tree.links.new(tex.outputs["Color"],strength.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        tree.links.new(strength.outputs[0],mix.inputs[0])
        tree.links.new(previous,mix.inputs[1])
        mix.inputs[2].default_value = target if isinstance(target,tuple) else (target,target,target,1)
        tree.links.new(mix.outputs[0],bsdf.inputs[key])
    plate.data.materials[0] = mat


def board(page):
    visible_targets.clear()
    controls = list(page_controls(page))
    box("Oiled walnut case",WIDTH/2,HEIGHT/2,-66,WIDTH,HEIGHT,120,walnut,25)
    plate = box("Single cast-iron face",WIDTH/2,HEIGHT/2,-5.2,WIDTH-62,HEIGHT-68,10.4,iron,3)
    for x in (54,WIDTH-54):
        for y in (62,1140):
            screw(x,y,1.8,8,-33 if x==54 else 24)
    if page == "main":
        for _,_,x in SPEC["stages"][:-1]:
            mark("Scribed vertical rule",[(x,273),(x,933)],.09,.7,pipe_iron)
        mark("Scribed rail edge",[(60,1070),(3378,1070)],.2,1,brass)
        pipework()
        mark("Filter contour divider",[(1773,643),(2280,643)],.7,.95,brass)
        local_rub(plate, controls)
    elif page=="keys":
        box("Recessed keybed felt",1719,680,1.2,3158,673,2.4,key_felt,12)
    else:
        build_editor_scene(page,box,lettering,mark,build_control,
                           (iron,soot,brass,ivory),plate)
    parents = {c["id"]:build_control(c,plate) for c in controls}
    for id_,parent in parents.items():
        index = ids[id_]
        visible_targets[index] = id_
        for child in parent.children:
            child.pass_index = index
    stage_labels(page,controls)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bare_hit = scene.ray_cast(deps,xyz(84,201,200),Vector((0,0,-1)))
    assert bare_hit[0] and bare_hit[4] == plate, f"{page}: face must sit proud of walnut"
    for c in controls:
        parent = parents[c["id"]]
        assert parent.children and bpy.data.objects.get(c["element"]) == parent, c["element"]
        x,y = c["pos"]
        if c["kind"]=="ring":
            x += hardware_size(c)[0]/2-8
        if c["id"]=="modulation_overlay.source":
            x -= 16
        found,_,_,_,obj,_ = scene.ray_cast(deps,xyz(x,y,200),Vector((0,0,-1)))
        # Cutter geometry is transparent to the render, but participates in ray casts.
        if c["kind"] == "grip":
            continue
        assert found and obj.parent == parent, f'{c["id"]} centre hits {obj.name if found else "nothing"}'
    print(f"{page}: verified {len(parents)} named scene elements",flush=True)
    return set(parents)


def quality_board():
    box("Oiled walnut case",WIDTH/2,HEIGHT/2,-66,WIDTH,HEIGHT,120,walnut,25)
    box("Quality witness array",WIDTH/2,HEIGHT/2,-5.2,WIDTH-62,HEIGHT-68,10.4,iron,3)
    lettering(Legend(WIDTH/2,246,"QUALITY",76,True),1,ivory)
    for x,mode in zip((880,1719,2558),("lo","hi","ultra")):
        fixture = bpy.data.objects.new(f"quality.{mode}",None)
        scene.collection.objects.link(fixture)
        quality_witness(x,630,mode,fixture)
        for obj in fixture.children:
            obj.location = xyz(x,630)+(obj.location-xyz(x,630))*3
            obj.scale *= 3
        lettering(Legend(x,868,mode.upper(),52,True),1,ivory)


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


area("Warm workshop key",(-.16,.35,.62),(0,.01,0),35,.94,.54,(1,.89,.73))
area("Warm reflected fill",(-.11,-.33,.61),(0,-.03,0),29,.94,.52,(1,.90,.77))
area("Pipe and walnut rim",(.42,.25,.36),(.15,0,0),7,.57,.15,(1,.90,.77))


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
keyboard_camera = camera("Keyboard bevel and travel",(.14,-.64,1.18),(0,0,0),WIDTH*S*1.07)
key_close_target = xyz(1260,847,20)
key_close = camera("Pressed G sharp and A detail",key_close_target+Vector((.07,-.60,.29)),
                   key_close_target,950*S)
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
            ["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader"],
            text=True,
        ).splitlines()
        cycles_busy = any(
            pid.strip() != str(os.getpid()) and "blender" in Path(name.strip().split()[0]).name
            for pid, name in (row.split(",",1) for row in processes if "," in row)
        )
        usage = subprocess.check_output(
            ["nvidia-smi","--query-gpu=utilization.gpu","--format=csv,noheader,nounits"],text=True
        ).strip()
        if not cycles_busy and all(int(n) < 35 for n in usage.split()):
            return
        if not announced:
            print("GPU busy with another batch; waiting for it to finish", flush=True)
            announced = True
        time.sleep(2)


prefs = bpy.context.preferences.addons["cycles"].preferences
if not args.check_only and args.wait_for_gpu:
    wait_for_gpu()
if not args.check_only and any(kind[0] == "OPTIX" for kind in prefs.get_device_types(bpy.context)):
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

lights_and_cameras = set(scene.objects)
all_pages = sorted(SURFACES - PRIMARY) if args.pages else args.page
seen = set()


def clear_board():
    for obj in list(scene.objects):
        if obj not in lights_and_cameras:
            bpy.data.objects.remove(obj,do_unlink=True)


def configure_visibility_pass():
    """Use Cycles' actual object-index pixels to prove each staged target is visible."""
    scene.view_layers[0].use_pass_object_index = True
    tree = bpy.data.node_groups.new("Stage 1 visibility evidence","CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    source = tree.nodes.new("CompositorNodeRLayers")
    composite = tree.nodes.new("NodeGroupOutput")
    tree.links.new(source.outputs["Image"],composite.inputs["Image"])
    sink = tree.nodes.new("CompositorNodeOutputFile")
    sink.file_output_items.clear()
    sink.format.media_type = "IMAGE"
    sink.file_output_items.new("RGBA","Object Index")
    sink.format.file_format = "OPEN_EXR"
    sink.format.color_depth = "32"
    sink.save_as_render = False
    tree.links.new(source.outputs["Object Index"],sink.inputs[0])
    return sink


sink = None if args.check_only else configure_visibility_pass()


def render(camera,filename):
    import numpy as np
    scene.camera = camera
    scene.render.filepath = str(args.out / filename)
    # The saved .blend has a muted verification node. A user opening it can render the hero
    # without making an auxiliary pass file.
    with tempfile.TemporaryDirectory(prefix=".visibility-",dir=args.out) as scratch:
        sink.directory = scratch
        sink.file_name = "ids"
        sink.mute = not visible_targets
        bpy.ops.render.render(write_still=True)
        if visible_targets:
            path, = Path(scratch).glob("*.exr")
            img = bpy.data.images.load(str(path))
            img.colorspace_settings.name = "Non-Color"
            rgba = np.empty(len(img.pixels),dtype=np.float32)
            img.pixels.foreach_get(rgba)
            bpy.data.images.remove(img)
            pixels = np.rint(rgba[::4]).astype(np.int32)
            counts = np.bincount(pixels.clip(min=0))
            missing = [id_ for i,id_ in visible_targets.items() if i>=len(counts) or counts[i]<4]
            assert not missing, (filename,missing)
            print(f"{filename}: {len(visible_targets)} targets confirmed in Cycles' object-index pixels",flush=True)
            with (args.out/"visibility.tsv").open("a") as log:
                for i,id_ in visible_targets.items():
                    print(filename,id_,int(counts[i]),sep="\t",file=log)
        sink.mute = True


if not args.check_only:
    wait_for_gpu()
    witness_file = args.out/"visibility.tsv"
    previous = []
    if args.page and witness_file.exists():
        replaced = {f"{page.replace('_','-')}.png" for page in args.page}
        if "keys" in args.page:
            replaced.update(("keys-ortho.png","keys-travel.png"))
        previous = [row for row in witness_file.read_text().splitlines()[1:]
                    if row.split("\t",1)[0] not in replaced]
    witness_file.write_text("\n".join(["image\ttarget\tpixels",*previous])+"\n")
    sink.mute = True
if not args.page:
    seen.update(board("main"))
    if not args.check_only:
        scene.camera = front
        if args.scale == 100:
            bpy.ops.file.pack_all()
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "pneumatic-works.blend"))
        render(front,"hero.png")
        render(angled,"hero-angled.png")
        clear_board()
        visible_targets.clear()
        quality_board()
        render(front,"quality.png")
for page in all_pages:
    clear_board()
    seen.update(board(page))
    if not args.check_only:
        scene.cycles.samples = max(8, args.samples // 2)
        render(keyboard_camera if page=="keys" else front,f"{page.replace('_','-')}.png")
        if page=="keys":
            render(front,"keys-ortho.png")
            close_ids = {"key.14","key.15","key.16","key.17","key.18","key.19"}
            keep = {index:id_ for index,id_ in visible_targets.items() if id_ in close_ids}
            visible_targets.clear()
            visible_targets.update(keep)
            render(key_close,"keys-travel.png")
if args.pages:
    assert seen == {c["id"] for c in CONTROLS}, set(c["id"] for c in CONTROLS)-seen
    print(f"All {len(seen)} manifest entries witnessed across {len(all_pages)+1} plates",flush=True)
