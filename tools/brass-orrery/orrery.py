"""The Brass Orrery. Blender 5.1.2, Wave 1 assembly split into orthographic passes.
Dimensions in the workshop are in the orthographic image's pixel pitch.
"""

import json
import math
import os
import random
import time
from math import acos, atan2, cos, pi, radians, sin, tan, tau
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector
from mathutils.geometry import delaunay_2d_cdt

begin = time.perf_counter()
root = Path(__file__).resolve().parent
work = Path(os.environ["ORRERY_WORK"])
os.chdir(root)
S = json.loads(Path("spec.json").read_text())
W, H, U = S["width"], S["height"], S["scale_m_per_unit"]
C = S["controls"]
CX, CY = C["cutoff"]["pos"]


def xyz(x, y, z):
    return ((x - W / 2) * U, (H / 2 - y) * U, z * U)


def polar(x, y, r, a):
    return x + r * sin(radians(a)), y - r * cos(radians(a))


def rgb(c):
    v = tuple(int(c[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(j / 12.92 if j < 0.04045 else ((j + 0.055) / 1.055) ** 2.4 for j in v) + (1,)


random.seed(72)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
backend = os.environ.get("CYCLES_DEVICE", "METAL")
pref.compute_device_type = backend
pref.refresh_devices()
for gpu in pref.devices:
    gpu.use = gpu.type == backend
devices = [d.name for d in pref.devices if d.use]
assert devices, f"This scene requires a {backend} GPU"
sc.cycles.device = "GPU"
print(backend, "enabled:", devices, flush=True)
sc.world = bpy.data.worlds.new("Blue hour")
sc.world.use_nodes = True
back = sc.world.node_tree.nodes.get("Background")
back.inputs[0].default_value = (0.37, 0.46, 0.60, 1)
back.inputs[1].default_value = 0.19
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.47
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 20
sc.cycles.max_bounces = 7
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 4
sc.cycles.caustics_refractive = True
sc.cycles.caustics_reflective = True
sc.cycles.transmission_bounces = 6
sc.cycles.sample_clamp_indirect = 5
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.012
sc.render.film_transparent = False
sc.render.use_persistent_data = True
sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
sc.cycles.filter_width = 1.22
# The three maps are UV-projected only onto the physical stock that bears a legend.
maps = {}
for part in ("albedo", "bump", "roughness"):
    t = bpy.data.images.load(str(work / (part + ".png")))
    if part != "albedo":
        t.colorspace_settings.name = "Non-Color"
    maps[part] = t
printed = set()


def material(
    name,
    color,
    metal,
    rough,
    *,
    etch=False,
    grain=0,
    aniso=0,
    coat=0,
    glass=0,
    lit=0,
    wood=None,
    turn=False,
    stone=None,
):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = nodes["Principled BSDF"]
    i = bs.inputs

    def node(kind):
        return nodes.new("ShaderNode" + kind)

    def mix(a, b, f):
        q = node("MixRGB")
        for j, v in enumerate([f, a, b]):
            if isinstance(v, (tuple, list, float, int)):
                q.inputs[j].default_value = v
            else:
                link(v, q.inputs[j])
        return q.outputs[0]

    def mul(a, b, op="MULTIPLY"):
        q = node("Math")
        q.operation = op
        for j, v in enumerate([a, b]):
            if type(v) in (int, float):
                q.inputs[j].default_value = v
            else:
                link(v, q.inputs[j])
        return q.outputs[0]

    def scale(vec, k):
        n = node("VectorMath")
        n.operation = "MULTIPLY"
        link(vec, n.inputs[0])
        n.inputs[1].default_value = k
        return n.outputs["Vector"]

    def noise(vec, h, detail=3, dist=0):
        n = node("TexNoise")
        n.inputs["Scale"].default_value = h
        n.inputs["Detail"].default_value = detail
        n.inputs["Distortion"].default_value = dist
        link(vec, n.inputs["Vector"])
        return n.outputs[0]

    def bump(h, strength, d, prev=None):
        n = node("Bump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = d * U
        link(h, n.inputs["Height"])
        if prev is not None:
            link(prev, n.inputs["Normal"])
        return n.outputs["Normal"]

    i["Base Color"].default_value = rgb(color)
    i["Metallic"].default_value = metal
    i["Roughness"].default_value = rough
    i["Coat Weight"].default_value = coat
    i["Coat Roughness"].default_value = 0.21
    i["Transmission Weight"].default_value = glass
    i["IOR"].default_value = 1.51
    i["Emission Color"].default_value = rgb(color)
    i["Emission Strength"].default_value = lit
    coord = node("TexCoord")
    ob = coord.outputs["Object"]
    g = coord.outputs["Generated"]
    if aniso:
        i["Anisotropic"].default_value = aniso
        tang = node("Tangent")
        tang.direction_type = "RADIAL"
        tang.axis = "Z"
        link(tang.outputs[0], i["Tangent"])
    b = rgb(color)
    r = rough
    nrm = None
    if wood:
        grain_axis = (220, 4700, 910) if wood == "x" else (4700, 220, 910)
        v = scale(ob, grain_axis)
        q = noise(v, 0.25, 4, 0.8)
        b = mix(rgb("220906"), rgb("ae4820"), mul(q, q))
        b = mix(b, rgb("35100b"), noise(v, 1.5, 2, 1))
        nrm = bump(q, 0.35, 0.6)
    if stone:
        q = noise(scale(g, (1, 1, 3)), 3.9, 5, 0.6)
        b = mix(rgb(stone), b, q)
        nrm = bump(q, 0.18, 0.63)
    if grain:
        f = noise(ob, 1620, 2)
        w = noise(ob, 148, 4)
        if turn:
            length = node("VectorMath")
            length.operation = "LENGTH"
            link(scale(ob, (1, 1, 0)), length.inputs[0])
            wave = mul(mul(length.outputs["Value"], 12100), 0, "SINE")
            f = mix(f, mul(mul(wave, 0.5), 0.5, "ADD"), 0.38)
        r = mul(rough - 0.087, mul(f, 0.174), "ADD")
        b = mix(b, tuple(k * 0.49 for k in b[:3]) + (1,), mul(w, 0.63))
        if metal < 0.5:
            tooth = noise(scale(ob, (1, 4, 1)), 490, 3)
            b = mix(b, tuple(k * 0.30 for k in rgb(color)[:3]) + (1,), mul(tooth, 0.51))
            nrm = bump(tooth, 0.18, 0.73, nrm)
        nrm = bump(f, grain, 0.7, nrm)
    if etch:
        printed.add(m.name)

        def image(k):
            t = node("TexImage")
            t.image = maps[k]
            t.interpolation = "Linear"
            link(coord.outputs["UV"], t.inputs[0])
            return t

        al = image("albedo")
        mask = al.outputs["Alpha"]
        b = mix(b, al.outputs[0], mask)
        r = mix(r if not isinstance(r, float) else (r, r, r, 1), image("roughness").outputs[0], mask)
        link(mul(metal, mul(1, mask, "SUBTRACT")), i["Metallic"])
        nrm = bump(image("bump").outputs[0], 0.44, 1.55, nrm)
        if glass:
            link(mul(glass, mul(1, mask, "SUBTRACT")), i["Transmission Weight"])
            i["IOR"].default_value = 1.255
        if metal < 0.8:
            link(al.outputs[0], i["Emission Color"])
            link(mul(mask, 0.48 if glass else 0.19), i["Emission Strength"])
    if not isinstance(b, tuple):
        link(b, i["Base Color"])
    if not isinstance(r, float):
        link(r, i["Roughness"])
    if nrm is not None:
        link(nrm, i["Normal"])
    return m


brass = material("Gilded chamfers", "ffcf81", 0.96, 0.196, aniso=0.28, grain=0.064)
satin = material("Guilloche gold", "efb564", 0.93, 0.292, aniso=0.58, grain=0.118, turn=True)
brushed = material("Wheat brass", "f1bf72", 0.88, 0.306, grain=0.11)
engraved = material("Acid cut scales", "ebbd71", 0.82, 0.34, etch=True, grain=0.102)
copper = material("Red brass", "cd8141", 0.88, 0.32, grain=0.13)
shadow = material("Oiled bronze", "714220", 0.86, 0.36, grain=0.14)
black = material("Undercut", "080e15", 0.14, 0.63)
dark = material("Gunmetal", "18212c", 0.78, 0.32, grain=0.09)
steel = material("Tempered steel", "384d61", 0.8, 0.26, grain=0.11, aniso=0.31)
chrome = material("Silver steel", "ced9d9", 0.97, 0.224, aniso=0.3)
panel = material("Oxford blue enamel", "19374f", 0.32, 0.46, etch=True, grain=0.32, coat=0.063)
navy = material("Blue black lacquer", "0b2136", 0.42, 0.42, etch=True, grain=0.22, coat=0.08)
recess = material("Petrol velvet seals", "091b20", 0.08, 0.74, grain=0.45)
hub = material("Blue ebonite", "111c28", 0.26, 0.31, grain=0.1, coat=0.21)
ivory = material("Porcelain", "fff2c4", 0.11, 0.245, coat=0.19, lit=0.22)
ox = material("Brushed oxidised brass", "ab713b", 0.84, 0.37, grain=0.18)
red = material("Ruby", "ba2815", 0.25, 0.17, coat=0.54)
glass = material("Crown glass", "91c6d1", 0.05, 0.083, glass=0.89)
amber = material("Topaz", "ff9806", 0.07, 0.064, glass=0.88, lit=0.27, coat=0.3)
wick = material("Incandescent filament", "ffbc29", 0.1, 0.26, lit=13)
wine = material("Garnet", "b9280c", 0.22, 0.16, lit=0.55, glass=0.53, coat=0.4)
woodX = material("Cuban mahogany along", "852510", 0.04, 0.335, wood="x", coat=0.33)
woodY = material("Cuban mahogany across", "852510", 0.04, 0.335, wood="y", coat=0.33)
ground = material("Soft slate", "12151b", 0.03, 0.59, grain=0.18)


def group(name):
    global coll
    coll = bpy.data.collections.new(name)
    sc.collection.children.link(coll)


group("01  |  Joinery")


def mesh(name, v, f, m, x=0, y=0, z=0, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(a * U, b * U, c * U) for a, b, c in v], [], f)
    data.update()
    obj = bpy.data.objects.new(name, data)
    coll.objects.link(obj)
    obj.location = xyz(x, y, z)
    data.materials.append(m)
    if m.name in printed:
        uv = data.uv_layers.new(name="Plate")
        for loop in data.loops:
            a, b, _ = v[loop.vertex_index]
            uv.data[loop.index].uv = ((x + a) / W, 1 - (y - b) / H)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    if bevel:
        mod = obj.modifiers.new("Rolled edge", "BEVEL")
        mod.width = bevel * U
        mod.segments = 3
        mod.harden_normals = True
        mod.use_clamp_overlap = False
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.38
        mod = obj.modifiers.new("Face weighted", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
    return obj


def rr(x, y, w, h, r=0, n=6):
    if r == 0:
        return [
            (x - w / 2, y + h / 2),
            (x + w / 2, y + h / 2),
            (x + w / 2, y - h / 2),
            (x - w / 2, y - h / 2),
        ]
    return [
        (
            x + (w / 2 - r) * sx + r * cos(a + i * pi / 2 / n),
            y - (h / 2 - r) * sy - r * sin(a + i * pi / 2 / n),
        )
        for sx, sy, a in [(1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)]
        for i in range(n + 1)
    ]


def circle(x, y, r, n=64):
    return [(x + r * cos(i * tau / n), y - r * sin(i * tau / n)) for i in range(n)]


def slab(name, outer, lo, hi, m, bevel=0, holes=()):
    # Delaunay cap plus true through bores. All loops CCW in Blender's XY.
    paths = []
    v = []
    edges = []
    for outline in [outer] + list(holes):
        path = [(a, -b) for a, b in outline]
        if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(path, path[1:] + path[:1])) < 0:
            path.reverse()
        off = len(v)
        idx = list(range(off, off + len(path)))
        paths.append(idx)
        v.extend(path)
        if off:
            idx = idx[::-1]
        edges.extend(zip(idx, idx[1:] + idx[:1]))
    midx = sum(a for a, b in v) / len(v)
    midy = sum(b for a, b in v) / len(v)
    v = [(a - midx, b - midy) for a, b in v]
    if holes:
        pts, _, tri, orig, _, _ = delaunay_2d_cdt([Vector(p) for p in v], [], paths, 3, 0.00001, True)
        assert len(pts) == len(v), name
        # Blender can keep caps over perfectly nested paths. All bores are convex.
        membership = {i: n for n, loop in enumerate(paths) for i in loop}
        caps = [[orig[j][0] for j in f] for f in tri]
        caps = [
            t for t in caps if not (membership[t[0]] and all(membership[k] == membership[t[0]] for k in t))
        ]
        assert len(caps) == len(v) + 2 * len(holes) - 2, (name, len(caps), len(v), len(holes))
    else:
        caps = paths
    n = len(v)
    f = (
        [tuple(reversed(a)) for a in caps]
        + [tuple(i + n for i in a) for a in caps]
        + [(a, b, b + n, a + n) for a, b in edges]
    )
    return mesh(name, [(a, b, c) for c in [lo, hi] for a, b in v], f, m, midx, -midy, bevel=bevel)


def block(x, y, w, h, lo, hi, m, b=0, r=0, name="Billet"):
    return slab(name, rr(x, y, w, h, r), lo, hi, m, b)


def frame(x, y, w, h, th, lo, hi, m, b=0, r=6, name="Ferrule"):
    return slab(name, rr(x, y, w, h, r), lo, hi, m, b, [rr(x, y, w - 2 * th, h - 2 * th, max(r - th, 1))])


def spin(name, x, y, profile, m, n=96, facets=0, amp=0, smooth=True, phase=0):
    # Closed turned section. Repeat axis vertices only for the two pole triangles.
    v = []
    f = []
    rows = []
    for r, z in profile:
        row = []
        for i in range(n if r else 1):
            a = i * tau / n + phase
            R = r * (1 + (amp * cos(facets * (a - phase)) if facets else 0))
            row.append(len(v))
            v.append((R * cos(a), R * sin(a), z))
        rows.append(row)
    for a, b in zip(rows, rows[1:] + rows[:1]):
        if len(a) == len(b) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            f.append(tuple(dict.fromkeys((a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]))))
    return mesh(name, v, f, m, x, y, smooth=smooth)


def turn(x, y, r, R, z, Z, m, b=0, n=96, name="Turning", **kw):
    b = min(b, (R - r) * 0.47, (Z - z) * 0.48)
    if b:
        pr = [
            (R - b, z),
            (R - 0.28 * b, z + 0.28 * b),
            (R, z + b),
            (R, Z - b),
            (R - 0.28 * b, Z - 0.28 * b),
            (R - b, Z),
            (R - 1.16 * b, Z),
        ]
        pr += (
            [
                (r + 1.16 * b, Z),
                (r + b, Z),
                (r + 0.27 * b, Z - 0.27 * b),
                (r, Z - b),
                (r, z + b),
                (r + 0.28 * b, z + 0.28 * b),
                (r + b, z),
            ]
            if r
            else [(0, Z), (0, z)]
        )
    else:
        pr = [(R, z), (R, Z), (r, Z), (r, z)]
    return spin(name, x, y, pr, m, n, **kw)


def disc(x, y, r, z, Z, m, b=1, n=80, **kw):
    return turn(x, y, 0, r, z, Z, m, b, n, **kw)


def torus(x, y, r, z, b, m, n=96):
    return spin(
        "Wire beading",
        x,
        y,
        [(r + b * cos(i * tau / 10), z + b * sin(i * tau / 10)) for i in range(10)],
        m,
        n,
    )


def ball(x, y, r, z, m, squash=1, n=48):
    return spin(
        "Cabochon",
        x,
        y,
        [(0, z - r * squash)]
        + [(r * cos(i * pi / 24), z + r * squash * sin(i * pi / 24)) for i in range(-11, 12)]
        + [(0, z + r * squash)],
        m,
        n,
    )


def rotate(obj, x, y, z, axis, theta):
    rot = Quaternion(axis, radians(theta))
    pt = Vector(xyz(x, y, z))
    obj.location = pt + rot @ (obj.location - pt)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot @ obj.rotation_quaternion
    return obj


def beam(x, y, u, v, w, z, Z, m, b=1, r=0, name="Strut"):
    a = math.degrees(atan2(y - v, u - x))
    cx = (x + u) / 2
    cy = (y + v) / 2
    return rotate(block(cx, cy, math.hypot(u - x, v - y), w, z, Z, m, b, r, name), cx, cy, 0, (0, 0, 1), a)


def bolt(x, y, z, r=15, m=brass):
    # Recessed taper seat and two cut head segments above a dark slot floor.
    turn(x, y, r * 0.87, r * 1.29, z - 7, z + 1.2, shadow, 1.2, 48)
    turn(x, y, r * 0.92, r * 1.09, z - 5, z + 0.9, black, 0.5, 48)
    disc(x, y, r * 0.966, z - 5, z - 0.4, dark, 0.6, 48)
    ang = random.uniform(0, pi)
    for a in [ang, ang + pi]:
        path = [
            (
                x + r * 0.94 * cos(a + 0.113 + i * (pi - 0.226) / 24),
                y - r * 0.94 * sin(a + 0.113 + i * (pi - 0.226) / 24),
            )
            for i in range(25)
        ]
        slab("Split countersunk screw", path, z - 0.45, z + 2.6, m, min(1.1, r * 0.095))


def rivet(x, y, z, r=6):
    disc(x, y, r + 2, z - 2, z + 0.64, shadow, 0.8, 40)
    ball(x, y, r, z + 0.4, brass, 0.48, 24)


# Mitred case, recessed fillets and a shuttered inner deck. Deck is lower than
# the five enamel islands. The barrel projects down through the central bore.
block(1920, 1200, 16000, 14000, -294, -258, ground, 15)
block(1920, 1200, 3780, 2340, -258, -154, dark, 26, 57, "Cast plinth")
block(1920, 1200, 3814, 2374, -218, -147, woodX, 15, 36, "Case back")
frame(1920, 1200, 3814, 2374, 95, -175, -48, woodX, 8, 36, "Dovetailed shell")
frame(1920, 1200, 3672, 2232, 38, -154, -42, black, 8, 24, "Gasket")
for inset, breadth, z, Z, mat, b in [
    (14, 65, -86, 20, None, 9),
    (75, 8, -58, 8, shadow, 2),
    (82, 22, -56, 14, brushed, 5),
    (105, 9, -54, 0, brass, 2),
]:
    for n in range(4):
        corner = lambda k, t: ([t, W - t, W - t, t][k % 4], [t, t, H - t, H - t][k % 4])
        path = [
            corner(n, inset),
            corner(n + 1, inset),
            corner(n + 1, inset + breadth),
            corner(n, inset + breadth),
        ]
        slab("Mitre", path, z, Z, mat or (woodX if n % 2 == 0 else woodY), b)
bore = circle(CX, CY, 661, 288)
deckholes = [bore] + [
    rr(*c["pos"], 118, 55, 9) for c in C.values() if c["kind"] == "switch" and c["pos"][1] == 1934
]
deckholes += [rr(x, 1804, 151, 270, 29) for x in (312, 565)]
slab("Bored inner body", rr(1920, 1200, 3623, 2183, 16), -81, -22, navy, 0, deckholes)
for j, (x, y, w, h) in enumerate(S["panels"]):
    group(f"02  |  Deck {j:02d}")
    fasteners = [
        (x + dx * (w / 2 - 34), y + dy * (h / 2 - 34))
        for dx in [-1, 1]
        for dy in [-1, 1]
        if not (j == 5 and dx == dy == 1)
        # The bridge bearing doubles as the inner fastener on the outer oscillator banks.
        and not (dy == 1 and (j, dx) in [(0, 1), (2, -1)])
    ]
    holes = [circle(a, b, 16.7, 36) for a, b in fasteners]
    for key, c in C.items():
        u, v = c["pos"]
        ww, hh = c["size"]
        t = c["kind"]
        if not (x - w / 2 < u < x + w / 2 and y - h / 2 < v < y + h / 2):
            continue
        if t == "wheel":
            holes.append(rr(u, v, ww - 28, hh - 28, 27))
        if t == "switch":
            holes.append(rr(u, v, ww - 20, hh - 18, 10))
        if t in ("socket", "lamp"):
            holes.append(circle(u, v, ww * 0.38))
        if t == "key":
            holes.append(rr(u, v, 110, 56, 10))
    slab("Countersunk navy plate", rr(x, y, w, h, 32), -23, 0, navy if j == 5 else panel, 0, holes)
    frame(x, y, w + 6, h + 6, 8, -19, 4, brushed, 2.4, 34, "Inlaid band")
    frame(x, y, w - 26, h - 26, 2.6, -2, 0.9, shadow if j == 5 else brass, 0.6, 20)
    for a, b in fasteners:
        bolt(a, b, 0, 14.2)
for x in [642, 3198]:
    for y in [1132, 1527] if x == 642 else [860, 1226, 1570]:
        beam(x - 479, y, x + 479, y, 8, -1, 2, dark, 1)
        beam(x - 479, y + 3, x + 479, y + 3, 2.2, 0.4, 3, brass, 0.6)
for x in [550, 825, 1220, 1755, 2600, 3569]:
    beam(x, 2089, x, 2248, 4, -1, 4, brushed, 1.4)
for k in range(3):
    beam(3604 + k * 22, 2250, 3678, 2176 + k * 22, 7, 0, 6, brushed, 1.8)
group("03  |  Maker and model")
for x, y, w, h in [S["nameplate"], [*C["badge"]["pos"], *C["badge"]["size"]]]:
    block(x, y, w + 16, h + 16, -24, -5, shadow, 7, 22)
    block(x, y, w, h, -6, 13, engraved, 6, 15, "Engraved brass plaque")
    frame(x, y, w - 19, h - 19, 3, 11, 15, shadow, 1, 9)
    for a in [-1, 1]:
        for b in [-1, 1]:
            rivet(x + a * (w / 2 - 23), y + b * (h / 2 - 23), 13, 6.2)
    for sign in [-1, 1]:
        if w > 300:
            for j in range(8):
                u = x + sign * 343
                v = y + 7
                slab(
                    "Rose ray",
                    [
                        (u, v),
                        polar(u, v, 8, j * 45 - 21),
                        polar(u, v, 29 if j % 2 == 0 else 16, j * 45),
                        polar(u, v, 8, j * 45 + 21),
                    ],
                    13,
                    15,
                    shadow,
                    0.42,
                )
            rivet(u, v, 15, 5)


# The performance wheels rotate around real horizontal shafts, below deck level.
def wheel(x, y, w, h, value):
    frame(x, y, w + 9, h + 9, 19, -18, 12, brushed, 5, 36, "Sand-cast wheel housing")
    frame(x, y, w - 21, h - 21, 9, -21, 7, steel, 3, 22)
    block(x, y, w - 22, h - 22, -158, -134, black, 4, 23)
    R = 154
    z = -94
    for a, b, m, d in [
        (-61, 61, hub, 5),
        (-53, 53, dark, 4),
        (-64, -49, brass, 3),
        (49, 64, brass, 3),
        (-47, 47, hub, 2),
    ]:
        radius = R + (5 if m == brass else 0)
        o = disc(x, y, radius, z + a, z + b, m, d, 176)
        rotate(o, x, y, z, (0, 1, 0), 90)
    for j in range(-45, 45):
        for a in [-56.5, 56.5]:
            o = block(x + a, y, 12, 5, z + R + 2, z + R + 7, brushed, 1.5)
            rotate(o, x, y, z, (1, 0, 0), j * 4 + (value - 0.5) * 220)
        if j % 3 == 0:
            o = block(x, y, 95, 14, z + R - 2, z + R + 10, ivory if not j else steel, 4, 5, "Finger rib")
            rotate(o, x, y, z, (1, 0, 0), j * 4 + (value - 0.5) * 220)
    for a in [-1, 1]:
        for b in [-1, 1]:
            rivet(x + a * (w / 2 - 12), y + b * (h / 2 - 12), 11, 4.8)


def switch(x, y, on, z):
    frame(x, y, 134, 74, 12, z - 22, z + 12, brushed, 3, 15, "Rocker surround")
    frame(x, y, 114, 56, 5, z - 19, z + 4, shadow, 1.5, 7)
    block(x, y, 111, 57, z - 25, z - 18, black, 2, 8)

    # A rocking fulcrum, raised witness, and four grips follow one common axis.
    def part(dx, w, h, a, b, m, bevel, r):
        o = block(x + dx, y, w, h, z + a, z + b, m, bevel, r, "Tilting thumb")
        rotate(o, x, y, z + 2, (0, 1, 0), -18 if on else 18)

    part(0, 91, 44, -10, 14, hub, 5, 6)
    part(0, 87, 40, 11, 22, steel if on is None else satin, 4, 5)
    if on is None:
        part(0, 33, 5, 22, 25, chrome, 1, 2)
        return
    for d in (-14, -7, 0, 7, 14):
        part(d, 3.5, 34, 21, 26, brass, 1.1, 1)
    dx = 31 if on else -31
    part(dx, 12, 32, 21, 23, shadow, 0.65, 2)
    part(dx, 7, 29, 22, 24, ivory if on else dark, 0.62, 1)


def lens(x, y, r, hot, lit=False):
    z = -22 if hot else 0
    disc(x, y, r, z - 8, z + 6, shadow, 3)
    for k in range(4):
        torus(x, y, 0.984 * r, z + 4 + k * 3.5, 1.32, brass)
    turn(x, y, 0.65 * r, r, z + 1, z + 22, brass, 4, 192, facets=48, amp=0.022)
    turn(x, y, 0.66 * r, 0.9 * r, z + 16, z + 29, satin, 4)
    torus(x, y, r * 0.71, z + 29, 3.4, brass)
    disc(x, y, r * 0.657, z + 10, z + 27, shadow if hot else red, 3)
    ball(x, y, r * 0.213, z + 26, wick if lit else shadow, 0.5)
    # Alternating crown facets refract the die through a closed amber shell.
    v = []
    f = []
    n = 10
    for j, (k, h) in enumerate([(0.67, 0.02), (0.68, 0.156), (0.55, 0.445), (0.32, 0.572), (0.12, 0.63)]):
        for i in range(n):
            a = tau * (i + 0.5 * (j % 2)) / n
            v.append((r * k * cos(a), r * k * sin(a), z + 26 + r * h))
            if j:
                a0 = (j - 1) * n + i
                b0 = (j - 1) * n + (i + 1) % n
                f.extend([(a0, b0, b0 + n), (a0, b0 + n, a0 + n)])
    f += [tuple(range(n - 1, -1, -1)), tuple(range(4 * n, 5 * n))]
    mesh("Rose cut crystal", v, f, amber if lit else wine if not hot else dark, x, y)


def knob(key, c):
    x, y = c["pos"]
    r = c["size"][0] * 0.5
    sel = c["kind"] == "selector"
    large = key == "cutoff"
    angle = c["angle_deg"]
    z = -25 if large else -22 if key in ["contour_amount", "emphasis"] else 0

    def k(a, b, lo, hi, m, d=0.025, **kw):
        return turn(x, y, a * r, b * r, z + lo * r, z + hi * r, m, r * d, kw.pop("n", 112), **kw)

    k(0, 1, -0.05, 0.074, black)
    k(0.81, 0.979, 0.026, 0.138, brass, 0.043)
    k(0.73, 0.921, 0.08, 0.175, shadow)
    k(0.54, 0.884, 0.155, 0.283, satin, 0.05)
    k(0.56, 0.86, 0.26, 0.327, brass, 0.035)
    k(0.53, 0.813, 0.28, 0.47, dark, 0.045)
    # Concave grip flutes cut into a flared skirt, visible from the front.
    count = 52 if large else 36
    spin(
        "Fluted grip",
        x,
        y,
        [
            (r * a, z + r * h)
            for a, h in [
                (0.73, 0.3),
                (0.81, 0.38),
                (0.84, 0.46),
                (0.818, 0.61),
                (0.708, 0.94),
                (0.66, 0.96),
                (0.58, 0.9),
                (0.55, 0.3),
            ]
        ],
        brushed if sel else hub,
        count * 8,
        count,
        0.054,
        phase=-radians(angle),
    )
    k(0, 0.695, 0.84, 0.942, shadow if sel else steel, 0.052)
    k(0.37, 0.686, 0.885, 0.988, brass, 0.042)
    k(0.08, 0.631, 0.942, 1.008, hub if sel else satin, 0.026)
    k(0, 0.573, 0.963, 1.018, dark if sel else satin, 0.03)
    for a in [0.43, 0.472, 0.513]:
        torus(x, y, r * a, z + 1.016 * r, r * 0.006, steel if sel else satin, 128)
    k(0, 0.37, 1.002, 1.032, hub if sel else satin, 0.014)
    if not large:
        k(0.32, 0.34, 1.025, 1.036, steel if sel else brass, 0.005)
        k(0, 0.305, 1.026, 1.039, dark if sel else satin, 0.006)
    if large:
        k(0, 0.34, 1.027, 1.046, steel, 0.009)
        k(0.27, 0.321, 1.034, 1.057, brass, 0.009)
        k(0, 0.27, 1.039, 1.051, hub, 0.005)
        for j in range(16):
            a = j * 22.5 + angle
            slab(
                "Sunwind",
                [
                    (x, y),
                    polar(x, y, 14, a - 11.25),
                    polar(x, y, 36 if j % 2 == 0 else 23, a),
                    polar(x, y, 14, a + 11.25),
                ],
                z + 1.05 * r,
                z + 1.063 * r,
                brass if j % 2 == 0 else satin,
                0.5,
            )
        ball(x, y, 10, z + 1.064 * r, brass, 0.57)
    else:
        torus(x, y, r * 0.555, z + 1.017 * r, r * 0.013, shadow, 112)

    # Split top ring makes a keyway; ivory is below its chamfered lips.
    def index_profile(scale, margin):
        pts = []
        for u, v in [
            (-0.075, 0.39 if large else 0.14),
            (-0.061, 0.69),
            (0, 0.864),
            (0.061, 0.69),
            (0.075, 0.39 if large else 0.14),
            (0, 0.34 if large else 0.09),
        ]:
            v += margin * (0.49 - v)
            a = radians(angle)
            pts.append((x + r * (u * scale * cos(a) + v * sin(a)), y + r * (u * scale * sin(a) - v * cos(a))))
        return pts

    slab(
        "Recessed index surround",
        index_profile(1.57, 0),
        z + 0.91 * r,
        z + 1.089 * r,
        shadow if sel else hub,
        0.72,
        [index_profile(0.96, 0.09)],
    )
    slab("Ivory index inlay", index_profile(0.94, 0.095), z + 0.92 * r, z + 1.073 * r, ivory, 0.51)


def socket(x, y, r):
    turn(x, y, 0.484 * r, r, -5, 8, shadow, 3)
    turn(x, y, r * 0.52, r * 0.91, 5, 19, brushed, 3, 6, smooth=False)
    turn(x, y, 0.49 * r, 0.71 * r, 9, 24, chrome, 4)
    turn(x, y, 0.44 * r, 0.54 * r, -13, 21, dark, 2)
    disc(x, y, r * 0.47, -18, -13, black)


group("04  |  Manual and stops")
for key, c in C.items():
    x, y = c["pos"]
    w, h = c["size"]
    kind = c["kind"]
    v = c.get("shown")
    if kind == "knob" or (kind == "selector" and y < 2040):
        continue
    elif kind == "wheel":
        continue
    elif kind == "switch":
        continue
    elif kind == "lamp":
        lens(x, y, w / 2, key == "power_lamp")
    elif kind == "socket":
        socket(x, y, w / 2)
    elif kind == "display":
        block(x, y, w, h, -1, 5, shadow, 2, 11)
        block(x, y, w - 10, h - 10, 4, 11, navy, 3, 10)
        frame(x, y, w - 4, h - 4, 6, 6, 14, brass, 2, 10)
    elif kind == "button":
        block(x, y, w, h, -2, 8, black, 3, 15)
        block(x, y, w - 8, h - 8, 3, 25, engraved, 7, 11)
    elif kind == "toggle" or kind == "selector":
        turn(x, y, 34, 48, -2, 5, brushed, 1.6)
    elif kind == "key":
        frame(x, y, 144, 84, 8, -4, 6, shadow, 2, 18)
print("Bench populated", len(bpy.data.objects), time.perf_counter() - begin, flush=True)
group("05  |  Astronomical movement")
X, Y = CX, CY


def ring(a, b, z, Z, m, d, n=320):
    return turn(X, Y, a, b, z, Z, m, d, n)


def bead(r, z, d, m):
    torus(X, Y, r, z, d, m, 320)


def pos(r, a):
    return polar(X, Y, r, a)


# A sun with an even number of teeth, planetary gears and a hollow wheel.
# Index the planets by integral ring + sun tooth pitch to close the train.
sun, planet, internal = S["mechanism"]["teeth"]
M = S["mechanism"]["pitch_module"]


def gear(x, y, N, web, z, h, m, phase=0, inside=False):
    pitch = N * M * 0.5
    sgn = -1 if inside else 1
    pa = radians(20)
    base = pitch * cos(pa)
    rootR = pitch - sgn * 1.24 * M
    tip = pitch + sgn * 0.94 * M
    r0 = max(base, rootR) if not inside else rootR

    def half(r):
        t = acos(min(1, base / r))
        return pi / (2 * N) + sgn * (tan(pa) - pa - tan(t) + t) - 0.28 / pitch

    tail = [(r0 + (tip - r0) * k / 6, half(r0 + (tip - r0) * k / 6)) for k in range(7)]
    if r0 != rootR:
        tail = [(rootR, half(r0) + 0.006)] + tail
    profile = tail + [(tip, 0)] + [(r, -a) for r, a in tail[::-1]] + [(rootR, -pi / N)]
    # Vertex correspondence around the circular web lets us use an open centre
    # and bevel each working edge without boolean operations.
    curves = [(r, pi / 2 - radians(phase) + j * tau / N - a) for j in range(N) for r, a in profile]
    v = []
    f = []
    L = len(curves)
    for outer, Z in [(True, z), (True, z + h), (False, z + h), (False, z)]:
        for r, a in curves:
            t = r if outer != inside else web
            v.append((t * cos(a), t * sin(a), Z))
    for j in range(4):
        for i in range(L):
            a = j * L
            b = (j + 1) % 4 * L
            s = (i + 1) % L
            f.append((a + i, a + s, b + s, b + i))
    return mesh(f"Wheel • {N} teeth", v, f, m, x, y, bevel=0.86)


# Back, graduated outer chapter, drum and telescoping steps.
disc(X, Y, 665, -146, -130, black, 6, 320)
ring(37, 553, -133, -91, recess, 4)
for j in range(9):
    r = 329 + j * 24
    ring(r, r + 10, -92, -75 + j % 3 * 6, steel if j % 2 == 0 else dark, 2)
    bead(r + 2, -75 + j % 3 * 6, 2.6, shadow if j % 3 else brushed)
ring(564, 677, -96, -6, dark, 12)
ring(603, 673, -15, 15, shadow, 8)
ring(650, 674, 7, 32, brass, 8)
ring(578, 657, -5, 32, engraved, 4)
ring(574, 585, 9, 41, brass, 4)
bead(652, 32, 2.8, shadow)
bead(646, 32, 1.9, brass)
bead(587, 32, 2.6, shadow)
ring(561, 578, -73, 18, steel, 4)
bead(568, 17, 4, brass)
group("annulus")
gear(X, Y, internal, 573, -42, 41, brushed, 0, True)
bead(565, 0, 3, copper)
bead(562, 0, 2, brass)
# Index all ten-degree stations on the inner rim with set steel pins.
for a in range(0, 360, 10):
    u, v = pos(569, a)
    disc(u, v, 3.6, -1, 1, shadow, 0.6, 24)
    ball(u, v, 2.8, 1, steel, 0.62, n=20)
group("sun")
gear(X, Y, sun, 263, -42, 42, satin)
bead(284, 0, 5, brass)
bead(293, 0, 2, shadow)
for k in range(30):
    a = k * 12
    bolt(*pos(276, a), 0, 7.5, steel) if k % 5 == 0 else rivet(*pos(276, a), 0, 4)
group("bezel")
ring(231, 270, -73, 17, dark, 7)
ring(244, 264, 0, 26, brushed, 6)
bead(257, 25, 2, shadow)
ring(225, 245, -73, 3, recess, 4)
bead(233, 3, 4, brass)
# The engraved filter scale is 57 px beneath the lip, above a smoked sight glass.
disc(X, Y, 237, -101, -79, steel, 7, 240)
for r in range(151, 233, 10):
    bead(r, -79, 2.7, satin if r % 3 == 1 else steel)
ring(117, 230, -68, -43, glass, 8)
ring(138, 228, -45, -25, material("Midnight well", "081c26", 0.38, 0.374, grain=0.09), 3)
ring(149, 228, -20, -12, material("Engraved sapphire", "dcf4fc", 0, 0.047, glass=1, etch=True), 2.9)
ring(80, 145, -88, -24, shadow, 6)
bead(224, -25, 2.6, brass)
bead(154, -25, 1.8, brushed)
# Palladium and gilded six-spoke wheels mounted on turned pinions.
rad = (sun + planet) * M * 0.5
anglelist = [
    round(a * (sun + internal) / 360) * 360 / (sun + internal) for a in S["mechanism"]["planet_angles"]
]
for j, a in enumerate(anglelist):
    group(f"pinion-{j}")
    u, v = pos(rad, a)
    phase = a + 180 + 180 / planet + a * sun / planet
    m = satin if j % 2 == 0 else copper
    gear(u, v, planet, 83, -42, 42, m, phase)
    torus(u, v, 96, 1, 1.9, shadow)
    torus(u, v, 99.5, 0.5, 1.7, brass)
    turn(u, v, 78, 98, -30, 4, m, 4, 128)
    torus(u, v, 84, 4, 2.8, brass)
    for b in range(6):
        ang = a + 60 * b + (8 if j % 2 else 0)
        beam(*polar(u, v, 17, ang), *polar(u, v, 88, ang), 21, -37, 1, m, 4)
        beam(*polar(u, v, 28, ang), *polar(u, v, 76, ang), 5, -1, 3, brass, 1)
    disc(u, v, 25, -96, 14, shadow, 2)
    disc(u, v, 36, -41, 13, brass, 5)
    turn(u, v, 16, 30, 9, 18, steel, 3)
    bolt(u, v, 18, 15, brass)
    for k in range(6):
        i1, j1 = polar(u, v, 90, 60 * k + a + (8 if j % 2 else 0))
        rivet(i1, j1, 4, 3)
# The planet carrier sits forward of the gear teeth on three staggered collars.
lapis = material("Lapis lazuli", "2889bd", 0.17, 0.205, stone="071030", coat=0.6)
jasper = material("Striped heliotrope", "60ccab", 0.15, 0.2, stone="062830", coat=0.46)
pearl = material("Moonstone", "fff6d7", 0.19, 0.215, stone="746965", coat=0.57)
planetGold = material("Ringed ochre agate", "ffda94", 0.23, 0.219, stone="903915", coat=0.41)


def bridge(a, r0, r1, w, z, m):
    # Tapered twin struts, hollow centre and bearing rings.
    x, y = pos(r0, a)
    u, v = pos(r1, a)
    for side in [-1, 1]:
        start = polar(x, y, w * 0.33, a + 90 * side)
        end = polar(u, v, w * 0.225, a + 90 * side)
        beam(*start, *end, w * 0.34, z, z + 20, m, 4, 5, "Pierced planetary bridge")
        beam(*start, *end, w * 0.089, z + 19, z + 23, shadow, 1)
    for i, j, r in [(x, y, w * 0.595), (u, v, w * 0.52)]:
        disc(i, j, r, z - 6, z + 22, m, 5)
        turn(i, j, r * 0.73, r * 0.94, z + 20, z + 29, brass, 3)
        disc(i, j, r * 0.71, z + 17, z + 26, dark, 3)
    bolt(x, y, z + 26, w * 0.24)


for j, (a, r, z, m, size) in enumerate(
    [(-32, 441, 45, planetGold, 64), (88, 436, 63, lapis, 56), (211, 422, 35, jasper, 44)]
):
    group(f"arm-{j}")
    u, v = pos(r, a)
    x, y = pos(271, a)
    disc(x, y, 30, 17, z + 1, shadow, 3)
    bridge(a, 271, r, 68, z, brushed)
    disc(u, v, size * 0.76, z + 21, z + 37, steel, 4)
    ball(u, v, size, z + 35 + size * 0.65, m, n=80)
    if not j:
        for R, width, mat in [(91, 12, satin), (104, 4, brass)]:
            o = turn(u, v, R - width, R, z + 68, z + 75, mat, 2, 128)
            rotate(o, u, v, z + 72, (1, 0, 0), 62)
            rotate(o, u, v, z + 72, (0, 0, 1), 24)
    if j == 1:
        x1, y1 = polar(u, v, 83, 141)
        beam(u, v, x1, y1, 10, z + 27, z + 39, chrome, 2)
        ball(x1, y1, 17, z + 44, pearl)
group("05  |  Anchor")
# Anchor the dial on a blackened steel saddle. Audio is carried by physical forks.
for a in [-59, 59, -121, 121, -90, 90, 0, 180]:
    x, y = pos(678, a)
    disc(x, y, 35, -31, 17, shadow, 5)
    disc(x, y, 28, 11, 31, brass, 5)
    bolt(x, y, 31, 14, steel)
group("05  |  Forks")
for side in [-1, 1]:
    u, v = X + side * 873, 583
    x, y = pos(701, side * 46)
    beam(u, v, x, y, 61, -20, 14, shadow, 6)
    beam(u, v, x, y, 48, 9, 30, brushed, 5)
    beam(u, v, x, y, 18, 29, 35, steel, 2)
    for x1, y1 in [(u, v), (x, y)]:
        disc(x1, y1, 45, -24, 37, brushed, 6)
        disc(x1, y1, 34, 35, 45, steel, 4)
        bolt(x1, y1, 45, 16)

group("05  |  Output")
# A central output shaft couples the northern bank to the twelve o'clock seat.
beam(X, 449, X, 481, 57, -18, 14, brushed, 5)
for x in [X - 18, X + 18]:
    beam(x, 450, x, 478, 7, 9, 21, brass, 2)
# Specular cards are actual studio softboxes. No compositor, AO paint or shadow layers.
# Two indexing wheels beside the upper bow, with domed jewels and pierced spokes.
for sign in [-1, 1]:
    u, v = X + sign * 578, 566
    disc(u, v, 101, -30, -14, black, 7)
    turn(u, v, 85, 100, -16, -7, shadow, 4)
    group("index-left" if sign < 0 else "index-right")
    gear(u, v, 16, 55, -8, 21, satin, 8)
    for i in range(5):
        a = sign * 23 + i * 72
        beam(*polar(u, v, 13, a), *polar(u, v, 63, a), 16, -4, 11, brushed, 3)
    turn(u, v, 52, 64, 6, 18, brass, 3)
    disc(u, v, 24, -18, 19, steel, 4)
    torus(u, v, 18, 19, 3, brass)
    ball(u, v, 14, 21, lapis if sign == -1 else jasper, 0.75)
    group("05  |  Bow")
# Short raised dioptres above the outer indexing ring.
for a in [-73, 73, 107, -107]:
    u, v = pos(682, a)
    beam(*pos(665, a), *pos(708, a), 34, -24, 29, brushed, 6, 8)
    bolt(u, v, 29, 10, steel)
group("stops")
# Three watchmaker's counterpoises ride the empty orbital sectors.
for a in (31, 149, 268):
    u, v = pos(420, a)
    i, j = pos(548, a)
    beam(u, v, i, j, 23, 2, 21, steel, 5, 7)
    beam(u, v, i, j, 8, 20, 23, brushed, 1.4)
    disc(i, j, 21, -11, 25, brass, 4)
    bolt(i, j, 25, 10, steel)
    disc(u, v, 38, -4, 27, brushed, 5)
    turn(u, v, 29, 36, 25, 32, brass, 2)
    disc(u, v, 29, 24, 30, hub, 2)
    for k in range(8):
        t = a + 45 * k
        slab(
            "Rose point",
            [
                (u, v),
                polar(u, v, 8, t - 22.5),
                polar(u, v, 25 if k % 2 == 0 else 15, t),
                polar(u, v, 8, t + 22.5),
            ],
            29,
            33,
            brass,
            0.6,
        )
    ball(u, v, 6.8, 34, pearl, 0.64, 24)


# Vernier shoe above the central pinion, with a step of nine tenths
# of a degree relative to the full-degree graduations of the outer ring.
def shoe(a, b, ri, ro, lo, hi, m, bevel):
    outer = [pos(ro, a + (b - a) * k / 60) for k in range(61)]
    inner = [pos(ri, a + (b - a) * k / 60) for k in range(60, -1, -1)]
    slab("Vernier arc", outer + inner, lo, hi, m, bevel)


shoe(-13, 13, 549, 588, 14, 44, brushed, 3)
shoe(-12.7, 12.7, 553, 586, 42, 47, navy, 1.4)
for a in [-11, 11]:
    bolt(*pos(569, a), 47, 9, brass)
group("06  |  Studio")


def light(name, p, t, size, energy, color):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.energy = energy
    data.size, data.size_y = size
    data.color = color
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    o.location = p
    o.rotation_euler = (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()


light("Warm key", (-0.67, 0.54, 0.45), (0, 0, 0), (0.405, 0.164), 21.7, (1, 0.87, 0.68))
light("Vault", (0.263, -0.11, 0.72), (0, 0, 0), (0.18, 0.70), 1.27, (0.85, 0.92, 1))
light("Long gilt edge", (0.44, 0.32, 0.22), (0.12, 0, 0), (0.068, 0.48), 2.2, (1, 0.81, 0.54))
light("Cool return", (0.18, -0.65, 0.28), (0, 0, 0), (0.54, 0.095), 3.1, (0.56, 0.74, 1))
light("Tall strip", (-0.56, -0.22, 0.15), (-0.08, 0, 0), (0.08, 0.46), 1.1, (1, 0.71, 0.45))
light("Chapter ribbon", (-0.103, 0.035, 0.55), (0, 0, 0), (0.043, 0.475), 0.262, (1, 0.91, 0.76))
camera = bpy.data.cameras.new("Copy stand")
cam = bpy.data.objects.new("Copy stand", camera)
coll.objects.link(cam)
sc.camera = cam
camera.clip_start = 0.001
camera.clip_end = 50
sc.render.resolution_percentage = 100
sc.cycles.seed = 72

camera.type = "ORTHO"
cam.rotation_euler = (0, 0, 0)


def render(name, x, y, w, h, samples, part=None):
    if os.environ.get("ONLY") and name.split(".")[0] not in os.environ["ONLY"].split(","):
        return
    for collection in sc.collection.children:
        collection.hide_render = not (
            collection.name.startswith("06  |")
            or (collection.name[:2].isdigit() if part is None else collection.name == part)
        )
    sc.render.film_transparent = part is not None
    sc.render.image_settings.color_mode = "RGBA" if part else "RGB"
    camera.ortho_scale = max(w, h) * U
    cam.location = xyz(x, y, 1.3 / U)
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.cycles.samples = samples
    sc.render.filepath = str(work / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    print("EXPORTED", name, w, h, samples, flush=True)


render("face-4k", W/2, H/2, W, H, 64)
if os.environ.get("ONLY") == "console":
    # The lower board and its cast shadows. Keep the original upper plates.
    render("console", W/2, H-180, W, 360, 96)
    raise SystemExit(0)
for name, side in [("annulus", 1160), ("sun", 672), ("bezel", 560), ("stops", 1200)]:
    render(name, X, Y, side, side, 48, name)
for j, a in enumerate(anglelist):
    name = f"pinion-{j}"
    render(name, *pos(rad, a), 264, 264, 48, name)
for sign, name in [(-1, "index-left"), (1, "index-right")]:
    render(name, X + sign * 578, 566, 208, 208, 48, name)
    render(name.replace("index", "fork"), X + sign * 578, 566, 208, 208, 48, "05  |  Forks")
for j, a in enumerate([-32, 88, 211]):
    name = f"arm-{j}"
    render(name, *pos(387, a), 384, 384, 64, name)


# Fixed glancing reflection in the watch crystal, independent of the moving parts.
group("glass")
crystal = material("Crystal highlight", "ddefff", 1, 0.21)
nodes = crystal.node_tree.nodes
links = crystal.node_tree.links
mix = nodes.new("ShaderNodeMixShader")
mix.inputs[0].default_value = 0.09
links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
links.new(nodes["Principled BSDF"].outputs[0], mix.inputs[2])
links.new(mix.outputs[0], nodes["Material Output"].inputs[0])
spin("Crown", X, Y, [(229, 205), (227, 207), (200, 210), (150, 213), (147, 205)], crystal, 288)
render("glass", X, Y, 480, 480, 48, "glass")


def animated(name, x, y, w, h, values, draw, floor=None):
    if os.environ.get("ONLY") and name not in os.environ["ONLY"].split(","):
        return
    group(name)
    for i, value in enumerate(values):
        draw(value)
        if floor is not None:
            catcher = block(x, y, w*3, h*3, floor-3, floor-0.2, panel_base)
            catcher.is_shadow_catcher = True
        render(f"{name}.{i}", x, y, w, h, 32, name)
        for obj in list(coll.objects):
            bpy.data.meshes.remove(obj.data, do_unlink=True)


panel_base = material("Shadow receiver", "283e53", 0.25, 0.5)
for key, name, side in [("cutoff", "crown", 384), ("mod_mix", "pot", 240), ("osc1_range", "selector", 208)]:
    c = C[key]
    values = range(-100, 141, 40) if name == "selector" else [i * 6.25 - 150 for i in range(49)]
    animated(name, *c["pos"], side, side, values,
             lambda t: knob(key, dict(c, angle_deg=t)), -25 if key == "cutoff" else 0)
animated("key", 1900, 2190, 160, 100, [None, False, True], lambda t: switch(1900, 2190, t, 0))
animated("rocker", 1046, 379, 160, 100, [False, True], lambda t: switch(1046, 379, t, 0))
animated("wheel", 565, 1804, 208, 336, range(49), lambda t: wheel(565, 1804, 174, 293, t / 48))


def toggle(t):
    x, y = X, Y
    disc(x, y, 39, 0, 12, shadow, 4)
    turn(x, y, 17, 36, 8, 25, brushed, 4, 6, smooth=False)
    ball(x, y, 21, 23, steel)
    for piece in [disc(x, y, 10, 22, 101, chrome, 3), disc(x, y, 17, 88, 119, brass, 6)]:
        rotate(piece, x, y, 23, (1, 0, 0), t)


animated("toggle", X, Y, 104, 176, [39, 0, -39], toggle)
group("power")
lens(*C["power_lamp"]["pos"], 60, True, True)
render("power", *C["power_lamp"]["pos"], 144, 144, 64, "power")
