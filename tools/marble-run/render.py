"""Build and photograph the Stage 1 concept with Blender 5.0.1 and Cycles."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import (
    CONTROLS, FOOTAGE_SIZE, H, OUT, PALETTE, PERCENT_SIZE, READOUTS, ROOT, SLIDERS, SPEC, W,
    dashed, dial_ticks, face_text, hardware, offset, percent, pointer_angle, polyline,
    switches_on, waves,
)

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
output = Path(args[0]) if args else OUT
draft = "--draft" in args
build_only = "--build-only" in args
use_cpu = "--cpu" in args
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = SPEC["scale_m_per_unit"]
FASTENERS = ((30, 29), (W-30, 29), (30, H-30), (W-30, H-30))
TRACK_DEPTH = 8.3


def world(x, y, z):
    return ((x-W/2)*S, (H/2-y)*S, z*S)


def srgb(color):
    s = [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(v/12.92 if v < 0.04045 else ((v+0.055)/1.055)**2.4 for v in s) + (1,)


def material(name, color, roughness, metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = srgb(color)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    return mat, shader


def ramp(mat, factor, stops):
    node = mat.node_tree.nodes.new("ShaderNodeValToRGB")
    elements = node.color_ramp.elements
    for i, (value, color) in enumerate(stops):
        point = elements[i] if i < 2 else elements.new(value)
        point.position = value
        point.color = srgb(color) if isinstance(color, str) else (color, color, color, 1)
    mat.node_tree.links.new(factor, node.inputs[0])
    return node.outputs["Color"]


def noise(mat, stretch, scale, detail=2):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    geo = nodes.new("ShaderNodeNewGeometry")
    mult = nodes.new("ShaderNodeVectorMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = stretch
    links.new(geo.outputs["Position"], mult.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = scale
    grain.inputs["Detail"].default_value = detail
    links.new(mult.outputs["Vector"], grain.inputs["Vector"])
    return grain.outputs["Fac"]


def bump(mat, shader, texture, strength, depth):
    node = mat.node_tree.nodes.new("ShaderNodeBump")
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = depth
    mat.node_tree.links.new(texture, node.inputs["Height"])
    mat.node_tree.links.new(node.outputs["Normal"], shader.inputs["Normal"])


def textured(name, colors, roughness, metal, scale, stretch=(1, 1, 1), depth=0.000025):
    mat, shader = material(name, colors[1], roughness, metal)
    texture = noise(mat, stretch, scale)
    col = ramp(mat, texture, [(0.16, colors[0]), (0.52, colors[1]), (0.86, colors[2])])
    mat.node_tree.links.new(col, shader.inputs["Base Color"])
    bump(mat, shader, texture, 0.24, depth)
    return mat


def painted_beech():
    mat, shader = material("Ivory enamel over open-pore beech", PALETTE["ivory"], .60)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links

    def math_socket(op, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = op
        for value, inlet in zip((a, b), node.inputs):
            if isinstance(value, (int, float)):
                inlet.default_value = value
            else:
                links.new(value, inlet)
        return node.outputs[0]

    grain = noise(mat, (.83, 7.5, 6.2), 280, 3)
    flecks = noise(mat, (2.0, 14, 5), 950, 2)
    texture = math_socket("ADD", math_socket("MULTIPLY", grain, .72),
                          math_socket("MULTIPLY", flecks, .28))
    paint = ramp(mat, texture, [(.27, "#A98A57"), (.43, "#CFB180"),
                                 (.56, "#E0CAA1"), (.72, "#EAD8B3")])
    timber = ramp(mat, texture, [(0.24, "#70462C"), (.42, "#95643E"),
                                  (.58, "#BE935E"), (.82, "#CEAE7A")])
    geo = nodes.new("ShaderNodeNewGeometry")
    position = geo.outputs["Position"]
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(position, separate.inputs["Vector"])
    dx = math_socket("SUBTRACT", W*S/2, math_socket("ABSOLUTE", separate.outputs["X"], 0))
    dy = math_socket("SUBTRACT", H*S/2, math_socket("ABSOLUTE", separate.outputs["Y"], 0))
    edge = math_socket("MINIMUM", dx, dy)
    chips = noise(mat, (1, 1, 2), 940, 3)
    slow_wear = noise(mat, (1.3, 1.8, 2), 45, 2)
    interrupted = math_socket("ADD", edge, math_socket("ADD",
        math_socket("MULTIPLY", chips, .0045), math_socket("MULTIPLY", slow_wear, .014)))
    rub = ramp(mat, math_socket("MULTIPLY", interrupted, 80),
               [(.55, .90), (.72, .52), (.89, 0.0)])

    # Screw heads and commonly handled controls leave small, irregular rubbed patches.
    wear = rub
    for x, y, radius, amount in [(*point, 17, .86) for point in FASTENERS] + [
        (101, 176, 35, .42), (995, 351, 36, .42), (1558, 351, 34, .37),
    ]:
        dist = nodes.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        dist.inputs[1].default_value = world(x, y, 0)
        links.new(position, dist.inputs[0])
        disturbed = math_socket("ADD", dist.outputs["Value"],
                                math_socket("MULTIPLY", chips, 9*S))
        radius_factor = math_socket("DIVIDE", disturbed, radius*S)
        local = ramp(mat, radius_factor, [(.5, amount), (1.55, 0.0)])
        wear = math_socket("MAXIMUM", wear, local)

    mix = nodes.new("ShaderNodeMixRGB")
    for output, inlet in zip((wear, paint, timber), mix.inputs):
        links.new(output, inlet)
    links.new(mix.outputs[0], shader.inputs["Base Color"])
    rough = ramp(mat, texture, [(.18, .47), (.85, .70)])
    links.new(rough, shader.inputs["Roughness"])
    shader.inputs["Specular IOR Level"].default_value = .27
    bump(mat, shader, texture, .38, .000075)
    return mat


wood = painted_beech()
red = textured("Vermilion enamel over machined aluminum", ("#4D1B14", "#64251D", "#7A3028"),
               .50, .025, 2700, depth=.000017)
rocker_red = textured("Burnished vermilion rocker enamel", ("#541B15", "#69251C", "#843329"),
                      .54, .09, 1900, (1.1, 4.8, 2), .000038)
skirt = textured("Oxide-red anodized skirt", ("#54271C", "#743325", "#A04A34"),
                 .49, .38, 2400)
blue = textured("Cobalt baked enamel", ("#1C3280", "#234BA6", "#315DB3"), .43, .25, 1700)
blue_lip = textured("Cobalt track shoulders", ("#243F82", "#3158A0", "#5879BE"),
                    .38, .37, 3650)
blue_inside = textured("Cobalt groove / polished by use", ("#122955", "#18366D", "#274A86"),
                       .36, .40, 2600, (0.8, 4, 1))
silver = textured("Scotch-brite nickel steel", ("#82817D", "#AFB5B5", "#CDCFCA"),
                  .39, .76, 2000, (0.55, 5.8, 1.5), .000012)
black, _ = material("Dark steel recess", PALETTE["steel"], .5, .45)
ink, ink_shader = material("Blue-black screen ink", "#101A26", .72)
ink_shader.inputs["Specular IOR Level"].default_value = .06
for enamel in (red, rocker_red):
    enamel.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = .06
rule_ink, _ = material("Muted warm divider ink", "#9D947E", .77)
warm_white, _ = material("Ivory marking enamel", "#EEE4C9", .54)
display, display_shader = material("Smoked readout glass", "#122233", .41, .08)
display_shader.inputs["Specular IOR Level"].default_value = .21
amber, _ = material("Dark amber lens", "#773016", .28, .1)
amber_on, lamp_shader = material("Warm power indicator glass", "#D5862A", .23, .13)
lamp_shader.inputs["Emission Color"].default_value = srgb("#EF871E")
lamp_shader.inputs["Emission Strength"].default_value = .35
ball_steel, sphere_shader = material("Burnished bearing steel", "#BAC3C8", .17, 1.0)
bump(ball_steel, sphere_shader, noise(ball_steel, (.8, 5, 3), 4100), .12, .000009)
floor, _ = material("Warm grey photography sweep", "#777C82", .75)


def bevel(obj, width, segments=3):
    mod = obj.modifiers.new("Rounded machining edges", "BEVEL")
    mod.width = width*S
    mod.segments = segments
    norm = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    norm.keep_sharp = True
    return obj


def box(name, x, y, z, w, h, thickness, mat, edge=1.3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=world(x, y, z+thickness/2))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = Vector((w*S, h*S, thickness*S))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if edge:
        bevel(obj, edge, 5 if edge > 3 else 3)
    return obj


def mesh(name, vertices, faces, mats, indices=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    for mat in mats:
        data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for i, polygon in enumerate(data.polygons):
        if indices is not None:
            polygon.material_index = indices[i]
        polygon.use_smooth = smooth
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    return obj


def turn(name, x, y, profile, mat, phase=0, flutes=30):
    """Lathe with a fluted radial profile and flat end caps."""
    n = 180
    verts = []
    for r, z, flute in profile:
        for i in range(n):
            a = i*math.tau/n
            radius = r*(1-flute*(.5+.5*math.cos(flutes*(a-phase)))**2)
            verts.append(world(x + math.cos(a)*radius, y - math.sin(a)*radius, z))
    faces = [tuple(range(n-1, -1, -1))]
    for row in range(len(profile)-1):
        lo, hi = row*n, (row+1)*n
        for i in range(n):
            j = (i+1) % n
            faces.append((lo+i, lo+j, hi+j, hi+i))
    last = (len(profile)-1)*n
    faces.append(tuple(range(last, last+n)))
    obj = mesh(name, verts, faces, [mat], smooth=True)
    obj.data.polygons[0].use_smooth = False
    obj.data.polygons[-1].use_smooth = False
    return obj


font_dir = ROOT / "third_party/tex-gyre-adventor"
regular = bpy.data.fonts.load(str(font_dir / "texgyreadventor-regular.otf"))
bold = bpy.data.fonts.load(str(font_dir / "texgyreadventor-bold.otf"))
lettering = []


def text(body, x, y, z, size, mat=ink, align="center", font=None):
    data = bpy.data.curves.new(body, "FONT")
    data.body = body
    data.font = font or bold
    data.align_x = align.upper()
    data.align_y = "CENTER"
    data.size = size*1.49*S
    obj = bpy.data.objects.new(body, data)
    bpy.context.collection.objects.link(obj)
    obj.location = world(x, y, z)
    data.materials.append(mat)
    lettering.append((obj, align))
    return obj


def stroke(name, points, z, radius, mat):
    points = [p for i, p in enumerate(points) if i == 0 or p != points[i-1]]
    if len(points) < 2:
        return
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius*S
    data.bevel_resolution = 2
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(len(points)-1)
    for knot, (x, y) in zip(spline.points, points):
        knot.co = (*world(x, y, z), 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)


def sphere(name, x, y, z, radius, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=radius*S,
                                          location=world(x, y, z))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def screw(x, y, z, radius=6):
    turn("Slotted steel fastener", x, y, [(radius, z, 0), (radius, z+.8, 0),
         (.86*radius, z+1.4, 0), (.74*radius, z+1.5, 0)], silver)
    angle = (x+y) % 150
    stroke("Dark screw slot", [offset(x, y, radius*.66, angle+180),
                              offset(x, y, radius*.66, angle)], z+1.54, .52, black)


def knob(control):
    x, y = control["pos"]
    r = hardware(control)[0]/2
    a = pointer_angle(control)
    name = control["element"]
    turn(name, x, y, [(r*.58, -.12, 0), (r*.62, 1, 0), (r*.93, 2, 0),
         (r, 3.5, 0), (r, 5.0, 0), (r*.97, 6.0, 0), (r*.84, 7, 0),
         (r*.73, 8, 0)], skirt)
    turn(f"{name}.Fluted grip", x, y, [(r*.72, 6.9, 0), (r*.76, 8.7, .017),
         (r*.74, 10.2, .052), (r*.70, 24.4, .058), (r*.69, 27.2, .03),
         (r*.64, 28.4, 0), (r*.54, 28.7, 0), (r*.51, 28.0, 0),
         (r*.47, 24.9, 0), (r*.41, 24.75, 0)], red, math.radians(a))
    stroke(f"{name}.Witness", [offset(x, y, r*.25, a),
                              offset(x, y, r*.45, a)], 24.9, 1.15, warm_white)
    if control["kind"] == "knob":
        for start, end in dial_ticks(control):
            stroke("Printed dial tick", [start, end], .06, .74, ink)
    for lx, ly, mark in waves(control):
        if isinstance(mark, str):
            text(mark, lx, ly, .06, FOOTAGE_SIZE)
        else:
            stroke("Waveform legend", mark, .06, .61, ink)


def rocker(control):
    x, y = control["pos"]
    w, h = hardware(control)
    name = control["element"]
    length, width = max(w, h), min(w, h)
    vertical = h > w
    on = switches_on(control)
    direction = 1 if on else -1

    box(name, x, y, -.2, w, h, 3.7, silver, 1.1)
    box(f"{name}.Deep pivot well", x, y, 3.45, w-3, h-3, .7, black, .3)

    def position(u, v, z):
        return world(x+v if vertical else x+u, y-u if vertical else y+v, z)

    # The two sloping treads meet at the raised pivot. One end sinks into the well.
    half = length/2-5
    edge = width/2-4
    sections = [(-half, 8+5*direction), (-half*.79, 9+5*direction),
                (0, 14), (half*.79, 9-5*direction), (half, 8-5*direction)]
    vertices = []
    for u, z in sections:
        vertices.extend([position(u, -edge, z-3), position(u, -edge, z),
                         position(u, edge, z), position(u, edge, z-3)])
    faces = [(0, 3, 2, 1)]
    for i in range(len(sections)-1):
        for j in range(4):
            faces.append((4*i+j, 4*i+(j+1)%4, 4*(i+1)+(j+1)%4, 4*(i+1)+j))
    faces.append(tuple(range(len(vertices)-4, len(vertices))))
    cap = mesh(f"{name}.Hinged enamel rocker", vertices, faces, [rocker_red])
    bevel(cap, .83)

    # Hinge pin ends sit at the centre of the cradle. A selected tread has an ivory inlay.
    for side in (-1, 1):
        wx, wy, _ = position(0, side*(width/2-2.5), 0)
        turn(f"{name}.Pivot pin", wx/S+W/2, H/2-wy/S,
             [(1.7, 3.6, 0), (1.7, 6.3, 0), (1.25, 6.8, 0)], silver)
    marks = ("W", "P") if control["id"] == "noise_type" else ("O", "I")
    for sign, mark in zip((-1, 1), marks):
        u = .64*half*sign
        z = 14 + ((9-5*direction*sign)-14)*.64/.79
        wx, wy, _ = position(u, 0, z)
        cx, cy = wx/S+W/2, H/2-wy/S
        selected = sign == direction
        if selected:
            turn(f"{name}.Selected tread inlay", cx, cy, [(5.7, z-1.1, 0),
                 (5.7, z+1.7, 0), (5.3, z+2.0, 0)], black)
        text(mark, cx, cy, z+(2.05 if selected else 1.5), 10,
             warm_white)


def wheel(control):
    x, y = control["pos"]
    w, h = hardware(control)
    name = control["element"]
    box(name, x, y, -.22, w, h, 3.2, silver, 1.4)
    box(f"{name}.Well", x, y, 2.8, w-5, h-6, 1.8, black, .7)
    vertices, faces = [], []
    radius = 55
    steps = 64
    for i in range(steps+1):
        a = math.radians(-52 + 104*i/steps)
        rad = radius + 0.85*math.cos(76*a)
        for side in (-1, 1):
            vertices.append(world(x+side*15, y+rad*math.sin(a), -29+rad*math.cos(a)))
        if i < steps:
            faces.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    sides = [tuple(range(0, 2*steps+2, 2)), tuple(range(1, 2*steps+2, 2))]
    faces.extend([*sides, (0, 1, 2*steps+1, 2*steps)])
    mesh(f"{name}.Ridged drum", vertices, faces, [blue_inside], smooth=True)
    if control["id"] == "pitch_wheel":
        stroke("Pitch centre witness", [(x-11, y), (x+11, y)], 26.9, .65, warm_white)
    else:
        sphere("Modulation witness", x, y-22, 21.7, 1.7, warm_white)


def draw_control(control):
    x, y = control["pos"]
    w, h = hardware(control)
    name = control["element"]
    kind = control["kind"]
    ident = control["id"]
    if kind in ("knob", "selector"):
        knob(control)
    elif kind == "rocker":
        rocker(control)
    elif kind == "wheel":
        wheel(control)
    elif kind == "lamp":
        turn(name, x, y, [(13, 0, 0), (13, 2.1, 0), (11.8, 3, 0), (9, 3, 0)], silver)
        turn(f"{name}.Dark retainer", x, y, [(9.8, 2.8, 0), (9.8, 3.7, 0), (7.6, 4, 0)], black)
        lens = sphere(f"{name}.Domed glass", x, y, 4, 7.6, amber_on if ident == "power_lamp" else amber)
        lens.scale.z = .62
    elif kind == "plate":
        box(name, x, y, 0, w, h, 3.7, blue, 1.5)
        box(f"{name}.Ivory insert", x, y, 3.62, w-5, h-5, 1.1, warm_white, .5)
        screw(x-w/2+13, y, 4.71, 4)
        screw(x+w/2-13, y, 4.71, 4)
    elif kind == "button":
        box(name, x, y, 0, w, h, 2.4, black)
        box(f"{name}.Stainless guide", x, y, 2.15, w-2, h-2, 2.7, silver, 1.0)
        box(f"{name}.Shadow well", x, y, 4.7, w-4, h-4, .4, black, .15)
        travel = 7 if ident == "voices_down" else 3.5
        box(f"{name}.Key stem", x, y, 4.8, w-9, h-9, travel, blue_inside, .85)
        box(f"{name}.Bevelled key crown", x, y, 4.6+travel, w-7, h-7, 2.5, blue, 1.1)
    elif kind == "slider":
        box(name, x, y, -.17, w, h, 2.1, silver, .9)
        box(f"{name}.Travel slot", x, y, 1.77, w-4, 5.0, .55, black, .23)
        tx = x+(w-14)*(SLIDERS[ident]-.5)
        box(f"{name}.Thumb", tx, y, 1.95, 14, 22, 9.0, red, 1.5)
        stroke("Slider witness", [(tx, y-7), (tx, y+7)], 11.0, .65, warm_white)
        value, px, py = percent(control)
        text(value, px, py, .06, PERCENT_SIZE)
    elif kind == "display":
        box(name, x, y, 0, w, h, 2.4, black, 1.12)
        box(f"{name}.Glass", x, y, 2.35, w-4, h-4, 1.45, display, .68)
        value, size = READOUTS[ident]
        text(value, x, y, 3.82, size, warm_white, font=regular)
    elif kind == "grip":
        # One hit with three burnished diagonal grooves.
        box(name, x, y, 0, 28, 28, 1.8, warm_white, .85)
        for a in (10, 17, 24):
            stroke("Grip milling", [(x+11-a, y+11), (x+11, y+11-a)], 1.86, .69, black)
    elif kind != "overlay":
        raise ValueError(f"Unknown control kind {kind}")


# One continuous painted cabinet, including the voice strip.
cabinet = box("Painted beech cabinet", W/2, H/2, -65, W, H, 65, wood, 15)
for modifier in list(cabinet.modifiers):
    bpy.ops.object.modifier_apply(modifier=modifier.name)
track = json.loads((output / "track-mesh.json").read_text())
pocket = track["pocket"]
tool = mesh("Cobalt channel milling tool", [world(*v) for v in pocket["vertices"]],
            pocket["faces"], [])
cut = cabinet.modifiers.new("Routed cobalt channel pocket", "BOOLEAN")
cut.operation, cut.object = "DIFFERENCE", tool
bpy.context.view_layer.objects.active = cabinet
bpy.ops.object.modifier_apply(modifier=cut.name)
bpy.data.objects.remove(tool, do_unlink=True)
box("Sweep", W/2, H/2, -69, 8000, 8000, 3.9, floor, 0)
for x, y in FASTENERS:
    screw(x, y, 0, 7.7)

mesh("Recessed cobalt channel", [world(x, y, z-TRACK_DEPTH) for x, y, z in track["vertices"]],
     track["faces"], [blue, blue_lip, blue_inside], track["materials"])
for x, y in SPEC["filter_brackets"]:
    # Two machined cheeks hold the track at each end of the filter bend.
    for sign in (-1, 1):
        box("Filter clamp", x, y+sign*15.4, 0, 13.2, 12.5, 4.5, silver, 1.7)
        screw(x, y+sign*18, 4.4, 3.5)
bx, by = SPEC["ball"]
turn("Output ball seat", bx, by, [(17.5, .16, 0), (17.5, 2.5, 0),
     (16.6, 3.4, 0), (12.0, 3.4, 0)], blue_inside)
sphere("Output bearing ball", bx, by, 19.7-TRACK_DEPTH, 14.5, ball_steel)

for rule in SPEC["rules"]:
    stroke("Panel rule", rule, .032, .49, rule_ink)
for group in (SPEC["feeds"], SPEC["feedback"]):
    for route in group:
        for points in dashed(polyline(route)):
            stroke("Printed signal path", points, .041, .68, blue_inside)
stroke("Mixer auxiliary feed arrow", SPEC["feed_arrow"], .052, .72, blue_inside)
stroke("Feedback arrow", SPEC["return_arrow"], .052, .72, blue_inside)
for x, y in SPEC["arrows"]:
    stroke("Direction of audio", [(x-4, y-3), (x, y), (x-4, y+3)], 3.78-TRACK_DEPTH, .61, warm_white)

for control in CONTROLS:
    draw_control(control)
for label, x, y, size, align in face_text():
    z, mat = .044, ink
    if label in ("CA-72", "IDLE FOUNDRY"):
        z = 4.76
    elif label in ("−", "+"):
        z, mat = (14.15 if label == "−" else 10.65), warm_white
    text(label, x, y, z, size, mat, align)

# Centre the actual glyph bounds, including punctuation and descenders.
bpy.context.view_layer.update()
for obj, align in lettering:
    corners = obj.bound_box
    ys = [corner[1] for corner in corners]
    obj.location.y -= (min(ys) + max(ys))/2
    if align == "center":
        xs = [corner[0] for corner in corners]
        obj.location.x -= (min(xs) + max(xs))/2

missing = [entry["element"] for entry in CONTROLS
           if entry["surface"] != "overlay" and bpy.data.objects.get(entry["element"]) is None]
assert not missing, f"Missing concept geometry: {missing}"
print(f"Scene geometry witnessed for {len(CONTROLS)-1} physical/draw elements; tooltip in proof", flush=True)


def studio():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    world_data = bpy.data.worlds.new("Bright neutral room")
    scene.world = world_data
    world_data.use_nodes = True
    background = world_data.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.75, .71, .65, 1)
    background.inputs["Strength"].default_value = .24
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.69

    def softbox(name, xyz, target, power, width, height, color):
        data = bpy.data.lights.new(name, "AREA")
        data.shape = "RECTANGLE"
        data.size, data.size_y, data.energy, data.color = width, height, power, color
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        obj.location = xyz
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()

    softbox("Warm softbox", (-.23, -.16, .36), (-.055, 0, 0), 7.0, .33, .21, (1, .95, .87))
    softbox("Cool overhead fill", (.24, -.02, .36), (.12, 0, 0), 6.1, .43, .32, (1, .97, .92))
    softbox("Long edge reflection", (-.05, .34, .19), (0, 0, 0), 2.8, .52, .12, (1, .97, .90))

    if not (build_only or use_cpu):
        cycles = bpy.context.preferences.addons["cycles"].preferences
        cycles.compute_device_type = "OPTIX"
        cycles.refresh_devices()
        gpu = [device for device in cycles.devices if device.type == "OPTIX"]
        assert gpu, "No Cycles OptiX device available on the render host"
        for device in cycles.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU"
    scene.cycles.samples = 14 if draft else 24
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .035
    scene.cycles.max_bounces = 6
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 12 if use_cpu else 4
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    return scene


scene = studio()


def camera(name, eye, aim, span):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = span
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = eye
    obj.rotation_euler = (Vector(aim)-obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


front = camera("Orthographic face", (0, 0, 1.0), (0, 0, 0), .609)
angle = camera("Angled hero", (.131, -.420, .625), (0, 0, -.008), .654)

if not draft:
    scene.camera = front
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "marble-run.blend"))
if build_only:
    sys.exit(0)
for name, view, w, h in (("hero", front, 3840, 1810), ("hero-angled", angle, 3840, 2440)):
    scene.camera = view
    scene.render.resolution_x = w//2 if draft else w
    scene.render.resolution_y = h//2 if draft else h
    scene.render.filepath = str(output / f"{name}{'-draft' if draft else ''}.png")
    bpy.ops.render.render(write_still=True)
