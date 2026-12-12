"""Sample the delivered wheel silhouettes independently of the Rust compositor."""
from pathlib import Path
import json
import math
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2] / "crates/ca72-panel/assets/brass-orrery"
manifest = json.loads((root / "manifest.json").read_text())
sun, ring, *others = manifest["gears"]
alpha = {}


def sample(g, degrees, x, y):
    angle = math.radians(g["sign"] * degrees * sun["teeth"] / g["teeth"])
    c, s = math.cos(angle), math.sin(angle)
    dx, dy = x - g["pivot"][0], y - g["pivot"][1]
    pixels = alpha[g["sprite"]]
    mid = (len(pixels) - 1) / 2
    u = np.clip(mid + dx * c + dy * s, 0, len(pixels) - 1.01)
    v = np.clip(mid - dx * s + dy * c, 0, len(pixels) - 1.01)
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    row0 = (1 - fu) * pixels[j, i] + fu * pixels[j, i + 1]
    row1 = (1 - fu) * pixels[j + 1, i] + fu * pixels[j + 1, i + 1]
    return row0 * (1 - fv) + row1 * fv


for name, sprite in manifest["sprites"].items():
    with Image.open(root / sprite["file"]) as im:
        data = np.asarray(im.convert("RGBA"))[:, :, 3]
    w, h = sprite["cell"]
    cells = data.reshape(sprite["rows"], h, sprite["cols"], w)
    assert not cells[:, [0, -1], :, :].any() and not cells[:, :, :, [0, -1]].any(), name
    alpha[name] = data

print(f"{len(alpha)} sprite sheets, maximum cell border alpha 0")
# Cover the whole contact zone including the start and end of engagement.
# A fractional coverage fringe is expected at a subpixel clearance.
y, x = np.mgrid[-82:82, -16:16] + 0.5
angles = sorted(set(np.arange(0, 6.01, 0.125).tolist() + [15, 30, 45, 90, 180]))
worst = 0
for pinion in others[:6]:
    vx, vy = np.subtract(pinion["pivot"], sun["pivot"])
    d = math.hypot(vx, vy)
    for wheel in (sun, ring):
        X = sun["pivot"][0] + ((x + wheel["pitch"]) * vx - y * vy) / d
        Y = sun["pivot"][1] + ((x + wheel["pitch"]) * vy + y * vx) / d
        for angle in angles:
            a = sample(wheel, angle, X, Y)
            b = sample(pinion, angle, X, Y)
            assert a.max() > 240 and b.max() > 240
            worst = max(worst, np.minimum(a, b).max())
print(f"{12*len(angles)} contact patches, peak shared alpha {worst:.2f}/255")
assert worst < 127.5, "overlap between two solid tooth silhouettes"
