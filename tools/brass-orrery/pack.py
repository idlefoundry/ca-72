"""Assemble the orthographic passes. ORRERY_WORK must be a private render folder."""
import json
import math
import os
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageFilter

root = Path(__file__).resolve().parent
raw = Path(os.environ["ORRERY_WORK"])
dest = root.parents[1] / "crates/ca72-panel/assets/brass-orrery"
dest.mkdir(exist_ok=True)
spec = json.loads((root / "spec.json").read_text())
controls = spec["controls"]
cx, cy = controls["cutoff"]["pos"]
module = spec["mechanism"]["pitch_module"]
sun, pinion, annulus = spec["mechanism"]["teeth"]
assert annulus == sun + 2 * pinion
sprites = {}
gears = []
arms = []
parts = []


def pos(r, a):
    return [cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))]


def load(name):
    with Image.open(raw / (name + ".png")) as image:
        return image.convert("RGBA")


def save(name, image, cols=1, frames=1, angles=None, body=None):
    path = dest / (name + ".png")
    image.save(path, compress_level=7)
    if frames == 49:
        # Per material palette, no temporal variation from dithering.
        subprocess.run(["pngquant", "--force", "--speed", "3", "--nofs", "--output",
                        str(path), "256", "--", str(path)], check=True)
    rows = math.ceil(frames / cols)
    w, h = image.width // cols, image.height // rows
    with Image.open(path) as encoded:
        a = np.array(encoded.convert("RGBA"))[:, :, 3].reshape(rows, h, cols, w)
        assert not a[:, [0, -1], :, :].any() and not a[:, :, :, [0, -1]].any(), name
    sprites[name] = dict(file=path.name, cell=[w, h], anchor=[w / 2, h / 2],
                         frames=frames, cols=cols, rows=rows, angles=angles, body=body)


def clean_shadow(image, body):
    buf = np.array(image)
    y, x = np.indices(buf.shape[:2]) + 0.5
    x -= image.width / 2
    y -= image.height / 2
    r = np.hypot(x, y)
    d = (0.60*x + 0.80*y) / r
    ease = np.clip((d + 1) / 2, 0, 1)
    gain = 0.20 + 0.32 * (ease * ease * (3 - 2 * ease)) ** 1.55
    t = np.clip((image.width / 2 - 4 - r) / (image.width / 2 - 4 - body), 0, 1)
    a = buf[:, :, 3].astype(float)
    shadow = (r > body) & (a < 245)
    buf[shadow, 3] = (np.maximum(0, a - 18) * gain * t*t*(3-2*t))[shadow]
    buf[shadow, :3] = 0
    return Image.fromarray(buf)


