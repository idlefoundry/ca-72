"""Reconcile the shared CA-72 census with this checkout for the vector studies."""

from collections import Counter
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
import re
import tomllib

DESIGN = Path(__file__).resolve().parents[1]
ROOT = DESIGN.parent
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin/src"
WIDTH, HEIGHT, FOLD = 3108, 1775, 1041
SNAPSHOT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
OFFICIAL = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())

UPPER = {
    "osc1_range": (172, 320), "osc1_waveform": (582, 320), "osc1_shape_mod": (582, 399),
    "osc2_range": (172, 485), "osc2_frequency": (377, 485),
    "osc2_waveform": (582, 485), "osc2_shape_mod": (582, 564), "osc2_timed": (172, 564),
    "osc3_range": (172, 650), "osc3_frequency": (377, 650),
    "osc3_waveform": (582, 649), "osc3_shape_mod": (582, 728), "osc3_timed": (172, 729),
    "osc3_control": (380, 830), "noise_type": (750, 636),
    "osc1_volume": (960, 323), "osc1_on": (1111, 323),
    "osc2_volume": (960, 488), "osc2_on": (1111, 488),
    "osc3_volume": (960, 653), "osc3_on": (1111, 653),
    "noise_volume": (1270, 323), "noise_on": (1390, 323),
    "ext_volume": (1270, 488), "ext_on": (1390, 488), "overload": (1325, 650),
    "cutoff": (1576, 323), "emphasis": (1806, 323), "contour_amount": (2036, 323),
    "filter_mode": (1576, 487), "filter_poles": (1806, 487), "filter_mod": (2036, 487),
    "filter_attack": (1576, 661), "filter_decay": (1806, 661), "filter_sustain": (2036, 661),
    "keyboard_control_1": (1765, 830), "keyboard_control_2": (1955, 830),
    "loudness_attack": (2263, 393), "loudness_decay": (2493, 393),
    "loudness_sustain": (2378, 596), "a440": (2400, 820),
    "volume": (2725, 323), "main_output": (2925, 323), "phones": (2937, 536),
    "tune": (130, 825), "glide": (610, 808), "mod_mix": (845, 810),
    "osc_mod": (1075, 830), "feedback": (1350, 825),
    "quality": (2800, 829), "quality_indicator": (2800, 560),
    "power": (3002, 826), "power_lamp": (3002, 660),
}
FIXTURE_SIZES = {
    "power": (52, 128), "power_lamp": (80, 80), "overload": (68, 68),
    "quality_indicator": (116, 96), "phones": (68, 68),
}
FIXTURE_KEYS = {"power": "power", "power_lamp": "lamp", "overload": "overload",
                "quality_indicator": "ultra", "phones": "phones"}


def box(x, y, w, h):
    return [x, y, x + w, y + h]


def around(x, y, w, h):
    return box(x - w / 2, y - h / 2, w, h)


def locate(row, bounds, center=None):
    x, y, r, b = bounds
    row["hit"] = list(bounds)
    row["pos"] = list(center or ((x + r) / 2, (y + b) / 2))


def move(row, center):
    dx, dy = (b - a for a, b in zip(row["pos"], center))
    locate(row, [v + (dx, dy)[i % 2] for i, v in enumerate(row["hit"])], center)


def example(rows, surface, name, bounds, kind, states):
    identity = f"{surface}.{name}"
    row = dict(id=identity, label=name.replace("_", " ").upper(), kind=kind, param=[],
               surface=surface, element=identity.replace(".", "/"), states=states)
    locate(row, bounds)
    rows[identity] = row


def stock_rail(effects):
    rust = (PANEL / "src/strip.rs").read_text()
    name = "KEYS_FX" if effects else "KEYS"
    table = rust.split(f"const {name}:")[1].split("\n];")[0]
    aliases = {"Keyboard": "keys", "Mpe": "exp"}
    result = {}
    for x, width, target in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", table):
        result["rail." + aliases.get(target, target.lower())] = (
            [float(x), 980], around(float(x), 980, float(width) + 8, 74))
    assert len(result) == (13 if effects else 12)
    width = 1582 if effects else 1682
    result["rail.name"] = ([262 + width / 2, 980], box(262, 943, width, 74))
    return result


