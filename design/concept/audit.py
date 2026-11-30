#!/usr/bin/env python3
"""Check scene IDs, the native and stock frame registration, and surface proof sizes."""
import csv
from pathlib import Path
import sys
import tomllib

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
CONTROLS = tomllib.loads((ROOT/"design/controls.toml").read_text())["controls"]


def difference(a, b):
    return ImageStat.Stat(ImageChops.difference(a,b)).mean[0]


def sample(image, x, y, half):
    return image.crop((x-half,y-half,x+half+1,y+half+1))


def extent(image, point):
    width,height = image.size
    x,y = point
    return round(x*width/3108),round(y*height/1775)


def scene_and_pixels():
    scene = {}
    with (OUT/"checks/scene-elements.tsv").open() as report:
        for row in csv.DictReader(report,delimiter="\t"):
            assert row["id"] not in scene,row["id"]
            scene[row["id"]] = row
    assert len(scene)==len(CONTROLS)
    assert all(scene[e["id"]]["element"]==e["element"] for e in CONTROLS)
    hero = Image.open(OUT/"cycles-hero.png").convert("L")
    bare = Image.open(OUT/"cycles-face.png").convert("L")
    direct = Image.open(OUT/"cycles-default.png").convert("L")
    assert hero.size == bare.size == (3840,2193)
    assert direct.size == (1380,788)
    scaled = hero.resize(direct.size,Image.Resampling.LANCZOS)
    registration = []
    with (OUT/"checks/upper-pixels.tsv").open("w") as report:
        print("id\tphysical layer\tx4k\ty4k\tcentre mean delta\tdefault dx px\tdefault dy px",file=report)
        for entry in CONTROLS:
            if entry["surface"]!="upper":
                continue
            key = entry["id"]
            x,y = extent(hero,entry["pos"])
            delta = difference(sample(hero,x,y,7),sample(bare,x,y,7))
            if key=="phones":
                role="visible dormant fixture"
            elif key.endswith(("_timed","_shape_mod")):
                role="conditional study"
            elif entry["kind"]=="lamp":
                role="unlit fixture"
            else:
                role="physical hero"
                assert delta > 8,(key,delta)
            x1,y1 = extent(direct,entry["pos"])
            target = sample(scaled,x1,y1,14)
            rank = [(difference(target,sample(direct,x1+dx,y1+dy,14)),abs(dx)+abs(dy),dx,dy)
                    for dy in (-1,0,1) for dx in (-1,0,1)]
            _,_,dx,dy = min(rank)
            if role=="physical hero":
                registration.append((dx,dy))
            print(key,role,x,y,round(delta,2),dx,dy,sep="\t",file=report)
    assert len(registration) >= 40
    assert sum(abs(dx)+abs(dy) for dx,dy in registration) <= len(registration)//3
    physical = sum(e["concept layer"]=="mesh/physical" for e in scene.values())
    print(f"{physical} manifest elements resolve to physical scene objects; {len(scene)-physical} compositor entries.")
    print(f"{len(registration)} moving upper centres confirmed by native pixel delta, plus fixture and conditional proofs.")
    print(f"{sum((dx,dy)==(0,0) for dx,dy in registration)}/{len(registration)} tested centres align with zero integer-pixel shift at stock width.")
    with (OUT/"checks/lighting.tsv").open("w") as report:
        print("left x\tright x\ty\tleft luma\tright luma\tstep",file=report)
        for l,r,y in ((1505,1545,320),(2140,2180,319),(2535,2575,324)):
            a = ImageStat.Stat(sample(bare,*extent(bare,(l,y)),7)).median[0]
            b = ImageStat.Stat(sample(bare,*extent(bare,(r,y)),7)).median[0]
            print(l,r,y,a,b,round(b-a,2),sep="\t",file=report)
            assert abs(b-a)<=7,(l,r,y,a,b)


