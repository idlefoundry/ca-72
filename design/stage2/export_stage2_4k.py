#!/usr/bin/env python3
"""Stage 2 Production 4K Cycles OptiX Exporter for CA-72 Marble Run.

Renders from the exact approved Round 3 Marble Run studio rig (`design/concept/hero.py` +
`tools/panel-3d/studio_rig.py`, AgX / Medium High Contrast, exposure = -0.30, RTX 4080 OptiX):
  - 8 native-4K (3840 px wide) static backdrops with ZERO moving controls, ZERO lit lamps,
    and ZERO dynamic display text baked in:
      1. face-3d.png                      (3840x1359 upper panel for Panel3DRenderer)
      2. backdrop-console-keys.png        (3840x2409 full console + KEYS well + PERFORMANCE)
      3. backdrop-console-lower-clean.png (3840x2409 full console + clean lower bay)
      4. backdrop-console-macro.png       (3840x2409 full console + MACRO substrate + KEYS well)
      5. backdrop-compact.png             (3840x1484 collapsed PANEL compact console)
      6. backdrop-drawer-arp.png          (3840x396  ARP drop-down tray)
      7. backdrop-drawer-fx.png           (3840x528  Standalone FX drawer tray)
      8. backdrop-drawer-presets.png      (3840x944  Preset Browser / MIDI bay)
  - 1 ground-truth unified Cycles upper panel (`hero-seam-ref.png`, 3840x1359) with controls
    at known poses for quantitative single-light seam auditing.
  - 18 Shadow-Catcher RGBA sprite atlases (ivory painted beech GI bounce matching `#f7e8cc`),
    ready for `calibrate_stage2.py` (`border_max == 0`).
  - `manifest.json` (directly loadable by `ca72_panel::panel3d::Panel3DAssets`) and
    `stage2-manifest.json` (full 449-control Stage 2 registry).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
DESIGN = SCRIPT_DIR.parent
REPO = DESIGN.parent

sys.path.insert(0, str(DESIGN / "concept"))
sys.path.insert(0, str(REPO / "tools/panel-3d"))

import studio_rig
from draw import (
    BALL,
    COBALT,
    DARK,
    EDGE,
    ENAMEL,
    HEIGHT,
    INK,
    INLETS,
    MIX,
    PANEL_FOOT,
    WIDTH,
    box,
    dial_radius,
    drawing_top,
    inputs,
    line,
    performance_label,
    print_layers,
    route_furniture,
    save,
    svg,
    text,
    tracks,
    velocity_label,
)
from hero import FACE_Z, SCALE, face_material, material, sample_lights

from constants import FACE_W, PX_PER_UNIT, SEAM_REF_PATCH, UPPER_CONTROLS_ORDER

PX_PER_M = PX_PER_UNIT / SCALE


def make_materials(face_ink_path: Path | None = None) -> dict[str, bpy.types.Material]:
    mats = {
        "enamel": material("Ivory painted beech", "#f7e8cc", 0.84),
        "tray": material("Satin cream beech tray", "#e6d4b2", 0.80),
        "cabinet": material("Satin natural beech", "#cfad7d", 0.74),
        "base": material("Dark recessed hardware", DARK, 0.74),
        "phenolic": material("Matte vermilion nylon", "#ae2111", 0.82, grain=0.000022),
        "dial": material("Matte vermilion dial face", "#b92b17", 0.83),
        "alloy": material("Brushed nickel hardware", "#c0b6a1", 0.36, 0.74),
        "guard": material("Dark cobalt key and trim", DARK, 0.74),
        "blue": material("Cobalt painted nylon rails", "#102e9b", 0.63),
        "glass": material("Smoked display glass", "#120c08", 0.54, 0.03),
        "button_off": material("Unlit amber lens", "#913823", 0.72),
        "button_on": material("Lit amber cap", "#c84c12", 0.50, emission=0.22),
        "button_active": material("Active cobalt cap", "#1c4aa6", 0.56, emission=0.06),
        "button_glow": material("Closed-active amber cap", "#b84514", 0.58, emission=0.14),
        "overload": material("Overload red lens", "#662018", 0.40),
        "power": material("Power amber lens", "#734526", 0.39),
        "velocity": material("Velocity amber lens", "#733c20", 0.41),
        "ink": material("Cream molded witness mark", "#fff3dc", 0.74),
        "keys": material("Warm white key caps", "#f6efdc", 0.62),
        "marble": material("Tinted vermilion glass", "#d94023", 0.14),
    }
    marble_bsdf = mats["marble"].node_tree.nodes.get("Principled BSDF")
    marble_bsdf.inputs["Transmission Weight"].default_value = 0.30
    marble_bsdf.inputs["IOR"].default_value = 1.50
    mats["phenolic"].node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = 0.15
    face_material(mats["enamel"], face_ink_path, 0.16)
    face_material(mats["tray"], None, 0.18)
    face_material(mats["cabinet"], None, 0.24)
    return mats


def add_bevel(obj: bpy.types.Object, width: float) -> None:
    rounding = obj.modifiers.new("Machined edges", "BEVEL")
    rounding.width = width
    rounding.segments = 4
    normals = obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True


def add_cuboid(
    name: str,
    loc: tuple[float, float, float],
    size_xyz: tuple[float, float, float],
    mat: bpy.types.Material,
    bevel: float = 0.0008,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        add_bevel(obj, bevel)
    if parent is not None:
        obj.parent = parent
    return obj


def add_lathe(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    radius_u: float,
    profile: list[tuple[float, float]],
    mat: bpy.types.Material,
    flutes: int = 0,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    count = 96
    points = []
    for r, height in profile:
        for segment in range(count):
            a = 2.0 * math.pi * segment / count
            flank = (1.0 - math.cos(flutes * a)) * 0.5 if flutes else 0.0
            groove = 0.085 * flank if r > 0.91 else 0.0
            rad_m = radius_u * (r - groove) * SCALE
            points.append((cx + rad_m * math.cos(a), cy + rad_m * math.sin(a), z_base + height))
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
    obj.data.materials.append(mat)
    for polygon in mesh.polygons[1:-1]:
        polygon.use_smooth = True
    if parent is not None:
        obj.parent = parent
    return obj


def build_knob_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    radius_u: float,
    flutes: int,
    angle_deg: float,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build a Marble Run fluted vermilion knob centered at (cx, cy, z_base).

    At angle_deg = 0 the cream witness mark points straight UP (+Y in Blender = 12 o'clock).
    Positive angle_deg rotates clockwise (negative Z rotation in Blender).
    """
    root = bpy.data.objects.new(f"{name}.root", None)
    root.location = (cx, cy, z_base)
    root.rotation_mode = "XYZ"
    bpy.context.collection.objects.link(root)

    add_lathe(
        name,
        0.0,
        0.0,
        0.0,
        radius_u,
        [(0.88, 0.0), (0.97, 0.003), (1.0, 0.005), (0.96, 0.012), (0.88, 0.015), (0.80, 0.016)],
        mats["phenolic"],
        flutes=flutes,
        parent=root,
    )
    add_lathe(
        f"{name}.cap",
        0.0,
        0.0,
        0.0,
        radius_u,
        [(0.73, 0.0159), (0.74, 0.0163), (0.70, 0.0169)],
        mats["dial"],
        parent=root,
    )
    # Witness mark at 12 o'clock (+Y) when angle_deg == 0
    ptr_y = radius_u * 0.50 * SCALE
    add_cuboid(
        f"{name}.index",
        (0.0, ptr_y, 0.0167 + 0.00035),
        (radius_u * 0.11 * SCALE, radius_u * 0.40 * SCALE, 0.0007),
        mats["ink"],
        bevel=0.00025,
        parent=root,
    )
    root.rotation_euler = (0.0, 0.0, -math.radians(angle_deg))
    return root


