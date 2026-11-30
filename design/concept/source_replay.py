"""CPU-only exact-checkout replay of the CA-72 concept's source inventory."""
import argparse
import collections
import json
from pathlib import Path
import re
import subprocess
import tomllib


BASE = "a561a27e135c699823a4360534b3fca5af26348a"
SUPPLEMENT = "f331211ce11287a8e90c4cb59b9ad7a7250ec340"
ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel/src"
PLUGIN = ROOT / "crates/ca72-plugin/src"


def source(path):
    return path.read_text()


def body(src, start, end):
    return src.split(start, 1)[1].split(end, 1)[0]


def write_manifest(path, data):
    lines = ["[excluded]"]
    lines.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in data["excluded"].items())
    for control in sorted(data["controls"], key=lambda row: row["id"]):
        lines.extend(("", "[[controls]]"))
        lines.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in control.items())
    path.write_text("\n".join(lines) + "\n")


def half_open(rect, x, y):
    l, t, r, b = rect
    return l <= x < r and t <= y < b


def dialog_source(lookup):
    code = source(PLUGIN / "standalone_settings.rs")
    focus = body(code, "match event.key {\n            Key::Escape => return true,", "\n        false\n    }")
    press = body(code, "pub fn press(", "pub fn key(")
    draw = body(code, "pub fn svg(", "\nfn channels(")
    constants = {}
    for name, expression in re.findall(r'(?m)^const ([A-Z_]+): (?:f64|usize) = ([^;]+);', code):
        if re.fullmatch(r'[A-Z0-9_. +*-]+', expression):
            constants[name] = eval(expression, {"__builtins__": {}}, constants)
    x, y, width, height = (constants[name] for name in ("X", "Y", "WIDTH", "HEIGHT"))
    row_y, row_h, value_x, button_y, count = (
        constants[name] for name in ("ROW_Y", "ROW_H", "VALUE_X", "BUTTON_Y", "ROWS")
    )
    assert (x, y, width, height, count) == (360, 155, 2380, 1480, 9)
    assert "if x >= VALUE_X - 30.0 {" in press
    assert "self.focus = row;" in press
    assert "f if f == ROWS =>" in focus
    assert "f if f == ROWS + 1 => return true," in focus
    assert "f if f == ROWS + 2 => return self.finish_or_apply()," in focus
    assert "% (ROWS + 3)" in focus
    assert "Key::Character(ref text) if text == \" \" => self.open_menu(self.focus)" in focus
    assert "BUTTON_Y..BUTTON_Y + 75.0" in press
    assert "X + 45.0..X + 330.0" in press and '(X + 45.0, 285.0, "REFRESH", true)' in draw
    assert "self.local_error = self.app.refresh().err();" in press and "self.local_error = self.app.refresh().err();" in focus
    assert "if self.focus == button + ROWS" in draw
    assert "ROW_H - 12.0" in draw and 'X + 35.0' in draw
    for name, dx0, dx1 in (("refresh", 45, 330), ("cancel", width-710, width-405), ("apply_done", width-365, width-50)):
        actual = lookup["standalone_settings." + name]["hit"]
        assert actual == [x + dx0, button_y, x + dx1, button_y + 75], (name, actual)
        l, t, r, b = actual
        assert half_open(actual, l, t) and not half_open(actual, r, t) and not half_open(actual, l, b)
    rows = ("output_device", "output_channels", "external_input", "input_channels", "sample_rate",
            "buffer_size", "midi_inputs", "midi_channel", "tempo")
    for i, name in enumerate(rows):
        assert lookup["standalone_settings." + name]["hit"] == [x, row_y + row_h*i, x + width, row_y + row_h*(i+1)]
    assert "let index = ((y - top) / 64.0) as usize;" in press
    assert "if x < left + width / 2.0 { -10 } else { 10 }" in press
    assert "Key::PageUp => menu.move_by(-10)" in code and "Key::PageDown => menu.move_by(10)" in code
    assert ".min(10)" in code and "self.visible() as f64 * 64.0 + 72.0" in code
    assert "VALUE_X - 25.0, top, X + WIDTH - VALUE_X - 10.0, height" in code
    assert ".or_else(|| self.snapshot.error.clone())" in draw and ".or_else(|| self.snapshot.warning.clone())" in draw
    assert "self.finish_or_apply()" in focus
    for label in ("STOPPED", "STARTING", "RUNNING", "RECOVERING", "ERROR"):
        assert f'"{label}"' in draw
    print(f"Audio & MIDI 9 rows: focus body, menu threshold {value_x-30:g}; buttons [1510,1585) and half-open edges")
    print("Refresh pointer and Enter at focus 9; focus 10 Cancel, 11 Apply/Done; menu ownership and ±10 paging; status precedence")