def dormant_phone_and_rib():
    phone = next(e for e in CONTROLS if e["id"]=="phones")
    x,y = phone["pos"]
    files = ("cycles-face.png","hero.png","hero-default.png",
             "plates/plugin.png","plates/keys.png","plates/compact.png",
             "default/plugin.png","default/keys.png","default/compact.png")
    with (OUT/"checks/fixture-and-rib.tsv").open("w") as report:
        print("proof\tfeature\tmetric",file=report)
        for name in files:
            with Image.open(OUT/name) as proof:
                lum = proof.convert("L")
            scale = lum.width/3108
            cx,cy = (round(v*scale) for v in (x,y))
            sample_size=round(33*scale)
            sigma = ImageStat.Stat(sample(lum,cx,cy,sample_size)).stddev[0]
            assert sigma>8,(name,"no visible jack",sigma)
            print(name,"PHONES luma sigma",round(sigma,2),sep="\t",file=report)
        with Image.open(OUT/"cycles-face.png") as proof:
            lum=proof.convert("L")
        for at in (1870,2360,2830):
            px,py=extent(lum,(at,123))
            band=[lum.getpixel((px,y)) for y in range(py-20,py+21)]
            thickness=sum(value>100 for value in band)
            assert thickness>=17,("output rib too thin",at,band)
            print("cycles-face.png",f"common nickel rib at x={at}, 4K pixels",thickness,
                  sep="\t",file=report)


def conditional_centres():
    bank = Image.open(OUT/"conditional-bank.png").convert("L")
    hero = Image.open(OUT/"cycles-hero.png").convert("L")
    left, top = extent(hero,(28,111))
    with (OUT/"checks/conditional-centres.tsv").open("w") as report:
        print("id\t4K x\t4K y\tdelta from hidden",file=report)
        for entry in CONTROLS:
            key = entry["id"]
            if entry["surface"]!="upper" or not key.endswith(("_timed","_shape_mod")):
                continue
            x,y = extent(hero,entry["pos"])
            delta = difference(sample(hero,x,y,6),sample(bank,x-left,y-top,6))
            assert delta>5,(key,delta)
            print(key,x,y,round(delta,2),sep="\t",file=report)


def surfaces_and_travel():
    native = {p.stem:p for p in (OUT/"plates").glob("*.png")}
    default = {p.stem:p for p in (OUT/"default").glob("*.png")}
    assert set(default)==set(native)
    with (OUT/"checks/plate-coverage.tsv").open() as report:
        rows = list(csv.DictReader(report,delimiter="\t"))
    assert len(rows)==len({e["surface"] for e in CONTROLS})==25
    for row in rows:
        assert sum(e["surface"]==row["surface"] for e in CONTROLS)==int(row["placement templates"])
        assert all(name in native for name in row["proof plate"].split("; "))
    for name,p in sorted(native.items()):
        with Image.open(p) as big, Image.open(default[name]) as small:
            assert big.width==3840 and small.width==1380
            assert small.height==round(big.height*1380/3840)
    with (OUT/"checks/travel.tsv").open("w") as report:
        print("part\tchanged pixels\tmean luma displacement",file=report)
        for part in ("switch","button","keys","panic","navigation"):
            before = Image.open(OUT/f"{part}-released.png").convert("L")
            after = Image.open(OUT/f"{part}-pressed.png").convert("L")
            delta = ImageChops.difference(before,after)
            count = sum(delta.histogram()[3:])
            assert count>25
            print(part,count,round(ImageStat.Stat(delta).mean[0],3),sep="\t",file=report)
            if part in {"button","panic"}:
                ratio=1380/3840
                size=tuple(round(v*ratio) for v in before.size)
                scaled = ImageChops.difference(*(im.resize(size,Image.Resampling.LANCZOS)
                                                 for im in (before,after)))
                changed=sum(scaled.histogram()[3:])
                assert changed>15
                print(part+" at 1380 scale",changed,round(ImageStat.Stat(scaled).mean[0],3),sep="\t",file=report)
    print(f"{len(native)} native/default plate pairs cover all 25 source surfaces.")
    print("Switch, button, natural/sharp keys, PANIC and navigation differ under identical framing.")


scene_and_pixels()
dormant_phone_and_rib()
conditional_centres()
surfaces_and_travel()
