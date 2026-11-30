"""Build the Atomic Utility ’58 upper material study on the authorized render host."""
import argparse
import math
from pathlib import Path
import sys
import tomllib

import bpy
from mathutils import Matrix, Vector

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
sys.path.insert(0, str(ROOT / "tools/panel-3d"))
import studio_rig

from upper_layout import (
    BAYS, DIVIDERS, FACE_LEGENDS, HEADER_CENTRE, HEADER_SIZE, HEIGHT, KEY_CAP,
    KEY_CONTROL, KEY_RECESS, RETURN, RETURN_ARROW, WIDTH, legend, meter_marks,
)

SCALE = .00027


def material(name, colour, roughness, metal=0, emission=0, grain=0, specular=.12):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    tint = studio_rig.hex_to_lin(colour)
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = 0
    bsdf.inputs["Specular IOR Level"].default_value = specular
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


def text(name, caption, x, y, size, z, mat, font, *, face_ink=False):
    glyphs = bpy.data.curves.new(name, "FONT")
    glyphs.body = caption
    glyphs.font = font
    glyphs.align_x = "CENTER"
    glyphs.align_y = "CENTER"
    glyphs.size = 1.18 * size * SCALE
    obj = bpy.data.objects.new(name, glyphs)
    obj.location = point(x, y, z)
    bpy.context.scene.collection.objects.link(obj)
    finish(obj, name, mat)
    # The relief here is a rendering proxy for flat printed ink. Keep the
    # primary lettering and diffuse response without mirroring its glyph mesh.
    if face_ink:
        obj.visible_glossy = False
    # FONT alignment uses line metrics. Centre the actual ink rectangle instead.
    bpy.context.view_layer.update()
    bounds = obj.bound_box
    obj.location.x -= (min(p[0] for p in bounds) + max(p[0] for p in bounds)) / 2
    obj.location.y -= (min(p[1] for p in bounds) + max(p[1] for p in bounds)) / 2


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

    def place(self, part, name, centre, scale, angle=0, lens=None, pitch=0, hinge=0, height=.0004, neutral_toggle=False):
        local_transform = Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((*scale, 1.0))
        anchor = point(*centre, height)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        swing = Matrix.Rotation(pitch, 4, "X")
        pivot = Vector((0, hinge, 0))
        root.matrix_world = Matrix.Translation(Vector(anchor) + pivot - swing @ pivot) @ swing
        self.expected_positions.append((root, root.matrix_world.translation.copy()))
        for index, (mesh, pose) in enumerate(self.geometry(part)):
            obj = bpy.data.objects.new(f"{name}.{index}", mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = root
            if neutral_toggle and any(mat == self.materials["Trim"] for mat in mesh.materials):
                # The lever is the only imported toggle mesh with an inclined transform.
                translation, rotation, size = pose.decompose()
                if abs(rotation.to_euler().x) > .1:
                    pose = Matrix.Translation(translation) @ Matrix.Diagonal((*size, 1))
            local = local_transform @ pose
            obj.matrix_basis = local
            expected = root.matrix_world @ local.translation
            self.expected_positions.append((obj, expected))
            if lens:
                for slot in obj.material_slots:
                    if slot.material == self.materials["Lens"]:
                        slot.link = "OBJECT"
                        slot.material = lens
        return root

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


def rounded_box(name, x, y, w, h, r, z, depth, mat):
    perimeter = []
    for index, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for step in range(9):
            angle = (index + step / 8) * math.pi / 2
            perimeter.append((x + u * (w / 2 - r) + r * math.cos(angle),
                              y + v * (h / 2 - r) + r * math.sin(angle)))
    return trim(name, perimeter, z, depth, mat)


def meter(control, mats, live):
    x, y = control["pos"]
    l, t, r, b = control["hit"]
    w, h = r - l, b - t
    name = control["element"]
    rounded_box(name, x, y, w, h, 14, .0038, .004, mats["Trim"])
    rounded_box(name + ".gasket", x, y, w - 11, h - 11, 11, .004, .001, mats["Well"])
    rounded_box(name + ".dial", x, y, w - 16, h - 16, 9, .0042, .0006, mats["paper"])
    pivot, ticks, headroom, tip = meter_marks(x, y, w, h)
    for inner, outer in ticks:
        bar(name + ".graduation", inner, outer, 2, .00446, mats["Well"])
    for a, b in zip(headroom, headroom[1:]):
        bar(name + ".headroom", a, b, 4, .00446, mats["meter_red"])
    if live:
        bar(name + ".needle", pivot, tip, 3, .0049, mats["Well"])
        disk(name + ".pivot", *pivot, 4, .0005, .0051, mats["Well"])


def conduit(mats):
    # Keep the crown's exposed facets below 45° so the chrome primarily
    # reflects the studio above it, even at the two long rolled edges.
    rings = [(77, 23), (2987, 23), (3040, 0)]
    profile = [(-1, .0016), (-.76, .0025), (-.49, .0034), (-.42, .0036),
               (.42, .0036), (.49, .0034), (.76, .0025), (1, .0016)]
    vertices = [point(x, 226 + v * half_h, z) for x, half_h in rings for v, z in profile]
    n = len(profile)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    faces += [(n + i, n + i + 1, 2 * n + i + 1, 2 * n + i) for i in range(n - 1)]
    mesh = bpy.data.meshes.new("Crowned conduit")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    finish(obj, obj.name, mats["conduit"])
    # The left return terminates in a pressed end cap.
    trim("Conduit end cap", [(57, 226), (77, 203), (77, 249)],
         .0019, .0018, mats["Trim"])
    for x in range(119, 2970, 90):
        for y in (210, 242):
            disk("Conduit rivet", x, y, 3.5, .0011, .00385, mats["rivets"])
    for x in (812, 1400, 2076, 2602, 2982):
        bar("Signal chevron", (x, 215), (x + 16, 226), 5, .0039, mats["teal"])
        bar("Signal chevron", (x + 16, 226), (x, 237), 5, .0039, mats["teal"])


def face(mats, font):
    box("Cream enamel cabinet", WIDTH / 2, HEIGHT / 2, WIDTH, HEIGHT,
        0, .029, mats["cream"], .0024)
    trim("Swept chrome crown", [(56, 108), (1050, 108), (1130, 84), (1978, 84),
                               (2058, 108), (3052, 108), (3016, 121), (92, 121)],
         .0019, .0018, mats["Trim"])
    for left, right, name in BAYS:
        x = (left + right) / 2
        rounded_box(name + ".enamel", x, 486, right - left, 676, 15,
                    .00013, .0003, mats["teal"])
        rounded_box(name + ".inset print field", x, 532, right - left - 20, 566, 10,
                    .00019, .00012, mats["bay"])
        text(name + ".print", name, x, HEADER_CENTRE, HEADER_SIZE, .00038, mats["Index"], font,
             face_ink=True)
    rounded_box("Setup enamel", WIDTH / 2, 918, 2996, 166, 12, .00014, .00022, mats["setup"])
    bar("Setup rule", (56, 833), (3052, 833), 5, .00028, mats["teal"])
    for a, b in DIVIDERS:
        bar("Printed bay divider", a, b, 2, .00029, mats["divider"])
    conduit(mats)
    for a, b in (*zip(RETURN, RETURN[1:]), *RETURN_ARROW):
        bar("Feedback return ink", a, b, 4.5, .00035, mats["route"])
    for a, b in zip(KEY_CONTROL, KEY_CONTROL[1:]):
        length = math.dist(a, b)
        steps = math.ceil(length / 22)
        for i in range(steps):
            start = tuple(u + (v - u) * i / steps for u, v in zip(a, b))
            end = tuple(u + (v - u) * (i + .56) / steps for u, v in zip(a, b))
            bar("Key control dash", start, end, 3.5, .00034, mats["teal"])
    inks = {"teal": mats["teal"], "ink": mats["Well"], "red": mats["route"]}
    for x, y, size, caption, role in FACE_LEGENDS:
        text(caption, caption, x, y, size, .00044, inks[role], font, face_ink=True)


def quality_window(name, x, y, artwork):
    # Project stock pixels onto a circular glass insert, excluding the stock face outside it.
    mat = material("Stock QUALITY assembly", "#fff3cf", .6, emission=1)
    nodes = mat.node_tree.nodes
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(artwork))
    bsdf = nodes.get("Principled BSDF")
    mat.node_tree.links.new(image.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=47 * SCALE, fill_type="NGON",
                                      location=point(x, y, .0048))
    obj = finish(bpy.context.object, name, mat)
    uv = obj.data.uv_layers.new()
    for loop in obj.data.loops:
        u, v, _ = obj.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (.5 + u / (96 * SCALE), .5 + v / (96 * SCALE))