def build_rocker_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    w_u: float,
    h_u: float,
    active: bool,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    root = bpy.data.objects.new(f"{name}.root", None)
    root.location = (cx, cy, z_base)
    bpy.context.collection.objects.link(root)
    horiz = w_u > h_u

    add_cuboid(
        f"{name}.recess",
        (0.0, 0.0, 0.00175),
        (w_u * 0.91 * SCALE, h_u * 0.86 * SCALE, 0.0035),
        mats["base"],
        bevel=0.0008,
        parent=root,
    )
    cap = add_cuboid(
        name,
        (0.0, 0.0, 0.0095),
        (w_u * 0.73 * SCALE, h_u * 0.66 * SCALE, 0.006),
        mats["phenolic"],
        bevel=0.0008,
        parent=root,
    )
    lens_w, lens_h = (w_u * 0.25, h_u * 0.23) if horiz else (w_u * 0.31, h_u * 0.19)
    lens_mat = mats["button_on"] if active else mats["button_off"]
    lens = add_cuboid(
        f"{name}.lens",
        (
            w_u * 0.19 * SCALE if horiz else 0.0,
            h_u * 0.19 * SCALE if not horiz else 0.0,
            0.0037,
        ),
        (lens_w * SCALE, lens_h * SCALE, 0.0014),
        lens_mat,
        bevel=0.0004,
        parent=cap,
    )
    _ = lens
    angle = 0.32 if active else -0.32
    cap.rotation_euler = (-angle if not horiz else 0.0, angle if horiz else 0.0, 0.0)
    return root


def build_toggle_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    w_u: float,
    h_u: float,
    tilt_rad: float,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    root = bpy.data.objects.new(f"{name}.root", None)
    root.location = (cx, cy, z_base)
    bpy.context.collection.objects.link(root)

    add_cuboid(
        f"{name}.recess",
        (0.0, 0.0, 0.002),
        (w_u * 0.78 * SCALE, h_u * 0.88 * SCALE, 0.004),
        mats["base"],
        bevel=0.0008,
        parent=root,
    )
    add_cuboid(
        f"{name}.slot",
        (0.0, 0.0, 0.0045),
        (w_u * 0.48 * SCALE, h_u * 0.62 * SCALE, 0.001),
        mats["alloy"],
        bevel=0.0004,
        parent=root,
    )
    lever = add_cuboid(
        name,
        (0.0, h_u * 0.05 * SCALE * math.sin(tilt_rad * 2.0), 0.0105),
        (w_u * 0.26 * SCALE, h_u * 0.46 * SCALE, 0.011),
        mats["alloy"],
        bevel=0.0008,
        parent=root,
    )
    lever.rotation_euler = (tilt_rad, 0.0, 0.0)
    return root


def build_lamp_button_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    w_u: float,
    h_u: float,
    state: str,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Open-sided bezel + traveling plunger button (`off`, `on`, `glow`, `pressed`)."""
    root = bpy.data.objects.new(f"{name}.root", None)
    root.location = (cx, cy, z_base)
    bpy.context.collection.objects.link(root)

    add_cuboid(
        f"{name}.seat",
        (0.0, 0.0, 0.0013),
        (w_u * 0.98 * SCALE, h_u * 0.97 * SCALE, 0.0026),
        mats["base"],
        bevel=0.0006,
        parent=root,
    )
    rail_w, rail_h = w_u * 0.055, h_u * 0.07
    for side in (-1, 1):
        add_cuboid(
            f"{name}.rim.x{side:+}",
            (side * w_u * 0.46 * SCALE, 0.0, 0.0036),
            (rail_w * SCALE, h_u * 0.96 * SCALE, 0.0032),
            mats["base"],
            bevel=0.00028,
            parent=root,
        )
        add_cuboid(
            f"{name}.rim.y{side:+}",
            (0.0, -side * h_u * 0.445 * SCALE, 0.0036),
            (w_u * 0.865 * SCALE, rail_h * SCALE, 0.0032),
            mats["base"],
            bevel=0.00028,
            parent=root,
        )
    depress = 0.0039 if state == "pressed" else 0.0
    cap_mat = {
        "off": mats["button_off"],
        "on": mats["button_on"],
        "glow": mats["button_glow"],
        "pressed": mats["button_on"],
    }[state]
    add_cuboid(
        name,
        (0.0, 0.0, 0.0077 - depress),
        (w_u * 0.83 * SCALE, h_u * 0.75 * SCALE, 0.0048),
        cap_mat,
        bevel=0.00065,
        parent=root,
    )
    return root


def build_wheel_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    w_u: float,
    h_u: float,
    pos_norm: float,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build performance pitch/mod wheel at normalized position 0.0 (bottom) .. 1.0 (top)."""
    root = bpy.data.objects.new(f"{name}.root", None)
    root.location = (cx, cy, z_base)
    bpy.context.collection.objects.link(root)

    add_cuboid(
        f"{name}.recess",
        (0.0, 0.0, 0.0025),
        (w_u * SCALE, h_u * SCALE, 0.005),
        mats["base"],
        bevel=0.0008,
        parent=root,
    )
    add_cuboid(
        name,
        (0.0, 0.0, 0.010),
        (w_u * 0.83 * SCALE, h_u * 0.86 * SCALE, 0.012),
        mats["phenolic"],
        bevel=0.004,
        parent=root,
    )
    # Witness groove shifts smoothly across travel (-0.34 .. +0.34 of wheel height)
    shift = (pos_norm - 0.5) * 0.64
    for n in range(-4, 5):
        frac = n * 0.068 + shift
        if abs(frac) > 0.39:
            continue
        colour = "ink" if n == 0 else "dial"
        add_cuboid(
            f"{name}.groove{n}",
            (0.0, frac * h_u * SCALE, 0.0161),
            (w_u * 0.67 * SCALE, 3.0 * SCALE, 0.0006),
            mats[colour],
            bevel=0.0001,
            parent=root,
        )
    return root


def build_jewel_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    r_u: float,
    mat_dome: bpy.types.Material,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    bezel = add_lathe(
        f"{name}.bezel",
        cx,
        cy,
        z_base,
        r_u,
        [(0.95, 0.0), (1.0, 0.001), (0.91, 0.003), (0.77, 0.0036)],
        mats["alloy"],
    )
    dome = add_lathe(
        name,
        cx,
        cy,
        z_base,
        r_u,
        [(0.71, 0.0036), (0.74, 0.0055), (0.66, 0.0072), (0.44, 0.0088), (0.20, 0.0092)],
        mat_dome,
    )
    return bezel, dome


def build_jack_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    r_u: float,
    mats: dict[str, bpy.types.Material],
) -> None:
    add_lathe(
        f"{name}.bezel",
        cx,
        cy,
        z_base,
        r_u,
        [(0.95, 0.0), (1.0, 0.002), (0.91, 0.004), (0.59, 0.0042)],
        mats["alloy"],
    )
    add_lathe(
        name,
        cx,
        cy,
        z_base,
        r_u,
        [(0.60, 0.0042), (0.49, 0.0049), (0.38, 0.0051)],
        mats["base"],
    )


