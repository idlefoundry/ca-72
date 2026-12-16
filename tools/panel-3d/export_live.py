"""Bake the live editor layers. Both Rust exporters and the GLB builders use the
same --out directory. Run this script with --prepare (Pillow + NumPy), then
--render (Blender), then --pack (Pillow + NumPy), always with --out BUILD.
The upper pack must already have been exported to BUILD/vst-pack-raw.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_lower_4k import calibrate, export_size, prepare_textures, render, studio_anchor

WIDTH = 3840
STEPS = 49


def read(path):
    return json.loads(path.read_text())


def lower_spec(out, name):
    spec = read(out / f"{name}.json")
    # No disabled paddles, velocity lamps or wheels under the moving parts.
    spec["controls"] = [c for c in spec["controls"]
                        if c["kind"] not in ("rocker", "toggle", "wheel", "velocity")]
    # Clear the long RETRIGGER legend at both lettering sizes. These screws
    # sit inboard of the switch bezels and are not interactive.
    for control in spec["controls"]:
        if control["kind"] == "screw" and control["x"] == 206:
            control["x"] += 2.5
            control["w"] = 7.5
    return spec


def prepare(out):
    from PIL import Image
    from build_textures import build_faceplate_pbr
    from shutil import copyfile

    # Leave all adjustable legends to the editor, including timed scales,
    # large lettering, quiet ticks and the continuous waveform arcs.
    textures = out / "live-textures"
    textures.mkdir(exist_ok=True)
    for src in (out / "textures").glob("*.png"):
        if not src.name.startswith("panel_"):
            copyfile(src, textures / src.name)
    with Image.open(textures / "silkscreen_mask.png") as mask:
        size = mask.size
    Image.new("RGBA", size).save(textures / "silkscreen_mask.png")
    build_faceplate_pbr(textures)
    for name in ("lower", "page-keys", "page-presets"):
        prepare_textures(out, lower_spec(out, name), name, blank=name == "lower")


def wheel_frames(out, manifest):
    import bpy
    from lower_left import build_wheel, materials
    from studio_rig import make_ortho_cam, reset_scene, setup_studio_lights

    spec = read(out / "lower.json")
    unit = spec["scale_m_per_unit"]
    density, height = export_size(spec, WIDTH)
    ppm = density / unit
    scene, _ = reset_scene(40, transparent=True)
    setup_studio_lights(scene, studio_anchor(manifest, density, height, ppm))
    mats = materials()
    for entry in spec["controls"]:
        if entry["kind"] != "wheel":
            continue
        x, y = (entry["x"] - spec["width"] / 2) * unit, (spec["height"] / 2 - entry["y"]) * unit
        prior = set(bpy.data.objects)
        build_wheel(entry, unit, mats, (x, y, 0))
        parts = set(bpy.data.objects) - prior
        make_ortho_cam(scene, x, y, 128, 306, ppm)
        for i in range(STEPS):
            for obj in parts:
                if obj.location.z < 0:
                    obj.rotation_euler.x = math.radians((0.5 - i / (STEPS - 1)) * entry["span_deg"])
            scene.render.filepath = str(out / f"{entry['param']}-{i}.png")
            bpy.ops.render.render(write_still=True)


def bake(out):
    from export_pack_4k import PackExporter

    manifest = out / "vst-pack-raw/manifest.json"
    upper = PackExporter(out, WIDTH, 128, 48)
    upper.tex_dir = out / "live-textures"
    upper.out_dir = out / "live-raw"
    upper.out_dir.mkdir(exist_ok=True)
    upper.render_static_face()
    for name in ("lower", "page-keys", "page-presets"):
        render(out, lower_spec(out, name), WIDTH, 96, False, None, name, manifest)
    # The standalone inserts FX immediately after ARP. Shorten the preset
    # glass by one key pitch and move only the intervening key group.
    spec = lower_spec(out, "lower")
    buttons = {c["param"]: c for c in spec["controls"] if c["kind"] == "rail_key"}
    pitch = buttons["next"]["x"] - buttons["prev"]["x"]
    spec["controls"].append(dict(buttons["arp"], param="fx"))
    for key in buttons.values():
        if buttons["star"]["x"] < key["x"] <= buttons["arp"]["x"]:
            key["x"] -= pitch
    glass = next(c for c in spec["controls"] if c.get("param") == "preset_name")
    glass["x"] -= pitch / 2
    glass["w"] -= pitch
    if not (out / "standalone-textures").exists():
        (out / "standalone-textures").symlink_to("lower-textures", target_is_directory=True)
    render(out, spec, WIDTH, 96, False, None, "standalone", manifest)
    wheel_frames(out, manifest)


def pack(out):
    import numpy as np
    from PIL import Image
    from calibrate_shadows import calibrate_faceplate

    dst = out / "live"
    dst.mkdir(exist_ok=True)
    manifest = read(out / "vst-pack-raw/manifest.json")
    calibrate_faceplate(out / "live-raw/face-3d.png", out / "upper.png", manifest)
    spec = lower_spec(out, "lower")
    density, height = export_size(spec, WIDTH)
    x = round(spec["cheek_w"] * density)
    rail = round(spec["rail_h"] * density)
    # Keep the official hit map. Fit the side wood and folded metal return
    # into the side trim allowance, leaving every control at its true center.
    trim = round(spec["side_trim_w"] * density)

    def fit(src):
        w, h = src.size
        body = src.crop((x, 0, w - x, h))
        for start, end, at in [(0, x + trim, 0), (w - x - trim, w, body.width - trim)]:
            band = src.crop((start, 0, end, h)).resize((trim, h), Image.Resampling.LANCZOS)
            body.paste(band, (at, 0))
        return body

    join = round(manifest["face"]["faceplate_rect_px"][3])
    fit(Image.open(out / "upper.png").crop((0, 0, WIDTH, join))).save(dst / "upper.png")
    for name in ("lower", "page-keys", "page-presets"):
        calibrate(out, lower_spec(out, name), WIDTH, name)
    base = fit(Image.open(out / "lower-3d.png"))
    base.crop((0, rail, base.width, height)).save(dst / "global.png")
    for name, path in [("plugin", "lower-3d"), ("standalone", "standalone-raw")]:
        fit(Image.open(out / f"{path}.png").crop((0, 0, WIDTH, rail))).save(dst / f"{name}.png")
    Image.open(out / "lower-tab-lit.png").save(dst / "tab-lit.png")
    fit(Image.open(out / "page-presets-3d.png").crop((0, rail, WIDTH, height))).save(dst / "presets.png")
    box = tuple(round(a * density) for a in read(out / "page-keys.json")["bounds"])
    keys = fit(Image.open(out / "page-keys-3d.png")).crop(box)
    keys.save(dst / "keys.png")
    travel = out / "page-keys-travel"
    frames = read(travel / "frames.json")
    layout = []
    sheet = Image.new("RGBA", (keys.width, keys.height * 3))
    white = 0
    for note in sorted(frames, key=int):
        x0, y0, x1, y1 = frames[note]
        at = x0 - x - box[0], y0 - box[1]
        w, h = x1 - x0, y1 - y0
        # Separate overlapping white-key crops. Keep the difference only, so
        # playing a chord cannot paste an adjacent key back over its neighbor.
        pressed = np.array(Image.open(travel / f"{note}.png"))
        rect = (*at, at[0] + w, at[1] + h)
        delta = pressed[:, :, :3].astype(np.int16) - np.asarray(keys.crop(rect))
        changed = np.abs(delta).max(axis=2) >= 5
        pressed[~changed] = 0
        row = 2
        if h >= keys.height * 0.7:
            row = white % 2
            white += 1
        sheet.paste(Image.fromarray(pressed), (at[0], at[1] + row * keys.height))
        layout.append([*rect, row])
    sheet.save(dst / "travel.png")
    (dst / "travel.json").write_text(json.dumps(layout) + "\n")
    for kind in ("pitch", "mod"):
        atlas = Image.new("RGBA", (7 * 128, 7 * 306))
        for i in range(STEPS):
            with Image.open(out / f"{kind}_wheel-{i}.png") as frame:
                # Only the aperture shows the wheel. Occlude the back of the
                # cylinder beyond the rolled ends of the slot in every position.
                image = frame.convert("RGBA")
                image.paste((0, 0, 0, 0), (0, 0, 128, 3))
                image.paste((0, 0, 0, 0), (0, 303, 128, 306))
                atlas.paste(image, (i % 7 * 128, i // 7 * 306))
        atlas.save(dst / f"{kind}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    phase = parser.add_mutually_exclusive_group(required=True)
    for action in (prepare, bake, pack):
        phase.add_argument("--" + ("render" if action == bake else action.__name__),
                           dest="action", action="store_const", const=action)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    args.action(args.out.resolve())
