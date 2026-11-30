"""Render one orthographic Flight Director ’65 material study with CA-72's studio rig."""
import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

from draw import (
    DESIGN, HEIGHT, PANEL_FOOT, WIDTH, drawing_top, inputs, line, print_layers, save, svg,
    text, white_key_shapes,
)

sys.path.insert(0, str(DESIGN.parent / "tools/panel-3d"))
import studio_rig

SCALE = .00027
FACE_Z = .001


def material(name, colour, roughness, metal=0., grain=0., emission=0.):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = studio_rig.hex_to_lin(colour)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Specular IOR Level"].default_value = .26
    if grain:
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = 260.
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .24
        bump.inputs["Distance"].default_value = grain
        links.new(texture.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    if emission:
        shader.inputs["Emission Color"].default_value = studio_rig.hex_to_lin(colour)
        shader.inputs["Emission Strength"].default_value = emission
    return material


def face_material(base, head, mask, glyphs, top, mast_bottom):
    nodes = base.node_tree.nodes
    links = base.node_tree.links
    shader = nodes.get("Principled BSDF")
    uv = nodes.new("ShaderNodeTexCoord")
    components = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs["UV"], components.inputs["Vector"])
    mast = nodes.new("ShaderNodeMath")
    mast.operation = "GREATER_THAN"
    mast.inputs[1].default_value = 1 - (mast_bottom - top) / (HEIGHT - top)
    links.new(components.outputs["Y"], mast.inputs[0])
    fields = nodes.new("ShaderNodeMixRGB")
    links.new(mast.outputs["Value"], fields.inputs[0])
    fields.inputs[1].default_value = shader.inputs["Base Color"].default_value[:]
    fields.inputs[2].default_value = studio_rig.hex_to_lin(head)
    distortion = nodes.new("ShaderNodeTexNoise")
    distortion.inputs["Scale"].default_value = 2300
    links.new(uv.outputs["Object"], distortion.inputs["Vector"])
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = .0007
    links.new(distortion.outputs["Color"], scale.inputs[0])
    coords = nodes.new("ShaderNodeVectorMath")
    coords.operation = "ADD"
    links.new(uv.outputs["Object"], coords.inputs[0])
    links.new(scale.outputs["Vector"], coords.inputs[1])

    crackle = nodes.new("ShaderNodeTexVoronoi")
    crackle.feature = "DISTANCE_TO_EDGE"
    crackle.inputs["Scale"].default_value = 410
    links.new(coords.outputs["Vector"], crackle.inputs["Vector"])
    fissure = nodes.new("ShaderNodeMapRange")
    fissure.interpolation_type = "SMOOTHERSTEP"
    fissure.inputs["From Max"].default_value = .07
    links.new(crackle.outputs["Distance"], fissure.inputs["Value"])
    tone = nodes.new("ShaderNodeMixRGB")
    tone.blend_type = "MULTIPLY"
    tone.inputs[1].default_value = (.56, .61, .65, 1)
    tone.inputs[2].default_value = (1, 1, 1, 1)
    links.new(fissure.outputs["Result"], tone.inputs[0])
    pigment = nodes.new("ShaderNodeMixRGB")
    pigment.blend_type = "MULTIPLY"
    pigment.inputs[0].default_value = 1
    links.new(tone.outputs["Color"], pigment.inputs[1])
    links.new(fields.outputs["Color"], pigment.inputs[2])

    def image(path):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path))
        links.new(uv.outputs["UV"], node.inputs["Vector"])
        return node

    paint = image(mask)
    printing = nodes.new("ShaderNodeMixRGB")
    links.new(paint.outputs["Alpha"], printing.inputs[0])
    links.new(pigment.outputs["Color"], printing.inputs[1])
    links.new(paint.outputs["Color"], printing.inputs[2])
    links.new(printing.outputs["Color"], shader.inputs["Base Color"])

    paint_bump = nodes.new("ShaderNodeBump")
    paint_bump.inputs["Strength"].default_value = .37
    paint_bump.inputs["Distance"].default_value = .00017
    links.new(fissure.outputs["Result"], paint_bump.inputs["Height"])
    engraving = nodes.new("ShaderNodeBump")
    engraving.invert = True
    engraving.inputs["Distance"].default_value = .00036
    engraving.inputs["Strength"].default_value = .55
    links.new(image(glyphs).outputs["Alpha"], engraving.inputs["Height"])
    links.new(paint_bump.outputs["Normal"], engraving.inputs["Normal"])
    links.new(engraving.outputs["Normal"], shader.inputs["Normal"])


