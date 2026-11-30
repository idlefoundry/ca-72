"""Build the Atomic Utility ’58 upper material study on the authorized render host."""
import argparse
import math
from pathlib import Path
import sys
import tomllib

import bpy
from mathutils import Matrix

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
sys.path.insert(0, str(ROOT / "tools/panel-3d"))
import studio_rig

WIDTH, HEIGHT = 3108, 1010
SCALE = .00027
BAYS = [
    (56, 821, "01  SOURCES"),
    (839, 1409, "02  MIXER"),
    (1427, 2085, "03  FILTER"),
    (2103, 2611, "04  AMPLIFIER"),
    (2629, 3052, "05  OUTPUT"),
]


def material(name, colour, roughness, metal=0, emission=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    tint = studio_rig.hex_to_lin(colour)
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = 0
    bsdf.inputs["Emission Color"].default_value = tint
    bsdf.inputs["Emission Strength"].default_value = emission
    if grain:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 900
        # Object space is measured in metres on the applied-scale panel primitives.
        coords = nodes.new("ShaderNodeTexCoord")
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = grain
        bump.inputs["Strength"].default_value = .24
        links = mat.node_tree.links
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def point(x, y, z):
    return ((x - WIDTH / 2) * SCALE, (HEIGHT / 2 - y) * SCALE, z)


def finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Machined edges", "BEVEL")
        edge.width = bevel
        edge.segments = 3
        obj.modifiers.new("Broad faces", "WEIGHTED_NORMAL")
    return obj


def box(name, x, y, w, h, z, depth, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=point(x, y, z - depth / 2))
    obj = bpy.context.object
    obj.scale = (w * SCALE, h * SCALE, depth)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, bevel)


def bar(name, a, b, width, z, mat):
    x, y = a
    u, v = b
    obj = box(name, (x + u) / 2, (y + v) / 2, math.hypot(u - x, v - y),
              width, z, .00032, mat)
    obj.rotation_euler.z = math.atan2(y - v, u - x)
    return obj


def disk(name, x, y, r, height, z, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * SCALE, depth=height,
                                       location=point(x, y, z - height / 2))
    return finish(bpy.context.object, name, mat, min(.00025, height * .2))


