"""Build both Stage 1 views in one Cycles scene.

blender -b -t 6 --python-exit-code 1 -P design/concept/hero.py -- /absolute/concept/output
"""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placement import INVENTORY
from pages import BAY, RENDER, page_controls, page_ink, page_name, trace_points
from layout import (ACCENTS, CONTROLS, ENAMEL, H, INK, IVORY, PAPER, PLATES, RAIL, ROOT, W, artwork,
                    body_radius, dial_marks, legends, plate_shapes, rectangle, switch_size)

S = .0005                  # meters per design unit
DECK = 5                   # enamel face height in design units
ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGS[0]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
collection = scene.collection
ink_text = []
cap_labels = {}
page_y = 0


def point(x, y, z):
    return ((x-W/2)*S, (H/2-y-page_y)*S, z*S)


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

        mottling = noise(grain[0]*.39)
        micro = noise(grain[0])
        tint = nodes.new("ShaderNodeMixRGB")
        tint.blend_type = "MIX"
        rgba = m.diffuse_color
        tint.inputs[1].default_value = tuple(v*(.65 if saturation!=1 else .84) for v in rgba[:3]) + (1,)
        tint.inputs[2].default_value = tuple(min(1, v*(1.19 if saturation!=1 else 1.06)) for v in rgba[:3]) + (1,)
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
        bump.inputs["Strength"].default_value = .48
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
enamel = material("Limestone baked enamel", ENAMEL, .45, grain=(940, .00036),
                  specular=.27, saturation=1.03)
printed = {tint: material("Route ink "+tint,tint,.8,specular=.025) for tint in {*ACCENTS,"#d5a167","#b56a59","#6f9dad"}}
black_key = material("Satin black key resin", "#151719", .32, grain=(2600,.000045), specular=.28)


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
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


font_dir = ROOT / "third_party/urw-gothic"
fonts = [bpy.data.fonts.load(str(font_dir/f"URWGothic-{weight}.otf"))
         for weight in ("Book", "Demi")]