def pilot_material(drive):
    lens = material(f"Tungsten glass at {drive:g}", "#50372b", .27, specular=.19)
    if drive == 0:
        return lens
    tree = lens.node_tree
    coords = tree.nodes.new("ShaderNodeTexCoord")
    centred = tree.nodes.new("ShaderNodeVectorMath")
    centred.operation = "SUBTRACT"
    centred.inputs[1].default_value = (.47, .53, 0)
    tree.links.new(coords.outputs["Generated"], centred.inputs[0])
    flatten = tree.nodes.new("ShaderNodeVectorMath")
    flatten.operation = "MULTIPLY"
    flatten.inputs[1].default_value = (1, 1, 0)
    tree.links.new(centred.outputs[0], flatten.inputs[0])
    radius = tree.nodes.new("ShaderNodeVectorMath")
    radius.operation = "LENGTH"
    tree.links.new(flatten.outputs[0], radius.inputs[0])
    filament = tree.nodes.new("ShaderNodeValToRGB")
    filament.color_ramp.elements[0].color = studio_rig.hex_to_lin("#ffefab")
    filament.color_ramp.elements.new(.16).color = studio_rig.hex_to_lin("#ffb81a")
    filament.color_ramp.elements.new(.36).color = studio_rig.hex_to_lin("#ce6c08")
    filament.color_ramp.elements.new(.50).color = studio_rig.hex_to_lin("#481709")
    filament.color_ramp.elements[-1].color = (0, 0, 0, 1)
    tree.links.new(radius.outputs["Value"], filament.inputs[0])
    bsdf = tree.nodes.get("Principled BSDF")
    tree.links.new(filament.outputs[0], bsdf.inputs["Emission Color"])
    # A sampled emitter provides local spill. The microscopic lens pattern is
    # visible to the camera without acting as a second, noisy light source.
    paths = tree.nodes.new("ShaderNodeLightPath")
    intensity = tree.nodes.new("ShaderNodeMath")
    intensity.operation = "MULTIPLY"
    intensity.inputs[1].default_value = .72 * drive
    tree.links.new(paths.outputs["Is Camera Ray"], intensity.inputs[0])
    tree.links.new(intensity.outputs[0], bsdf.inputs["Emission Strength"])
    return lens