def trim(name, points, z, depth, mat):
    top = [point(x, y, z) for x, y in reversed(points)]
    n = len(top)
    faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(top + [(x, y, z - depth) for x, y, z in top], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return finish(obj, name, mat, .0005)


def text(name, caption, x, y, size, z, mat, font):
    glyphs = bpy.data.curves.new(name, "FONT")
    glyphs.body = caption
    glyphs.font = font
    glyphs.align_x = "CENTER"
    glyphs.align_y = "CENTER"
    glyphs.size = size * SCALE
    obj = bpy.data.objects.new(name, glyphs)
    obj.location = point(x, y, z)
    bpy.context.scene.collection.objects.link(obj)
    finish(obj, name, mat)


class Parts:
    """Import each shared metric GLB once, then instance its material-role meshes."""

    def __init__(self, directory, materials):
        self.directory = directory
        self.materials = materials
        self.sources = {}
        self.expected_positions = []

    def geometry(self, part):
        if part not in self.sources:
            path = self.directory / f"{part}.glb"
            before = set(bpy.context.scene.objects)
            bpy.ops.import_scene.gltf(filepath=str(path))
            imported = set(bpy.context.scene.objects) - before
            meshes = [(obj.data, obj.matrix_world.copy()) for obj in imported if obj.type == "MESH"]
            if not meshes:
                raise ValueError(f"{path} contains no mesh")
            for mesh, _ in meshes:
                for i, mat in enumerate(mesh.materials):
                    role = mat.name.split(".")[0]
                    if role in self.materials:
                        mesh.materials[i] = self.materials[role]
            for obj in imported:
                bpy.data.objects.remove(obj, do_unlink=True)
            self.sources[part] = meshes
        return self.sources[part]

    def place(self, part, name, centre, scale, angle=0, lens=None):
        local_transform = Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((*scale, 1.0))
        anchor = point(*centre, .0004)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        root.location = anchor
        self.expected_positions.append((root, anchor))
        for index, (mesh, pose) in enumerate(self.geometry(part)):
            obj = bpy.data.objects.new(f"{name}.{index}", mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = root
            local = local_transform @ pose
            obj.matrix_basis = local
            expected = tuple(a + b for a, b in zip(anchor, local.translation))
            self.expected_positions.append((obj, expected))
            if lens:
                for slot in obj.material_slots:
                    if slot.material == self.materials["Lens"]:
                        slot.link = "OBJECT"
                        slot.material = lens

    def validate_positions(self):
        # One dependency-graph evaluation covers first imports and cached copies alike.
        depsgraph = bpy.context.evaluated_depsgraph_get()
        errors = []
        for obj, expected in self.expected_positions:
            actual = obj.evaluated_get(depsgraph).matrix_world.translation
            error = math.dist(actual, expected)
            if not math.isfinite(error) or error > 1e-6:
                errors.append(f"{obj.name}: {error * 1000:.6f} mm")
        if errors:
            raise RuntimeError("Misplaced part roots or meshes: " + ", ".join(errors))
        print(f"Verified {len(self.expected_positions)} part root and mesh positions (1 µm tolerance)")


def meter(control, mats, font):
    x, y = control["pos"]
    l, t, r, b = control["hit"]
    w, h = r - l, b - t
    name = control["element"]
    box(name, x, y, w, h, .0042, .004, mats["Trim"], .001)
    box(name + ".dial", x, y, w - 14, h - 14, .00445, .00045, mats["paper"], .0001)
    pivot = (x, y + h * .37)
    radius = min(w * .48, h * .87)
    for i in range(11):
        angle = math.radians(141 - 102 * i / 10)
        u, v = math.cos(angle), -math.sin(angle)
        length = 13 if i % 5 == 0 else 6
        outer = (pivot[0] + u * radius, pivot[1] + v * radius)
        inner = (outer[0] - length * u, outer[1] - length * v)
        bar(name + ".graduation", inner, outer, 2, .00472,
            mats["red"] if i >= 8 else mats["Well"])
        if i % 5 == 0:
            text(name + ".scale", str(i), outer[0] - 25 * u, outer[1] - 25 * v,
                 11, .00455, mats["Well"], font)
    text(name + ".unit", "LEVEL", x, y + h * .15, 11, .00455, mats["Well"], font)
    bar(name + ".needle", pivot, (x - radius * .32, y - h * .40), 2.8,
        .00495, mats["Well"])
    disk(name + ".pivot", *pivot, 4, .0004, .0051, mats["Well"])


def face(mats, font):
    box("Cream enamel cabinet", WIDTH / 2, HEIGHT / 2, WIDTH, HEIGHT,
        0, .029, mats["cream"], .0024)
    trim("Swept chrome crown", [(56, 108), (1050, 108), (1130, 84), (1978, 84),
                               (2058, 108), (3052, 108), (3016, 121), (92, 121)],
         .0019, .0018, mats["Trim"])
    for left, right, name in BAYS:
        box(name + ".enamel", (left + right) / 2, 486, right - left, 676,
            .00010, .0002, mats["bay"])
        box(name + ".header", (left + right) / 2, 180, right - left, 64,
            .00015, .0002, mats["teal"])
        text(name + ".print", name, (left + right) / 2, 175, 39, .00032, mats["Index"], font)
    trim("Riveted audio conduit", [(77, 203), (2987, 203), (3040, 226),
                                  (2987, 249), (77, 249), (57, 226)],
         .0024, .0023, mats["Trim"])
    for x in range(119, 2970, 90):
        for y in (210, 242):
            disk("Conduit rivet", x, y, 3.5, .0012, .0033, mats["Trim"])
    for x in (812, 1400, 2076, 2602, 2982):
        bar("Signal chevron", (x, 215), (x + 16, 226), 5, .0027, mats["teal"])
        bar("Signal chevron", (x + 16, 226), (x, 237), 5, .0027, mats["teal"])
    route = [(2590, 248), (2590, 804), (1123, 804), (1123, 769)]
    for a, b in zip(route, route[1:]):
        bar("Feedback return", a, b, 6, .00043, mats["route"])
    for x in (1111, 1135):
        bar("Feedback arrow", (x, 783), route[-1], 5, .00043, mats["route"])
    for x in range(1575, 1920, 22):
        bar("Key control dash", (x, 774), (x + 11, 774), 4, .00043, mats["teal"])
    for x, y in [(1518, 735), (1537, 748), (1556, 761)]:
        bar("Key control dash", (x, y), (x + 10, y + 7), 4, .00043, mats["teal"])
    for x, y, size, caption, role in [
        (1554, 49, 69, "ATOMIC UTILITY ’58", "teal"),
        (2828, 53, 42, "CA-72", "teal"),
        (1829, 472, 21, "FILTER CONTOUR", "teal"),
        (2357, 472, 21, "LOUDNESS CONTOUR", "teal"),
        (2215, 786, 26, "PER-VOICE FEEDBACK RETURN", "route"),
        (1470, 876, 28, "SETUP", "teal"),
        (123, 334, 22, "OSC 1", "Well"),
        (123, 514, 22, "OSC 2", "Well"),
        (123, 615, 22, "OSC 3", "Well"),
    ]:
        text(caption, caption, x, y, size, .0005, mats[role], font)


def controls(parts, mats, font, rows, active_stages):
    for c in rows:
        if c["surface"] != "upper":
            continue
        identifier, name, kind = c["id"], c["element"], c["kind"]
        x, y = c["pos"]
        left, top, right, bottom = c["hit"]
        width, height = right - left, bottom - top
        caption = {"mod_mix": "MOD MIX", "osc_mod": "OSC MOD"}.get(identifier, c["label"])
        label_at = (x, bottom + 12)
        if kind in {"knob", "selector"}:
            factor = min(width, height) * SCALE * .75 / .0216
            parts.place("knob", name, (x, y), (factor, factor, .8), angle=.55)
            if kind == "selector":
                label_at = (318, 670) if identifier == "osc3_range" else (x, top - 19)
            elif identifier == "feedback":
                label_at = (2504, y)
        elif kind == "meter":
            meter(c, mats, font)
        elif kind == "jack":
            parts.place("jack", name, (x, y), (1.27, 1.27, 1))
        elif identifier == "quality_indicator":
            box(name, x, y, 80, 68, .003, .003, mats["Well"], .001)
        elif kind == "lamp":
            stage = identifier.startswith("pilot.stage")
            lit = stage and int(identifier[-1]) <= active_stages
            parts.place("lamp", name, (x, y), (1.23, 1.23, 1),
                        lens=mats["pilot_on"] if lit else mats["Lens"])
            if stage:
                continue
        elif identifier in {"quality", "power"}:
            parts.place("toggle", name, (x, y), (1, 1, 1))
        elif kind == "button":
            box(name, x, y, 62, 26, .0033, .003, mats["Body"], .0006)
            label_at = (x, y)
        else:
            vertical = height > width
            w, h = (width, height) if vertical else (height, width)
            factors = (w * SCALE * .75 / .014, h * SCALE * .75 / .023, 1)
            parts.place("rocker", name, (x, y), factors, 0 if vertical else math.pi / 2)
        text(name + ".label", caption, *label_at, 20 if kind == "button" else 28,
             .0035 if kind == "button" else .00057,
             mats["Index"] if kind == "button" else mats["Well"], font)


def materials():
    return {
        "cream": material("Cream satin enamel", "#E0D3AA", .53, grain=.000028),
        "bay": material("Light cream enamel", "#EEE3BD", .52, grain=.000028),
        "paper": material("Warm ivory", "#EEE3BD", .61),
        "teal": material("Teal satin enamel", "#12646D", .54, grain=.000024),
        "Body": material("Black-brown Bakelite", "#373534", .52, grain=.000012),
        "Index": material("Cream ink", "#FFF3CF", .64),
        "Trim": material("Chrome", "#ADADAB", .23, metal=1),
        "Well": material("Dark ink and wells", "#282F35", .64),
        "Lens": material("Dark amber pilot", "#80512C", .30),
        "pilot_on": material("Tungsten amber pilot", "#FFBE67", .28, emission=.62),
        "route": material("Feedback return ink", "#75473C", .64),
        "red": material("Meter headroom ink", "#9F3C30", .64),
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--lit-stages", type=int, choices=range(6), default=3,
                        help="How many pilot lamps are lit, in signal order.")
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    scene, backend = studio_rig.reset_scene(samples=args.samples)
    font = bpy.data.fonts.load(str(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"))
    mats = materials()
    face(mats, font)
    with (DESIGN / "controls.toml").open("rb") as source:
        stock = tomllib.load(source)["controls"]
    with (DESIGN / "preview-fixtures.toml").open("rb") as source:
        fixtures = tomllib.load(source)["controls"]
    parts = Parts(args.parts, mats)
    controls(parts, mats, font, stock + fixtures, args.lit_stages)
    parts.validate_positions()
    studio_rig.setup_studio_lights(scene)
    scene.objects["KeySoftbox"].data.color = (1.0, .92, .78)
    width = args.width
    studio_rig.make_ortho_cam(scene, 0, 0, width, round(width * HEIGHT / WIDTH),
                              width / (WIDTH * SCALE))
    scene.render.filepath = str(args.output.resolve())
    print(f"{backend}, {width}px width, {args.samples} samples, {args.lit_stages} lit pilots")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
