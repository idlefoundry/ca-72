"""Export Stage 2 native-4K Brass Orrery static backdrop and raw RGBA sprite atlases.

Renders under the exact Stage 1 studio light rig (3 centered neutral/warm area lights,
AgX - Medium High Contrast, exposure -0.22) and exact metric scale (M / 1.6 m/px at 4K)
so every sprite matches face-3d.png pixel-for-pixel with zero lighting mismatch.

Usage:
    blender -b -t 4 --python-exit-code 1 -P design/orrery/export_stage2_4k.py -- <out_dir> [options]

Options:
    --face-only         Only render raw/face-3d.png (skip sprite atlases)
    --atlases-only      Only render sprite atlases (skip face-3d.png)
    --only <name>       Only render the named sprite atlas (repeatable)
    --face-samples <N>  Cycles samples for face-3d.png (default: 64)
    --sprite-samples <N> Cycles samples for sprite frames (default: 48)
    --cpu               Force CPU Cycles instead of Metal/OptiX GPU
"""

from itertools import groupby
import json
from math import ceil, cos, hypot, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hero
from layout import (
    APERTURE,
    BY_ID,
    CASE_OUTLINE,
    CENTER,
    CHAPTER_RAILS,
    COLORS,
    CONTROLS,
    DETENTS,
    FONT_PATHS,
    HEIGHT,
    RADIUS,
    SIDE,
    STATIC_INK,
    STRIP,
    WIDTH,
    lettering_size,
    polar,
    verify_caption_flange_clearance,
    verify_layout,
    verify_osc3_frequency_clearance,
)

SCALE_K = 1.6  # 2400 x 1550 design -> 3840 x 2480 native 4K
FACE_W = int(round(WIDTH * SCALE_K))
FACE_H = int(round(HEIGHT * SCALE_K))
M = hero.M
FACE = hero.FACE
STRIP_FACE = hero.STRIP_FACE

KNOB_ANGLE_MIN = -142.0
KNOB_ANGLE_MAX = 142.0
KNOB_FRAMES = 49
WHEEL_ANGLE_MIN = -55.0
WHEEL_ANGLE_MAX = 55.0
WHEEL_FRAMES = 21

# Canonical Stage 2 sprite atlas catalog.
ATLAS_SPECS = {
    "knob_std": {
        "cell_w": 208,
        "cell_h": 208,
        "cols": 7,
        "rows": 7,
        "frames": KNOB_FRAMES,
        "kind": "knob",
        "hit_w": 88.0,
        "hit_h": 88.0,
        "body_r_px": (88.0 * 0.47 + 2.0) * SCALE_K,
        "z_plane": FACE,
        "angle_min_deg": KNOB_ANGLE_MIN,
        "angle_max_deg": KNOB_ANGLE_MAX,
        "shadow_reach_px": 18.0,
    },
    "knob_freq": {
        "cell_w": 248,
        "cell_h": 248,
        "cols": 7,
        "rows": 7,
        "frames": KNOB_FRAMES,
        "kind": "knob",
        "hit_w": 106.0,
        "hit_h": 106.0,
        "body_r_px": (106.0 * 0.47 + 2.0) * SCALE_K,
        "z_plane": FACE,
        "angle_min_deg": KNOB_ANGLE_MIN,
        "angle_max_deg": KNOB_ANGLE_MAX,
        "shadow_reach_px": 20.0,
    },
    "knob_cutoff": {
        "cell_w": 264,
        "cell_h": 264,
        "cols": 7,
        "rows": 7,
        "frames": KNOB_FRAMES,
        "kind": "knob",
        "hit_w": 110.0,
        "hit_h": 110.0,
        "body_r_px": (110.0 * 0.47 + 2.0) * SCALE_K,
        "z_plane": FACE,
        "angle_min_deg": KNOB_ANGLE_MIN,
        "angle_max_deg": KNOB_ANGLE_MAX,
        # Tight shadow reach so engraved FILTER / CUTOFF on optical glass stay crisp.
        "shadow_reach_px": 13.0,
    },
    "selector": {
        "cell_w": 208,
        "cell_h": 208,
        "cols": 6,
        "rows": 1,
        "frames": 6,
        "kind": "selector",
        "hit_w": 86.0,
        "hit_h": 86.0,
        "body_r_px": (86.0 * 0.46 + 1.0) * SCALE_K,
        "z_plane": FACE,
        "detent_angles_deg": list(DETENTS),
        "shadow_reach_px": 11.0,
    },
    "rocker_horiz": {
        "cell_w": 192,
        "cell_h": 128,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "rocker",
        "hit_w": 84.0,
        "hit_h": 44.0,
        "body_w_px": 84.0 * 0.98 * SCALE_K,
        "body_h_px": 44.0 * 0.94 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 14.0,
    },
    "rocker_wheels": {
        "cell_w": 160,
        "cell_h": 112,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "rocker",
        "hit_w": 67.0,
        "hit_h": 36.0,
        "body_w_px": 67.0 * 0.98 * SCALE_K,
        "body_h_px": 36.0 * 0.94 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 12.0,
    },
    "rocker_power": {
        "cell_w": 128,
        "cell_h": 208,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "rocker",
        "hit_w": 42.0,
        "hit_h": 92.0,
        "body_w_px": 42.0 * 0.98 * SCALE_K,
        "body_h_px": 92.0 * 0.94 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 14.0,
    },
    "rocker_osc3": {
        "cell_w": 128,
        "cell_h": 192,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "rocker",
        "hit_w": 46.0,
        "hit_h": 85.0,
        "body_w_px": 46.0 * 0.98 * SCALE_K,
        "body_h_px": 85.0 * 0.94 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 13.0,
    },
    "rocker_noise": {
        "cell_w": 128,
        "cell_h": 192,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "rocker",
        "hit_w": 40.0,
        "hit_h": 86.0,
        "body_w_px": 40.0 * 0.98 * SCALE_K,
        "body_h_px": 86.0 * 0.94 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["white", "pink"],
        "shadow_reach_px": 13.0,
    },
    "wheel": {
        "cell_w": 200,
        "cell_h": 384,
        "cols": 7,
        "rows": 3,
        "frames": WHEEL_FRAMES,
        "kind": "wheel",
        "hit_w": 90.0,
        "hit_h": 196.0,
        "body_w_px": 90.0 * SCALE_K,
        "body_h_px": 196.0 * 0.98 * SCALE_K,
        "z_plane": FACE,
        "angle_min_deg": WHEEL_ANGLE_MIN,
        "angle_max_deg": WHEEL_ANGLE_MAX,
        "shadow_reach_px": 15.0,
    },
    "badge": {
        "cell_w": 688,
        "cell_h": 160,
        "cols": 1,
        "rows": 3,
        "frames": 3,
        "kind": "badge",
        "hit_w": 384.0,
        "hit_h": 65.0,
        "body_w_px": 394.0 * SCALE_K,
        "body_h_px": 75.0 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["CA-72", "turning", "Model DEEZ"],
        "shadow_reach_px": 14.0,
    },
    "slider_thumb": {
        "cell_w": 96,
        "cell_h": 96,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "slider_thumb",
        "hit_w": 32.0,
        "hit_h": 32.0,
        "body_r_px": 15.5 * SCALE_K,
        "z_plane": STRIP_FACE,
        "frame_names": ["idle", "active"],
        "shadow_reach_px": 12.0,
    },
    "strip_button": {
        "cell_w": 112,
        "cell_h": 112,
        "cols": 4,
        "rows": 1,
        "frames": 4,
        "kind": "strip_button",
        "hit_w": 38.0,
        "hit_h": 42.0,
        "body_w_px": 38.0 * SCALE_K,
        "body_h_px": 42.0 * SCALE_K,
        "z_plane": STRIP_FACE,
        "frame_names": ["minus_released", "minus_pressed", "plus_released", "plus_pressed"],
        "shadow_reach_px": 10.0,
    },
    "strip_switch_poly": {
        "cell_w": 160,
        "cell_h": 112,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "strip_switch",
        "hit_w": 70.0,
        "hit_h": 44.0,
        "body_w_px": 70.0 * SCALE_K,
        "body_h_px": 44.0 * SCALE_K,
        "z_plane": STRIP_FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 10.0,
    },
    "strip_switch_toggle": {
        "cell_w": 160,
        "cell_h": 112,
        "cols": 2,
        "rows": 1,
        "frames": 2,
        "kind": "strip_switch",
        "hit_w": 68.0,
        "hit_h": 44.0,
        "body_w_px": 68.0 * SCALE_K,
        "body_h_px": 44.0 * SCALE_K,
        "z_plane": STRIP_FACE,
        "frame_names": ["off", "on"],
        "shadow_reach_px": 10.0,
    },
    "tooltip_plate": {
        "cell_w": 640,
        "cell_h": 128,
        "cols": 1,
        "rows": 1,
        "frames": 1,
        "kind": "tooltip",
        "hit_w": 368.0,
        "hit_h": 49.0,
        "body_w_px": 368.0 * SCALE_K,
        "body_h_px": 49.0 * SCALE_K,
        "z_plane": FACE,
        "frame_names": ["plate"],
        "shadow_reach_px": 16.0,
    },
}


