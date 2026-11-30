"""Render one orthographic Marble Run material study with CA-72's studio rig."""
import argparse
from math import cos, hypot, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import (
    BALL, DARK, DESIGN, DOTS, HEIGHT, PANEL_FOOT, SAMPLE, WIDTH, drawing_top,
    inputs, line, performance_label, print_layers, save, svg, text, tracks,
    velocity_label, white_key_shapes,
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


def face_material(base, mask, grain_strength):
    """Fine, directional beech fibers visible through thin matte paint."""
    nodes = base.node_tree.nodes
    links = base.node_tree.links
    shader = nodes.get("Principled BSDF")
    coordinates = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (17, 920, 80)
    links.new(coordinates.outputs["Object"], scale.inputs[0])
    fibers = nodes.new("ShaderNodeTexNoise")
    fibers.inputs["Scale"].default_value = 1
    fibers.inputs["Detail"].default_value = 3
    links.new(scale.outputs["Vector"], fibers.inputs["Vector"])
    tint = nodes.new("ShaderNodeMixRGB")
    dye = tuple(shader.inputs["Base Color"].default_value)
    tint.inputs[1].default_value = dye
    tint.inputs[2].default_value = (*[v * (1 - grain_strength) for v in dye[:3]], 1)
    links.new(fibers.outputs["Fac"], tint.inputs["Fac"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .17
    bump.inputs["Distance"].default_value = .000042
    links.new(fibers.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    if mask is None:
        links.new(tint.outputs["Color"], shader.inputs["Base Color"])
        return
    paint = nodes.new("ShaderNodeTexImage")
    paint.image = bpy.data.images.load(str(mask))
    links.new(coordinates.outputs["UV"], paint.inputs["Vector"])
    printing = nodes.new("ShaderNodeMixRGB")
    links.new(paint.outputs["Alpha"], printing.inputs["Fac"])
    links.new(tint.outputs["Color"], printing.inputs[1])
    links.new(paint.outputs["Color"], printing.inputs[2])
    links.new(printing.outputs["Color"], shader.inputs["Base Color"])


def display_shader(path, emission):
    glass = material(f"Live artwork · {path.stem}", "#231b13", .53)
    nodes, links = glass.node_tree.nodes, glass.node_tree.links
    source = nodes.new("ShaderNodeTexImage")
    source.image = bpy.data.images.load(str(path), check_existing=True)
    alpha = source.outputs["Alpha"]
    if path.stem.startswith("display-"):
        alpha_curve = nodes.new("ShaderNodeMath")
        alpha_curve.operation = "POWER"
        alpha_curve.inputs[1].default_value = 1.45
        links.new(alpha, alpha_curve.inputs[0])
        alpha = alpha_curve.outputs[0]
    shader = nodes.get("Principled BSDF")
    links.new(alpha, shader.inputs["Alpha"])
    links.new(source.outputs["Color"], shader.inputs["Base Color"])
    links.new(source.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = emission
    return glass


class Panel:
    def __init__(self, top, mats, key_shapes, artwork):
        self.middle = (HEIGHT + top) * .5
        self.mats = mats
        self.key_shapes = key_shapes
        self.artwork = artwork
        self.rockers = {}
        self.keys = {}
        self.cap_font = bpy.data.fonts.load(str(DESIGN.parent / "third_party/urw-gothic/URWGothic-Demi.otf"))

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
        # Thicker far edge gives the beech case a shallow tabletop rake.
        outline = [(0, top), (0, HEIGHT), (WIDTH, HEIGHT), (WIDTH, top)]
        upper = [(*self.xy(x, y), FACE_Z - .0003) for x, y in outline]
        lower = [(*self.xy(x, y), -.052 if y == top else -.021) for x, y in outline]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
        faces.extend((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))
        name = "Rounded beech cabinet"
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
        pivot_x = sum(x for x, _ in outline) / len(outline)
        pivot_y = max(y for _, y in outline)
        outline = [(x - pivot_x, y - pivot_y) for x, y in outline]
        area = sum(x * yy - xx * y for (x, y), (xx, yy) in zip(outline, outline[1:] + outline[:1]))
        if area < 0:
            outline.reverse()
        count = len(outline)
        points = [(x, y, z) for z in (0., .011) for x, y in outline]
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
        obj.location = (pivot_x, pivot_y, FACE_Z + .0025)
        self.keys[name] = obj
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
        self.lathe(name, x, y, radius,
                   [(.88, 0), (.97, .003), (1., .005), (.96, .012), (.88, .015), (.80, .016)],
                   "phenolic", 8 if selector else 12)
        self.lathe(f"{name}.cap", x, y, radius,
                   [(.73, .0159), (.74, .0163), (.70, .0169)], "dial")
        ix = x + radius * .29
        iy = y - radius * .42
        pointer = self.cuboid(f"{name}.index", ix, iy, radius * .11, radius * .40, FACE_Z + .0167, .0007, "ink", .00025)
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

    def switch(self, name, x, y, w, h):
        self.cuboid(f"{name}.recess", x, y, w * .91, h * .86, FACE_Z, .0035, "base")
        cap = self.cuboid(name, x, y, w * .73, h * .66, FACE_Z + .003, .006, "phenolic")
        lens_w, lens_h = (w * .25, h * .23) if w > h else (w * .31, h * .19)
        lens = self.cuboid(f"{name}.lens", x, y, lens_w, lens_h, FACE_Z + .009, .0014, "button_off")
        lens.parent = cap
        lens.location -= cap.location
        lens.location.x += w * .19 * SCALE if w > h else 0
        lens.location.y += h * .19 * SCALE if h > w else 0
        self.rockers[name] = (cap, lens, w > h)
        self.set_switch(name, False)

    def set_switch(self, name, active):
        cap, lens, horizontal = self.rockers[name]
        angle = .14 if active else -.14
        cap.rotation_euler.y = angle if horizontal else 0
        cap.rotation_euler.x = -angle if not horizontal else 0
        cap.location.z = FACE_Z + (.0053 if active else .0060)
        material_name = "button_off"
        if active:
            material_name = "button_lit"
        lens.data.materials[0] = self.mats[material_name]

    def lamp_button(self, name, x, y, w, h, lit):
        self.cuboid(f"{name}.frame", x, y, w * .98, h * .97, FACE_Z, .0044, "base")
        self.cuboid(f"{name}.rim", x, y, w * .88, h * .82, FACE_Z + .0038, .0031, "alloy")
        lens = "button_lit" if lit else "button_off"
        return self.cuboid(name, x, y, w * .86, h * .73, FACE_Z + .006, .0029, lens, .0009)

    def lettering(self, label, x, y, z, size, material="ink", max_width=None):
        name = f"Raised ink · {label}"
        glyphs = bpy.data.curves.new(name, "FONT")
        glyphs.body = label
        glyphs.font = self.cap_font
        glyphs.align_x = "CENTER"
        glyphs.size = size * SCALE
        glyphs.materials.append(self.mats[material])
        obj = bpy.data.objects.new(name, glyphs)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.update()
        if max_width is not None and obj.dimensions.x > max_width * SCALE:
            obj.scale.x = max_width * SCALE / obj.dimensions.x
        bounds = obj.bound_box
        margin = (bounds[0][1] + bounds[6][1]) * .5
        obj.location = (*self.xy(x, y), z)
        obj.location.y -= margin
        return obj

    def glass(self, name, x, y, w, h, art=None):
        self.cuboid(f"{name}.bezel", x, y, w, h, FACE_Z, .0036, "base")
        self.cuboid(name, x, y, w - 8, h - 6, FACE_Z + .0033, .0013, "glass")
        if art is None:
            return None
        art_w, art_h = (min(w - 12, 625), h - 7) if art == "display-preset" else (w - 10, h - 7)
        if art.startswith("quality-"):
            art_w = art_h
        if art == "display-preset":
            x += (art_w - w) / 2 + 12
        px, py = self.xy(x, y)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(px, py, FACE_Z + .0047))
        artwork = bpy.context.object
        artwork.name = f"{name}.art"
        artwork.scale = (art_w * SCALE, art_h * SCALE, 1)
        artwork.data.materials.append(display_shader(self.artwork / f"{art}.png", 1.1))
        return artwork

    def grip(self, name, x, y):
        for index in range(3):
            ridge = self.cuboid(f"{name}.{index}", x + 7 + 8 * index, y + 8,
                               3.8, 27, FACE_Z, .002, "guard", .00026)
            ridge.rotation_euler.z = -.62
        scene_object = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(scene_object)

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
            size = .38 if c["id"] in {"osc2_frequency", "osc3_frequency"} else .41
            self.round_control(name, x, y, min(w, h) * size, kind == "selector")
        elif c["id"] == "quality_indicator":
            self.glass(name, x, y, w * .94, h * .95)
        elif kind == "lamp":
            shade = "overload"
            self.jewel(name, x, y, min(w, h) * .37, shade)
        elif kind == "jack":
            self.jack(name, x, y, min(w, h) * .43)
        elif kind == "toggle" or c["id"] == "power":
            self.toggle(name, x, y, w, h)
        elif kind == "button":
            self.lamp_button(name, x, y, 66, 34, False)
        else:
            self.switch(name, x, y, w, h)

    def lower(self, c):
        if c["surface"] not in {"rail", "wheels", "keys", "window", "standalone"}:
            return
        x, y = c["pos"]
        x0, y0, x1, y1 = c["hit"]
        w, h = x1 - x0, y1 - y0
        name, kind = c["element"], c["kind"]
        if c["id"] == "resize_grip":
            self.grip(name, x, y)
        elif kind == "white_key":
            self.natural_key(name, self.key_shapes[c["id"]])
        elif kind == "black_key":
            self.cuboid(name, x, (y0 + y1) / 2, w, h, FACE_Z + .003, .015, "guard", .0012)
        elif kind == "display":
            self.glass(name, x, y, w, h, f"display-{DOTS[c['id']]}" if c["id"] in DOTS else None)
        elif kind == "wheel":
            self.wheel(name, x, y, w, h)
        elif kind == "jack":
            self.jack(name, x, y, min(w, h) * .36)
        elif kind == "lamp":
            self.jewel(name, x, y, min(w, h) * .42, "overload")
        elif kind == "toggle":
            self.toggle(name, x, y, w, h)
        elif kind == "button" and c["surface"] in {"rail", "standalone", "keys"}:
            cap = self.lamp_button(name, x, y, w * .91, h * .84, False)
            word = c["id"].split(".")[-1].upper()
            word = {"PREV": "‹", "NEXT": "›", "STAR": "FAV", "TYPING": "KEYS",
                    "SETTINGS": "SETUP", "OCTAVE_UP": "+", "OCTAVE_DOWN": "−"}.get(word, word)
            size = 23 if len(word) <= 4 else 21
            self.lettering(word, x, y, cap.location.z + .00152, size, max_width=w*.66)
        else:
            self.switch(name, x, y, w, h)


def make_tracks(panel, layout):
    face_top = PANEL_FOOT - layout["panel"]["face"]
    for index, points in enumerate(tracks(face_top)):
        for side in (-1, 1):
            name = f"Track {index+1} rail {side:+}"
            curve = bpy.data.curves.new(name, "CURVE")
            curve.dimensions = "3D"
            curve.bevel_depth = .00102
            curve.bevel_resolution = 4
            curve.use_fill_caps = True
            spline = curve.splines.new("POLY")
            spline.points.add(len(points) - 1)
            for i, (x, y) in enumerate(points):
                xa, ya = points[max(i-1, 0)]
                xb, yb = points[min(i+1, len(points)-1)]
                u, v = xb-xa, yb-ya
                distance = hypot(u, v)
                px, py = panel.xy(x - side*7*v/distance, y + side*7*u/distance)
                spline.points[i].co = (px, py, FACE_Z + .0012, 1)
            obj = bpy.data.objects.new(name, curve)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(panel.mats["blue"])
    x, y = BALL[0], BALL[1] + face_top
    panel.lathe("End cup · cobalt rim", x, y, 48,
                [(1, 0), (1, .002), (.94, .005), (.83, .006), (.76, .004), (.68, .001)],
                "blue")
    px, py = panel.xy(x, y)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.0097,
                                         location=(px, py, FACE_Z + .0092))
    ball = panel.finish(bpy.context.object, "Vermilion glass marble", "marble")
    for polygon in ball.data.polygons:
        polygon.use_smooth = True


def engravings(layout, controls):
    marks = print_layers(layout, controls)
    marks.extend([line(30, PANEL_FOOT + 1, WIDTH - 30, PANEL_FOOT + 1, 4),
                  line(30, 1047, WIDTH - 30, 1047, 3),
                  text(195, 1058, "PERFORMANCE", 22), velocity_label()])
    for c in controls:
        x, y = c["pos"]
        surface = c["surface"]
        if surface == "wheels":
            if c["kind"] == "wheel":
                marks.append(text(x, c["hit"][3] + 19, performance_label(c), 23))
            elif c["kind"] in {"toggle", "switch"}:
                marks.append(text(132, y, performance_label(c), 20))
    return marks


def sample_lights(scene):
    studio_rig.setup_studio_lights(scene)
    key = scene.objects["KeySoftbox"]
    key.location = (-.16, .26, .65)
    key.rotation_euler = (-key.location).to_track_quat("-Z", "Y").to_euler()
    key.data.energy = 8.7
    key.data.size = 1.28
    key.data.size_y = .44
    key.data.color = (1., .97, .91)
    fill = scene.objects["FillSoftbox"]
    fill.location = (.16, -.26, .59)
    fill.rotation_euler = (-fill.location).to_track_quat("-Z", "Y").to_euler()
    fill.data.energy = 3.7
    fill.data.size = .95
    scene.objects["RimStrip"].data.energy = 1.25


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--hero-only", action="store_true", help="Material and clearance iteration")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    args.output.mkdir(parents=True, exist_ok=True)
    layout, controls = inputs()
    top = drawing_top(layout)
    face_top = PANEL_FOOT - layout["panel"]["face"]
    save(args.output, "hero-ink", svg(HEIGHT - top, engravings(layout, controls), top), 6216)

    scene, backend = studio_rig.reset_scene(samples=args.samples)
    required = "METAL" if sys.platform == "darwin" else "OPTIX"
    if backend != required:
        raise SystemExit(f"The concept batch requires {required}, got {backend}.")
    mats = {
        "enamel": material("Ivory painted beech", "#f7e8cc", .84),
        "cabinet": material("Satin natural beech", "#cfad7d", .74),
        "base": material("Dark recessed hardware", DARK, .74),
        "phenolic": material("Matte vermilion nylon", "#ae2111", .82, grain=.000022),
        "dial": material("Matte vermilion dial face", "#b92b17", .83),
        "alloy": material("Brushed nickel hardware", "#c0b6a1", .36, .74),
        "guard": material("Dark cobalt key and trim", DARK, .74),
        "blue": material("Cobalt painted nylon rails", "#102e9b", .63),
        "glass": material("Smoked display glass", "#120c08", .54, .03),
        "button_off": material("Unlit amber lens", "#913823", .72),
        "button_lit": material("Lit amber lens", "#ff8f32", .41, emission=.6),
        "overload": material("Unlit red jewel", "#6d261b", .41),
        "ink": material("Cream molded witness mark", "#fff3dc", .74),
        "keys": material("Warm white key caps", "#f6efdc", .62),
        "marble": material("Tinted vermilion glass", "#d94023", .14),
    }
    marble = mats["marble"].node_tree.nodes.get("Principled BSDF")
    marble.inputs["Transmission Weight"].default_value = .30
    marble.inputs["IOR"].default_value = 1.50
    face_material(mats["enamel"], args.output / "hero-ink.png", .11)
    face_material(mats["cabinet"], None, .24)
    mats["phenolic"].node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = .15
    panel = Panel(top, mats, white_key_shapes(args.output), args.output / "native-art")
    panel.cabinet(top)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, FACE_Z))
    face = panel.finish(bpy.context.object, "Continuous painted beech with printed legends", "enamel")
    face.scale = (WIDTH * SCALE, (HEIGHT - top) * SCALE, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    for i, (x, y, r) in enumerate(layout["fixtures"]["screws"]):
        panel.lathe(f"chassis.fastener{i}", x, y + face_top, r,
                    [(.95, 0), (1., .001), (.90, .002)], "alloy")
        panel.cuboid(f"chassis.fastener{i}.slot", x, y + face_top, r, r*.20,
                     FACE_Z + .002, .0003, "base", .0001)
    make_tracks(panel, layout)
    panel.cuboid("Keyboard well", 1726, 1408, 2684, 642, FACE_Z, .002, "base")
    panel.cuboid("Recessed preset rail", 1554, 980, 3048, 69, FACE_Z, .0018, "cabinet")
    visible = {"upper", "keys", "rail", "wheels", "window", "standalone"}
    by_id = {c["id"]: c for c in controls}
    static_objects = set(scene.objects)
    for c in controls:
        if c["id"] == "phones":  # Source declares the headphone socket inactive.
            continue
        if c["surface"] == "upper":
            panel.upper(c)
        else:
            panel.lower(c)

    missing = [c["element"] for c in controls if c["surface"] in visible
               and c["id"] != "phones" and c["element"] not in scene.objects]
    if missing:
        raise RuntimeError(f"Representative hero objects are missing: {missing}")
    sample_lights(scene)
    width = 3840
    height = round(width * (HEIGHT - top) / WIDTH)
    camera = studio_rig.make_ortho_cam(scene, 0, 0, width, height, width / (WIDTH * SCALE))

    def render(name):
        scene.render.filepath = str(args.output / f"{name}.png")
        bpy.ops.render.render(write_still=True)

    def set_crop(left, top_y, right, bottom):
        scene.render.use_border = scene.render.use_crop_to_border = True
        scene.render.border_min_x, scene.render.border_max_x = left / WIDTH, right / WIDTH
        scene.render.border_min_y = 1 - (bottom - top) / (HEIGHT - top)
        scene.render.border_max_y = 1 - (top_y - top) / (HEIGHT - top)

    print(f"{backend}: {width} × {height}, {args.samples} samples, "
          f"{sum(c['surface'] in visible for c in controls) - 1} named hero placements", flush=True)
    # Live glyph objects and actuated elements never form part of the face texture.
    render("cycles-hero")
    if args.hero_only:
        return
    scene.render.resolution_x = 1380
    scene.render.resolution_y = round(1380 * (HEIGHT - top) / WIDTH)
    render("default-hero")
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.cycles.samples = min(20, args.samples)
    controls_and_art = set(scene.objects) - static_objects - {camera}
    controls_and_art = [obj for obj in controls_and_art if obj.type != "LIGHT"]
    for obj in controls_and_art:
        obj.hide_render = True
    render("static-plate")
    for obj in controls_and_art:
        obj.hide_render = False

    key = panel.keys[by_id["key.1"]["element"]]
    set_crop(376, 1085, 700, 1754)
    render("study-key-released")
    key.rotation_euler.x = .025
    render("study-key-depressed")
    key.rotation_euler.x = 0

    switch = by_id["osc1_on"]
    x, y = switch["pos"]
    set_crop(x-89, y-51, x+89, y+80)
    render("study-rocker-off")
    panel.set_switch("osc1_on", True)
    render("study-rocker-on")
    panel.set_switch("osc1_on", False)

    button = scene.objects["osc2_timed"]
    x, y = by_id["osc2_timed"]["pos"]
    set_crop(x-54, y-27, x+135, y+37)
    render("study-button-released")
    button.location.z -= .0026
    render("study-button-pressed")
    button.location.z += .0026

    c = by_id["quality_indicator"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    set_crop(x-77, y-64, x+77, y+66)
    for state in ("lo", "hi", "ultra"):
        image = panel.glass(c["element"] + f".sample-{state}", x, y, (r-l)*.89, (b-t)*.89,
                            f"quality-{state}")
        image.location.z += .00018
        render(f"study-quality-{state}")
        for obj in scene.objects:
            if obj.name.startswith(c["element"] + f".sample-{state}"):
                obj.hide_render = True
    c = by_id["phones"]
    x, y = c["pos"]
    panel.upper(c)
    phone_label = panel.lettering("PHONES", x, y + 61, FACE_Z + .0002, 26, "base")
    set_crop(x-75, y-47, x+91, y+82)
    render("study-dormant-phones")
    phone_label.hide_render = True
    for name in ("phones", "phones.bezel"):
        scene.objects[name].hide_render = True

    # Render a separate page specimen with the real segmented GLOBAL display.
    for control in controls:
        if control["surface"] == "keys":
            elem = control["element"]
            for obj in scene.objects:
                if obj.name == elem or obj.name.startswith(elem + "."):
                    obj.hide_render = True
    scene.objects["Keyboard well"].hide_render = True
    c = by_id["global.voices"]
    x, y = c["pos"]
    l, t, r, b = c["hit"]
    panel.glass(c["element"], x, y, r-l, b-t, f"digits-{SAMPLE[c['id']]}")
    set_crop(l-42, t-38, r+42, b+38)
    render("study-seven-segment")

    scene.render.use_border = scene.render.use_crop_to_border = False
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1120
    camera.data.ortho_scale = 1.11
    camera.location = (.54, -.69, .73)
    camera.rotation_euler = (Vector((0, 0, -.015)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    for obj in scene.objects:
        if obj.name == "Keyboard well" or obj.name.startswith(("key/", "octave", "keyboard_range")):
            obj.hide_render = False
        if obj.name.startswith("global/voices"):
            obj.hide_render = True
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    render("console-profile")


if __name__ == "__main__":
    main()
