"""Verify the recorded composition, raster dimensions, coverage and passive sockets."""
import argparse
import json
from pathlib import Path
import tomllib

from PIL import Image, ImageChops, ImageStat

from source import MANIFEST, source_geometry


def contains(box, x, y):
    l, t, r, b = box
    return l <= x < r and t <= y < b


def distance(a, b):
    return sum((left-right)**2 for left,right in zip(a,b))**.5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    folder = args.evidence
    drawings = json.loads((folder/"drawing-audit.json").read_text())
    manifest = {item["id"]: item for item in tomllib.loads(MANIFEST.read_text())["controls"]}
    seen = {part for view in drawings.values() for part in view["parts"]}
    assert seen == manifest.keys(), (manifest.keys()-seen, seen-manifest.keys())
    passive_ids = {"glide_jack", "decay_jack"}
    upper_keys = {key for key in manifest if key.startswith("osc") and
                  key.endswith(("_timed","_shape_mod"))}
    dims, passive, _ = source_geometry()

    for name,view in drawings.items():
        if view["short_gaps"]:
            raise ValueError(f"{name}: {view['short_gaps']}")
        parts = view["parts"]
        if name.startswith(("part-", "overlay-", "audio-midi-", "ultra-")):
            continue
        if "collapsed" in name or "macro" in name or "presets" in name:
            assert passive_ids.isdisjoint(parts), name
        else:
            assert passive_ids <= parts.keys(), name
        if "conditional-oscillators" in name:
            assert upper_keys <= parts.keys(), name
        else:
            assert upper_keys.isdisjoint(parts), name

        for item in passive:
            id = item["id"]
            if id not in parts:
                continue
            x,y = item["pos"]
            assert parts[id] == [x,y,item["hit"]], (name,id,parts[id])
            assert not any(contains(other[2],x,y) for key,other in parts.items() if key!=id), (name,id)
            for width in (3840,1380,860):
                with Image.open(folder/f"{name}-{width}.png").convert("RGB") as png:
                    scale = width / dims["W"]
                    centre = png.getpixel((round(x*scale), round(y*scale)))
                    plate = png.getpixel((round((x+32)*scale),round(y*scale)))
                    assert distance(centre,plate) > 30, (name,id,width,centre,plate)
            print(f"{name}: {id} drawn at {(x,y)}, no overlapping target, "
                  "centre/plate contrast verified at 3840, 1380 and 860 px")

    for name in ("hero", "keys", "standalone-lfo", "audio-midi-refresh-focus",
                 "audio-midi-devices-paged", "part-studies"):
        with Image.open(folder/f"{name}-3840.png").convert("RGB") as full:
            with Image.open(folder/f"{name}-1380.png").convert("RGB") as normal:
                scaled = full.resize(normal.size,Image.Resampling.LANCZOS)
                residual = max(ImageStat.Stat(ImageChops.difference(scaled,normal)).mean)
                assert residual < 3.0, (name,residual)
                print(f"{name}: {full.width}×{full.height} and {normal.width}×{normal.height}, "
                      f"scaled raster mean channel difference {residual:.3f}/255")

    print(f"Coverage: {len(seen)} manifest IDs in {len(drawings)} vector views, including reusable templates.")
    print(f"Optical spacing: {sum(v['caption_count'] for v in drawings.values())} visible serif "
          "caption instances measured from font outlines. Zero pairs under half a cap height.")
    print("The comparison checks vector rendering and placement. Native scene and interaction checks remain.")


if __name__ == "__main__":
    main()
