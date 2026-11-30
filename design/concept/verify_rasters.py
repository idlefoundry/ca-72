"""Measure matching vector placements and export 1:1 crops from the 3840 drawings."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

from draw import H, W


def position(point, width, height, units=H):
    return round(point[0] * width / W), round(point[1] * height / units)


def silhouette(img, point, half, match):
    """Return both edges of a feature segmented by its painted colour on a scanline."""
    width, height = img.size
    x, y = position(point, width, height)
    reach = round(half * width / W)
    pixels = [px for px in range(x-reach, x+reach+1) if match(*img.getpixel((px,y)))]
    if not pixels:
        raise ValueError(f"No feature pixels at {point} in {img.size}")
    return tuple(round((px+.5)*W/width,3) for px in (pixels[0],pixels[-1]))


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
    silver = lambda r,g,b: r > 77 and g > 85 and abs(r-b) < 25
    amber = lambda r,g,b: r > 133 and g > 54 and r > b*1.6
    blue = lambda r,g,b: b > 45 and b > r+14
    dark = lambda r,g,b: r < 84 and g < 90
    features = (
        ("cutoff milled hub", (2081,300), 29, silver),
        ("glide milled hub", (126,610), 29, silver),
        ("oscillator 2 milled hub", (820,503), 35, silver),
        ("mixer runner", (1490,181), 27, amber),
        ("quality opening rim", (3023,222), 56, silver),
        ("power paddle blue rim", (3023,702), 22, blue),
        ("C#4 between the white key stems", (1612,1330), 39, dark),
    )
    for name, point, half, match in features:
        edges = [silhouette(img,point,half,match) for img in imgs.values()]
        centers = [(left+right)/2 for left,right in edges]
        center_drift = max(abs(c-centers[0]) for c in centers[1:])
        edge_drift = max(abs(a-b) for other in edges[1:] for a,b in zip(edges[0],other))
        # Fractional pixels shift the threshold on the surface bevels and key gaps.
        if center_drift > 3.6 or edge_drift > 8:
            raise ValueError((name, edges, center_drift, edge_drift))
        lines.append(f"{name}\t{point}\t{edges[0]}\t{edges[1]}\t{edges[2]}\t{center_drift:.3f}\t{edge_drift:.3f}")
    (out/"checks"/"placement.tsv").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))
    for name, box in (
        ("mixer-and-return", (1120,142,1822,905)),
        ("filter-and-amplifier", (1816,135,2555,837)),
        ("output-and-quality", (2540,135,3093,872)),
        ("wheel-bay-inert-jacks", (37,1054,343,1460)),
    ):
        crop(imgs[3840], box).save(out/"crops"/f"{name}.png")
    travel = Image.open(out/"3840"/"key-travel.png").convert("RGB")
    box = (1410,1110,1698,1734)
    before, after = crop(imgs[3840], box), crop(travel, box)
    assert before.tobytes() != after.tobytes(), "key travel crops are identical"
    result = Image.new("RGB",(before.width*2+12,before.height+34),"#262b2b")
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
