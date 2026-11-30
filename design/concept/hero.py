#!/usr/bin/env python3
"""Render the Streamline Broadcast concept and physical state specimens in Cycles."""

from math import atan, cos, pi, radians, sin
import json
from pathlib import Path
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
DRAW_WIDTH, DRAW_HEIGHT = 3108, 1775
SCALE = 0.680 / DRAW_WIDTH
RAIL_Y = 925
LOWER_EDGE = 1768
MACRO_WELL = (18, 1057, 360, LOWER_EDGE, 28)
WIDTH = 3840
HEIGHT = round(WIDTH * DRAW_HEIGHT / DRAW_WIDTH)
SVG = "{http://www.w3.org/2000/svg}"
SCENE_MAP = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
RECIPES = tomllib.loads((ROOT / "design/materials.toml").read_text())
KEYS = ET.parse(ROOT / "design/drawings/keys.svg").getroot()
BY_ID = {entry["id"]: entry for entry in SCENE_MAP}
CABINET_ONLY = "--native-cabinet-only" in sys.argv


def world(x, y, z=0.0):
    return ((x - DRAW_WIDTH / 2) * SCALE, (DRAW_HEIGHT / 2 - y) * SCALE, z)


def finish(name, tone, roughness, metal=0.0, *, grain=None, bump=0.0, transmission=0.0, specular=.32):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    graph = mat.node_tree
    shader = graph.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = hex_to_lin(tone)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Specular IOR Level"].default_value = specular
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


def block(name, x, y, w, h, depth, z, material, radius=0.00045):
    return beveled_box(name, (w * SCALE, h * SCALE, depth), world(x, y, z), material, radius, 3)


def turned(name, x, y, profile, material, segments=48, *, closed=False):
    obj = lathe(name, [(r * SCALE, z) for r, z in profile], material, segments=segments, closed=closed)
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


