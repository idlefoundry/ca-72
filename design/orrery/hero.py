"""Build the Brass Orrery concept in Blender 5 and render two cameras in Cycles."""
from itertools import groupby
from math import ceil, cos, hypot, pi, radians, sin
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import BY_ID, CENTER, COLORS, CONTROLS, HEIGHT, INK, LIP, RADIUS, SIDE, STRIP, WIDTH
from layout import polar, verify_layout

M = .00030
FACE = .035
STRIP_FACE = .024
APERTURE = (792, 724)
REPO = Path(__file__).resolve().parents[2]


def point(x, y, z):
    return ((x-WIDTH/2)*M, (HEIGHT/2-y)*M, z)


def rgb(value):
    value = value.removeprefix("#")
    srgb = [int(value[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in srgb) + (1,)


def material(name, color, metallic, rough, *, wear=None, grain=None, anisotropy=0,
             transmission=0, emission=0, sheen=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb(color)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = rgb(color)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Anisotropic"].default_value = anisotropy
    shader.inputs["Transmission Weight"].default_value = transmission
    shader.inputs["IOR"].default_value = 1.48
    shader.inputs["Emission Color"].default_value = rgb(color)
    shader.inputs["Emission Strength"].default_value = emission
    shader.inputs["Sheen Weight"].default_value = sheen
    if not wear and not grain:
        return mat
    coord = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    if wear:
        mottling = nodes.new("ShaderNodeTexNoise")
        mottling.inputs["Scale"].default_value = 11.0
        mottling.inputs["Detail"].default_value = 4.0
        links.new(coord, mottling.inputs["Vector"])
        patina = nodes.new("ShaderNodeValToRGB")
        patina.color_ramp.elements[0].position = .25
        patina.color_ramp.elements[0].color = rgb(wear)
        patina.color_ramp.elements[1].position = .73
        patina.color_ramp.elements[1].color = rgb(color)
        links.new(mottling.outputs["Fac"], patina.inputs[0])
        links.new(patina.outputs[0], shader.inputs["Base Color"])
        variation = nodes.new("ShaderNodeMapRange")
        variation.inputs["To Min"].default_value = rough-.035
        variation.inputs["To Max"].default_value = rough+.044
        links.new(mottling.outputs["Fac"], variation.inputs[0])
        links.new(variation.outputs[0], shader.inputs["Roughness"])
    if grain:
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = grain
        links.new(coord, scale.inputs[0])
        abrasion = nodes.new("ShaderNodeTexNoise")
        abrasion.inputs["Scale"].default_value = 1.0
        abrasion.inputs["Detail"].default_value = 2.1
        links.new(scale.outputs[0], abrasion.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .16
        bump.inputs["Distance"].default_value = .000062
        links.new(abrasion.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


def mesh(name, verts, faces, mats, loc):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    for mat in mats:
        data.materials.append(mat)
    return obj


def lathe(name, x, y, z, profile, mats, *, n=128, flutes=0, band=None, turned=()):
    """Spin a closed section with radii in layout units and Z in metres."""
    verts, loops = [], []
    for i, (radius, height, _) in enumerate(profile):
        loops.append([])
        for k in range(n if radius else 1):
            theta = 2*pi*k/n
            notch = (1-cos(flutes*theta))*.5 if flutes and i in turned else 0
            r = (radius-notch*(band or 0))*M
            loops[-1].append(len(verts))
            verts.append((r*cos(theta), r*sin(theta), height))
    faces, ids = [], []
    for i, (a, b) in enumerate(zip(loops, loops[1:]+loops[:1])):
        if len(a) == len(b) == 1:
            continue
        for k in range(n):
            k1 = (k+1) % n
            if len(a) == 1:
                face = (a[0], b[k1], b[k])
            elif len(b) == 1:
                face = (a[k], a[k1], b[0])
            else:
                face = (a[k], a[k1], b[k1], b[k])
            faces.append(face)
            ids.append(profile[i][2])
    obj = mesh(name, verts, faces, mats, point(x, y, z))
    for face, index in zip(obj.data.polygons, ids):
        face.material_index = index
        face.use_smooth = abs(face.normal.z) < .9998
    return obj


def round_outline(w, h, radius, n=12):
    outline = []
    for i, (cx, cy) in enumerate([(w/2-radius, h/2-radius), (-w/2+radius, h/2-radius),
                                  (-w/2+radius, -h/2+radius), (w/2-radius, -h/2+radius)]):
        for k in range(n+1):
            angle = (i + k/n)*pi/2
            outline.append(((cx+radius*cos(angle))*M, (cy+radius*sin(angle))*M))
    return outline


def extrude(name, outline, location, height, mat, bevel=0):
    count = len(outline)
    verts = [(x,y,z) for z in (0,height) for x,y in outline]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
    faces += [(k, (k+1)%count, count+(k+1)%count, count+k) for k in range(count)]
    obj = mesh(name, verts, faces, [mat], location)
    if bevel:
        bevel_mesh(obj, bevel)
    return obj


def bevel_mesh(obj, amount):
    bevel = obj.modifiers.new("Machined edges", "BEVEL")
    bevel.width = amount
    bevel.segments = 3
    normals = obj.modifiers.new("Weighted face normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True


def block(name, x, y, w, h, z, height, mat, radius=4, bevel=.00055):
    return extrude(name, round_outline(w, h, radius), point(x,y,z), height, mat, bevel)


def plate(name, bounds, radius, z, height, mat):
    x0, y0, x1, y1 = bounds
    return block(name, (x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0,
                 z, height, mat, radius, .0016)


def wire(name, coordinates, width, mat, z):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = width*M/2
    data.bevel_resolution = 1
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(len(coordinates)-1)
    for p, (x,y) in zip(spline.points, coordinates):
        p.co = (*point(x,y,z), 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def letters(name, value, x, y, z, size, mat, font):
    data = bpy.data.curves.new(name, "FONT")
    data.body = value
    data.align_x = "CENTER"
    data.size = size*M
    data.font = font
    data.resolution_u = 8
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    # Use the actual glyph bounds to set the vertical centre.
    bpy.context.view_layer.update()
    ymin = min(v[1] for v in obj.bound_box)
    ymax = max(v[1] for v in obj.bound_box)
    wx, wy, _ = point(x,y,z)
    obj.location = (wx, wy-(ymin+ymax)/2, z)
    return obj


def under(name, x, y, r, z, mat):
    return lathe(name, x, y, z, [(0,0,0), (r-2,0,0), (r,.001,0),
                 (r,.0028,0), (r-3,.004,0), (0,.004,0)], [mat])


def screw(name, x, y, z, r, angle):
    # Two bevelled head lobes leave a real slot down to the collar.
    under(name+" counterbore", x, y, r+1.5, z-.003, DARK_BRASS)
    for side in (-1, 1):
        outline = [(0.92*r*cos(radians(a))*M, 0.92*r*sin(radians(a))*M)
                   for a in range(9, 172, 9)]
        obj = extrude(name+" slotted head", outline, point(x, y, z-.0005), .0015,
                      BRASS, .00023)
        obj.rotation_euler.z = angle + (pi if side < 0 else 0)


def knob(c, angle):
    name = c["element"]
    x, y = c["pos"]
    width = c["hit"][0]
    r = width*.47
    large = c["id"] == "cutoff"
    height = .032 if large else (.026 if width > 90 else .022)
    under(name+" / velvet seat", x, y, r+2, FACE-.002, VELVET)
    profile = [(0,.001,0), (r*.91,.001,1), (r,.0025,1), (r,.0045,1),
               (r*.94,.006,0), (r*.75,.0064,1), (r*.73,.009,1),
               (r*.72,height-.003,1), (r*.67,height-.001,2), (r*.60,height,2),
               (r*.57,height-.00045,0), (0,height-.00045,0)]
    obj = lathe(name, x, y, FACE, profile, [CAP, BRASS, EDGE], n=192, flutes=48,
                band=2.8, turned=(6,7))
    obj.rotation_euler.z = -radians(angle)
    # A recessed turning ring and inlaid radial index on the top disc.
    for factor in (.42, .56):
        rr = r*factor
        lathe(name+" / turning ring", x,y,FACE+height-.00045,
              [(rr,0,0),(rr+.6,0,0),(rr+.6,.00013,0),(rr,.00013,0)], [DARK_BRASS])
    ix, iy = polar(x,y,r*.43,angle)
    index = block(name+" / index", ix,iy,3.9,r*.36,FACE+height-.00035,.0006,IVORY,1.6,.00018)
    index.rotation_euler.z = -radians(angle)


def selector(c, angle):
    name = c["element"]
    x, y = c["pos"]
    r = c["hit"][0]*.46
    under(name+" / counterbore", x,y,r+1,FACE-.002, VELVET)
    lathe(name, x,y,FACE,
          [(0,.001,0),(r*.96,.001,1),(r,.003,1),(r*.96,.005,0),
           (r*.59,.007,1),(r*.49,.013,2),(r*.44,.017,2),(0,.017,2)],
          [DARK_BRASS, BRASS, CAP])
    outline = [(-11,-12), (11,-12), (10,15), (0,37), (-10,15)]
    lever = extrude(name+" / pointer", [(u*M,v*M) for u,v in outline],
                   point(x,y,FACE+.015), .005, BRASS, .0010)
    lever.rotation_euler.z = -radians(angle)
    ix, iy = polar(x,y,24,angle)
    marker = block(name+" / index", ix,iy,3,14,FACE+.020,.00045,IVORY,1.3,.00015)
    marker.rotation_euler.z = -radians(angle)


def rocker(c):
    name = c["element"]
    x, y = c["pos"]
    w, h = c["hit"]
    vertical = h > w
    on = c["id"] in {"power", "osc1_on", "osc2_on", "main_output", "osc3_control",
                       "keyboard_control_1", "decay_on", "filter_mod"}
    block(name+" / brass frame", x,y,w*.98,h*.91,FACE-.0002,.0025,BRASS,7)
    block(name+" / hinge recess", x,y,w*.85,h*.76,FACE+.0024,.0008,VELVET,4)
    obj = block(name,x,y,w*.73,h*.64,FACE+.005,.0035,CAP if on else DARK_BRASS,4)
    tilt = radians(12 if on else -12)
    obj.rotation_euler.x = tilt if vertical else 0
    obj.rotation_euler.y = 0 if vertical else tilt
    # Four grip flutes sit on the lever surface and move with it.
    for k in range(-2, 3):
        dx, dy = (0, k*4.0) if vertical else (k*4, 0)
        flute = block(name+" / grip", x+dx,y+dy,w*.48 if vertical else 1.8,
                      1.8 if vertical else h*.40,FACE+.0082,.00055,
                      EDGE if on else BRASS,.65,.00016)
        flute.rotation_euler = obj.rotation_euler
        flute.location.z -= sin(tilt)*(dx+dy)*M


def wheel(c):
    name = c["element"]
    x,y = c["pos"]
    w,h = c["hit"]
    block(name+" / frame", x,y,w,h*.98,FACE-.001,.003,BRASS,9)
    block(name+" / well", x,y,w*.87,h*.92,FACE+.002,.001,VELVET,8)
    # A drum turns around the horizontal axle below the face. Only the upper arc projects.
    obj = lathe(name,x,y,FACE-.002,[(0,-w*.29*M,0),(h*.42,-w*.29*M,1),
                (h*.45,-w*.26*M,0),(h*.45,w*.26*M,1),(h*.42,w*.29*M,0),(0,w*.29*M,0)],
                [CAP,BRASS],n=144,flutes=36,band=2.5,turned=(2,3))
    obj.rotation_euler.y = pi/2
    for a in range(-65, 66, 13):
        angle = radians(a)
        rib = block(name+" / tread",x,y+sin(angle)*h*.45,w*.57,3,
                    FACE-.002+cos(angle)*h*.45*M,.0010,DARK_BRASS,1,.0002)
        rib.rotation_euler.x = angle
    block(name+" / position mark",x,y,w*.24,3,FACE-.002+h*.45*M+.0010,.0006,IVORY,1)


def socket(c):
    name = c["element"]
    x,y = c["pos"]
    r = c["hit"][0]*.40
    under(name+" / well",x,y,r,FACE-.0025,VELVET)
    lathe(name,x,y,FACE,[(r*.58,0,0),(r,0,0),(r,.002,1),(r*.83,.004,1),
                        (r*.61,.004,0),(r*.51,.002,0)],[DARK_BRASS,BRASS],n=96)


def lamp(c):
    name = c["element"]
    x,y = c["pos"]
    r = c["hit"][0]*.46
    lathe(name+" / bezel",x,y,FACE,[(r*.64,0,0),(r,0,0),(r,.0025,1),(r*.9,.0043,0),
          (r*.67,.0043,0),(r*.63,.002,0)],[BRASS,EDGE])
    under(name+" / illuminated reflector",x,y,r*.64,FACE,LIT if c["id"]=="power_lamp" else AMBER)
    lathe(name,x,y,FACE,[(0,.003,0),(r*.67,.003,0),(r*.69,.0048,0),
                        (r*.60,.007,0),(r*.36,.0083,0),(0,.0087,0)],[LENS])


def strip_part(c):
    id, kind = c["id"], c["kind"]
    x,y = c["pos"]
    w,h = c["hit"]
    name = c["element"]
    if kind == "slider":
        block(name+" / channel",x,y,w-26,17,STRIP_FACE,.0015,BRASS,7)
        block(name+" / track",x,y,w-30,10,STRIP_FACE+.001,.0012,VELVET,4)
        thumb_x = x-(w-26)/2+12
        under(name,thumb_x,y,15,STRIP_FACE+.001,BRASS)
        under(name+" / stem",thumb_x,y,7,STRIP_FACE+.002,CAP)
    else:
        mat = GLASS_DARK if kind == "display" else CAP
        block(name+" / rebated brass rim",x,y,w,h,STRIP_FACE-.001,.0014,DARK_BRASS,7)
        block(name,x,y,w-5,h-5,STRIP_FACE+.0004,
              .003 if kind in ("button","switch") else .0013, mat,6)


def light(name, pos, target, energy, size, size_y, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "RECTANGLE"
    data.size, data.size_y = size, size_y
    data.color = color
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def camera(name, location, target, width):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = width
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


def set_cycles(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 18
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .052
    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 8
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.22
    if "--cpu" in sys.argv:
        scene.cycles.device = "CPU"
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    devices = [device for device in prefs.devices if device.type == "OPTIX"]
    if not devices:
        raise RuntimeError("No OptiX device found on the concept render host")
    for device in prefs.devices:
        device.use = device in devices
    scene.cycles.device = "GPU"


def make_body():
    plate("Case / blued steel deck",LIP,54,.0005,.018,CASE)
    plate("Case / lower machined seam",(50,63,2352,1524),51,.005,.002,DARK_BRASS)
    plate("Sidecar / brass edge",(1406,61,2359,1356),35,.018,.004,BRASS)
    plate("Sidecar / blued face",SIDE,34,.022,FACE-.0224,STEEL)
    plate("Voice strip / brass flange",(43,1376,2359,1531),28,.018,.003,BRASS)
    plate("Voice strip / blued face",STRIP,24,.021,STRIP_FACE-.021,STEEL)
    r = RADIUS
    lathe("Astrolabe / spun shell",*CENTER,.017,
          [(0,0,0),(r-8,0,0),(r+5,.002,1),(r+8,.006,1),(r+7,.008,1),
           (r+3,.009,0),(r,.011,0),(r,.014,1),(r-4,.016,1),(r-7,.018,2),
           (r-13,.018,2),(r-17,.016,0),(r-20,.017,0),(0,.018,0)],
          [STEEL,BRASS,VELVET],n=480)
    for k,a in enumerate((15,55,106,142,182,218,257,308,346)):
        x,y = polar(*CENTER,RADIUS-10,a)
        screw(f"Chapter ring screw {k+1}",x,y,FACE+.0007,7,radians(17+k*41))
    for k,(x,y) in enumerate(((1445,105),(2315,105),(1445,1315),(2315,1315),
                              (81,1411),(81,1496),(2315,1411))):
        screw(f"Case screw {k+1}",x,y,STRIP_FACE if y>1380 else FACE,7,radians(k*49+8))


def make_aperture():
    x,y = APERTURE
    lathe("Filter aperture / velvet outer seal",x,y,FACE-.001,
          [(108,0,0),(129,0,0),(129,.003,0),(124,.006,0),(109,.005,0)],[VELVET],n=224)
    lathe("Filter aperture / retaining rim",x,y,FACE,
          [(103,0,0),(121,0,0),(123,.002,1),(121,.005,1),(116,.007,1),
           (110,.007,0),(106,.004,0)], [BRASS,EDGE], n=224)
    lathe("Filter aperture / smoked blue bevel glass",x,y,FACE,
          [(49,.0014,0),(111,.0014,0),(112,.0035,0),(109,.0057,0),
           (106,.0063,0),(52,.0063,0),(49,.0048,0)],[BLUE_GLASS],n=224)
    for r in (61, 94, 104):
        lathe("Filter aperture / optical reticle",x,y,FACE+.0011,
              [(r,0,0),(r+.7,0,0),(r+.7,.0002,0),(r,.0002,0)],[DARK_BRASS],n=190)
    for angle in range(0,360,15):
        a,b = polar(x,y,95,angle), polar(x,y,103,angle)
        wire("Aperture graticule",[a,b],1.2,DARK_BRASS,FACE+.0014)


def substrate(x, y):
    if y > STRIP[1]:
        return STRIP_FACE
    if hypot(x-CENTER[0], y-CENTER[1]) <= RADIUS:
        return FACE
    if SIDE[0] <= x <= SIDE[2] and SIDE[1] <= y <= SIDE[3]:
        return FACE-.0004
    return .0185


def make_ink():
    fonts = {
        "bold": bpy.data.fonts.load(str(REPO/"third_party/tex-gyre-adventor/texgyreadventor-bold.otf")),
        "stock": bpy.data.fonts.load(str(REPO/"third_party/tex-gyre-adventor/texgyreadventor-regular.otf")),
        "title": bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
    }
    inks = {tone: material("Inlaid "+tone,color,.30,.51,emission=.21 if tone!="muted" else .055)
            for tone,color in COLORS.items()}
    for mark in INK:
        if mark[0] == "text":
            value,x,y,size,tone,font = mark[1:]
            z = substrate(x,y)+.00045
            if y > STRIP[1]:
                z = STRIP_FACE + (.00365 if value in ("MONO","OFF","+","−") else .002)
            elif value == "CA-72":
                z = FACE+.003
            elif value in ("CUTOFF","FILTER"):
                z = FACE+.0066
            # Adventor's Blender curve size is larger than its cap height. Keep the
            # engraved captions readable when the orthographic frame is fit to 1380 px.
            scale = 1.0 if font == "title" else (1.13 if font == "stock" or size < 16 else 1.27)
            letters("Inlay / "+value,value,x,y,z,size*scale,inks[tone],fonts[font])
        else:
            pts,tone,width = mark[1:]
            # The feedback trace crosses from the sidecar onto the deck and dial.
            # Clip dashes at the machined step so they never float across a seam.
            heights = {substrate(*p) for p in pts}
            if len(heights) == 1:
                wire("Inlay / "+tone,pts,width,inks[tone],heights.pop()+.00015)
            else:
                subdivided = [pts[0]]
                for (x,y),(u,v) in zip(pts,pts[1:]):
                    count = max(1,ceil(hypot(u-x,v-y)/2))
                    subdivided.extend((x+(u-x)*i/count,y+(v-y)*i/count) for i in range(1,count+1))
                for z,samples in groupby(subdivided, key=lambda p: substrate(*p)):
                    section = list(samples)
                    if len(section) > 1:
                        wire("Inlay / "+tone,section,width,inks[tone],z+.00015)
    c = BY_ID["value_tip"]
    # The display is drawn only on demand. Include its hardware and stock type in the scene.
    x,y = c["pos"]
    tip = block(c["element"],x,y,*c["hit"],.069,.002,GLASS_DARK,7)
    label = letters("Tooltip / sample value",c["label"],x,y,.0715,22,IVORY,fonts["stock"])
    tip.hide_render = label.hide_render = True
    tip.hide_set(True)
    label.hide_set(True)


def make_controls():
    rng = random.Random(72)
    for c in CONTROLS:
        id, kind = c["id"], c["kind"]
        x,y = c["pos"]
        w,h = c["hit"]
        if c["surface"] == "strip":
            strip_part(c)
        elif kind == "knob":
            knob(c, -24 if id=="cutoff" else rng.choice([-96,-66,-31,0,22,41,66]))
        elif kind == "selector":
            selector(c, (-50.25,-16.75,16.75)[rng.randrange(3)])
        elif kind == "switch":
            rocker(c)
        elif kind == "wheel":
            wheel(c)
        elif kind == "socket":
            socket(c)
        elif kind == "lamp":
            lamp(c)
        elif kind == "badge":
            block(c["element"],x,y,w,h,FACE,.0026,VELVET,7)
            block(c["element"]+" / rim",x,y,w+10,h+10,FACE-.0009,.001,BRASS,9)
            screw("Badge screw left",x-w/2+17,y,FACE+.0026,5,.4)
            screw("Badge screw right",x+w/2-17,y,FACE+.0026,5,1.8)
        elif kind == "grip":
            block(c["element"],x,y,w,h,STRIP_FACE,.0012,CASE,5)
            for delta in (10,20,30):
                wire("Resize grip / ridge",[(x+16-delta,y+16),(x+16,y+16-delta)],2.2,BRASS,STRIP_FACE+.0015)
        elif kind != "tooltip":
            raise ValueError(f"Unhandled concept component {kind}")


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    verify_layout()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    CASE = material("Case hardened blue steel","18262d",.64,.52,wear="15232a",grain=(1600,2300,400))
    STEEL = material("Blued steel • intermittent dark oxide","253944",.88,.47,wear="20333f",
                     grain=(580,2100,230),anisotropy=.23)
    BRASS = material("Satin turned brass • patinated","b39360",.91,.33,wear="8c7248",
                     grain=(132,530,335),anisotropy=.32)
    EDGE = material("Hand-polished brass chamfers","d0b07b",.88,.24,wear="997749",grain=(98,420,170))
    DARK_BRASS = material("Oxidised brass in recesses","786243",.77,.47,wear="3e3124",
                          grain=(94,450,200))
    CAP = material("Blued and finely brushed steel knobs","253a47",.91,.39,wear="1b2b33",
                   grain=(160,640,230),anisotropy=.35)
    VELVET = material("Petrol velvet seal","162629",0,.85,wear="121a1c",
                      grain=(342,401,500),sheen=.62)
    IVORY = material("Ivory index enamel","efe1c5",.12,.38,emission=.19)
    GLASS_DARK = material("Smoked readout glass","17272e",.28,.28)
    BLUE_GLASS = material("Blue smoke optical glass","99c0c6",0,.084,transmission=.96)
    LENS = material("Amber jewel glass","eaac60",0,.22,transmission=.84)
    AMBER = material("Dark amber reflector","6f3916",.65,.34,emission=.18)
    LIT = material("Lit amber reflector","f39a31",.36,.35,emission=2.8)

    make_body()
    make_aperture()
    make_controls()
    make_ink()
    missing = [c["element"] for c in CONTROLS if bpy.data.objects.get(c["element"]) is None]
    if missing:
        raise RuntimeError(f"Missing scene elements {missing}")
    print(f"{len(CONTROLS)} named control elements present in the concept scene", flush=True)

    backdrop = material("Studio cloth","1a2026",.03,.86,wear="10161c",grain=(665,615,100))
    block("Studio ground",WIDTH/2,HEIGHT/2,10000,10000,-.012,.009,backdrop,75,.001)
    light("Warm oblong key",(-.37,.13,.44),(.02,-.03,.01),9,.53,.29,(1,.89,.75))
    light("Cool broad fill",(.22,.21,.57),(.02,.04,.02),7,.62,.37,(.79,.9,1))
    light("Low raking rim",(.15,-.37,.22),(.02,.01,.015),6,.61,.14,(1,.78,.55))
    light("Silver edge",(.52,-.03,.36),(.06,-.08,0),5,.27,.47,(.78,.87,1))

    scene = bpy.context.scene
    world = scene.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value = (.34,.39,.48,1)
    world.inputs["Strength"].default_value = .19
    set_cycles(scene)
    front = camera("Front · 0° orthographic",(0,0,1.6),(0,0,0),WIDTH*M)
    angled = camera("Angled · hardware study",(.49,-.89,1.56),(0,0,.018),.88)
    scene.camera = front
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2480
    scene.render.filepath = str(out/"hero.png")
    draft = "--draft" in sys.argv
    if draft:
        scene.render.resolution_percentage = 33
        scene.cycles.samples = 10
    else:
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/"brass-orrery.blend"))
    if "--build-only" in sys.argv:
        sys.exit(0)
    bpy.ops.render.render(write_still=True)
    scene.camera = angled
    scene.render.resolution_x = 3200
    scene.render.resolution_y = 2250
    scene.render.filepath = str(out/"hero-angled.png")
    bpy.ops.render.render(write_still=True)