def standalone(rows):
    source = (PLUGIN / "standalone_settings.rs").read_text()
    names = "X Y WIDTH HEIGHT ROW_Y ROW_H ROWS".split()
    x, y, width, height, row_y, row_h, count = (
        float(re.search(rf"const {name}: (?:f64|usize) = ([\d.]+);", source)[1])
        for name in names)
    assert count == 9
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in source
    assert "const VALUE_X: f64 = X + 560.0;" in source
    assert "if x >= VALUE_X - 30.0" in source
    assert '"REFRESH", true' in source and source.count("self.app.refresh().err()") == 2
    assert "if x < left + width / 2.0 { -10 } else { 10 }" in source
    assert "Key::PageUp => menu.move_by(-10)" in source
    assert "Key::PageDown => menu.move_by(10)" in source and ".min(10)" in source
    assert "self.local_error" in source and "self.snapshot.warning.clone()" in source
    button_y = y + height - 125
    result = {
        "modal": box(x, y, width, height),
        "row_origin": row_y,
        "row_height": row_h,
        "value_left": x + 530,
        "button_y": button_y,
    }
    surface = "standalone_settings"
    prefix = surface + "."
    fields = ("output_device", "output_channels", "external_input", "input_channels",
              "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo")
    for index, name in enumerate(fields):
        locate(rows[prefix + name], box(x, row_y + index * row_h, width, row_h))
    for action in ("apply_done", "cancel"):
        rows[prefix + action]["kind"] = "button"
    locate(rows[prefix + "apply_done"], box(x + width - 365, button_y, 315, 75))
    locate(rows[prefix + "cancel"], box(x + width - 710, button_y, 305, 75))
    # Source-drawn informational lines use text bounds rather than pointer bounds.
    locate(rows[prefix + "audio_backend"], box(x + 55, y + 122, width - 110, 36))
    status_y = row_y + count * row_h + 50
    locate(rows[prefix + "error"], box(x + 55, status_y + 37, width - 110, 34))
    locate(rows[prefix + "tempo_source"], box(x + 55, status_y + 108, width - 110, 34))
    example(rows, surface, "refresh", box(x + 45, button_y, 285, 75), "button",
            ["released", "pressed", "focused", "refresh requested", "error"])
    example(rows, surface, "status", box(x + 55, status_y - 34, width - 110, 38), "display",
            ["STOPPED", "STARTING", "RUNNING", "RECOVERING", "ERROR"])
    example(rows, surface, "realtime_warning", box(x + 55, status_y + 74, width - 110, 64),
            "display", ["absent", "thread detail", "remedy"])
    # MIDI channel picker: 17 choices, first 10 visible. Its footer is one region
    # split at the midpoint (including when the options fit on one page).
    menu_left, menu_w = x + 535, width - 570
    menu_top = min(row_y + 8 * row_h, button_y - (10 * 64 + 72) - 15)
    result["picker"] = box(menu_left, menu_top, menu_w, 712)
    locate(rows[prefix + "menu_choice"], box(menu_left, menu_top, menu_w, 64))
    for i, side in enumerate(("previous", "next")):
        example(rows, surface, "page_" + side,
                box(menu_left + i * menu_w / 2, menu_top + 640, menu_w / 2, 72),
                "button", ["available", "clamped at end"])
    return result