def rail_variant(code, variant):
    if variant == "effects":
        key_table = "const KEYS_FX:"
        window = "(262.0, RAIL_Y - 25.0, 1582.0, 50.0)"
    else:
        key_table = "const KEYS:"
        window = "(262.0, RAIL_Y - 25.0, 1682.0, 50.0)"
    assert window in code
    for x, w, target in re.findall(r'\((\d+\.\d+), (\d+\.\d+), BarTarget::(\w+)\)', body(code, key_table, "\n];")):
        yield ("keys" if target == "Keyboard" else "exp" if target == "Mpe" else target.lower(),
               float(x), float(w))


def source_manifest(stock):
    data = tomllib.loads(stock.read_text())
    assert len(data["controls"]) == 453
    lookup = {c["id"]: c for c in data["controls"]}
    rail = source(PANEL / "strip.rs")
    assert "key_h / 2.0 + 6.0" in rail and "w / 2.0 + 4.0" in rail
    for target, x, w in rail_variant(rail, "effects"):
        item = lookup[f"rail.{target}"]
        assert item["hit"] == [x - w/2, 949, x + w/2, 1011]
        item["hit"] = [x - w/2 - 4, 943.0, x + w/2 + 4, 1017.0]
    name_screen = lookup["rail.name"]
    assert name_screen["hit"] == [262,955,1844,1005]
    name_screen["hit"] = [262.0,943.0,1844.0,1017.0]
    art = source(PANEL / "art.rs")
    assert "art::LH_X + 20.0, PANEL_H + 78.0" in rail
    lhs = int(re.search(r"const LH_X: f64 = ([0-9]+)", art)[1])
    jack = int(re.search(r"const LH_JACK: f64 = ([0-9]+)", art)[1])
    rows = tuple(map(float, re.search(r"const LH_ROWS: .*? = \[(.+)\];", art)[1].split(", ")))
    assert 'jack(s, 22.0, true);' in art and "opacity='0.5'" in art
    for name, dy in zip(("glide", "decay"), rows, strict=True):
        x, y = float(lhs + 20 + jack), 925 + 78 + dy
        data["controls"].append(dict(id=f"{name}_jack", label=f"{name.upper()} JACK",
                                     kind="jack", param=[], surface="wheels", element=f"{name}_jack",
                                     states=["inactive"], pos=[x, y], hit=[x-22, y-22, x+22, y+22]))
    dialog_source(lookup)
    editor = source(PLUGIN / "editor.rs")
    press = body(editor, "fn press(&mut self, modifiers: Modifiers)", "fn press_target(")
    assert press.index("dialog.press(x, y)") < press.index("y >= DRAWER_TOP") < press.index("if self.ultra_note {")
    assert re.search(r"if self.ultra_note \{\s+self.ultra_note = false;\s+self.keep_settings\(Change::NoteRead\);\s+return;", press)
    assert lookup["notices.ultra_notice_dismiss"]["hit"] == [0, 0, 3108, 1775]
    assert "PANEL_H + crate::strip::RAIL" in source(PANEL / "presets.rs")
    assert "self.playing.key(k, allowed)" in editor and "dialog.key(k)" in editor
    assert 'pub const MAPPING: &str = "awsedftgyhujkolp;";' in source(PANEL / "keyboard.rs")
    print("ULTRA dismissal consumes [0,3108) × [0,1775) expanded, [0,3108) × [0,1041) collapsed")
    print("Stock deltas: expand the 13 rail key and name bounds to hit extents; record two source-visible inert GLIDE/DECAY jacks")
    return data


