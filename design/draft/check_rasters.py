"""Compare flat raster elevations at three logical widths, using face-space landmarks."""
from collections import Counter
from pathlib import Path
import sys

from PIL import Image

from layout import COMPACT, FULL, W

LANDMARKS = {
    "left rail": (25, 500, "#858177"),
    "oscillator bay": (49, 431, "#242a2c"),
    "filter glass": (1534, 613, "#121c19"),
    "preset glass": (906, 980, "#111e1b"),
    "preset rail": (906, 1027, "#1c2224"),
}


def verify(path, width, height):
    expected = (width, round(width * height / W))
    with Image.open(path) as frame:
        assert frame.size == expected, (path, frame.size, expected)
        frame = frame.convert("RGB")
        scale = width / W
        y_offset = (frame.height - height * scale) / 2
        for label, (x, y, value) in LANDMARKS.items():
            col, row = round(x * scale), round(y * scale + y_offset)
            want = tuple(bytes.fromhex(value[1:]))
            swatch = frame.crop((col-1, row-1, col+2, row+2))
            actual, n = Counter(swatch.get_flattened_data()).most_common(1)[0]
            assert actual == want and n >= 5, (path.name, label, col, row, want, actual)
    print(f"{path.name}: {width} × {expected[1]}, {len(LANDMARKS)} landmarks align.")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for scheme in ("host", "standalone"):
        for view, width, height in (("default", 1380, FULL), ("default", 860, FULL),
                                    ("compact", 1380, COMPACT), ("compact", 860, COMPACT),
                                    ("default", 3840, FULL)):
            verify(folder / f"{scheme}-{view}-{width}.png", width, height)
    for width in (1380, 3840):
        with Image.open(folder / f"host-default-{width}.png") as frame:
            scale = width / W
            offset = (frame.height - FULL * scale) / 2
            x, y, right, bottom = (1220, 349, 1890, 674)
            frame.crop((round(x * scale), round(y * scale + offset),
                        round(right * scale), round(bottom * scale + offset))).save(
                            folder / f"crop-filter-{width}.png")
