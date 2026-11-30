"""Measure matching vector placements and export 1:1 crops from the 3840 drawings."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

from draw import H, W


def position(point, width, height, units=H):
    return round(point[0] * width / W), round(point[1] * height / units)


def dark_runs(img, coord, half=34):
    """Find the hardware silhouette adjacent to the landmark center on the scanline."""
    width, height = img.size
    x, y = position(coord, width, height)
    span = round(half * width / W)

    def dark(px):
        r, g, b = img.getpixel((px,y))[:3]
        return (2*r+4*g+b)/7 < 113

    assert dark(x), (coord,img.size)
    left, right = x, x
    while left > max(0,x-span) and dark(left-1):
        left -= 1
    while right < min(width-1,x+span) and dark(right+1):
        right += 1
    return tuple(round(v*W/width,3) for v in (left,right))


def crop(img, box):
    a,b = position(box[:2], *img.size)
    c,d = position(box[2:], *img.size)
    return img.crop((a,b,c,d))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    out = parser.parse_args().output
    (out/"crops").mkdir(exist_ok=True)
    (out/"checks").mkdir(exist_ok=True)
    imgs = {width:Image.open(out/str(width)/"hero.png").convert("RGB")
            for width in (3840,1380,860)}
    lines = ["landmark\tunit center\t3840 silhouette\t1380 silhouette\t860 silhouette\tmax center drift units\tmax edge drift units"]
    for name, point, half in (("cutoff",(2081,300),64),("quality recess",(3023,222),59),
                              ("glide",(126,610),68),("power paddle",(3023,710),43),
                              ("osc 2 frequency",(820,503),67),("keyboard black",(1612,1330),34)):
        edges = [dark_runs(img,point,half) for img in imgs.values()]
        centers = [(left+right)/2 for left,right in edges]
        center_drift = max(abs(c-centers[0]) for c in centers[1:])
        edge_drift = max(abs(a-b) for other in edges[1:] for a,b in zip(edges[0],other))
        # A mask can change width under antialiasing, especially at a bevel with
        # two stacked dark colors. Placement follows the silhouette midpoint.
        assert center_drift < 2.6 and edge_drift < 7.3, (name,edges,center_drift,edge_drift)
        lines.append(f"{name}\t{point}\t{edges[0]}\t{edges[1]}\t{edges[2]}\t{center_drift:.3f}\t{edge_drift:.3f}")
    (out/"checks"/"placement.tsv").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))
    for name, box in (
        ("mixer-and-f-hole", (1140,229,1820,872)),
        ("filter-and-amplifier", (1816,135,2555,837)),
        ("output-and-quality", (2540,135,3093,872)),
        ("rail-seam-and-glass", (2080,901,3090,1140)),
    ):
        crop(imgs[3840], box).save(out/"crops"/f"{name}.png")
    travel = Image.open(out/"3840"/"key-travel.png").convert("RGB")
    box = (1410,1110,1698,1734)
    before, after = crop(imgs[3840], box), crop(travel, box)
    assert before.tobytes() != after.tobytes(), "key travel crops are identical"
    result = Image.new("RGB",(before.width*2+12,before.height+34),"#312018")
    result.paste(before,(0,34))
    result.paste(after,(before.width+12,34))
    label = ImageDraw.Draw(result)
    label.text((10,10),"RELEASED",fill="#f3d9ae")
    label.text((before.width+22,10),"B3 AND C#4 DEPRESSED",fill="#f3d9ae")
    result.save(out/"crops"/"released-and-depressed-keys.png")
    focus = Image.open(out/"3840"/"audio-focus.png").convert("RGB")
    crop(focus,(390,1465,705,1605)).save(out/"crops"/"refresh-focus.png")
    print("Six 1:1 crops saved. Travel comparison uses the same pixel rectangle in both frames.")


if __name__ == "__main__":
    main()