class Print:
    def __init__(self, z=DECK+.028, mat=ink):
        self.z = z
        self.mat = mat

    def poly(self, points, color=None):
        ink_depth = 0
        if self.z == DECK+.028:
            ink_depth = {"#d5a167":.006,"#b56a59":.024,"#6f9dad":.024}.get(color,.055)
        return mesh("Printed graphic", [point(x,y,self.z+ink_depth) for x,y in points],
                    [tuple(range(len(points)))], printed[color] if color else self.mat)

    def line(self, points, width, color=None):
        for (x,y),(a,b) in zip(points, points[1:]):
            length = math.hypot(a-x,b-y)
            dx,dy = (b-y)*width/(2*length), (x-a)*width/(2*length)
            self.poly([(x+dx,y+dy),(a+dx,b+dy),(a-dx,b-dy),(x-dx,y-dy)], color)

    def text(self, x, y, value, size, *, title=False, align="middle", color=None):
        data = bpy.data.curves.new(f"Ink / {value}", "FONT")
        data.body = str(value)
        data.font = fonts[title or self.mat == ink]
        data.size = size*S*1.52
        data.shear = .19 if title else 0
        data.align_x = {"middle":"CENTER","left":"LEFT","right":"RIGHT"}[align]
        data.align_y = "CENTER"
        obj = bpy.data.objects.new(data.name, data)
        collection.objects.link(obj)
        obj.location = point(x,y,self.z)
        data.materials.append(printed[color] if color else self.mat)
        ink_text.append(obj)
        return obj

    def circle(self, x, y, r, color=None):
        return self.poly([(x+math.cos(a*math.tau/24)*r, y+math.sin(a*math.tau/24)*r)
                          for a in range(24)], color)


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
        # Irregular impact clusters, confined to the edge and clear of legends.
        for y in {min(y for _,y in poly), max(y for _,y in poly)}:
            band = [x for x, by in poly if by == y]
            left, right = min(band)+6, max(band)-6
            sign = 1 if y < sum(v for _,v in poly)/len(poly) else -1
            for _ in range(max(1,int((right-left)/180))):
                cx = rng.uniform(left+8,right-8)
                for _ in range(rng.randrange(2,6)):
                    x,cy = cx+rng.uniform(-6,6), y+sign*rng.uniform(1.8,4.5)
                    rx, ry = rng.uniform(.45,3.4),rng.uniform(.37,1.18)
                    outline=[(math.cos(i*math.tau/9)*rng.uniform(.5,1.15),
                              math.sin(i*math.tau/9)*rng.uniform(.5,1.15)) for i in range(9)]
                    sheet("Fractured enamel lip",[(x+u*rx,cy+v*ry) for u,v in outline],
                          DECK+.023,DECK+.19,primer,.06)
                    Print(DECK+.202,steel).poly([(x+u*rx*.76,cy+v*ry*.73) for u,v in outline])
    scuff = material("Burnished handling scuff", "#b9a88f", .61, grain=(1300,.00011))
    for x,y in [(150,72),(80,490),(165,491),(735,567),(1395,565),(1450,731)]:
        for i in range(5):
            dx,dy = rng.uniform(-6,6),rng.uniform(-4,4)
            length = rng.uniform(2,8)
            Print(DECK+.024,scuff).line([(x+dx,y+dy),(x+dx+length,y+dy-.4*length)],rng.uniform(.16,.6))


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
        a = dial_marks(c)[round((len(c["states"])-1)*c["sample"])][0]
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
    frame = box(c["element"],x,y,w,h,DECK,DECK+3.6,steel,1.15)
    box("Switch well",x,y,w-4,h-4,DECK+3.58,DECK+3.75,recess,.25)
    # A ridge lies over the pin. The long molded ramp rises at one end as the other seats.
    across = w >= h
    direction = 1 if c["sample"] else -1
    reach = ((w if across else h)-7)/2
    half = max(2.8,((h if across else w)-8)/2)
    profile = [(-reach,3.8), (reach,3.8), (reach,14), (reach*.83,17),
               (reach*.26,14), (-reach*.33,9), (-reach,5.8)]
    verts = []
    for side in (-1,1):
        for u,z in profile:
            u *= direction
            a,b = (x+u,y+side*half) if across else (x+side*half,y-u)
            verts.append(point(a,b,DECK+z))
    n = len(profile)
    faces = [tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    if direction < 0:
        faces = [tuple(reversed(face)) for face in faces]
    cap = mesh("Hinged ivory rocker",verts,faces,ivory)
    bevel(cap,1.25)
    for d in (-1,1):
        a,b = (x,y+d*(half+1)) if across else (x+d*(half+1),y)
        disc("Visible rocker pivot",a,b,DECK+3.7,2.1,1.9,button_mat)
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


def toggle(c):
    x,y = c["pos"]
    body = ring(c["element"],x,y,DECK,8,5.2,4.4,steel)
    disc("Toggle bushing",x,y,DECK+.2,5.3,4.2,recess)
    p = Vector(point(x,y,DECK+4.5))
    d = (c["sample"]-.5)*20
    q = Vector(point(x+d if c["id"]=="note_priority" else x,
                     y-d if c["id"]!="note_priority" else y,DECK+18))
    mid = (p+q)/2
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=2.4*S,depth=(p-q).length,location=mid)
    lever = bpy.context.object
    for owner in list(lever.users_collection):
        owner.objects.unlink(lever)
    collection.objects.link(lever)
    lever.name = "Toggle lever"
    lever.rotation_euler = (q-p).to_track_quat("Z","Y").to_euler()
    lever.data.materials.append(button_mat)
    bevel(lever,.6)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=3.5*S,location=q)
    cap = bpy.context.object
    for owner in list(cap.users_collection):
        owner.objects.unlink(cap)
    collection.objects.link(cap)
    cap.data.materials.append(steel)
    for face in cap.data.polygons:
        face.use_smooth = True
    return body


quality_art = {
    "LO": ("hamster-wheel.png", "hamster-asleep.png"),
    "HI": ("ultra-lens-on.png",),
    "ULTRA": ("tesla-lens-on.png",),
}


def image_insert(path,x,y,z,r):
    image = bpy.data.images.load(str(path),check_existing=True)
    mat = bpy.data.materials.get(path.name)
    if mat is None:
        mat = bpy.data.materials.new(path.name)
        mat.use_nodes = True
        nodes,links = mat.node_tree.nodes,mat.node_tree.links
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        diffuse = nodes.new("ShaderNodeBsdfDiffuse")
        links.new(texture.outputs["Color"],diffuse.inputs["Color"])
        mix = nodes.new("ShaderNodeMixShader")
        links.new(texture.outputs["Alpha"],mix.inputs[0])
        links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
        links.new(diffuse.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],nodes.get("Material Output").inputs["Surface"])
    obj = mesh("CA-72 quality artwork", [point(px,py,z) for px,py in rectangle(x-r,y-r,2*r,2*r)],
               [(0,1,2,3)],mat)
    uv = obj.data.uv_layers.new()
    for corner,p in enumerate([(0,1),(1,1),(1,0),(0,0)]):
        uv.data[corner].uv = p


