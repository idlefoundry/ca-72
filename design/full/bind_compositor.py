"""Register measured production compositor artwork in isolated Blender collections."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
import tomllib

import bpy

OUT = Path(sys.argv[-1]).resolve()
W, H = 3840, 2193
PIXEL = .680 / W
SOURCE = tomllib.loads(Path("design/controls.toml").read_text())["controls"]


def observations(width):
    with (OUT/"checks"/f"compositor-observations-{width}.tsv").open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows)==len({row["id"] for row in rows})
    return {row["id"]:row for row in rows}


def sprite_in_scene(root, entry, native, default):
    asset = OUT/native["asset"]
    image = bpy.data.images.load(str(asset), check_existing=True)
    image.pack()
    l,t,r,b = (int(native[k]) for k in ("left","top","right","bottom"))
    assert tuple(image.size)==(r-l,b-t)
    x0,x1 = (l-W/2)*PIXEL,(r-W/2)*PIXEL
    y0,y1 = (H/2-b)*PIXEL,(H/2-t)*PIXEL

    name = entry["element"]
    vertices = [(x0,y0,.02),(x1,y0,.02),(x1,y1,.02),(x0,y1,.02)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],[(0,1,2,3)])
    mesh.update()
    for corner,uv in zip(mesh.uv_layers.new(name="Source pixels").data,((0,0),(1,0),(1,1),(0,1))):
        corner.uv = uv
    material = bpy.data.materials.new(name+" · production pixels")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.interpolation = "Closest"
    emission = nodes.new("ShaderNodeEmission")
    output = nodes.new("ShaderNodeOutputMaterial")
    links = material.node_tree.links
    links.new(texture.outputs["Color"],emission.inputs["Color"])
    links.new(emission.outputs[0],output.inputs["Surface"])
    mesh.materials.append(material)

    obj = bpy.data.objects.new(name,mesh)
    collection = bpy.data.collections.new(name+" · source proof")
    root.children.link(collection)
    collection.objects.link(obj)
    collection.hide_render = True
    collection.hide_viewport = True
    obj["source_compositor"] = entry["id"]
    obj["source_pixel_rect"] = [l,t,r,b]
    obj["native_art"] = native["asset"]
    for expected,coordinate in zip(vertices,mesh.vertices):
        assert all(abs(a-b)<1e-7 for a,b in zip(expected,coordinate.co))
    return {
        "id":entry["id"],"element":name,"projection":"front-orthographic",
        "type":"native compositor study",
        "source_art":{width: {**record,"sha256":sha256((OUT/record["asset"]).read_bytes()).hexdigest()}
                      for width,record in (("3840",native),("1380",default))},
    }


def main():
    # Start from the physical scene again so replay doesn't keep old source frames.
    bpy.ops.wm.open_mainfile(filepath=str(OUT/"tmp/physical-base.blend"))
    root = bpy.data.collections.new("Production compositor · isolated source proofs")
    bpy.context.scene.collection.children.link(root)
    native,default = observations(3840),observations(1380)
    bound = []
    for entry in SOURCE:
        ident,element = entry["id"],entry["element"]
        if bpy.data.objects.get(element) or ident not in native or ident not in default:
            continue
        bound.append(sprite_in_scene(root,entry,native[ident],default[ident]))
    manifest = {"kind":"production compositor studies","entries":bound}
    (OUT/"checks/compositor-scene.json").write_text(json.dumps(manifest,indent=2)+"\n")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"streamline-broadcast.blend"))
    print(f"{len(bound)} production source overlays registered with paired native imagery")


main()
