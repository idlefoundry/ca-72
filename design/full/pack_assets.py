"""Pack the Streamline scene into registered native panel3d assets."""

import csv
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
PACK = OUT/"pack"
SCALE = 3840/3108


def pack_assets():
    sources = json.loads((OUT/"checks/hardware-poses.json").read_text())
    sprites, registered = {}, []
    atlas_folder = PACK/"sprites"
    atlas_folder.mkdir(exist_ok=True)
    manifest = dict(format="ca72-native-cycles",projection="front-orthographic",
                    face=dict(file="face.png",w=3840,h=2193,px_per_m=3840/.680,
                              px_per_unit=SCALE,faceplate_rect_px=[0,0,3840,2193]),
                    controls=registered,lamps=[],sprites=sprites)
    labels = {"osc1_on":"ON","osc2_on":"ON","osc3_on":"ON","noise_on":"NOISE","ext_on":"EXT IN"}
    font = ImageFont.truetype(str(ROOT/"third_party/urw-gothic/URWGothic-Demi.otf"),round(21*SCALE))

    with (OUT/"checks/sprite-states.tsv").open("w") as stream:
        writer = csv.writer(stream,delimiter="\t",lineterminator="\n")
        writer.writerow(("id","element","frame","angle","centre_alpha","transparent_edges","rgba_sha256"))
        for group in ("hardware","white_key","black_key"):
            items = [e for e in sources if e["group"]==group]
            lattice = []
            for item in items:
                ident = item["element"]
                x,y = (v*SCALE for v in item["pos"])
                l,t,r,b = (v*SCALE for v in item["hit"])
                crop = (floor(l+1),floor(t+1),ceil(r-1),ceil(b-1))
                w,h = crop[2]-crop[0]+4,crop[3]-crop[1]+4
                anchor = (x-crop[0]+2,y-crop[1]+2)
                angles = item["angles"]
                cols = min(7,len(angles))
                rows = ceil(len(angles)/cols)
                kind = "rocker" if item["kind"] in {"button","switch","toggle"} else item["kind"]
                file = "sprites/"+ident.replace("/","-")+".png"
                sprites[ident] = dict(file=file,kind=kind,cell_w=w,cell_h=h,
                                      anchor=anchor,body_r=min(w,h)*.42,cols=cols,
                                      rows=rows,frames=len(angles),angles_deg=angles)
                registered.append(dict(param=ident,label=item["label"],kind=kind,sprite=ident,
                                       pos=[x,y],hit_w=r-l,hit_h=b-t,steps=len(angles),default=.5))
                atlas = Image.new("RGBA",(w*cols,h*rows))
                lattice.append((item,atlas,crop,set()))
            for index in range(max(len(e["angles"]) for e in items)):
                with Image.open(OUT/f"tmp/{group}-{index:02}.png") as raw:
                    raw = raw.convert("RGBA")
                for item,atlas,crop,hashes in lattice:
                    angles = item["angles"]
                    if index>=len(angles):
                        continue
                    ident = item["element"]
                    spec = sprites[ident]
                    w,h,cols = spec["cell_w"],spec["cell_h"],spec["cols"]
                    cell = Image.new("RGBA",(w,h))
                    cell.paste(raw.crop(crop),(2,2))
                    if ident in labels:
                        ImageDraw.Draw(cell).text(tuple(spec["anchor"]),labels[ident],font=font,
                                                  fill="#f5e5c5",anchor="mm")
                    mask = cell.getchannel("A")
                    bounds = mask.getbbox()
                    assert bounds and 1<=bounds[0]<bounds[2]<w and 1<=bounds[1]<bounds[3]<h, (ident,index,bounds)
                    centre = mask.getpixel(tuple(round(v) for v in spec["anchor"]))
                    assert centre, (ident,index,"missing centre pixels")
                    digest = sha256(cell.tobytes()).hexdigest()
                    assert digest not in hashes, (ident,index,"duplicate pose")
                    hashes.add(digest)
                    writer.writerow((item["id"],ident,index,angles[index],centre,True,digest))
                    atlas.paste(cell,((index%cols)*w,(index//cols)*h))
            for item,atlas,_,_ in lattice:
                atlas.save(PACK/sprites[item["element"]]["file"],compress_level=5)

    with Image.open(OUT/"tmp/cabinet.png") as cabinet:
        background = cabinet.convert("RGBA")
    for mask,name in (("fixture-print.png","dial-backing.png"),("upper-print.png","face.png")):
        with Image.open(PACK/mask) as ink:
            face = Image.alpha_composite(background,ink.convert("RGBA"))
            face.save(PACK/name,compress_level=5)
    materials = PACK/"materials"
    face.crop((280,1329,335,1465)).save(materials/"face.png")
    face.crop((760,1164,1300,1199)).save(materials/"walnut.png")
    with Image.open(OUT/"cycles-hero.png") as cabinet:
        cabinet.crop(tuple(round(v*SCALE) for v in (1240,50,1450,85))).save(materials/"glass.png")
    with Image.open(OUT/"source-layout/lower-print.png") as source:
        height = 2193-round(925*SCALE)
        mask = source.getchannel("A").resize((3840,height),Image.Resampling.LANCZOS)
        mask.paste(0,(0,0,round(370*SCALE),height))
        mask.paste(0,(round(3080*SCALE),0,3840,height))
        mask.paste(0,(0,round((1750-925)*SCALE),3840,height))
        print_layer = Image.new("RGBA",mask.size,"#f5e5c5")
        print_layer.putalpha(mask)
        print_layer.save(materials/"global-print.png")
    with Image.open(materials/"key.png") as key:
        cap = key.convert("RGBA")
        cap.save(materials/"tab.png")
        draw = ImageDraw.Draw(cap)
        x,y = cap.width/2,cap.height*.73
        draw.rounded_rectangle((x-18,y,x+18,y+2),radius=1,fill="#ff8c3a")
        cap.save(materials/"tab-lit.png")
    for ident,names in (("tune",("knob","knob-big")),("filter_poles",("pointer",))):
        spec = sprites[ident]
        with Image.open(PACK/spec["file"]) as atlas:
            first = atlas.crop((0,0,spec["cell_w"],spec["cell_h"]))
            first = first.crop(first.getchannel("A").getbbox())
            for name in names:
                first.save(materials/f"{name}.png")
    (PACK/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"{len(registered)} physical registrations, {sum(s['frames'] for s in sprites.values())} signed frame digests")


pack_assets()
