"""Matte the Stage 2 renders into the Ligne Claire Explorer runtime pack and audit its seams.

uv run --no-project --with numpy --with scipy --with pillow python design/stage2/build_pack.py \
    --raw RAW --pack crates/ca72-panel/assets/ligne-claire --out STAGE2_DIR

Each sprite frame was rendered twice through a window of the face's pixel grid: with the scene
(I) and with the scene held out (alpha a = the part's own coverage). back.png is the same window
with the part hidden (B). The part's contact shadow is the luminance ratio s = I/B outside its
silhouette, filled in under the silhouette from the nearest open pixel. Then

    A = a + (1 - a)(1 - s),    P = I - (1 - A) B    (premultiplied)

so that P + (1 - A) B reproduces I on its own backdrop and darkens any other backdrop by the same
shadow. Outside the silhouette P is 0: a shadow only darkens, and keeps none of the face print it
was rendered over. Every cell fades to zero alpha over its outer FEATHER pixels (border_max = 0).
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402

FEATHER = 10.0
NOISE_FLOOR = 0.012
PAPER = 0.8          # a pixel is open paper at 80 % of the brightest face within 4 px
SEAM_RING = 3
SEAM_LIMIT = 4.0
LUMA = np.array([0.2126, 0.7152, 0.0722])
AMBER = [243, 140, 52]
AMBER_CORE = [255, 233, 190]


def load(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode), dtype=np.float64)


def luma(rgb):
    return rgb[..., :3] @ LUMA


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def border_fade(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float64)
    return smoothstep(edge / FEATHER)


def matte(full, back, cover, reach):
    """Premultiplied colour (0..255) and alpha (0..1) of one control frame."""
    # Measure the shadow on open paper only: never on the silhouette, which would bleed into its
    # shadow, and never on dark face print, where the ratio is noise that a shared sprite would
    # carry elsewhere as ghost lettering. Print pixels take the shadow of the paper around them.
    inside = cover > 0.02
    lb = luma(back)
    paper = lb >= PAPER * ndimage.maximum_filter(lb, 9)
    open_ = ((~inside) & paper).astype(np.float64)
    num = ndimage.uniform_filter(luma(full) * open_, 7)
    den = ndimage.uniform_filter(lb * open_, 7)
    s = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 1.0)
    dark = np.clip(1.0 - s, 0.0, 1.0)
    dark[dark < NOISE_FLOOR] = 0.0
    if inside.any():
        _, (iy, ix) = ndimage.distance_transform_edt(inside, return_indices=True)
        dark = np.where(inside, dark[iy, ix], dark)
        far = ndimage.distance_transform_edt(~inside)
        dark[far > reach] = 0.0
    alpha = cover + (1.0 - cover) * dark
    colour = full - (1.0 - alpha)[..., None] * back
    colour = np.clip(colour, 0.0, alpha[..., None] * 255.0)
    # Where only the shadow falls, the sprite is pure darkening (black, premultiplied): the
    # residual I - sB there is the render's own face print and noise, which a shared sprite
    # would carry onto another control's face as ghost lettering.
    colour[~inside] = 0.0
    fade = border_fade(*alpha.shape)
    return colour * fade[..., None], alpha * fade


def straight_rgba(colour, alpha):
    a8 = np.round(alpha * 255.0)
    rgb = np.where(a8[..., None] > 0, colour / np.maximum(alpha[..., None], 1e-6), 0.0)
    return np.dstack([np.clip(np.round(rgb), 0, 255), a8]).astype(np.uint8)


def premultiplied(rgba8):
    a = rgba8[..., 3:4].astype(np.float64) / 255.0
    # tiny-skia premultiplies on decode with rounding; mirror it.
    return np.round(rgba8[..., :3].astype(np.float64) * a), a[..., 0]


def composite(face, colour, alpha, x0, y0, gain=1.0):
    h, w = alpha.shape
    fh, fw = face.shape[:2]
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x0 + w, fw), min(y0 + h, fh)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    c = colour[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] * gain
    a = alpha[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    c = np.minimum(np.round(c), a[..., None] * 255.0)
    region = face[cy0:cy1, cx0:cx1]
    face[cy0:cy1, cx0:cx1] = c + (1.0 - a[..., None]) * region


def frame_for(group, value):
    """The atlas frame the runtime shows for a normalised value (nearest frame for knobs)."""
    n = len(group["frames"])
    if group["runtime"] in {"rocker", "button"}:
        return int(value >= 0.5)
    return int(round(min(max(value, 0.0), 1.0) * (n - 1)))


def lamp_spec(cid, c, drive):
    r = c.get("radius", 11)
    x, y = layout.to_px(*c["pos"])
    return {"id": cid, "name": c.get("label") or cid, "pos": [round(x, 2), round(y, 2)],
            "dome_r": round(r * .66 * layout.K, 2), "bezel_outer_r": round(r * layout.K, 2),
            "color_srgb": AMBER, "core_srgb": AMBER_CORE, "faceted": False,
            "default_drive": drive}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    raw, pack, out = args.raw, args.pack, args.out
    pack.mkdir(parents=True, exist_ok=True)
    (out / "audit").mkdir(parents=True, exist_ok=True)
    K = layout.K

    controls = layout.by_id()
    export = json.loads((raw / "export.json").read_text())
    groups = layout.groups(controls)
    missing = set(groups) - set(export["groups"])
    assert not missing, f"export.json is missing sprite groups {missing}"
    backdrop = load(raw / "backdrop.png")
    truth = load(raw / "truth.png")
    fh, fw = backdrop.shape[:2]
    assert (fw, fh) == (layout.FACE_W, layout.FACE_H)

    sprites, frames_px, atlas_stats = {}, {}, {}
    for key, group in groups.items():
        meta = export["groups"][key]
        w, h = group["cell"]
        anchor = meta["anchor"]
        folder = raw / "sprites" / key
        back = load(folder / "back.png")
        n = len(group["frames"])
        cols = 7 if n == 49 else 5 if n == 25 else n
        rows = -(-n // cols)
        atlas = np.zeros((rows * h, cols * w, 4), np.uint8)
        reach = layout.pad_for(controls[group["rep"]]) * K
        cells, raw_border = [], 0
        ring = np.zeros((h, w), bool)
        ring[0, :] = ring[-1, :] = ring[:, 0] = ring[:, -1] = True
        for i in range(n):
            full = load(folder / f"{i:02d}-full.png")
            cover = load(folder / f"{i:02d}-hold.png", "RGBA")[..., 3] / 255.0
            raw_s = np.clip(1 - luma(full) / np.maximum(luma(back), 1), 0, 1)
            raw_border = max(raw_border, int(round(255 * max(cover[ring].max(), raw_s[ring].max()))))
            colour, alpha = matte(full, back, cover, reach)
            rgba = straight_rgba(colour, alpha)
            r, q = divmod(i, cols)
            atlas[r * h:(r + 1) * h, q * w:(q + 1) * w] = rgba
            cells.append(rgba)
        border_max = max(int(np.concatenate([c[0, :, 3], c[-1, :, 3], c[:, 0, 3], c[:, -1, 3]]).max())
                         for c in cells)
        assert border_max == 0, f"{key} border alpha {border_max}"
        name = f"{key.replace('_', '-')}-atlas.png"
        Image.fromarray(atlas, "RGBA").save(pack / name, optimize=True)
        frames_px[key] = cells
        rep = controls[group["rep"]]
        spec = {"file": name, "kind": group["runtime"], "cell_w": w, "cell_h": h,
                "anchor": [round(anchor[0], 3), round(anchor[1], 3)],
                "cols": cols, "rows": rows, "frames": n}
        ew, eh = layout.extent(rep)
        if group["kind"] in {"knob", "selector"}:
            spec["body_r"] = round((ew / 2 + 1.5) * K, 2)
        else:
            spec["body_w"], spec["body_h"] = round(ew * K, 2), round(eh * K, 2)
        if group["base_angle"] is not None:
            spec["angles_deg"] = [round(a, 3) for a in group["frames"]]
        sprites[key] = spec
        atlas_stats[key] = {"file": name, "frames": n, "cell": [w, h], "rep": group["rep"],
                            "members": group["members"], "raw_border_max": raw_border,
                            "calibrated_border_max": border_max,
                            "max_alpha": int(max(c[..., 3].max() for c in cells)),
                            "size_bytes": (pack / name).stat().st_size}
        print(f"{key}: {n} frames, border {raw_border} -> {border_max}", flush=True)

    # Place every control, calibrate shared sprites against the unified render, composite.
    member_group = {m: k for k, g in groups.items() for m in g["members"]}
    placed, gains = [], {}
    for cid, key in sorted(member_group.items()):
        c, g, spec = controls[cid], groups[key], sprites[key]
        px, py = layout.to_px(*c["pos"])
        x0 = int(round(px - spec["anchor"][0]))
        y0 = int(round(py - spec["anchor"][1]))
        value = layout.stage1_value(c)
        colour, alpha = premultiplied(frames_px[key][frame_for(g, value)])
        gain = 1.0
        if cid != g["rep"]:
            body = alpha > 0.98
            trial = backdrop.copy()
            composite(trial, colour, alpha, x0, y0)
            ys, xs = np.nonzero(body)
            ys, xs = ys + y0, xs + x0
            t = luma(truth[ys, xs]).mean()
            m = luma(trial[ys, xs]).mean()
            gain = float(np.clip(t / max(m, 1.0), 0.85, 1.15))
        gains[cid] = round(gain, 4)
        placed.append((cid, key, x0, y0, value, colour, alpha, px, py))

    face = backdrop.copy()
    alpha_cover = np.zeros((fh, fw))
    for cid, key, x0, y0, value, colour, alpha, *_ in placed:
        composite(face, colour, alpha, x0, y0, gains[cid])
        h, w = alpha.shape
        xa, ya = max(x0, 0), max(y0, 0)
        sub = alpha_cover[ya:min(y0 + h, fh), xa:min(x0 + w, fw)]
        np.maximum(sub, alpha[ya - y0:ya - y0 + sub.shape[0], xa - x0:xa - x0 + sub.shape[1]],
                   out=sub)
    face8 = np.clip(np.round(face), 0, 255)
    diff = np.abs(luma(face8) - luma(truth))

    seams, worst = {}, 0.0
    cells_mask = np.zeros((fh, fw), bool)
    for cid, key, x0, y0, value, colour, alpha, px, py in placed:
        h, w = alpha.shape
        x1, y1 = min(x0 + w, fw), min(y0 + h, fh)
        xa, ya = max(x0, 0), max(y0, 0)
        ring = np.zeros((fh, fw), bool)
        ring[ya:y1, xa:x1] = True
        ring[ya + SEAM_RING:y1 - SEAM_RING, xa + SEAM_RING:x1 - SEAM_RING] = False
        cells_mask[ya:y1, xa:x1] = True
        a = alpha[ya - y0:y1 - y0, xa - x0:x1 - x0]
        body = np.zeros((fh, fw), bool)
        body[ya:y1, xa:x1] = a > 0.98
        halo = np.zeros((fh, fw), bool)
        halo[ya:y1, xa:x1] = (a > 0.02) & (a <= 0.98)
        absent = float(np.abs(backdrop[body] - truth[body]).mean()) if body.any() else 0.0
        entry = {"sprite": key, "frame": frame_for(groups[key], value),
                 "pos_px": [round(px, 2), round(py, 2)], "light_gain": gains[cid],
                 "seam_ring_delta_srgb": round(float(diff[ring].mean()), 3),
                 "seam_ring_p95_srgb": round(float(np.percentile(diff[ring], 95)), 3),
                 "halo_delta_srgb": round(float(diff[halo].mean()), 3) if halo.any() else 0.0,
                 "body_delta_srgb": round(float(diff[body].mean()), 3) if body.any() else 0.0,
                 "backdrop_vs_truth_body_srgb": round(absent, 2)}
        seams[cid] = entry
        worst = max(worst, entry["seam_ring_delta_srgb"])

    def stats(mask):
        d = diff[mask]
        return {"pixels": int(mask.sum()), "mae_srgb": round(float(d.mean()), 3),
                "p95_srgb": round(float(np.percentile(d, 95)), 3),
                "p99_srgb": round(float(np.percentile(d, 99)), 3)}

    # Static purity: the face carries no moving part, lit lamp, QUALITY insert or display ink.
    classes = layout.classify(controls)
    baked = [cid for cid, e in seams.items() if e["backdrop_vs_truth_body_srgb"] < 6.0]
    lamps = {}
    for cid, cls in classes.items():
        if cls == "dynamic_lamp":
            c = controls[cid]
            x, y = layout.to_px(*c["pos"])
            r = max(2, int(c.get("radius", 11) * .55 * K))
            lens = backdrop[int(y) - r:int(y) + r + 1, int(x) - r:int(x) + r + 1]
            yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
            # The dome only: a square window's corners reach the chrome bezel.
            lamps[cid] = round(float(luma(lens)[xx * xx + yy * yy <= r * r].max()), 2)
    disp = controls["rail.name"]
    gw, gh = disp["hit"][0] - 4, min(86, disp["hit"][1] - 4)
    dx0, dy0 = layout.to_px(disp["pos"][0] - gw / 2, disp["pos"][1] - gh / 2)
    dx1, dy1 = layout.to_px(disp["pos"][0] + gw / 2, disp["pos"][1] + gh / 2)
    glass = backdrop[int(dy0) + 6:int(dy1) - 6, int(dx0) + 6:int(dx1) - 6]
    amber_px = int(((glass[..., 0] > 150) & (glass[..., 0] - glass[..., 2] > 70)).sum())
    q = controls["quality_indicator"]
    qx, qy = layout.to_px(*q["pos"])
    qr = int(q["hit"][0] * .41 * .78 * K)
    opening = backdrop[int(qy) - qr:int(qy) + qr, int(qx) - qr:int(qx) + qr]
    purity = {"moving_controls_baked": len(baked), "baked_controls": baked,
              "lit_lamps_baked": sum(v > 120 for v in lamps.values()),
              "unlit_lamp_peak_luma": lamps,
              "display_amber_pixels": amber_px,
              "display_rect_px": [round(dx0, 2), round(dy0, 2), round(dx1, 2), round(dy1, 2)],
              "quality_opening_luma_std": round(float(luma(opening).std()), 2),
              "min_backdrop_vs_truth_body_srgb": round(min(
                  e["backdrop_vs_truth_body_srgb"] for e in seams.values()), 2)}

    total_frames = sum(len(g["frames"]) for g in groups.values())
    audit = {
        "theme": "ca72-ligne-claire-explorer",
        "method": "composite(face-3d + calibrated sprites at Stage 1 poses) vs unified Cycles truth.png;"
                  f" seam = mean |delta Rec.709 luma| over the {SEAM_RING}-px ring inside each sprite"
                  " cell, 8-bit sRGB",
        "seam_limit_srgb": SEAM_LIMIT,
        "max_seam_ring_delta_srgb": round(worst, 3),
        "worst_seam_control": max(seams, key=lambda k: seams[k]["seam_ring_delta_srgb"]),
        "all_seams_within_limit": worst <= SEAM_LIMIT,
        "atlas_count": len(groups),
        "total_atlas_frames": total_frames,
        "global_border_max_alpha": max(s["calibrated_border_max"] for s in atlas_stats.values()),
        "metrics": {"full_frame": stats(np.ones((fh, fw), bool)),
                    "control_bodies": stats(alpha_cover > 0.98),
                    "shadow_halos": stats((alpha_cover > 0.02) & (alpha_cover <= 0.98)),
                    "open_face": stats(~cells_mask)},
        "static_backdrop_purity": purity,
        "atlases": atlas_stats,
        "controls": seams,
    }
    assert purity["moving_controls_baked"] == 0, baked
    assert purity["display_amber_pixels"] == 0, amber_px
    assert purity["lit_lamps_baked"] == 0, lamps

    drives = {"power_lamp": 0.85, "overload": 0.0}
    lamp_specs = [lamp_spec(cid, controls[cid], drives.get(cid, controls[cid]["sample"]))
                  for cid, cls in classes.items() if cls == "dynamic_lamp"]
    manifest_controls = []
    for cid, key, x0, y0, value, colour, alpha, px, py in placed:
        c, g = controls[cid], groups[key]
        # The live inventory's primary parameter (the concept still calls POWER's "bypass").
        params = layout.SOURCE[cid]["param"]
        param = params[0] if params else cid
        entry = {"param": param, "label": c["label"], "pos": [round(px, 2), round(py, 2)],
                 "default": round(float(value), 4), "kind": g["runtime"], "sprite": key,
                 "light_gain": gains[cid]}
        if g["runtime"] in {"knob", "selector"}:
            entry["hit_r"] = round((layout.body_radius(c) + 8) * K, 2)
        else:
            ew, eh = c["hit"] if g["runtime"] in {"rocker", "button", "toggle"} else layout.extent(c)
            entry["hit_w"], entry["hit_h"] = round(ew * K, 2), round(eh * K, 2)
        if g["runtime"] == "selector":
            entry["steps"] = len(g["frames"])
        if cid == "note_priority":
            entry["across"] = True
        manifest_controls.append(entry)
    order = {cid: i for i, cid in enumerate(controls)}
    by_param = {e["param"]: cid for e, (cid, *_) in zip(manifest_controls, placed)}
    manifest_controls.sort(key=lambda e: order[by_param[e["param"]]])
    manifest = {
        "format": "ca72-3d-sprite-pack-v1",
        "projection": "flat-orthographic-0deg",
        "use_quality_sprite": True,
        "studio_light_x": [1.0, 1.0],
        "face": {"file": "face-3d.png", "w": fw, "h": fh,
                 "px_per_m": round(K / 0.0005, 3), "px_per_unit": round(K, 6),
                 "faceplate_rect_px": [0.0, 0.0, float(fw), float(fh)]},
        "sprites": sprites,
        "controls": manifest_controls,
        "lamps": lamp_specs,
        "quality_opening": [round(qx, 2), round(qy, 2)],
        # The stock insert's 50-unit aperture fills the Stage 1 shutter well (hero.quality:
        # r = hit * .41, shutter r * .86), so its lamp bezel lands at the approved r * .78.
        "quality_opening_px_per_unit": round(q["hit"][0] * .41 * .86 * K / 50.0, 6),
    }
    stage2 = {
        "format": "ca72-ligne-claire-stage2-v1", "theme": "ligne-claire-explorer",
        "projection": "flat-orthographic-0deg", "width_px": fw, "height_px": fh,
        "design_units": [layout.W, layout.H], "px_per_unit": round(K, 6),
        "total_controls": len(controls), "sprite_controls": len(member_group),
        "backdrops": {"upper": {"file": "face-3d.png", "w": fw, "h": fh, "moving_controls_baked": 0,
                                "lit_lamps_baked": 0, "dynamic_text_baked": 0}},
        "atlases": {k: {"file": s["file"], "frames": s["frames"], "rep": groups[k]["rep"],
                        "members": groups[k]["members"]} for k, s in sprites.items()},
        "displays": {"rail.name": {"rect_px": purity["display_rect_px"], "glass_u": [gw, gh],
                                   "text_kind": "matrix", "sample": "INIT PATCH"}},
        # Inventory kind, surface and parameters, as design/controls.toml records them.
        "controls": [{"id": cid, "surface": layout.SOURCE[cid]["surface"],
                      "kind": layout.SOURCE[cid]["kind"], "params": layout.SOURCE[cid]["param"],
                      "concept_kind": c["kind"], "concept_section": c["surface"],
                      "class": classes[cid],
                      "asset": member_group.get(cid) or (classes[cid] if classes[cid] != "static"
                                                         else "static_face"),
                      "pos_u": list(c["pos"]),
                      "pos_px": [round(v, 2) for v in layout.to_px(*c["pos"])]}
                     for cid, c in controls.items()],
    }

    shutil.copyfile(raw / "backdrop.png", pack / "face-3d.png")
    for name, data in (("manifest.json", manifest), ("stage2-manifest.json", stage2),
                       ("seam-audit.json", audit)):
        (pack / name).write_text(json.dumps(data, indent=1) + "\n")
    shutil.copyfile(pack / "seam-audit.json", out / "audit" / "seam-audit.json")
    Image.fromarray(face8.astype(np.uint8)).save(out / "audit" / "python-composite-stage1.png")
    Image.fromarray(np.clip(diff * 8, 0, 255).astype(np.uint8)).save(out / "audit" / "seam-diff-8x.png")
    print(json.dumps({k: audit[k] for k in ("max_seam_ring_delta_srgb", "worst_seam_control",
                                            "all_seams_within_limit", "atlas_count",
                                            "total_atlas_frames", "global_border_max_alpha")}))
    print(json.dumps(audit["metrics"]))
    print(json.dumps(purity))
    if worst > SEAM_LIMIT:
        bad = {k: v["seam_ring_delta_srgb"] for k, v in seams.items()
               if v["seam_ring_delta_srgb"] > SEAM_LIMIT}
        raise SystemExit(f"seams over {SEAM_LIMIT}: {bad}")


if __name__ == "__main__":
    main()
