"""Apply the Exchange Switchboard elevation to the checksummed planning inventory."""
import argparse
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
# Upper drawing coordinates include the 130-unit oak header. Arrangement anchors the
# face's foot at y=925, so its runtime coordinates are 145 units above this sheet.
SHIFT = 145
UPPER = {
    "osc1_range": (205, 272), "osc1_waveform": (668, 272), "osc1_shape_mod": (668, 373),
    "osc2_range": (205, 463), "osc2_frequency": (430, 463), "osc2_waveform": (668, 463),
    "osc2_timed": (205, 564), "osc2_shape_mod": (668, 564),
    "osc3_range": (205, 654), "osc3_frequency": (430, 654), "osc3_waveform": (668, 654),
    "osc3_timed": (205, 755), "osc3_shape_mod": (668, 755), "osc3_control": (430, 793),
    "osc1_volume": (957, 242), "osc1_on": (1119, 242),
    "osc2_volume": (957, 366), "osc2_on": (1119, 366),
    "osc3_volume": (957, 490), "osc3_on": (1119, 490),
    "noise_volume": (957, 614), "noise_on": (1119, 614), "noise_type": (1261, 614),
    "ext_volume": (957, 738), "ext_on": (1119, 738), "feedback": (1261, 738),
    "cutoff": (1480, 285), "emphasis": (1697, 285), "contour_amount": (1914, 285),
    "filter_mode": (1480, 470), "filter_poles": (1697, 470), "filter_mod": (1914, 470),
    "keyboard_control_1": (1588, 602), "keyboard_control_2": (1806, 602),
    "filter_attack": (1480, 747), "filter_decay": (1697, 747), "filter_sustain": (1914, 747),
    "loudness_attack": (2142, 393), "loudness_decay": (2296, 565),
    "loudness_sustain": (2450, 737),
    "volume": (2700, 373), "main_output": (2915, 373),
    "overload": (1261, 490), "a440": (930, 950),
    "tune": (230, 950), "glide": (460, 950), "mod_mix": (690, 950), "osc_mod": (1150, 950),
    "quality": (2550, 950), "quality_indicator": (2715, 950),
    "power": (2890, 950), "power_lamp": (2987, 950), "phones": (2915, 677),
}
# The outlet is visible only in the supplementary source-inactive fixture study.
FIXTURES = dict(power="power", lamp="power_lamp", overload="overload", ultra="quality_indicator")
DESK_PLATE = (2672, -102)
AUDIO_SOURCE = ROOT / "crates/ca72-plugin/src/standalone_settings.rs"


def place(control, x, y, offsets=None):
    if offsets is None:
        old_x, old_y = control["pos"]
        left, top, right, bottom = control["hit"]
        offsets = (left - old_x, top - old_y, right - old_x, bottom - old_y)
    l, t, r, b = offsets
    control.update(pos=[x, y], hit=[x + l, y + t, x + r, y + b])


def source_button_bounds():
    source = AUDIO_SOURCE.read_text()

    def value(name):
        return float(re.search(rf"const {name}: f64 = ([0-9.]+);", source)[1])

    x, y, width, height = map(value, ("X", "Y", "WIDTH", "HEIGHT"))
    # Assert both dispatch routes and the draw-side Refresh label. Read the pointer box
    # from press() so the absent planning-snapshot entry is independently sourced.
    top_inset = float(re.search(r"const BUTTON_Y: f64 = Y \+ HEIGHT - ([0-9.]+);", source)[1])
    button_y = y + height - top_inset
    start = source.index("pub fn press")
    press = source[start:source.index("pub fn draw", start)]
    assert press.count("self.app.refresh().err()") == 2
    assert "f if f == ROWS => {" in press
    left, right = map(float, re.search(r"X \+ ([0-9.]+)\.\.X \+ ([0-9.]+)", press).groups())
    assert '(X + 45.0, 285.0, "REFRESH", true)' in source
    assert left == 45 and right - left == 285
    assert "BUTTON_Y..BUTTON_Y + 75.0" in press
    assert "(X + WIDTH - 710.0..X + WIDTH - 405.0)" in press
    assert "(X + WIDTH - 365.0..X + WIDTH - 50.0)" in press
    return {
        "refresh": (x + left, button_y, right - left, 75),
        "cancel": (x + width - 710, button_y, 305, 75),
        "apply_done": (x + width - 365, button_y, 315, 75),
    }


