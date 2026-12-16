"""Pack Cycles output into the panel's native PNG assets (Pillow)."""

from pathlib import Path
import os
import json
from PIL import Image

src = Path(os.environ["DRAWER_WORK"])
dst = Path("crates/ca72-panel/assets/drawers")
dst.mkdir(exist_ok=True)


def image(name):
    return Image.open(src / (name + ".png"))


def pack(img, name, colours=256):
    method = (
        Image.Quantize.LIBIMAGEQUANT
        if name.startswith(("bed", "pressed", "rollers"))
        else None
    )
    img.quantize(colours, method=method, dither=Image.Dither.NONE).save(
        dst / (name + ".png"), optimize=True
    )


# The 44-key window begins on C at the MIDI limits. All other octave
# shifts begin on F. Store only the pixels used by each key's silhouette.
for suffix in ("", "-c"):
    pack(image("bed" + suffix).convert("RGB"), "bed" + suffix, 256)
    down = image("naturals" + suffix).convert("RGB")
    sharps = image("sharps" + suffix).convert("RGB")
    slots = json.loads((src / f"slots{suffix}.json").read_text())
    assert len(slots) == 18
    for l, r in slots:
        bounds = (round((16 + l) * 1.25) - 1, 21, round((16 + r) * 1.25) + 1, 522)
        down.paste(sharps.crop(bounds), bounds)
    pack(down, "pressed" + suffix, 256)

for name in ("works", "brass", "marble", "ligne"):
    pack(image(name).convert("RGB"), name)
image("socket").save(dst / "socket.png", optimize=True)

# Occlude the cylinder behind the ends of the casting. Leave all four
# cell borders transparent, even at the two extremes of the throw.
rollers = Image.new("RGBA", (150 * 11, 340 * 3))
for i in range(33):
    im = image(f"roller-{i:02d}").convert("RGBA")
    im.paste((0, 0, 0, 0), (0, 0, 150, 9))
    im.paste((0, 0, 0, 0), (0, 331, 150, 340))
    assert im.width == 150 and im.height == 340
    l, t, r, b = im.getbbox()
    assert 0 < l < r < 150 and 0 < t < b < 340
    rollers.paste(im, (150 * (i % 11), 340 * (i // 11)))
pack(rollers, "rollers")

for name in ("works", "brass", "marble", "ligne"):
    for state in ("on", "off"):
        cell = f"{name}-{state}"
        pack(image(cell).convert("RGBA"), cell)
image("lens").save(dst / "lens.png", optimize=True)
mount = image("mount").convert("RGBA")
for y in range(mount.height):
    for x in range(mount.width):
        r = ((x - 110.5) ** 2 + (y - 110.5) ** 2) ** 0.5 / 1.5
        if r > 56:
            a = mount.getpixel((x, y))[3]
            falloff = max(0, 1 - (r - 56) / 17)
            mount.putpixel((x, y), (0, 0, 0, round(max(0, a - 12) * falloff * 0.8)))
mount.save(dst / "mount.png", optimize=True)