class Panel:
    def __init__(self, top, mats, key_shapes):
        self.middle = (HEIGHT + top) * .5
        self.mats = mats
        self.key_shapes = key_shapes

    def xy(self, x, y):
        return ((x - WIDTH / 2) * SCALE, (self.middle - y) * SCALE)

    def finish(self, obj, name, mat):
        obj.name = name
        obj.data.materials.append(self.mats[mat])
        return obj

    def bevel(self, obj, width):
        rounding = obj.modifiers.new("Machined edges", "BEVEL")
        rounding.width = width
        rounding.segments = 4
        normals = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True

    def cabinet(self, top):
        # The control deck is XY. The base plane rises towards the operator.
        # The change in depth (88 mm over 527 mm) gives the desk its 9.5° rake.
        outline = [(0, top), (0, HEIGHT), (WIDTH, HEIGHT), (WIDTH, top)]
        upper = [(*self.xy(x, y), FACE_Z - .0003) for x, y in outline]
        lower = [(*self.xy(x, y), -.108 if y == top else -.020) for x, y in outline]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
        faces.extend((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))
        name = "Sloped folded steel cabinet"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(lower + upper, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        self.finish(obj, name, "cabinet")
        self.bevel(obj, .0043)

    def cuboid(self, name, x, y, w, h, bottom, depth, mat, bevel=.0008):
        px, py = self.xy(x, y)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(px, py, bottom + depth / 2))
        obj = self.finish(bpy.context.object, name, mat)
        obj.scale = (w * SCALE, h * SCALE, depth)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        self.bevel(obj, bevel)
        return obj

    def natural_key(self, name, outline):
        outline = [self.xy(x, y) for x, y in outline]
        area = sum(x * yy - xx * y for (x, y), (xx, yy) in zip(outline, outline[1:] + outline[:1]))
        if area < 0:
            outline.reverse()
        count = len(outline)
        points = [(x, y, z) for z in (FACE_Z, FACE_Z + .011) for x, y in outline]
        faces = [tuple(range(count - 1, -1, -1)), tuple(range(count, 2 * count))]
        for i in range(count):
            j = (i + 1) % count
            faces.append((i, j, j + count, i + count))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        self.finish(obj, name, "keys")
        rounding = obj.modifiers.new("Key cap edges", "BEVEL")
        rounding.width = .0011
        rounding.segments = 4

    def lathe(self, name, x, y, radius, profile, mat, flutes=0):
        """Closed solid from radial section in (relative radius, metres above the face)."""
        count = 96
        px, py = self.xy(x, y)
        points = []
        for r, height in profile:
            for segment in range(count):
                a = 2 * pi * segment / count
                flank = (1 - cos(flutes * a)) / 2 if flutes else 0
                groove = .085 * flank if r > .91 else 0
                scale = radius * (r - groove) * SCALE
                points.append((px + scale * cos(a), py + scale * sin(a), FACE_Z + height))
        faces = [tuple(range(count - 1, -1, -1))]
        for row in range(len(profile) - 1):
            for i in range(count):
                j = (i + 1) % count
                faces.append((row * count + i, row * count + j, (row + 1) * count + j, (row + 1) * count + i))
        start = (len(profile) - 1) * count
        faces.append(tuple(range(start, start + count)))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        self.finish(obj, name, mat)
        for polygon in mesh.polygons[1:-1]:
            polygon.use_smooth = True

    def round_control(self, name, x, y, radius, selector):
        self.lathe(f"{name}.base", x, y, radius, [(.97, .000), (1., .001), (.94, .003)], "base")
        self.lathe(name, x, y, radius,
                   [(.85, .003), (.98, .005), (1., .008), (.96, .015), (.88, .018), (.80, .019)],
                   "phenolic", 8 if selector else 12)
        self.lathe(f"{name}.cap", x, y, radius,
                   [(.73, .0189), (.74, .0193), (.70, .0199)], "dial")
        ix = x + radius * .29
        iy = y - radius * .42
        pointer = self.cuboid(f"{name}.index", ix, iy, radius * .11, radius * .40, FACE_Z + .0197, .0007, "ink", .00025)
        pointer.rotation_euler.z = -.59

    def jewel(self, name, x, y, r, colour):
        self.lathe(f"{name}.bezel", x, y, r, [(.95, 0), (1., .001), (.91, .003), (.77, .0036)], "alloy")
        self.lathe(name, x, y, r, [(.71, .0036), (.74, .0055), (.66, .0072), (.44, .0088), (.20, .0092)], colour)

    def jack(self, name, x, y, r):
        self.lathe(f"{name}.bezel", x, y, r, [(.95, 0), (1., .002), (.91, .004), (.59, .0042)], "alloy")
        self.lathe(name, x, y, r, [(.60, .0042), (.49, .0049), (.38, .0051)], "base")

    def toggle(self, name, x, y, w, h):
        self.cuboid(f"{name}.recess", x, y, w * .78, h * .88, FACE_Z, .004, "base")
        self.cuboid(f"{name}.slot", x, y, w * .48, h * .62, FACE_Z + .004, .001, "alloy")
        lever = self.cuboid(name, x, y - h * .05, w * .26, h * .46, FACE_Z + .005, .011, "alloy")
        lever.rotation_euler.x = -.25
        for side in (-1, 1):
            self.cuboid(f"{name}.guard.{side}", x + side * w * .33, y, w * .20, h * .76,
                        FACE_Z, .020, "guard", .0016)

    def switch(self, name, x, y, w, h):
        self.cuboid(f"{name}.recess", x, y, w * .91, h * .86, FACE_Z, .0035, "base")
        cap = self.cuboid(name, x, y, w * .76, h * .68, FACE_Z + .003, .0057, "phenolic")
        cap.rotation_euler.y = .055 if w > h else 0
        cap.rotation_euler.x = .08 if h > w else 0
        self.cuboid(f"{name}.index", x, y, min(w * .27, 26), 3, FACE_Z + .0088, .0003, "ink", .0001)

    def lamp_button(self, name, x, y, w, h, lit):
        self.cuboid(f"{name}.frame", x, y, w * .98, h * .97, FACE_Z, .0044, "base")
        self.cuboid(f"{name}.rim", x, y, w * .88, h * .82, FACE_Z + .0038, .0031, "alloy")
        lens = "button_lit" if lit else "button_off"
        self.cuboid(name, x, y, w * .73, h * .65, FACE_Z + .006, .0029, lens, .0009)

    def glass(self, name, x, y, w, h):
        self.cuboid(f"{name}.bezel", x, y, w, h, FACE_Z, .0036, "base")
        self.cuboid(name, x, y, w - 12, h - 9, FACE_Z + .0033, .0013, "glass")

    def wheel(self, name, x, y, w, h):
        self.cuboid(f"{name}.recess", x, y, w, h, FACE_Z, .005, "base")
        self.cuboid(name, x, y, w * .83, h * .86, FACE_Z + .004, .012, "phenolic", .004)
        for n in range(-4, 5):
            colour = "ink" if n == 0 else "dial"
            self.cuboid(f"{name}.groove{n}", x, y + h * n * .068, w * .67, 3, FACE_Z + .0158, .0006, colour, .0001)

    def upper(self, c):
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w, h = x1 - x0, y1 - y0
        name, kind = c["element"], c["kind"]
        if kind in {"knob", "selector"}:
            self.round_control(name, x, y, min(w, h) * .41, kind == "selector")
        elif c["id"] == "quality_indicator":
            self.glass(name, x, y, w * .94, h * .86)
        elif kind == "lamp":
            shade = "amber" if c["id"] == "power_lamp" else "overload"
            self.jewel(name, x, y, min(w, h) * .37, shade)
        elif kind == "jack":
            self.jack(name, x, y, min(w, h) * .43)
        elif kind == "toggle" or c["id"] == "power":
            self.toggle(name, x, y, w, h)
        elif kind == "button":
            self.lamp_button(name, x, y, 66, 34, c["id"] in {"osc2_timed", "osc1_shape_mod"})
        else:
            self.switch(name, x, y, w, h)

    def lower(self, c):
        if c["surface"] not in {"rail", "wheels", "keys"}:
            return
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w, h = x1 - x0, y1 - y0
        name, kind = c["element"], c["kind"]
        if kind == "white_key":
            self.natural_key(name, self.key_shapes[c["id"]])
        elif kind == "black_key":
            self.cuboid(name, x, (y0 + y1) / 2, w, h, FACE_Z + .003, .015, "phenolic", .0012)
        elif kind == "display":
            self.glass(name, x, y, w, h)
        elif kind == "wheel":
            self.wheel(name, x, y, w, h)
        elif kind == "jack":
            self.jack(name, x, y, min(w, h) * .36)
        elif kind == "lamp":
            self.jewel(name, x, y, min(w, h) * .42, "overload")
        elif kind == "toggle":
            self.toggle(name, x, y, w, h)
        elif kind == "button" and c["surface"] == "rail":
            self.lamp_button(name, x, y, w * .91, h * .84, c["id"] == "rail.keys")
        else:
            self.switch(name, x, y, w, h)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--width", type=int, default=3840)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    layout, controls = inputs()
    top = drawing_top(layout)
    ink = print_layers(layout, controls)
    ink.extend([line(30, PANEL_FOOT + 1, WIDTH - 30, PANEL_FOOT + 1, 4),
                line(30, 1034, WIDTH - 30, 1034, 3),
                text(193, 1063, "PERFORMANCE", 25)])
    for c in controls:
        x, y = c["pos"]
        if c["surface"] == "rail" and c["id"] != "rail.name":
            word = c["id"].split(".")[1].upper()
            ink.append(text(x, y + 43, word, min(19, (c["hit"][2] - c["hit"][0]) / 5)))
        if c["surface"] == "wheels":
            if c["kind"] == "wheel":
                ink.append(text(x, c["hit"][3] + 18, c["label"].split(" ")[0], 18))
            elif c["kind"] in {"toggle", "switch"}:
                label = c["label"].split(" (")[0]
                ink.append(text(x, c["hit"][3] + 17, label, 20))
    save(args.output, "hero-ink", svg(HEIGHT - top, ink, top), 6216)
    captions = [mark for mark in ink if mark.startswith("<text")]
    save(args.output, "hero-engraving", svg(HEIGHT - top, captions, top), 6216)

    scene, backend = studio_rig.reset_scene(samples=args.samples)
    if backend == "CPU":
        raise SystemExit("The concept render requires an available OptiX or CUDA GPU.")
    mats = {
        "enamel": material("Baked grey-blue crackle enamel", "#3d5466", .78),
        "cabinet": material("Baked grey-blue apron", "#3d5466", .78, grain=.00006),
        "base": material("Blackened chassis steel", "#161c1e", .62, .45),
        "phenolic": material("Matte graphite phenolic", "#263743", .64, grain=.00004),
        "dial": material("Graphite dial insert", "#252c2c", .67, .07),
        "alloy": material("Satin anodized alloy", "#9ba7a8", .36, .72),
        "guard": material("Blackened work-hardened toggle guard", "#3f474a", .48, .66),
        "glass": material("Smoked amber glass", "#3a2c24", .30, .10),
        "button_off": material("Unlit smoked amber lens", "#584631", .42),
        "button_lit": material("Lit amber pushbutton lens", "#e0aa47", .38, emission=.31),
        "amber": material("Short amber jewel", "#bd6227", .37, emission=.42),
        "overload": material("Dark red jewel", "#632a22", .43),
        "ink": material("Ivory inlay", "#ede5d1", .69),
        "keys": material("Ivory key caps", "#d8d0b7", .47),
    }
    face_material(mats["enamel"], "#25343e", args.output / "hero-ink.png",
                  args.output / "hero-engraving.png", top, top + layout["panel"]["wood"])
    panel = Panel(top, mats, white_key_shapes(args.output))
    mid = (HEIGHT + top) * .5
    panel.cabinet(top)
    px, py = panel.xy(WIDTH / 2, mid)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(px, py, FACE_Z))
    face = panel.finish(bpy.context.object, "Continuous printed enamel face", "enamel")
    face.scale = (WIDTH * SCALE, (HEIGHT - top) * SCALE, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    face_top = PANEL_FOOT - layout["panel"]["face"]
    for i, (x, y, r) in enumerate(layout["fixtures"]["screws"]):
        panel.lathe(f"chassis.fastener{i}", x, y + face_top, r, [(.95, 0), (1., .001), (.90, .002)], "alloy")
        panel.cuboid(f"chassis.fastener{i}.slot", x, y + face_top, r, r * .20, FACE_Z + .002, .0003, "base", .0001)
    panel.cuboid("Keyboard well", 1726, 1408, 2684, 642, FACE_Z, .0033, "base")
    for control in controls:
        if control["surface"] == "upper":
            panel.upper(control)
        else:
            panel.lower(control)

    visible = {"upper", "keys", "rail", "wheels"}
    missing = [c["element"] for c in controls
               if c["surface"] in visible and c["element"] not in scene.objects]
    if missing:
        raise RuntimeError(f"Representative hero objects are missing: {missing}")
    studio_rig.setup_studio_lights(scene)
    tube = scene.objects["KeySoftbox"]
    tube.data.energy = 5.5
    tube.data.size = .94
    tube.data.size_y = .079
    tube.data.color = (.89, .96, 1.0)
    scene.objects["FillSoftbox"].data.energy = 1.4
    scene.objects["RimStrip"].data.color = (.88, .97, 1.0)
    width = args.width
    height = round(width * (HEIGHT - top) / WIDTH)
    camera = studio_rig.make_ortho_cam(scene, 0, 0, width, height, width / (WIDTH * SCALE))
    scene.render.filepath = str(args.output / "cycles-hero.png")
    print(f"{backend}, {width} x {height}, {args.samples} samples, "
          f"{sum(c['surface'] in visible for c in controls)} named hero parts", flush=True)
    bpy.ops.render.render(write_still=True)

    # Supplemental profile evidence. The primary camera above stays face-on.
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1100
    scene.cycles.samples = max(12, args.samples // 2)
    camera.data.ortho_scale = 1.12
    camera.location = (1.10, -.37, .68)
    camera.rotation_euler = (Vector((0, 0, -.022)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(args.output / "console-profile.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
