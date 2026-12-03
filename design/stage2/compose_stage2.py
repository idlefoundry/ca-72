#!/usr/bin/env python3
"""Generate Stage 2 full-4K composites and §6 1:1 verification crops for CA-72 Marble Run.

Composites calibrated RGBA sprite atlases + real CA-72 dot-matrix/seven-segment/QUALITY
native artwork onto the native-4K (3840 px) static Cycles backdrops, producing:
  - composites/console-keys-4k.png      (3840x2409 full expanded console with KEYS & PERFORMANCE)
  - composites/console-compact-4k.png   (3840x1484 collapsed PANEL compact console)
  - composites/console-macro-4k.png     (3840x2409 full console with MACRO column + KEYS)
  - composites/drawer-arp-4k.png        (3840x396  ARP drawer tray with calibrated controls & readouts)
  - composites/drawer-fx-4k.png         (3840x528  Standalone FX drawer tray with slots & knobs)
  - composites/drawer-presets-4k.png    (3840x944  Preset Browser bay with buttons & displays)
  - crops/crop-s6-performance-wheels.png (1:1 4K crop: PITCH/MOD wheels, NOTE PRIORITY, switches, VELOCITY lamps)
  - crops/crop-s6-rail-keys.png          (1:1 4K crop: Preset rail buttons, dot-matrix display, octave +/- & keys)
  - crops/strip-s6-keys-wheels.png       (1:1 4K strip: white/black key released vs pressed + wheel travel)
  - crops/strip-s6-switches-buttons.png  (1:1 4K strip: rockers OFF/ON, toggles LO/HI/ULTRA, pushbuttons OFF/ON/PRESSED, marble cup)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
DESIGN = SCRIPT_DIR.parent
REPO = DESIGN.parent

sys.path.insert(0, str(DESIGN / "concept"))
from draw import PANEL_FOOT, WIDTH, drawing_top, inputs, white_key_shapes
from constants import FACE_W, PX_PER_UNIT, SEAM_REF_PATCH


def load_atlas(pack_dir: Path, sp: dict) -> Image.Image:
    return Image.open(pack_dir / sp["file"]).convert("RGBA")


def extract_frame(atlas: Image.Image, sp: dict, idx: int) -> Image.Image:
    cw, ch = int(sp["cell_w"]), int(sp["cell_h"])
    cols = int(sp["cols"])
    idx = max(0, min(idx, int(sp["frames"]) - 1))
    r_i, c_i = divmod(idx, cols)
    return atlas.crop((c_i * cw, r_i * ch, (c_i + 1) * cw, (r_i + 1) * ch))


def paste_sprite(canvas: Image.Image, atlas: Image.Image, sp: dict, idx: int, cx_px: float, cy_px: float) -> None:
    cell = extract_frame(atlas, sp, idx)
    ax, ay = float(sp["anchor"][0]), float(sp["anchor"][1])
    x0 = int(round(cx_px - ax))
    y0 = int(round(cy_px - ay))
    canvas.alpha_composite(cell, (x0, y0))


def paste_scaled_sprite(
    canvas: Image.Image,
    atlas: Image.Image,
    sp: dict,
    idx: int,
    cx_px: float,
    cy_px: float,
    target_w_px: float,
    target_h_px: float,
) -> None:
    """Scale a reusable hardware sprite (e.g., rail button of variable width) cleanly around its anchor."""
    cell = extract_frame(atlas, sp, idx)
    bw = float(sp.get("body_w") or sp["cell_w"] * 0.65)
    bh = float(sp.get("body_h") or sp["cell_h"] * 0.65)
    sx = target_w_px / max(1.0, bw)
    sy = target_h_px / max(1.0, bh)
    nw = max(1, int(round(cell.width * sx)))
    nh = max(1, int(round(cell.height * sy)))
    resized = cell.resize((nw, nh), Image.Resampling.BICUBIC)
    ax = float(sp["anchor"][0]) * sx
    ay = float(sp["anchor"][1]) * sy
    canvas.alpha_composite(resized, (int(round(cx_px - ax)), int(round(cy_px - ay))))


def draw_centered_text(
    canvas: Image.Image,
    cx: float,
    cy: float,
    word: str,
    font_path: Path,
    size_px: int,
    color: tuple[int, int, int, int] = (255, 243, 220, 255),
    max_w_px: float | None = None,
) -> None:
    font = ImageFont.truetype(str(font_path), size_px)
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), word, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if max_w_px is not None and tw > max_w_px and size_px > 10:
        scaled = max(10, int(size_px * max_w_px / tw))
        font = ImageFont.truetype(str(font_path), scaled)
        bbox = draw.textbbox((0, 0), word, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = cx - (bbox[0] + tw * 0.5)
    ty = cy - (bbox[1] + th * 0.5)
    draw.text((tx, ty), word, font=font, fill=color)


def composite_lamp_linear(canvas: Image.Image, cx: float, cy: float, dome_r: float, bez_r: float, color_srgb: tuple[int, int, int], core_srgb: tuple[int, int, int], drive: float) -> None:
    """Linear-light lamp illumination matching Panel3DRenderer::render_lamp_linear."""
    b = max(0.0, min(1.0, drive))
    if b <= 0.004:
        return
    arr = np.asarray(canvas, dtype=np.float32)
    h, w, _ = arr.shape
    reach = int(np.ceil(bez_r * 3.8)) + 4
    x0 = max(0, int(round(cx)) - reach)
    y0 = max(0, int(round(cy)) - reach)
    x1 = min(w, int(round(cx)) + reach)
    y1 = min(h, int(round(cy)) + reach)
    if x1 <= x0 or y1 <= y0:
        return

    def s2l(u):
        x = u / 255.0
        return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))

    def l2s(x):
        x = np.clip(x, 0.0, 1.0)
        s = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)
        return np.round(np.clip(s * 255.0, 0.0, 255.0))

    sub = arr[y0:y1, x0:x1, :3]
    base = s2l(sub)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = xx + 0.5 - cx
    dy = yy + 0.5 - cy
    r = np.hypot(dx, dy)

    col = np.array([float(s2l(np.array(c))) for c in color_srgb], dtype=np.float32)
    core = np.array([float(s2l(np.array(c))) for c in core_srgb], dtype=np.float32)
    hot = np.clip((b - 0.35) / 0.65, 0.0, 1.0)
    hot = hot * hot * (3.0 - 2.0 * hot)
    spill_drive = b ** 1.65

    rn = np.clip(r / max(1.0, dome_r), 0.0, 1.0)
    edge_cov = 1.0 - np.clip((r - (dome_r - 1.0)) / 2.2, 0.0, 1.0)
    edge_cov = edge_cov * edge_cov * (3.0 - 2.0 * edge_cov)
    nz = np.sqrt(np.maximum(0.0, 1.0 - rn * rn))
    sss = np.power(nz, 0.55) * (0.48 + 0.85 * b) * b
    lower = np.clip(dy / max(1.0, dome_r) + 0.15, 0.0, 1.0)
    t_c = np.clip((rn - 0.40) / 0.50, 0.0, 1.0)
    crescent = (t_c * t_c * (3.0 - 2.0 * t_c)) * lower * 0.42 * b
    die = np.exp(-((rn / 0.34) ** 2)) * (0.55 + 1.55 * hot) * b
    die_col = col * (1.0 - hot) + core * hot

    add = np.zeros_like(base)
    in_dome = r <= dome_r + 1.2
    for ch in range(3):
        add[:, :, ch] += np.where(in_dome, (col[ch] * (sss + crescent) + die_col[ch] * die) * edge_cov, 0.0)

    # Subtle panel grazing spill outside bezel
    sigma = dome_r * 1.15
    max_r = bez_r * 3.8
    d = np.maximum(0.0, r - bez_r)
    inv_sq = 1.0 / (1.0 + np.power(d / max(1.0, sigma), 2.25))
    t_out = np.clip((r - max_r * 0.72) / max(1.0, max_r * 0.28), 0.0, 1.0)
    outer_fade = 1.0 - t_out * t_out * (3.0 - 2.0 * t_out)
    t_bez = np.clip((r - (bez_r - 0.8)) / 1.8, 0.0, 1.0)
    bez_out = t_bez * t_bez * (3.0 - 2.0 * t_bez)
    spill = inv_sq * outer_fade * bez_out * 0.24 * spill_drive
    for ch in range(3):
        add[:, :, ch] += np.where((r > bez_r - 1.0) & (r < max_r), col[ch] * spill, 0.0)

    tot = base + add
    # Filmic highlight rolloff above 0.85
    rolled = np.where(tot <= 0.85, np.maximum(0.0, tot), 0.85 + 0.15 * (tot - 0.85) / (0.15 + np.maximum(0.0, tot - 0.85)))
    arr[y0:y1, x0:x1, :3] = l2s(rolled)
    canvas.paste(Image.fromarray(arr[y0:y1, x0:x1].astype(np.uint8), mode="RGBA"), (x0, y0))


def paste_native_art(canvas: Image.Image, art_path: Path, x0: float, y0: float, w: float, h: float) -> None:
    if not art_path.exists():
        return
    art = Image.open(art_path).convert("RGBA")
    art = art.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.Resampling.BICUBIC)
    canvas.alpha_composite(art, (int(round(x0)), int(round(y0))))


def compose_upper_onto(canvas: Image.Image, manifest: dict, atlases: dict[str, Image.Image], native_art: Path, by_id: dict, y_top: float, font_path: Path) -> None:
    """Composite all 49 upper moving controls, standalone header controls, displays, QUALITY & lamps."""
    for c in manifest["controls"]:
        cid = c["param"]
        val = SEAM_REF_PATCH.get(cid, c.get("default", 0.5))
        sp = manifest["sprites"][c["sprite"]]
        atlas = atlases[c["sprite"]]
        kind = c["kind"]
        if kind == "knob":
            idx = int(round(val * (int(sp["frames"]) - 1)))
        elif kind == "selector":
            idx = int(round(val * (int(c["steps"]) - 1)))
        elif kind == "toggle":
            idx = int(round(val * 2.0))
        else:
            idx = 1 if val >= 0.5 else 0
        paste_sprite(canvas, atlas, sp, idx, c["pos"][0], c["pos"][1])

    # Standalone header buttons (KEYS / MIDI / PANIC) + Tempo dot-matrix display
    sp_btn = manifest["sprites"]["button_rail"]
    at_btn = atlases["button_rail"]
    for cid, word, frame in [
        ("standalone.typing", "KEYS", 0),
        ("standalone.midi", "MIDI", 1),
        ("standalone.panic", "PANIC", 0),
    ]:
        c = by_id[cid]
        l, t, r, b = c["hit"]
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - y_top) * PX_PER_UNIT
        w_px = (r - l) * 0.91 * PX_PER_UNIT
        h_px = (b - t) * 0.84 * PX_PER_UNIT
        paste_scaled_sprite(canvas, at_btn, sp_btn, frame, cx, cy, w_px, h_px)
        draw_centered_text(canvas, cx, cy, word, font_path, 23, max_w_px=w_px * 0.72)

    tc = by_id["standalone.tempo"]
    l, t, r, b = tc["hit"]
    paste_native_art(
        canvas,
        native_art / "display-tempo.png",
        (l + 5) * PX_PER_UNIT,
        (t + 4 - y_top) * PX_PER_UNIT,
        (r - l - 10) * PX_PER_UNIT,
        (b - t - 8) * PX_PER_UNIT,
    )

    # QUALITY opening artwork (HI lamp)
    qx, qy = manifest["quality_opening"]
    q_sz = 86.0 * PX_PER_UNIT
    paste_native_art(canvas, native_art / "quality-hi.png", qx - q_sz * 0.5, qy - q_sz * 0.5, q_sz, q_sz)

    # Linear-light lamps (POWER on at 0.78, OVERLOAD dim pulse at 0.15)
    for lamp in manifest["lamps"]:
        drive = 0.78 if lamp["id"] == "power" else 0.0
        composite_lamp_linear(
            canvas,
            lamp["pos"][0],
            lamp["pos"][1],
            lamp["dome_r"],
            lamp["bezel_outer_r"],
            tuple(lamp["color_srgb"]),
            tuple(lamp["core_srgb"]),
            drive,
        )


def compose_rail_onto(canvas: Image.Image, manifest: dict, atlases: dict[str, Image.Image], native_art: Path, controls: list[dict], y_top: float, selected: str, font_path: Path) -> None:
    sp_btn = manifest["sprites"]["button_rail"]
    at_btn = atlases["button_rail"]
    for c in controls:
        if c["surface"] != "rail":
            continue
        l, t, r, b = c["hit"]
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - y_top) * PX_PER_UNIT
        if c["id"] == "rail.name":
            paste_native_art(
                canvas,
                native_art / "display-preset.png",
                (l + 5) * PX_PER_UNIT,
                (t + 4 - y_top) * PX_PER_UNIT,
                (r - l - 10) * PX_PER_UNIT,
                (b - t - 8) * PX_PER_UNIT,
            )
            continue
        word = c["id"].split(".")[-1].upper()
        word = {"STAR": "FAV", "PREV": "<", "NEXT": ">", "SETTINGS": "SETUP"}.get(word, word)
        frame = 1 if c["id"] == f"rail.{selected}" else (2 if c["id"] == "rail.arp" else 0)
        w_px = (r - l) * 0.91 * PX_PER_UNIT
        h_px = (b - t) * 0.84 * PX_PER_UNIT
        paste_scaled_sprite(canvas, at_btn, sp_btn, frame, cx, cy, w_px, h_px)
        sz = 30 if word in {"<", ">"} else 22
        draw_centered_text(canvas, cx, cy, word, font_path, sz, max_w_px=w_px * 0.72)


def compose_perf_and_keys_onto(
    canvas: Image.Image,
    manifest: dict,
    atlases: dict[str, Image.Image],
    native_art: Path,
    controls: list[dict],
    y_top: float,
    font_path: Path,
    include_perf: bool,
    include_keys: bool,
    out_dir: Path,
) -> None:
    if include_perf:
        for c in controls:
            if c["surface"] != "wheels":
                continue
            cx = c["pos"][0] * PX_PER_UNIT
            cy = (c["pos"][1] - y_top) * PX_PER_UNIT
            kind = c["kind"]
            if kind == "toggle":
                paste_sprite(canvas, atlases["toggle_priority"], manifest["sprites"]["toggle_priority"], 1, cx, cy)
            elif kind == "switch":
                active = 1 if c["id"] in {"retrigger", "glide_on"} else 0
                paste_sprite(canvas, atlases["rocker_horiz"], manifest["sprites"]["rocker_horiz"], active, cx, cy)
            elif kind == "wheel":
                frame = 5 if c["id"] == "pitch_wheel" else 7
                paste_sprite(canvas, atlases["wheel_perf"], manifest["sprites"]["wheel_perf"], frame, cx, cy)
            elif kind == "lamp":
                idx = int(c["id"].split(".")[-1])
                if idx <= 6:
                    l, t, r, b = c["hit"]
                    rad = min(r - l, b - t) * 0.42 * PX_PER_UNIT
                    composite_lamp_linear(canvas, cx, cy, rad * 0.74, rad, (255, 134, 42), (255, 232, 186), 0.75)

    if include_keys:
        # Octave buttons + range display
        by_id = {c["id"]: c for c in controls}
        kr = by_id["keyboard_range"]
        l, t, r, b = kr["hit"]
        paste_native_art(
            canvas,
            native_art / "display-range.png",
            (l + 5) * PX_PER_UNIT,
            (t + 4 - y_top) * PX_PER_UNIT,
            (r - l - 10) * PX_PER_UNIT,
            (b - t - 8) * PX_PER_UNIT,
        )
        for cid, glyph in (("octave_down", "−"), ("octave_up", "+")):
            c = by_id[cid]
            cx = c["pos"][0] * PX_PER_UNIT
            cy = (c["pos"][1] - y_top) * PX_PER_UNIT
            paste_sprite(canvas, atlases["button_octave"], manifest["sprites"]["button_octave"], 0, cx, cy)
            draw_centered_text(canvas, cx, cy, glyph, font_path, 38)

        # White keys first, then black keys on top (with realistic pressed key demo on C4/E4/G4!)
        pressed_keys = {"key.8", "key.12", "key.15"}
        for kind, sp_key in (("white_key", "key_white"), ("black_key", "key_black")):
            sp = manifest["sprites"][sp_key]
            at = atlases[sp_key]
            for c in controls:
                if c["surface"] != "keys" or c["kind"] != kind:
                    continue
                l, t, r, b = c["hit"]
                cx = (l + r) * 0.5 * PX_PER_UNIT
                cy = ((t + b) * 0.5 - y_top) * PX_PER_UNIT
                w_px = (r - l) * PX_PER_UNIT
                h_px = (b - t) * PX_PER_UNIT
                frame = 1 if c["id"] in pressed_keys else 0
                paste_scaled_sprite(canvas, at, sp, frame, cx, cy, w_px, h_px)


def run_composites_and_crops(out_dir: Path) -> dict:
    pack_dir = out_dir / "pack"
    bd_dir = out_dir / "backdrops"
    comp_dir = out_dir / "composites"
    crops_dir = out_dir / "crops"
    native_art = out_dir / "native-art"
    for d in (comp_dir, crops_dir):
        d.mkdir(parents=True, exist_ok=True)

    manifest = json.loads((pack_dir / "manifest.json").read_text())
    layout, controls = inputs()
    by_id = {c["id"]: c for c in controls}
    top = drawing_top(layout)
    font_path = REPO / "third_party/urw-gothic/URWGothic-Demi.otf"

    atlases = {k: load_atlas(pack_dir, sp) for k, sp in manifest["sprites"].items()}

    outputs = {}

    # 1. Full 4K Expanded Console (KEYS + PERFORMANCE) — 3840x2409
    console_keys = Image.open(bd_dir / "backdrop-console-keys.png").convert("RGBA")
    compose_upper_onto(console_keys, manifest, atlases, native_art, by_id, top, font_path)
    compose_rail_onto(console_keys, manifest, atlases, native_art, controls, top, "keys", font_path)
    compose_perf_and_keys_onto(console_keys, manifest, atlases, native_art, controls, top, font_path, True, True, out_dir)
    p_keys = comp_dir / "console-keys-4k.png"
    console_keys.convert("RGB").save(p_keys, optimize=True)
    outputs["console_keys_4k"] = str(p_keys)
    print(f"  COMPOSITE {p_keys.name} ({console_keys.width}x{console_keys.height})", flush=True)

    # 2. Full 4K Compact Console (PANEL collapsed) — 3840x1484
    compact = Image.open(bd_dir / "backdrop-compact.png").convert("RGBA")
    compose_upper_onto(compact, manifest, atlases, native_art, by_id, top, font_path)
    compose_rail_onto(compact, manifest, atlases, native_art, controls, top, "panel", font_path)
    p_compact = comp_dir / "console-compact-4k.png"
    compact.convert("RGB").save(p_compact, optimize=True)
    outputs["console_compact_4k"] = str(p_compact)
    print(f"  COMPOSITE {p_compact.name} ({compact.width}x{compact.height})", flush=True)

    # 3. Full 4K MACRO Console (MACRO column + KEYS) — 3840x2409
    macro = Image.open(bd_dir / "backdrop-console-macro.png").convert("RGBA")
    compose_upper_onto(macro, manifest, atlases, native_art, by_id, top, font_path)
    compose_rail_onto(macro, manifest, atlases, native_art, controls, top, "macro", font_path)
    compose_perf_and_keys_onto(macro, manifest, atlases, native_art, controls, top, font_path, False, True, out_dir)
    macro_names = ("CUTOFF", "DETUNE", "CONTOUR", "DRIVE", "WIDTH", "GLIDE")
    for c in controls:
        if c["surface"] != "macro":
            continue
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - top) * PX_PER_UNIT
        if c["kind"] == "knob":
            idx = int(c["id"][5]) - 1
            paste_sprite(macro, atlases["knob_lower"], manifest["sprites"]["knob_lower"], 12 + idx * 5, cx, cy)
        elif c["kind"] == "display":
            l, t, r, b = c["hit"]
            draw = ImageDraw.Draw(macro)
            draw.rounded_rectangle(
                [l * PX_PER_UNIT, (t - top) * PX_PER_UNIT, r * PX_PER_UNIT, (b - top) * PX_PER_UNIT],
                radius=6, fill=(33, 27, 21, 255), outline=(170, 148, 113, 255), width=2,
            )
            idx = int(c["id"][5]) - 1
            draw_centered_text(macro, cx, cy, macro_names[idx], font_path, 22, color=(255, 179, 92, 255))
    p_macro = comp_dir / "console-macro-4k.png"
    macro.convert("RGB").save(p_macro, optimize=True)
    outputs["console_macro_4k"] = str(p_macro)
    print(f"  COMPOSITE {p_macro.name} ({macro.width}x{macro.height})", flush=True)

    # 4. ARP Drawer Composite (3840x396)
    arp_y0 = 1041.0
    arp_img = Image.open(bd_dir / "backdrop-drawer-arp.png").convert("RGBA")
    arp_digits = {"arp_rate.readout": "1-8", "arp_octaves.readout": "2", "arp_gate.readout": "50", "arp_swing.readout": "0"}
    for c in controls:
        if c["surface"] != "arp":
            continue
        l, t, r, b = c["hit"]
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - arp_y0) * PX_PER_UNIT
        if c["kind"] == "knob":
            paste_sprite(arp_img, atlases["knob_lower"], manifest["sprites"]["knob_lower"], 24, cx, cy)
        elif c["kind"] == "button":
            w_px = (r - l) * 0.91 * PX_PER_UNIT
            h_px = (b - t) * 0.84 * PX_PER_UNIT
            frame = 1 if c["id"] in {"arp_on", "arp_up"} else 0
            paste_scaled_sprite(arp_img, atlases["button_rail"], manifest["sprites"]["button_rail"], frame, cx, cy, w_px, h_px)
            draw_centered_text(arp_img, cx, cy, c["label"], font_path, 22, max_w_px=w_px * 0.78)
        elif c["kind"] == "display" and c["id"] in arp_digits:
            paste_native_art(
                arp_img, native_art / f"digits-{arp_digits[c['id']]}.png",
                (l + 6) * PX_PER_UNIT, (t + 4 - arp_y0) * PX_PER_UNIT,
                (r - l - 12) * PX_PER_UNIT, (b - t - 8) * PX_PER_UNIT,
            )
    p_arp = comp_dir / "drawer-arp-4k.png"
    arp_img.convert("RGB").save(p_arp, optimize=True)
    outputs["drawer_arp_4k"] = str(p_arp)
    print(f"  COMPOSITE {p_arp.name} ({arp_img.width}x{arp_img.height})", flush=True)

    # 5. Standalone FX Drawer Composite (3840x528)
    fx_y0 = 1041.0
    fx_img = Image.open(bd_dir / "backdrop-drawer-fx.png").convert("RGBA")
    slot_names = ("HALL", "DELAY", "CHORUS", "LIMITER")
    for c in controls:
        if c["surface"] != "fx":
            continue
        l, t, r, b = c["hit"]
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - fx_y0) * PX_PER_UNIT
        if c["kind"] == "button":
            w_px = (r - l) * 0.91 * PX_PER_UNIT
            h_px = (b - t) * 0.84 * PX_PER_UNIT
            paste_scaled_sprite(fx_img, atlases["button_rail"], manifest["sprites"]["button_rail"], 0, cx, cy, w_px, h_px)
            lbl = "v" if c["id"].endswith(".menu") else c["label"]
            draw_centered_text(fx_img, cx, cy, lbl, font_path, 20, max_w_px=w_px * 0.78)
        elif c["kind"] == "display" and c["id"].startswith("fx.slot"):
            idx = int(c["id"].split(".")[1][-1]) - 1
            draw_centered_text(fx_img, cx, cy, slot_names[idx], font_path, 28, color=(255, 179, 92, 255))
    p_fx = comp_dir / "drawer-fx-4k.png"
    fx_img.convert("RGB").save(p_fx, optimize=True)
    outputs["drawer_fx_4k"] = str(p_fx)
    print(f"  COMPOSITE {p_fx.name} ({fx_img.width}x{fx_img.height})", flush=True)

    # 6. Preset Browser Drawer Composite (3840x944)
    pr_y0 = 1045.0
    pr_img = Image.open(bd_dir / "backdrop-drawer-presets.png").convert("RGBA")
    for c in controls:
        if c["surface"] != "presets":
            continue
        l, t, r, b = c["hit"]
        cx = c["pos"][0] * PX_PER_UNIT
        cy = (c["pos"][1] - pr_y0) * PX_PER_UNIT
        if c["kind"] in {"button", "tab"}:
            w_px = (r - l) * 0.86 * PX_PER_UNIT
            h_px = (b - t) * 0.82 * PX_PER_UNIT
            frame = 1 if c["id"] == "presets.all" else 0
            paste_scaled_sprite(pr_img, atlases["button_rail"], manifest["sprites"]["button_rail"], frame, cx, cy, w_px, h_px)
            draw_centered_text(pr_img, cx, cy, c["label"], font_path, 21, max_w_px=w_px * 0.78)
    p_pr = comp_dir / "drawer-presets-4k.png"
    pr_img.convert("RGB").save(p_pr, optimize=True)
    outputs["drawer_presets_4k"] = str(p_pr)
    print(f"  COMPOSITE {p_pr.name} ({pr_img.width}x{pr_img.height})", flush=True)

    # 7. §6 1:1 Crops from Full 4K Console
    # Crop A: Performance column (wheels, switches, velocity lamps, note priority)
    crop_perf = console_keys.convert("RGB").crop((0, 1460, 490, 2409))
    p_cperf = crops_dir / "crop-s6-performance-wheels.png"
    crop_perf.save(p_cperf, optimize=True)
    outputs["crop_s6_performance_wheels"] = str(p_cperf)

    # Crop B: Preset rail + dot-matrix + octave buttons + white/black keys (showing pressed keys!)
    crop_rk = console_keys.convert("RGB").crop((480, 1340, 2240, 2409))
    p_crk = crops_dir / "crop-s6-rail-keys.png"
    crop_rk.save(p_crk, optimize=True)
    outputs["crop_s6_rail_keys"] = str(p_crk)

    # Strip: Keys released vs pressed + Wheel travel (0%, 25%, 50%, 75%, 100%)
    bg_ivory = (242, 234, 219, 255)
    kw_strip = Image.new("RGBA", (1560, 820), bg_ivory)
    for i in range(2):
        paste_sprite(kw_strip, atlases["key_white"], manifest["sprites"]["key_white"], i, 105 + i * 195, 410)
    for i in range(2):
        paste_sprite(kw_strip, atlases["key_black"], manifest["sprites"]["key_black"], i, 505 + i * 150, 310)
    for j, fi in enumerate((0, 3, 5, 7, 10)):
        paste_sprite(kw_strip, atlases["wheel_perf"], manifest["sprites"]["wheel_perf"], fi, 845 + j * 152, 410)
    p_kw = crops_dir / "strip-s6-keys-wheels.png"
    kw_strip.convert("RGB").save(p_kw, optimize=True)
    outputs["strip_s6_keys_wheels"] = str(p_kw)

    # Strip: Rockers OFF/ON, Toggles LO/HI/ULTRA & POWER OFF/ON, Pushbuttons OFF/ON/PRESSED, Marble Catch Cup
    sw_strip = Image.new("RGBA", (1520, 480), bg_ivory)
    # Row 1: Horiz rocker OFF/ON, Vert rocker OFF/ON, Power toggle OFF/ON, Quality LO/HI/ULTRA
    paste_sprite(sw_strip, atlases["rocker_horiz"], manifest["sprites"]["rocker_horiz"], 0, 130, 110)
    paste_sprite(sw_strip, atlases["rocker_horiz"], manifest["sprites"]["rocker_horiz"], 1, 340, 110)
    paste_sprite(sw_strip, atlases["rocker_vert"], manifest["sprites"]["rocker_vert"], 0, 540, 130)
    paste_sprite(sw_strip, atlases["rocker_vert"], manifest["sprites"]["rocker_vert"], 1, 690, 130)
    paste_sprite(sw_strip, atlases["toggle_power"], manifest["sprites"]["toggle_power"], 0, 850, 130)
    paste_sprite(sw_strip, atlases["toggle_power"], manifest["sprites"]["toggle_power"], 1, 980, 130)
    for i in range(3):
        paste_sprite(sw_strip, atlases["toggle_quality"], manifest["sprites"]["toggle_quality"], i, 1140 + i * 120, 130)
    # Row 2: Upper pushbutton OFF/ON/PRESSED, Rail buttons UNLIT/ACTIVE/GLOW/PRESSED, Marble Catch Cup
    for i in range(3):
        paste_sprite(sw_strip, atlases["button_upper"], manifest["sprites"]["button_upper"], i, 120 + i * 150, 340)
    for i in range(4):
        paste_sprite(sw_strip, atlases["button_rail"], manifest["sprites"]["button_rail"], i, 610 + i * 185, 340)
    paste_sprite(sw_strip, atlases["marble_catch"], manifest["sprites"]["marble_catch"], 0, 1380, 340)
    p_sw = crops_dir / "strip-s6-switches-buttons.png"
    sw_strip.convert("RGB").save(p_sw, optimize=True)
    outputs["strip_s6_switches_buttons"] = str(p_sw)

    print("Composites and §6 strips complete.", flush=True)
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run_composites_and_crops(args.output)


if __name__ == "__main__":
    main()