def build_glass_housing_at(
    name: str,
    cx: float,
    cy: float,
    z_base: float,
    w_u: float,
    h_u: float,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Empty smoked glass housing (zero dynamic text/artwork baked)."""
    add_cuboid(
        f"{name}.bezel",
        (cx, cy, z_base + 0.0018),
        (w_u * SCALE, h_u * SCALE, 0.0036),
        mats["base"],
        bevel=0.0008,
    )
    add_cuboid(
        name,
        (cx, cy, z_base + 0.00395),
        ((w_u - 8.0) * SCALE, (h_u - 6.0) * SCALE, 0.0013),
        mats["glass"],
        bevel=0.0005,
    )


def build_marble_cup_at(
    cx: float,
    cy: float,
    z_base: float,
    mats: dict[str, bpy.types.Material],
    name_prefix: str = "EndCup",
) -> bpy.types.Object:
    add_lathe(
        f"{name_prefix}.rim",
        cx,
        cy,
        z_base,
        48.0,
        [(1.0, 0.0), (1.0, 0.002), (0.94, 0.005), (0.83, 0.006), (0.76, 0.004), (0.68, 0.001)],
        mats["blue"],
    )
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32, radius=0.0097, location=(cx, cy, z_base + 0.0092)
    )
    ball = bpy.context.object
    ball.name = f"{name_prefix}.marble"
    ball.data.materials.append(mats["marble"])
    for polygon in ball.data.polygons:
        polygon.use_smooth = True
    return ball


def add_shadow_catcher(color_hex: str = "#f7e8cc", roughness: float = 0.84) -> bpy.types.Object:
    """Ivory painted beech Shadow Catcher matching Marble Run's GI bounce."""
    bpy.ops.mesh.primitive_plane_add(size=0.60, location=(0.0, 0.0, 0.0))
    plane = bpy.context.active_object
    plane.name = "ShadowCatcher"
    plane.is_shadow_catcher = True
    mat = bpy.data.materials.new("CatcherMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = studio_rig.hex_to_lin(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.26
    plane.data.materials.append(mat)
    return plane


def read_png_rgba(path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)
    return np.flipud(arr)


def save_rgba_png(arr_top_down: np.ndarray, out_path: Path, mode: str = "RGBA") -> None:
    h, w, _ = arr_top_down.shape
    flipped = np.flipud(arr_top_down).astype(np.float32)
    img = bpy.data.images.new("AtlasOut", width=w, height=h, alpha=(mode == "RGBA"))
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    bpy.context.scene.render.image_settings.color_mode = mode
    img.save()
    bpy.data.images.remove(img)


def build_console_engravings(
    layout: dict,
    controls: list[dict],
    include_lower_perf: bool,
    include_lower_dividers: bool,
) -> list[str]:
    marks = print_layers(layout, controls)
    marks.extend(route_furniture(PANEL_FOOT - layout["panel"]["face"], physical=True))
    if include_lower_dividers:
        marks.extend(
            [
                line(30, PANEL_FOOT + 1, WIDTH - 30, PANEL_FOOT + 1, 4),
                line(30, 1047, WIDTH - 30, 1047, 3),
            ]
        )
    if include_lower_perf:
        marks.extend([text(195, 1058, "PERFORMANCE", 22), velocity_label()])
        for c in controls:
            if c["surface"] == "wheels":
                x, y = c["pos"]
                if c["kind"] == "wheel":
                    marks.append(text(x, c["hit"][3] + 19, performance_label(c), 23))
                elif c["kind"] in {"toggle", "switch"}:
                    marks.append(text(132, y, performance_label(c), 20))
    return marks


def build_static_backdrop_scene(
    layout: dict,
    controls: list[dict],
    y_top: float,
    y_bottom: float,
    ink_png: Path,
    *,
    samples: int,
    include_preset_rail: bool,
    include_keyboard_well: bool,
    include_perf_static: bool,
    grip_pos: tuple[float, float] | None,
    with_seam_ref_controls: bool = False,
) -> tuple[bpy.types.Scene, str, dict[str, bpy.types.Material]]:
    scene, backend = studio_rig.reset_scene(samples=samples, transparent=False)
    required = "METAL" if sys.platform == "darwin" else "OPTIX"
    if backend != required and backend != "CUDA":
        raise SystemExit(f"Stage 2 requires GPU Cycles ({required}/CUDA), got {backend}.")

    mats = make_materials(ink_png)
    middle = (y_top + y_bottom) * 0.5
    face_top = PANEL_FOOT - layout["panel"]["face"]

    def xy(ux: float, uy: float) -> tuple[float, float]:
        return ((ux - WIDTH * 0.5) * SCALE, (middle - uy) * SCALE)

    # Rounded natural beech cabinet with shallow tabletop rake
    outline = [(0.0, y_top), (0.0, y_bottom), (float(WIDTH), y_bottom), (float(WIDTH), y_top)]
    upper = [(*xy(x, y), FACE_Z - 0.0003) for x, y in outline]
    lower = [(*xy(x, y), -0.052 if y == y_top else -0.021) for x, y in outline]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    faces.extend((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))
    mesh = bpy.data.meshes.new("Rounded beech cabinet")
    mesh.from_pydata(lower + upper, [], faces)
    mesh.update()
    cab = bpy.data.objects.new("Rounded beech cabinet", mesh)
    bpy.context.collection.objects.link(cab)
    cab.data.materials.append(mats["cabinet"])
    add_bevel(cab, 0.0043)

    # Painted ivory beech top plate with high-res silkscreen ink
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, FACE_Z))
    face = bpy.context.object
    face.name = "PaintedBeechFace"
    face.data.materials.append(mats["enamel"])
    face.scale = (WIDTH * SCALE, (y_bottom - y_top) * SCALE, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # 4 chassis fasteners
    for i, (sx, sy, sr) in enumerate(layout["fixtures"]["screws"]):
        cx, cy = xy(sx, sy + face_top)
        add_lathe(f"chassis.fastener{i}", cx, cy, FACE_Z, sr, [(0.95, 0.0), (1.0, 0.001), (0.90, 0.002)], mats["alloy"])
        add_cuboid(
            f"chassis.fastener{i}.slot",
            (cx, cy, FACE_Z + 0.00215),
            (sr * SCALE, sr * 0.20 * SCALE, 0.0003),
            mats["base"],
            bevel=0.0001,
        )

    # Cobalt twin marble-run tracks + MIX collector + auxiliary combiner + end cup + glass marble
    cap_font = bpy.data.fonts.load(str(REPO / "third_party/urw-gothic/URWGothic-Demi.otf"))
    for index, points in enumerate(tracks(face_top)):
        for side in (-1, 1):
            cname = f"Track {index + 1} rail {side:+}"
            curve = bpy.data.curves.new(cname, "CURVE")
            curve.dimensions = "3D"
            curve.bevel_depth = 0.00102
            curve.bevel_resolution = 4
            curve.use_fill_caps = True
            spline = curve.splines.new("POLY")
            spline.points.add(len(points) - 1)
            for i, (px_u, py_u) in enumerate(points):
                xa, ya = points[max(i - 1, 0)]
                xb, yb = points[min(i + 1, len(points) - 1)]
                u, v = xb - xa, yb - ya
                dist = math.hypot(u, v)
                bx, by = xy(px_u - side * 7.0 * v / dist, py_u + side * 7.0 * u / dist)
                spline.points[i].co = (bx, by, FACE_Z + 0.0012, 1.0)
            obj = bpy.data.objects.new(cname, curve)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(mats["blue"])

    for cname, (mx, my, mr) in (("Mixer collector", MIX), ("Auxiliary combiner", INLETS)):
        cx, cy = xy(mx, my + face_top)
        add_lathe(cname, cx, cy, FACE_Z, mr, [(1.0, 0.0), (1.0, 0.002), (0.92, 0.0032)], mats["blue"])
        add_lathe(f"{cname}.insert", cx, cy, FACE_Z, mr * 0.58, [(1.0, 0.003), (0.90, 0.0037)], mats["base"])
        if cname == "Mixer collector":
            glyphs = bpy.data.curves.new("MixCollectorText", "FONT")
            glyphs.body = "MIX"
            glyphs.font = cap_font
            glyphs.align_x = "CENTER"
            glyphs.size = 24.0 * SCALE
            glyphs.materials.append(mats["ink"])
            tobj = bpy.data.objects.new("MixCollectorText", glyphs)
            bpy.context.collection.objects.link(tobj)
            bpy.context.view_layer.update()
            if tobj.dimensions.x > mr * SCALE:
                tobj.scale.x = mr * SCALE / tobj.dimensions.x
            bb = tobj.bound_box
            tobj.location = (
                cx - (bb[0][0] + bb[6][0]) * 0.5 * tobj.scale.x,
                cy - (bb[0][1] + bb[6][1]) * 0.5,
                FACE_Z + 0.0039,
            )

    bx, by = xy(BALL[0], BALL[1] + face_top)
    build_marble_cup_at(bx, by, FACE_Z, mats)

    by_id = {c["id"]: c for c in controls}

    # Static upper fixtures ONLY (PHONES jack, unlit POWER & OVERLOAD jewels, empty glass housings)
    for cid in ("phones", "power_lamp", "overload", "quality_indicator", "standalone.tempo"):
        c = by_id[cid]
        cx, cy = xy(*c["pos"])
        l, t, r, b = c["hit"]
        w, h = r - l, b - t
        if cid == "phones":
            build_jack_at("phones", cx, cy, FACE_Z, min(w, h) * 0.43, mats)
        elif cid == "power_lamp":
            build_jewel_at("power_lamp", cx, cy, FACE_Z, min(w, h) * 0.37, mats["power"], mats)
        elif cid == "overload":
            build_jewel_at("overload", cx, cy, FACE_Z, min(w, h) * 0.37, mats["overload"], mats)
        elif cid == "quality_indicator":
            build_glass_housing_at("quality_indicator", cx, cy, FACE_Z, w * 0.94, h * 0.95, mats)
        elif cid == "standalone.tempo":
            build_glass_housing_at("standalone.tempo", cx, cy, FACE_Z, w, h, mats)

    if include_preset_rail:
        rcx, rcy = xy(1554.0, 980.0)
        add_cuboid(
            "RecessedPresetRail",
            (rcx, rcy, FACE_Z + 0.0009),
            (3048.0 * SCALE, 69.0 * SCALE, 0.0018),
            mats["cabinet"],
            bevel=0.0008,
        )
        rn = by_id["rail.name"]
        l, t, r, b = rn["hit"]
        build_glass_housing_at("rail.name", *xy(*rn["pos"]), FACE_Z, r - l, b - t, mats)

    if include_keyboard_well:
        kcx, kcy = xy(1726.0, 1408.0)
        add_cuboid(
            "KeyboardWell",
            (kcx, kcy, FACE_Z + 0.001),
            (2684.0 * SCALE, 642.0 * SCALE, 0.002),
            mats["base"],
            bevel=0.0008,
        )
        kr = by_id["keyboard_range"]
        l, t, r, b = kr["hit"]
        build_glass_housing_at("keyboard_range", *xy(*kr["pos"]), FACE_Z, r - l, b - t, mats)

    if include_perf_static:
        vj = by_id["velocity_jack"]
        l, t, r, b = vj["hit"]
        build_jack_at("velocity_jack", *xy(*vj["pos"]), FACE_Z, min(r - l, b - t) * 0.36, mats)
        for i in range(1, 11):
            vl = by_id[f"velocity_lamp.{i}"]
            l, t, r, b = vl["hit"]
            build_jewel_at(
                f"velocity_lamp.{i}", *xy(*vl["pos"]), FACE_Z, min(r - l, b - t) * 0.42, mats["velocity"], mats
            )

    if grip_pos is not None:
        gx, gy = grip_pos
        for idx in range(3):
            rcx, rcy = xy(gx + 7.0 + 8.0 * idx, gy + 8.0)
            ridge = add_cuboid(
                f"resize_grip.{idx}",
                (rcx, rcy, FACE_Z + 0.001),
                (3.8 * SCALE, 27.0 * SCALE, 0.002),
                mats["guard"],
                bevel=0.00026,
            )
            ridge.rotation_euler.z = -0.62

    # Optional: place all 49 upper moving controls at SEAM_REF_PATCH for single-light seam audit reference!
    if with_seam_ref_controls:
        for cid in UPPER_CONTROLS_ORDER:
            c = by_id[cid]
            val = SEAM_REF_PATCH[cid]
            cx, cy = xy(*c["pos"])
            l, t, r, b = c["hit"]
            w, h = r - l, b - t
            kind = c["kind"]
            if kind == "knob":
                ang = -102.0 + 204.0 * val
                build_knob_at(cid, cx, cy, FACE_Z, dial_radius(c), 12, ang, mats)
            elif kind == "selector":
                steps = 4 if cid in {"filter_mode", "filter_poles"} else 6
                idx = round(val * (steps - 1))
                ang = -102.0 + 204.0 * idx / (steps - 1)
                build_knob_at(cid, cx, cy, FACE_Z, dial_radius(c), 8, ang, mats)
            elif cid == "power":
                tilt = 0.30 if val >= 0.5 else -0.30
                build_toggle_at(cid, cx, cy, FACE_Z, w, h, tilt, mats)
            elif kind == "toggle":
                step = round(val * 2.0)
                tilt = (-0.32, 0.0, 0.32)[step]
                build_toggle_at(cid, cx, cy, FACE_Z, w, h, tilt, mats)
            elif kind == "button":
                state = "on" if val >= 0.5 else "off"
                build_lamp_button_at(cid, cx, cy, FACE_Z, 66.0, 34.0, state, mats)
            elif kind == "switch":
                build_rocker_at(cid, cx, cy, FACE_Z, w, h, val >= 0.5, mats)

    sample_lights(scene)
    height_px = round(FACE_W * (y_bottom - y_top) / WIDTH)
    studio_rig.make_ortho_cam(scene, 0.0, 0.0, FACE_W, height_px, PX_PER_M)
    return scene, backend, mats


def render_drawer_backdrop(
    out_path: Path,
    work_dir: Path,
    stem: str,
    tray_h_u: float,
    svg_marks: list[str],
    glass_boxes: list[tuple[float, float, float, float]],
    samples: int,
) -> tuple[int, int]:
    """Render a native-4K (3840 wide) static Cycles drawer/tray backdrop."""
    ink_w = 6216
    save(work_dir, f"{stem}-ink", svg(tray_h_u, svg_marks, 0.0), ink_w)
    scene, _ = studio_rig.reset_scene(samples=samples, transparent=False)
    mats = make_materials(work_dir / f"{stem}-ink.png")
    # Paint the drawer surface with the warm satin cream tray tint + printed ink
    nodes = mats["enamel"].node_tree.nodes
    for n in nodes:
        if n.type == "MIX_RGB" and n.inputs[1].is_linked is False:
            # Tint base ivory toward warm beech tray (#e6d4b2)
            base_lin = studio_rig.hex_to_lin("#e6d4b2")
            n.inputs[1].default_value = base_lin
            n.inputs[2].default_value = (*[v * 0.84 for v in base_lin[:3]], 1.0)
            break

    w_m = WIDTH * SCALE
    h_m = tray_h_u * SCALE
    # Outer beech backing + raised cream tray
    add_cuboid("TrayBacking", (0.0, 0.0, -0.014), (w_m, h_m, 0.028), mats["cabinet"], bevel=0.0025)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, FACE_Z))
    plate = bpy.context.object
    plate.name = "TrayFace"
    plate.data.materials.append(mats["enamel"])
    plate.scale = (w_m, h_m, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    mid_y = tray_h_u * 0.5
    for idx, (gx, gy, gw, gh) in enumerate(glass_boxes):
        cx = (gx - WIDTH * 0.5) * SCALE
        cy = (mid_y - gy) * SCALE
        build_glass_housing_at(f"tray.glass.{idx}", cx, cy, FACE_Z, gw, gh, mats)

    sample_lights(scene)
    height_px = round(FACE_W * tray_h_u / WIDTH)
    studio_rig.make_ortho_cam(scene, 0.0, 0.0, FACE_W, height_px, PX_PER_M)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    return FACE_W, height_px


def render_atlas_frames(
    out_path: Path,
    cell_w: int,
    cell_h: int,
    anchor: tuple[int, int],
    cols: int,
    frame_count: int,
    samples: int,
    build_scene_fn,
    set_frame_fn,
) -> tuple[int, int]:
    """Generic Shadow-Catcher sprite atlas renderer sharing Marble Run's exact studio rig."""
    t0 = time.time()
    scene, _ = studio_rig.reset_scene(samples=samples, transparent=True)
    sample_lights(scene)
    add_shadow_catcher()
    mats = make_materials(None)
    ctx = build_scene_fn(mats)

    ax, ay = anchor
    cam_cx = (cell_w * 0.5 - ax) / PX_PER_M
    cam_cy = -(cell_h * 0.5 - ay) / PX_PER_M
    studio_rig.make_ortho_cam(scene, cam_cx, cam_cy, cell_w, cell_h, PX_PER_M)

    rows = math.ceil(frame_count / cols)
    atlas = np.zeros((rows * cell_h, cols * cell_w, 4), dtype=np.float32)

    with tempfile.TemporaryDirectory() as td:
        tmp_png = Path(td) / "frame.png"
        scene.render.filepath = str(tmp_png)
        for i in range(frame_count):
            set_frame_fn(ctx, i, mats)
            bpy.ops.render.render(write_still=True)
            row_i, col_i = divmod(i, cols)
            atlas[
                row_i * cell_h : (row_i + 1) * cell_h,
                col_i * cell_w : (col_i + 1) * cell_w,
            ] = read_png_rgba(tmp_png)

    save_rgba_png(atlas, out_path, mode="RGBA")
    print(f"  ATLAS {out_path.name:30s} {cols}x{rows} ({frame_count:2d}f, {cell_w}x{cell_h}) in {time.time() - t0:.1f}s", flush=True)
    return cols, rows


def export_all(out_dir: Path, samples_backdrop: int, samples_sprite: int, backdrops_only: bool, sprites_only: bool) -> None:
    raw_dir = out_dir / "vst-pack-raw"
    bd_dir = out_dir / "backdrops"
    work_dir = out_dir / "tmp-ink"
    for d in (raw_dir, bd_dir, work_dir):
        d.mkdir(parents=True, exist_ok=True)

    layout, controls = inputs()
    by_id = {c["id"]: c for c in controls}
    top = drawing_top(layout)  # -175
    face_top = PANEL_FOOT - layout["panel"]["face"]  # -85
    upper_h_px = round(FACE_W * (PANEL_FOOT - top) / WIDTH)  # 1359

    backdrops_meta: dict[str, dict] = {}

    if not sprites_only:
        print("=== Rendering 8 Native-4K Static Backdrops + 1 Ground-Truth Seam Reference ===", flush=True)
        # 1. Upper faceplate backdrop (`face-3d.png`, 3840x1359) + Ground-truth seam reference
        upper_marks = build_console_engravings(layout, controls, include_lower_perf=False, include_lower_dividers=False)
        save(work_dir, "upper-ink", svg(PANEL_FOOT - top, upper_marks, top), 6216)

        t0 = time.time()
        scene, backend, _ = build_static_backdrop_scene(
            layout, controls, top, PANEL_FOOT, work_dir / "upper-ink.png",
            samples=samples_backdrop,
            include_preset_rail=False,
            include_keyboard_well=False,
            include_perf_static=False,
            grip_pos=None,
            with_seam_ref_controls=False,
        )
        face_raw = raw_dir / "face-3d.png"
        scene.render.filepath = str(face_raw)
        bpy.ops.render.render(write_still=True)
        print(f"  BACKDROP face-3d.png ({FACE_W}x{upper_h_px}, {backend}, {samples_backdrop}spp) in {time.time() - t0:.1f}s", flush=True)
        backdrops_meta["upper"] = {
            "file": "face-3d.png", "w": FACE_W, "h": upper_h_px,
            "y_top_u": top, "y_bottom_u": PANEL_FOOT, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # Ground-truth seam reference (same scene + all 49 upper controls at SEAM_REF_PATCH)
        t0 = time.time()
        scene, _, _ = build_static_backdrop_scene(
            layout, controls, top, PANEL_FOOT, work_dir / "upper-ink.png",
            samples=samples_backdrop,
            include_preset_rail=False,
            include_keyboard_well=False,
            include_perf_static=False,
            grip_pos=None,
            with_seam_ref_controls=True,
        )
        scene.render.filepath = str(raw_dir / "hero-seam-ref.png")
        bpy.ops.render.render(write_still=True)
        print(f"  SEAM-REF hero-seam-ref.png ({FACE_W}x{upper_h_px}) in {time.time() - t0:.1f}s", flush=True)

        # 2. Full console KEYS backdrop (3840x2409)
        full_marks = build_console_engravings(layout, controls, include_lower_perf=True, include_lower_dividers=True)
        save(work_dir, "console-perf-ink", svg(HEIGHT - top, full_marks, top), 6216)
        full_h_px = round(FACE_W * (HEIGHT - top) / WIDTH)

        t0 = time.time()
        scene, _, _ = build_static_backdrop_scene(
            layout, controls, top, HEIGHT, work_dir / "console-perf-ink.png",
            samples=samples_backdrop,
            include_preset_rail=True,
            include_keyboard_well=True,
            include_perf_static=True,
            grip_pos=(3062.0, 1744.0),
        )
        scene.render.filepath = str(bd_dir / "backdrop-console-keys.png")
        bpy.ops.render.render(write_still=True)
        print(f"  BACKDROP backdrop-console-keys.png ({FACE_W}x{full_h_px}) in {time.time() - t0:.1f}s", flush=True)
        backdrops_meta["console_keys"] = {
            "file": "backdrops/backdrop-console-keys.png", "w": FACE_W, "h": full_h_px,
            "y_top_u": top, "y_bottom_u": HEIGHT, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 3. Full console clean lower bay (GLOBAL / LFO / EXP, 3840x2409)
        t0 = time.time()
        scene, _, _ = build_static_backdrop_scene(
            layout, controls, top, HEIGHT, work_dir / "console-perf-ink.png",
            samples=samples_backdrop,
            include_preset_rail=True,
            include_keyboard_well=False,
            include_perf_static=True,
            grip_pos=(3062.0, 1744.0),
        )
        scene.render.filepath = str(bd_dir / "backdrop-console-lower-clean.png")
        bpy.ops.render.render(write_still=True)
        print(f"  BACKDROP backdrop-console-lower-clean.png ({FACE_W}x{full_h_px}) in {time.time() - t0:.1f}s", flush=True)
        backdrops_meta["console_lower_clean"] = {
            "file": "backdrops/backdrop-console-lower-clean.png", "w": FACE_W, "h": full_h_px,
            "y_top_u": top, "y_bottom_u": HEIGHT, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 4. Full console MACRO substrate (no performance wheel labels/jacks/lamps on left, 3840x2409)
        macro_marks = build_console_engravings(layout, controls, include_lower_perf=False, include_lower_dividers=True)
        save(work_dir, "console-macro-ink", svg(HEIGHT - top, macro_marks, top), 6216)
        t0 = time.time()
        scene, _, _ = build_static_backdrop_scene(
            layout, controls, top, HEIGHT, work_dir / "console-macro-ink.png",
            samples=samples_backdrop,
            include_preset_rail=True,
            include_keyboard_well=True,
            include_perf_static=False,
            grip_pos=(3062.0, 1744.0),
        )
        scene.render.filepath = str(bd_dir / "backdrop-console-macro.png")
        bpy.ops.render.render(write_still=True)
        print(f"  BACKDROP backdrop-console-macro.png ({FACE_W}x{full_h_px}) in {time.time() - t0:.1f}s", flush=True)
        backdrops_meta["console_macro"] = {
            "file": "backdrops/backdrop-console-macro.png", "w": FACE_W, "h": full_h_px,
            "y_top_u": top, "y_bottom_u": HEIGHT, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 5. Collapsed compact console (PANEL collapsed, 3840x1484)
        compact_bottom = 1026.0
        compact_h_px = round(FACE_W * (compact_bottom - top) / WIDTH)
        compact_marks = build_console_engravings(layout, controls, include_lower_perf=False, include_lower_dividers=True)
        save(work_dir, "compact-ink", svg(compact_bottom - top, compact_marks, top), 6216)
        t0 = time.time()
        scene, _, _ = build_static_backdrop_scene(
            layout, controls, top, compact_bottom, work_dir / "compact-ink.png",
            samples=samples_backdrop,
            include_preset_rail=True,
            include_keyboard_well=False,
            include_perf_static=False,
            grip_pos=(3062.0, 990.0),
        )
        scene.render.filepath = str(bd_dir / "backdrop-compact.png")
        bpy.ops.render.render(write_still=True)
        print(f"  BACKDROP backdrop-compact.png ({FACE_W}x{compact_h_px}) in {time.time() - t0:.1f}s", flush=True)
        backdrops_meta["compact"] = {
            "file": "backdrops/backdrop-compact.png", "w": FACE_W, "h": compact_h_px,
            "y_top_u": top, "y_bottom_u": compact_bottom, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 6. ARP drawer tray backdrop (3840x396)
        arp_y0 = 1041.0
        arp_h = 320.0
        arp_marks = [
            line(40, 62, WIDTH - 40, 62, 3, EDGE),
            text(552, 36, "ARP CONTROL", 26, COBALT),
            text(1112, 36, "DIRECTION", 26, COBALT),
            text(2268, 36, "TIMING", 26, COBALT),
        ]
        arp_glass = []
        for c in controls:
            if c["surface"] == "arp" and c["kind"] == "display":
                l, t, r, b = c["hit"]
                arp_glass.append((c["pos"][0], c["pos"][1] - arp_y0, r - l, b - t))
        w_px, h_px = render_drawer_backdrop(
            bd_dir / "backdrop-drawer-arp.png", work_dir, "drawer-arp", arp_h, arp_marks, arp_glass, samples_backdrop
        )
        print(f"  BACKDROP backdrop-drawer-arp.png ({w_px}x{h_px})", flush=True)
        backdrops_meta["drawer_arp"] = {
            "file": "backdrops/backdrop-drawer-arp.png", "w": w_px, "h": h_px,
            "y_top_u": arp_y0, "y_bottom_u": arp_y0 + arp_h, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 7. Standalone FX drawer tray backdrop (3840x528)
        fx_y0 = 1041.0
        fx_h = 428.0
        fx_marks = [
            line(40, 44, WIDTH - 40, 44, 3, EDGE),
            text(402, 24, "EFFECTS", 24, COBALT, left=True),
        ]
        fx_glass = []
        for c in controls:
            if c["surface"] == "fx" and c["kind"] == "display":
                l, t, r, b = c["hit"]
                fx_glass.append((c["pos"][0], c["pos"][1] - fx_y0, r - l, b - t))
        w_px, h_px = render_drawer_backdrop(
            bd_dir / "backdrop-drawer-fx.png", work_dir, "drawer-fx", fx_h, fx_marks, fx_glass, samples_backdrop
        )
        print(f"  BACKDROP backdrop-drawer-fx.png ({w_px}x{h_px})", flush=True)
        backdrops_meta["drawer_fx"] = {
            "file": "backdrops/backdrop-drawer-fx.png", "w": w_px, "h": h_px,
            "y_top_u": fx_y0, "y_bottom_u": fx_y0 + fx_h, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

        # 8. Preset Browser / MIDI bay backdrop (3840x944)
        presets_y0 = 1045.0
        presets_h = 764.0
        src_presets = json.loads((out_dir / "source-layout/page-presets.json").read_text())
        preset_windows = {c["param"]: c for c in src_presets["controls"] if c.get("role") == "preset"}
        presets_marks = []
        presets_glass = []
        for role, label in (("list", "PRESETS"), ("tags", "TAGS"), ("status", "")):
            w_info = preset_windows[role]
            gx = float(w_info["x"])
            gy = float(w_info["y"]) + PANEL_FOOT - presets_y0
            gw, gh = float(w_info["w"]), float(w_info["h"])
            presets_glass.append((gx, gy, gw, gh))
            if label:
                presets_marks.append(text(gx - gw * 0.5 + 24.0, gy - gh * 0.5 - 24.0, label, 23, COBALT, left=True))
        w_px, h_px = render_drawer_backdrop(
            bd_dir / "backdrop-drawer-presets.png", work_dir, "drawer-presets", presets_h, presets_marks, presets_glass, samples_backdrop
        )
        print(f"  BACKDROP backdrop-drawer-presets.png ({w_px}x{h_px})", flush=True)
        backdrops_meta["drawer_presets"] = {
            "file": "backdrops/backdrop-drawer-presets.png", "w": w_px, "h": h_px,
            "y_top_u": presets_y0, "y_bottom_u": presets_y0 + presets_h, "moving_controls_baked": 0, "lit_lamps_baked": 0, "dynamic_text_baked": 0,
        }

    sprites_meta: dict[str, dict] = {}
    if not backdrops_only:
        print("=== Rendering 18 Calibrated-Ready Shadow-Catcher RGBA Sprite Atlases ===", flush=True)
        angles_49 = [round(-102.0 + 204.0 * i / 48.0, 4) for i in range(49)]
        angles_6 = [round(-102.0 + 204.0 * i / 5.0, 4) for i in range(6)]
        angles_4 = [round(-102.0 + 204.0 * i / 3.0, 4) for i in range(4)]

        # 1. knob_std (12 flutes, r=49.6 u, 49 frames)
        def _build_knob(radius_u: float, flutes: int):
            def _b(mats):
                return build_knob_at("knob", 0.0, 0.0, 0.0, radius_u, flutes, 0.0, mats)
            return _b

        def _set_knob(angles: list[float]):
            def _s(root, i, _mats):
                root.rotation_euler = (0.0, 0.0, -math.radians(angles[i]))
            return _s

        for key, fname, r_u, flutes, cell, anchor, cols, angles in [
            ("knob_std", "knob-std-atlas.png", 49.6, 12, 208, (96, 96), 7, angles_49),
            ("knob_big", "knob-big-atlas.png", 54.02, 12, 224, (104, 104), 7, angles_49),
            ("knob_selector_6", "knob-selector6-atlas.png", 48.0, 8, 208, (96, 96), 6, angles_6),
            ("knob_selector_4", "knob-selector4-atlas.png", 48.0, 8, 208, (96, 96), 4, angles_4),
            ("knob_lower", "knob-lower-atlas.png", 34.0, 12, 160, (74, 74), 7, angles_49),
        ]:
            c_n, r_n = render_atlas_frames(
                raw_dir / fname, cell, cell, anchor, cols, len(angles), samples_sprite,
                _build_knob(r_u, flutes), _set_knob(angles),
            )
            sprites_meta[key] = {
                "file": fname, "kind": "knob",
                "cell_w": cell, "cell_h": cell, "anchor": list(anchor),
                "body_r": round(r_u * PX_PER_UNIT, 2),
                "cols": c_n, "rows": r_n, "frames": len(angles),
                "angles_deg": angles,
            }

        # 6 & 7. Horizontal & Vertical Vermilion Rockers
        def _build_rocker(w_u: float, h_u: float):
            def _b(mats):
                root = build_rocker_at("rocker", 0.0, 0.0, 0.0, w_u, h_u, False, mats)
                cap = bpy.data.objects["rocker"]
                lens = bpy.data.objects["rocker.lens"]
                return (root, cap, lens, w_u > h_u)
            return _b

        def _set_rocker(ctx, i, mats):
            _, cap, lens, horiz = ctx
            active = (i == 1)
            ang = 0.32 if active else -0.32
            cap.rotation_euler = (-ang if not horiz else 0.0, ang if horiz else 0.0, 0.0)
            lens.data.materials[0] = mats["button_on"] if active else mats["button_off"]

        for key, fname, w_u, h_u, cw, ch, anchor, orient in [
            ("rocker_horiz", "rocker-horiz-atlas.png", 116.0, 58.0, 208, 128, (98, 58), "right"),
            ("rocker_vert", "rocker-vert-atlas.png", 58.0, 121.0, 128, 208, (58, 98), "top"),
        ]:
            c_n, r_n = render_atlas_frames(
                raw_dir / fname, cw, ch, anchor, 2, 2, samples_sprite,
                _build_rocker(w_u, h_u), _set_rocker,
            )
            sprites_meta[key] = {
                "file": fname, "kind": "rocker", "orient": orient,
                "cell_w": cw, "cell_h": ch, "anchor": list(anchor),
                "body_w": round(w_u * 0.91 * PX_PER_UNIT, 2),
                "body_h": round(h_u * 0.86 * PX_PER_UNIT, 2),
                "cols": c_n, "rows": r_n, "frames": 2,
            }

        # 8, 9, 10. Toggles (POWER 2-way, QUALITY 3-way, NOTE PRIORITY 3-way)
        def _build_toggle(w_u: float, h_u: float):
            def _b(mats):
                build_toggle_at("toggle", 0.0, 0.0, 0.0, w_u, h_u, 0.0, mats)
                return (bpy.data.objects["toggle"], h_u)
            return _b

        def _set_toggle(tilts: list[float]):
            def _s(ctx, i, _mats):
                lever, h_u = ctx
                t = tilts[i]
                lever.rotation_euler = (t, 0.0, 0.0)
                lever.location.y = h_u * 0.05 * SCALE * math.sin(t * 2.0)
            return _s

        for key, fname, w_u, h_u, cw, ch, anchor, tilts, kind in [
            ("toggle_power", "toggle-power-atlas.png", 52.0, 128.0, 120, 216, (54, 102), [-0.30, 0.30], "rocker"),
            ("toggle_quality", "toggle-quality-atlas.png", 58.0, 88.8, 120, 168, (54, 78), [-0.32, 0.0, 0.32], "toggle"),
            ("toggle_priority", "toggle-priority-atlas.png", 72.0, 60.0, 136, 128, (62, 58), [-0.30, 0.0, 0.30], "toggle"),
        ]:
            c_n, r_n = render_atlas_frames(
                raw_dir / fname, cw, ch, anchor, len(tilts), len(tilts), samples_sprite,
                _build_toggle(w_u, h_u), _set_toggle(tilts),
            )
            sprites_meta[key] = {
                "file": fname, "kind": kind, "across": False,
                "cell_w": cw, "cell_h": ch, "anchor": list(anchor),
                "body_w": round(w_u * 0.78 * PX_PER_UNIT, 2),
                "body_h": round(h_u * 0.88 * PX_PER_UNIT, 2),
                "cols": c_n, "rows": r_n, "frames": len(tilts),
            }

        # 11, 12, 13. Open-bezel traveling pushbuttons (upper conditional, rail, octave)
        def _build_btn(w_u: float, h_u: float):
            def _b(mats):
                build_lamp_button_at("btn", 0.0, 0.0, 0.0, w_u, h_u, "off", mats)
                return bpy.data.objects["btn"]
            return _b

        def _set_btn(states: list[str]):
            def _s(cap, i, mats):
                st = states[i]
                depress = 0.0039 if st.startswith("pressed") else 0.0
                cap.location.z = 0.0077 - depress
                cap.data.materials[0] = {
                    "off": mats["button_off"],
                    "on": mats["button_on"],
                    "active": mats["button_active"],
                    "glow": mats["button_glow"],
                    "pressed": mats["button_on"],
                    "pressed_active": mats["button_active"],
                }[st]
            return _s

        for key, fname, w_u, h_u, cw, ch, anchor, states in [
            ("button_upper", "button-upper-atlas.png", 66.0, 34.0, 136, 96, (64, 44), ["off", "on", "pressed"]),
            ("button_rail", "button-rail-atlas.png", 102.0, 38.6, 192, 104, (90, 48), ["off", "active", "glow", "pressed_active"]),
            ("button_octave", "button-octave-atlas.png", 42.0, 30.2, 104, 88, (48, 40), ["off", "pressed"]),
        ]:
            c_n, r_n = render_atlas_frames(
                raw_dir / fname, cw, ch, anchor, len(states), len(states), samples_sprite,
                _build_btn(w_u, h_u), _set_btn(states),
            )
            sprites_meta[key] = {
                "file": fname, "kind": "rocker",
                "cell_w": cw, "cell_h": ch, "anchor": list(anchor),
                "body_w": round(w_u * 0.98 * PX_PER_UNIT, 2),
                "body_h": round(h_u * 0.97 * PX_PER_UNIT, 2),
                "cols": c_n, "rows": r_n, "frames": len(states),
            }

        # 14. Performance Pitch / Mod Wheel (11 frames bottom..top)
        def _build_wheel(mats):
            # Build reusable wheel where grooves update per frame
            w_u, h_u = 104.0, 282.0
            root = bpy.data.objects.new("wheel.root", None)
            bpy.context.collection.objects.link(root)
            add_cuboid("wheel.recess", (0.0, 0.0, 0.0025), (w_u * SCALE, h_u * SCALE, 0.005), mats["base"], 0.0008, root)
            add_cuboid("wheel.drum", (0.0, 0.0, 0.010), (w_u * 0.83 * SCALE, h_u * 0.86 * SCALE, 0.012), mats["phenolic"], 0.004, root)
            grooves = []
            for n in range(-4, 5):
                g = add_cuboid(
                    f"wheel.g{n}", (0.0, 0.0, 0.0161),
                    (w_u * 0.67 * SCALE, 3.0 * SCALE, 0.0006),
                    mats["ink" if n == 0 else "dial"], 0.0001, root,
                )
                grooves.append((n, g))
            return (h_u, grooves)

        def _set_wheel(ctx, i, _mats):
            h_u, grooves = ctx
            pos_norm = i / 10.0
            shift = (pos_norm - 0.5) * 0.60
            for n, g in grooves:
                frac = n * 0.068 + shift
                g.location.y = frac * h_u * SCALE
                g.hide_render = abs(frac) > 0.39

        c_n, r_n = render_atlas_frames(
            raw_dir / "wheel-perf-atlas.png", 192, 416, (90, 202), 11, 11, samples_sprite,
            _build_wheel, _set_wheel,
        )
        sprites_meta["wheel_perf"] = {
            "file": "wheel-perf-atlas.png", "kind": "rocker",
            "cell_w": 192, "cell_h": 416, "anchor": [90, 202],
            "body_w": round(104.0 * PX_PER_UNIT, 2), "body_h": round(282.0 * PX_PER_UNIT, 2),
            "cols": c_n, "rows": r_n, "frames": 11,
        }

        # 15 & 16. Hinged White & Black Keys (2 frames: RELEASED, PRESSED)
        def _build_key(w_u: float, h_u: float, depth_m: float, mat_key: str):
            def _b(mats):
                # Hinge at top (+Y) so rotating around +X dips the front tip down!
                w_m, h_m = w_u * SCALE, h_u * SCALE
                pts = [
                    (-w_m * 0.5, -h_m, 0.0), (w_m * 0.5, -h_m, 0.0), (w_m * 0.5, 0.0, 0.0), (-w_m * 0.5, 0.0, 0.0),
                    (-w_m * 0.5, -h_m, depth_m), (w_m * 0.5, -h_m, depth_m), (w_m * 0.5, 0.0, depth_m), (-w_m * 0.5, 0.0, depth_m),
                ]
                faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
                mesh = bpy.data.meshes.new("key")
                mesh.from_pydata(pts, [], faces)
                mesh.update()
                obj = bpy.data.objects.new("key", mesh)
                bpy.context.collection.objects.link(obj)
                obj.data.materials.append(mats[mat_key])
                obj.location = (0.0, h_m * 0.5, 0.003)
                bevel = obj.modifiers.new("KeyEdge", "BEVEL")
                bevel.width = 0.0011
                bevel.segments = 4
                return obj
            return _b

        def _set_key(press_rad: float):
            def _s(obj, i, _mats):
                obj.rotation_euler = (press_rad if i == 1 else 0.0, 0.0, 0.0)
            return _s

        for key, fname, w_u, h_u, depth_m, mat_k, press_rad, cw, ch, anchor in [
            ("key_white", "key-white-atlas.png", 100.0, 588.0, 0.013, "keys", 0.054, 176, 784, (84, 388)),
            ("key_black", "key-black-atlas.png", 58.0, 368.0, 0.020, "guard", 0.062, 128, 512, (60, 250)),
        ]:
            c_n, r_n = render_atlas_frames(
                raw_dir / fname, cw, ch, anchor, 2, 2, samples_sprite,
                _build_key(w_u, h_u, depth_m, mat_k), _set_key(press_rad),
            )
            sprites_meta[key] = {
                "file": fname, "kind": "rocker",
                "cell_w": cw, "cell_h": ch, "anchor": list(anchor),
                "body_w": round(w_u * PX_PER_UNIT, 2), "body_h": round(h_u * PX_PER_UNIT, 2),
                "cols": c_n, "rows": r_n, "frames": 2,
            }

        # 17. Physical Lamp Jewel reference atlas (4 frames: OFF / DIM / MID / BRIGHT)
        def _build_jewel_sprite(mats):
            _, dome = build_jewel_at("jewel", 0.0, 0.0, 0.0, 28.0, mats["power"], mats)
            return dome

        def _set_jewel_sprite(dome, i, mats):
            intensities = (0.0, 0.21, 0.72, 1.46)
            bsdf = mats["power"].node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Emission Color"].default_value = studio_rig.hex_to_lin("#ff8029")
            bsdf.inputs["Emission Strength"].default_value = intensities[i]

        c_n, r_n = render_atlas_frames(
            raw_dir / "lamp-jewel-atlas.png", 112, 112, (52, 52), 4, 4, samples_sprite,
            _build_jewel_sprite, _set_jewel_sprite,
        )
        sprites_meta["lamp_jewel"] = {
            "file": "lamp-jewel-atlas.png", "kind": "knob",
            "cell_w": 112, "cell_h": 112, "anchor": [52, 52],
            "body_r": round(28.0 * PX_PER_UNIT, 2),
            "cols": c_n, "rows": r_n, "frames": 4,
        }

        # 18. Vermilion Glass Marble in Cobalt Catch Cup (2 frames: RESTING / SPECULAR)
        def _build_marble_sprite(mats):
            return build_marble_cup_at(0.0, 0.0, 0.0, mats, name_prefix="MarbleCup")

        def _set_marble_sprite(ball, i, mats):
            bsdf = mats["marble"].node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Roughness"].default_value = 0.14 if i == 0 else 0.08

        c_n, r_n = render_atlas_frames(
            raw_dir / "marble-catch-atlas.png", 192, 192, (90, 90), 2, 2, samples_sprite,
            _build_marble_sprite, _set_marble_sprite,
        )
        sprites_meta["marble_catch"] = {
            "file": "marble-catch-atlas.png", "kind": "knob",
            "cell_w": 192, "cell_h": 192, "anchor": [90, 90],
            "body_r": round(48.0 * PX_PER_UNIT, 2),
            "cols": c_n, "rows": r_n, "frames": 2,
        }

    # Build Panel3DAssets-compatible manifest.json for upper panel (49 moving controls + 2 lamps + quality_opening)
    def u_to_upper_px(ux: float, uy: float) -> list[float]:
        return [round(ux * PX_PER_UNIT, 2), round((uy - top) * PX_PER_UNIT, 2)]

    manifest_controls = []
    for cid in UPPER_CONTROLS_ORDER:
        c = by_id[cid]
        pos_px = u_to_upper_px(*c["pos"])
        l, t, r, b = c["hit"]
        w_px = round((r - l) * PX_PER_UNIT, 2)
        h_px = round((b - t) * PX_PER_UNIT, 2)
        kind = c["kind"]
        entry: dict = {
            "param": cid,
            "label": c["label"],
            "pos": pos_px,
            "default": SEAM_REF_PATCH.get(cid, 0.5),
        }
        if kind == "knob":
            entry["kind"] = "knob"
            entry["sprite"] = "knob_big" if cid in {"osc2_frequency", "osc3_frequency"} else "knob_std"
            entry["hit_r"] = round(min(w_px, h_px) * 0.5, 2)
        elif kind == "selector":
            steps = 4 if cid in {"filter_mode", "filter_poles"} else 6
            entry["kind"] = "selector"
            entry["sprite"] = "knob_selector_4" if steps == 4 else "knob_selector_6"
            entry["hit_r"] = round(min(w_px, h_px) * 0.5, 2)
            entry["steps"] = steps
            entry["places"] = list(range(steps))
            entry["angles_deg"] = [round(-102.0 + 204.0 * i / (steps - 1), 4) for i in range(steps)]
        elif cid == "power":
            entry["kind"] = "rocker"
            entry["sprite"] = "toggle_power"
            entry["hit_w"] = w_px
            entry["hit_h"] = h_px
            entry["orient"] = "top"
            entry["colour"] = "nickel"
        elif kind == "toggle":
            entry["kind"] = "toggle"
            entry["sprite"] = "toggle_quality"
            entry["hit_w"] = w_px
            entry["hit_h"] = h_px
            entry["across"] = False
            entry["steps"] = 3
        elif kind == "button":
            entry["kind"] = "button"
            entry["sprite"] = "button_upper"
            entry["hit_w"] = w_px
            entry["hit_h"] = h_px
            entry["steps"] = 3
        else:
            horiz = (r - l) > (b - t)
            entry["kind"] = "rocker"
            entry["sprite"] = "rocker_horiz" if horiz else "rocker_vert"
            entry["hit_w"] = w_px
            entry["hit_h"] = h_px
            entry["orient"] = "right" if horiz else "top"
            entry["colour"] = "vermilion"
        manifest_controls.append(entry)

    # Upper panel linear-light lamps (matching Round 3 Marble Run amber/red jewel colors)
    pl = by_id["power_lamp"]
    ov = by_id["overload"]
    qi = by_id["quality_indicator"]
    manifest_lamps = [
        {
            "id": "power",
            "name": "POWER",
            "pos": u_to_upper_px(*pl["pos"]),
            "dome_r": round(min(pl["hit"][2] - pl["hit"][0], pl["hit"][3] - pl["hit"][1]) * 0.37 * 0.74 * PX_PER_UNIT, 2),
            "bezel_outer_r": round(min(pl["hit"][2] - pl["hit"][0], pl["hit"][3] - pl["hit"][1]) * 0.37 * PX_PER_UNIT, 2),
            "color_srgb": [255, 134, 42],
            "core_srgb": [255, 232, 186],
            "faceted": False,
            "default_drive": 0.78,
        },
        {
            "id": "overload",
            "name": "OVERLOAD",
            "pos": u_to_upper_px(*ov["pos"]),
            "dome_r": round(min(ov["hit"][2] - ov["hit"][0], ov["hit"][3] - ov["hit"][1]) * 0.37 * 0.74 * PX_PER_UNIT, 2),
            "bezel_outer_r": round(min(ov["hit"][2] - ov["hit"][0], ov["hit"][3] - ov["hit"][1]) * 0.37 * PX_PER_UNIT, 2),
            "color_srgb": [255, 62, 32],
            "core_srgb": [255, 224, 172],
            "faceted": False,
            "default_drive": 0.0,
        },
    ]

    # Load existing sprites_meta if only backdrops ran, or save merged
    manifest_path = raw_dir / "manifest.json"
    if not sprites_meta and manifest_path.exists():
        sprites_meta = json.loads(manifest_path.read_text()).get("sprites", {})

    manifest = {
        "format": "ca72-3d-sprite-pack-v1",
        "projection": "flat-orthographic-0deg",
        "use_quality_sprite": True,
        "studio_light_x": [1.0, 0.99],
        "face": {
            "file": "face-3d.png",
            "w": FACE_W,
            "h": upper_h_px,
            "px_per_m": round(PX_PER_M, 4),
            "px_per_unit": round(PX_PER_UNIT, 6),
            "faceplate_rect_px": [
                round(30.0 * PX_PER_UNIT, 2),
                round((face_top - top) * PX_PER_UNIT, 2),
                round((WIDTH - 30.0) * PX_PER_UNIT, 2),
                round((PANEL_FOOT - top) * PX_PER_UNIT, 2),
            ],
        },
        "sprites": sprites_meta,
        "controls": manifest_controls,
        "lamps": manifest_lamps,
        "quality_opening": u_to_upper_px(*qi["pos"]),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    # Full 449-control Stage 2 registry
    def sprite_for_control(c: dict) -> str:
        cid, kind, surf = c["id"], c["kind"], c["surface"]
        if surf == "upper":
            if kind == "knob":
                return "knob_big" if cid in {"osc2_frequency", "osc3_frequency"} else "knob_std"
            if kind == "selector":
                return "knob_selector_4" if cid in {"filter_mode", "filter_poles"} else "knob_selector_6"
            if cid == "power":
                return "toggle_power"
            if kind == "toggle":
                return "toggle_quality"
            if kind == "button":
                return "button_upper"
            if kind == "switch":
                l, t, r, b = c["hit"]
                return "rocker_horiz" if (r - l) > (b - t) else "rocker_vert"
            if kind == "lamp":
                return "dynamic_quality_opening" if cid == "quality_indicator" else "lamp_jewel"
            if kind == "jack":
                return "static_jack_phones"
        if kind == "knob":
            return "knob_lower"
        if kind == "selector":
            return "knob_selector_6"
        if kind == "toggle":
            return "toggle_priority" if surf == "wheels" else "toggle_quality"
        if kind == "switch":
            return "rocker_horiz"
        if kind == "wheel":
            return "wheel_perf"
        if kind == "white_key":
            return "key_white"
        if kind == "black_key":
            return "key_black"
        if kind == "lamp":
            return "lamp_jewel"
        if kind == "button":
            if cid in {"octave_up", "octave_down"}:
                return "button_octave"
            return "button_rail"
        if kind in {"tab", "row", "display", "field", "jack", "grip"}:
            return f"dynamic_{kind}"
        return "dynamic_other"

    stage2_manifest_path = raw_dir / "stage2-manifest.json"
    if not backdrops_meta and stage2_manifest_path.exists():
        backdrops_meta = json.loads(stage2_manifest_path.read_text()).get("backdrops", {})

    stage2_manifest = {
        "format": "ca72-marble-run-stage2-v1",
        "theme": "marble-run",
        "source_concept_commit": "48983d6c4a798d7fbed77917cfabf4f74f298737",
        "projection": "flat-orthographic-0deg",
        "width_px": FACE_W,
        "width_u": WIDTH,
        "px_per_unit": round(PX_PER_UNIT, 6),
        "px_per_m": round(PX_PER_M, 4),
        "y_top_u": top,
        "panel_foot_u": PANEL_FOOT,
        "console_height_u": HEIGHT,
        "backdrops": backdrops_meta,
        "atlases": sprites_meta,
        "total_controls": len(controls),
        "upper_moving_controls": len(manifest_controls),
        "controls": [
            {
                "id": c["id"],
                "surface": c["surface"],
                "kind": c["kind"],
                "element": c["element"],
                "param": c["param"],
                "asset": sprite_for_control(c),
                "pos_u": c["pos"],
                "pos_px": u_to_upper_px(*c["pos"]),
                "hit_u": c["hit"],
                "states": c["states"],
            }
            for c in controls
        ],
    }
    stage2_manifest_path.write_text(json.dumps(stage2_manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path} and {stage2_manifest_path} ({len(backdrops_meta)} backdrops, {len(sprites_meta)} atlases, {len(controls)} controls)", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Stage 2 render output root directory")
    parser.add_argument("--samples-backdrop", type=int, default=48)
    parser.add_argument("--samples-sprite", type=int, default=32)
    parser.add_argument("--backdrops-only", action="store_true")
    parser.add_argument("--sprites-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    export_all(args.output, args.samples_backdrop, args.samples_sprite, args.backdrops_only, args.sprites_only)


if __name__ == "__main__":
    main()