def atlas_for_control(c):
    """Map every canonical control in controls.toml to its Stage 2 render role."""
    cid, kind, surface = c["id"], c["kind"], c["surface"]
    w, h = c["hit"]
    if kind == "knob":
        if cid == "cutoff":
            return "knob_cutoff"
        if w > 95:
            return "knob_freq"
        return "knob_std"
    if kind == "selector":
        return "selector"
    if kind == "switch":
        if surface == "strip":
            return "strip_switch_poly" if cid == "poly" else "strip_switch_toggle"
        if surface == "wheels":
            return "rocker_wheels"
        if cid == "power":
            return "rocker_power"
        if cid == "osc3_control":
            return "rocker_osc3"
        if cid == "noise_type":
            return "rocker_noise"
        return "rocker_horiz"
    if kind == "wheel":
        return "wheel"
    if kind == "badge":
        return "badge"
    if kind == "slider":
        return "slider_thumb"
    if kind == "button":
        return "strip_button"
    if kind == "tooltip":
        return "tooltip_plate"
    if kind in ("lamp", "display", "socket", "grip"):
        return None
    raise ValueError(f"Unhandled control kind: {cid} ({kind})")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def init_materials():
    """Populate hero module globals with the exact approved 8be9c98d materials."""
    hero.STEEL = hero.steel()
    hero.TURNED_BRASS = hero.material("Satin instrument brass", "ab8856", 0.89, 0.39)
    hero.BONE = hero.material("Matte bone pointer", "d9c9a6", 0.0, 0.74)
    hero.BONE.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.14
    hero.WHEEL_VELVET = hero.material("Wheel welt / dark petrol velvet", "101b1c", 0.0, 0.93)
    hero.WHEEL_VELVET.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.12
    # Exact 8be9c98d finer satin brass paddle finish (unlocked by Nolan).
    hero.PADDLE = hero.brushed_finish(
        "Drawn brass / rocker faces",
        "94774b",
        "896e44",
        "a28656",
        (870, 4600, 620),
        metal=0.93,
        rough=0.46,
        relief=0.000061,
        brush_axis=(1, 0, 0),
    )
    hero.PADDLE_VERTICAL = hero.brushed_finish(
        "Drawn brass / upright rocker faces",
        "94774b",
        "896e44",
        "a28656",
        (4600, 870, 620),
        metal=0.93,
        rough=0.46,
        relief=0.000061,
        brush_axis=(0, 1, 0),
    )
    hero.PADDLE_EDGE = hero.material("Rubbed brass edge", "b18e5d", 0.91, 0.35)
    hero.BADGE = hero.brushed_finish(
        "Blackened brass / engraved badge",
        "24221c",
        "201c18",
        "393125",
        (410, 2700, 600),
        metal=0.77,
        rough=0.56,
        relief=0.00014,
    )
    hero.BRASS = hero.material(
        "Satin turned brass / patinated",
        "b39360",
        0.91,
        0.33,
        wear="8c7248",
        grain=(132, 530, 335),
        anisotropy=0.32,
    )
    hero.EDGE = hero.material(
        "Hand-polished brass chamfers",
        "d0b07b",
        0.88,
        0.24,
        wear="997749",
        grain=(98, 420, 170),
    )
    hero.DARK_BRASS = hero.material(
        "Oxidised brass in recesses",
        "786243",
        0.77,
        0.47,
        wear="3e3124",
        grain=(94, 450, 200),
    )
    hero.CAP = hero.material(
        "Blued and finely brushed steel knobs",
        "253a47",
        0.91,
        0.39,
        wear="1b2b33",
        grain=(160, 640, 230),
        anisotropy=0.35,
    )
    hero.VELVET = hero.material(
        "Petrol velvet seal",
        "162629",
        0.0,
        0.85,
        wear="121a1c",
        grain=(342, 401, 500),
        sheen=0.62,
    )
    hero.IVORY = hero.material("Ivory index enamel", "efe1c5", 0.12, 0.38, emission=0.22)
    hero.PINK_ENAMEL = hero.material("Muted rose enamel / pink noise cue", "d8968a", 0.12, 0.40, emission=0.18)
    hero.AMBER_ENAMEL = hero.material("Warm amber indicator inlay", "e7a24a", 0.25, 0.34, emission=0.32)
    hero.GLASS_DARK = hero.brushed_finish(
        "Smoked instrument glass",
        "242922",
        "121b1c",
        "344241",
        (580, 2300, 710),
        metal=0.0,
        rough=0.23,
        relief=0.000055,
        transmission=0.62,
    )
    hero.GLASS_DARK.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.22
    hero.thin_glazing(hero.GLASS_DARK, "d4dfdc")
    hero.WINDOW_BACK = hero.brushed_finish(
        "Smoked window / internal blackened reflector",
        "282e2a",
        "141c1b",
        "344943",
        (520, 2550, 660),
        metal=0.55,
        rough=0.46,
        relief=0.00013,
    )
    hero.BLUE_GLASS = hero.brushed_finish(
        "Blue smoke optical glass",
        "688f94",
        "3c626a",
        "77989a",
        (2100, 1350, 730),
        metal=0.0,
        rough=0.16,
        relief=0.000041,
        transmission=0.96,
    )
    hero.OPTICAL_BED = hero.brushed_finish(
        "Blue-black optical bed / fine tool marks",
        "263e40",
        "15292c",
        "3c6268",
        (620, 1850, 730),
        metal=0.38,
        rough=0.48,
        relief=0.000105,
    )
    hero.RETICLE = hero.material("Bright engraved brass graticule", "c3a36d", 0.58, 0.48, emission=0.55)
    hero.GLASS_BEVEL = hero.material("Polished smoked glass bevel", "73999d", 0.0, 0.10, transmission=0.92)
    glass = hero.BLUE_GLASS.node_tree.nodes["Principled BSDF"]
    glass.inputs["Specular IOR Level"].default_value = 0.075
    glass.inputs["IOR"].default_value = 1.35
    hero.thin_glazing(hero.BLUE_GLASS, "dce9e6")
    hero.LENS = hero.material("Amber jewel glass", "eaac60", 0.0, 0.22, transmission=0.84)
    # Unlit dark amber reflector for static backdrop (lit state rendered in linear light in Rust!).
    hero.AMBER_UNLIT = hero.material("Unlit dark amber reflector", "48230d", 0.65, 0.36, emission=0.0)
    hero.AMBER = hero.AMBER_UNLIT
    hero.LIT = hero.AMBER_UNLIT
    # Smooth un-bumped blued steel for Shadow Catcher planes so shadow alpha has zero scratch streaks
    # while still giving metallic brass parts accurate blued-steel indirect bounce.
    hero.SHADOW_STEEL = hero.material("Smooth blued steel shadow catcher", "263946", 0.45, 0.55)