def pilot(parts, mats, name, x, y, radius, drive, mounted=0, live=True, spill=True):
    disk(name + ".dark socket", x, y, radius, .0028, mounted + .0027, mats["socket"])
    if not live:
        return
    factor = radius * SCALE * .82 / .0044
    parts.place("lamp", name, (x, y), (factor, factor, 1), lens=mats[drive],
                height=mounted + .0019)
    if drive and spill:
        data = bpy.data.lights.new(name + ".spill", "POINT")
        data.energy = .008 * drive
        data.color = (1, .48, .055)
        data.shadow_soft_size = .0045
        # The small source lights the socket and enamel. The surrounding
        # polished metal takes its highlights from the broad studio rig.
        data.specular_factor = 0
        obj = bpy.data.objects.new(data.name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = point(x, y, mounted + .0085)


def controls(parts, mats, font, rows, stock_art, live):
    for c in rows:
        if c["surface"] != "upper":
            continue
        identifier, name, kind = c["id"], c["element"], c["kind"]
        x, y = c["pos"]
        left, top, right, bottom = c["hit"]
        width, height = right - left, bottom - top
        if identifier.startswith("pilot.stage"):
            # The black sockets shield the conduit. Light reads in the dome
            # without projecting a tiny emitter onto the polished stamping.
            pilot(parts, mats, name, x, y, 19, 3.8, mounted=.0036, live=live, spill=False)
            continue
        if kind == "meter":
            meter(c, mats, live)
        elif identifier == "quality_indicator":
            disk(name + ".well", x, y, 47, .0038, .0045, mats["socket"])
            if live:
                quality_window(name, x, y, stock_art / "quality-hi.png")
        elif live:
            if kind in {"knob", "selector"}:
                factor = min(width, height) * SCALE * .75 / .0216
                parts.place("knob", name, (x, y), (factor, factor, .8), angle=.55)
            elif kind == "jack":
                disk(name + ".well", x, y, 10, .0004, .00048, mats["socket"])
                parts.place("jack", name, (x, y), (1.27, 1.27, 1))
            elif kind == "lamp":
                pilot(parts, mats, name, x, y, 22, 2.0 if identifier == "power_lamp" else 0)
            elif identifier == "quality":
                # HI is the middle detent; keep the chrome bat on its mechanical axis.
                parts.place("toggle", name, (x, y), (1, 1, 1), neutral_toggle=True)
            elif kind == "button":
                rounded_box(name + ".seam", x, y, *KEY_RECESS, 5, .0011, .0014, mats["socket"])
                rounded_box(name, x, y, *KEY_CAP, 4, .0033, .003, mats["Body"])
            else:
                vertical = height > width
                w, h = (width, height) if vertical else (height, width)
                factors = (w * SCALE * .75 / .014, h * SCALE * .75 / .023, 1)
                parts.place("rocker", name, (x, y), factors, 0 if vertical else math.pi / 2)
        if kind != "button" or live:
            lx, ly, caption, size = legend(c)
            text(name + ".label", caption, lx, ly, size,
                 .00355 if kind == "button" else .0006,
                 mats["Index"] if kind == "button" else mats["Well"], font, face_ink=True)


def validate_control_anchors(scene, rows):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for row in rows:
        x, y = row["pos"]
        name = row["element"]
        hit, _, _, _, obj, _ = scene.ray_cast(depsgraph, Vector(point(x, y, .95)),
                                             Vector((0, 0, -1)))
        if not hit or not (obj.name == name or obj.name.startswith(name + ".")):
            raise RuntimeError(f"{row['id']} anchor falls on {obj.name if hit else 'empty space'}")
        # Stock key hit boxes include the adjacent note/direction sign. The
        # toggle includes LO, HI and ULTRA captions around its actual pivot.
        left, _, right, _ = row["hit"]
        if row["kind"] in {"button", "toggle"} and x != (left + right) / 2:
            print(f"{name}: drawn {obj.name} at ({x:g}, {y:g}); "
                  f"stock hit centre dx={(left + right) / 2 - x:+g}", flush=True)
    print(f"Camera rays hit all {len(rows)} declared upper anchors", flush=True)


def materials():
    mats = {
        "cream": material("Cream satin enamel", "#D4BF8C", .55, grain=.000028, specular=.035),
        "bay": material("Ivory legend fields", "#DFCCA0", .56, grain=.000023, specular=.025),
        "setup": material("Setup enamel", "#CCB688", .56, grain=.000023, specular=.025),
        "paper": material("Warm dial paper", "#DFC17D", .71, specular=.015),
        "teal": material("Teal stove enamel", "#07323A", .56, grain=.000024, specular=.012),
        "Body": material("Black-brown Bakelite", "#211E1B", .54, grain=.000012, specular=.065),
        "Index": material("Cream ink", "#FFF3CF", .64, specular=.025),
        "Trim": material("Chrome", "#ADADAB", .23, metal=1),
        "conduit": material("Polished chrome stamping", "#D9DADC", .19, metal=1),
        "rivets": material("Steel rivets", "#595A55", .29, metal=1),
        "Well": material("Dark ink and wells", "#171A1C", .65, specular=.025),
        "socket": material("Dark phenolic socket", "#100C0A", .64, specular=.028),
        "route": material("Feedback return ink", "#793529", .64, specular=.02),
        "divider": material("Etched divider", "#A89468", .58, specular=.02),
        "meter_red": material("Meter headroom ink", "#953524", .64, specular=.02),
    }
    for drive in (0, .55, 1.25, 2.0, 3.8):
        mats[drive] = pilot_material(drive)
    mats["Lens"] = mats[0]
    return mats


def studio(scene):
    studio_rig.setup_studio_lights(scene)
    scene.objects["KeySoftbox"].data.color = (1.0, .92, .78)
    scene.objects["FillSoftbox"].data.energy = 2.7
    # The world texture's normal is the ray direction. Generated coordinates
    # are undefined on a world shader and give the metal a flat environment.
    world = scene.world.node_tree
    coords = next(node for node in world.nodes if node.type == "TEX_COORD")
    separate = next(node for node in world.nodes if node.type == "SEPXYZ")
    world.links.new(coords.outputs["Normal"], separate.inputs[0])


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--stock-art", type=Path, required=True)
    parser.add_argument("--plate", type=Path, help="Also render a static face without live values.")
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
    upper = [row for row in stock + fixtures if row["surface"] == "upper"]
    controls(parts, mats, font, upper, args.stock_art, live=True)
    missing = [c["element"] for c in upper if scene.objects.get(c["element"]) is None]
    if missing:
        raise RuntimeError(f"Upper hero is missing scene elements: {missing}")
    print(f"{len(upper)} named upper scene elements", flush=True)
    parts.validate_positions()
    validate_control_anchors(scene, upper)
    studio(scene)
    width = args.width
    studio_rig.make_ortho_cam(scene, 0, 0, width, round(width * HEIGHT / WIDTH),
                              width / (WIDTH * SCALE))
    scene.render.filepath = str(args.output.resolve())
    print(f"{backend}, {width}px width, {args.samples} samples, all five route pilots lit", flush=True)
    bpy.ops.render.render(write_still=True)
    if args.plate:
        scene, _ = studio_rig.reset_scene(samples=args.samples)
        font = bpy.data.fonts.load(str(ROOT / "third_party/urw-gothic/URWGothic-Demi.otf"))
        mats = materials()
        face(mats, font)
        controls(Parts(args.parts, mats), mats, font, stock + fixtures, args.stock_art, live=False)
        studio(scene)
        studio_rig.make_ortho_cam(scene, 0, 0, width, round(width * HEIGHT / WIDTH),
                                  width / (WIDTH * SCALE))
        scene.render.filepath = str(args.plate.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
