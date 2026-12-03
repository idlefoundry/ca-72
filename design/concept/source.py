"""Replay source placements without building or opening the editor."""
from collections import Counter
from itertools import combinations
import math
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
OFFICIAL = PANEL / "packs/official/layout.toml"
LAYOUT = tomllib.loads(OFFICIAL.read_text())
ART = (PANEL / "src/art.rs").read_text()
STRIP = (PANEL / "src/strip.rs").read_text()
EDITOR = (PLUGIN / "src/editor.rs").read_text()
PREFS = (PLUGIN / "src/standalone_settings.rs").read_text()
DRAWER = (PANEL / "src/presets/drawer.rs").read_text()
STUDIES = {
    "settings", "settings_submenu", "parameter_menu", "lfo_menu", "notices",
    "preset_edit", "preset_list", "midi_list", "modulation_overlay", "fx_browser",
}
AUDIO_ROWS = (
    "output_device", "output_channels", "external_input", "input_channels",
    "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo",
)
RAIL_NAMES = {"mpe": "exp", "keyboard": "keys"}
CONDITIONAL = {"osc2_timed", "osc3_timed", *(f"osc{i}_shape_mod" for i in (1, 2, 3))}


def constant(source, name):
    return float(re.search(rf"\bconst {name}: (?:f64|u32|usize) = ([\d.]+);", source)[1])


W, TOP, PH = (constant(ART, name) for name in ("PW", "TOP", "PH"))
PANEL_H = TOP + PH
H = PANEL_H + constant(ART, "STRIP_H")
BAY = PANEL_H + constant(STRIP, "RAIL")
DEFAULT = int(constant(EDITOR, "DEFAULT_WIDTH"))


def around(x, y, width, height):
    return [x - width / 2, y - height / 2, x + width / 2, y + height / 2]


def centre(bounds):
    l, t, r, b = bounds
    return [(l + r) / 2, (t + b) / 2]


def rect(x, y, width, height):
    return [x, y, x + width, y + height]


def place(row, bounds, position=None):
    row["hit"] = bounds
    row["pos"] = centre(bounds) if position is None else position


def rail_positions(effects):
    marker = "KEYS_FX" if effects else "KEYS"
    body = STRIP.split(f"const {marker}:")[1].split("\n];")[0]
    rail_y = PANEL_H + 55
    positions = {}
    for x, w, target in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", body):
        name = target.lower()
        positions[f"rail.{RAIL_NAMES.get(name, name)}"] = around(float(x), rail_y, float(w) + 8, 74)
    name = "NAME_FX" if effects else "NAME"
    left, width, _ = re.search(
        rf"const {name}: .* = \(([\d.]+), RAIL_Y - 25.0, ([\d.]+), ([\d.]+)\);", STRIP
    ).groups()
    positions["rail.name"] = rect(float(left), rail_y - 37, float(width), 74)
    return positions


def standalone_positions():
    fx, fy = LAYOUT["fixtures"]["plate"]
    pw, ph = (constant(ART, f"PLATE_{c}") for c in "WH")
    left, top = W - fx - pw, TOP + fy
    return {
        "standalone.tempo": rect(left, top, pw, ph),
        **{f"standalone.{label}": around(left + pw + 57 + i * 100, top + ph / 2, 94, 74)
           for i, label in enumerate(("typing", "midi", "panic"))},
    }


def prefs_positions():
    x, y, w, h, row_y, row_h = (
        constant(PREFS, name) for name in ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H")
    )
    row_count = int(constant(PREFS, "ROWS"))
    assert row_count == len(AUDIO_ROWS)
    button_y = y + h - 125
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in PREFS
    assert re.search(r'\(X \+ 45.0\.\.X \+ 330.0\).*?self\.app\.refresh\(\)', PREFS, re.S)
    assert re.search(r'f if f == ROWS => \{\s*self\.local_error = self\.app\.refresh\(\)', PREFS)
    assert 'if x < left + width / 2.0 { -10 } else { 10 }' in PREFS
    assert 'Key::PageUp => menu.move_by(-10)' in PREFS
    assert 'Key::PageDown => menu.move_by(10)' in PREFS
    assert 'saturating_sub(self.top).min(10)' in PREFS
    assert 'format!("{phase}   {actual}")' in PREFS
    status = row_y + row_count * row_h + 50
    # Representative picker: MIDI CHANNEL has 17 choices and starts with the first ten.
    picker_w, picker_h = w - 570, 10 * 64 + 72
    picker_x, picker_y = x + 535, max(y + 190, min(row_y + 9 * row_h, button_y - picker_h - 15))
    footer = picker_y + 10 * 64
    return {
        **{name: rect(x, row_y + i * row_h, w, row_h) for i, name in enumerate(AUDIO_ROWS)},
        "refresh": rect(x + 45, button_y, 285, 75),
        "cancel": rect(x + w - 710, button_y, 305, 75),
        "apply_done": rect(x + w - 365, button_y, 315, 75),
        "menu_choice": rect(picker_x, picker_y, picker_w, 64),
        "menu_previous": rect(picker_x, footer, picker_w / 2, 72),
        "menu_next": rect(picker_x + picker_w / 2, footer, picker_w / 2, 72),
        "audio_backend": rect(x + 55, y + 122, w - 110, 40),
        "status": rect(x + 55, status - 31, w - 110, 40),
        "error": rect(x + 55, status + 36, w - 110, 40),
        "realtime_warning": rect(x + 55, status + 38, w - 110, 106),
        "audio_clock_note": rect(x + 55, status + 105, w - 110, 73),
    }


