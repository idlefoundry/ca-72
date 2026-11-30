"""Modal evidence using captured source SVG and geometry shared by pointer and keyboard paths."""
import json
from xml.etree import ElementTree

from draw import BAY, BY_ID, COPPER, HEIGHT, INK, MINT, SURFACE, WIDTH, button, move, panel_window, path, rect

SETTINGS = "standalone_settings."
FOCUS = ("output_device", "output_channels", "external_input", "input_channels", "sample_rate",
         "buffer_size", "midi_inputs", "midi_channel", "tempo", "refresh", "cancel", "apply_done")


def source_layer(plate, root, name):
    original = (root/"native-dialog"/f"{name}.svg").read_text()
    source = original.split(">",1)[1].rsplit("</svg>",1)[0]
    for original, themed in (("#1f2228","#32483b"), ("#15171b","#182e28"),
                             ("#3a3022","#556956"), ("#4a4640","#8c765f"),
                             ("#a6a5a1","#c2cfb9"), ("#f0a030",COPPER)):
        source = source.replace(original,themed)
    if name=="refresh-focus":
        source = refresh_focus(source)
    plate.add(f'<g data-source-svg="{name}">{source}</g>')
    plate.obscure_captions((360,155,2740,1635))
    plate.ids.update(SETTINGS+k for k in (*FOCUS,"audio_backend","status"))
    if name in {"apply-error","realtime-and-issue","realtime-warning"}:
        plate.ids.add(SETTINGS+"error")
    if name=="tempo-list":
        plate.ids.update(SETTINGS+k for k in ("menu_choice","menu_previous","menu_next"))


def ultra_notice(plate,root,split,compact):
    source = json.loads((root/"source-layout/ultra-stock.json").read_text())
    key = "compact_hit" if compact else "expanded_hit"
    hit = source[key]
    assert hit == [0,0,WIDTH,BAY if compact else HEIGHT]
    note = source["notes"][int(split)]
    x,y = note["origin"]
    w,h = note["extent"]
    size = note["text_size"]
    bounds = (x-w/2,y,x+w/2,y+h)
    plate.obscure_captions(bounds)
    mark = rect(*bounds,"#233b31",COPPER,9)
    for i,line in enumerate(note["lines"]):
        fill = COPPER if i==0 else MINT if i>=len(note["lines"])-2 else INK
        mark += plate.caption(x,y+(i*1.5+.92)*size,line,size*.71,fill=fill,limit=w-24)
    plate.part(BY_ID["notices.ultra_first_use_dismiss"],mark)


def refresh_focus(source):
    # The archived dialog was captured after dismissing Tempo's menu. Apply the
    # same SVG focus colors using Dialog::key's tab stop 9.
    source = source.replace(f'stroke="{COPPER}" stroke-width="3"', 'stroke="#8c765f" stroke-width="3"')
    source = source.replace('x="395" y="1110" width="2310" height="78" rx="8" fill="#556956"',
                            'x="395" y="1110" width="2310" height="78" rx="8" fill="#182e28"')
    region = 'x="405" y="1510" width="285" height="75" rx="8" fill="#556956"'
    before = f'{region} stroke="#8c765f"'
    assert source.count(before)==1
    return source.replace(before, f'{region} stroke="{COPPER}"')


def paging(plate,root,highlight):
    # MenuLayout::new(0, 10). The highlighted item scrolls into the last row,
    # so PageDown from index 0 moves the viewport top to 1, not to 10.
    source_layer(plate,root,"refresh-focus")
    # Remove the sample's Refresh focus ring and focus Output Device instead.
    plate.layers[-1] = plate.layers[-1].replace(
        f'x="405" y="1510" width="285" height="75" rx="8" fill="#556956" stroke="{COPPER}"',
        'x="405" y="1510" width="285" height="75" rx="8" fill="#556956" stroke="#8c765f"'
    ).replace("No audio output is available. Connect a device and refresh.", "")
    plate.add(rect(395,390,2705,468,"#182e28",COPPER,8))
    plate.add(plate.caption(425,429,"OUTPUT DEVICE",22,align="left"),
              plate.caption(920,429,"System default",24,align="left"),
              path("M2628 421l24 0l-12 16z",COPPER))
    top = min(480,1510-(10*64+72)-15)
    left,right = 895,2705
    footer = top+10*64
    start = max(0,highlight-9)
    names = ["System default"] + [f"Example interface {i:02d} (2 out / 2 in)" for i in range(1,16)]
    plate.add(rect(left,top,right,footer+72,"#32483b","#aa8c6c",9))
    for i,name in enumerate(names[start:start+10], start):
        y = top+(i-start)*64
        if i==highlight:
            plate.add(rect(left+4,y,right-4,y+64,"#566e5b"))
        if i==0:
            plate.add(path(f"M{left+28} {y+31}l11 11l22 -25",stroke=COPPER,width=5))
        plate.add(plate.caption(left+85,y+32,name,24,align="left"))
    plate.add(plate.caption(left+30,footer+36,"↑ Previous page",22,align="left"),
              plate.caption((left+right)/2+30,footer+36,"Next page ↓",22,align="left"))
    plate.ids.update(SETTINGS+k for k in ("menu_choice","menu_previous","menu_next"))


def template(plate,surfaces,title,*,origin=(380,1052),width=2338,bottom=1734):
    """Draw a labelled study for variable-length overlays using their placement records."""
    rows = [c for name in surfaces for c in SURFACE[name] if c["kind"]!="dismiss"]
    x,y = origin
    plate.obscure_captions((x,y,x+width,bottom))
    plate.add(rect(x,y,x+width,bottom,"#30463a","#ac8e6f",11))
    plate.add(plate.caption(x+44,y+53,title,32,align="left"))
    columns = 3 if width>1600 else 2
    pitch = (width-64)/columns
    for i,c in enumerate(rows):
        left = x+32+i%columns*pitch
        top = y+106+i//columns*67
        if top+56>bottom:
            raise ValueError(f"Overlay study overflow: {title} {c['id']}")
        plate.part(c,rect(left,top,left+pitch-14,top+51,"#435c4d","#6d8069",4)
                   + plate.caption(left+14,top+25,c["label"],20,limit=pitch-45,align="left"))


def validate_source_svg(root):
    source = ElementTree.parse(root/"native-dialog"/"refresh-focus.svg").getroot()
    all_nodes = list(source.iter())
    refresh = BY_ID[SETTINGS+"refresh"]["hit"]
    x,y,end_x,end_y = refresh
    assert any(n.tag.endswith("rect") and n.get("x")==str(int(x)) and
               [float(n.get(k,"0")) for k in ("y","width","height")]==[y,end_x-x,end_y-y]
               for n in all_nodes), "Refresh drawing must match its actual pointer bounds"
    labels = " ".join(n.text or "" for n in all_nodes)
    assert "REFRESH" in labels and "DONE" in labels and "CANCEL" in labels
    for name,text in (("apply-error","Audio device is unavailable"),("realtime-warning","RTKit"),
                      ("ultra-notice-split","SIX THREADS"),("ultra-notice-whole","WHOLE CORE")):
        assert text in (root/"native-dialog"/f"{name}.svg").read_text()
