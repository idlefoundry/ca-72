"""Cross-check the source, scene, sprite and native replay evidence."""

from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tomllib

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
CHECKS = OUT/"checks"
CATALOG = ROOT/"design/controls.toml"
WIDTHS = (3840, 1380)
SOURCE_BASE = "777c4be5b783f37b08e615827cdd65ead923d2be"
PASSIVE_JACKS = {"glide_jack", "decay_jack"}
VIEWS = {
    "upper":"keys", "wheels":"wheels", "keys":"keys", "global":"global",
    "lfo":"lfo", "macro":"macro", "exp":"exp", "arp":"arp", "fx":"fx", "fx_pins":"fx-pins-all-assigned",
    "rail":"keys", "window":"compact", "standalone":"standalone",
    "presets":"presets", "preset_list":"preset-list", "preset_edit":"preset-edit",
    "midi_list":"midi-list", "settings":"settings", "settings_submenu":"settings-submenu",
    "parameter_menu":"parameter-menu", "lfo_menu":"lfo-menu", "modulation_overlay":"modulation-overlay",
    "notices":"ultra-notice", "standalone_settings":"standalone-settings", "fx_browser":"fx-browser",
}


def records(path):
    with path.open() as stream:
        return list(csv.DictReader(stream,delimiter="\t"))


