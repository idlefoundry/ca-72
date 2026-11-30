"""Export the shared Cycles scene as a bare instrument and registered hardware passes.

Run through concept/hero.py with --native. Packing is a separate CPU step.
"""

import json
from math import cos, radians, sin

import bpy


def export(out, scene, entries, positions, switches, keys, corner, rail, hosted, world, render,
           moving, timed):
    controls = [entry for entry in entries if (entry["surface"] == "upper"
                and entry["kind"] in {"knob", "selector"}) or entry["id"] in switches]
    by_name = {entry["id"]: entry for entry in controls}
    hardware = {name: [obj for obj in moving
                       if obj.name == name or obj.name.startswith(name + ".")]
                for name in by_name}
    for name in ("pitch_wheel", "mod_wheel", "glide_on", "decay_on", "retrigger", "note_priority"):
        hardware[name] = [o for o in bpy.data.objects if o.name == name or
                          o.parent == switches[name]]
    hands = {}
    for name, entry in by_name.items():
        if entry["kind"] in {"knob", "selector"}:
            hand = bpy.data.objects[name + ".index"]
            cx, cy, _ = world(*positions[name])
            x, y, _ = hand.location
            hands[name] = (hand, cx, cy, ((x-cx)**2 + (y-cy)**2)**.5)

    def show(visible):
        for obj in bpy.data.objects:
            obj.hide_render = obj.type not in {"LIGHT", "CAMERA"} and obj not in visible

    face_hidden = set(moving) | set(timed) | set(switches.values()) | set(keys.values()) | corner | rail | hosted
    face_hidden.update(obj for parts in hardware.values() for obj in parts)
    face_hidden.update(obj for obj in bpy.data.objects if "_shape_mod.seat" in obj.name)
    # The live editor draws these fixtures, their engraved marks and the product's active ink.
    live_fixtures = ("keyboard_range", "octave_up", "octave_down", "velocity_lamp/")
    face_hidden.update(obj for obj in bpy.data.objects
                       if any(obj.name == name or obj.name.startswith(name + ".") or
                              (name.endswith(("/", ".")) and obj.name.startswith(name)) for name in live_fixtures))
    objects = set(bpy.data.objects)
    cloth = {obj for obj in objects if obj.name.startswith("modulation cloth/")}
    face_objects = objects - face_hidden - cloth
    show(face_objects)
    render("pack/face.png", samples=48)
    sockets = {obj for obj in face_objects
               if obj.name.split(".")[0] in {"glide_jack", "decay_jack", "velocity_jack"}
               and not obj.name.endswith(".legend")}
    assert len(sockets) == 6
    show(face_objects - sockets)
    render("checks/face-without-performance-sockets.png", samples=48)
    # The stock MACRO plate replaces the entire performance column. Its substrate
    # keeps the same iron and lighting without printing inactive hardware through.
    performance = ("left hand", "pitch_wheel", "mod_wheel", "glide_on",
                   "decay_on", "retrigger", "note_priority", "glide_jack", "decay_jack",
                   "velocity_jack")
    show({obj for obj in face_objects if not any(
        obj.name == name or obj.name.startswith(name + ".") for name in performance
    )})
    render("pack/macro-face.png", samples=48)
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    show(cloth)
    render("pack/loom.png", samples=24)

    samples = out / "pack/materials"
    samples.mkdir(exist_ok=True)
    # A blank rail cap from its installed station. Production prints the real cap caption.
    cap = bpy.data.objects["rail/keys"]
    cap_pos = positions["rail.keys"]
    x,y = cap_pos
    show({cap})
    render("pack/materials/key.png", (x-23,y-16,x+23,y+16), 28)
    cap.location.z -= .00075
    cap.rotation_euler.x = -.09
    render("pack/materials/key-held.png", (x-23,y-16,x+23,y+16), 28)
    cap.location.z += .00075
    cap.rotation_euler.x = 0

    # Render each pose at its own place on the instrument under the approved shared rig.
    # Keep each part on its original axis. Atlas composition happens outside Blender.
    angles = {}
    for name, entry in by_name.items():
        kind = entry["kind"]
        if kind == "knob":
            angles[name] = [30 * i for i in range(-5, 6)]
        elif kind == "selector":
            count = 4 if name in {"filter_mode", "filter_poles"} else 6
            angles[name] = [-83.75 + 33.5 * i for i in (range(1, 5) if count == 4 else range(6))]
        elif kind in {"wheel", "toggle"} or name == "note_priority":
            angles[name] = [-1, 0, 1]
        else:
            angles[name] = [0, 1]

    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    released = {name: switches[name].rotation_euler.copy() for name in by_name if name in switches}
    for pose in range(max(map(len,angles.values()))):
        visible = set()
        for name, frames in angles.items():
            if pose >= len(frames):
                continue
            visible.update(hardware[name])
            if name in hands:
                obj, cx, cy, radius = hands[name]
                angle = radians(frames[pose])
                obj.location.x = cx + radius * sin(angle)
                obj.location.y = cy + radius * cos(angle)
                obj.rotation_euler.z = -angle
            else:
                cap = switches[name]
                if name in {"pitch_wheel","mod_wheel"}:
                    cap.rotation_euler.x = angles[name][pose] * .145
                elif len(frames) == 3:
                    cap.rotation_euler = tuple(v * angles[name][pose] for v in released[name])
                else:
                    cap.rotation_euler = tuple(v * (-1 if pose else 1) for v in released[name])
        show(visible)
        render(f"tmp/hardware-{pose:02}.png", samples=18)

    for key_kind in ("white_key", "black_key"):
        group = {keys[int(entry["element"].split("/")[-1]) + 40]
                 for entry in entries if entry["kind"] == key_kind}
        show(group)
        for pose, angle in enumerate((0.0, 0.050 if key_kind == "white_key" else 0.035)):
            for key in group:
                key.rotation_euler.x = angle
            render(f"tmp/{key_kind}-{pose:02}.png", samples=18)
        for key in group:
            key.rotation_euler.x = 0

    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    for name, (obj, cx, cy, radius) in hands.items():
        angle = radians(angles[name][len(angles[name])//2])
        obj.location.x = cx + radius * sin(angle)
        obj.location.y = cy + radius * cos(angle)
        obj.rotation_euler.z = -angle
    for name, rotation in released.items():
        switches[name].rotation_euler = rotation
    show(objects - hosted - set(timed))
    render("studio.png", samples=48)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "pneumatic-works.blend"))
    (out / "tmp/hardware.json").write_text(json.dumps([
        dict(id=name, angles=angles[name], kind=entry["kind"], pos=entry["pos"], hit=entry["hit"],
             elements=sorted(obj.name for obj in hardware[name]))
        for name, entry in by_name.items()
    ], indent=2) + "\n")