def read():
    seed = tomllib.loads(SNAPSHOT.read_text())
    rows = {row["id"]: row for row in seed["controls"]}
    assert len(rows) == len(seed["controls"]) == 449
    for control in OFFICIAL["control"]:
        row = rows[control["param"]]
        x, y = control["at"]
        y += 130
        if row["kind"] == "knob":
            hit = around(x, y, *( [146, 146] if control.get("big") else [124, 124]))
        elif row["kind"] == "selector":
            hit = around(x, y, 120, 120)
        elif row["kind"] == "button":
            hit = [x - 36, y - 18, x + 69, y + 18]
        elif row["id"] == "quality":
            hit = [x - 58, y - 64, x + 28, y + 64]
        else:
            w, h = control["size"]
            hit = around(x, y, w + 8, h + 8)
        locate(row, hit, (x, y))
    for name, key in FIXTURE_KEYS.items():
        x, y, *_ = OFFICIAL["fixtures"][key]
        locate(rows[name], around(x, y + 130, *FIXTURE_SIZES[name]))
    for identity, (center, bounds) in stock_rail(True).items():
        locate(rows[identity], bounds, center)
    plate_x, plate_y = OFFICIAL["fixtures"]["plate"]
    sx, sy = WIDTH - plate_x - 261, plate_y + 130
    locate(rows["standalone.tempo"], box(sx, sy, 261, 82))
    for i, name in enumerate(("typing", "midi", "panic")):
        locate(rows["standalone." + name], around(sx + 318 + i * 100, sy + 41, 94, 74))
    for name in ("pitch_wheel", "mod_wheel"):
        locate(rows[name], around(*rows[name]["pos"], 126, 276.5))
    x, y = rows["note_priority"]["pos"]
    locate(rows["note_priority"], [x - 60, y - 44, x + 64, y + 48], (x, y))
    for row in rows.values():
        if row["kind"] == "tab" and row["surface"] == "global" or (
            row["kind"] == "button" and row["surface"] == "arp"
        ):
            l, t, r, b = row["hit"]
            locate(row, [l, t - 4, r, b + 4], row["pos"])
        if row["surface"] == "lfo" and row["kind"] == "jack":
            locate(row, around(*row["pos"], 60, 60))
    art = (PANEL / "src/art.rs").read_text()
    assert "LH_JACK: f64 = 46.0" in art and "[265.0, 345.0]" in art
    for identity, y in (("glide_jack", 1268), ("decay_jack", 1348)):
        example(rows, "wheels", identity, around(88, y, 56, 56), "jack", ["inactive"])
    for row in rows.values():
        if row["surface"] == "macro" and row["id"].endswith(".name"):
            locate(row, around(*row["pos"], 156, 36))
    # FX uses a single list plate for discovery, replacement and parameters.
    # Slot 1 gives the anchored example; later slots clamp to the right edge.
    fx = (PANEL / "src/strip/fx.rs").read_text()
    assert "const LIST_W: f64 = 1480.0;" in fx and "pub const LINE: f64 = 40.0;" in fx
    assert "pub const LIST_ROWS: usize = 10;" in fx and "TOP + DEPTH" in fx
    assert "pub const DEPTH: f64 = 170.0;" in fx
    slots = [rows[f"fx.slot{n}.name"] for n in range(1, 5)]
    for name in slots:
        x, y, r, b = name["hit"]
        locate(name, [x - 6, y - 6, r + 6, b + 6])
    for row in list(rows.values()):
        if row["surface"] == "fx" and row["kind"] == "button":
            x, y, r, b = row["hit"]
            locate(row, [x, y - 4, r, b + 4])
    left = 380.0  # max(source slot 1 screen left - 20, drawer LEFT + 8)
    origin = left + 30
    for name, column, length in (("name", 34, 4), ("maker", 40, 5),
                                 ("type", 47, 4), ("recent", 53, 6)):
        locate(rows["fx.order." + name], box(origin + 24 * column, 1281, 24 * length, 40))
    locate(rows["fx_browser.search"], box(left, 1281, 1480, 40))
    for name in ("effect_row", "parameter_row"):
        locate(rows[f"fx_browser.{name}"], box(left, 1321, 1480, 40))
    for name, column, length in (("all_parameters", 43, 6), ("pinned_parameters", 49, 10)):
        locate(rows[f"fx_browser.{name}"], box(origin + 24 * column, 1281, 24 * length, 40))
    # Replacement dispatches on choosing an effect. The overlay role is its
    # context header, as the editor has no independent confirmation control.
    rows.pop("fx_browser.confirmation")
    example(rows, "fx_browser", "replace_title", box(left + 30, 1241, 600, 40),
            "display", ["add", "replace"])
    example(rows, "fx_browser", "rescan", box(left, 1401, 1480, 40), "row",
            ["available", "scanning", "ready"])
    modal = standalone(rows)
    editor = (PLUGIN / "editor.rs").read_text()
    assert re.search(r"if self.ultra_note \{\s+self.ultra_note = false;\s+"
                     r"self.keep_settings\(Change::NoteRead\);\s+return;", editor)
    assert "!self.settings.ultra_note_read" in editor
    # This is a modal action. The rectangle describes its active editor-sized
    # dismissal region; the note itself is anchored beside the QUALITY opening.
    example(rows, "notices", "ultra_dismiss", box(0, 0, WIDTH, HEIGHT), "modal",
            ["unsplit", "six threads", "dismissed and remembered"])
    return seed["excluded"], dict(sorted(rows.items())), modal