def check_declarations(rows, excluded):
    attr = r'#\[id = "([^"]+)"\]'
    params = (PLUGIN / "src/params.rs").read_text().split("pub struct Ca72Params {")[1].split("\n}")[0]
    lfo = (PLUGIN / "src/lfo.rs").read_text()
    ids = re.findall(attr, params)
    for prefix, name in re.findall(r'id_prefix = "([^"]+)".*?pub \w+: crate::lfo::(\w+)', params, re.S):
        body = lfo.split(f"pub struct {name} {{")[1].split("\n}")[0]
        ids.extend(f"{prefix}_{p}" for p in re.findall(attr, body))
    mapped = Counter(p for row in rows.values() for p in row["param"])
    assert not mapped.keys() & excluded.keys()
    assert Counter(ids) == mapped + Counter(excluded.keys()), (Counter(ids) - mapped, mapped - Counter(ids))
    source = (PANEL / "src/controls.rs").read_text()
    table = source.split("pub const CONTROLS: [Control; 117] = [")[1].split("\n];")[0]
    controls = re.findall(r'\b\w+\(\s*"([a-z0-9_]+)"\s*,\s*"', table)
    controls.extend(re.findall(r'param: "([a-z0-9_]+)"', table))
    columns = re.findall(r'"(lfo[1-4]_[a-z_]+)"', source.split("const LFO_COLUMNS:")[1].split("\n];")[0])
    controls.extend(columns[int(i) * 10 + int(j)] for i, j in re.findall(r'LFO_COLUMNS\[(\d)\]\[(\d)\]', table))
    assert len(controls) == len(set(controls)) == 117 and set(controls) <= rows.keys()
    upper = {entry["param"] for entry in LAYOUT["control"]}
    assert set(controls) >= upper
    assert {rid for rid, r in rows.items() if r["surface"] == "upper"} - upper == {
        "phones", "power", "power_lamp", "quality_indicator", "overload",
    }
    print(f"{len(ids)} host declarations, {len(mapped)} mapped, {len(excluded)} excluded, {len(controls)} CONTROLS")
    print("Parameter IDs:", " ".join(sorted(ids)))
    print("CONTROLS IDs:", " ".join(sorted(controls)))


