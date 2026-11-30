#!/usr/bin/env python3
"""Check the two direct renders and collect native-scale, labelled part evidence."""
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from replay import ROOT, load


def main(out):
    def open_png(directory, name):
        return Image.open(out / directory / f"{name}.png").convert("RGB")

    matched = sorted(p.stem for p in (out/"native-4k").glob("*.png"))
    assert set(matched) == {p.stem for p in (out/"native-default").glob("*.png")}
    assert len(matched) == 9, matched
    print("view\t4K dimensions\tdefault dimensions\tmean channel difference (resampled comparison)")
    for name in matched:
        a,b = open_png("native-4k", name), open_png("native-default", name)
        height = 1041 if name.endswith("-compact") else 1775
        assert a.size == (3840, round(3840*height/3108)), name
        assert b.size == (1380, round(1380*height/3108)), name
        a_small = a.resize(b.size, Image.Resampling.LANCZOS)
        mean = sum(ImageStat.Stat(ImageChops.difference(a_small,b)).mean)/3
        print(name,a.size,b.size,round(mean,2),sep="\t")
        assert mean < 8.0, (name, mean)
        if name == "standalone-keys":
            comparison = Image.new("RGB",(b.width,b.height*2))
            comparison.paste(b,(0,0))
            comparison.paste(a_small,(0,b.height))
            comparison.save(out/"native-crops/placement-default-and-4k.png")

    manifest = {row["id"]:row for row in load(ROOT/"design/controls.toml")["controls"]}
    composite = open_png("plates-4k","keys")
    font = ImageFont.truetype(ROOT/"third_party/urw-gothic/URWGothic-Demi.otf",22)
    studies = [
        ("cutoff","Fluted continuously variable pot"),
        ("osc1_waveform","Detented waveform selector and stock glyphs"),
        ("osc1_on","Mixer rocker"),
        ("quality","Three-position QUALITY lever"),
        ("power","POWER lever"),
        ("power_lamp","Unlit amber lens"),
        ("quality_indicator","QUALITY opening and source HI art"),
        ("phones","Passive PHONES"),
        ("glide_jack","Passive GLIDE"),
        ("decay_jack","Passive DECAY"),
        ("velocity_jack","Active VELOCITY"),
        ("pitch_wheel","Pitch wheel and well"),
        ("rail.name","Amber dot-matrix preset window"),
        ("rail.keys","KEYS rail cap"),
        ("octave_up","Octave key and range window"),
        ("standalone.panic","Standalone PANIC cap"),
        ("standalone.tempo","Standalone TEMPO window"),
        ("resize_grip","Three-notch resize grip"),
    ]
    scale = 3840/3108
    cell_w,cell_h = 470,430
    columns = 3
    sheet = Image.new("RGB",(cell_w*columns,cell_h*((len(studies)+columns-1)//columns)),
                      "#151e27")
    labels = ImageDraw.Draw(sheet)
    for i,(key,label) in enumerate(studies):
        l,t,r,b = manifest[key]["hit"]
        if key == "rail.name":
            l,r = 835,1275
        if key == "octave_up":
            l -= 290
        bounds = (l-10,t-10,r+10,b+10)
        crop = composite.crop(tuple(max(0, round(v*scale)) for v in bounds))
        max_width = cell_w-20
        if crop.width > max_width:
            pad = (crop.width-max_width)//2
            crop = crop.crop((pad,0,pad+max_width,crop.height))
        assert crop.height <= cell_h-44, key
        x,y = (i%columns)*cell_w,(i//columns)*cell_h
        sheet.paste(crop,(x+(cell_w-crop.width)//2,y+8))
        labels.text((x+cell_w//2,y+cell_h-25),label,anchor="mm",font=font,fill="#f2e4ca")
    sheet.save(out/"native-crops/part-study.png")

    for family in ("key","rocker"):
        released = open_png("native-crops",f"{family}-travel-released")
        pressed = open_png("native-crops",f"{family}-travel-depressed")
        assert released.size == pressed.size
        box = ImageChops.difference(released,pressed).getbbox()
        assert box, family
        a,b = released.size
        strip = Image.new("RGB",(2*a+26,b+46),"#151e27")
        draw = ImageDraw.Draw(strip)
        for i,(photo,label) in enumerate([(released,"Released"),(pressed,"Depressed")]):
            x = i*(a+26)
            strip.paste(photo,(x,0))
            draw.text((x+a/2,b+23),label,anchor="mm",font=font,fill="#f2e4ca")
        strip.save(out/f"native-crops/{family}-travel-study.png")
    frames = [open_png("native-crops", f"quality-lever-{mode}") for mode in ("lo","hi","ultra")]
    a,b = frames[0].size
    lever = Image.new("RGB",(3*a+52,b+46),"#151e27")
    draw = ImageDraw.Draw(lever)
    for i,(photo,label) in enumerate(zip(frames,("LO","HI","ULTRA"),strict=True)):
        x = i*(a+26)
        lever.paste(photo,(x,0))
        draw.text((x+a/2,b+23),label,anchor="mm",font=font,fill="#f2e4ca")
    lever.save(out/"native-crops/quality-lever-study.png")
    print(f"{len(studies)} labelled same-rig crops, native key and rocker travel preserved")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
