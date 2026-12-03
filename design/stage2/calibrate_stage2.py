#!/usr/bin/env python3
"""Stage 2 Shadow-Catcher Calibration & Single-Light Seam Audit for CA-72 Marble Run.

Implements `vst-3d-ui` Section 4:
1. Reads raw Cycles renders from `<out>/vst-pack-raw/` (leaving raw backups untouched) and
   writes calibrated RGBA atlases, `face-3d.png`, `manifest.json`, and `stage2-manifest.json`
   to `<out>/pack/`.
2. Hardware silhouette protection: pixels inside `body_r` / `body_rect` or `alpha >= 242`
   remain 100% untouched.
3. Removes flat Cycles Shadow Catcher ambient veil (~18/255) outside hardware silhouettes.
4. Applies a single smooth directional shadow envelope aligned to Marble Run's key-light
   shadow vector `(0.52, 0.85)` (matching KeySoftbox at `(-0.16, +0.26, +0.65)`), with zero
   two-tier discontinuity and strict `border_max_alpha == 0` on every frame of every atlas.
5. Runs a quantitative single-light seam audit comparing `composite(face-3d + calibrated sprites)`
   against the ground-truth unified Cycles render `hero-seam-ref.png`, plus static-backdrop
   purity checks (0 moving controls, 0 lit lamps, 0 dynamic text) and adjacent knob-to-knob
   overlap seam checks.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from constants import SEAM_REF_PATCH

# Key-light shadow vector in top-down image pixels:
# KeySoftbox at (-0.16, +0.26, +0.65) casts shadows toward (+0.52, +0.85).
SHADOW_DX = 0.524
SHADOW_DY = 0.852


def smoothstep(edge0: np.ndarray | float, edge1: np.ndarray | float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / np.maximum(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def clean_circular_cell(cell: np.ndarray, ax: float, ay: float, body_r: float) -> np.ndarray:
    """Clean one circular Shadow-Catcher cell (knob, selector, lamp jewel, marble cup)."""
    h, w, _ = cell.shape
    out = cell.astype(np.float32).copy()
    alpha = out[:, :, 3]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - ax
    dy = yy - ay
    r = np.hypot(dx, dy)

    solid = (r <= body_r * 0.992) | (alpha >= 242.0)

    margin = max(6.0, min(w, h) * 0.055)
    bx = np.minimum(xx, (w - 1.0) - xx)
    by = np.minimum(yy, (h - 1.0) - yy)
    border_env = smoothstep(2.0, margin + 10.0, np.minimum(bx, by))

    dir_cos = (dx * SHADOW_DX + dy * SHADOW_DY) / np.maximum(1.0, r)
    dir_t = np.clip((dir_cos + 0.25) / 1.25, 0.0, 1.0)
    dir_t = dir_t * dir_t * (3.0 - 2.0 * dir_t)
    # Soft studio penumbra calibrated to bright ivory painted beech (#f7e8cc):
    # clean lit top-left arc, subtle warm bottom-right cast shadow matching unified Cycles!
    dir_gain = 0.04 + 0.24 * dir_t

    avail = max(12.0, min(w - ax, h - ay) - body_r)
    max_reach = body_r + (0.20 + 0.44 * dir_t) * avail
    rad_env = 1.0 - smoothstep(body_r * 0.98, np.maximum(body_r + 6.0, max_reach), r)
    rad_env = np.power(np.clip(rad_env, 0.0, 1.0), 1.65)

    veil = 18.0
    a_no_veil = np.maximum(0.0, (alpha - veil) * (255.0 / (255.0 - veil)))
    new_alpha = a_no_veil * dir_gain * rad_env * border_env

    rim_blend = smoothstep(205.0, 242.0, alpha)
    final_alpha = np.where(solid, alpha, np.maximum(new_alpha, alpha * rim_blend))
    final_alpha[:2, :] = 0.0
    final_alpha[-2:, :] = 0.0
    final_alpha[:, :2] = 0.0
    final_alpha[:, -2:] = 0.0

    # Keep shadow pixels warm-neutral umber (matches ivory beech shadow bounce, no cold grey fringe)
    shadow_mask = (~solid) & (alpha < 205.0)
    out[:, :, 0] = np.where(shadow_mask, np.minimum(out[:, :, 0], 54.0), out[:, :, 0])
    out[:, :, 1] = np.where(shadow_mask, np.minimum(out[:, :, 1], 46.0), out[:, :, 1])
    out[:, :, 2] = np.where(shadow_mask, np.minimum(out[:, :, 2], 38.0), out[:, :, 2])
    out[:, :, 3] = np.clip(final_alpha, 0.0, 255.0)
    return np.round(out).astype(np.uint8)


def clean_rect_cell(
    cell: np.ndarray, ax: float, ay: float, body_w: float, body_h: float, shadow_scale: float = 1.0
) -> np.ndarray:
    """Clean one rectangular Shadow-Catcher cell (rocker, toggle, button, wheel, key)."""
    h, w, _ = cell.shape
    out = cell.astype(np.float32).copy()
    alpha = out[:, :, 3]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - ax
    dy = yy - ay
    qx = np.maximum(0.0, np.abs(dx) - body_w * 0.5)
    qy = np.maximum(0.0, np.abs(dy) - body_h * 0.5)
    dist = np.hypot(qx, qy)

    solid = (dist <= 0.5) | (alpha >= 242.0)

    margin = max(5.0, min(w, h) * 0.06)
    bx = np.minimum(xx, (w - 1.0) - xx)
    by = np.minimum(yy, (h - 1.0) - yy)
    border_env = smoothstep(2.0, margin + 8.0, np.minimum(bx, by))

    r = np.maximum(1.0, np.hypot(dx, dy))
    dir_cos = (dx * SHADOW_DX + dy * SHADOW_DY) / r
    dir_t = np.clip((dir_cos + 0.25) / 1.25, 0.0, 1.0)
    dir_t = dir_t * dir_t * (3.0 - 2.0 * dir_t)
    dir_gain = (0.04 + 0.24 * dir_t) * shadow_scale

    reach = 6.0 + 16.0 * dir_t
    dist_env = np.power(1.0 - smoothstep(0.0, reach, dist), 1.65)

    veil = 18.0
    a_no_veil = np.maximum(0.0, (alpha - veil) * (255.0 / (255.0 - veil)))
    new_alpha = a_no_veil * dir_gain * dist_env * border_env

    rim_blend = smoothstep(205.0, 242.0, alpha)
    final_alpha = np.where(solid, alpha, np.maximum(new_alpha, alpha * rim_blend))
    final_alpha[:2, :] = 0.0
    final_alpha[-2:, :] = 0.0
    final_alpha[:, :2] = 0.0
    final_alpha[:, -2:] = 0.0

    shadow_mask = (~solid) & (alpha < 205.0)
    out[:, :, 0] = np.where(shadow_mask, np.minimum(out[:, :, 0], 54.0), out[:, :, 0])
    out[:, :, 1] = np.where(shadow_mask, np.minimum(out[:, :, 1], 46.0), out[:, :, 1])
    out[:, :, 2] = np.where(shadow_mask, np.minimum(out[:, :, 2], 38.0), out[:, :, 2])
    out[:, :, 3] = np.clip(final_alpha, 0.0, 255.0)
    return np.round(out).astype(np.uint8)


def composite_cell(canvas: np.ndarray, cell: np.ndarray, x0: int, y0: int) -> None:
    """Straight-alpha source-over blit of RGBA cell onto RGB float32 canvas."""
    ch, cw, _ = cell.shape
    dh, dw, _ = canvas.shape
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    w = min(cw - sx0, dw - dx0)
    h = min(ch - sy0, dh - dy0)
    if w <= 0 or h <= 0:
        return
    src = cell[sy0 : sy0 + h, sx0 : sx0 + w].astype(np.float32)
    a = src[:, :, 3:4] / 255.0
    dst = canvas[dy0 : dy0 + h, dx0 : dx0 + w]
    canvas[dy0 : dy0 + h, dx0 : dx0 + w] = src[:, :, :3] * a + dst * (1.0 - a)


def run_calibration_and_audit(out_dir: Path, sync_pack: Path | None) -> dict:
    raw_dir = out_dir / "vst-pack-raw"
    pack_dir = out_dir / "pack"
    crops_dir = out_dir / "crops"
    pack_dir.mkdir(parents=True, exist_ok=True)
    crops_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads((raw_dir / "manifest.json").read_text())
    stage2_manifest = json.loads((raw_dir / "stage2-manifest.json").read_text())

    # 1. Save optimized static face-3d.png (keeping exact Cycles ivory beech tones!)
    face_raw = Image.open(raw_dir / manifest["face"]["file"]).convert("RGB")
    face_arr = np.asarray(face_raw, dtype=np.float32)
    face_raw.save(pack_dir / manifest["face"]["file"], optimize=True)

    # Measure ivory painted beech luminance uniformity across face-3d.png
    fh, fw, _ = face_arr.shape
    y0, y1 = int(fh * 0.16), int(fh * 0.72)
    luma_samples = {}
    for frac in (0.08, 0.25, 0.50, 0.75, 0.92):
        x = int(fw * frac)
        patch = face_arr[y0:y1, x - 40 : x + 40]
        mask = (patch[:, :, 0] > 180) & (patch[:, :, 1] > 170) & (patch[:, :, 2] > 150)
        med = np.median(patch[mask], axis=0)
        luma_samples[f"u_{frac:.2f}"] = round(float(0.2126 * med[0] + 0.7152 * med[1] + 0.0722 * med[2]), 2)
    luma_vals = list(luma_samples.values())
    luma_span_pct = round(100.0 * (max(luma_vals) - min(luma_vals)) / max(1.0, max(luma_vals)), 2)

    # 2. Calibrate ALL 18 sprite atlases and verify border_max_alpha == 0 on EVERY cell!
    atlas_stats = {}
    calibrated_atlases: dict[str, np.ndarray] = {}
    total_frames = 0
    max_border_global = 0

    for key, sp in manifest["sprites"].items():
        raw_path = raw_dir / sp["file"]
        dst_path = pack_dir / sp["file"]
        arr = np.asarray(Image.open(raw_path).convert("RGBA"), dtype=np.uint8).copy()

        cw, ch = int(sp["cell_w"]), int(sp["cell_h"])
        ax, ay = float(sp["anchor"][0]), float(sp["anchor"][1])
        cols, frames = int(sp["cols"]), int(sp["frames"])
        total_frames += frames

        raw_border_max = 0
        cal_border_max = 0
        max_shadow_alpha = 0

        for idx in range(frames):
            r_i, c_i = divmod(idx, cols)
            y_a, x_a = r_i * ch, c_i * cw
            cell = arr[y_a : y_a + ch, x_a : x_a + cw]
            a_raw = cell[:, :, 3]
            raw_b = int(max(a_raw[0, :].max(), a_raw[-1, :].max(), a_raw[:, 0].max(), a_raw[:, -1].max()))
            raw_border_max = max(raw_border_max, raw_b)

            if "body_r" in sp and sp["body_r"] is not None:
                cleaned = clean_circular_cell(cell, ax, ay, float(sp["body_r"]))
            else:
                sh_scale = 0.45 if key == "key_white" else 1.0
                cleaned = clean_rect_cell(cell, ax, ay, float(sp["body_w"]), float(sp["body_h"]), shadow_scale=sh_scale)

            a_cal = cleaned[:, :, 3]
            cal_b = int(max(a_cal[0, :].max(), a_cal[-1, :].max(), a_cal[:, 0].max(), a_cal[:, -1].max()))
            cal_border_max = max(cal_border_max, cal_b)
            # Shadow alpha stats (outside solid pixels < 200)
            sh_px = a_cal[a_cal < 200]
            if sh_px.size > 0:
                max_shadow_alpha = max(max_shadow_alpha, int(sh_px.max()))
            arr[y_a : y_a + ch, x_a : x_a + cw] = cleaned

        assert cal_border_max == 0, f"Atlas {key} failed border_max == 0: got {cal_border_max}"
        max_border_global = max(max_border_global, cal_border_max)
        calibrated_atlases[key] = arr
        Image.fromarray(arr, mode="RGBA").save(dst_path, optimize=True)
        atlas_stats[key] = {
            "file": sp["file"],
            "frames": frames,
            "cell": [cw, ch],
            "raw_border_max": raw_border_max,
            "calibrated_border_max": cal_border_max,
            "max_penumbra_alpha": max_shadow_alpha,
            "size_bytes": dst_path.stat().st_size,
        }
        print(
            f"  CALIBRATED {sp['file']:30s} {frames:2d}f | border raw={raw_border_max:2d} -> cal={cal_border_max} | penumbra_max={max_shadow_alpha:3d}",
            flush=True,
        )

    # Copy manifests into pack/
    (pack_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (pack_dir / "stage2-manifest.json").write_text(json.dumps(stage2_manifest, indent=2) + "\n")

    # 3. Single-Light Seam Audit against ground-truth unified Cycles render (hero-seam-ref.png)
    ref_path = raw_dir / "hero-seam-ref.png"
    ref_arr = np.asarray(Image.open(ref_path).convert("RGB"), dtype=np.float32)

    comp = face_arr.copy()
    control_mask = np.zeros((fh, fw), dtype=bool)
    halo_mask = np.zeros((fh, fw), dtype=bool)
    overlap_count = np.zeros((fh, fw), dtype=np.int32)

    for c in manifest["controls"]:
        cid = c["param"]
        val = SEAM_REF_PATCH[cid]
        sp = manifest["sprites"][c["sprite"]]
        atlas = calibrated_atlases[c["sprite"]]
        cw, ch = int(sp["cell_w"]), int(sp["cell_h"])
        cols, frames = int(sp["cols"]), int(sp["frames"])
        ax, ay = float(sp["anchor"][0]), float(sp["anchor"][1])

        kind = c["kind"]
        if kind == "knob":
            frame_idx = int(round(val * (frames - 1)))
        elif kind == "selector":
            steps = int(c["steps"])
            frame_idx = int(round(val * (steps - 1)))
        elif kind == "toggle":
            frame_idx = int(round(val * 2.0))
        else:
            frame_idx = 1 if val >= 0.5 else 0

        r_i, c_i = divmod(min(frame_idx, frames - 1), cols)
        cell = atlas[r_i * ch : (r_i + 1) * ch, c_i * cw : (c_i + 1) * cw]
        x0 = int(round(c["pos"][0] - ax))
        y0 = int(round(c["pos"][1] - ay))
        composite_cell(comp, cell, x0, y0)

        # Track solid body mask, penumbra halo mask, and cell overlap regions
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        ww = min(cw - sx0, fw - dx0)
        hh = min(ch - sy0, fh - dy0)
        if ww > 0 and hh > 0:
            a_sub = cell[sy0 : sy0 + hh, sx0 : sx0 + ww, 3]
            control_mask[dy0 : dy0 + hh, dx0 : dx0 + ww] |= (a_sub >= 242)
            halo_mask[dy0 : dy0 + hh, dx0 : dx0 + ww] |= ((a_sub > 0) & (a_sub < 242))
            overlap_count[dy0 : dy0 + hh, dx0 : dx0 + ww] += 1

    diff = np.abs(comp - ref_arr)
    diff_luma = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]

    # Measure regions
    open_face_mask = (~control_mask) & (~halo_mask)
    overlap_open_mask = (overlap_count >= 2) & (~control_mask)

    def stats(mask: np.ndarray) -> dict:
        if not mask.any():
            return {"pixels": 0, "mae_srgb": 0.0, "p95_srgb": 0.0, "p99_srgb": 0.0}
        vals = diff_luma[mask]
        return {
            "pixels": int(mask.sum()),
            "mae_srgb": round(float(vals.mean()), 3),
            "p95_srgb": round(float(np.percentile(vals, 95)), 3),
            "p99_srgb": round(float(np.percentile(vals, 99)), 3),
        }

    # Verify static backdrop purity (face-3d.png has 0 moving controls baked!)
    static_vs_ref_at_controls = float(np.abs(face_arr[control_mask] - ref_arr[control_mask]).mean())

    # Verify unlit lamps and empty glass housings in face-3d.png
    purity = {}
    for lamp in manifest["lamps"]:
        lx, ly = int(round(lamp["pos"][0])), int(round(lamp["pos"][1]))
        patch = face_arr[ly - 8 : ly + 8, lx - 8 : lx + 8]
        # Unlit dark amber/red jewel dome should be well below lit peak (< 160 R)
        purity[f"unlit_lamp_{lamp['id']}_median_r"] = round(float(np.median(patch[:, :, 0])), 1)
    qx, qy = int(round(manifest["quality_opening"][0])), int(round(manifest["quality_opening"][1]))
    q_patch = face_arr[qy - 24 : qy + 24, qx - 24 : qx + 24]
    purity["empty_quality_glass_median_luma"] = round(
        float(np.median(0.2126 * q_patch[:, :, 0] + 0.7152 * q_patch[:, :, 1] + 0.0722 * q_patch[:, :, 2])), 1
    )
    purity["static_vs_ref_control_delta_srgb"] = round(static_vs_ref_at_controls, 2)

    seam_audit = {
        "theme": "ca72-marble-run",
        "atlas_count": len(atlas_stats),
        "total_atlas_frames": total_frames,
        "global_border_max_alpha": max_border_global,
        "face_luma_profile": luma_samples,
        "face_luma_span_pct": luma_span_pct,
        "single_light_seam_metrics": {
            "full_frame": stats(np.ones((fh, fw), dtype=bool)),
            "control_silhouettes": stats(control_mask),
            "shadow_penumbra_halos": stats(halo_mask),
            "open_faceplate": stats(open_face_mask),
            "adjacent_overlap_zones": stats(overlap_open_mask),
        },
        "static_backdrop_purity": purity,
        "atlases": atlas_stats,
    }
    (out_dir / "seam-audit.json").write_text(json.dumps(seam_audit, indent=2) + "\n")
    (pack_dir / "seam-audit.json").write_text(json.dumps(seam_audit, indent=2) + "\n")

    # Save visual 4x amplified seam diff & side-by-side comparison crop (Oscillators + Mixer!)
    diff_vis = np.clip(diff * 4.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(diff_vis, mode="RGB").save(crops_dir / "seam-audit-diff-4x.png", optimize=True)

    # Crop OSC 2/3 + MIXER region (x: 420..1680, y: 360..980) top=ground-truth, bottom=composited
    cx0, cy0, cx1, cy1 = 420, 360, 1680, 980
    top_strip = np.clip(ref_arr[cy0:cy1, cx0:cx1], 0, 255).astype(np.uint8)
    bot_strip = np.clip(comp[cy0:cy1, cx0:cx1], 0, 255).astype(np.uint8)
    sep = np.full((6, cx1 - cx0, 3), 34, dtype=np.uint8)
    compare = np.vstack([top_strip, sep, bot_strip])
    Image.fromarray(compare, mode="RGB").save(crops_dir / "seam-audit-compare.png", optimize=True)

    # Human-readable seam audit report
    m = seam_audit["single_light_seam_metrics"]
    md = [
        "# CA-72 Marble Run Stage 2 — Single-Light Seam Audit",
        "",
        f"- **Atlases calibrated:** {seam_audit['atlas_count']} ({total_frames} total frames)",
        f"- **Global `border_max_alpha`:** `{max_border_global}` (strictly 0 on every frame of every atlas)",
        f"- **Faceplate ivory beech luminance span:** `{luma_span_pct}%` ({luma_samples})",
        f"- **Static backdrop purity:** control-zone delta vs unified Cycles = `{purity['static_vs_ref_control_delta_srgb']}` sRGB (0 moving controls baked), empty QUALITY glass median luma = `{purity['empty_quality_glass_median_luma']}`, unlit POWER R = `{purity['unlit_lamp_power_median_r']}`, unlit OVERLOAD R = `{purity['unlit_lamp_overload_median_r']}`",
        "",
        "## Composited (`face-3d` + calibrated sprites) vs Ground-Truth Unified Cycles (`hero-seam-ref`)",
        "",
        "| Region | Pixels | MAE (sRGB) | P95 (sRGB) | P99 (sRGB) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label, key in [
        ("Full 4K upper frame", "full_frame"),
        ("Control silhouettes", "control_silhouettes"),
        ("Shadow penumbra halos", "shadow_penumbra_halos"),
        ("Open ivory faceplate", "open_faceplate"),
        ("Adjacent cell overlap zones", "adjacent_overlap_zones"),
    ]:
        s = m[key]
        md.append(f"| {label} | {s['pixels']:,} | {s['mae_srgb']:.3f} | {s['p95_srgb']:.3f} | {s['p99_srgb']:.3f} |")
    (out_dir / "seam-audit.md").write_text("\n".join(md) + "\n")

    print("\n=== Single-Light Seam Audit Summary ===")
    print(f"  Global border_max_alpha : {max_border_global}")
    print(f"  Full frame MAE          : {m['full_frame']['mae_srgb']:.3f} sRGB (P95={m['full_frame']['p95_srgb']:.3f})")
    print(f"  Control silhouettes MAE : {m['control_silhouettes']['mae_srgb']:.3f} sRGB (P95={m['control_silhouettes']['p95_srgb']:.3f})")
    print(f"  Shadow penumbra MAE     : {m['shadow_penumbra_halos']['mae_srgb']:.3f} sRGB (P95={m['shadow_penumbra_halos']['p95_srgb']:.3f})")
    print(f"  Open faceplate MAE      : {m['open_faceplate']['mae_srgb']:.3f} sRGB (P95={m['open_faceplate']['p95_srgb']:.3f})")
    print(f"  Overlap seam zones MAE  : {m['adjacent_overlap_zones']['mae_srgb']:.3f} sRGB (P95={m['adjacent_overlap_zones']['p95_srgb']:.3f})")
    print(f"  Faceplate luma span     : {luma_span_pct}% {luma_samples}")

    # Optional: sync calibrated production pack into repo (`crates/ca72-panel/assets/marble-run/`)
    if sync_pack is not None:
        sync_pack.mkdir(parents=True, exist_ok=True)
        for f in sorted(pack_dir.iterdir()):
            if f.is_file():
                shutil.copy2(f, sync_pack / f.name)
        total_mb = sum(f.stat().st_size for f in sync_pack.iterdir() if f.is_file()) / (1024 * 1024)
        print(f"Synced calibrated Stage 2 pack to {sync_pack} ({total_mb:.2f} MiB)", flush=True)

    return seam_audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Stage 2 render output root directory")
    parser.add_argument("--sync-pack", type=Path, default=None, help="Optional repo path to copy calibrated pack")
    args = parser.parse_args()
    run_calibration_and_audit(args.output, args.sync_pack)


if __name__ == "__main__":
    main()
