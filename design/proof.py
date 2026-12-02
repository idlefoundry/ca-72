"""Draw layout proofs using the same centres, profiles and legends as the concept model."""
import argparse
from base64 import b64encode
from html import escape
from pathlib import Path

from artwork import (
    HEIGHT, SPEC, WIDTH, Legend, cap_label, dial_angle, dial_marks, display_glass_size,
    display_ink, hardware_size, knob_radius, legends, page_controls, polar, selector_legends,
)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path)
parser.add_argument("--page", default="main")
parser.add_argument("--assets", type=Path, help="Folder from pneumatic_reference")
args = parser.parse_args()
elements = []


def rect(x, y, w, h, fill, stroke="none", radius=0, weight=2):
    elements.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')


def circle(x, y, r, fill, stroke="none"):
    elements.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def run(points, stroke, width, dash="none"):
    points = " ".join(f"{x:g},{y:g}" for x, y in points)
    elements.append(f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dash}"/>')


def polygon(points, fill):
    points = " ".join(f"{x:g},{y:g}" for x, y in points)
    elements.append(f'<polygon points="{points}" fill="{fill}" stroke="#2a251c" stroke-width="2"/>')


def text(legend, fill="#f1dfb4"):
    font = "DejaVu Serif" if legend.title else "URW Gothic"
    size = legend.size if legend.title else legend.size * .86
    elements.append(f'<text x="{legend.x:g}" y="{legend.y + size * .34:g}" aria-label="{escape(legend.value)}" text-anchor="middle" font-family="{font}" font-size="{size:g}" font-weight="{400 if legend.title else 600}" fill="{fill}">{escape(legend.value)}</text>')


def pipework():
    for _, _, x in SPEC["stages"][:-1]:
        run([(x, 262), (x, 947)], "#555247", 2)
    run(SPEC["pipe"], "#b8996b", 26)
    for x in SPEC["flanges"]:
        rect(x - 11, 200, 22, 46, "#b8996b", "#201b15", 4)
        for y in (204, 242):
            circle(x, y, 3.5, "#34271d")
    for x in SPEC["flow_arrows"]:
        run([(x - 14, 215), (x, 223), (x - 14, 231)], "#241f16", 4)
    run(SPEC["mixer_feed"], "#a28c67", 13)
    for points in SPEC["mixer_branches"]:
        run(points, "#a28c67", 9)
        circle(*points[-1], 8, "#c3a578")
    for points in SPEC["modulation"]:
        run(points, "#a2a98c", 6, "4 5")
    for x,y,_ in SPEC["terminals"]:
        circle(x,y,11,"#937a53","#281f16")
        circle(x,y,5,"#221e16")
    run(SPEC["return"], "#b08a58", 12)
    run(SPEC["external_feed"], "#b08a58", 12)
    for x in (1380, 2210):
        run([(x + 13, 1011), (x, 1019), (x + 13, 1027)], "#211c14", 3.5)


def hardware(c):
    x,y = c["pos"]
    kind = c["kind"]
    l,t,r,b = c["hit"]
    w,h = hardware_size(c)
    if kind in {"knob","large_knob","selector"}:
        for start,end in dial_marks(c):
            run([start,end],"#d8c5a1",2.5)
        rad = c.get("radius",knob_radius(kind))
        circle(x,y,rad,"#95744b","#e1c598")
        circle(x,y,rad*.78,"#534332","#382c20")
        angle = dial_angle(c)
        run([polar(x,y,rad*.35,angle),polar(x,y,rad*.84,angle)],"#f0dfb8",5)
        if kind == "selector":
            for item in selector_legends(c):
                if isinstance(item,Legend):
                    text(item)
                else:
                    run(item,"#f1dfb4",2)
    elif kind in {"lamp","quality","jack","gauge","toggle"}:
        rad = min(w,h)*.43
        fill = "#dfa75d" if kind in {"lamp","quality"} else "#171a18"
        circle(x,y,rad,"#b79a66","#4f3b25")
        circle(x,y,rad*.78,fill)
        if c["id"]=="quality":
            for tick,(angle,word) in zip(dial_marks(c),((-60,"LO"),(0,"HI"),(60,"ULTRA"))):
                run(tick,"#f1dfb4",3)
                px,py=polar(x,y,106,angle)
                text(Legend(px,py,word,23))
        if kind == "gauge":
            circle(x,y,rad*.78,"#d9cfaa")
            run([(x,y),(x+rad*.37,y-rad*.35)],"#953d26",3)
    elif kind == "grip":
        for d in (-16,0,16):
            run([(x-10+d,y+16),(x+10+d,y-16)],"#191b19",5)
    elif kind == "white_key":
        polygon(c["polygon"],"#e0caa0")
    elif kind == "black_key":
        rect(l,t,w,h,"#24211b","#090909",3)
    else:
        fill = "#94724b" if kind in {"plate","tooltip"} else "#24251f"
        rect(l,t,w,h,fill,"#a18654",4)
        if kind == "wheel":
            for dy in range(-86,86,12):
                run([(x-w*.34,y+dy),(x+w*.34,y+dy)],"#706553",3)
        elif kind in {"switch","vertical_switch"}:
            rect(x-w*.32,y-h*.28,w*.64,h*.56,"#544636","#655644",3)
        elif args.assets and (ink := display_ink(c)):
            w, h = display_glass_size(c)
            png = (args.assets / "displays" / f'{c["id"]}.png').read_bytes()
            encoded = b64encode(png).decode("ascii")
            elements.append(f'<image x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" aria-label="{escape(ink[1])}" xlink:href="data:image/png;base64,{encoded}"/>')
        else:
            label = cap_label(c)
            if kind == "row":
                label = label.replace("_"," ")
            size = min(29,h*.65,w/(len(label)*.66+1))
            text(Legend(x,y,label,size,kind=="plate"),
                 "#201710" if kind in {"plate","tooltip"} else "#f1dfb4")


rect(0,0,WIDTH,HEIGHT,"#653e28",radius=26)
rect(31,34,WIDTH-62,HEIGHT-68,"#303331","#141715",15)
controls = list(page_controls(args.page))
if args.page == "main":
    run([(60,1070),(3378,1070)],"#8d7656",2)
    pipework()
for c in sorted(controls,key=lambda c: c["kind"]=="black_key"):
    hardware(c)
for label in legends(args.page,controls):
    text(label)
args.out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img">\n'
                    +"\n".join(elements)+"\n</svg>\n")