def setup_studio_lights():
    """Exact Stage 1 single studio light rig + world background."""
    hero.light("Broad neutral key", (0, 0.01, 0.68), (0, 0, 0.02), 10.5, 1.14, 0.90, (1, 0.975, 0.94))
    hero.light("Low satin-brass rake", (0, -0.52, 0.31), (0, 0, 0.025), 3.2, 0.91, 0.26, (1, 0.95, 0.86))
    hero.light("Neutral shoulder fill", (0, 0.49, 0.53), (0, 0, 0.02), 3.4, 0.91, 0.37, (1, 0.985, 0.95))
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    world = scene.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value = (0.34, 0.34, 0.34, 1)
    world.inputs["Strength"].default_value = 0.083


def configure_cycles(samples, *, transparent=False, force_cpu=False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = 0.015 if samples >= 60 else 0.020
    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.22

    if force_cpu:
        scene.cycles.device = "CPU"
        return

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("METAL", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            devices = [d for d in prefs.devices if d.type == backend]
            if devices:
                for d in prefs.devices:
                    d.use = d in devices
                scene.cycles.device = "GPU"
                print(f"Using Cycles GPU backend: {backend} ({[d.name for d in devices]})", flush=True)
                return
        except Exception:
            continue
    scene.cycles.device = "CPU"
    print("Falling back to Cycles CPU (-t 4)", flush=True)


def make_static_ink():
    """Bake ONLY static faceplate engravings and legends (0 dynamic text)."""
    fonts = {role: bpy.data.fonts.load(str(path)) for role, path in FONT_PATHS.items()}
    inks = {
        tone: hero.material(
            "Inlaid " + tone,
            color,
            0.30,
            0.51,
            emission=0.23 if tone != "muted" else 0.06,
        )
        for tone, color in COLORS.items()
    }
    fx, fy = BY_ID["osc3_frequency"]["pos"]
    fw = BY_ID["osc3_frequency"]["hit"][0]
    freq_ticks = []
    for n in range(11):
        a = -142 + n * 28.4
        r = fw / 2 + 2
        freq_ticks.append(polar(fx, fy, r, a))
        freq_ticks.append(polar(fx, fy, r + (5 if n % 5 == 0 else 2), a))

    for mark in STATIC_INK:
        if mark[0] == "text":
            value, x, y, size, tone, font = mark[1:]
            z = hero.substrate(x, y) + 0.00045
            if y > STRIP[1]:
                z = STRIP_FACE + 0.002
            elif value in ("FILTER", "CUTOFF"):
                z = FACE + 0.0066
            legend = hero.letters(
                "Inlay / " + value,
                value,
                x,
                y,
                z,
                lettering_size(size, font),
                inks[tone],
                fonts[font],
            )
            inner = CHAPTER_RAILS[0][0]
            if value in ("OSC 3", "CONTROL") or hypot(x - CENTER[0], y - CENTER[1]) < inner:
                center = Vector(hero.point(*CENTER, 0))
                for corner in legend.bound_box:
                    offset = legend.location + Vector(corner) - center
                    assert hypot(offset.x, offset.y) / M < inner - 4, value
            if value in ("OSC 3", "CONTROL"):
                bpy.context.view_layer.update()
                world_xs = [(legend.location.x + corner[0]) / M + WIDTH / 2 for corner in legend.bound_box]
                world_ys = [HEIGHT / 2 - (legend.location.y + corner[1]) / M for corner in legend.bound_box]
                x0, x1 = min(world_xs), max(world_xs)
                y0, y1 = min(world_ys), max(world_ys)
                min_gap = min(
                    hypot(max(0.0, x0 - tx, tx - x1), max(0.0, y0 - ty, ty - y1))
                    for tx, ty in freq_ticks
                )
                print(
                    f"Blender exact OSC 3 CONTROL '{value}' clearance to FREQUENCY ticks: "
                    f"{min_gap:.2f} design units ({min_gap * SCALE_K:.1f} px at 4K)",
                    flush=True,
                )
                assert min_gap >= 14.0, f"'{value}' clearance {min_gap:.2f} < 14.0"
        else:
            pts, tone, width = mark[1:]
            heights = {hero.substrate(*p) for p in pts}
            if len(heights) == 1:
                hero.wire("Inlay / " + tone, pts, width, inks[tone], heights.pop() + 0.00015)
            else:
                subdivided = [pts[0]]
                for (x, y), (u, v) in zip(pts, pts[1:]):
                    count = max(1, ceil(hypot(u - x, v - y) / 2))
                    subdivided.extend(
                        (x + (u - x) * i / count, y + (v - y) * i / count) for i in range(1, count + 1)
                    )
                for z, samples in groupby(subdivided, key=lambda p: hero.substrate(*p)):
                    section = list(samples)
                    if len(section) > 1:
                        hero.wire("Inlay / " + tone, section, width, inks[tone], z + 0.00015)


def make_static_fixtures():
    """Place ONLY non-moving fixtures into the static 4K backdrop (0 moving controls!)."""
    for c in CONTROLS:
        cid, kind = c["id"], c["kind"]
        x, y = c["pos"]
        w, h = c["hit"]
        if kind == "socket":
            hero.socket(c)
        elif kind == "lamp":
            # Unlit bezel + dark reflector + clear amber jewel lens (lit glow rendered in Rust).
            hero.lamp(c)
        elif kind == "grip":
            hero.block(c["element"], x, y, w, h, STRIP_FACE, 0.0012, hero.STEEL, 5)
            for delta in (10, 20, 30):
                hero.wire(
                    "Resize grip / ridge",
                    [(x + 16 - delta, y + 16), (x + 16, y + 16 - delta)],
                    2.2,
                    hero.BRASS,
                    STRIP_FACE + 0.0015,
                )
        elif c["surface"] == "strip" and kind == "slider":
            # Static brass channel & velvet track ONLY (0 thumb baked!).
            hero.block(c["element"] + " / channel", x, y, w - 26, 17, STRIP_FACE, 0.0015, hero.BRASS, 7)
            hero.block(c["element"] + " / track", x, y, w - 30, 10, STRIP_FACE + 0.001, 0.0012, hero.VELVET, 4)
        elif c["surface"] == "strip" and kind == "display":
            # Empty smoked-glass display window + blackened internal reflector (0 text baked!).
            hero.block(c["element"] + " / rebated brass rim", x, y, w, h, STRIP_FACE - 0.001, 0.0014, hero.DARK_BRASS, 7)
            hero.block(c["element"] + " / dark backing", x, y, w - 7, h - 7, STRIP_FACE, 0.00044, hero.WINDOW_BACK, 5)
            hero.block(c["element"], x, y, w - 5, h - 5, STRIP_FACE + 0.0004, 0.0013, hero.GLASS_DARK, 6, 0.00032)


def render_static_backdrop(out_dir, samples, force_cpu):
    clear_scene()
    init_materials()
    hero.make_body()
    hero.make_aperture()
    make_static_fixtures()
    make_static_ink()

    # Assert 0 moving control elements exist in the static backdrop scene!
    moving_kinds = {"knob", "selector", "switch", "wheel", "badge", "button", "tooltip"}
    leaked = [
        c["element"]
        for c in CONTROLS
        if c["kind"] in moving_kinds and bpy.data.objects.get(c["element"]) is not None
    ]
    if leaked:
        raise RuntimeError(f"Moving controls leaked into static backdrop: {leaked}")
    print("Verified static backdrop has 0 moving controls baked.", flush=True)

    backdrop = hero.material("Studio cloth", "1a2026", 0.03, 0.86, wear="10161c", grain=(665, 615, 100))
    hero.block("Studio ground", WIDTH / 2, HEIGHT / 2, 10000, 10000, -0.012, 0.009, backdrop, 75, 0.001)
    setup_studio_lights()
    configure_cycles(samples, transparent=False, force_cpu=force_cpu)

    scene = bpy.context.scene
    cam = hero.camera("Front · 0° orthographic", (0, 0, 1.6), (0, 0, 0), WIDTH * M)
    cam.data.sensor_fit = "HORIZONTAL"
    scene.camera = cam
    scene.render.resolution_x = FACE_W
    scene.render.resolution_y = FACE_H

    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    face_path = raw_dir / "face-3d.png"
    scene.render.filepath = str(face_path)
    print(f"Rendering static backdrop {face_path} ({FACE_W}x{FACE_H}, {samples} spp)...", flush=True)
    bpy.ops.render.render(write_still=True)


def add_shadow_catcher(z_plane):
    """Flat smooth blued-steel shadow catcher at z_plane (zero bump noise in alpha)."""
    s = 0.45
    verts = [(-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0)]
    obj = hero.mesh("ShadowCatcher", verts, [(0, 1, 2, 3)], [hero.SHADOW_STEEL], (0.0, 0.0, z_plane))
    obj.is_shadow_catcher = True
    return obj


def setup_sprite_camera(cell_w, cell_h):
    scene = bpy.context.scene
    cam = hero.camera("SpriteCam", (0, 0, 1.6), (0, 0, 0), (cell_w / SCALE_K) * M)
    cam.data.sensor_fit = "HORIZONTAL"
    scene.camera = cam
    scene.render.resolution_x = cell_w
    scene.render.resolution_y = cell_h
    return cam


def _build_knob_at_origin(spec, angle_deg):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    width = spec["hit_w"]
    r = width * 0.47
    large = width >= 109.0
    height = 0.032 if large else (0.026 if width > 90 else 0.022)
    hero.under("knob / velvet seat", cx, cy, r + 2, FACE - 0.002, hero.VELVET)
    profile = [
        (0, 0.001, 0),
        (r * 0.91, 0.001, 1),
        (r, 0.0025, 1),
        (r, 0.0045, 1),
        (r * 0.94, 0.006, 0),
        (r * 0.75, 0.0064, 1),
        (r * 0.73, 0.009, 1),
        (r * 0.72, height - 0.003, 1),
        (r * 0.67, height - 0.001, 2),
        (r * 0.60, height, 2),
        (r * 0.57, height - 0.00045, 0),
        (0, height - 0.00045, 0),
    ]
    body = hero.lathe(
        "knob / body",
        cx,
        cy,
        FACE,
        profile,
        [hero.CAP, hero.BRASS, hero.EDGE],
        n=192,
        flutes=48,
        band=2.8,
        turned=(6, 7),
    )
    body.rotation_euler.z = -radians(angle_deg)
    for factor in (0.42, 0.56):
        rr = r * factor
        hero.lathe(
            "knob / turning ring",
            cx,
            cy,
            FACE + height - 0.00045,
            [(rr, 0, 0), (rr + 0.6, 0, 0), (rr + 0.6, 0.00013, 0), (rr, 0.00013, 0)],
            [hero.DARK_BRASS],
        )
    ix, iy = polar(cx, cy, r * 0.43, angle_deg)
    index = hero.block("knob / index", ix, iy, 3.9, r * 0.36, FACE + height - 0.00035, 0.0006, hero.IVORY, 1.6, 0.00018)
    index.rotation_euler.z = -radians(angle_deg)
    return body, index, r, height


def _build_selector_at_origin(spec, angle_deg):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    r = spec["hit_w"] * 0.46
    hero.under("selector / counterbore", cx, cy, r + 1, FACE - 0.002, hero.VELVET)
    hero.lathe(
        "selector / skirt",
        cx,
        cy,
        FACE,
        [
            (0, 0.001, 0),
            (r * 0.92, 0.001, 1),
            (r, 0.002, 1),
            (r, 0.0046, 1),
            (r * 0.96, 0.006, 2),
            (r * 0.77, 0.007, 1),
            (r * 0.56, 0.008, 1),
            (r * 0.49, 0.014, 2),
            (r * 0.44, 0.017, 2),
            (0, 0.017, 2),
        ],
        [hero.DARK_BRASS, hero.TURNED_BRASS, hero.EDGE],
        n=192,
        flutes=48,
        band=1.8,
        turned=(2, 3),
    )
    for fraction in (0.72, 0.80, 0.87):
        rr = r * fraction
        z = FACE + 0.007 + (0.77 - fraction) * (0.001 / 0.19)
        hero.lathe(
            "selector / tool groove",
            cx,
            cy,
            z,
            [(rr, 0, 0), (rr + 0.42, 0, 0), (rr + 0.42, 0.00011, 0), (rr, 0.00011, 0)],
            [hero.DARK_BRASS],
        )
    outline = [(-10, -12), (10, -12), (9, 15), (0, 37), (-9, 15)]
    lever = hero.extrude(
        "selector / pointer",
        [(u * M, v * M) for u, v in outline],
        hero.point(cx, cy, FACE + 0.014),
        0.0047,
        hero.BONE,
        0.00065,
    )
    lever.rotation_euler.z = -radians(angle_deg)
    ix, iy = polar(cx, cy, 24, angle_deg)
    marker = hero.block("selector / index", ix, iy, 2.6, 12, FACE + 0.0187, 0.00038, hero.DARK_BRASS, 1.2, 0.00013)
    marker.rotation_euler.z = -radians(angle_deg)
    return lever, marker


def _build_rocker_at_origin(atlas_name, spec, state_idx):
    """Build rocker paddle with approved 8be9c98d satin brass finish + unmistakable ON/OFF legibility."""
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    vertical = h > w
    is_noise = atlas_name == "rocker_noise"
    # For noise_type: frame 0 = white (UP), frame 1 = pink (DOWN).
    # For all other rockers: frame 0 = off (LEFT / DOWN), frame 1 = on (RIGHT / UP).
    engaged = (state_idx == 0) if is_noise else (state_idx == 1)

    hero.block("rocker / brass frame", cx, cy, w * 0.98, h * 0.94, FACE - 0.0003, 0.0036, hero.TURNED_BRASS, 7)
    hero.block("rocker / deep black recess", cx, cy, w * 0.88, h * 0.82, FACE + 0.0033, 0.0006, hero.VELVET, 4)

    # Clear physical throw + pure single-axis tilt so the open velvet reveal slot is unmistakable.
    throw = (1.0 if engaged else -1.0) * max(w, h) * 0.074
    if vertical:
        # Screen Y grows downward: engaged (ON / WHITE) throws UP (smaller Y, Blender +Y)
        # and positive X rotation lifts the +Y (top) shoulder toward the camera.
        px, py = cx, cy - throw
        tilt = radians(22.0 if engaged else -22.0)
    else:
        # Engaged (ON) throws RIGHT (+X).
        px, py = cx + throw, cy
        tilt = radians(22.0 if engaged else -22.0)

    pw, ph = w * 0.67, h * 0.65
    paddle_h = 0.0038
    paddle = hero.block(
        "rocker / paddle",
        px,
        py,
        pw,
        ph,
        FACE + 0.0070,
        paddle_h,
        hero.PADDLE_VERTICAL if vertical else hero.PADDLE,
        3.5,
        0.00085,
    )
    paddle.data.materials.append(hero.PADDLE_EDGE)
    paddle.modifiers["Machined edges"].material = 1
    if vertical:
        paddle.rotation_euler = (tilt, 0.0, 0.0)
    else:
        paddle.rotation_euler = (0.0, -tilt, 0.0)

    # Parent grip flutes and witness bar to the paddle in paddle-local coordinates so they
    # stay flush on the tilted top face at every angle.
    for k in (-2, -1, 0, 1, 2):
        local_x = 0.0 if vertical else (k * 3.1 * M)
        local_y = (k * 3.1 * M) if vertical else 0.0
        fluting = hero.extrude(
            f"rocker / grip {k}",
            hero.round_outline(w * 0.46 if vertical else 1.35, 1.35 if vertical else h * 0.38, 0.60),
            (local_x, local_y, paddle_h - 0.00012),
            0.00042,
            hero.DARK_BRASS,
            0.00012,
        )
        fluting.parent = paddle

    # Unmistakable inlaid ivory enamel witness bar on the raised ON shoulder (or rose cue on PINK).
    if engaged or is_noise:
        cue_mat = hero.IVORY if engaged else hero.PINK_ENAMEL
        bar_offset = (ph * 0.34) if vertical else (pw * 0.34)
        if vertical:
            # Blender +Y is screen UP (engaged); -Y is screen DOWN (pink).
            local_x, local_y = 0.0, (bar_offset if engaged else -bar_offset) * M
            bw, bh = pw * 0.62, 3.8
        else:
            local_x, local_y = (bar_offset * M), 0.0
            bw, bh = 3.8, ph * 0.62
        witness = hero.extrude(
            "rocker / witness bar",
            hero.round_outline(bw, bh, 1.2),
            (local_x, local_y, paddle_h - 0.00010),
            0.00050,
            cue_mat,
            0.00012,
        )
        witness.parent = paddle


def _build_wheel_at_origin(spec, angle_deg):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    hero.block("wheel / frame", cx, cy, w, h * 0.98, FACE - 0.001, 0.003, hero.BRASS, 9)
    hero.block("wheel / well", cx, cy, w * 0.87, h * 0.92, FACE + 0.002, 0.001, hero.WHEEL_VELVET, 8)
    drum = hero.lathe(
        "wheel / drum",
        cx,
        cy,
        FACE - 0.002,
        [
            (0, -w * 0.29 * M, 0),
            (h * 0.42, -w * 0.29 * M, 1),
            (h * 0.45, -w * 0.26 * M, 0),
            (h * 0.45, w * 0.26 * M, 1),
            (h * 0.42, w * 0.29 * M, 0),
            (0, w * 0.29 * M, 0),
        ],
        [hero.CAP, hero.BRASS],
        n=144,
        flutes=36,
        band=2.5,
        turned=(2, 3),
    )
    # First tip lathe cylinder axle from Z onto world X (Ry = pi/2), then roll around world X.
    drum.rotation_mode = "YXZ"
    drum.rotation_euler = (radians(-angle_deg), pi / 2, 0.0)
    # Rotating tread ribs & ivory witness mark follow wheel position cleanly inside the well.
    for a in range(-130, 131, 13):
        total_a = a - angle_deg
        if abs(total_a) > 70:
            continue
        rad = radians(total_a)
        rib = hero.block(
            f"wheel / tread {a}",
            cx,
            cy + sin(rad) * h * 0.45,
            w * 0.57,
            3.0,
            FACE - 0.002 + cos(rad) * h * 0.45 * M,
            0.0010,
            hero.DARK_BRASS,
            1.0,
            0.0002,
        )
        rib.rotation_euler.x = rad
    mark_rad = radians(-angle_deg)
    mark = hero.block(
        "wheel / position mark",
        cx,
        cy + sin(mark_rad) * h * 0.45,
        w * 0.28,
        3.6,
        FACE - 0.002 + cos(mark_rad) * h * 0.45 * M + 0.0008,
        0.00065,
        hero.IVORY,
        1.2,
    )
    mark.rotation_euler.x = mark_rad


def _build_badge_at_origin(spec, state_idx):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    title_font = bpy.data.fonts.load(str(FONT_PATHS["title"]))
    hero.block("badge / rim", cx, cy, w + 10, h + 10, FACE - 0.0009, 0.0014, hero.BRASS, 9)
    hero.block("badge / well", cx, cy, w + 2, h + 2, FACE + 0.0004, 0.0006, hero.VELVET, 7)

    if state_idx == 1:
        # Mid-flip turning state: plaque rotated 58° around its horizontal axis inside the velvet recess!
        plaque = hero.block("badge / plaque", cx, cy, w - 2, h - 2, FACE + 0.0020, 0.0030, hero.BADGE, 7, 0.00072)
        plaque.data.materials.append(hero.PADDLE_EDGE)
        plaque.modifiers["Machined edges"].material = 1
        plaque.rotation_euler.x = radians(58.0)
        return

    plaque = hero.block("badge / plaque", cx, cy, w, h, FACE + 0.0006, 0.0026, hero.BADGE, 7, 0.00072)
    plaque.data.materials.append(hero.PADDLE_EDGE)
    plaque.modifiers["Machined edges"].material = 1
    hero.screw("Badge screw left", cx - w / 2 + 17, cy, FACE + 0.0032, 5, 0.4)
    hero.screw("Badge screw right", cx + w / 2 - 17, cy, FACE + 0.0032, 5, 1.8)
    label = "CA-72" if state_idx == 0 else "Model DEEZ"
    hero.letters("Badge / text", label, cx, cy, FACE + 0.0037, lettering_size(42, "title"), hero.IVORY, title_font)


def _build_slider_thumb_at_origin(state_idx):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    outer_mat = hero.EDGE if state_idx == 1 else hero.BRASS
    hero.under("slider / base", cx, cy, 15.0, STRIP_FACE + 0.0008, outer_mat)
    hero.under("slider / stem", cx, cy, 7.5, STRIP_FACE + 0.0022, hero.CAP)
    hero.under("slider / center pip", cx, cy, 2.4, STRIP_FACE + 0.0028, hero.IVORY)


def _build_strip_button_at_origin(spec, state_idx):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    stock_font = bpy.data.fonts.load(str(FONT_PATHS["stock"]))
    glyph = "−" if state_idx < 2 else "+"
    pressed = (state_idx % 2) == 1
    cap_h = 0.0014 if pressed else 0.0032
    cap_z = STRIP_FACE + (0.0002 if pressed else 0.0005)
    hero.block("btn / rebated rim", cx, cy, w, h, STRIP_FACE - 0.001, 0.0016, hero.DARK_BRASS, 7)
    hero.block("btn / cap", cx, cy, w - 5, h - 5, cap_z, cap_h, hero.CAP, 6, 0.00035)
    hero.letters(
        "btn / glyph",
        glyph,
        cx,
        cy,
        cap_z + cap_h + 0.00025,
        lettering_size(25, "stock"),
        hero.AMBER_ENAMEL if pressed else hero.IVORY,
        stock_font,
    )


def _build_strip_switch_at_origin(atlas_name, spec, state_idx):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    stock_font = bpy.data.fonts.load(str(FONT_PATHS["stock"]))
    is_poly = atlas_name == "strip_switch_poly"
    engaged = state_idx == 1
    label = ("POLY" if engaged else "MONO") if is_poly else ("ON" if engaged else "OFF")
    cap_h = 0.0022 if engaged else 0.0032
    cap_z = STRIP_FACE + (0.0003 if engaged else 0.0005)
    hero.block("sw / rebated rim", cx, cy, w, h, STRIP_FACE - 0.001, 0.0016, hero.BRASS if engaged else hero.DARK_BRASS, 7)
    hero.block("sw / cap", cx, cy, w - 5, h - 5, cap_z, cap_h, hero.CAP, 6, 0.00035)
    if engaged:
        # Warm inlaid brass/amber engaged bar along top edge of switch cap.
        hero.block("sw / engaged bar", cx, cy - h * 0.30, w * 0.56, 3.0, cap_z + cap_h, 0.00035, hero.AMBER_ENAMEL, 1.0)
    text_mat = hero.IVORY if (engaged or is_poly) else hero.material("Dim stock ink", COLORS["dim"], 0.25, 0.45, emission=0.18)
    hero.letters(
        "sw / text",
        label,
        cx,
        cy + (2.5 if engaged else 0.0),
        cap_z + cap_h + 0.00025,
        lettering_size(19 if is_poly else 20, "stock"),
        text_mat,
        stock_font,
    )


def _build_tooltip_plate_at_origin(spec):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    w, h = spec["hit_w"], spec["hit_h"]
    # Keep dark reflector strictly above brass rim top so transparent smoked glass never picks up brass bleed.
    hero.block("tip / brass rim", cx, cy, w + 6, h + 6, FACE, 0.0012, hero.BRASS, 8, 0.00035)
    hero.block("tip / backing", cx, cy, w - 3, h - 3, FACE + 0.0012, 0.0006, hero.WINDOW_BACK, 6)
    hero.block("tip / glass", cx, cy, w - 3, h - 3, FACE + 0.0018, 0.0011, hero.GLASS_DARK, 6, 0.00030)


def render_atlas(out_dir, atlas_name, spec, samples, force_cpu):
    frame_dir = out_dir / "raw_frames" / atlas_name
    frame_dir.mkdir(parents=True, exist_ok=True)
    kind = spec["kind"]
    n_frames = spec["frames"]
    print(f"Rendering atlas '{atlas_name}' ({n_frames} frames @ {spec['cell_w']}x{spec['cell_h']}, {samples} spp)...", flush=True)

    # Optimize knob & selector atlases by building the static studio scene ONCE and rotating the moving part!
    if kind == "knob":
        clear_scene()
        init_materials()
        setup_studio_lights()
        add_shadow_catcher(spec["z_plane"])
        configure_cycles(samples, transparent=True, force_cpu=force_cpu)
        setup_sprite_camera(spec["cell_w"], spec["cell_h"])
        body, index, r, height = _build_knob_at_origin(spec, KNOB_ANGLE_MIN)
        cx, cy = WIDTH / 2.0, HEIGHT / 2.0
        scene = bpy.context.scene
        for i in range(n_frames):
            t = i / (n_frames - 1) if n_frames > 1 else 0.0
            angle = spec["angle_min_deg"] + t * (spec["angle_max_deg"] - spec["angle_min_deg"])
            body.rotation_euler.z = -radians(angle)
            ix, iy = polar(cx, cy, r * 0.43, angle)
            index.location = hero.point(ix, iy, FACE + height - 0.00035)
            index.rotation_euler.z = -radians(angle)
            scene.render.filepath = str(frame_dir / f"f{i:03d}.png")
            bpy.ops.render.render(write_still=True)
        return

    if kind == "selector":
        clear_scene()
        init_materials()
        setup_studio_lights()
        add_shadow_catcher(spec["z_plane"])
        configure_cycles(samples, transparent=True, force_cpu=force_cpu)
        setup_sprite_camera(spec["cell_w"], spec["cell_h"])
        lever, marker = _build_selector_at_origin(spec, DETENTS[0])
        cx, cy = WIDTH / 2.0, HEIGHT / 2.0
        scene = bpy.context.scene
        for i, angle in enumerate(spec["detent_angles_deg"]):
            lever.rotation_euler.z = -radians(angle)
            ix, iy = polar(cx, cy, 24, angle)
            marker.location = hero.point(ix, iy, FACE + 0.0187)
            marker.rotation_euler.z = -radians(angle)
            scene.render.filepath = str(frame_dir / f"f{i:03d}.png")
            bpy.ops.render.render(write_still=True)
        return

    # For state-based / small atlases, rebuild cleanly per frame for zero residual geometry.
    for i in range(n_frames):
        clear_scene()
        init_materials()
        setup_studio_lights()
        add_shadow_catcher(spec["z_plane"])
        configure_cycles(samples, transparent=True, force_cpu=force_cpu)
        setup_sprite_camera(spec["cell_w"], spec["cell_h"])
        if kind == "rocker":
            _build_rocker_at_origin(atlas_name, spec, i)
        elif kind == "wheel":
            t = i / (n_frames - 1) if n_frames > 1 else 0.5
            angle = spec["angle_min_deg"] + t * (spec["angle_max_deg"] - spec["angle_min_deg"])
            _build_wheel_at_origin(spec, angle)
        elif kind == "badge":
            _build_badge_at_origin(spec, i)
        elif kind == "slider_thumb":
            _build_slider_thumb_at_origin(i)
        elif kind == "strip_button":
            _build_strip_button_at_origin(spec, i)
        elif kind == "strip_switch":
            _build_strip_switch_at_origin(atlas_name, spec, i)
        elif kind == "tooltip":
            _build_tooltip_plate_at_origin(spec)
        else:
            raise ValueError(f"Unknown atlas kind: {kind}")
        bpy.context.scene.render.filepath = str(frame_dir / f"f{i:03d}.png")
        bpy.ops.render.render(write_still=True)


def write_manifest(out_dir):
    """Export Stage 2 manifest.json with full scene-completeness verification."""
    controls_out = []
    seen_ids = set()
    for c in CONTROLS:
        cid = c["id"]
        assert cid not in seen_ids, f"Duplicate control id {cid}"
        seen_ids.add(cid)
        atlas = atlas_for_control(c)
        if atlas is not None:
            assert atlas in ATLAS_SPECS, f"Missing atlas spec {atlas} for {cid}"
        x, y = c["pos"]
        w, h = c["hit"]
        entry = {
            "id": cid,
            "label": c["label"],
            "surface": c["surface"],
            "kind": c["kind"],
            "param": c.get("param"),
            "operates": c.get("operates"),
            "element": c["element"],
            "atlas": atlas,
            "states": c["states"],
            "pos_design": [x, y],
            "hit_design": [w, h],
            "pos_px": [round(x * SCALE_K, 2), round(y * SCALE_K, 2)],
            "hit_px": [round(w * SCALE_K, 2), round(h * SCALE_K, 2)],
        }
        if c["kind"] == "selector":
            entry["detents"] = [
                {
                    "index": k,
                    "angle_deg": a,
                    "pos_design": [round(polar(x, y, 68, a)[0], 2), round(polar(x, y, 68, a)[1], 2)],
                    "pos_px": [round(polar(x, y, 68, a)[0] * SCALE_K, 2), round(polar(x, y, 68, a)[1] * SCALE_K, 2)],
                    "hit_design": [25.2, 19.6],
                    "hit_px": [round(25.2 * SCALE_K, 2), round(19.6 * SCALE_K, 2)],
                }
                for k, a in enumerate(DETENTS)
            ]
        controls_out.append(entry)

    atlases_out = {}
    for name, spec in ATLAS_SPECS.items():
        meta = {
            "file": f"{name}.png",
            "kind": spec["kind"],
            "cell_w": spec["cell_w"],
            "cell_h": spec["cell_h"],
            "anchor": [spec["cell_w"] / 2.0, spec["cell_h"] / 2.0],
            "cols": spec["cols"],
            "rows": spec["rows"],
            "frames": spec["frames"],
            "shadow_reach_px": spec["shadow_reach_px"],
        }
        for opt in ("body_r_px", "body_w_px", "body_h_px", "angle_min_deg", "angle_max_deg", "detent_angles_deg", "frame_names"):
            if opt in spec:
                meta[opt] = spec[opt]
        atlases_out[name] = meta

    manifest = {
        "theme": "CA-72 Brass Orrery",
        "stage": 2,
        "design_size": {"w": WIDTH, "h": HEIGHT},
        "face": {"file": "face-3d.png", "w": FACE_W, "h": FACE_H},
        "scale_k": SCALE_K,
        "scale_m_per_unit": M,
        "atlases": atlases_out,
        "controls": controls_out,
    }
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = raw_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path} ({len(atlases_out)} atlases, {len(controls_out)} controls verified).", flush=True)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Usage: blender -b -t 4 -P design/orrery/export_stage2_4k.py -- <out_dir> [options]")
    out_dir = Path(argv[0]).resolve()
    face_only = "--face-only" in argv
    atlases_only = "--atlases-only" in argv
    force_cpu = "--cpu" in argv
    face_samples = 64
    sprite_samples = 48
    only = []
    i = 1
    while i < len(argv):
        if argv[i] == "--face-samples":
            face_samples = int(argv[i + 1])
            i += 2
        elif argv[i] == "--sprite-samples":
            sprite_samples = int(argv[i + 1])
            i += 2
        elif argv[i] == "--only":
            only.append(argv[i + 1])
            i += 2
        else:
            i += 1
    return out_dir, face_only, atlases_only, force_cpu, face_samples, sprite_samples, only


if __name__ == "__main__":
    verify_layout()
    verify_caption_flange_clearance()
    verify_osc3_frequency_clearance()

    out_dir, face_only, atlases_only, force_cpu, face_samples, sprite_samples, only = parse_args()
    out_dir.mkdir(parents=True, exist_ok=True)
    write_manifest(out_dir)

    if not atlases_only and not only:
        render_static_backdrop(out_dir, face_samples, force_cpu)

    if not face_only:
        targets = only if only else list(ATLAS_SPECS.keys())
        for name in targets:
            if name not in ATLAS_SPECS:
                raise SystemExit(f"Unknown atlas '{name}'. Valid: {list(ATLAS_SPECS.keys())}")
            render_atlas(out_dir, name, ATLAS_SPECS[name], sprite_samples, force_cpu)
    print("Stage 2 export complete.", flush=True)
