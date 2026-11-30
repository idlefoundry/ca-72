"""Measure actual preview evidence at both sizes and prepare the review crops."""

from collections import Counter
from pathlib import Path
import csv
import json
import subprocess
import sys
import tomllib

from PIL import Image, ImageChops, ImageDraw

root = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1])
controls = tomllib.loads((root/"design/controls.toml").read_text())["controls"]
by_id = {c["id"]: c for c in controls}
previous = tomllib.loads(subprocess.check_output(
    ["git","show","f331211ce11287a8e90c4cb59b9ad7a7250ec340:design/controls.toml"], text=True))
previous = {c["id"]:c for c in previous["controls"]}
assert set(by_id) - set(previous) == {"glide_jack", "decay_jack"}
assert set(previous) <= set(by_id)
assert sum(c["surface"]=="standalone_settings" for c in controls)==18
for ident, old in previous.items():
    current = by_id[ident]
    assert {k:v for k,v in old.items() if k not in {"hit","pos"}} == {
        k:v for k,v in current.items() if k not in {"hit","pos"}}, ident
    size = lambda e: (e["hit"][2]-e["hit"][0], e["hit"][3]-e["hit"][1])
    assert size(old)==size(current), ident

views = {
    "upper":"keys", "wheels":"wheels", "keys":"keys", "global":"global",
    "lfo":"lfo", "macro":"macro", "exp":"exp", "arp":"arp", "fx":"fx", "fx_pins":"fx-pins",
    "rail":"keys", "window":"compact", "standalone":"standalone",
    "presets":"presets", "preset_list":"preset-list", "preset_edit":"preset-edit",
    "midi_list":"midi-list", "settings":"settings", "settings_submenu":"settings-submenu",
    "parameter_menu":"parameter-menu", "lfo_menu":"lfo-menu", "modulation_overlay":"modulation-overlay",
    "notices":"ultra-notice", "standalone_settings":"standalone-settings", "fx_browser":"fx-browser",
}
assert set(views)=={c["surface"] for c in controls}
# These comparisons catch a surface capture that accidentally left its preceding view active.
transitions = (
    ("keys", "global"), ("global", "lfo"), ("keys", "macro"), ("keys", "exp"),
    ("keys", "arp"), ("fx", "fx-pins"), ("fx", "fx-browser"),
    ("keys", "presets"), ("presets", "preset-list"), ("presets", "preset-edit"),
    ("presets", "midi-list"), ("keys", "settings"), ("settings", "settings-submenu"),
    ("lfo", "lfo-menu"), ("lfo", "modulation-overlay"), ("keys", "parameter-menu"),
    ("standalone-settings", "standalone-settings-menu"),
    ("ultra-notice", "ultra-notice-dismissed"), ("keys", "rail-held"),
    ("quality-lo", "quality-hi"), ("quality-hi", "quality-ultra"),
)
pack = out/"pack"
manifest = json.loads((pack/"manifest.json").read_text())
physical = {c["param"] for c in manifest["controls"]}
panel_widths = (3840, 1380)
# Fixed cloth is a render layer, and its actual alpha must clear source hits, rails and borders.
loom = Image.open(pack/"loom.png").getchannel("A")
source_dial_ink = Image.open(out/"native-art/panel-dials.png").getchannel("A")
shields = Image.new("L",loom.size)
draw = ImageDraw.Draw(shields)
s = 3840/3108
for source in controls:
    if source["surface"] in {"upper","wheels","standalone","rail","keys","window"}:
        draw.rectangle(tuple(round(v*s) for v in source["hit"]),fill=255)
for border in [(0,0,36,1775),(3072,0,3108,1775),(0,0,3108,130),
               (0,925,3108,1041),(0,1759,3108,1775)]:
    draw.rectangle(tuple(round(v*s) for v in border),fill=255)
