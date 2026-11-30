"""Check CPU vector proof sizes, registration, ink spacing, and fixture travel."""
import argparse
import csv
from pathlib import Path
import re

from PIL import Image, ImageChops

from draw import SIZES, VIEWS, W


def svg_body(path):
    return re.sub(r' width="[0-9]+" height="[0-9]+"', "", path.read_text(), count=1)


def check(out):
    views = (*VIEWS, "parts-and-travel", "key-travel-released", "key-travel-depressed")
    with (out/"vector-geometry.tsv").open() as fp:
        entries = list(csv.DictReader(fp, delimiter="\t"))
    assert set(row["view"] for row in entries) == set(VIEWS)
    assert all(row["short_gaps"]=="0" for row in entries)
    ratio=min(float(row["minimum_gap_ratio"]) for row in entries)
    print(f"{len(entries)} screenshot views; minimum nearest ink gap {ratio:.3f} cap heights")
    for view in views:
        full = svg_body(out/"3840"/(view+".svg"))
        for width in SIZES:
            folder=out/str(width)
            assert full == svg_body(folder/(view+".svg")), (view, width, "placement differs")
            height = int(re.search(r'viewBox="0 0 3108 (\d+)"', full)[1])
            with Image.open(folder/(view+".png")) as image:
                assert image.size == (width,round(height*width/W)), (view,width,image.size)
                assert image.getbbox()
    print(f"{len(views)*len(SIZES)} direct vector raster sizes and identical view content across widths")

    # Test the actual raster on either side of the fixed top-header and toolbar seams.
    for width in SIZES:
        with Image.open(out/str(width)/"global.png") as image:
            x=round(55*width/W)
            for source_y,expected in ((905,"cream"),(940,"blue")):
                y=round(source_y*image.height/1775)
                r,g,b=image.getpixel((x,y))[:3]
                assert (r>b if expected=="cream" else b>r), (width,expected,r,g,b)
            x=round(1150*width/W)
            y=round(1515*image.height/1775)
            r,g,b=image.getpixel((x,y))[:3]
            assert r>b, (width,"panel ground")
        with Image.open(out/str(width)/"audio-focus.png") as image:
            x=round(435*width/W)
            top,bottom=(round(n*image.height/1775) for n in (1510,1585))
            # The button cap has the same blue direction from 4K down to compact.
            before=image.getpixel((x,top-4))[:3]
            inside=image.getpixel((x,(top+bottom)//2))[:3]
            after=image.getpixel((x,bottom+4))[:3]
            assert inside[2]>inside[0] and before[0]>before[2] and after[0]>after[2], (width,before,inside,after)
    print("Actual raster samples confirm face/rail registration and the Refresh button extent at all three widths.")

    with Image.open(out/"crops/key-travel-released.png") as released, Image.open(out/"crops/key-travel-depressed.png") as pressed:
        bbox=ImageChops.difference(released.convert("RGB"),pressed.convert("RGB")).getbbox()
        assert bbox and bbox[2]-bbox[0]>30 and bbox[3]-bbox[1]>50
        print(f"1:1 key travel changes the silhouette in crop bounds {bbox}.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("proof",type=Path)
    check(parser.parse_args().proof)