def themed(source):
    rows = deepcopy(source)
    assert {row["id"] for row in rows.values() if row["surface"] == "upper"} == UPPER.keys()
    for name, at in UPPER.items():
        move(rows[name], at)
    # Compact/expanded plugin vs FX rail placement is selected at composition time.
    return rows


def static_check(excluded, source, rows):
    map_ids = source_params()
    assert source_panel_ids() <= rows.keys()
    bindings = [identity for row in rows.values() for identity in row["param"]]
    assert len(map_ids) == len(set(map_ids))
    assert set(map_ids) == set(bindings) | excluded.keys()
    assert not (set(bindings) & excluded.keys())
    assert len(bindings) == len(set(bindings))
    assert source.keys() == rows.keys()
    assert len({row["element"] for row in rows.values()}) == len(rows)
    for name, row in rows.items():
        x, y, r, b = row["hit"]
        cx, cy = row["pos"]
        assert 0 <= x < cx < r <= WIDTH and 0 <= y < cy < b <= HEIGHT, name
        assert row["states"] and row["element"]
        a, c, d, e = source[name]["hit"]
        assert abs((r - x) - (d - a)) < 1e-7 and abs((b - y) - (e - c)) < 1e-7
    upper = [r for r in rows.values() if r["surface"] == "upper"]
    for first, second in combinations(upper, 2):
        l, t, r, b = first["hit"]
        x, y, right, bottom = second["hit"]
        assert min(r, right) <= max(l, x) or min(b, bottom) <= max(t, y), (first["id"], second["id"])
    print(f"{len(rows)} vector roles, {len(bindings)} mapped IDs, "
          f"{sum(not row['param'] for row in rows.values())} roles without parameter bindings, "
          f"{len(excluded)} exclusions. Zero missing, duplicate, extra or unmapped in the static reconciliation.")
    print("Parameter comparison reads source declarations. Rust param_map and live hit replay are pending.")
    for surface, count in sorted(Counter(row["surface"] for row in rows.values()).items()):
        print(f"{surface}: {count}")


def write_manifest(path, excluded, rows):
    with path.open("w") as output:
        print("# Source-vector state and placement manifest. Hit entries are bounds; overlay rows are examples.", file=output)
        print("[excluded]", file=output)
        for name, reason in excluded.items():
            print(f"{name} = {json.dumps(reason, ensure_ascii=False)}", file=output)
        for row in rows.values():
            print("\n[[controls]]", file=output)
            for key, value in row.items():
                print(f"{key} = {json.dumps(value, ensure_ascii=False)}", file=output)


def write_comparison(path, source, rows):
    with path.open("w") as output:
        print("surface\tid\tstock_units\ttheme_units\tstock_1380px\ttheme_1380px\tstock_860px\ttheme_860px", file=output)
        for identity, original in source.items():
            stock, theme = original["hit"], rows[identity]["hit"]
            def fmt(rect, width=WIDTH):
                return ",".join(f"{v * width / WIDTH:.3f}" for v in rect)
            parts = (fmt(stock), fmt(theme), fmt(stock, 1380), fmt(theme, 1380),
                     fmt(stock, 860), fmt(theme, 860))
            print(original["surface"], identity, *parts, sep="\t", file=output)
