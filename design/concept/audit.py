#!/usr/bin/env python3
"""Check scene IDs, the native and stock frame registration, and surface proof sizes."""
import csv
import json
from math import hypot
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
        left,right,y = 570,2895,325
        a = ImageStat.Stat(sample(bare,*extent(bare,(left,y)),12)).median[0]
        b = ImageStat.Stat(sample(bare,*extent(bare,(right,y)),12)).median[0]
        print(left,right,y,a,b,b-a,sep="\t",file=report)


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


def clearance_at_both_sizes():
    geometry = json.loads((OUT/"checks/physical-clearance.json").read_text())
    captions = json.loads((OUT/"checks/caption-boxes.json").read_text())
    source = json.loads((OUT/"source-layout/footer-hits.json").read_text())
    controls = {e["id"]:e for e in CONTROLS}
    footer_titles = {
        "global": [(570,795),(1570,1775),(2620,2830)],
        "lfo": [(x-3,x+w+3) for x,_,w,_ in (bank["title"] for bank in source["lfo"])],
        "exp": [(1760,2020)],
    }
    with (OUT/"checks/neighbour-clearance.tsv").open("w") as report:
        print("width\tsurface\tstate\tprotected region\tneighbour\tgap_px\tminimum_px",file=report)

        def require(surface, state, name, neighbour, gap, minimum):
            print(width,surface,state,name,neighbour,round(gap,2),round(minimum,2),sep="\t",file=report)
            assert gap >= minimum, (width,surface,state,name,neighbour,gap,minimum)

        def from_drawing(rect):
            return tuple(round(v*width/3108) for v in rect)

        def closest(a,b):
            return hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))

        def text_clearance(surface,state,name,a,obstacles):
            for obstacle,b in obstacles.items():
                require(surface,state,name,obstacle,closest(a,b),(a[3]-a[1])/2)

        def rounded_well_margin(rect, well):
            l,t,r,b,radius = well
            x0,y0,x1,y1 = rect
            dx = max(l+radius-x0,x1-r+radius)
            dy = max(t+radius-y0,y1-b+radius)
            return radius-hypot(max(0,dx),max(0,dy))-min(max(dx,dy),0)

        for width in (3840,1380):
            factor = width/3840
            with Image.open(OUT/"static-print.png") as print_layer:
                ink = print_layer.getchannel("A").resize((width, round(2193*factor)),Image.Resampling.LANCZOS)
            caption_boxes = {group:{word:tuple(round(v*factor) for v in rect)
                                   for word,rect in rows if word not in {"ON","UNI"}}
                             for group,rows in captions.items()}
            bottom = from_drawing((geometry["lower_flat_edge"],))[0]
            top = from_drawing((geometry["upper_flat_edge"],))[0]
            fixtures = {key:from_drawing(rect) for key,rect in geometry["fixtures"].items()}
            for word in ("GLIDE","DECAY"):
                stem = word.lower()
                text_clearance("wheels","inactive",word,caption_boxes["left hand"][word],{
                    "passive socket":from_drawing(controls[stem+"_jack"]["hit"]),
                    "active rocker":from_drawing(controls[stem+"_on"]["hit"]),
                })
            for surface,states in geometry["states"].items():
                for state,parts in states.items():
                    body = {key:from_drawing(data["body"]) for key,data in parts.items()}
                    faces = {key:from_drawing(data["face"]) for key,data in parts.items()}
                    if surface == "upper":
                        label = caption_boxes["standalone upper"]["OVERLOAD"]
                        text_clearance(surface,state,"OVERLOAD",label,
                                       {key:rect for key,rect in body.items() if key!="overload"})
                        for word in ("NOISE","EXT IN"):
                            # The mixer versions are stamped on the two input caps.
                            a = caption_boxes["mixer caps"][word]
                            text_clearance(surface,state,word,a,{"overload lens":body["overload"]})
                        l,t,r,b = body["overload"]
                        search = round(48*factor)
                        left,top_ink = l-search,t-search
                        neighbours = ink.crop((left,top_ink,r+search,b+search))
                        cx,cy = (l+r)/2-left,(t+b)/2-top_ink
                        radius = max(r-l,b-t)/2
                        gap = min(hypot(x-cx,y-cy)-radius
                                  for y in range(neighbours.height) for x in range(neighbours.width)
                                  if neighbours.getpixel((x,y))>=96)
                        require(surface,state,"overload bezel","nearest print pixel",gap,10*factor)
                    if surface == "standalone":
                        for word,key in (("TYPING","typing"),("MIDI","midi"),("PANIC","panic")):
                            a = caption_boxes["transport"][word]
                            b = faces[f"standalone.{key}"]
                            gap = min(a[0]-b[0],b[2]-a[2])
                            require(surface,state,word,"cap side",gap,(a[3]-a[1])/2)
                            text_clearance(surface,state,word,a,
                                           {n:r for n,r in body.items() if n!=f"standalone.{key}"})
                        for key,rect in body.items():
                            require(surface,state,key,"rolled shoulder",rect[1]-top,3*factor)
                        for word in ("MIXER","FILTER"):
                            a = caption_boxes["standalone upper"][word]
                            text_clearance(surface,state,word,a,body)
                    if surface in {"global","lfo","macro","exp"}:
                        for key,rect in body.items():
                            hit = from_drawing(controls[key]["hit"])
                            require(surface,state,key,"lower edge below body and hit",bottom-max(hit[3],rect[3]),3*factor)
                            for name,fixture in fixtures.items():
                                require(surface,state,key,name,closest(hit,fixture),2*factor)
                    if surface == "lfo":
                        for n in range(1,5):
                            for part,word in (("on","ON"),("polarity","UNI")):
                                key = f"lfo{n}_{part}"
                                x,_ = from_drawing(controls[key]["pos"])
                                rect = min((box for label,box in captions[f"lfo {state}"] if label==word),
                                           key=lambda box:abs((box[0]+box[2])*factor/2-x))
                                l,t,r,b = (round(v*factor) for v in rect)
                                left,top_of_cap,right,bottom_of_cap = faces[key]
                                require(surface,state,key,"ink within its cap",
                                        min(l-left,t-top_of_cap,right-r,bottom_of_cap-b),2*factor)
                    if surface == "macro":
                        for key,data in parts.items():
                            if key.endswith(".name"):
                                margin = rounded_well_margin(data["body"],geometry["macro_well"])
                                require(surface,state,key,"flat well margin",margin*width/3108,4*width/3108)
                        proof_path = "plates/macro.png" if width == 3840 else "default/macro.png"
                        with Image.open(OUT/proof_path) as proof:
                            proof = proof.convert("L")
                        for n in (5,6):
                            name=f"macro{n}.jack"
                            screen=f"macro{n}.name"
                            l,t,r,b = caption_boxes["macro glass"][screen]
                            a,c,d,e = faces[screen]
                            require(surface,state,screen,"ink inside glass",min(l-a,t-c,d-r,e-b),2*factor)
                            require(surface,state,name,f"macro{n} crown",closest(body[name],body[f"macro{n}"]),2*factor)
                            hit = source["macro_jacks"][n-5]
                            assert controls[name]["pos"] == hit["centre"]
                            x,y = from_drawing(hit["centre"])
                            radius = from_drawing((hit["radius"],))[0]
                            region = sample(proof,x,y,radius)
                            assert ImageStat.Stat(region).stddev[0] > 20,(width,name,"no visible collar")
                            bore = ImageStat.Stat(sample(proof,x,y,max(1,round(3*factor)))).mean[0]
                            assert bore < 60,(width,name,"blocked bore",bore)
                    if surface not in footer_titles:
                        continue
                    with Image.open(OUT/"checks"/f"{surface}-footer-ink.png") as full:
                        mask = full.resize((width,round(full.height*factor)),Image.Resampling.LANCZOS)
                    mask = mask.point(lambda v:255 if v>=96 else 0)
                    footer_y = from_drawing((1698,))[0]
                    foot = mask.getbbox()
                    require(surface,state,"footer ink","phenolic return",bottom-(footer_y+foot[3]),6*factor)
                    for n,lr in enumerate(footer_titles[surface],1):
                        l,r = from_drawing(lr)
                        bounds = mask.crop((l,0,r,mask.height)).getbbox()
                        assert bounds, (surface,n)
                        a = (l+bounds[0],footer_y+bounds[1],l+bounds[2],footer_y+bounds[3])
                        require(surface,state,f"title {n}","phenolic return",bottom-a[3],(a[3]-a[1])/2)
                        text_clearance(surface,state,f"title {n}",a,body)
                        if surface == "lfo":
                            x,y,w,h = source["lfo"][n-1]["title"]
                            l,t,r,b = from_drawing((x,y,x+w,y+h))
                            assert l <= a[0] and t <= a[1] and a[2] <= r and a[3] <= b, (width,n,a)
                            for word,rect in captions[f"lfo {state}"]:
                                rect = tuple(round(v*factor) for v in rect)
                                if rect[2] >= from_drawing((lr[0]-135,))[0] and rect[0] <= from_drawing((lr[1]+135,))[0]:
                                    text_clearance(surface,state,f"title {n}",a,{word:rect})
    print("Footer ink, jack bores, fixtures, mixer and transport clearances pass at 3840 and 1380 px.")


scene_and_pixels()
dormant_phone_and_rib()
conditional_centres()
surfaces_and_travel()
clearance_at_both_sizes()