def quality(c):
    x,y = c["pos"]
    r = c["hit"][0]*.41
    ring_obj = ring(c["element"],x,y,DECK,r,r*.84,4.7,steel)
    state = c.get("quality","HI")
    disc("Quality shutter",x,y,DECK+.04,r*.86,1.1,recess)
    for i, name in enumerate(quality_art.get(state, ())):
        image_insert(ROOT/"crates/ca72-panel/assets/worn"/name,x,y,DECK+1.35+.1*i,r*(.78 if i==0 else .58))
    Print().text(x,y+r+12,state,10)
    return ring_obj


def lamp_glass(level):
    key = f"Indicator lens / {level:.2f}"
    if (existing := bpy.data.materials.get(key)):
        return existing
    tint = material(key,"#241913", .42, specular=.09)
    nodes, links = tint.node_tree.nodes, tint.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    # Generated XY is normalized to this individual lens. Project its centre to
    # the glass to mimic the focused filament and the scattered amber fringe.
    coord = nodes.new("ShaderNodeTexCoord")
    radius = nodes.new("ShaderNodeVectorMath")
    radius.operation = "DISTANCE"
    plane = nodes.new("ShaderNodeVectorMath")
    plane.operation = "MULTIPLY"
    plane.inputs[1].default_value = (1,1,0)
    links.new(coord.outputs["Generated"],plane.inputs[0])
    links.new(plane.outputs[0],radius.inputs[0])
    radius.inputs[1].default_value=(.5,.5,0)
    ramp = nodes.new("ShaderNodeValToRGB")
    links.new(radius.outputs["Value"],ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = (1,.83,.51,1)
    ramp.color_ramp.elements[1].position = .49
    ramp.color_ramp.elements[1].color = (.12,.013,.001,1)
    ramp.color_ramp.elements.new(.15).color = (1,.25,.026,1)
    ramp.color_ramp.elements.new(.35).color = (.64,.09,.004,1)
    links.new(ramp.outputs["Color"],bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 44*level**4 + 2.8*level*(1-level)
    return tint


def key_profile(c):
    x,y = c["pos"]
    w,h = c["hit"]
    is_black = c["kind"]=="black_key"
    outline = c.get("polygon",rectangle(x-w/2,y-h/2,w,h))
    if sum(a*d-b*cc for (a,b),(cc,d) in zip(outline,outline[1:]+outline[:1])) > 0:
        outline = outline[::-1]
    # Ring section: sidewall, overhanging front lip and broad chamfer. The slope
    # remains exposed to the orthographic camera, so depth reads in the editor.
    if is_black:
        rings = [(6,.94,1),(26,.94,1),(31,.91,.992),(39,.64,.938)]
    else:
        rings = [(4,.92,.998),(10,.92,.998),(13,.95,.997),(19,.88,.956)]
    n=len(outline)
    verts = []
    for z,sx,sy in rings:
        for a,b in outline:
            motion=7*(b-(y-h/2))/h if c["sample"] else 0
            verts.append(point(x+(a-x)*sx,y+(b-y)*sy,DECK+z-motion))
    last=n*(len(rings)-1)
    faces=[tuple(reversed(range(n))), tuple(range(last,last+n))]
    for start in range(0,last,n):
        faces.extend((start+i,start+(i+1)%n,start+(i+1)%n+n,start+i+n) for i in range(n))
    obj=mesh(c["element"],verts,faces,black_key if is_black else ivory)
    bevel(obj,.55)
    return obj


def fixture(c):
    x,y = c["pos"]
    name,kind,value = c["element"],c["kind"],c["sample"]
    if kind in ("knob","selector"):
        return knob(c)
    if kind == "rocker":
        return rocker(c)
    if kind == "toggle":
        return toggle(c)
    if kind == "wheel":
        return wheel(c)
    if kind in ("lamp","jack"):
        if kind == "jack":
            r = min(11,max(5,(c.get("hit") or (25,25))[0]*.38))
            disc("Socket opening",x,y,DECK+.04,r*.682,.08,recess)
            return ring(name,x,y,DECK,r,r*.58,min(3.6,r*.35),steel)
        if c["id"] == "quality_indicator":
            return quality(c)
        r = c.get("radius",11)
        light = float(value)
        ring_obj = ring(name,x,y,DECK,r,r*.65,min(2.8,r*.35),steel)
        spin("Smoked lamp lens",x,y,DECK+.65,[(r*.66,0,0),(r*.65,r*.26,0),
             (r*.55,r*.51,0),(r*.38,r*.67,0),(r*.04,r*.74,0)], lamp_glass(light))
        return ring_obj
    if kind == "slider":
        track = c["hit"][0]-8
        slot = box(name,x,y,track,9,DECK,DECK+.8,recess,1.1)
        thumb = x+(value-.5)*(track-20)
        box("Elevated slider stem",thumb,y,6,6,DECK,DECK+8.4,steel,1.4)
        box("Machined slider thumb",thumb,y,22,22,DECK+7,DECK+13,button_mat,2.3)
        for dy in (-5,0,5):
            Print(DECK+13.04).line([(thumb-5,y+dy),(thumb+5,y+dy)],1.2)
        return slot
    if kind == "button":
        width,height = c["hit"]
        w,h = max(14,width-4),max(12,height-4)
        stem = box(name,x,y,w+1,h+1,DECK,DECK+2.3,steel,1.1)
        z = DECK+(4.8 if value==1 else 11)
        box("Traveling button shoulder",x,y,w-1,h-1,DECK+2,z-1.4,skirt,1.45)
        box("Chamfered button cap",x,y,w-4,h-4,z-3,z,black_key,1.35)
        if c["label"]:
            row = ("rail",0) if c.get("rail") else (collection.name,round(y/13))
            obj = Print(z+.04,pale).text(x,y,c["label"],13)
            cap_labels.setdefault(row,[]).append((obj,w-4,h-4))
        return stem
    if kind == "readout":
        w,h = c.get("hit") or (240,32)
        w,h = max(13,w-4),max(11,min(86,h-4))
        obj = box(name,x,y,w,h,DECK,DECK+2.35,blue,min(1.5,h*.15))
        if not value:
            graph = c["id"]=="exp.response"
            Print(DECK+2.40,pale).line(trace_points(x,y,w,h,graph),.85)
        else:
            print_readout(c,x,y,w,h)
        return obj
    if kind == "badge":
        w = 280
        obj = box(name,x,y,w,57,DECK,DECK+3.2,blue,2.0)
        Print(DECK+3.24,pale).text(x,y,c["label"],39,title=True)
        for dx in [-126,126]:
            slot_screw(x+dx,y,3.5,DECK+3.2)
        return obj
    if kind == "grip":
        obj = box(name,x,y,25,14,DECK,DECK+.55,steel,.25)
        for d in [0,5,10]:
            Print(DECK+.59).line([(x+d-10,y+6),(x+10,y+d-10)],1.4)
        return obj
    if kind in ("white_key","black_key"):
        return key_profile(c)
    if kind == "overlay":
        obj = box(name,x,y,243,33,DECK,DECK+2.4,blue,.9)
        text = Print(DECK+2.44,pale).text(x,y,c["label"],14)
        obj.hide_render = text.hide_render = True
        return obj
    raise ValueError(kind)


glyphs = json.loads((ROOT/"design/concept/dot-glyphs.json").read_text())
pixels = material("Amber dot-matrix lettering", "#eea347", .6, emit=.21)


def dot_text(value,x,y,w,h):
    value=value.upper().replace("−","-").replace("–","-").replace("•",".").replace("·",".")
    pitch=min(h/9,w/(6*len(value)+3))
    verts,faces=[],[]
    for i,ch in enumerate(value):
        for row,bits in enumerate(glyphs.get(ch,glyphs["?"])):
            for col in range(5):
                if not bits & (1 << (4-col)):
                    continue
                cx=x+(6*i+col-(6*len(value)-2)/2)*pitch
                cy=y+(row-3)*pitch
                start=len(verts)
                verts.extend(point(cx+math.cos(j*math.tau/8)*pitch*.40,
                                   cy+math.sin(j*math.tau/8)*pitch*.40,DECK+2.44) for j in range(8))
                faces.append(tuple(range(start,start+8)))
    if verts:
        mesh("Live CA-72 display glyphs",verts,faces,pixels)


def print_readout(c,x,y,w,h):
    value = str(c["sample"])
    pen = Print(DECK+2.41,pale)
    if all(ch in "0123456789.-−" for ch in value):
        symbols = ("abcdef","bc","abdeg","abcdg","bcfg","acdfg","acdefg","abc","abcdefg","abcdfg")
        shape = dict(a=(-1,-2,1,-2),b=(1,-2,1,0),c=(1,0,1,2),d=(-1,2,1,2),
                     e=(-1,0,-1,2),f=(-1,-2,-1,0),g=(-1,0,1,0))
        scale = min(h*.136,w/(len(value)*4.7))
        for i,ch in enumerate(value):
            dx=x+(i-(len(value)-1)/2)*scale*3.1
            if ch==".":
                pen.circle(dx,y+scale*2,scale*.28)
                continue
            for segment in (symbols[int(ch)] if ch.isdigit() else "g"):
                a,b,cc,d = shape[segment]
                pen.line([(dx+a*scale,y+b*scale),(dx+cc*scale,y+d*scale)],scale*.29)
    elif c["id"] in ("value_tip","capacity") or c.get("page") or c.get("rail"):
        dot_text(value,x,y,w,h)
    else:
        pen.text(x,y,value,min(14,h*.6,w/max(1,len(value))*1.42))


# Break printed paths at real metal seams. Otherwise detached ink can appear above the joint.
class PlatePrint(Print):
    def __init__(self, poly):
        super().__init__()
        self.mask = poly

    def poly(self, points, color=None):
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
        return super().poly(points, color)

    def contains(self, x, y):
        return sum(min(v,w)<=y<max(v,w) and x<a+(b-a)*(y-v)/(w-v)
                   for (a,v),(b,w) in zip(self.mask,self.mask[1:]+self.mask[:1]))%2

    def text(self, x, y, *args, **kwargs):
        if self.contains(x,y):
            return super().text(x,y,*args,**kwargs)


def register(c):
    before = set(bpy.data.objects.keys())
    obj = fixture(c)
    if obj.name != c["element"] or obj.type != "MESH":
        raise RuntimeError(f"Scene element unresolved: {c['id']}")
    obj["manifest_id"] = c["id"]
    # Stage 2 renders each fixture's own objects as its sprite.
    obj["fixture_parts"] = sorted(set(bpy.data.objects.keys()) - before)
    obj["concept_states"] = ", ".join(c["states"])


def group(name):
    bucket = bpy.data.collections.new(name)
    scene.collection.children.link(bucket)
    return bucket


def build_main():
    global collection
    collection = group("Instrument and navigation rail")
    box("Folded steel instrument body",W/2,H/2,W,H,-34,-1,chassis,8)
    box("Folded return lip",W/2,H/2,W-13,H-13,-37,-28,steel,3)
    for x in [81,W-81]:
        for y in [77,H-77]:
            disc("Vibration isolator",x,y,-49,19,13,wheel_mat)
    polygons = list(plate_shapes())
    for name, points in polygons:
        sheet(f"Steel substrate / {name}",points,-.58,3.75,steel,1.05)
        sheet(f"Enamel / {name}",points,3.35,DECK,enamel,.63)
    blemishes(polygons)
    for x,y in [(33,119),(200,119),(33,600),(200,600),(229,119),(229,600),(501,119),
                (523,600),(764,119),(764,600),(789,119),(1069,119),(1069,600),(1092,119),
                (1299,119),(1299,600),(1324,119),(1324,600),(1467,119),(1467,600),
                (34,635),(1465,635),(1458,32)]:
        slot_screw(x,y)

    for _,poly in polygons:
        artwork(PlatePrint(poly))
    for c in CONTROLS:
        legends(Print(),c)
        register(c)
    return collection


def study_base(title):
    box("Steel study tray",750,382.5,1470,715,-18,0,chassis,5)
    box("Single enamel face",750,382.5,1434,678,0,DECK,enamel,.75)
    Print().text(55,78,title,30,title=True,align="left")
    Print().line([(54,110),(1446,110)],1.5,ACCENTS[2])


def build_page(name, controls):
    global collection, page_y
    collection = group(page_name(name))
    attached = name in RENDER
    page_y = H if attached else 0
    if attached:
        box("Lower chassis",W/2,BAY/2,W,BAY,-34,-1,chassis,3.5)
        box("Continuous lower enamel",W/2,BAY/2,1458,BAY-16,-.65,DECK,enamel,.8)
        page_ink(Print(),name,controls)
    else:
        study_base(page_name(name))
    pen = Print()
    if name=="keys":
        box("Recessed key well",713,256,1350,297,DECK,DECK+2.7,recess,2.4)
        for x in (41,1383):
            box("Beveled keyboard cheek",x,256,23,297,DECK,DECK+24,chassis,3.2)
        box("Key retainer",712,113,1345,13,DECK,DECK+26,chassis,2)
        box("Recessed front key rail",712,409,1345,13,DECK,DECK+11,chassis,2.8)
    elif name=="presets":
        for i,label in enumerate(("INIT PATCH", "BRASS ENVELOPE", "CERULEAN DRONE", "NOISE STUDY")):
            cy=163+i*58
            box("Preset matrix row",574,cy,1015,39,DECK,DECK+2.35,blue,1)
            dot_text(label,310,cy,430,28)
            dot_text("FACTORY" if i<2 else "MY PATCHES",849,cy,193,28)
    for c in controls:
        x,y = c["pos"]
        kind = c["kind"]
        if c["label"] and kind in ("knob","selector","toggle","rocker","wheel"):
            if kind in ("selector","knob"):
                pen.text(x,y+body_radius(c)+13,c["label"],12 if attached else 9)
            else:
                pen.text(x,y+c["hit"][1]/2+7,c["label"],10)
        if kind=="jack" and c["label"] and name!="macro":
            pen.text(x,y+17,c["label"],10)
        if kind=="readout" and c["sample"]!=c["label"] and c["label"]:
            if name=="standalone_settings" and c["hit"][0]>450 and c["kind"]=="readout" and x<900:
                pen.text(62,y,c["label"],13,align="left")
            elif (name not in ("macro","fx","presets")
                  and not (name=="global" and c["id"]!="global.voice_field")
                  and not (name=="lfo" and c["id"].endswith((".scope",".modulates")))):
                pen.text(x,y-c["hit"][1]/2-7,c["label"],11)
        register(c)
    page_y = 0
    return collection


def build_states():
    global collection
    collection = group("Hardware and interface states")
    study_base("CONTROL STATES  /  MECHANICAL TRAVEL & OPTICS")
    by_id = {c["id"]:c for c in CONTROLS}
    pen = Print()
    index = 0

    def example(x,y,id,caption, value, **overrides):
        nonlocal index
        index += 1
        source = by_id.get(id, {"id":id,"kind":"readout","hit":[220,32],"surface":"study",
                                "states":["sample"],"label":caption})
        c = source | {"pos":[x,y], "sample":value, "element":f"study.{index}"} | overrides
        fixture(c)
        if caption:
            pen.text(x,y+38,caption,12)

    for x,label,value in [(110,"OFF",0),(213,"ON",1)]:
        example(x,171,"osc1_on",label,value)
    for x,label,value in [(300,"BYPASSED",0),(415,"POWER",1)]:
        example(x,171,"power",label,value)
    for i,(label,level) in enumerate([("DARK",0),("LOW",.20),("MID",.55),("PEAK",1)]):
        example(555+i*95,171,"overload",label,level)
    for i,(label,level) in enumerate([("POWER OFF",0),("POWER ON",1)]):
        example(978+i*96,171,"power_lamp",label,level)
    for i,label in enumerate(("LO","HI","ULTRA")):
        example(1180+i*110,171,"quality_indicator","",.5,quality=label)
        example(1180+i*110,243,"quality",label,i/2)
    for i,name in enumerate(("LO","32′","16′","8′","4′","2′")):
        example(117+i*90,313,"osc1_range",name,i/5)
    for i,name in enumerate(("TRIANGLE","SHARK","SAW","SQUARE","WIDE","NARROW")):
        example(790+i*103,313,"osc1_waveform",name,i/5)
    for i in range(4):
        example(115+i*88,446,"filter_poles",f"{i+1} POLE",i/3)
        example(500+i*88,446,"filter_mode",("LOW","BAND","HIGH","NOTCH")[i],i/3)
    for i in range(2):
        label = ("RELEASED","PRESSED")[i]
        example(915+117*i,446,"button_minus",label,i,kind="button",hit=[42,26],label="−")
        example(1155+125*i,446,"button_plus",label,i,kind="button",hit=[42,26],label="+")
        example(923+123*i,552,"white_key_demo","WHITE  "+label,i,kind="white_key",hit=[28,53])
        example(1165+124*i,552,"black_key_demo","BLACK  "+label,i,kind="black_key",hit=[22,52])
    for i,(label,v) in enumerate((("MIN",0),("MID",.5),("MAX",1))):
        example(129+i*85,554,"cutoff",label,v)
        example(446+i*151,554,"fader_demo",label,v,kind="slider",hit=[130,25])
    example(215,662,"nameplate","REVERSE",0,label="Model DEEZ")
    example(618,662,"value_tip","HOVER / VALUE","CUTOFF FREQUENCY   −0.50",hit=[284,33])
    example(1040,662,"capacity","CAPACITY WARNING","4 IN REAL TIME  ·  EXPECT DROPOUTS",hit=[310,33])
    example(1360,655,"quality_indicator","",0,quality="SHUTTER")
    return collection


def build_motion():
    global collection
    collection = group("Performance motion and signal states")
    study_base("PERFORMANCE  /  CONTROL TRAVEL")
    by_id = {c["id"]:c for c in CONTROLS}
    pen = Print()
    def example(id, x, y, caption, value, **changes):
        c = by_id[id] | {"pos":[x,y], "sample":value, "element":f"study.motion.{id}.{x}.{y}"} | changes
        fixture(c)
        pen.text(x,y+75,caption,13)
        return c
    pen.text(165,141,"PITCH WHEEL",16,title=True)
    pen.text(590,141,"MOD WHEEL",16,title=True)
    pen.text(1115,141,"NOTE PRIORITY",16,title=True)
    for i,value in enumerate((0,.5,1)):
        example("pitch_wheel",65+i*100,235,("DOWN","DETENT","UP")[i],value)
        example("mod_wheel",477+i*114,235,("MINIMUM","MID","MAXIMUM")[i],value)
        example("note_priority",983+i*132,235,("LOW","LAST","HIGH")[i],value)
    pen.line([(54,337),(1446,337)],1.3,ACCENTS[2])
    pen.text(197,378,"VELOCITY",16,title=True)
    for x,text,value in [(105,"DARK",0),(191,"SIGNAL",.55),(279,"PEAK",1)]:
        example("velocity_lamp.1",x,442,text,value,radius=11)
    pen.text(610,378,"MODULATION OUTPUT",16,title=True)
    jack = by_id["velocity_jack"]
    for x,label in [(495,"OPEN"),(685,"CONNECTED")]:
        example(jack["id"],x,442,label,0,hit=[33,33])
    disc("Seated jack plug",685,442,DECK+2,7,18,steel)
    rubber = material("Patch plug insulation", "#34332d", .56)
    disc("Patch plug strain relief",685,442,DECK+16,5,16,rubber)
    pen.text(1125,378,"KEY & NAVIGATION TRAVEL",16,title=True)
    for i,state in enumerate(("RELEASED","PRESSED")):
        example("rail.keys",1030+190*i,442,state,i,hit=[83,49])
    pen.line([(54,558),(1446,558)],1.3,ACCENTS[2])
    for x,caption,kind in [(260,"CURRENT PRESET","INIT PATCH"),(695,"HOVERED PARAMETER","CUTOFF FREQUENCY -0.50"),
                            (1133,"REAL-TIME WARNING","EXPECT DROPOUTS")]:
        example("rail.name",x,633,caption,kind,hit=[310,45])
    return collection


main = build_main()
pages = {name:build_page(name, cs) for name,cs in page_controls().items()}
samples = build_states()
motion = build_motion()
# Evaluate text in one pass. Querying the whole dependency graph after every
# caption made the overlay studies much slower to build.
depsgraph = bpy.context.evaluated_depsgraph_get()
bounds = {}
for obj in ink_text:
    corners = obj.evaluated_get(depsgraph).bound_box
    xs,ys = [v[0] for v in corners],[v[1] for v in corners]
    bounds[obj.name] = (min(xs),max(xs),min(ys),max(ys))
capped = set()
for row in cap_labels.values():
    factor=1
    for obj,w,h in row:
        l,r,b,t=bounds[obj.name]
        if r>l and t>b:
            factor=min(factor,w*S*.76/(r-l),h*S*.59/(t-b))
    for obj,w,h in row:
        l,r,b,t=bounds[obj.name]
        obj.scale *= factor
        obj.location.x -= (l+r)*factor/2
        obj.location.y -= (b+t)*factor/2
        capped.add(obj.name)
        assert (r-l)*factor <= w*S*.761
for obj in ink_text:
    _,_,bottom,top = bounds[obj.name]
    if obj.name not in capped:
        obj.location.y -= (bottom+top)/2
print(f"Cap lettering audit: {len(capped)} measured labels, shared row sizes, at least 12% side padding",flush=True)
expected = {c["id"] for c in INVENTORY}
mapped = [o["manifest_id"] for o in scene.objects if "manifest_id" in o]
assert len(mapped) == len(set(mapped)), "duplicate canonical elements in scene"
assert set(mapped) == expected, (expected-set(mapped),set(mapped)-expected)
print(f"Scene audit: {len(mapped)} named control elements", flush=True)
if "--check-only" in ARGS:
    sys.exit(0)
collection = scene.collection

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
    collection.objects.link(obj)
    obj.location = location
    aim(obj,(0,0,0))


softbox("Broad key",(-.26,.34,.48),14,.72,.29,(1,.954,.86))
softbox("Neutral fill",(.41,-.31,.37),5,.65,.44,(.88,.94,1))
softbox("Edge strip",(.10,.39,.16),4,.73,.12,(.96,.98,1))

scene.render.engine = "CYCLES"
draft = "--draft" in ARGS
cpu = draft or "--cpu" in ARGS
scene.cycles.samples = 10 if draft else 32
scene.cycles.use_denoising = True
if not cpu:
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

compositor = bpy.data.node_groups.new("Indicator glow", "CompositorNodeTree")
scene.compositing_node_group = compositor
compositor.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
source = compositor.nodes.new("CompositorNodeRLayers")
glare = compositor.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Threshold"].default_value = 2.0
glare.inputs["Size"].default_value = .22
glare.inputs["Strength"].default_value = .32
output = compositor.nodes.new("NodeGroupOutput")
compositor.links.new(source.outputs["Image"],glare.inputs["Image"])
compositor.links.new(glare.outputs["Image"],output.inputs["Image"])

if "--scene-only" in ARGS:
    # design/stage2/export_stage2.py builds the lit scene this way and renders it itself.
    raise SystemExit(0)

views = [
    ("hero", main, (0,0,1.05), .788, (3000,1570)),
    ("front-4k", main, (0,0,1.05), W*S, (3840,round(3840*H/W))),
    ("hero-angled", main, (.31,-.57,.85), .96, (2880,1863)),
    ("states", samples, (.057,-.30,1.04), .84, (3400,2170)),
    ("states-motion", motion, (.12,-.38,1.04), .89, (2200,1460)),
]
views += [(f"pages/{name}", pages[name], (0,-BAY*S/2,1.05), W*S,
           (3840,round(3840*(H+BAY)/W))) for name in RENDER]
(OUT/"pages").mkdir(exist_ok=True)
cameras = {}
for label,_,location,scale,_ in views:
    camera = bpy.data.objects.new(label,bpy.data.cameras.new(label))
    scene.collection.objects.link(camera)
    camera.location = location
    if abs(location[0])>1e-6:
        aim(camera,(0,0,-.005))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    cameras[label] = camera

selection = next((arg.split("=",1)[1].split(",") for arg in ARGS if arg.startswith("--views=")), None)
for label,visible,_,_,wh in views:
    if selection and label not in selection:
        continue
    for bucket in [main,samples,motion,*pages.values()]:
        showing = bucket == visible or (bucket == main and label.startswith("pages/"))
        bucket.hide_render = not showing
        bucket.hide_viewport = not showing
    scene.camera = cameras[label]
    scene.render.resolution_x,scene.render.resolution_y = wh
    scene.render.resolution_percentage = 38 if draft else 100
    page_view = label.startswith("pages/")
    scene.cycles.samples = 9 if draft else (10 if page_view else 18) if cpu else (18 if page_view else 28)
    scene.render.filepath = str(OUT/f"{label}.png")
    if (label == "hero" or "--save-scene" in ARGS) and not draft:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"concept.blend"))
    bpy.ops.render.render(write_still=True)