with (out/"checks/loom-clearance.tsv").open("w") as stream:
    print("width\tsource_hits_and_frame_overlap\tsource_dial_ink_overlap",file=stream)
    for width in panel_widths:
        size = (width,round(loom.height*width/loom.width))
        alpha = loom.resize(size,Image.Resampling.LANCZOS).point(lambda v:255 if v else 0)
        blocked = shields.resize(size,Image.Resampling.LANCZOS).point(lambda v:255 if v else 0)
        count = ImageChops.multiply(alpha,blocked).histogram()[255]
        upper_size = (width, round(925 * width / 3108))
        glyphs = source_dial_ink.resize(upper_size,Image.Resampling.LANCZOS)
        glyphs = glyphs.point(lambda v:255 if v else 0)
        upper_cloth = alpha.crop((0,0,*upper_size))
        ink_overlap = ImageChops.multiply(upper_cloth,glyphs).histogram()[255]
        print(f"{width}\t{count}\t{ink_overlap}",file=stream)
        assert count == ink_overlap == 0, (width,count,ink_overlap)
results = []
sockets = [by_id[name] for name in ("glide_jack", "decay_jack", "velocity_jack")]
with (out / "checks/performance-sockets.tsv").open("w") as stream:
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(("id", "width", "centre_x", "centre_y", "model_changed_pixels",
                     "visible_views", "macro_masks_socket", "installed_state"))
    for width in panel_widths:
        plates = out / "replay" / str(width)
        with Image.open(plates / "keys.png") as first:
            size = first.size
        with Image.open(pack / "face.png") as rendered, Image.open(
            out / "checks/face-without-performance-sockets.png"
        ) as empty:
            rendered = rendered.convert("RGB").resize(size, Image.Resampling.LANCZOS)
            empty = empty.convert("RGB").resize(size, Image.Resampling.LANCZOS)
        for c in sockets:
            state = "open" if c["id"] == "velocity_jack" else "inactive"
            assert c["param"] == [] and state in c["states"], c
            x, y = (round(n * width / 3108) for n in c["pos"])
            r = max(3, round(6 * width / 3108))
            rect = (x - r, y - r, x + r + 1, y + r + 1)
            socket = rendered.crop(rect)
            counts = ImageChops.difference(socket, empty.crop(rect)).convert("L").histogram()
            assert sum(counts[5:]) > 0, (c["id"], width, "unregistered physical centre")
            visible = ["keys", "global", "lfo", "exp", "wheels", "arp", "fx"]
            for view in visible:
                with Image.open(plates / f"{view}.png") as image:
                    difference = ImageChops.difference(
                        image.convert("RGB").crop(rect), socket
                    ).convert("L").histogram()
                    assert sum(difference[:10]) >= r * r, (c["id"], width, view)
            with Image.open(plates / "macro.png") as image:
                difference = ImageChops.difference(
                    image.convert("RGB").crop(rect), socket
                ).convert("L").histogram()
                assert sum(difference[10:]) >= r * r, (c["id"], width, "macro revealed socket")
            writer.writerow((c["id"], width, x, y, sum(counts[5:]), ",".join(visible), True, state))

for width in panel_widths:
    plates = out/"replay"/str(width)
    scene = Image.open(plates/"keys.png").convert("RGB")
    bare = Image.open(pack/"face.png").convert("RGB")
    bare = bare.resize(scene.size, Image.Resampling.LANCZOS)
    assert scene.width==width
    with (out/"checks"/f"surface-pixels-{width}.tsv").open("w") as stream:
        writer = csv.writer(stream,delimiter=chr(9),lineterminator=chr(10))
        writer.writerow(("surface", "proof", "width", "height", "different_pixels_from_bare"))
        for surface,name in views.items():
            with Image.open(plates/f"{name}.png") as proof:
                assert proof.width==width, (name,proof.size)
                artifact = proof.convert("RGB")
                bg = bare.crop((0,0,*artifact.size))
                delta = ImageChops.difference(artifact,bg).convert("L")
                count = sum(delta.histogram()[4:])
                assert count>0, (surface, name)
                writer.writerow((surface,name,width,proof.height,count))

    with (out/"checks"/f"view-transitions-{width}.tsv").open("w") as stream:
        writer = csv.writer(stream,delimiter=chr(9),lineterminator=chr(10))
        writer.writerow(("before","after","different_pixels"))
        for before,after in transitions:
            with Image.open(plates/f"{before}.png") as first, Image.open(plates/f"{after}.png") as second:
                delta = ImageChops.difference(first.convert("RGB"),second.convert("RGB")).convert("L")
                count = sum(delta.histogram()[4:])
                assert count>0, (width,before,after)
                writer.writerow((before,after,count))

    # The center of every atlas state has already been verified in pack_assets.py. Replay the
    # startup physical atlas against genuinely blank pixels at the editor's installed scale.
    with (out/"checks"/f"physical-pixels-{width}.tsv").open("w") as stream:
        writer = csv.writer(stream,delimiter=chr(9),lineterminator=chr(10))
        writer.writerow(("id","center_x","center_y","different_pixels","status"))
        for control in controls:
            if control["id"] not in physical and control["element"] not in physical:
                continue
            x,y=[round(v*width/3108) for v in control["pos"]]
            r=max(2,round(5*width/3108))
            rect=(x-r,y-r,x+r+1,y+r+1)
            p=ImageChops.difference(scene.crop(rect),bare.crop(rect)).convert("L")
            count=sum(p.histogram()[4:])
            status="visible" if count else "not drawn in startup"
            writer.writerow((control["id"],x,y,count,status))
            results.append((width,control["id"],status))

