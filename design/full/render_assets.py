"""Render the Streamline cabinet and its registered moving parts in one studio."""

import json
from math import atan2, degrees, radians

import bpy


def export_native(out, scene, entries, assembly, fixtures, keys, static,
                  macro_assembly, macro_objects, render, *, nice_cap, cabinet_only=False):
    (out / "pack/materials").mkdir(parents=True, exist_ok=True)
    by_id = {e["id"]: e for e in entries}
    parts = {}
    controls = {}
    for e in entries:
        ident, kind = e["id"], e["kind"]
        if e["surface"] in {"upper", "wheels"} and kind in {
            "knob", "selector", "switch", "toggle", "wheel", "button"
        }:
            body = fixtures[ident][0]
            parts[ident] = {body, *body.children_recursive}
            if kind == "selector":
                angles = [-83.75 + 33.5*i for i in (range(1,5) if ident in {"filter_mode","filter_poles"} else range(6))]
            elif kind == "knob":
                angles = [-150.0+6.25*n for n in range(49)]
            elif kind == "wheel":
                angles = [n/12 for n in range(-12,13)]
            elif kind == "toggle" or ident=="note_priority":
                angles = [-1,0,1]
            else:
                angles = [0,1]
            controls[ident] = {**e, "angles": angles, "group": "hardware"}
        elif kind in {"white_key","black_key"}:
            controls[ident] = {**e,"angles":[0,1],"group":kind}

    def show(visible):
        for obj in bpy.data.objects:
            if obj.type not in {"CAMERA","LIGHT"}:
                obj.hide_render = obj not in visible

    hidden = set(keys.values()).union(*parts.values())
    for ident, members in assembly.items():
        e = by_id[ident]
        if e["surface"] in {"rail","standalone"} or ident in {"octave_up","octave_down","keyboard_range"}:
            hidden.update(members)
        if ident.endswith(("_timed","_shape_mod")) or ident.startswith("velocity_lamp."):
            hidden.update(members)
    face_objects = static-hidden
    show(face_objects)
    render("tmp/cabinet.png",samples=40)
    if cabinet_only:
        return
    # A separate backing matches the larger native MACRO deck when its layer opens.
    show((face_objects - {bpy.data.objects["Left hand well"]} -
          set().union(*(assembly[k] for k in assembly if by_id[k]["surface"]=="wheels")))
         | (macro_objects-set().union(*macro_assembly.values())))
    render("pack/macro-face.png",samples=28)

    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    # The source rail reuses this installed cap. The letterforms are painted live.
    cap = fixtures["rail.keys"][0]
    x,y = by_id["rail.keys"]["pos"]
    show({cap})
    render("pack/materials/key.png",(x-40,y-30,x+40,y+30),26)
    nice_cap([cap],True)
    render("pack/materials/key-held.png",(x-40,y-30,x+40,y+30),26)
    nice_cap([cap],False)

    hardware = {k:v for k,v in controls.items() if v["group"]=="hardware"}
    initial = {name:fixtures[name][0].rotation_euler.copy() for name in hardware}
    hands = {}
    bpy.context.view_layer.update()
    for name,e in hardware.items():
        if e["kind"] in {"knob","selector"}:
            hand = bpy.data.objects[name+".ivory_index"].matrix_world.translation
            pivot = fixtures[name][0].matrix_world.translation
            hands[name] = degrees(atan2(hand.x-pivot.x,hand.y-pivot.y))

    for index in range(49):
        visible = set()
        pressed = []
        for name,e in hardware.items():
            angles = e["angles"]
            if index>=len(angles):
                continue
            visible.update(parts[name])
            body = fixtures[name][0]
            angle = angles[index]
            if name in hands:
                body.rotation_euler.z = radians(hands[name]-angle)
            elif e["kind"]=="wheel":
                body.rotation_euler.x = radians(9*angle)
            elif e["kind"]=="toggle" or name=="note_priority":
                body.rotation_euler.x = radians(-20*angle)
            elif e["kind"]=="switch":
                body.rotation_euler = tuple(v * (1 if index else -1) for v in initial[name])
            elif index:
                pressed.append(body)
        show(visible)
        nice_cap(pressed,True)
        render(f"tmp/hardware-{index:02}.png",samples=14)
        nice_cap(pressed,False)

    for kind in ("white_key","black_key"):
        group = {keys[k] for k,e in controls.items() if e["kind"]==kind}
        show(group)
        for index in range(2):
            for body in group:
                body.rotation_euler.x = index*(.050 if kind=="white_key" else .035)
            render(f"tmp/{kind}-{index:02}.png",samples=19)
        for body in group:
            body.rotation_euler.x = 0

    for name,rotation in initial.items():
        fixtures[name][0].rotation_euler = rotation
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    show(static-set().union(*(assembly[e["id"]] for e in entries
         if e["surface"]=="upper" and e["id"].endswith(("_timed","_shape_mod")))))
    (out/"checks/hardware-poses.json").write_text(json.dumps(list(controls.values()),indent=2)+"\n")