def source_params():
    text = (PLUGIN / "params.rs").read_text()
    main = text.split("pub struct Ca72Params {")[1].split("\n}")[0]
    ids = re.findall(r'#\[id = "([^"]+)"\]', main)
    nested = (PLUGIN / "lfo.rs").read_text()
    fields = r'#\[nested\(id_prefix = "([^"]+)"[^\]]*\)\]\s*pub\s+\w+:\s*(?:crate::lfo::)?(\w+)'
    for prefix, name in re.findall(fields, main):
        block = nested.split(f"pub struct {name} {{")[1].split("\n}")[0]
        ids += [f"{prefix}_{i}" for i in re.findall(r'#\[id = "([^"]+)"\]', block)]
    assert len(set(ids)) == len(ids), ids
    return set(ids)


def source_panel_ids():
    text = (PANEL / "src/controls.rs").read_text()
    block = text.split("pub const CONTROLS: [Control; 117] = [")[1].split("\n];")[0]
    constructors = re.findall(r'(?:knob|big|switch|selector|rocker|key)\(\s*"([a-z0-9_]+)"', block)
    literals = re.findall(r'param: "([a-z0-9_]+)"', block)
    parts = text.split("pub const LFO_PARTS: [&str; 10] = [")[1].split("];")[0]
    names = re.findall(r'"([a-z_]+)"', parts)
    columns = [f"lfo{int(i)+1}_{names[int(k)]}"
               for i, k in re.findall(r"LFO_COLUMNS\[(\d)\]\[(\d)\]", block)]
    ids = constructors + literals + columns
    assert len(set(ids)) == len(ids) == 117
    return set(ids)




def pack_text():
    lines = ["# Geometry for Arrangement::read. Face y=0 is drawing y=130.",
             "format = 1", "controls = 8", "", "[fixtures]"]
    for name, key in FIXTURE_KEYS.items():
        x, y = UPPER[name]
        position = [x, y - 130] + ([34] if name == "phones" else [])
        lines.append(f"{key} = {position}")
    for name in ("plate", "screws"):
        lines.append(f"{name} = {OFFICIAL['fixtures'][name]}")
    for control in OFFICIAL["control"]:
        x, y = UPPER[control["param"]]
        lines.append("\n[[control]]")
        for key, value in dict(control, at=[x, y - 130]).items():
            lines.append(f"{key} = {json.dumps(value)}")
    return "\n".join(lines) + "\n"


def write_profiles(path, source, theme):
    """Visible source profile rectangles. Conditional and repeat-role flags go with the view."""
    with path.open("w") as output:
        print("profile\tlayout\tid\tleft_px\ttop_px\tright_px\tbottom_px", file=output)
        for width in (1380, 860, 3840):
            for compact in (False, True):
                for effects in (False, True):
                    profile = f"{width}-{'compact' if compact else 'expanded'}-{'fx' if effects else 'host'}"
                    scale = width / WIDTH
                    bottom = round((FOLD if compact else HEIGHT) * scale) / scale
                    for label, rows in (("stock", source), ("theme", theme)):
                        rectangles = {key: bounds for key, (_, bounds) in stock_rail(effects).items()}
                        rectangles.update((key, row["hit"]) for key, row in rows.items()
                                          if row["surface"] == "upper"
                                          or effects and row["surface"] == "standalone")
                        rectangles["resize_grip"] = ([WIDTH-44, bottom-44, WIDTH, bottom]
                                                     if compact else rows["resize_grip"]["hit"])
                        for key, bounds in sorted(rectangles.items()):
                            print(profile, label, key, *(f"{n * scale:.3f}" for n in bounds),
                                  sep="\t", file=output)
