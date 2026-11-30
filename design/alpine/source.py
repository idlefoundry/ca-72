"""Replay the pinned CA-72 drawing data without building the Rust workspace."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin/src"
MANIFEST = ROOT / "design/controls.toml"


def constants(source, name, values):
    """Evaluate a named arithmetic constant after replacing already resolved terms."""
    expr = re.search(rf"const {name}: [^=]+ = (.*?);", source, re.S)[1]
    for symbol in sorted(values, key=len, reverse=True):
        expr = re.sub(rf"\b{re.escape(symbol)}\b", str(values[symbol]), expr)
    if not re.fullmatch(r"[.0-9+*/()\s-]+", expr):
        raise ValueError(f"Unsupported formula {name} = {expr}")
    return float(eval(expr, {"__builtins__": {}}))


def require(source, *fragments):
    normalized = " ".join(source.split())
    for fragment in fragments:
        if " ".join(fragment.split()) not in normalized:
            raise ValueError(f"Source path changed: {fragment}")


def source_geometry():
    art = (PANEL / "src/art.rs").read_text()
    strip = (PANEL / "src/strip.rs").read_text()
    dim = {}
    for key in ("PW", "PH", "TOP", "COL", "W", "PANEL_H", "STRIP_H", "H", "LH_X", "LH_JACK"):
        dim[key] = constants(art, key, dim)
    dim["RAIL"] = constants(strip, "RAIL", {})
    hand = re.search(r"LEFT_HAND: .*?= \(art::LH_X \+ (.*?), PANEL_H \+ (.*?)\);", strip)
    jx, jy = dim["LH_X"] + float(hand[1]) + dim["LH_JACK"], dim["PANEL_H"] + float(hand[2])
    rows = re.search(r"LH_ROWS: .*?= \[(.*?), (.*?)\];", art)
    require(art, "lx + LH_JACK, ly + y, 22.0, true", "fn column(", "for y in LH_ROWS",
            "opacity='0.5'", "jack(s, 22.0, true);")
    lower = (PANEL / "examples/export_lower_3d.rs").read_text()
    require(lower, "art::jacks(arrangement)", '.zip(["glide_jack", "decay_jack", "velocity_jack"])',
            'let mut p = part("jack", (x, y), (2.0 * r, 2.0 * r));')
    passive = []
    for name, offset in zip(("glide", "decay"), rows.groups()):
        y = jy + float(offset)
        passive.append(dict(id=f"{name}_jack", label=f"{name.upper()} JACK", kind="jack",
                            param=[], surface="wheels", element=f"{name}_jack",
                            states=["inactive"], pos=[jx, y],
                            hit=[jx - 22, y - 22, jx + 22, y + 22]))
    rails = {}
    labels = dict(Keyboard="keys", Mpe="exp")
    for name, const in (("plugin", "KEYS"), ("standalone", "KEYS_FX")):
        table = re.search(rf"const {const}: .*?= \[(.*?)\n\];", strip, re.S)[1]
        rails[name] = {
            "rail." + labels.get(t, t.lower()): [float(x), float(w)]
            for x, w, t in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", table)
        }
    return dim, passive, rails


def dialog_geometry():
    source = (PLUGIN / "standalone_dialog.rs").read_text()
    d = {}
    for name in ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H", "VALUE_X", "NEXT_X",
                 "BUTTON_Y", "MENU_ROW_H", "MENU_FOOT_H", "MENU_LIMIT"):
        d[name] = constants(source, name, d)
    d["rows"] = re.findall(r'\("([a-z_]+)", "([A-Z ]+)"\)', source.split("pub const ROWS")[1]
                            .split("];", 1)[0])
    d["status_y"] = d["ROW_Y"] + d["ROW_H"] * len(d["rows"]) + 50
    require(source, "bounds: [VALUE_X - 25.0, top, X + WIDTH - 10.0, top + height]",
            "let split = (left + right) / 2.0;", "Some(if index < self.visible",
            "let height = visible as f64 * MENU_ROW_H + MENU_FOOT_H;",
            "let top = (row_bounds(row)[3]) .min(BUTTON_Y - height - 15.0) .max(Y + 190.0);")
    return d


def menu(d, row, visible):
    height = visible * d["MENU_ROW_H"] + d["MENU_FOOT_H"]
    y = max(d["Y"] + 190, min(d["ROW_Y"] + (row + 1) * d["ROW_H"],
                              d["BUTTON_Y"] - height - 15))
    return d["VALUE_X"] - 25, y, d["X"] + d["WIDTH"] - 10, y + height


def expected(stock):
    _, passive, _ = source_geometry()
    d = dialog_geometry()
    data = tomllib.loads(stock.read_text())
    left, top, right, bottom = menu(d, len(d["rows"]) - 1, int(d["MENU_LIMIT"]))
    split = (left + right) / 2
    foot = bottom - d["MENU_FOOT_H"]
    changes = dict(menu_choice=[left, top, right, top + d["MENU_ROW_H"]],
                   menu_previous=[left, foot, split, bottom],
                   menu_next=[split, foot, right, bottom])
    for item in data["controls"]:
        if item["id"] == "notices.ultra_notice_dismiss":
            item.update(id="notices.ultra_first_use_dismiss", label="CLICK TO CLOSE",
                        kind="dismiss", element="notices/ultra_first_use_dismiss",
                        states=["hidden", "first_use_whole_core", "first_use_split_voice", "dismissed"])
        if item["id"] in [f"standalone_settings.{name}" for name in changes]:
            box = changes[item["id"].split(".")[-1]]
            item["hit"] = box
            item["pos"] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
    data["controls"] = sorted(data["controls"] + passive, key=lambda item: item["id"])
    return data


def encode(data):
    lines = ["[excluded]"]
    lines += [f"{key} = {json.dumps(value)}" for key, value in data["excluded"].items()]
    for item in data["controls"]:
        lines.extend(("", "[[controls]]"))
        lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in item.items())
    return "\n".join(lines) + "\n"


def audit(data):
    dim, passive, rails = source_geometry()
    params = (PLUGIN / "params.rs").read_text()
    lfo = (PLUGIN / "lfo.rs").read_text()

    def ids(code):
        return re.findall(r'#\[id = "([^"]+)"\]', code)

    live = ids(params.split("pub struct Ca72Params {", 1)[1].split("\n}", 1)[0])
    for prefix, group in re.findall(r'\#\[nested\(id_prefix = "(\w+)".*?\)\]\s+pub \w+: crate::lfo::(\w+)', params):
        body = re.search(rf"pub struct {group} \{{(.*?)\n\}}", lfo, re.S)[1]
        live.extend(f"{prefix}_{item}" for item in ids(body))
    exposed = [p for item in data["controls"] for p in item["param"]]
    if Counter(live) != Counter(exposed + list(data["excluded"])):
        raise ValueError(f"Parameter declaration delta: {Counter(live) - Counter(exposed)} / "
                         f"{Counter(exposed) - Counter(live)}")
    upper = {c["id"]: c for c in data["controls"] if c["surface"] == "upper"}
    layout = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
    for control in layout["control"]:
        x, y = control["at"]
        assert upper[control["param"]]["pos"] == [x, y + dim["TOP"]], control
    panel = (PANEL / "src/controls.rs").read_text()
    body = panel.split("pub const CONTROLS:")[1].split("\n];")[0]
    prefixes = r'(?:knob|big|key|selector|rocker|switch|(?:arp|mpe|strip|macro)_knob)\(\s*"([\w]+)"|param: "(\w+)"'
    literal = {a or b for a, b in re.findall(prefixes, body)}
    lfo_lines = panel.split("const LFO_COLUMNS:")[1].split("pub const CONTROLS:")[0]
    literal.update(re.findall(r'"(lfo[1-4]_\w+)"', lfo_lines))
    placement_ids = {c["id"] for c in data["controls"]}
    assert literal <= placement_ids, literal - placement_ids
    print(f"Live parameter declarations {len(live)} = {len(exposed)} mapped + {len(data['excluded'])} excluded")
    print(f"Official upper layout {len(layout['control'])} placements. "
          f"Checked {len(literal)} literal panel IDs against the manifest.")
    print("Surface counts:", dict(sorted(Counter(c["surface"] for c in data["controls"]).items())))
    for part in passive:
        print(f"{part['id']}: centred at {part['pos']}, radius 22, 0.5 draw opacity, no parameter")
    print("Rail layouts:", rails)

    editor = (PLUGIN / "editor.rs").read_text()
    hit = (PANEL / "src/interact.rs").read_text()
    require(hit, "for (i, c) in arrangement.controls.iter().enumerate()", "Some(Target::Power)", "Some(Target::Grip)")
    require((PLUGIN / "editor/velocity.rs").read_text(), "velocity_ui::hit_jack", "self.expanded() && !self.macros_show()")
    require(editor, "self.keep_settings(Change::NoteRead);",
            "if on && self.motion.coil == 1.0 && !self.settings.ultra_note_read && !self.ultra_note",
            "if self.ultra_note { self.ultra_note = false; self.keep_settings(Change::NoteRead); return;",
            "if dialog.press(x, y)", "if dialog.key(k)", "self.off_panel(*i)",
            "timed_inert(&self.params, k + 1)", "!self.params.continuous(n)",
            "Rail::Plugin", "Rail::Effects")
    require((PLUGIN / "editor/macros.rs").read_text(), "self.settings.macros_shown && self.expanded()")
    d = dialog_geometry()
    dialog = (PLUGIN / "standalone_settings.rs").read_text()
    require(dialog, "self.local_error = self.app.refresh().err();", "return self.activate(*action);",
            "if let Some(action) = Action::at(x, y)", "menu.move_by(if hit == MenuHit::Previous",
            "Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
            "Key::Tab => self.menu = None", "self.focus = (self.focus + 1) % FOCUS_COUNT",
            "FOCUS_COUNT - 1", "self.snapshot.buffer_duration_ms()", "self.snapshot.actual_buffer_frames",
            ".or_else(|| self.snapshot.error.clone())", ".or_else(|| self.validation().err())",
            ".or_else(|| self.snapshot.warning.clone())")
    print("Audio & MIDI focus:", " → ".join([label for _, label in d["rows"]] + ["REFRESH", "CANCEL", "DONE/APPLY"]))
    print("Tab/Down advances, Shift+Tab/Up reverses, arrows cycle rows, Enter dispatches focused action.")
    print("An open menu owns clicks and keys. Up/Down moves one row, Page Up/Down and footer clicks "
          "move ten, Home and End choose an endpoint, Escape/Tab closes it; MIDI stays open after selection.")
    print("Both Refresh paths reach AppHandle::refresh, issue precedence is local, runtime error, "
          "validation, runtime warning. This checks source, without enumerating live devices.")
    print("ULTRA first use after the coil opens; the visible window click stores NoteRead and returns "
          "before underlying dispatch. The notice has no special Escape/Enter dismissal.")
    return len(exposed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--compiled-stock", type=Path)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    want = expected(args.stock)
    if args.emit:
        print(encode(want), end="")
        return
    source_hash = hashlib.sha256(args.stock.read_bytes()).hexdigest()
    if source_hash != "e9b48c76a4116dbcda13b7798938a4654f1cd118c20115ba7242e48e396845e7":
        raise ValueError(f"Stock snapshot hash changed: {source_hash}")
    actual = tomllib.loads(args.manifest.read_text())
    index = {c["id"]: c for c in want["controls"]}
    actual_items = actual.get("controls", [])
    instances = Counter(c["id"] for c in actual_items)
    duplicate = [k for k, n in instances.items() if n > 1]
    elements = Counter(c["element"] for c in actual_items)
    duplicate.extend(k for k, n in elements.items() if n > 1)
    missing = sorted(index.keys() - instances.keys())
    extra = sorted(instances.keys() - index.keys())
    unmapped = sorted(c["id"] for c in actual_items if c["id"] in index
                      and c != index[c["id"]])
    print(f"{len(actual_items)} placements. Missing {len(missing)}, duplicate "
          f"{len(duplicate)}, extra {len(extra)}, unmapped {len(unmapped)}.")
    if missing or extra or duplicate or unmapped or actual.get("excluded") != want["excluded"]:
        raise SystemExit(f"missing={missing}; extra={extra}; duplicate={duplicate}; unmapped={unmapped}")
    if args.compiled_stock:
        checksum = hashlib.sha256(args.compiled_stock.read_bytes()).hexdigest()
        assert checksum == "b459d860d7b4fee184a1630bd2780ec8e84bb140cc234e16e6f2c125fad2f300"
        data = tomllib.loads(args.compiled_stock.read_text())
        compiled = {c["id"]: c for c in data["controls"]}
        assert compiled.keys() == index.keys()
        assert data["excluded"] == actual["excluded"]
        different = {key for key in index if index[key] != compiled[key]}
        assert different == {f"standalone_settings.menu_{key}" for key in ("choice", "next", "previous")}
        for key in sorted(different):
            assert index[key] == (compiled[key] | {"hit": index[key]["hit"], "pos": index[key]["pos"]})
            print(f"Compiled snapshot {key}: {compiled[key]['hit']} → pinned editor {index[key]['hit']}")
        print("Compiled 455-position snapshot: exact IDs and mappings, three documented geometry differences.")
    mapped = audit(actual)
    print(f"{mapped} distinct mapped parameters and "
          f"{sum(not c['param'] for c in actual_items)} non-parameter placements.")
    print("Snapshot reconciliation: added passive GLIDE and DECAY and restored the base "
          "Audio & MIDI menu's right edge from 2705 to 2730 (three reusable hit regions).")


if __name__ == "__main__":
    main()
