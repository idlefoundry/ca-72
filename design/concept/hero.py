"""Build both Stage 1 views in one Cycles scene.

blender -b -t 6 --python-exit-code 1 -P design/concept/hero.py -- /absolute/concept/output
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import (CONTROLS, H, INK, IVORY, PAPER, PLATES, RAIL, ROOT, W, artwork,
                    body_radius, dial_marks, legends, plate_shapes, rectangle, switch_size)

S = .0005                  # meters per design unit
DECK = 3                   # enamel face height in design units
ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGS[0]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def point(x, y, z):
    return ((x-W/2)*S, (H/2-y)*S, z*S)


def srgb(code):
    def channel(v):
        return v / 12.92 if v < .04045 else ((v + .055) / 1.055)**2.4
    return tuple(channel(int(code[i:i+2], 16)/255) for i in (1, 3, 5)) + (1,)


def material(name, color, roughness, metal=0, grain=None, emit=0, specular=.5, saturation=1):
    m = bpy.data.materials.new(name)
    m.diffuse_color = srgb(color)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = m.diffuse_color
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = specular
    if emit:
        bsdf.inputs["Emission Color"].default_value = m.diffuse_color
        bsdf.inputs["Emission Strength"].default_value = emit
    if grain:
        nodes, links = m.node_tree.nodes, m.node_tree.links
        pos = nodes.new("ShaderNodeNewGeometry").outputs["Position"]

        def noise(scale):
            texture = nodes.new("ShaderNodeTexNoise")
            texture.inputs["Scale"].default_value = scale
            texture.inputs["Detail"].default_value = 2
            links.new(pos, texture.inputs["Vector"])
            return texture.outputs["Fac"]

        mottling = noise(grain[0]*.19)
        micro = noise(grain[0])
        tint = nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MIX"
        rgba = m.diffuse_color
        tint.inputs[1].default_value = tuple(v*.84 for v in rgba[:3]) + (1,)
        tint.inputs[2].default_value = tuple(min(1, v*1.06) for v in rgba[:3]) + (1,)
        links.new(mottling, tint.inputs[0])
        hue = nodes.new("ShaderNodeHueSaturation")
        hue.inputs["Saturation"].default_value = saturation
        links.new(tint.outputs[0], hue.inputs["Color"])
        links.new(hue.outputs[0], bsdf.inputs["Base Color"])
        rough = nodes.new("ShaderNodeMapRange")
        rough.inputs["To Min"].default_value = roughness-.07
        rough.inputs["To Max"].default_value = roughness+.08
        links.new(mottling, rough.inputs["Value"])
        links.new(rough.outputs[0], bsdf.inputs["Roughness"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .26
        bump.inputs["Distance"].default_value = grain[1]
        links.new(micro, bump.inputs["Height"])
        links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return m


ink = material("Near-black silkscreen ink", INK, .80, specular=.025)
pale = material("Ivory lettering", PAPER, .72, specular=.10)
chassis = material("Dark folded powder-coated steel", RAIL, .49, grain=(2300, .00012))
steel = material("Exposed steel at the sheet edge", "#676c69", .34, .81, (3300, .00006))
primer = material("Darkened primer in worn enamel", "#5d594d", .64)
ivory = material("Aged ivory molded resin", IVORY, .32, grain=(3100, .00005))
skirt = material("Knurled charcoal phenolic", "#353831", .44, grain=(3900, .00006))
wheel_mat = material("Matte wheel rubber", "#454642", .61, grain=(4200, .00006))
recess = material("Dark switch and socket wells", "#101719", .66)
blue = material("Smoked blue-green display glass", "#12262a", .41, specular=.13)
amber = material("Amber power lens", "#e8a743", .27, emit=.4)
red = material("Smoked orange overload lens", "#a45c33", .29, emit=.08)
button_mat = material("Oxidized switch metal", "#9caaa5", .38, .72)
enamels = {
    k: material(f"Baked enamel / {k}", color, .42, grain=(2800, .000095), specular=.31, saturation=1.24)
    for k, color in PLATES.items()
}


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def bevel(obj, amount, segments=3):
    mod = obj.modifiers.new("Machined edge", "BEVEL")
    mod.width = amount*S
    mod.segments = segments
    mod.limit_method = "ANGLE"
    normal = obj.modifiers.new("Keep broad faces flat", "WEIGHTED_NORMAL")
    normal.keep_sharp = True


def sheet(name, polygon, z0, z1, mat, rounding=0, side=None):
    # Artwork coordinates grow down, so reverse a clockwise screen polygon for +Z.
    n = len(polygon)
    if sum(x*v - y*u for (x,y), (u,v) in zip(polygon, polygon[1:] + polygon[:1])) > 0:
        polygon = polygon[::-1]
    verts = [point(x, y, z) for z in (z0, z1) for x, y in polygon]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    obj = mesh(name, verts, faces, mat)
    if side:
        obj.data.materials.append(side)
        for face in obj.data.polygons[2:]:
            face.material_index = 1
    if rounding:
        bevel(obj, rounding)
    return obj


def box(name, x, y, w, h, z0, z1, mat, rounding):
    return sheet(name, rectangle(x-w/2,y-h/2,w,h), z0,z1,mat,rounding)


def spin(name, x, y, z, profile, mat, *, steps=96, flutes=0, axle=False):
    verts = []
    for r, height, bite in profile:
        for i in range(steps):
            a = i*math.tau/steps
            rr = r - bite*(.5+.5*math.cos(a*flutes))
            u, v = rr*math.cos(a), rr*math.sin(a)
            verts.append(point(x+height, y+u, z-v) if axle else point(x+u, y-v, z+height))
    last = steps*(len(profile)-1)
    faces = [tuple(reversed(range(steps))), tuple(range(last, last+steps))]
    for ring in range(0, last, steps):
        for i in range(steps):
            j = (i+1)%steps
            faces.append((ring+i, ring+j, ring+j+steps, ring+i+steps))
    obj = mesh(name, verts, faces, mat)
    for p in obj.data.polygons[2:]:
        p.use_smooth = True
    return obj


def disc(name, x, y, z, r, height, mat):
    return spin(name, x,y,z, [
        (r*.90,0,0), (r,.17*height,0), (r,.75*height,0), (r*.91,height,0)
    ], mat, steps=48)


def ring(name, x, y, z, outer, inner, height, mat):
    radii = [(outer-.6,0), (outer,.4), (outer,height-.4), (outer-.6,height),
             (inner+.3,height), (inner,height-.3), (inner,0)]
    count = 64
    verts = [point(x+r*math.cos(i*math.tau/count), y-r*math.sin(i*math.tau/count), z+h)
             for r,h in radii for i in range(count)]
    faces = []
    for j in range(len(radii)):
        a = j*count
        b = (j+1)%len(radii)*count
        faces.extend((a+i, a+(i+1)%count, b+(i+1)%count, b+i) for i in range(count))
    obj = mesh(name, verts, faces, mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


font_dir = ROOT / "third_party/tex-gyre-adventor"
fonts = [bpy.data.fonts.load(str(font_dir/f"texgyreadventor-{weight}.otf"))
         for weight in ("regular", "bold")]


class Print:
    def __init__(self, z=DECK+.028, mat=ink):
        self.z = z
        self.mat = mat

    def poly(self, points):
        return mesh("Printed graphic", [point(x,y,self.z) for x,y in points],
                    [tuple(range(len(points)))], self.mat)

    def line(self, points, width):
        for (x,y),(a,b) in zip(points, points[1:]):
            length = math.hypot(a-x,b-y)
            dx,dy = (b-y)*width/(2*length), (x-a)*width/(2*length)
            self.poly([(x+dx,y+dy),(a+dx,b+dy),(a-dx,b-dy),(x-dx,y-dy)])

    def text(self, x, y, value, size, *, title=False, align="middle"):
        data = bpy.data.curves.new(f"Ink / {value}", "FONT")
        data.body = str(value)
        data.font = fonts[title or self.mat == ink]
        data.size = size*S*1.52
        data.shear = .19 if title else 0
        if self.mat == ink:
            data.offset = size*S*.014
        data.align_x = {"middle":"CENTER","left":"LEFT","right":"RIGHT"}[align]
        data.align_y = "CENTER"
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = point(x,y,self.z)
        data.materials.append(self.mat)
        # Centre the actual ink extent. This also centres mixed-case status strings.
        bbox = [Vector(p) for p in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box]
        obj.location.y -= (min(p.y for p in bbox)+max(p.y for p in bbox))/2
        return obj

    def circle(self, x, y, r):
        return self.poly([(x+math.cos(a*math.tau/24)*r, y+math.sin(a*math.tau/24)*r)
                          for a in range(24)])


def slot_screw(x, y, r=4.8, z=DECK):
    disc("Slotted steel screw", x,y,z,r,1.9,steel)
    a = .37 + (x+y) % 2.9
    u,v = math.cos(a),math.sin(a)
    corners = [(x+dx*u-dy*v,y+dx*v+dy*u)
               for dx,dy in [(-r*.73,-.4),(r*.73,-.4),(r*.73,.4),(-r*.73,.4)]]
    sheet("Recessed slotted drive",corners,z+1.87,z+1.925,recess,.016)


def blemishes(polygons):
    rng = random.Random(72)
    for name, poly in polygons:
        # Concentrate small enamel losses by the folded perimeter and the fixing points.
        for edge in (0, -1):
            y = (106 if edge == 0 else 612) if name not in ("header","utility") else (
                {"header":(20,92), "utility":(626,725)}[name][edge])
            band = [x for x, by in poly if by == y]
            left, right = min(band)+2, max(band)-2
            for _ in range(max(3,int((right-left)/52))):
                x = rng.uniform(left, right)
                cy = y + rng.uniform(.8,3.5)*(1 if edge==0 else -1)
                r = rng.uniform(.4, 2.4)
                points = [(x+dx*r,cy+dy*r) for dx,dy in [(-1,0),(-.4,-.4),(.6,-.35),(1,.2),(.14,.56)]]
                Print(DECK+.017, primer if rng.random()<.68 else steel).poly(points)


def knob(c):
    x,y = c["pos"]
    r = body_radius(c)
    select = c["kind"] == "selector"
    z = DECK+.35
    base = spin(c["element"], x,y,z, [
        (.89*r,0,0),(r,1.4,.62),(r,5.2,.94),(.88*r,8.1,1),
        (.86*r,14.4,.8),(.83*r,15.4,.6)
    ], skirt,steps=144,flutes=36)
    cap_z = z+13.8
    spin("Ivory dome",x,y,cap_z,[
        (.835*r,0,0),(.837*r,1.9,0),(.812*r,4.5,0),
        (.75*r,6.6,0),(.62*r,8.4,0),(.42*r,9.5,0),(.2*r,10.1,0),(.045*r,10.2,0)
    ],ivory)
    a = -150 + 300*c["sample"]
    if select:
        a = dial_marks(c)[round(5*c["sample"])][0]
    a = math.radians(a)
    u,v = math.sin(a),-math.cos(a)
    # The inlay follows the curved shoulder out from the top of the cap.
    vertices = []
    for rr, h in [(.43,9.53),(.57,9.04),(.62,8.50),(.72,7.21),(.75,6.75)]:
        for side in (-1,1):
            w = (1.05 if select else .78)*side
            vertices.append(point(x+rr*r*u-v*w,y+rr*r*v+u*w,cap_z+h+.12))
    mesh("Inlaid pointer",vertices,[(i,i+1,i+3,i+2) for i in range(0,8,2)],ink)
    return base


def rocker(c):
    x,y = c["pos"]
    w,h = switch_size(c)
    frame = box(c["element"],x,y,w,h,DECK,DECK+2.45,steel,.8)
    box("Switch well",x,y,w-3,h-3,DECK+2.4,DECK+2.64,recess,.15)
    # Pivoted cap has a thick end and a seated end.
    dx,dy = ((1,0) if w>=h else (0,-1))
    if not c["sample"]:
        dx,dy = -dx,-dy
    p = rectangle(x-(w-5)/2,y-(h-5)/2,w-5,h-5)[::-1]
    side_scale = (w-5 if w>=h else h-5)/2
    verts = [point(a,b,DECK+1.0) for a,b in p]
    verts.extend(point(a,b,DECK+5.9+2.8*((a-x)*dx+(b-y)*dy)/side_scale) for a,b in p)
    cap = mesh("Pivoted ivory rocker",verts,
               [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],ivory)
    bevel(cap,.9)
    px,py = x+dx*side_scale*.57,y+dy*side_scale*.57
    disc("Rocker index",px,py,DECK+7.53,1.35,.12,ink)
    return frame


def wheel(c):
    x,y = c["pos"]
    side = 18
    o = box(c["element"],x,y,46,99,DECK,DECK+1.65,recess,1.2)
    for d in (-1,1):
        box("Wheel slot trim",x+d*23,y,3.4,97,DECK,DECK+2.1,steel,.6)
    spin("Ribbed wheel and axle",x,y,DECK-23,[
        (39,-side,0),(43,-side+3,.75),(43,side-3,1.32),(39,side,0)
    ],wheel_mat,steps=192,flutes=48,axle=True)
    for j in range(-3,4):
        dy = j*7.5
        z = DECK-23 + math.sqrt(43**2-dy*dy) + .10
        box("Axial wheel rib",x,y+dy,31,1.5,z-.45,z+.25,skirt,.25)
    dy = (c["sample"]-.5)*51
    z = DECK-23 + math.sqrt(43**2-dy*dy)
    w = 21 if c["id"]=="pitch_wheel" else 4
    box("Wheel ivory witness",x,y+dy,w,2.8,z-.5,z+.33,ivory,.25)
    return o


def fixture(c):
    x,y = c["pos"]
    name,kind,value = c["element"],c["kind"],c["sample"]
    if kind in ("knob","selector"):
        return knob(c)
    if kind == "rocker":
        return rocker(c)
    if kind == "wheel":
        return wheel(c)
    if kind in ("lamp","jack"):
        if kind == "jack":
            disc("Socket opening",x,y,DECK+.04,7.5,.08,recess)
            return ring(name,x,y,DECK,11,6.4,3.6,steel)
        dome = red if c["id"]=="overload_lamp" else amber
        spin("Colored lamp dome",x,y,DECK+.7,[(7,0,0),(7,3,0),(6,6.1,0),(4,7.4,0),(1,7.9,0)],dome)
        return ring(name,x,y,DECK,11,7,2.8,steel)
    if kind == "slider":
        slot = box(name,x,y,183,9,DECK,DECK+.7,recess,1.1)
        for t in range(11):
            Print().line([(x+(t-5)*16.6,y+8),(x+(t-5)*16.6,y+11.5)],.9)
        thumb = x+(value-.5)*166
        box("Machined slider thumb",thumb,y,17,19,DECK+.55,DECK+7,button_mat,1.7)
        Print(DECK+7.04).line([(thumb,y-5),(thumb,y+5)],1.4)
        return slot
    if kind == "button":
        cap = box(name,x,y,24,22,DECK,DECK+5.7,skirt,1.8)
        Print(DECK+5.74,pale).text(x,y,c["label"],15)
        return cap
    if kind == "readout":
        w = 201 if c["id"]=="voice_capacity" else 55
        obj = box(name,x,y,w,25,DECK,DECK+2.0,blue,1.5)
        Print(DECK+2.05,pale).text(x,y,value,13.5 if w>100 else 16)
        return obj
    if kind == "badge":
        obj = box(name,x,y,280,57,DECK,DECK+3.2,blue,2.0)
        Print(DECK+3.24,pale).text(x,y,c["label"],39,title=True)
        for dx in [-126,126]:
            slot_screw(x+dx,y,3.5,DECK+3.2)
        return obj
    if kind == "grip":
        obj = box(name,x,y,25,14,DECK,DECK+.55,steel,.25)
        for d in [0,5,10]:
            Print(DECK+.59).line([(x+d-10,y+6),(x+10,y+d-10)],1.4)
        return obj
    if kind == "overlay":
        # The representative hero uses the idle state.
        obj = box(name,x,y,243,33,DECK,DECK+2.4,blue,.9)
        text = Print(DECK+2.44,pale).text(x,y,c["label"],14)
        obj.hide_render = text.hide_render = True
        obj.hide_set(True)
        text.hide_set(True)
        return obj
    raise ValueError(kind)


box("Folded steel instrument body",W/2,H/2,W,H,-34,-1,chassis,8)
box("Folded return lip",W/2,H/2,W-13,H-13,-37,-28,steel,3)
for x in [81,W-81]:
    for y in [77,H-77]:
        disc("Vibration isolator",x,y,-49,19,13,wheel_mat)
polygons = list(plate_shapes())
for name, points in polygons:
    sheet(f"Steel substrate / {name}",points,-.62,1.0,steel,.48)
    sheet(f"Enamel / {name}",points, .77, DECK, enamels[name],.52)
blemishes(polygons)
for x,y in [(33,119),(200,119),(33,600),(200,600),(229,119),(229,600),(501,119),
            (523,600),(764,119),(764,600),(789,119),(1069,119),(1069,600),(1092,119),
            (1299,119),(1299,600),(1324,119),(1324,600),(1467,119),(1467,600),
            (34,635),(1465,635),(1458,32)]:
    slot_screw(x,y)

# Break printed paths at real metal seams. Otherwise detached ink can appear above the joint.
class PlatePrint(Print):
    def __init__(self, poly):
        super().__init__()
        self.mask = poly

    def poly(self, points):
        # Most artwork is local. Only cross-plate strokes at the audio/feedback rails
        # need clipping, and the plate edges there are straight.
        if max(p[1] for p in points) < 165 or min(p[1] for p in points) > 591:
            y = sum(p[1] for p in points)/len(points)
            intersections = [x+(u-x)*(y-v)/(w-v)
                             for (x,v),(u,w) in zip(self.mask,self.mask[1:]+self.mask[:1])
                             if min(v,w) <= y < max(v,w)]
            if len(intersections)!=2:
                return
            lo,hi = sorted(intersections)
            if max(x for x,_ in points) < lo or min(x for x,_ in points) > hi:
                return
            points = [(min(hi,max(lo,x)),y) for x,y in points]
        elif not self.contains(*points[0]):
            return
        return super().poly(points)

    def contains(self, x, y):
        return sum(min(v,w)<=y<max(v,w) and x<a+(b-a)*(y-v)/(w-v)
                   for (a,v),(b,w) in zip(self.mask,self.mask[1:]+self.mask[:1]))%2

    def text(self, x, y, *args, **kwargs):
        if self.contains(x,y):
            return super().text(x,y,*args,**kwargs)


for _,poly in polygons:
    artwork(PlatePrint(poly))
pen = Print()
for c in CONTROLS:
    legends(pen,c)
    obj = fixture(c)
    if obj.name != c["element"] or obj.type != "MESH":
        raise RuntimeError(f"Scene element unresolved: {c['id']}")
    obj["manifest_id"] = c["id"]
    obj["concept_states"] = ", ".join(c["states"])

mapped = {o["manifest_id"] for o in scene.objects if "manifest_id" in o}
assert mapped == {c["id"] for c in CONTROLS}
print(f"Scene audit: {len(mapped)} named control elements", flush=True)
if "--check-only" in ARGS:
    sys.exit(0)

ground = material("Warm grey studio sweep", "#7f7b70", .91)
box("Studio ground",W/2,H/2,6000,6000,-54,-49,ground,0)
scene.world = bpy.data.worlds.new("Neutral studio surround")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.55,.57,.60,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .20


def aim(obj, p):
    obj.rotation_euler = (Vector(p)-obj.location).to_track_quat("-Z","Y").to_euler()


def softbox(name, location, power, size, height, color):
    data = bpy.data.lights.new(name,"AREA")
    data.energy = power
    data.shape = "RECTANGLE"
    data.size,data.size_y = size,height
    data.color = color
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location = location
    aim(obj,(0,0,0))


softbox("Broad key",(-.26,.34,.48),14,.72,.29,(1,.954,.86))
softbox("Neutral fill",(.41,-.31,.37),5,.65,.44,(.88,.94,1))
softbox("Edge strip",(.10,.39,.16),4,.73,.12,(.96,.98,1))

scene.render.engine = "CYCLES"
draft = "--draft" in ARGS
scene.cycles.samples = 10 if draft else 40
scene.cycles.use_denoising = True
if not draft:
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.refresh_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    if not any(d.use for d in devices.devices):
        raise RuntimeError("Stage 1 scene requires an available OptiX device")
    scene.cycles.device = "GPU"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -.25
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.resolution_percentage = 100

views = [
    ("hero", (0,0,1.05), (0,0,0), .788, (3840,1985)),
    ("hero-angled", (.31,-.57,.85), (0,0,-.005), .95, (3200,2033)),
]
cameras = {}
for label,location,target,scale,_ in views:
    camera = bpy.data.objects.new(label,bpy.data.cameras.new(label))
    scene.collection.objects.link(camera)
    camera.location = location
    if label == "hero-angled":
        aim(camera,target)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    cameras[label] = camera

for label,_,_,_,wh in views:
    scene.camera = cameras[label]
    scene.render.resolution_x,scene.render.resolution_y = wh
    scene.render.resolution_percentage = 35 if draft else 100
    scene.render.filepath = str(OUT/f"{label}.png")
    if label == "hero" and not draft:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"concept.blend"))
    bpy.ops.render.render(write_still=True)
