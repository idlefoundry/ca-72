"""Orthographic lower hardware. Run in Blender, with DRAWER_WORK outside the tree."""

import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

work = Path(os.environ["DRAWER_WORK"])
work.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == "OPTIX"
    if device.use:
        print("OptiX:", device.name, flush=True)
assert any(d.use for d in prefs.devices)
scene.cycles.device = "GPU"
scene.cycles.samples = int(os.getenv("SAMPLES", "32"))
scene.cycles.seed = 72
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.render.use_persistent_data = True
scene.world = bpy.data.worlds.new("Fill")
scene.world.color = (0.32, 0.34, 0.38)
bpy.ops.object.camera_add(location=(0, 0, 4500))
cam = scene.camera = bpy.context.object
cam.data.type = "ORTHO"
cam.data.clip_end = 8000


def softbox(x, y, z, w, h, power, colour):
    bpy.ops.object.light_add(type="AREA", location=(x, y, z))
    ob = bpy.context.object
    ob.rotation_euler = Vector((x, y, z)).to_track_quat("Z", "Y").to_euler()
    ob.data.shape = "RECTANGLE"
    ob.data.size = w
    ob.data.size_y = h
    ob.data.energy = power * 1e6
    ob.data.color = colour


softbox(-1680, 1910, 2390, 2230, 1100, 273, (1.0, 0.93, 0.81))
softbox(1880, 380, 1770, 840, 2550, 54, (0.78, 0.87, 1.0))
softbox(-400, -2550, 800, 3450, 440, 95, (1.0, 0.82, 0.62))


def material(name, colour, metal=0, rough=0.4, grain=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    rgb = [int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    shader.inputs["Base Color"].default_value = [v**2.2 for v in rgb] + [1]
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    if grain:
        noise = tree.nodes.new("ShaderNodeTexNoise")
        coord = tree.nodes.new("ShaderNodeTexCoord")
        tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 0.48
        noise.inputs["Detail"].default_value = 3
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = grain
        bump.inputs["Distance"].default_value = 0.52
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


brass = material("Burnished brass", "d89747", 0.88, 0.29, 0.22)
bright = material("Machined edge", "f5be6c", 0.92, 0.22)
steel = material("Nickel", "c5c6bd", 0.86, 0.28)
dark = material("Gunmetal", "23262a", 0.66, 0.34, 0.16)
well = material("Well", "090807", 0.05, 0.72)
ivory = material("Bone", "e9e0cd", 0.04, 0.36, 0.045)
ebony = material("Ebony", "15171a", 0.12, 0.28, 0.08)
felt = material("Wool", "891c14", 0, 0.88, 0.95)


def finish(ob, mat, bevel):
    ob.name = mat.name
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("Arris", "BEVEL")
        mod.width = bevel
        mod.segments = 5
        mod.harden_normals = True
        ob.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return ob


def box(mat, x, y, z, w, h, d, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -y, z))
    ob = bpy.context.object
    ob.dimensions = (w, h, d)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, mat, bevel)


def disc(mat, x, y, z, r, h, bevel=0, n=96):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=n, radius=r, depth=h, location=(x, -y, z)
    )
    return finish(bpy.context.object, mat, bevel)


