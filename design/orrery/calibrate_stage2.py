#!/usr/bin/env python3
"""Stage 2 shadow-catcher calibration, sprite-sheet assembly, and single-light seam audit.

Reads raw renders from `<work_dir>/raw` & `<work_dir>/raw_frames`, writes:
  - Raw uncalibrated stitched backup sheets to `<work_dir>/raw/<atlas>.png`
  - Calibrated RGBA sprite atlases (`border_max == 0` verified on every cell),
    `face-3d.png`, and `manifest.json` to `<dst_dir>` (default: `crates/ca72-panel/assets/orrery-3d`)
  - Single-light faceplate seam audit report to `<work_dir>/seam-audit.json` & `.txt`

Usage:
    python3 design/orrery/calibrate_stage2.py <work_dir> [--dst <pack_dir>]
"""

import argparse
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image


def smoothstep(edge0: np.ndarray, edge1: np.ndarray, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / np.maximum(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def clean_circular_cell(cell: np.ndarray, ax: float, ay: float, body_r: float, reach: float) -> np.ndarray:
    """Calibrate one circular Cycles Shadow Catcher sprite cell with border_max == 0."""
    h, w, _ = cell.shape
    out = cell.astype(np.float32).copy()
    alpha = out[:, :, 3]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - ax
    dy = yy - ay
    r = np.hypot(dx, dy)

    # Hardware silhouette protection: keep every pixel inside body_r or opaque hardware untouched.
    solid = (r <= body_r * 0.995) | (alpha >= 242.0)

    # Border fade strictly reaching 0 well before all 4 cell borders.
    margin = max(6.0, min(w, h) * 0.05)
    border_dist = np.minimum(np.minimum(xx, (w - 1.0) - xx), np.minimum(yy, (h - 1.0) - yy))
    border_env = smoothstep(3.0, margin + 8.0, border_dist)

    # Brass Orrery studio rig is horizontally centered with slight upper-fill bias downward (+Y).
    dir_cos = dy / np.maximum(1.0, r)
    dir_t = np.clip((dir_cos + 0.6) / 1.6, 0.0, 1.0)
    dir_t = dir_t * dir_t * (3.0 - 2.0 * dir_t)
    dir_gain = 0.44 + 0.24 * dir_t

    max_reach = body_r + reach * (0.72 + 0.45 * dir_t)
    rad_env = 1.0 - smoothstep(body_r * 0.98, np.maximum(body_r + 6.0, max_reach), r)
    rad_env = np.power(np.clip(rad_env, 0.0, 1.0), 1.40)

    veil = 16.0
    a_no_veil = np.maximum(0.0, (alpha - veil) * (255.0 / (255.0 - veil)))
    new_alpha = a_no_veil * dir_gain * rad_env * border_env

    # Preserve silky antialiased hardware silhouette edges.
    rim_blend = smoothstep(200.0, 242.0, alpha)
    final_alpha = np.where(solid, alpha, np.maximum(new_alpha, alpha * rim_blend))
    final_alpha[:2, :] = 0.0
    final_alpha[-2:, :] = 0.0
    final_alpha[:, :2] = 0.0
    final_alpha[:, -2:] = 0.0

    # Keep cast shadow RGB rich dark neutral (no milky fringes on blued steel).
    shadow_mask = (~solid) & (alpha < 200.0)
    out[:, :, 0] = np.where(shadow_mask, np.minimum(out[:, :, 0], 12.0), out[:, :, 0])
    out[:, :, 1] = np.where(shadow_mask, np.minimum(out[:, :, 1], 14.0), out[:, :, 1])
    out[:, :, 2] = np.where(shadow_mask, np.minimum(out[:, :, 2], 16.0), out[:, :, 2])
    out[:, :, 3] = np.clip(final_alpha, 0.0, 255.0)
    return np.round(out).astype(np.uint8)


def clean_rect_cell(cell: np.ndarray, ax: float, ay: float, body_w: float, body_h: float, reach: float) -> np.ndarray:
    """Calibrate one rectangular Cycles Shadow Catcher sprite cell with border_max == 0."""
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

    margin = max(6.0, min(w, h) * 0.06)
    border_dist = np.minimum(np.minimum(xx, (w - 1.0) - xx), np.minimum(yy, (h - 1.0) - yy))
    border_env = smoothstep(3.0, margin + 7.0, border_dist)

    r = np.maximum(1.0, np.hypot(dx, dy))
    dir_cos = dy / r
    dir_t = np.clip((dir_cos + 0.6) / 1.6, 0.0, 1.0)
    dir_t = dir_t * dir_t * (3.0 - 2.0 * dir_t)
    dir_gain = 0.42 + 0.24 * dir_t

    eff_reach = reach * (0.75 + 0.40 * dir_t)
    rad_env = 1.0 - smoothstep(0.0, np.maximum(5.0, eff_reach), dist)
    rad_env = np.power(np.clip(rad_env, 0.0, 1.0), 1.42)

    veil = 16.0
    a_no_veil = np.maximum(0.0, (alpha - veil) * (255.0 / (255.0 - veil)))
    new_alpha = a_no_veil * dir_gain * rad_env * border_env

    rim_blend = smoothstep(200.0, 242.0, alpha)
    final_alpha = np.where(solid, alpha, np.maximum(new_alpha, alpha * rim_blend))
    final_alpha[:2, :] = 0.0
    final_alpha[-2:, :] = 0.0
    final_alpha[:, :2] = 0.0
    final_alpha[:, -2:] = 0.0

    shadow_mask = (~solid) & (alpha < 200.0)
    out[:, :, 0] = np.where(shadow_mask, np.minimum(out[:, :, 0], 12.0), out[:, :, 0])
    out[:, :, 1] = np.where(shadow_mask, np.minimum(out[:, :, 1], 14.0), out[:, :, 1])
    out[:, :, 2] = np.where(shadow_mask, np.minimum(out[:, :, 2], 16.0), out[:, :, 2])
    out[:, :, 3] = np.clip(final_alpha, 0.0, 255.0)
    return np.round(out).astype(np.uint8)


def verify_cell_borders(cell: np.ndarray) -> int:
    a = cell[:, :, 3]
    return int(max(a[0, :].max(), a[-1, :].max(), a[:, 0].max(), a[:, -1].max()))


def measure_quiet_steel_patch(img_rgb: np.ndarray, x0_d: float, y0_d: float, x1_d: float, y1_d: float, scale_k: float) -> dict:
    """Measure median & mean blued-steel sRGB luma in a design-space box, masking out bright ink/brass."""
    x0 = int(round(x0_d * scale_k))
    y0 = int(round(y0_d * scale_k))
    x1 = int(round(x1_d * scale_k))
    y1 = int(round(y1_d * scale_k))
    patch = img_rgb[y0:y1, x0:x1].astype(np.float32)
    r, g, b = patch[:, :, 0], patch[:, :, 1], patch[:, :, 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # Blued steel has b >= r and modest luma (< 120); exclude warm brass/ivory silkscreen.
    steel_mask = (b >= r - 2.0) & (luma >= 18.0) & (luma <= 120.0)
    vals = luma[steel_mask]
    if vals.size < 20:
        vals = luma.ravel()
    return {
        "box_design": [x0_d, y0_d, x1_d, y1_d],
        "pixels_sampled": int(vals.size),
        "median_luma": round(float(np.median(vals)), 2),
        "mean_luma": round(float(np.mean(vals)), 2),
        "std_luma": round(float(np.std(vals)), 2),
    }


def run_seam_audit(face_path: Path, scale_k: float, atlas_stats: dict) -> dict:
    img = np.array(Image.open(face_path).convert("RGB"))
    h, w, _ = img.shape
    patches = {
        "astrolabe_left": measure_quiet_steel_patch(img, 240, 650, 320, 730, scale_k),
        "astrolabe_upper_mid": measure_quiet_steel_patch(img, 690, 355, 760, 405, scale_k),
        "astrolabe_right_seam": measure_quiet_steel_patch(img, 1275, 635, 1345, 695, scale_k),
        "sidecar_left_seam": measure_quiet_steel_patch(img, 1445, 610, 1515, 670, scale_k),
        "sidecar_top": measure_quiet_steel_patch(img, 1465, 130, 1560, 210, scale_k),
        "sidecar_mid": measure_quiet_steel_patch(img, 2140, 560, 2260, 640, scale_k),
        "sidecar_bottom": measure_quiet_steel_patch(img, 2060, 1180, 2240, 1265, scale_k),
        "strip_left": measure_quiet_steel_patch(img, 105, 1415, 155, 1495, scale_k),
        "strip_mid": measure_quiet_steel_patch(img, 1055, 1415, 1105, 1495, scale_k),
        "strip_right": measure_quiet_steel_patch(img, 2245, 1415, 2285, 1495, scale_k),
        "apron_left_edge": measure_quiet_steel_patch(img, 48, 220, 95, 340, scale_k),
        "apron_right_edge": measure_quiet_steel_patch(img, 2305, 220, 2352, 340, scale_k),
    }

    astrolabe_sidecar_delta = abs(
        patches["astrolabe_right_seam"]["median_luma"] - patches["sidecar_left_seam"]["median_luma"]
    )
    sidecar_v_delta = abs(patches["sidecar_top"]["median_luma"] - patches["sidecar_bottom"]["median_luma"])
    strip_lr_delta = abs(patches["strip_left"]["median_luma"] - patches["strip_right"]["median_luma"])
    max_border_alpha = max(s["border_max_alpha"] for s in atlas_stats.values())

    report = {
        "face_resolution": [w, h],
        "patches": patches,
        "metrics": {
            "astrolabe_to_sidecar_seam_delta_luma": round(astrolabe_sidecar_delta, 2),
            "sidecar_top_to_bottom_delta_luma": round(sidecar_v_delta, 2),
            "strip_left_to_right_delta_luma": round(strip_lr_delta, 2),
            "max_atlas_border_alpha": int(max_border_alpha),
            "atlases_checked": len(atlas_stats),
            "total_frames_checked": sum(s["frames"] for s in atlas_stats.values()),
        },
        "atlases": atlas_stats,
        "pass": bool(
            max_border_alpha == 0
            and astrolabe_sidecar_delta <= 8.0
            and sidecar_v_delta <= 12.0
            and strip_lr_delta <= 6.0
        ),
    }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("work_dir", type=Path)
    parser.add_argument("--dst", type=Path, default=Path("crates/ca72-panel/assets/orrery-3d"))
    args = parser.parse_args()

    work_dir = args.work_dir.resolve()
    raw_dir = work_dir / "raw"
    raw_frames_dir = work_dir / "raw_frames"
    dst_dir = args.dst.resolve()
    dst_dir.mkdir(parents=True, exist_ok=True)
    cal_backup = work_dir / "calibrated"
    cal_backup.mkdir(parents=True, exist_ok=True)

    manifest_path = raw_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    scale_k = float(manifest["scale_k"])

    # 1. Copy & optimize static 4K backdrop (zero grading divergence — keep exact AgX Cycles output).
    raw_face = raw_dir / "face-3d.png"
    assert raw_face.exists(), f"Missing {raw_face}"
    face_img = Image.open(raw_face).convert("RGB")
    assert face_img.size == (manifest["face"]["w"], manifest["face"]["h"]), f"Bad face size {face_img.size}"
    face_dst = dst_dir / "face-3d.png"
    face_img.save(face_dst, format="PNG", optimize=True)
    shutil.copy2(face_dst, cal_backup / "face-3d.png")
    print(f"Faceplate: {face_dst} ({face_img.size[0]}x{face_img.size[1]}, {face_dst.stat().st_size / 1e6:.2f} MB)")

    # 2. Stitch raw backup sheets + calibrate every cell of every atlas.
    atlas_stats = {}
    total_pack_bytes = face_dst.stat().st_size
    for name, spec in manifest["atlases"].items():
        cw, ch = int(spec["cell_w"]), int(spec["cell_h"])
        cols, rows, frames = int(spec["cols"]), int(spec["rows"]), int(spec["frames"])
        ax, ay = float(spec["anchor"][0]), float(spec["anchor"][1])
        reach = float(spec["shadow_reach_px"])
        raw_sheet = np.zeros((rows * ch, cols * cw, 4), dtype=np.uint8)
        cal_sheet = np.zeros((rows * ch, cols * cw, 4), dtype=np.uint8)

        raw_border_max = 0
        cal_border_max = 0
        for i in range(frames):
            fpath = raw_frames_dir / name / f"f{i:03d}.png"
            assert fpath.exists(), f"Missing raw frame {fpath}"
            cell = np.array(Image.open(fpath).convert("RGBA"))
            assert cell.shape == (ch, cw, 4), f"Frame {fpath} shape {cell.shape} != {(ch, cw, 4)}"
            raw_border_max = max(raw_border_max, verify_cell_borders(cell))

            if "body_r_px" in spec:
                cleaned = clean_circular_cell(cell, ax, ay, float(spec["body_r_px"]), reach)
            else:
                cleaned = clean_rect_cell(cell, ax, ay, float(spec["body_w_px"]), float(spec["body_h_px"]), reach)

            bmax = verify_cell_borders(cleaned)
            cal_border_max = max(cal_border_max, bmax)
            assert bmax == 0, f"Calibration border violation in {name} frame {i}: border_max={bmax}"

            r_idx, c_idx = divmod(i, cols)
            raw_sheet[r_idx * ch : (r_idx + 1) * ch, c_idx * cw : (c_idx + 1) * cw] = cell
            cal_sheet[r_idx * ch : (r_idx + 1) * ch, c_idx * cw : (c_idx + 1) * cw] = cleaned

        # Save raw uncalibrated backup sheet & calibrated production sheet.
        Image.fromarray(raw_sheet, mode="RGBA").save(raw_dir / f"{name}.png", format="PNG", optimize=True)
        out_path = dst_dir / f"{name}.png"
        Image.fromarray(cal_sheet, mode="RGBA").save(out_path, format="PNG", optimize=True)
        shutil.copy2(out_path, cal_backup / f"{name}.png")
        nbytes = out_path.stat().st_size
        total_pack_bytes += nbytes
        atlas_stats[name] = {
            "frames": frames,
            "sheet_px": [cols * cw, rows * ch],
            "cell_px": [cw, ch],
            "raw_border_max_alpha": int(raw_border_max),
            "border_max_alpha": int(cal_border_max),
            "size_bytes": nbytes,
        }
        print(
            f"  {name:20s}: {frames:2d}f  {cols*cw:4d}x{rows*ch:<4d}  "
            f"raw_border={raw_border_max:3d} -> cal_border={cal_border_max}  ({nbytes / 1024:.1f} KB)"
        )

    # 3. Copy manifest.json into pack dir.
    dst_manifest = dst_dir / "manifest.json"
    shutil.copy2(manifest_path, dst_manifest)
    shutil.copy2(manifest_path, cal_backup / "manifest.json")
    total_pack_bytes += dst_manifest.stat().st_size
    print(f"Total calibrated Stage 2 pack size: {total_pack_bytes / 1e6:.2f} MB")

    # 4. Run single-light seam audit.
    audit = run_seam_audit(face_dst, scale_k, atlas_stats)
    (work_dir / "seam-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    lines = [
        "CA-72 Brass Orrery Stage 2 Single-Light Seam Audit",
        "==================================================",
        f"Faceplate: {audit['face_resolution'][0]}x{audit['face_resolution'][1]}",
        f"Atlases checked: {audit['metrics']['atlases_checked']} ({audit['metrics']['total_frames_checked']} total frames)",
        f"Max calibrated sprite border alpha: {audit['metrics']['max_atlas_border_alpha']} (required: 0)",
        f"Astrolabe-to-sidecar seam delta luma: {audit['metrics']['astrolabe_to_sidecar_seam_delta_luma']:.2f} (limit <= 8.0)",
        f"Sidecar top-to-bottom delta luma:     {audit['metrics']['sidecar_top_to_bottom_delta_luma']:.2f} (limit <= 12.0)",
        f"Voice strip left-to-right delta luma: {audit['metrics']['strip_left_to_right_delta_luma']:.2f} (limit <= 6.0)",
        f"Overall verdict: {'PASS' if audit['pass'] else 'FAIL'}",
        "",
        "Quiet blued-steel patch measurements (sRGB luma):",
    ]
    for pname, p in audit["patches"].items():
        lines.append(
            f"  {pname:22s}: median={p['median_luma']:5.2f}  mean={p['mean_luma']:5.2f}  "
            f"std={p['std_luma']:4.2f}  (n={p['pixels_sampled']})"
        )
    summary = "\n".join(lines) + "\n"
    (work_dir / "seam-audit.txt").write_text(summary)
    print("\n" + summary)
    if not audit["pass"]:
        raise SystemExit("Seam audit FAILED thresholds!")


if __name__ == "__main__":
    main()