crop_dir=out/"crops"
crop_dir.mkdir(exist_ok=True)
def crop(source,name,rect):
    source.crop(rect).save(crop_dir/f"{name}.png")
with Image.open(out/"replay/3840/keys.png") as native:
    crop(native,"mixer-scales",(980,297,1550,1145))
    crop(native,"loom-and-poles",(1730,390,2605,980))
    crop(native,"preset-glass",(319,936,2430,1015))
with Image.open(out/"studio.png") as studio:
    material = studio.crop((12,17,1068,502))
    column = studio.crop((14,1490,290,1770))
    proof = Image.new("RGB", (material.width + column.width, material.height), "#23211f")
    proof.paste(material,(0,0))
    proof.paste(column,(material.width,0))
    proof.save(crop_dir/"brass-walnut-iron.png")
with Image.open(out/"replay/3840/standalone-settings.png") as dialog:
    crop(dialog,"audio-midi-refresh",(443,1800,1135,1990))
with Image.open(out/"replay/3840/keys.png") as released:
    # The keyboard crop excludes the velocity indicators and other live input feedback.
    rect=(850,1645,1020,2150)
    rest = released.convert("RGB").crop(rect)
    plate = Image.new("RGB",(3*rest.width,rest.height))
    plate.paste(rest,(0,0))
    for i,kind in enumerate(("white","black"),start=1):
        with Image.open(out/f"replay/3840/key-{kind}-held.png") as held:
            travel = held.convert("RGB").crop(rect)
            assert ImageChops.difference(rest,travel).getbbox(), kind
            plate.paste(travel,(i*rest.width,0))
    plate.save(crop_dir/"key-travel.png")

interaction_counts = {}
for width in panel_widths:
    with (out/"replay"/str(width)/"interactions.tsv").open() as stream:
        records = list(csv.DictReader(stream,delimiter="\t"))
    parameter_events = {row["id"] for row in records
                        if row["observed"].startswith("[(") or row["observed"] == "host set True"}
    key_poses = {row["id"] for row in records if "changed then restored pixels" in row["observed"]}
    interaction_counts[width] = {"bound_parameter_events":len(parameter_events),
                                 "key_press_release_pixels":len(key_poses)}
    assert len(key_poses) == 44, (width,len(key_poses))

with (out/"checks/placement-mapping.tsv").open("w") as stream:
    writer = csv.writer(stream,delimiter=chr(9),lineterminator=chr(10))
    writer.writerow(("id","surface","dedicated_atlas","source_view"))
    for control in controls:
        atlas = control["element"] if control["element"] in physical else ""
        writer.writerow((control["id"],control["surface"],atlas,views[control["surface"]]))

summary = {
    "placements":len(controls),
    "host_parameters":len({p for c in controls for p in c["param"]}),
    "non_parameter_placements":sum(not c["param"] for c in controls),
    "surface_proofs_per_width":len(views),
    "changed_view_pairs_per_width":len(transitions),
    "physical_atlases":len(physical),
    "physical_atlas_frames":sum(s["frames"] for s in manifest["sprites"].values()),
    "startup_physical_pixel_status":dict(Counter(status for width,ident,status in results)),
    "native_replay":interaction_counts,
    "review_crops":len(list(crop_dir.glob("*.png"))),
}
(out/"checks/full-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps(summary,indent=2))