def render(name, w, h, density=1.25, alpha=False):
    cam.data.ortho_scale = max(w, h)
    scene.render.resolution_x = round(w * density)
    scene.render.resolution_y = round(h * density)
    scene.render.film_transparent = alpha
    scene.render.filepath = str(work / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def clear():
    for ob in list(scene.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)


def key(points, black):
    # Hinge at the back rail. Y increases towards the player in panel space.
    xy = [(x - 1312, 303 - y) for x, y in points]
    xy = list(dict.fromkeys(xy))[::-1]
    n = len(xy)
    verts = [(x, y, z) for z in (-62, 54 if black else 0) for x, y in xy]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    # Planed shoulders and a sloping nose on the ebony accidentals.
    if black:
        mid = (xy[0][0] + xy[1][0]) / 2
        for i in range(n, 2 * n):
            x, y, z = verts[i]
            verts[i] = (mid + (x - mid) * 0.84, y + 21 if y < 0 else y, z)
    mesh = bpy.data.meshes.new("Key")
    mesh.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("Key", mesh)
    scene.collection.objects.link(ob)
    return finish(ob, ebony if black else ivory, 5.3 if black else 4.6)


def bed(root=41):
    # A raking key light throws the sharp shoulders onto the naturals.
    key_light = next(
        o for o in scene.objects if o.type == "LIGHT" and o.location.y > 1000
    )
    lighting = key_light.matrix_world.copy(), key_light.data.energy
    key_light.location = (-2320, 2240, 2040)
    key_light.rotation_euler = key_light.location.to_track_quat("Z", "Y").to_euler()
    key_light.data.energy = 421e6
    suffix = "" if root == 41 else "-c"
    # keyboard::rect and white_shape, F2 to C6, including the end C.
    pitch = 2624 / 26
    sharps = {1: -0.12, 3: 0.12, 6: -0.15, 8: 0, 10: 0.15}
    notes = {}
    x = 0
    for i in range(44):
        pc = (root + i) % 12
        if pc in sharps:
            mid = x - 1 + pitch * sharps[pc]
            notes[i] = (mid - pitch / 4, mid + pitch / 4, True)
        else:
            notes[i] = (x, x + pitch - 2, False)
            x += pitch
    assert abs(x - 2624) < 0.01
    box(well, 0, 0, -90, 2800, 800, 20)
    box(felt, 0, -303, 61, 2660, 25, 12, 3)
    box(brass, 0, -317, 48, 2680, 8, 48, 2)
    box(bright, 0, 312, -16, 2680, 9, 18, 3)
    for side in (-1, 1):
        box(brass, side * 1321, 0, 0, 12, 650, 52, 4)
    parts = []
    for i, (l, r, black) in notes.items():
        if black:
            points = [(l, 0), (r, 0), (r, 400), (l, 400)]
        else:
            a = notes[i - 1][1] + 3 if i and notes[i - 1][2] else l
            b = notes[i + 1][0] - 3 if i < 43 and notes[i + 1][2] else r
            points = [
                (a, 0),
                (b, 0),
                (b, 405),
                (r, 405),
                (r, 606),
                (l, 606),
                (l, 405),
                (a, 405),
            ]
        parts.append((key(points, black), black))
    # Only the sharp footprints are needed from the depressed sharp pass.
    slots = [[l, r] for l, r, black in notes.values() if black]
    (work / f"slots{suffix}.json").write_text(json.dumps(slots))
    render("bed" + suffix, 2656, 640)
    for black, name in [(False, "naturals"), (True, "sharps")]:
        for ob, sharp in parts:
            a = 0.12 if sharp == black else 0
            ob.rotation_euler.x = a
            ob.location.z = -303 * math.sin(a)
            ob.location.y = 303 * (1 - math.cos(a))
        render(name + suffix, 2656, 640)
    key_light.matrix_world, key_light.data.energy = lighting


def plate(name, paint, trim, metal):
    body = material(name, paint, metal, 0.45, 0.38)
    # Vary the enamel beneath the polished high points in the casting.
    tree = body.node_tree
    colour = tree.nodes["Principled BSDF"].inputs["Base Color"]
    mottle = tree.nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 0.12
    mottle.inputs["Detail"].default_value = 4
    tree.links.new(
        tree.nodes["Texture Coordinate"].outputs["Object"], mottle.inputs["Vector"]
    )
    coat = tree.nodes.new("ShaderNodeValToRGB")
    delta = 0.32 if metal > 0.3 else 0.06
    for stop, factor in zip(coat.color_ramp.elements, [1 - delta, 1 + delta]):
        stop.color = [v * factor for v in colour.default_value[:3]] + [1]
    tree.links.new(mottle.outputs["Fac"], coat.inputs["Fac"])
    tree.links.new(coat.outputs["Color"], colour)
    box(well, 0, 0, -24, 590, 590, 10)
    box(trim, 0, 0, -9, 508, 508, 18, 6)
    box(dark, 0, 0, -5, 498, 498, 13, 4)
    box(body, 0, 0, 0, 494, 494, 11, 4)
    for x in (-231, 231):
        for y in (-231, 231):
            disc(dark, x, y, 5.6, 10, 2, 0.8)
            disc(trim, x, y, 7, 8.6, 4, 1.8)
            slot = box(well, x, y, 9, 12, 2.2, 0.7, 0.2)
            slot.rotation_euler.z = (x + 2 * y) / 350
    render(name, 512, 512)


def jack():
    # Threaded barrel, hexagonal nut, chamfered annular mouth and deep bore.
    disc(well, 0, 0, 0, 29, 4, 1)
    disc(dark, 0, 0, 2, 28, 5, 1)
    disc(brass, 0, 0, 7, 27, 8, 1.6, 6)
    disc(dark, 0, 0, 11, 21, 3, 1)
    disc(bright, 0, 0, 13, 19.6, 4, 1.5)
    # Cut through every solid. A spring contact sits well below the lip.
    bodies = [o for o in scene.objects if o.type == "MESH"]
    cutter = disc(well, 0, 0, 0, 14.6, 60)
    for ob in bodies:
        cut = ob.modifiers.new("Bore", "BOOLEAN")
        cut.object = cutter
        cut.operation = "DIFFERENCE"
    cutter.hide_render = True
    disc(well, 0, 0, -27, 20, 4)
    contact = box(steel, 9, 2, -10, 5, 12, 7, 1)
    contact.rotation_euler.z = 0.3
    for radius, z, section, mat in [
        (17, 16, 2, brass),
        (14.8, 16, 1.2, steel),
        (13, 15.7, 1.1, dark),
    ]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=section,
            major_segments=96,
            location=(0, 0, z),
        )
        finish(bpy.context.object, mat, 0)
    render("socket", 72, 72, 2, True)