def cubic(start, control_1, control_2, end, steps=40):
    a, b, c, d = map(Vector, (start, control_1, control_2, end))
    for n in range(steps + 1):
        t = n / steps
        yield tuple((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t*t*t*d)


def rib(name, coordinates, width, *, material=None, z=None):
    # The ribs are almost flush. Their rounded bevel emerges from the face.
    return tube(name, [(x, y, z if z is not None else -.00042)
                       for x, y in coordinates], width / 2, material or nickel)


def moulding(name, x, y, width, height, radius, profile, material):
    """Closed rounded-rectangle rings with a curved shoulder in Z."""
    rings = []
    steps = 20
    for inset, z in profile:
        h = height / 2 - inset
        w = width / 2 - inset
        r = radius - inset
        corners = [(w-r, h-r), (-w+r, h-r), (-w+r, -h+r), (w-r, -h+r)]
        ring = []
        for quarter, (cx, cy) in enumerate(corners):
            for j in range(steps + 1):
                angle = (quarter + j/steps) * pi / 2
                ring.append(world(x+cx+r*cos(angle), y+cy+r*sin(angle), z))
        rings.append(ring)
    side = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    last = side * (len(rings)-1)
    faces = [tuple(reversed(range(side))), tuple(range(last,last+side))]
    for k in range(0,last,side):
        for i in range(side):
            j = (i+1) % side
            faces.append((k+i,k+j,k+j+side,k+i+side))
    obj = mesh_object(name, vertices, faces, material)
    for face in obj.data.polygons[2:]:
        face.use_smooth = True
    return obj


def draw_stationary():
    moulding("Burgundy Bakelite rolled shoulders",1554,887.5,3108,1775,110,
             [(0,-.023),(0,-.017),(4,-.011),(13,-.006),(23,-.0023),
              (33,-.0012),(43,-.0008)], shell)
    moulding("Upper phenolic face",1554,473,3019,887,51,
             [(0,-.004),(0,-.00055),(3,0)], face)
    moulding("Lower phenolic face",1554,(1058+LOWER_EDGE)/2,3019,LOWER_EDGE-1058,49,
             [(0,-.004),(0,-.00055),(3,0)], face)
    # Nickel terminates the upper fascia. The lower well has a plain rolled
    # phenolic return so that the shared stock footer sits on one printing plane.
    rib("upper continuous nickel sill",[(58,916),(3050,916)],7, z=.00015)
    block("preset cross rail",1554,979,3020,100,.005,-.0012,rail,.0019)
    moulding("Left hand well",190,(1057+LOWER_EDGE)/2,302,LOWER_EDGE-1057,32,
             [(0,-.0012),(0,.00005),(3,.00021)],rail)
    moulding("Quality recess",2716,692,265,275,23,
             [(0,-.0012),(0,.000015),(2,.00019)],rail)
    for x in (98,3010):
        # The lower fasteners mount from underneath the casting.
        for y in (60,890):
            turned("nickel screw",x,y,[(0,.0013),(8,.0013),(8,.0021),(6,.0026),(0,.0026)],nickel,36)
            rib("screw slot",[(x-5,y+3),(x+5,y-3)],1.8,material=dark,z=.00262)
    for i, y in enumerate((225,410,595),1):
        rib(f"oscillator inlet {i}",[(51,y),(134,y)],8,z=.0002)
        start = (1318 - 8*i,y)
        merge = list(cubic(start,(1394+19*i,y),(1374+21*i,123),(1500,123)))
        rib(f"oscillator branch {i}",[(1277,y),*merge],9,z=.0002)
        block(f"oscillator lane marker {i}",82,y,87,43,.0011,.00061,rail,.00048)
    for index, name in enumerate(("noise_on","ext_on"),1):
        x,y = BY_ID[name]["pos"]
        start = (x+60,y)
        curve = cubic(start,(1460+12*index,y),(1448+17*index,123),(1504,123),55)
        rib(f"{name} into mixer sum",curve,7,material=muted_nickel,z=.00022)
    # Broad, low nickel molding. The flat upper face catches the same studio as
    # the feeder ribs while leaving the source dial marks below it.
    moulding("Main mixer-filter-amplifier-output rib",2263,123,1532,23,11,
             [(0,0),(0,.0009),(1,.00175),(3,.00240)], nickel)
    for x in (1538,2160,2530,2998):
        rib("direction stamp",[(x-6,118),(x+3,123),(x-6,128)],2.5,material=dark,z=.00237)
    for x0,x1,y in ((1535,2124,644),(2179,2546,351)):
        rib("envelope rule",[(x0,y),(x1,y)],2.0,material=muted_nickel,z=.00013)
    for i in range(3):
        x = 3050 + i*12
        rib("expanded grip notch",[(x,1748),(x+15,1733)],3,z=.00134)


def window(name, x, y, w, h):
    block(name + ".bezel", x, y, w+6, h+6, .0024, .00045, nickel, .00062)
    return block(name, x, y, w, h, .0017, .0012, smoked_glass, .00036)


def control_layers(name, x, y, w, h, kind):
    """Seat physical controls at the face. Return the parts that move with the gesture."""
    if kind in {"knob", "selector"}:
        selector = kind == "selector"
        radius = min(w, h) * (.393 if selector else .401)
        top = radius * (.73 if selector else .66)
        grip = lambda angle: radius * (.88 + .046 * cos(18*angle))
        body = lathe(name, [
            (0,.0002),(radius*SCALE,.0002),(radius*SCALE,.0011),
            (lambda a: grip(a)*SCALE,.002), (lambda a: grip(a)*SCALE,.0063),
            (top*SCALE,.0079), (0,.0079),
        ], dark, segments=72)
        body.location = world(x,y)
        disk = turned(name + ".crown", x, y, [(0,.00791),(top,.00791),(top,.0082),
                      (top-1.8,.00865),(0,.00865)], phenolic_cap, 64)
        angle = radians(-50.25 if selector else -31 + (sum(map(ord, name)) % 14)*4)
        indicator = block(name + ".ivory_index", x+(top-6)*sin(angle), y-(top-6)*cos(angle),
                          4.5, 11.0, .00038, .00871, cream, .00012)
        indicator.rotation_euler.z = -angle
        bpy.context.view_layer.update()
        for follower in (disk, indicator):
            follower.parent = body
            follower.matrix_parent_inverse = body.matrix_world.inverted()
        return body, disk, indicator
    if kind in {"switch", "button", "toggle", "tab"}:
        if kind == "toggle":
            turned(name + ".base", x, y, [(0,0),(20,0),(20,.0016),(17,.0021),(0,.0021)], nickel, 48)
            handle = turned(name, x, y, [(0,.0006),(9,.0006),(9,.0017),(6,.0036),(5,.0116),(0,.013)],
                            nickel, 44)
            handle.rotation_euler.x = radians(14)
            return (handle,)
        vertical = h > w
        if name.endswith("_timed") or name.endswith("_shape_mod"):
            w, h = 60, 24
            vertical = False
        elif name.startswith("lfo") and name.endswith("_on"):
            # The source hit includes the adjacent title. The physical cap
            # sits at its own centre and remains the size of a short key.
            w, h = 46, 24
        elif name.startswith("lfo") and name.endswith("_polarity"):
            w, h = 80, 28
        else:
            w, h = max(20,w-8), max(17,h-8)
        block(name + ".cap well", x, y, w+4, h+4, .0019, .00012, rail, .00042)
        body = block(name, x, y, w-5, h-5, .0030, .00222,
                     ivory_key if name in {"main_output", "power"} else phenolic_cap, .00065)
        if kind == "switch":
            body.rotation_euler.x = radians(6) if vertical else 0
            body.rotation_euler.y = 0 if vertical else radians(6)
        return (body,)
    if kind == "jack":
        passive = name in {"glide_jack", "decay_jack"}
        r = min(w,h)*(.5 if passive else .35)
        if passive:
            turned(name+".nut",x,y,[(r*.76,0),(r,0),(r,.00066),(r*.91,.0012),
                   (r*.76,.0012)], socket_nickel,6,closed=True)
            r *= .69
        turned(name + ".bezel", x, y, [(r*.45,0),(r,0),(r,.0012),(r*.83,.0021),
               (r*.45,.0021)], socket_nickel if passive else muted_nickel if name=="phones" else nickel, 48, closed=True)
        return (turned(name, x, y, [(0,-.00015),(r*.47,-.00015),(r*.47,.00032),(0,.00032)], rail),)
    if kind == "lamp":
        if name == "quality_indicator":
            return (window(name, x, y, 90, 73),)
        r = min(24,min(w,h)*.40)
        turned(name + ".bezel", x, y, [(0,0),(r,0),(r,.001),(r*.90,.0017),(0,.0017)], muted_nickel)
        return (turned(name, x, y, [(0,.0018),(r*.71,.0018),(r*.69,.0032),(r*.58,.0048),
                       (r*.31,.0054),(0,.00545)], lens, 56),)
    if kind in {"display", "field"}:
        height = h if name.startswith("macro") and name.endswith("/name") else h-7
        return (window(name,x,y,max(10,w-7),max(10,height)),)
    if kind == "wheel":
        block(name + ".well", x,y,w-4,h-5,.003,.0001,rail,.0009)
        body = block(name,x,y,w*.76,h*.76,.007,.0026,dark,.0016)
        bpy.context.view_layer.update()
        for offset in range(-int(h*.32),int(h*.33),18):
            flute = rib(name + ".flute", [(x-w*.30,y+offset),(x+w*.30,y+offset)],3.2,
                        material=phenolic_cap,z=.00615)
            flute.parent = body
            flute.matrix_parent_inverse = body.matrix_world.inverted()
        return (body,)
    raise ValueError((name,kind))


def control(entry):
    x, y = entry["pos"]
    x0,y0,x1,y1 = entry["hit"]
    h = y1-y0
    if entry["surface"] == "standalone":
        # Sit the window and caps inside the rolled shoulder and preserve the
        # taller public click targets from the source layout.
        h = 58
    return control_layers(entry["element"], x,y,x1-x0,h,entry["kind"])


def key_mesh(group):
    identifier = group.get("id")
    entry = BY_ID[identifier]
    child = next(el for el in group if el.tag in {SVG+"polygon", SVG+"rect"})
    if child.tag == SVG+"polygon":
        points = [tuple(map(float, p.split(","))) for p in child.get("points").split()]
        material, top_z = ivory_key, .006
    else:
        x,y,w,h = (float(child.get(k)) for k in ("x","y","width","height"))
        points = [(x,y), (x+w,y), (x+w,y+h), (x,y+h)]
        material, top_z = dark, .011
    cx = sum(x for x,_ in points)/len(points)
    hinge = min(y for _,y in points)
    n = len(points)
    local = [((x-cx)*SCALE,(hinge-y)*SCALE,z) for z in (-.003,0) for x,y in points]
    faces = [tuple(range(n)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    obj = mesh_object(entry["element"],local,faces,material)
    obj.location = world(cx,hinge,top_z)
    bevel = obj.modifiers.new("Rounded key edge","BEVEL")
    bevel.width, bevel.segments = .00038, 3
    obj.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return obj


def case_parts():
    moving, fixtures, switches, assembly = [], {}, {}, {}
    for entry in SCENE_MAP:
        if entry["surface"] != "upper":
            continue
        before = set(bpy.data.objects)
        parts = control(entry)
        assembly[entry["id"]] = set(bpy.data.objects)-before
        fixtures[entry["id"]] = parts
        if entry["kind"] in {"switch","button","toggle","knob","selector","jack"}:
            moving.extend(parts)
            if entry["kind"] in {"switch","button","toggle"}:
                switches[entry["id"]] = parts[0]
    # Only the standalone rail uses FX and this narrower aperture.
    for entry in SCENE_MAP:
        if entry["surface"] in {"standalone", "rail"}:
            before = set(bpy.data.objects)
            fixtures[entry["id"]] = control(entry)
            assembly[entry["id"]] = set(bpy.data.objects)-before
    for entry in SCENE_MAP:
        if entry["surface"] == "wheels" or entry["id"] in {"octave_up","octave_down","keyboard_range"}:
            before = set(bpy.data.objects)
            fixtures[entry["id"]] = control(entry)
            assembly[entry["id"]] = set(bpy.data.objects)-before
    keys = {}
    block("key bed", 1726, 1422, 2660, 622, .004, .0001, rail, .0016)
    for group in KEYS:
        if group.get("id","").startswith("key."):
            keys[group.get("id")] = key_mesh(group)
    assert len(keys) == 44
    assert all(entry["element"] in bpy.data.objects
               for entry in SCENE_MAP if entry["surface"] in {"upper","keys","wheels","standalone","rail"})
    return moving, fixtures, switches, keys, assembly


def render(path, region=None, samples=24):
    if CABINET_ONLY and path != "tmp/cabinet.png":
        return
    scene.cycles.samples = samples
    scene.render.use_border = region is not None
    scene.render.use_crop_to_border = region is not None
    if region:
        x0,y0,x1,y1 = region
        scene.render.border_min_x = x0 / DRAW_WIDTH
        scene.render.border_max_x = x1 / DRAW_WIDTH
        scene.render.border_min_y = 1-y1 / DRAW_HEIGHT
        scene.render.border_max_y = 1-y0 / DRAW_HEIGHT
    scene.render.filepath = str(OUT / path)
    bpy.ops.render.render(write_still=True)


def show(items, visible):
    for item in items:
        item.hide_render = not visible


def bounds(items):
    """Project the evaluated part bounds into source drawing coordinates."""
    points = [item.matrix_world @ Vector(corner) for item in items for corner in item.bound_box]
    xs = [p.x/SCALE + DRAW_WIDTH/2 for p in points]
    ys = [DRAW_HEIGHT/2 - p.y/SCALE for p in points]
    return [min(xs),min(ys),max(xs),max(ys)]


def capture_group(entries, state, assemblies):
    bpy.context.view_layer.update()
    for entry in entries:
        clearance_geometry.setdefault(entry["surface"], {}).setdefault(state, {})[entry["id"]] = {
            "body": bounds(assemblies[entry["id"]]),
            "face": bounds((bpy.data.objects[entry["element"]],)),
        }


def travel_pose(caps, pressed):
    for cap in caps:
        cap.location.z += -.0018 if pressed else .0018
        cap.rotation_euler.x = radians(12) if pressed else 0


def conditional_bank(assembly, fixtures):
    ids = [name for name in assembly if name.startswith("osc") and
           name.endswith(("_timed","_shape_mod"))]
    assert len(ids) == 5
    props = set().union(*(assembly[name] for name in ids))
    rotors = [fixtures[f"osc{n}_range"][0] for n in (2,3)]
    show(props,True)
    for dial in rotors:
        dial.rotation_euler.z = radians(33.5)
    render("conditional-bank.png",(28,111,875,720),samples=30)
    for dial in rotors:
        dial.rotation_euler.z = 0
    show(props,False)


scene, device = reset_scene(32)
assert device == "OPTIX", f"Expected the leased OptiX GPU, got {device}"
scene.cycles.adaptive_threshold = .035
print(f"Cycles {device}, native {WIDTH}x{HEIGHT}", flush=True)
setup_studio_lights(scene, center=(0,0,0))
bpy.data.lights["FillSoftbox"].energy = 3.3
bpy.context.preferences.filepaths.save_version = 0
make_ortho_cam(scene,0,0,WIDTH,HEIGHT,WIDTH/.680)

s = RECIPES["phenolic_shell"]
f = RECIPES["phenolic_face"]
n = RECIPES["nickel"]
k = RECIPES["knob_and_key"]
l = RECIPES["lamp"]
shell = finish("Streamline shell · filled phenolic", s["base"], s["roughness"],
               grain=((4200,3800,4400),s["dark"],s["base"]), bump=s["filler_bump_mm"]/1000, specular=.15)
face = finish("Streamline face · matte phenolic", f["base"], .57,
              grain=((4400,4400,4500),"#210811","#390f1c"), bump=f["filler_bump_mm"]/1000, specular=.13)
rail = finish("Streamline rail · wine phenolic", RECIPES["phenolic_rail"]["base"], .58, specular=.13)
nickel = finish("Satin nickel", n["base"], n["roughness"], n["metallic"],
                grain=((900,6500,4900),"#a89b95","#c2b7ad"), bump=n["brush_bump_mm"]/1000)
nickel.node_tree.nodes.get("Principled BSDF").inputs["Anisotropic"].default_value = n["anisotropy"]
muted_nickel = finish("Muted nickel", "#92858a", .48, .94)
socket_nickel = finish("Dormant socket · smoked nickel", "#57484c", .61, .78)
dark = finish("Knob and sharp · filled phenolic", k["dark_base"], .55, specular=.16)
phenolic_cap = finish("Control crown · burgundy phenolic", "#452330", .58, specular=.14)
ivory_key = finish("Cream key", k["cream_base"], .52, specular=.23)
cream = finish("Cream witness inlay", k["witness"], .56)
smoked_glass = finish("Smoked readout glass", "#160b0f", .31, transmission=.045, specular=.17)
lens = finish("Amber lens, off", l["lens"], l["roughness"], transmission=.35)

draw_stationary()
moving, fixtures, switches, keys, assembly = case_parts()
if "--conditional-bank-only" in sys.argv:
    conditional_bank(assembly,fixtures)
    sys.exit(0)

phone_parts = assembly["phones"]
conditional_ids = [e["id"] for e in SCENE_MAP
                   if e["surface"]=="upper" and (e["id"].endswith("_timed") or e["id"].endswith("_shape_mod"))]
conditional_parts = set().union(*(assembly[name] for name in conditional_ids))
show([*moving,*keys.values()],False)
show(phone_parts,True)
show(conditional_parts,False)
render("cycles-face.png", samples=20)
show([*moving,*keys.values()],True)
show(phone_parts,True)
show(conditional_parts,False)
switches["quality"].rotation_euler.x = 0
render("cycles-hero.png", samples=36)

clearance_geometry = {}
near_mixer = {"osc3_on","overload","noise_on","ext_on","noise_volume","noise_type",
              "ext_volume","feedback","osc3_volume"}
mixer_entries = [e for e in SCENE_MAP if e["id"] in near_mixer]
transport_entries = [e for e in SCENE_MAP if e["surface"]=="standalone"]
for entries in (mixer_entries,transport_entries):
    capture_group(entries,"released",assembly)
mixer_switches = [switches[name] for name in ("osc3_on","noise_on","ext_on")]
for cap in mixer_switches:
    cap.rotation_euler.y *= -1
capture_group(mixer_entries,"pressed",assembly)
render("cycles-mixer-pressed.png",(1115,542,1440,730))
for cap in mixer_switches:
    cap.rotation_euler.y *= -1
transport_caps = [fixtures[e["id"]][0] for e in transport_entries if e["kind"]=="button"]
travel_pose(transport_caps,True)
capture_group(transport_entries,"pressed",assembly)
render("cycles-transport-pressed.png",(1195,22,1805,108))
travel_pose(transport_caps,False)

# Assemble a second native camera image for the plug-in rail. The housing stays
# in place beneath it and the standalone corner is hidden in the scene itself.
standalone_objects = set().union(*(assembly[e["id"]] for e in SCENE_MAP
                                  if e["surface"] in {"standalone","rail"}))
plug_rail = json.loads((OUT/"source-layout/lower.json").read_text())["controls"]
before = set(bpy.data.objects)
for item in plug_rail:
    if item["kind"]=="rail_key" or item.get("param")=="preset_name":
        kind = "button" if item["kind"]=="rail_key" else "display"
        control_layers("host_rail/"+item["param"],item["x"],RAIL_Y+item["y"],item["w"],item["h"] if kind=="display" else 62,kind)
plug_rail_objects = set(bpy.data.objects)-before
show(standalone_objects,False)
render("cycles-plugin.png",samples=32)
show(standalone_objects,True)
show(plug_rail_objects,False)

# Released and depressed pairs share the exact camera, lighting and crop.
region = (1138,180,1280,270)
render("switch-released.png", region)
switches["osc1_on"].rotation_euler.y *= -1
render("switch-pressed.png", region)
switches["osc1_on"].rotation_euler.y *= -1

momentary = switches["osc1_shape_mod"]
show(assembly["osc1_shape_mod"],True)
render("button-released.png", (719,275,827,342))
momentary.location.z -= .0020
momentary.rotation_euler.x = radians(13)
render("button-pressed.png", (719,275,827,342))
momentary.location.z += .0020
momentary.rotation_euler.x = 0
show(assembly["osc1_shape_mod"],False)
conditional_sample = assembly["osc2_timed"]|assembly["osc2_shape_mod"]
show(conditional_sample,True)
fixtures["osc2_range"][0].rotation_euler.z = radians(33.5)
render("conditional-oscillator.png",(48,295,842,535))
fixtures["osc2_range"][0].rotation_euler.z = 0
show(conditional_sample,False)
conditional_bank(assembly,fixtures)

# A rail sample and the standalone panic key travel in Z without changing the rig.
for name in ("rail.keys","standalone.panic"):
    x,y = BY_ID[name]["pos"]
    region = (x-67,y-48,x+67,y+48)
    specimen = fixtures[name][0]
    kind = "navigation" if name.startswith("rail") else "panic"
    render(f"{kind}-released.png",region)
    specimen.location.z -= .0018
    specimen.rotation_euler.x = radians(12)
    render(f"{kind}-pressed.png",region)
    specimen.location.z += .0018
    specimen.rotation_euler.x = 0
for step, value in enumerate((-125,0,125)):
    pot = fixtures["cutoff"][0]
    pot.rotation_euler.z = radians(-value)
    render(f"knob-{step}.png", (1535,140,1706,311))
pot.rotation_euler.z = 0

key_pair = [key for key in keys if 14 <= int(key.split(".")[-1]) <= 22]
natural = next(key for key in key_pair if BY_ID[key]["kind"] == "white_key")
sharp = next(key for key in key_pair if BY_ID[key]["kind"] == "black_key")
left = min(BY_ID[key]["hit"][0] for key in (natural,sharp)) - 75
right = max(BY_ID[key]["hit"][2] for key in (natural,sharp)) + 75
key_crop = (left,1110,right,1744)
render("keys-released.png", key_crop)
for name, travel in ((natural,k["white_key_travel_mm"]),(sharp,k["black_key_travel_mm"])):
    _,y0,_,y1 = BY_ID[name]["hit"]
    keys[name].rotation_euler.x = atan((travel/1000)/((y1-y0)*SCALE))
render("keys-pressed.png", key_crop)
for name in (natural,sharp):
    keys[name].rotation_euler.x = 0

q = switches["quality"]
for name, rotation in [("ultra",-20),("hi",0),("lo",20)]:
    q.rotation_euler.x = radians(rotation)
    render(f"toggle-{name}.png", (2630,673,2750,829))
q.rotation_euler.x = 0
for angle, name in [(-50.25,"low"),(-16.75,"band"),(16.75,"high"),(50.25,"notch")]:
    rotor = fixtures["filter_mode"][0]
    rotor.rotation_euler.z = radians(-(angle + 50.25))
    render(f"selector-{name}.png", (1545,355,1695,512))
rotor.rotation_euler.z = 0

show(phone_parts, True)
render("dormant-phones.png", (2838,361,2998,518))
render("passive-left-jacks.png", (46,1236,196,1380), samples=28)
show(phone_parts, True)

scene.render.resolution_x = 1380
scene.render.resolution_y = 788
render("cycles-default.png", samples=30)
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT

# Alternate right plates share the casting and the world-space studio with KEYS.
# The left MACRO bay can be layered independently. These renders hold blank glass.
keyboard_objects = {bpy.data.objects["key bed"], *keys.values()}
for name in ("octave_up","octave_down","keyboard_range"):
    keyboard_objects.update(assembly[name])

wheel_objects = set().union(*(assembly[e["id"]] for e in SCENE_MAP if e["surface"]=="wheels"))
alternates = {}
alternate_assemblies = {}
for page in ("global","lfo","macro","exp","arp","fx","fx_pins"):
    before = set(bpy.data.objects)
    page_parts = {}
    if page == "macro":
        l,t,r,b,radius = MACRO_WELL
        moulding("MACRO phenolic well",(l+r)/2,(t+b)/2,r-l,b-t,radius,
                 [(0,-.0012),(0,.00005),(3,.00021)],rail)
    if page in {"arp","fx","fx_pins"}:
        depth = {"arp":265,"fx":170,"fx_pins":370}[page]
        block(f"{page} drawer",1726,1041+depth/2,2704,depth,.003,.00035,rail,.0008)
    for entry in SCENE_MAP:
        if entry["surface"]==page:
            existing = set(bpy.data.objects)
            control(entry)
            page_parts[entry["id"]] = set(bpy.data.objects)-existing
    objects = set(bpy.data.objects)-before
    alternates[page] = objects
    alternate_assemblies[page] = page_parts
    show(objects,False)

for page,objects in alternates.items():
    if page=="macro":
        show(wheel_objects,False)
        show((bpy.data.objects["Left hand well"],),False)
        region = (0,1041,370,1775)
    elif page in {"arp","fx","fx_pins"}:
        show(keyboard_objects,False)
        region = (370,1041,3108,1041+{"arp":265,"fx":170,"fx_pins":370}[page])
    else:
        show(keyboard_objects,False)
        region = (370,1041,3108,1775)
    show(objects,True)
    if page=="fx_pins":
        show([o for o in alternates["fx"] if o.name != "fx drawer"],True)
    render(f"cycles-page-{page}.png",region, samples=24)
    if page in {"global","lfo","macro","exp"}:
        entries = [e for e in SCENE_MAP if e["surface"]==page and
                   (e["hit"][3]>1530 or (page=="macro" and e["kind"]=="display"))]
        capture_group(entries,"released",alternate_assemblies[page])
    if page=="lfo":
        caps = [bpy.data.objects[e["element"]] for e in entries
                if e["id"].endswith(("_on","_polarity"))]
        travel_pose(caps,True)
        capture_group(entries,"pressed",alternate_assemblies[page])
        render("cycles-page-lfo-pressed.png",region,samples=24)
        travel_pose(caps,False)
    show(objects,False)
    show(alternates["fx"],False)
    show(keyboard_objects,True)
    show(wheel_objects,True)
    show((bpy.data.objects["Left hand well"],),True)

if "--native" in sys.argv or CABINET_ONLY:
    sys.path.insert(0,str(ROOT / "design/full"))
    from render_assets import export_native

    static = set(bpy.data.objects) - plug_rail_objects - set().union(*alternates.values())
    export_native(OUT,scene,SCENE_MAP,assembly,fixtures,keys,static,
                  alternate_assemblies["macro"],alternates["macro"],render,nice_cap=travel_pose,
                  cabinet_only=CABINET_ONLY)
    if CABINET_ONLY:
        sys.exit(0)

fixture_geometry = {o.name: bounds((o,)) for o in bpy.data.objects
                    if o.name.startswith(("nickel screw","screw slot","expanded grip notch"))}
assert "lower continuous nickel sill" not in bpy.data.objects
assert len([key for key in fixture_geometry if key.startswith("nickel screw")]) == 4
(OUT/"checks/physical-clearance.json").write_text(json.dumps({
    "lower_flat_edge": LOWER_EDGE-3,
    "upper_flat_edge": 473-887/2+3,
    "fixtures": fixture_geometry,
    "macro_well": [MACRO_WELL[0]+3, MACRO_WELL[1]+3, MACRO_WELL[2]-3, MACRO_WELL[3]-3, MACRO_WELL[4]-3],
    "states": clearance_geometry,
},indent=2,sort_keys=True) + "\n")

with (OUT/"checks/scene-elements.tsv").open("w") as report:
    print("surface\tid\telement\tconcept layer",file=report)
    physical_surfaces = {"upper","keys","wheels","standalone","rail",*alternates.keys()}
    for entry in SCENE_MAP:
        physical = entry["surface"] in physical_surfaces
        if physical:
            assert entry["element"] in bpy.data.objects, entry["id"]
        print(entry["surface"],entry["id"],entry["element"],
              "mesh/physical" if physical else "native compositor proof",sep="\t",file=report)

scene.render.use_border = False
scene.render.use_crop_to_border = False
scene.render.filepath = "//cycles-hero.png"
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "streamline-broadcast.blend"))
