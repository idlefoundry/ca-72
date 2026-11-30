#!/usr/bin/env python3
"""Check scale, alpha, visible fixtures and reproducible 1:1 crops for the vector plate set."""
import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageChops, ImageStat

from draw import BY_ID, WIDTH

NORMAL = (
    "hosted-default", "hosted-collapsed", "hosted-global", "hosted-lfo", "hosted-exp",
    "hosted-macro", "hosted-macro-lfo", "hosted-arp", "hosted-conditional", "hosted-held",
    "standalone-default", "standalone-collapsed", "standalone-fx", "standalone-fx-pins",
    "static-plate", "presets", "midi-map",
)
LEFT = {"glide_jack", "decay_jack"}
HIDDEN = {"hosted-collapsed", "hosted-macro", "hosted-macro-lfo",
          "standalone-collapsed", "presets", "midi-map"}


def pixels(rect, width):
    return tuple(round(v * width / WIDTH) for v in rect)


def mark(root, name, width, box, file):
    image_path = root / "proofs" / str(width) / f"{name}.png"
    with Image.open(image_path) as image:
        image.crop(pixels(box,width)).save(root/"crops"/file)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence",type=Path)
    root=parser.parse_args().evidence
    (root/"crops").mkdir(exist_ok=True)
    with (root/"checks/coverage.tsv").open() as file:
        coverage = {row["proof"]:row for row in csv.DictReader(file,delimiter="\t")}
    with (root/"checks/optical-gaps.tsv").open() as file:
        assert not list(csv.DictReader(file,delimiter="\t")), "neighboring captions too close"
    expected = set(BY_ID)
    covered = set.union(*(set(row["ids"].split(",")) for row in coverage.values()))
    assert expected==covered
    print("view\twidth\theight\tmean_RGB_delta_from_4K")
    for name,row in coverage.items():
        svg = ElementTree.parse(root/"proofs"/f"{name}.svg").getroot()
        groups = {it.get("data-control"):it for it in svg.iter() if it.get("data-control")}
        if name in NORMAL:
            assert set(groups)&LEFT == (set() if name in HIDDEN else LEFT), name
            for ident in set(groups)&LEFT:
                group = groups[ident]
                assert any(el.get("opacity")==".5" for el in group), ident
                assert "data-target" not in group.attrib
            if name=="hosted-default":
                assert not any(it.endswith(("_timed","_shape_mod")) for it in groups)
            if name=="hosted-conditional":
                assert sum(it.endswith(("_timed","_shape_mod")) for it in groups)==5
        if name=="static-plate":
            assert set(groups)==LEFT|{"phones"}
            assert not any(it.tag.endswith("image") for it in svg.iter())
        with Image.open(root/"proofs"/"3840"/f"{name}.png") as image:
            reference = image.convert("RGB")
        for width in (3840,1380,860):
            with Image.open(root/"proofs"/str(width)/f"{name}.png") as image:
                height = image.height
                assert image.size==(width,round(int(row["view_height"])*width/WIDTH))
                # Match the drawing scale on both axes and skip the raster edge.
                valid = (0,0,width,height-1)
                box = (0,0,3840,(height-1)*3840/width)
                scaled = reference.resize((width,height-1),Image.Resampling.LANCZOS,box)
                diff = ImageChops.difference(scaled,image.crop(valid).convert("RGB"))
                mean = sum(ImageStat.Stat(diff).mean)/3
                assert mean<4, (name,width,mean)
                print(f"{name}\t{width}\t{height}\t{mean:.3f}")
    # Compare default physical centres against a faceplate with no moving parts.
    for width in (1380,3840):
        with Image.open(root/"proofs"/str(width)/"hosted-default.png") as normal, \
             Image.open(root/"proofs"/str(width)/"static-plate.png") as bare:
            for label in ("osc1_range","cutoff","volume","main_output","pitch_wheel"):
                cx,cy = pixels(BY_ID[label]["pos"],width)
                assert normal.getpixel((cx,cy)) != bare.getpixel((cx,cy)), (width,label)
    for name,width,box,file in [
        ("hosted-default",3840,(460,108,1800,510),"source-4k.png"),
        ("hosted-default",1380,(460,108,1800,510),"source-default.png"),
        ("hosted-default",3840,(15,1041,368,1750),"passive-left-4k.png"),
        ("audio-midi-refresh-focus",3840,(378,1491,709,1608),"refresh-focus-4k.png"),
        ("ultra-notice-split-expanded",3840,(1945,155,2960,600),"ultra-4k.png"),
        ("hosted-held",3840,(1120,1100,1500,1745),"keys-held-4k.png"),
        ("hosted-default",3840,(1120,1100,1500,1745),"keys-released-4k.png"),
    ]:
        mark(root,name,width,box,file)
    print("All proof dimensions and raster scale comparisons passed. "
          "Passive jack and conditional IDs match the visible layers. Static plate carries no live assets.")


if __name__=="__main__":
    main()