def compare(expected, actual):
    left = {r["id"]: r for r in expected["controls"]}
    right = {r["id"]: r for r in actual["controls"]}
    bindings = [p for r in actual["controls"] for p in r["param"]]
    duplicates = []
    for key in ("id", "element"):
        duplicates.extend(k for k, n in collections.Counter(r[key] for r in actual["controls"]).items() if n > 1)
    duplicates.extend(k for k, n in collections.Counter(bindings).items() if n > 1)
    unmapped = sorted(k for k in left.keys() & right.keys() if left[k] != right[k])
    missing, extra = sorted(left.keys() - right.keys()), sorted(right.keys() - left.keys())
    print(f"{len(right)} placements, {len(bindings)} parameter bindings, {sum(not r['param'] for r in right.values())} non-parameter placements; "
          f"{len(missing)} missing, {len(duplicates)} duplicate, {len(extra)} extra, {len(unmapped)} unmapped")
    assert not (missing or extra or unmapped or duplicates), (missing, extra, unmapped, duplicates)
    assert actual["excluded"] == expected["excluded"]

    # Text comparison on the exact checkout. The Rust gate uses Params::param_map.
    params = source(PLUGIN / "params.rs")
    lfo = source(PLUGIN / "lfo.rs")
    block = body(params, "pub struct Ca72Params {", "\n}\n")
    ids = set(re.findall(r'^\s*#\[id = "(\w+)"\]', block, re.M))
    for prefix, kind in re.findall(r'#\[nested\(id_prefix = "(\w+)"[^\n]+\n\s*pub \w+: crate::lfo::(\w+)', block):
        ids.update(f"{prefix}_{k}" for k in re.findall(r'#\[id = "(\w+)"\]', body(lfo, f"struct {kind} {{", "\n}")))
    assert ids == set(bindings) | actual["excluded"].keys(), sorted(ids ^ (set(bindings) | actual["excluded"].keys()))
    controls = source(PANEL / "controls.rs")
    count = int(re.search(r"pub const CONTROLS: \[Control; (\d+)\]", controls)[1])
    layout = body(controls, "pub const CONTROLS:", "\n];")
    literals = re.findall(r'^    (?:[a-z_]+\(\s*"|param: ")([\w]+)"', layout, re.M)
    structs = re.findall(r'^        param: "(\w+)"', layout, re.M)
    lfo_columns = re.findall(r'"(lfo[1-4]_[a-z]+)"', body(controls, "const LFO_COLUMNS:", "\n];"))
    indexed = [lfo_columns[10*int(col)+int(row)] for col,row in re.findall(r'LFO_COLUMNS\[(\d)\]\[(\d)\]',layout)]
    panel_ids = literals + structs + indexed
    assert len(panel_ids) == len(set(panel_ids)) == count, (len(panel_ids), count)
    assert set(panel_ids) <= right.keys(), sorted(set(panel_ids) - right.keys())
    for upper in tomllib.loads((PANEL.parent/"packs/official/layout.toml").read_text())["control"]:
        ident = upper["param"]
        if not ident.endswith(("_timed","_shape_mod")):
            x,y = upper["at"]
            assert right[ident]["pos"] == [x,y+130], ident
    print(f"{len(ids)} live parameter declaration IDs including exclusions; all {count} panel table IDs checked.")
    print("Parameter instance enumeration and fixture hit replay remain in the native Rust gate.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stock", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--emit", type=Path)
    modes.add_argument("--check", type=Path)
    args = parser.parse_args()
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    print("Stock supplement", SUPPLEMENT)
    expected = source_manifest(args.stock)
    if args.emit:
        write_manifest(args.emit, expected)
    else:
        path = args.check or ROOT / "design/controls.toml"
        compare(expected, tomllib.loads(path.read_text()))
        subprocess.run(["git", "diff", "--exit-code", BASE, "HEAD", "--",
                        "crates/ca72-panel/src", "crates/ca72-panel/packs/official",
                        "crates/ca72-plugin/src", "crates/ca72/src"], cwd=ROOT, check=True)
        print("Base source comparison: shipped panel, editor, standalone and circuit trees byte-identical.")
        print("Surface counts:", sorted(collections.Counter(c["surface"] for c in expected["controls"]).items()))


if __name__ == "__main__":
    main()