def atlas(name, cols, angles, body=None):
    w, h = load(name + ".0").size
    out = Image.new("RGBA", (w * cols, h * math.ceil(len(angles) / cols)))
    for i in range(len(angles)):
        key = f"{name}.{i}"
        cell = load(key)
        if body:
            cell = clean_shadow(cell, body)
        if name == "wheel":
            # The board occludes the cylinder beyond the slot.
            cell = cell.crop((0, 16, w, h-16))
        out.paste(cell, ((i % cols) * w, (i // cols) * h + (16 if name == "wheel" else 0)))
    save(name, out, cols, len(angles), angles, body)
    for i in range(len(angles)):
        (raw / f"{name}.{i}.png").unlink()


for key, c in controls.items():
    if c["kind"] in ("socket", "tooltip", "badge"):
        continue
    part = dict(id=key, kind=c["kind"], param=c.get("param", ""), pos=c["pos"], size=c["size"])
    if "detents" in c:
        part["legends"] = [d["pos"] for d in c["detents"]]
    parts.append(part)


# A console rebuild reuses the upper cabinet, case and movement at native
# resolution. The join lies in the unbroken lacquer between deck castings.
if os.environ.get("ONLY") == "console":
    path = dest / "manifest.json"
    manifest = json.loads(path.read_text())
    sprites = manifest["sprites"]
    atlas("key", 3, [18, 18, -18])
    manifest["controls"] = parts
    face = Image.open(dest / "face-4k.png").convert("RGB")
    face.paste(load("console").crop((115, 0, 3725, 245)), (115, 2040))
    face.save(dest / "face-4k.png", compress_level=8)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    raise SystemExit(0)


def gear(name, teeth, pivot, phase, direction, inner, mesh):
    save(name, load(name))
    gears.append(dict(sprite=name, pivot=pivot, teeth=teeth, pitch=teeth * module / 2,
                      phase=phase, sign=direction, inner=inner, meshes=mesh))


# 'phase' is the actual tooth centre of the rendered zero frame, clockwise from north.
gear("sun", sun, [cx, cy], 0, 1, 259, [])
gear("annulus", annulus, [cx, cy], 0, -1, 531, [])
for i, seed in enumerate(spec["mechanism"]["planet_angles"]):
    a = round(seed * (sun + annulus) / 360) * 360 / (sun + annulus)
    phase = a + 180 + 180 / pinion + a * sun / pinion
    gear(f"pinion-{i}", pinion, pos((sun + pinion) * module / 2, a), phase, -1, 0, ["sun", "annulus"])
for sign, name in [(-1, "index-left"), (1, "index-right")]:
    gear(name, 16, [cx + sign*578, 566], 8, sign, 0, [])
# Return the two front bridges above the running index wheels. End the
# overlays inside their cells, beyond the wheels' maximum tip radius.
for name in ["fork-left", "fork-right"]:
    bridge = load(name)
    image = Image.new("RGBA", bridge.size)
    image.paste(bridge.crop((4, 4, 204, 204)), (4, 4))
    save(name, image)
# Contact shadow of the bearing tracks. Diffuse the tooth detail out of the fixed bed.
bed = Image.new("L", (1200, 1200))
for g in gears[:8]:
    mask = load(g["sprite"]).getchannel("A")
    x, y = g["pivot"]
    bed.paste(mask, (round(x-cx+606-mask.width/2), round(y-cy+609-mask.height/2)), mask)
bed = bed.filter(ImageFilter.GaussianBlur(12))
shadow = Image.new("RGBA", bed.size)
shadow.putalpha(bed.point(lambda x: 0.72*x))
out = Image.new("RGBA", bed.size)
out.paste(shadow.crop((2, 2, 1198, 1198)), (2, 2))
save("bed", out)
for i, (a, r) in enumerate([(-32, 441), (88, 436), (211, 422)]):
    name = f"arm-{i}"
    arm = load(name)
    # A soft contact shadow stays behind the bridge, beneath the bearing lip.
    shade = Image.new("RGBA", arm.size)
    blur = arm.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda x: x*0.66)
    shade.putalpha(blur)
    save(name, Image.alpha_composite(shade, arm))
    arms.append(dict(sprite=name, pivot=[cx, cy], centre=pos(387, a),
                     phase=a, bearing=271, orbit=r, ratio=1))
for name in ["glass", "bezel", "stops", "power"]:
    save(name, load(name))
for name, body in [("crown", 147), ("pot", 89)]:
    atlas(name, 7, [i*6.25-150 for i in range(49)], body)
atlas("selector", 3, [-100, -60, -20, 20, 60, 100, 140], 77)
atlas("wheel", 7, [(i/48-0.5)*220 for i in range(49)])
atlas("key", 3, [18, 18, -18])
atlas("rocker", 2, [18, -18])
atlas("toggle", 3, [39, 0, -39])
face = load("face-4k").convert("RGB")
face.save(dest / "face-4k.png", compress_level=8)
manifest = dict(
    id="com.idlefoundry.ca72.brass-orrery",
    face=dict(file="face-4k.png", size=list(face.size)),
    origin=spec["origin"], module=module, gears=gears, arms=arms,
    layers=["face-4k", "bed", "gears", "forks", "stops", "bezel", "arms", "crown", "glass"],
    drive=dict(cutoff_sweep=272, drift_deg_s=2, frequency_deg_s=12, mod_deg_s=24,
               response_ms=55, orbit_per_sun=0.18),
    damage=[1320, 555, 2520, 1755], sprites=sprites, controls=parts,
)
(dest / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
print(sum(p.stat().st_size for p in dest.iterdir()), "bytes, all cell borders transparent")