def move_inventory(snapshot):
    manifest = tomllib.loads(snapshot.read_text())
    official = tomllib.loads((ROOT / "crates/ca72-panel/packs/official/layout.toml").read_text())
    assert set(UPPER) == {c["id"] for c in manifest["controls"] if c["surface"] == "upper"}
    source_controls = {c["param"]: c for c in official["control"]}
    for c in manifest["controls"]:
        control_id, surface = c["id"], c["surface"]
        if surface == "upper":
            x, y = UPPER[control_id]
            offsets = None
            if control_id == "phones":
                offsets = (-34, -34, 34, 34)
            elif control_id == "quality":
                offsets = (-58, -64, 28, 64)
            elif "size" in source_controls.get(control_id, {}):
                w, h = source_controls[control_id]["size"]
                offsets = (-w / 2 - 4, -h / 2 - 4, w / 2 + 4, h / 2 + 4)
            place(c, x, y - SHIFT, offsets)
        elif control_id in ("pitch_wheel", "mod_wheel"):
            x, y = c["pos"]
            x += -6 if control_id == "pitch_wheel" else 16
            place(c, x, y - 7, (-63, -138.25, 63, 138.25))
        elif control_id.startswith("key."):
            x, y = c["pos"]
            place(c, x - 24, y)
        elif control_id == "velocity_jack":
            place(c, 88, 1416)
        elif surface == "rail":
            x, y = c["pos"]
            w = c["hit"][2] - c["hit"][0]
            pad = 0 if control_id == "rail.name" else 4
            place(c, x, y, (-w / 2 - pad, -37, w / 2 + pad, 37))
        elif surface == "arp" and c["kind"] == "button":
            place(c, *c["pos"], (-70, -34, 70, 34))
        elif surface == "fx":
            offsets = (-206, -31, 206, 31) if c["kind"] == "display" else (-75, -34, 75, 34)
            place(c, *c["pos"], offsets)
        elif surface == "global" and c["kind"] == "tab":
            place(c, *c["pos"], (-75, -34, 75, 34))
        elif control_id == "note_priority":
            place(c, 255, 1111, (-60, -44, 64, 48))
        elif re.fullmatch(r"lfo[1-4]_mode", control_id):
            place(c, *c["pos"], (-60, -44, 64, 48))
        elif re.fullmatch(r"lfo[1-4]_mono", control_id):
            x, y = c["pos"]
            place(c, x - 11, y + 18)
        elif re.fullmatch(r"lfo[1-4]_level", control_id):
            place(c, *c["pos"], (-30, -30, 30, 30))
        elif surface == "macro":
            x, y = c["pos"]
            if c["kind"] == "knob":
                place(c, x, y - 7)
            elif c["kind"] == "jack":
                place(c, x, y + 4)
            else:
                l, t, r, b = c["hit"]
                place(c, x, y + 4, (l-x-4, t-y-4, r-x+4, b-y+4))
        elif surface == "standalone":
            x = 3108 - DESK_PLATE[0] - 261
            y = DESK_PLATE[1] + 130 - SHIFT + 41
            if control_id == "standalone.tempo":
                place(c, x + 130.5, y, (-130.5, -41, 130.5, 41))
            else:
                index = ("typing", "midi", "panic").index(control_id.split(".")[1])
                place(c, x + 318 + index * 100, y, (-47, -37, 47, 37))

    # The source settings dialog uses whole rows for focus, with a separate value area
    # for opening menus. Keep full source-height target rows and exact action bounds.
    settings = {
        "output_device": 0, "output_channels": 1, "external_input": 2,
        "input_channels": 3, "sample_rate": 4, "buffer_size": 5, "midi_inputs": 6,
        "midi_channel": 7, "tempo": 8,
    }
    manifest["controls"] = [
        c for c in manifest["controls"]
        if c["id"] not in ("standalone_settings.apply_done", "standalone_settings.cancel")
    ]
    for c in manifest["controls"]:
        if c["surface"] == "standalone_settings" and c["id"].split(".")[1] in settings:
            y = 435 + 90 * settings[c["id"].split(".")[1]]
            place(c, 1550, y, (-1190, -45, 1190, 45))
    for part, (x, y, w, h) in source_button_bounds().items():
        control_id = f"standalone_settings.{part}"
        states = ["released", "pressed", "focused"]
        if part == "apply_done":
            states += ["disabled", "apply", "done"]
        c = dict(id=control_id, label=part.replace("_", " ").upper(), kind="button",
                 param=[], surface="standalone_settings",
                 element=control_id.replace(".", "/"), states=states)
        place(c, x + w / 2, y + h / 2, (-w / 2, -h / 2, w / 2, h / 2))
        manifest["controls"].append(c)
    manifest["controls"].sort(key=lambda c: c["id"])
    return manifest, official


def write_manifest(manifest):
    def value(item):
        return json.dumps(item, ensure_ascii=False)

    lines = ["# Exchange Switchboard scene and input plan. Units follow CA-72's Arrangement.",
             "[excluded]"]
    lines.extend(f"{key} = {value(reason)}" for key, reason in manifest["excluded"].items())
    for control in manifest["controls"]:
        lines.extend(("", "[[controls]]"))
        lines.extend(f"{key} = {value(item)}" for key, item in control.items())
    return "\n".join(lines) + "\n"


def write_layout(official):
    lines = [
        "# Exchange Switchboard preview geometry. Full proofs provide the themed print.",
        "format = 1", "controls = 8", "", "[panel]", "face = 940", "wood = 130", "", "[fixtures]",
    ]
    for key, control_id in FIXTURES.items():
        x, y = UPPER[control_id]
        lines.append(f"{key} = [{x}, {y - 130}]")
    x, y = UPPER["phones"]
    lines.extend((f"phones = [{x}, {y - 130}, 34]", f"plate = {list(DESK_PLATE)}",
                  "screws = [[29, -66, 7], [3079, -66, 7], [29, 913, 7], [3079, 913, 7]]"))
    for c in official["control"]:
        x, y = UPPER[c["param"]]
        lines.extend(("", "[[control]]"))
        lines.extend(f"{key} = {json.dumps([x, y - 130] if key == 'at' else item)}"
                     for key, item in c.items())
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="directory for generated controls.toml and layout.toml")
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest, official = move_inventory(args.snapshot)
    (args.output / "controls.toml").write_text(write_manifest(manifest))
    (args.output / "layout.toml").write_text(write_layout(official))
    refresh = next(c for c in manifest["controls"] if c["id"] == "standalone_settings.refresh")
    parameter_ids = [param for c in manifest["controls"] for param in c["param"]]
    assert len(parameter_ids) == len(set(parameter_ids))
    assert len(manifest["controls"]) == len({c["id"] for c in manifest["controls"]})
    assert len(manifest["controls"]) == len({c["element"] for c in manifest["controls"]})
    print(f"{len(manifest['controls'])} placements, {len(parameter_ids)} distinct mapped host parameters")
    print(f"REFRESH hit {refresh['hit']}, pointer and keyboard dispatch confirmed in {AUDIO_SOURCE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
