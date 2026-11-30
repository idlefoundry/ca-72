"""Pack registered Cycles poses without rebaking highlights or cast shadows."""

import csv
from math import ceil, floor
from pathlib import Path
import json
import sys
import tomllib

from PIL import Image, ImageDraw, ImageEnhance

out = Path(sys.argv[1])
root = Path(__file__).resolve().parents[2]
catalog = tomllib.loads((root / "design/controls.toml").read_text())["controls"]
source = json.loads((out / "tmp/hardware.json").read_text())
source.extend(dict(id=entry["element"], angles=[0,1], kind=entry["kind"],
                   pos=entry["pos"], hit=entry["hit"], elements=[entry["element"]])
              for entry in catalog if entry["surface"] == "keys" and entry["kind"] in {"white_key","black_key"})

scale = 3840/3108
manifest = dict(format="ca72-native-cycles", projection="front-orthographic",
                face=dict(file="face.png",w=3840,h=2193,px_per_m=3840/.680,px_per_unit=scale,
                          faceplate_rect_px=[0,0,3840,2193]),
                controls=[], lamps=[], sprites={})
with (out / "checks/sprite-states.tsv").open("w") as report:
    writer = csv.writer(report, delimiter=chr(9), lineterminator=chr(10))
    writer.writerow(("element","state","center_ink","nonzero_pixels","transparent_borders"))
    groups = {group: [] for group in ("hardware","white_key","black_key")}
    for entry in source:
        group = entry["kind"] if entry["kind"].endswith("_key") else "hardware"
        groups[group].append(entry)
    for group, entries in groups.items():
        frames = [Image.open(out / "tmp" / f"{group}-{i:02}.png").convert("RGBA")
                  for i in range(max(len(e["angles"]) for e in entries))]
        for entry in entries:
            ident, angles = entry["id"], entry["angles"]
            cx,cy = map(lambda v: v*scale,entry["pos"])
            l,t,r,b = [v*scale for v in entry["hit"]]
            if group == "hardware":
                # The exported body is inset in its source hit.
                clipped = (floor(l+2),floor(t+2),ceil(r-2),ceil(b-2))
            else:
                # Adjacent key ranges belong to separate white and black passes.
                # Height stays registered to the released key at all poses.
                clipped = (ceil(l),ceil(t),floor(r),floor(b))
            x,y = clipped[0]-2,clipped[1]-2
            w,h = clipped[2]-x+2,clipped[3]-y+2
            cols = min(6, len(angles))
            rows = ceil(len(angles)/cols)
            atlas = Image.new("RGBA",(w*cols,h*rows))
            combinations = set()
            for index, angle in enumerate(angles):
                cell = Image.new("RGBA",(w,h))
                cell.paste(frames[index].crop(clipped),(2,2))
                mask = cell.getchannel("A")
                occupied = mask.getbbox()
                assert occupied and all(2 <= coord <= side-2 for coord,side in
                     zip(occupied,(w,h,w,h))), (ident, index, occupied)
                center = mask.getpixel((round(cx-x),round(cy-y)))
                assert center > 0, (ident,index,"transparent control centre")
                writer.writerow((ident,angle,center,sum(mask.histogram()[1:]),True))
                combinations.add(cell.tobytes())
                atlas.paste(cell,((index%cols)*w,(index//cols)*h))
            assert len(combinations)==len(angles), (ident,"identical state images")
            filename = "sprites/"+ident.replace("/","-")+".png"
            file_path = out/"pack"/filename
            file_path.parent.mkdir(exist_ok=True)
            atlas.save(file_path)
            kind = "rocker" if entry["kind"] in {"button","switch","toggle"} else entry["kind"]
            manifest["sprites"][ident] = dict(file=filename,kind=kind,cell_w=w,cell_h=h,
                 anchor=[cx-x,cy-y],body_r=min(w,h)*.46,cols=cols,rows=rows,frames=len(angles),angles_deg=angles)
            manifest["controls"].append(dict(param=ident,label=ident,kind=kind,sprite=ident,pos=[cx,cy],
                                             hit_w=r-l,hit_h=b-t,steps=len(angles),default=.5))
# Skin slots reused by the production drawing code for the shared rail and source drawers.
materials = out / "pack/materials"
with Image.open(out/"pack/face.png") as face:
    face.crop((80,1890,160,2090)).save(materials/"face.png")
    face.crop((2150,20,3150,120)).save(materials/"walnut.png")
with Image.open(materials/"key.png") as source_key:
    cap = source_key.convert("RGBA")
    cap.save(materials/"tab.png")
    lit = ImageEnhance.Brightness(cap).enhance(1.025)
    drawer = ImageDraw.Draw(lit)
    x, y = lit.width//2, 8
    drawer.rounded_rectangle((x-16,y,x+16,y+5), radius=2,
                             fill="#935315", outline="#e99337")
    lit.save(materials/"tab-lit.png")
for ident, filenames in (("tune", ("knob", "knob-big")), ("filter_poles", ("pointer",))):
    spec = manifest["sprites"][ident]
    w,h = spec["cell_w"],spec["cell_h"]
    with Image.open(out/"pack"/spec["file"]) as atlas:
        # The first physical pose serves as the generic material's engraved pointer part.
        cap = atlas.crop((0,0,w,h))
        cap = cap.crop(cap.getchannel("A").getbbox())
        for filename in filenames:
            cap.save(materials/f"{filename}.png")

(out/"pack/manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(f"{len(manifest['controls'])} physical controls, {sum(s['frames'] for s in manifest['sprites'].values())} 4K poses")