def load(snapshot):
    seed = tomllib.loads(snapshot.read_text())
    stock = {r["id"]: r for r in seed["controls"]}
    rows = {rid: r.copy() for rid, r in stock.items()}
    assert len(rows) == len(seed["controls"])
    check_declarations(rows, seed["excluded"])
    for row in rows.values():
        row["geometry"] = "state anchor" if row["surface"] in STUDIES else "fixed"
    for entry in LAYOUT["control"]:
        rid = entry["param"]
        row = rows[rid]
        x, y = entry["at"]
        y += TOP
        kind = row["kind"]
        if kind == "button":
            hit = [x - 36, y - 18, x + 69, y + 18]
        elif kind == "toggle":
            hit = [x - 58, y - 64, x + 28, y + 64]
        elif kind == "switch":
            hit = around(x, y, *(v + 8 for v in entry["size"]))
        else:
            radius = 60 if kind == "selector" else 73 if entry.get("big") else 62
            hit = around(x, y, 2 * radius, 2 * radius)
        place(row, hit, [x, y])
        if rid in CONDITIONAL:
            row["geometry"] = "conditional"
    fixtures = LAYOUT["fixtures"]
    for name, rid, w, h in (
        ("power", "power", 52, 128), ("lamp", "power_lamp", 80, 80),
        ("overload", "overload", 60, 60), ("ultra", "quality_indicator", 116, 96),
        ("phones", "phones", 68, 68),
    ):
        x, y = fixtures[name][:2]
        place(rows[rid], around(x, y + TOP, w, h))
        if rid != "power":
            rows[rid]["geometry"] = "visual only"
    for rid, bounds in (rail_positions(True) | standalone_positions()).items():
        place(rows[rid], bounds)
    for rid in ("pitch_wheel", "mod_wheel"):
        place(rows[rid], around(*rows[rid]["pos"], 126, 276.5))
    place(rows["note_priority"], [196, 1054, 320, 1146])
    for rid, row in rows.items():
        if rid.startswith("global.") and row["kind"] == "tab" or row["surface"] == "arp" and row["kind"] == "button":
            l, t, r, b = row["hit"]
            row["hit"] = [l, t - 4, r, b + 4]
        if row["surface"] == "macro" and rid.endswith(".name"):
            l, t, r, b = row["hit"]
            row["hit"] = [l - 4, t - 4, r + 4, b + 4]
    for rid, row in rows.items():
        l, t, r, b = row["hit"]
        if row["surface"] == "fx":
            pad_x, pad_y = (6, 6) if row["kind"] == "display" else (0, 4)
            row["hit"] = [l-pad_x, t-pad_y, r+pad_x, b+pad_y]
        elif row["surface"] == "presets" and row["kind"] == "button" and rid != "presets.update":
            row["hit"] = [l-4, t-4, r+4, b+4]
    place(rows["presets.search"], rect(63, BAY + 51, 687, 47))
    for n in range(1, 5):
        row = rows.get(f"lfo{n}_level")
        assert row is not None and row["kind"] == "jack"
        place(row, around(*row["pos"], 60, 60))
    for rid, bounds in prefs_positions().items():
        key = f"standalone_settings.{rid}"
        if rid in ("realtime_warning", "audio_clock_note"):
            states = (["hidden", "detail", "remedy", "with other issue"] if rid == "realtime_warning"
                      else ["baseline", "below realtime warning"])
            add(rows, key, "standalone_settings", "display", states, bounds)
        assert rows[key]["hit"] == bounds, (key, rows[key]["hit"], bounds)
        rows[key]["geometry"] = ("state anchor" if rid.startswith("menu_")
                                  else "visual only" if rows[key]["kind"] == "display" else "fixed")
    assert re.search(r"if self\.ultra_note \{\s*self\.ultra_note = false;\s*self\.keep_settings\(Change::NoteRead\);\s*return;", EDITOR)
    ultra = rows["notices.ultra_notice_dismiss"]
    assert ultra["hit"] == [0, 0, W, H]
    ultra["geometry"] = "state anchor"
    assert "range.value() != crate::params::Footage::Lo" in EDITOR
    assert "at(&ca72_panel::render::MOD_KEYS).is_some_and(|n| !self.params.continuous(n))" in EDITOR
    assert "PHONES jack has no parameter" in ART
    assert "The GLIDE and DECAY jacks have no parameter" in ART
    hand_y = PANEL_H + 78
    jack_x = constant(ART, "LH_X") + 20 + constant(ART, "LH_JACK")
    offsets = re.search(r"const LH_ROWS: .* = \[([\d.]+), ([\d.]+)\];", ART).groups()
    for label, offset in zip(("glide", "decay"), map(float, offsets)):
        add(rows, f"{label}_jack", "wheels", "jack", ["inactive"],
            around(jack_x, hand_y + offset, 56, 56), "visual only")
    assert "app.refresh()" in PREFS
    assert len({r["element"] for r in rows.values()}) == len(rows)
    for r in rows.values():
        l, t, rgt, b = r["hit"]
        x, y = r["pos"]
        assert 0 <= l < x < rgt <= W and 0 <= t < y < b <= H, r
        assert r["states"], r
    check_fixed_geometry(rows)
    for zone, count in sorted(Counter(r["surface"] for r in rows.values()).items()):
        print(f"{zone}: {count}")
    additions = {"glide_jack", "decay_jack", "standalone_settings.realtime_warning",
                 "standalone_settings.audio_clock_note"}
    assert len(stock) == 453 and set(rows) - set(stock) == additions and not set(stock) - set(rows)
    for rid, row in stock.items():
        assert all(rows[rid][k] == row[k] for k in ("states", "kind", "param", "surface", "element"))
        if row["hit"] != rows[rid]["hit"]:
            print(f"Current source hit refinement {rid}: {row['hit']} → {rows[rid]['hit']}")
    print(f"{len(rows)} planned elements, {sum(not r['param'] for r in rows.values())} parameter-free; "
          f"453 stock IDs, 4 additional visible fixtures, 0 missing, 0 duplicate, 0 unexpected, 0 unbound records")
    print("Refresh, picker bounds (MIDI Channel example), and status:", prefs_positions())
    return rows, seed["excluded"]