def wheel():
    knurl = material("Graphite", "494a48", 0.48, 0.27, 0.08)
    # The knurl is one rigid cylinder rotating inside a stationary casting.
    box(well, 0, 0, -147, 110, 255, 14, 6)
    for side in [-1, 1]:
        box(brass, side * 49, 0, 0, 14, 258, 22, 5)
        box(bright, side * 47, 0, 10, 3.5, 244, 4, 1.6)
        box(dark, side * 40, 0, -4, 8, 238, 25, 3)
        box(brass, 0, side * 122, 0, 103, 15, 22, 5)
        for x in (-46, 46):
            disc(dark, x, side * 121, 11, 4.5, 2, 0.6)
            box(steel, x, side * 121, 12, 6, 1.2, 1).rotation_euler.z = 0.7
    roller = disc(ebony, 0, 0, -128, 153, 68, 4, 192)
    roller.rotation_euler.y = math.pi / 2
    ribs = []
    for i in range(-19, 20):
        rib = box(ivory if i == 0 else knurl, 0, 0, 0, 65, 9 if i == 0 else 7.6, 8, 3.4)
        ribs.append((i, rib))
    for frame in range(33):
        for i, rib in ribs:
            angle = math.radians(6 * i + (frame - 16) * 2.25)
            rib.rotation_euler.x = -angle
            rib.location.y = 155 * math.sin(angle)
            rib.location.z = 155 * math.cos(angle) - 128
        render(f"roller-{frame:02d}", 120, 272, 1.25, True)


def fittings():
    # STEP, TIMED and page keys share the same travel and backlight recess.
    blue = material("Blue enamel", "145e98", 0.34, 0.38, 0.13)
    for name, trim, colour in [
        ("works", brass, "6fe8ce"),
        ("brass", bright, "ffc05c"),
        ("marble", dark, "ff643a"),
        ("ligne", blue, "6acbff"),
    ]:
        cap = material(
            "Porcelain",
            "c2b8a0" if trim in (brass, bright) else "dcd6ce",
            0.1,
            0.42,
            0.09,
        )
        light = material("Lit", colour, 0.06, 0.31)
        shader = light.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = shader.inputs[
            "Base Color"
        ].default_value
        shader.inputs["Emission Strength"].default_value = 0.7
        for on in [False, True]:
            box(well, 0, 0, -7, 126, 54, 12, 5)
            box(trim, 0, 0, -1, 124, 52, 9, 4)
            box(dark, 0, 0, 1, 117, 45, 8, 3.6)
            box(
                light if on else cap, 0, 1 if on else -1, 4 if on else 9, 110, 39, 14, 6
            )
            if on:
                box(well, 0, 16, 12, 56, 3.6, 2.5, 1.1)
                box(light, 0, 16, 13, 50, 1.8, 1.8, 0.7)
            render(f"{name}-{'on' if on else 'off'}", 128, 56, 1.5, True)
            clear()
    # Mounting hardware and fixed shadow under the rotating cap.
    plane = box(well, 0, 0, -3, 220, 220, 4)
    plane.is_shadow_catcher = True
    disc(dark, 0, 0, 1, 55, 5, 1.5)
    disc(steel, 0, 0, 4, 53, 3, 1)
    disc(ebony, 0, 0, 6, 51, 3, 1)
    disc(dark, 0, 0, 18, 47, 28, 2)
    render("mount", 148, 148, 1.5, True)
    clear()
    disc(well, 0, 0, 0, 46, 6, 2)
    disc(steel, 0, 0, 5, 44, 9, 4)
    disc(dark, 0, 0, 8, 38, 8, 3)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32, radius=34, location=(0, 0, 6)
    )
    lens = bpy.context.object
    lens.scale.z = 0.52
    finish(lens, material("Signal lens", "64190a", 0.23, 0.2), 0)
    render("lens", 100, 100, 1.5, True)


only = os.getenv("ONLY", "").split(",")
for label, build in [
    ("fittings", fittings),
    ("bed", bed),
    ("bed-c", lambda: bed(0)),
    ("jack", jack),
    ("plates", None),
    ("wheel", wheel),
]:
    if only != [""] and label not in only:
        continue
    if build:
        build()
    else:
        for args in [
            ("works", "242c29", brass, 0.58),
            ("brass", "182b3b", brass, 0.42),
            ("marble", "dbd3c5", dark, 0.1),
            ("ligne", "eee6d8", material("Blue", "12609b", 0.4), 0.12),
        ]:
            plate(*args)
            clear()
    clear()