def verify_atlases(pack):
    manifest = json.loads((pack/"manifest.json").read_text())
    states = {(r["element"],int(r["frame"])):r for r in records(CHECKS/"sprite-states.tsv")}
    for element,sprite in manifest["sprites"].items():
        w,h,cols = sprite["cell_w"],sprite["cell_h"],sprite["cols"]
        with Image.open(pack/sprite["file"]) as atlas:
            assert atlas.size==(w*cols,h*sprite["rows"])
            for index in range(sprite["frames"]):
                x,y = (index%cols)*w,(index//cols)*h
                cell = atlas.crop((x,y,x+w,y+h)).convert("RGBA")
                row = states.pop((element,index))
                alpha = cell.getchannel("A")
                l,t,r,b = alpha.getbbox()
                assert min(l,t,w-r,h-b)>0, (element,index,"opaque atlas border")
                assert alpha.getpixel(tuple(round(v) for v in sprite["anchor"]))==int(row["centre_alpha"])
                assert sha256(cell.tobytes()).hexdigest()==row["rgba_sha256"], (element,index)
    assert not states
    return manifest


def to_geometry(entry):
    l,t,r,b = entry["hit"]
    return (*entry["pos"],r-l,b-t)


def verify_sources():
    raw = CATALOG.read_bytes()
    assert raw==(CHECKS/"replayed-controls.toml").read_bytes()
    source = tomllib.loads(raw.decode())["controls"]
    before = subprocess.check_output(["git","show",SOURCE_BASE+":design/controls.toml"],text=True,cwd=ROOT)
    previous = {e["id"]:e for e in tomllib.loads(before)["controls"]}
    assert set(previous)|PASSIVE_JACKS=={e["id"] for e in source}
    lower = json.loads((OUT/"source-layout/lower.json").read_text())["controls"]
    exported_jacks = {e["param"]:e for e in lower if e["kind"]=="jack"}
    assert {e["surface"] for e in source}==set(VIEWS)
    assert sum(e["surface"]=="standalone_settings" for e in source)==18
    for e in source:
        l,t,r,b = e["hit"]
        x,y = e["pos"]
        assert 0<=l<x<r<=3108 and 0<=t<y<b<=1775,(e["id"],e["hit"])
        if e["id"] in PASSIVE_JACKS:
            jack = exported_jacks[e["id"]]
            assert to_geometry(e) == (jack["x"], 925+jack["y"], jack["w"],jack["h"])
            assert e["param"]==[] and e["states"]==["inactive"] and e["surface"]=="wheels"
            continue
        old = previous[e["id"]]
        if e["id"]=="overload":
            assert e["pos"]!=old["pos"]
            old_w,old_h = old["hit"][2]-old["hit"][0],old["hit"][3]-old["hit"][1]
            assert (r-l,b-t)==(old_w,old_h)
            assert {k:v for k,v in e.items() if k not in {"pos","hit"}}=={
                k:v for k,v in old.items() if k not in {"pos","hit"}}
        else:
            assert e==old,e["id"]
    assert {e["id"] for e in records(CHECKS/"scene-bindings.tsv")}==set(previous)|PASSIVE_JACKS
    return source


def verify_width(width,source):
    replay = OUT/"replay"/str(width)
    expected_height = round(1775*width/3108)
    assert (OUT/"checks"/f"window-{width}-geometry.log").read_text().find(f"Width: {width}\n")>=0
    with Image.open(OUT/"window"/f"{width}-keys.png") as keys, Image.open(OUT/"window"/f"{width}-settings.png") as settings:
        assert keys.size==settings.size==(width,expected_height)
        assert ImageChops.difference(keys.convert("RGB"),settings.convert("RGB")).getbbox()
    with Image.open(OUT/"pack/face.png") as p:
        bare = p.convert("RGB").resize((width,expected_height),Image.Resampling.LANCZOS)
    with (CHECKS/f"surface-pixels-{width}.tsv").open("w") as report:
        print("surface\tproof\twidth\theight\tdifferent_pixels",file=report)
        for surface,filename in VIEWS.items():
            with Image.open(replay/(filename+".png")) as proof:
                assert proof.width==width,(surface,proof.size)
                delta = ImageChops.difference(proof.convert("RGB"),bare.crop((0,0,*proof.size))).convert("L")
                count = sum(delta.histogram()[4:])
                assert count,(surface,filename)
                print(surface,filename,*proof.size,count,sep="\t",file=report)

    scene = {row["id"]:row for row in records(CHECKS/"scene-bindings.tsv")}
    proof_images = {}
    def proof_luma(name):
        if name not in proof_images:
            with Image.open(replay/(name+".png")) as image:
                proof_images[name] = image.convert("L")
        return proof_images[name]
    back_luma = bare.convert("L")
    with (CHECKS/f"physical-centres-{width}.tsv").open("w") as report:
        print("id\tproof\tcentre_delta\tstatus",file=report)
        for entry in source:
            ident = entry["id"]
            surface = entry["surface"]
            if scene[ident]["scene"] not in {"MESH","CURVE"} and surface!="standalone_settings":
                continue
            name = VIEWS[surface]
            if ident.endswith("_shape_mod"):
                name = "waveform-continuous"
            elif ident.endswith("_timed"):
                name = "range-lo"
            elif ident=="quality_indicator":
                name = "quality-hi"
            elif ident.startswith("standalone_settings.menu_"):
                name = "standalone-settings-page-next"
            x,y = (round(v*width/3108) for v in entry["pos"])
            r=max(2,round(5*width/3108))
            rect=(x-r,y-r,x+r+1,y+r+1)
            actual = proof_luma(name).crop(rect)
            delta = ImageChops.difference(actual,back_luma.crop(rect))
            count = sum(delta.histogram()[5:])
            if ident in {"phones","velocity_jack"}:
                ring = round(32*width/3108)
                tile = proof_luma(name).crop((x-ring,y-ring,x+ring,y+ring))
                assert ImageStat.Stat(tile).stddev[0]>12,(width,ident)
            if ident in PASSIVE_JACKS:
                with Image.open(replay/f"{ident}-inactive.png") as inactive:
                    assert min(inactive.size)>=16 and ImageStat.Stat(inactive.convert("L")).stddev[0]>5, (width,ident)
                assert scene[ident]["scene"]=="MESH" and scene[ident]["frames"]=="0"
            print(ident,name,count,"observed" if count or ident in {"phones","velocity_jack"} | PASSIVE_JACKS else "conditional or steady",
                  sep="\t",file=report)

    ids = {entry["id"] for entry in source}
    activity = records(replay/"interactions.tsv")
    contextual = (CHECKS/"context-interactions.log").exists() and (
        "1 passed; 0 failed" in (CHECKS/"context-interactions.log").read_text()
    )
    if contextual:
        activity.extend(records(replay/"context-rows/interactions.tsv"))
    host = {row["id"] for row in activity if row["observed"].startswith("[(") or row["observed"]=="host set true"}
    keys = {row["id"] for row in activity if "changed then restored pixels" in row["observed"]}
    assert len(keys)==44
    observed = host | keys | {row["id"] for row in activity if row["id"] in {
        "notices.ultra_first_use_dismiss","standalone.midi","standalone.panic",
        "standalone_settings.refresh","standalone_settings.cancel",
        "standalone_settings.menu_previous","standalone_settings.menu_next"}}
    verified_actions = {"validated pointer","validated read-only centre"}
    observed |= {row["id"] for row in activity if row["action"] in verified_actions or row["action"].startswith("value hit ")}
    observed &= ids
    rows_path = replay/"menu-rows.tsv"
    menu_receipts = records(rows_path) if rows_path.exists() else []
    menu_ids = set()
    menu_actions = set()
    review_tiles = {}
    for row in menu_receipts:
        l,t,r,b = [int(row[k]) for k in ("left","top","right","bottom")]
        assert 0<=l<r<=width and 0<=t<b<=expected_height and int(row["changed_pixels"])>0,row
        with Image.open(replay/"menu-rows"/row["asset"]) as tile:
            assert tile.size==(r-l,b-t),row
        menu_ids.add(row["id"])
        review_tiles[row["id"]] = (replay/"menu-rows"/row["asset"], (l,t,r,b), row["context"])
        if row["enabled"]=="true":
            menu_actions.add(row["id"])
    measured_ids = set()
    measured_sources = [
        (replay/"drawer-rows.tsv", replay/"drawer-rows", "source drawer"),
        (replay/"dialog-rows/pixels.tsv", replay/"dialog-rows", "standalone dialog source"),
    ]
    if contextual:
        measured_sources.append((replay/"context-rows/pixels.tsv", replay/"context-rows", "source context"))
    for receipt,folder,origin in measured_sources:
        if not receipt.exists():
            continue
        for row in records(receipt):
            l,t,r,b = [int(row[k]) for k in ("left","top","right","bottom")]
            assert 0<=l<r<=width and 0<=t<b<=expected_height,row
            asset = folder/row["asset"]
            with Image.open(asset) as tile:
                assert tile.size==(r-l,b-t) and max(ImageStat.Stat(tile.convert("RGB")).stddev)>3,row
            measured_ids.add(row["id"])
            review_tiles[row["id"]] = (asset, (l,t,r,b), origin)
    ul = json.loads((OUT/"source-layout/ultra-first-use.json").read_text())
    with Image.open(replay/"ultra-notice.png") as active, Image.open(replay/"ultra-notice-dismissed.png") as closed:
        assert active.size==closed.size
        changed = ImageChops.difference(active.convert("RGB"),closed.convert("RGB")).convert("L")
        mask = changed.point(lambda value:255 if value>=5 else 0)
        rect = mask.getbbox()
        if rect:
            l,t,r,b = rect
            # Follow the painted note wherever the live font fits at this
            # width. Its source anchor is high on the control's right half.
            note_top = round(ul["notes"][0]["origin"][1]*width/3108)
            assert l>width/2 and 0<=t<b<=expected_height
            assert abs(t-note_top)<=round(8*width/3108) and r-l>width/6
            ident = "notices.ultra_first_use_dismiss"
            asset = replay/"ultra-note-ink.png"
            active.crop(rect).save(asset)
            review_tiles[ident] = (asset,rect,"actual first-use ULTRA source note")
            measured_ids.add(ident)
    startup = OUT/"window/startup-error.png"
    startup_close = CHECKS/"startup-error-close.log"
    startup_status = startup_close.read_text() if startup_close.exists() else ""
    if "exited successfully" in startup_status:
        observed.add("notices.standalone_error_close")
    if startup.exists() and "visible_pixels=1" in startup_status:
        # The fatal startup window belongs to the executable before the editor
        # opens. Its actual 720px X11 surface is shared by both preview widths.
        with Image.open(startup) as window:
            assert window.width==720
            h = window.height
            for ident,rect in (
                ("notices.standalone_error",(23,22,699,h-65)),
                ("notices.standalone_error_close",(552,h-58,688,h-20)),
            ):
                tile = window.crop(rect)
                assert max(ImageStat.Stat(tile.convert("RGB")).stddev)>3
                asset = replay/f"{ident}.png"
                tile.save(asset)
                review_tiles[ident] = (asset,rect,"actual standalone startup window")
                measured_ids.add(ident)
                observed.add(ident)
    image_receipts = {row["id"] for row in records(CHECKS/f"physical-centres-{width}.tsv")
                      if row["status"]=="observed"}
    assert menu_ids|measured_ids<=ids, (menu_ids|measured_ids)-ids
    with (CHECKS/f"compositor-observations-{width}.tsv").open("w") as report:
        print("id\tasset\tleft\ttop\tright\tbottom\tcontext",file=report)
        for ident,(asset,rect,origin) in sorted(review_tiles.items()):
            print(ident,asset.relative_to(OUT),*rect,origin,sep="\t",file=report)
    with (CHECKS/f"per-id-witnesses-{width}.tsv").open("w") as report:
        print("id\tsurface\tscene_witness\tcentre_pixel_witness\tinput_witness",file=report)
        for entry in source:
            key = entry["id"]
            pixel = "active source menu row" if key in menu_ids else "active source geometry" if key in measured_ids else "registered hardware" if key in image_receipts else "pending"
            action = "editor dispatch" if key in observed else "source menu dispatch" if key in menu_actions else "pending"
            geometry = scene[key]["scene"]
            binding = scene[key]["element"] if geometry!="source layer" else "pending"
            print(key,entry["surface"],binding,pixel,action,sep="\t",file=report)
    return {"parameter_gestures":len(host & ids),"key_press_release_pairs":len(keys),
            "menu_pixel_witnesses":len(menu_ids),"menu_dispatch_witnesses":len(menu_actions),
            "direct_replay_placements":len(observed),
            "missing_pixel_ids":sorted(ids-(image_receipts|menu_ids|measured_ids)),
            "missing_action_ids":sorted(ids-(observed|menu_actions))}


def verify_declared_states(source,manifest):
    """Identify exactly which declared visual states a paired artifact demonstrates."""
    pending = []
    rows = {w:records(OUT/"replay"/str(w)/"menu-rows.tsv") for w in WIDTHS}
    rendered = {
        w:{row["id"]:row for row in records(CHECKS/f"per-id-witnesses-{w}.tsv")}
        for w in WIDTHS
    }
    with (CHECKS/"declared-states.tsv").open("w") as report:
        print("id\tstate\tproof",file=report)
        for entry in source:
            ident,element = entry["id"],entry["element"]
            sprite = manifest["sprites"].get(element)
            for state in entry["states"]:
                proof = "pending"
                if sprite and entry["kind"] in {"white_key","black_key"} and state in {"released","pressed"}:
                    index = int(state=="pressed")
                    proof = f'pack/{sprite["file"]} frame {index}; paired key input replay'
                elif sprite and entry["kind"] in {"wheel","knob"}:
                    position = state.rsplit(": ",1)[-1]
                    indices = {"minimum":0,"interpolated":sprite["frames"]//2,
                               "maximum":sprite["frames"]-1}
                    if position in indices:
                        proof = f'pack/{sprite["file"]} frame {indices[position]}'
                elif sprite and entry["kind"] in {"selector","toggle"} and sprite["frames"]==len(entry["states"]):
                    proof = f'pack/{sprite["file"]} detent {entry["states"].index(state)}'
                elif state=="inactive" and all(
                    rendered[w][ident]["centre_pixel_witness"]!="pending"
                    and rendered[w][ident]["input_witness"]!="pending" for w in WIDTHS
                ):
                    proof = "paired visible passive fixture and negative press"
                elif state=="disabled" and all(any(
                    row["id"]==ident and row["enabled"]=="false" for row in rows[w]
                ) for w in WIDTHS):
                    proof = "paired disabled source-menu row"
                elif ident=="notices.ultra_first_use_dismiss" and state=="dismissed":
                    proof = "paired ultra-notice-dismissed.png and consumed press replay"
                if proof=="pending":
                    pending.append((ident,state))
                print(ident,state,proof,sep="\t",file=report)
    return pending


def crops():
    out = OUT/"review-crops"
    out.mkdir(exist_ok=True)
    native = OUT/"replay/3840"
    for file,name,rect in (
        ("keys","mixer-and-overload",(1380,690,1800,975)),
        ("keys","passive-left-sockets",(18,1490,452,1775)),
        ("keys","quality-and-phones",(3100,465,3825,1055)),
        ("macro","macro-well",(0,1270,450,2193)),
        ("lfo","lfo-footer",(440,2020,3815,2193)),
        ("standalone-settings-refresh","audio-midi-refresh",(430,1790,1380,2020)),
    ):
        with Image.open(native/(file+".png")) as proof:
            assert rect[2]<=proof.width and rect[3]<=proof.height,(name,proof.size)
            proof.crop(rect).save(out/(name+".png"))


source = verify_sources()
pack = verify_atlases(OUT/"pack")
summary = {
    "source_placements":len(source),
    "source_parameters":len({p for e in source for p in e["param"]}),
    "source_non_parameter_placements":sum(not e["param"] for e in source),
    "paired_surface_families":len(VIEWS),
    "signed_atlases":len(pack["sprites"]),
    "signed_atlas_frames":sum(s["frames"] for s in pack["sprites"].values()),
    "native_replay":{width:verify_width(width,source) for width in WIDTHS},
    "missing_scene_ids":sorted(r["id"] for r in records(CHECKS/"scene-bindings.tsv")
                               if r["scene"]=="source layer"),
}
summary["unverified_state_count"] = len(verify_declared_states(source,pack))
summary["ready_for_freeze"] = not summary["missing_scene_ids"] and not summary["unverified_state_count"] and all(
    not result["missing_pixel_ids"] and not result["missing_action_ids"]
    for result in summary["native_replay"].values()
)
crops()
(CHECKS/"full-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print({k:v for k,v in summary.items() if k not in {"native_replay","missing_scene_ids"}})