def check_fixed_geometry(rows):
    # Verify the supplied default F-to-C snapshot using keyboard::rect and white_shape.
    keyboard = (PANEL / "src/keyboard.rs").read_text()
    numbers = r"\[([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\]"
    left, top, right, bottom = map(float, re.search(r"const BED: .* = " + numbers, keyboard).groups())
    root = int(re.search(r"root: (\d+),", keyboard.split("impl Default for Scene")[1])[1])
    count = int(constant(keyboard, "KEYS"))
    width = (right-left)/26
    accidentals = {1:-.12, 3:.12, 6:-.15, 8:0, 10:.15}
    whites = 0
    for note in range(root,root+count):
        row = rows[f"key.{note-root+1}"]
        x = left+whites*width
        if note%12 in accidentals:
            x += -1 + accidentals[note%12]*width
            expected = [x-width*.25,top,x+width*.25,top+(bottom-top)*.66]
            assert row["kind"] == "black_key"
        else:
            expected = [x,top,x+width-2,bottom]
            assert row["kind"] == "white_key"
            assert row["pos"][1] > top+(bottom-top)*.66+5
            whites += 1
        assert len(row["hit"]) == len(expected), row
        assert all(math.isclose(a,b,abs_tol=1e-7) for a,b in zip(expected,row["hit"])), row
    print("Verified 44 source key bounds and white-key centres below the sharp-key notches.")
    print("Compact grip: 44-unit square at the rounded compact view's bottom-right corner.")
    print("Upper physical bounds and both rail variants from current source:")
    for rid, row in sorted(rows.items()):
        if row["surface"] == "upper":
            print(f"  {rid:24} {row['pos']} {row['hit']}")
    for effects in (False,True):
        print("  " + ("Effects" if effects else "Plugin"), rail_positions(effects))

    for surface in ("upper","rail","wheels","global","macro","lfo","exp","arp","fx","fx_pins"):
        controls = [r for r in rows.values() if r["surface"] == surface
                    and r["geometry"] in ("fixed","conditional")]
        overlaps = []
        for first, second in combinations(controls,2):
            l,t,r,b = first["hit"]
            x,y,u,v = second["hit"]
            if min(r,u) > max(l,x) and min(b,v) > max(t,y):
                overlaps.append((first["id"],second["id"]))
        print(f"{surface} fixed geometry: {len(controls)} rows; intersecting source bounds {overlaps}")
    for source, matches in (
        (EDITOR, ("self.keep_settings(Change::NoteRead)", "self.motion.coil == 1.0",
                  "self.params.continuous(n)", "self.params.doubled.value()",
                  "self.standalone_dialog_open()", "self.fx_scene.depth()")),
        (PREFS, ("Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
                 "self.local_error = self.app.refresh().err()", 'format!("{phase}   {actual}")')),
        ((PANEL / "src/strip/fx.rs").read_text(),
         ("0..PINS.min(count + 1)", "place < count", "self.occupied == 0")),
        ((ROOT / "crates/ca72/src/voice.rs").read_text(),
         ("j.ext + self.feedback * self.fed_back", "self.vca.signal(y, d)")),
        ((PLUGIN / "src/engine.rs").read_text(), ("l * gain * self.auto_now * self.fade",)),
        ((PLUGIN / "src/lib.rs").read_text(), ("fx.process_modulated(", "standalone's effects, after the synth")),
    ):
        for snippet in matches:
            assert snippet in source, snippet
            print("Source assertion:", snippet)


def add(rows, rid, surface, kind, states, bounds, geometry="fixed"):
    assert rid not in rows
    rows[rid] = dict(id=rid, label=rid.split(".")[-1].replace("_", " ").upper(),
                     surface=surface, kind=kind, states=states, param=[],
                     element=rid.replace(".", "/"), geometry=geometry)
    place(rows[rid], bounds)


def write_manifest(path, rows, excluded):
    text = ['# Generated from the supplied CA-72 inventory and current source by concept/source.py.\n'
            '# State anchors describe representative or repeated geometry. Native layout owns hit testing.\n'
            '[excluded]\n']
    text.extend(f"{key} = {json.dumps(reason)}\n" for key, reason in excluded.items())
    for rid in sorted(rows):
        text.append("\n[[controls]]\n")
        text.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in rows[rid].items())
    path.write_text("".join(text))
