"""Matte the Stage 2 renders into the Pneumatic Works runtime pack and audit its seams.

uv run --no-project --with numpy --with scipy --with pillow python design/stage2/build_pack.py \
    --raw RAW --pack crates/ca72-panel/assets/pneumatic-works --out STAGE2_DIR

Each sprite frame was rendered twice through a window of the face's pixel grid: with the scene
(I) and with the scene held out (alpha a = the control's own coverage). back.png is the same window
with the control hidden (B). The control's contact shadow is the luminance ratio s = I/B outside
its silhouette, filled in under the silhouette from the nearest open pixel. Then

    A = a + (1 - a)(1 - s),    P = I - (1 - A) B    (premultiplied)

so that P + (1 - A) B reproduces I on its own backdrop and darkens any other backdrop by the same
shadow. The gauge needle sits under glass, so its sprite is the opaque dial disc instead. Every
cell fades to zero alpha over its outer FEATHER pixels (border_max = 0).
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
os.environ.setdefault("PNEUMATIC_TITLE_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
import artwork  # noqa: E402
import layout  # noqa: E402

FEATHER = 10.0
NOISE_FLOOR = 0.012
SEAM_RING = 3
SEAM_LIMIT = 4.0
LUMA = np.array([0.2126, 0.7152, 0.0722])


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
    # Smooth the ratio over open pixels only, so the silhouette never bleeds into its shadow.
    inside = cover > 0.02
    open_ = (~inside).astype(np.float64)
    num = ndimage.uniform_filter(luma(full) * open_, 3)
    den = ndimage.uniform_filter(luma(back) * open_, 3)
    s = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 1.0)
    dark = np.clip(1.0 - s, 0.0, 1.0)
    dark[dark < NOISE_FLOOR] = 0.0
    if inside.any():
        dist, (iy, ix) = ndimage.distance_transform_edt(inside, return_indices=True)
        dark = np.where(inside, dark[iy, ix], dark)
        far = ndimage.distance_transform_edt(~inside)
        dark[far > reach] = 0.0
    alpha = cover + (1.0 - cover) * dark
    colour = full - (1.0 - alpha)[..., None] * back
    colour = np.clip(colour, 0.0, alpha[..., None] * 255.0)
    fade = border_fade(*alpha.shape)
    return colour * fade[..., None], alpha * fade


def disc(full, anchor, radius):
    h, w = full.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx + 0.5 - anchor[0], yy + 0.5 - anchor[1])
    alpha = np.clip(radius - r + 0.5, 0.0, 1.0) * border_fade(h, w)
    return full * alpha[..., None], alpha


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


def stage1_value(c, group):
    if group["runtime"] == "meter":
        lo, hi = layout.GAUGE_SWEEP
        return (layout.GAUGE_STAGE1_ANGLE - lo) / (hi - lo)
    if c["id"] == "noise_type":
        return 0.0
    if c["kind"] == "toggle":
        return 0.5
    if c["kind"] == "button":
        return 0.0
    return artwork.shown_value(c)


def ring_mask(h, w, width):
    m = np.zeros((h, w), bool)
    m[:width, :] = m[-width:, :] = True
    m[:, :width] = m[:, -width:] = True
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    raw, pack, out = args.raw, args.pack, args.out
    pack.mkdir(parents=True, exist_ok=True)
    (out / "audit").mkdir(parents=True, exist_ok=True)

    controls = {c["id"]: c for c in artwork.page_controls("main")}
    export = json.loads((raw / "export.json").read_text())
    groups = layout.groups(controls)
    missing = set(groups) - set(export["groups"])
    assert not missing, f"export.json is missing sprite groups {missing}"
    backdrop = load(raw / "backdrop.png")
    truth = load(raw / "truth.png")
    fh, fw = backdrop.shape[:2]
    assert (fw, fh) == (layout.FACE_W, layout.FACE_H)

    # The cloth modulation leads are a live layer over the bare face, matted like a sprite.
    leads = load(raw / "leads.png")
    lead_cover = load(raw / "leads-hold.png", "RGBA")[..., 3] / 255.0
    lead_colour, lead_alpha = matte(leads, backdrop, lead_cover, 24 * layout.K)
    ys, xs = np.nonzero(lead_alpha > 0)
    lx0, ly0, lx1, ly1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    lead_rgba = straight_rgba(lead_colour[ly0:ly1, lx0:lx1], lead_alpha[ly0:ly1, lx0:lx1])
    Image.fromarray(lead_rgba, "RGBA").save(pack / "modulation-leads.png", optimize=True)
    cables = [{"id": "modulation_leads", "file": "modulation-leads.png",
               "origin": [int(lx0), int(ly0)]}]
    lead_c, lead_a = premultiplied(lead_rgba)
    base_face = backdrop.copy()
    composite(base_face, lead_c, lead_a, int(lx0), int(ly0))
    on_lead = lead_cover > 0.5
    cable_absent = float(np.abs(backdrop[on_lead] - leads[on_lead]).mean())

    sprites, frames_px, atlas_stats = {}, {}, {}
    for key, group in groups.items():
        meta = export["groups"][key]
        w, h = group["cell"]
        anchor = meta["anchor"]
        folder = raw / "sprites" / key
        back = load(folder / "back.png")
        n = len(group["frames"])
        cols = 7 if n == 49 else 13 if n == 65 else n
        rows = -(-n // cols)
        atlas = np.zeros((rows * h, cols * w, 4), np.uint8)
        pad = layout.ROTARY_PAD if group["kind"] in layout.RADIUS else (
            layout.SWITCH_PAD if "switch" in group["kind"] else layout.BUTTON_PAD)
        reach = pad * layout.K
        cells, raw_border = [], 0
        for i in range(n):
            full = load(folder / f"{i:02d}-full.png")
            if group["runtime"] == "meter":
                colour, alpha = disc(full, anchor, layout.GAUGE_DISC * layout.K)
            else:
                cover = load(folder / f"{i:02d}-hold.png", "RGBA")[..., 3] / 255.0
                ring = ring_mask(h, w, 1)
                raw_s = np.clip(1 - luma(full) / np.maximum(luma(back), 1), 0, 1)
                raw_border = max(raw_border, int(round(255 * max(cover[ring].max(),
                                                                  raw_s[ring].max()))))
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
        spec = {"file": name, "kind": group["runtime"], "cell_w": w, "cell_h": h,
                "anchor": [round(anchor[0], 3), round(anchor[1], 3)],
                "cols": cols, "rows": rows, "frames": n}
        rep = controls[group["rep"]]
        if group["kind"] in layout.RADIUS:
            spec["body_r"] = round((layout.RADIUS[group["kind"]] + 1.5) * layout.K, 2)
        elif group["runtime"] == "meter":
            spec["body_r"] = round(layout.GAUGE_DISC * layout.K, 2)
        else:
            sw, sh = layout.size(rep)
            spec["body_w"], spec["body_h"] = round(sw * layout.K, 2), round(sh * layout.K, 2)
        if group["base_angle"] is not None:
            spec["angles_deg"] = [round(a, 3) for a in group["frames"]]
        sprites[key] = spec
        atlas_stats[key] = {"file": name, "frames": n, "cell": [w, h], "rep": group["rep"],
                            "members": group["members"], "raw_border_max": raw_border,
                            "calibrated_border_max": border_max,
                            "max_alpha": int(max(c[..., 3].max() for c in cells)),
                            "size_bytes": (pack / name).stat().st_size}
        print(f"{key}: {n} frames, border {raw_border} -> {border_max}", flush=True)

    # Place every control, calibrate its light against the unified render, composite the face.
    member_group = {m: k for k, g in groups.items() for m in g["members"]}
    placed, gains = [], {}
    for cid, key in sorted(member_group.items()):
        c, g, spec = controls[cid], groups[key], sprites[key]
        px, py = layout.to_px(*c["pos"])
        x0 = int(round(px - spec["anchor"][0]))
        y0 = int(round(py - spec["anchor"][1]))
        value = stage1_value(c, g)
        colour, alpha = premultiplied(frames_px[key][frame_for(g, value)])
        body = alpha > 0.98
        trial = base_face.copy()
        composite(trial, colour, alpha, x0, y0)
        ys, xs = np.nonzero(body)
        ys, xs = ys + y0, xs + x0
        keep = (ys >= 0) & (ys < fh) & (xs >= 0) & (xs < fw)
        gain = 1.0
        if cid != g["rep"] and keep.sum() > 50:
            t = luma(truth[ys[keep], xs[keep]]).mean()
            m = luma(trial[ys[keep], xs[keep]]).mean()
            gain = float(np.clip(t / max(m, 1.0), 0.85, 1.15))
        gains[cid] = round(gain, 4)
        placed.append((cid, key, x0, y0, value, colour, alpha, px, py))

    face = base_face.copy()
    alpha_cover = np.zeros((fh, fw))
    for cid, key, x0, y0, value, colour, alpha, *_ in placed:
        composite(face, colour, alpha, x0, y0, gains[cid])
        h, w = alpha.shape
        ys0, xs0 = max(y0, 0), max(x0, 0)
        sub = alpha[ys0 - y0:min(y0 + h, fh) - y0, xs0 - x0:min(x0 + w, fw) - x0]
        alpha_cover[ys0:ys0 + sub.shape[0], xs0:xs0 + sub.shape[1]] = np.maximum(
            alpha_cover[ys0:ys0 + sub.shape[0], xs0:xs0 + sub.shape[1]], sub)
    face8 = np.clip(np.round(face), 0, 255)
    diff = np.abs(face8 - truth).mean(axis=2)

    seams, worst = {}, 0.0
    cells_mask = np.zeros((fh, fw), bool)
    for cid, key, x0, y0, value, colour, alpha, px, py in placed:
        h, w = alpha.shape
        ring = np.zeros((fh, fw), bool)
        x1, y1 = min(x0 + w, fw), min(y0 + h, fh)
        xa, ya = max(x0, 0), max(y0, 0)
        ring[ya:y1, xa:x1] = True
        ring[ya + SEAM_RING:y1 - SEAM_RING, xa + SEAM_RING:x1 - SEAM_RING] = False
        cells_mask[ya:y1, xa:x1] = True
        body = np.zeros((fh, fw), bool)
        sub = alpha[ya - y0:y1 - y0, xa - x0:x1 - x0] > 0.98
        body[ya:y1, xa:x1] = sub
        halo = np.zeros((fh, fw), bool)
        hs = (alpha[ya - y0:y1 - y0, xa - x0:x1 - x0] > 0.02) & ~sub
        halo[ya:y1, xa:x1] = hs
        absent = np.abs(backdrop[body] - truth[body]).mean() if body.any() else 0.0
        entry = {"sprite": key, "frame": frame_for(groups[key], value), "pos_px": [round(px, 2), round(py, 2)],
                 "light_gain": gains[cid], "seam_ring_delta_srgb": round(float(diff[ring].mean()), 3),
                 "seam_ring_p95_srgb": round(float(np.percentile(diff[ring], 95)), 3),
                 "halo_delta_srgb": round(float(diff[halo].mean()), 3) if halo.any() else 0.0,
                 "body_delta_srgb": round(float(diff[body].mean()), 3) if body.any() else 0.0,
                 "backdrop_vs_truth_body_srgb": round(float(absent), 2)}
        seams[cid] = entry
        worst = max(worst, entry["seam_ring_delta_srgb"])

    def stats(mask):
        d = diff[mask]
        return {"pixels": int(mask.sum()), "mae_srgb": round(float(d.mean()), 3),
                "p95_srgb": round(float(np.percentile(d, 95)), 3),
                "p99_srgb": round(float(np.percentile(d, 99)), 3)}

    # Static purity: the face must carry no moving control, lit lamp or live text.
    baked = [cid for cid, e in seams.items() if e["backdrop_vs_truth_body_srgb"] < 6.0
             and groups[e["sprite"]]["runtime"] != "meter"]
    lamp = controls["power_lamp"]
    lx, ly = layout.to_px(*lamp["pos"])
    jr = int(18 * layout.K)
    jewel = backdrop[int(ly) - jr:int(ly) + jr, int(lx) - jr:int(lx) + jr]
    amber_text = 0
    displays = {}
    for cid in ("rail.name", "standalone.tempo"):
        gw, gh = artwork.display_glass_size(controls[cid])
        cx, cy = controls[cid]["pos"]
        x0, y0 = layout.to_px(cx - gw / 2, cy - gh / 2)
        x1, y1 = layout.to_px(cx + gw / 2, cy + gh / 2)
        # Inside the glass only: its brass bezel is amber too.
        box = backdrop[int(y0) + 5:int(y1) - 5, int(x0) + 5:int(x1) - 5]
        lit = int(((box[..., 0] > 150) & (box[..., 0] - box[..., 2] > 80)).sum())
        amber_text += lit
        displays[cid] = {"rect_px": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                         "glass_u": [gw, gh],
                         "amber_pixels_in_backdrop": lit}
    lamp_luma = round(float(luma(jewel).mean()), 2)
    purity = {"moving_controls_baked": len(baked), "baked_controls": baked,
              "cables_baked": int(cable_absent < 6.0),
              "backdrop_vs_leads_on_cable_srgb": round(cable_absent, 2),
              "unlit_power_jewel_mean_luma": lamp_luma,
              "display_amber_pixels": amber_text, "displays": displays,
              "min_backdrop_vs_truth_body_srgb": round(min(
                  e["backdrop_vs_truth_body_srgb"] for e in seams.values()
                  if groups[e["sprite"]]["runtime"] != "meter"), 2)}

    total_frames = sum(len(g["frames"]) for g in groups.values())
    audit = {
        "theme": "ca72-pneumatic-works",
        "method": "composite(face-3d + calibrated sprites at Stage 1 poses) vs unified Cycles truth.png;"
                  f" seam = mean |delta| over the {SEAM_RING}-px ring inside each sprite cell",
        "seam_limit_srgb": SEAM_LIMIT,
        "max_seam_ring_delta_srgb": round(worst, 3),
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
    assert purity["display_amber_pixels"] == 0, displays
    assert purity["cables_baked"] == 0, cable_absent

    lamp_spec = {"id": "power", "name": "POWER", "pos": [round(lx, 2), round(ly, 2)],
                 "dome_r": round(25 * .74 * layout.K, 2), "bezel_outer_r": round(25 * layout.K, 2),
                 "color_srgb": [243, 140, 52], "core_srgb": [255, 226, 170], "faceted": False,
                 "default_drive": 0.8}
    qx, qy = layout.to_px(*controls["quality_indicator"]["pos"])
    manifest_controls = []
    for cid, key, x0, y0, value, colour, alpha, px, py in placed:
        c, g, spec = controls[cid], groups[sprites and member_group[cid]], sprites[member_group[cid]]
        entry = {"param": c["param"][0] if c["param"] else cid, "label": c["label"],
                 "pos": [round(px, 2), round(py, 2)], "default": round(float(value), 4),
                 "kind": g["runtime"], "sprite": key, "light_gain": gains[cid]}
        if g["runtime"] in {"knob", "selector", "toggle", "meter"}:
            r = layout.RADIUS.get(c["kind"], 54)
            entry["hit_r"] = 0.0 if g["runtime"] == "meter" else round((r + 8) * layout.K, 2)
        else:
            sw, sh = layout.size(c)
            entry["hit_w"], entry["hit_h"] = round(sw * layout.K, 2), round(sh * layout.K, 2)
        if g["runtime"] == "selector":
            entry["steps"] = len(g["frames"])
        if g["runtime"] == "meter":
            entry["steps"] = len(g["frames"])
        manifest_controls.append(entry)
    order = {cid: i for i, cid in enumerate(controls)}
    manifest_controls.sort(key=lambda e: order.get(next(
        cid for cid, *_ in placed if (controls[cid]["param"][0] if controls[cid]["param"] else cid)
        == e["param"]), 0))
    manifest = {
        "format": "ca72-3d-sprite-pack-v1",
        "projection": "flat-orthographic-0deg",
        "use_quality_sprite": True,
        "studio_light_x": [1.0, 1.0],
        "face": {"file": "face-3d.png", "w": fw, "h": fh,
                 "px_per_m": round(layout.K / 0.00027, 3), "px_per_unit": round(layout.K, 6),
                 "faceplate_rect_px": [0.0, 0.0, float(fw), float(fh)]},
        "sprites": sprites,
        "controls": manifest_controls,
        "lamps": [lamp_spec],
        "quality_opening": [round(qx, 2), round(qy, 2)],
        "cables": cables,
    }

    classes = layout.classify(controls)
    stage2 = {
        "format": "ca72-pneumatic-works-stage2-v1", "theme": "pneumatic-works",
        "projection": "flat-orthographic-0deg", "width_px": fw, "height_px": fh,
        "design_units": [layout.WIDTH, layout.HEIGHT], "px_per_unit": round(layout.K, 6),
        "total_controls": len(controls), "sprite_controls": len(member_group),
        "backdrops": {"main": {"file": "face-3d.png", "w": fw, "h": fh, "moving_controls_baked": 0,
                               "lit_lamps_baked": 0, "dynamic_text_baked": 0,
                               "cables_baked": 0}},
        "cables": cables,
        "atlases": {k: {"file": s["file"], "frames": s["frames"], "rep": groups[k]["rep"],
                        "members": groups[k]["members"]} for k, s in sprites.items()},
        "displays": {cid: dict(d, text_kind="matrix", scale=4.0,
                               sample=("Init CA-72" if cid == "rail.name" else "120 BPM"))
                     for cid, d in displays.items()},
        "controls": [{"id": cid, "surface": c["surface"], "kind": c["kind"], "params": c["param"],
                      "class": classes[cid],
                      "asset": member_group.get(cid) or classes[cid] if classes[cid] != "static"
                      else "static_face",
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
    print(json.dumps({k: audit[k] for k in ("max_seam_ring_delta_srgb", "all_seams_within_limit",
                                            "atlas_count", "total_atlas_frames",
                                            "global_border_max_alpha")}))
    print(json.dumps(audit["metrics"]))
    print(json.dumps(purity))
    if worst > SEAM_LIMIT:
        bad = {k: v["seam_ring_delta_srgb"] for k, v in seams.items()
               if v["seam_ring_delta_srgb"] > SEAM_LIMIT}
        raise SystemExit(f"seams over {SEAM_LIMIT}: {bad}")


if __name__ == "__main__":
    main()
