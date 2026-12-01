"""CPU-only source reconciliation. The Rust inventory remains the runtime gate."""
import argparse
import json
import re
import subprocess
import tomllib
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design"
PANEL = ROOT / "crates/ca72-panel/src"
PLUGIN = ROOT / "crates/ca72-plugin/src"
STOCK = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml"
BASE = "bd7f5ad8082c73f67ca5702effa574dd42316102"
SUPPLEMENT = "f331211ce11287a8e90c4cb59b9ad7a7250ec340"
WIDTH, HEIGHT, TOP, COMPACT = 3108, 1775, 130, 1041


def read(path):
    return tomllib.loads(path.read_text())


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


def bounds(pos, width, height):
    x, y = pos
    return [x - width / 2, y - height / 2, x + width / 2, y + height / 2]


def translate(control, pos):
    old = control["pos"]
    control["hit"] = [n + pos[i % 2] - old[i % 2] for i, n in enumerate(control["hit"])]
    control["pos"] = pos


def source_geometry(stock):
    source_layout = read(PANEL.parent / "packs/official/layout.toml")
    table = {c["id"]: c for c in stock["controls"]}
    for control in source_layout["control"]:
        x, y = control["at"]
        c = table[control["param"]]
        assert c["pos"] == [x, y + TOP], (c["id"], c["pos"], control["at"])
    print(f"Official layout centres verified against stock-453: {len(source_layout['control'])}")
    return source_layout


def geometry_contract():
    s = (PLUGIN / "standalone_settings.rs").read_text()
    values = {}
    for name, expression in re.findall(r"^const (\w+): f64 = ([^;]+);", s, re.M):
        assert re.fullmatch(r"[\w +.\-]+", expression), expression
        values[name] = eval(expression, {"__builtins__": {}}, values)
    assert "const ROWS: usize = 9;" in s
    return s, values


def dialog_replay(table):
    s, v = geometry_contract()
    draw = s.split("pub fn svg(&self)", 1)[1]
    rows = draw.split("let rows = [", 1)[1].split("];", 1)[0]
    labels = re.findall(r'"([A-Z][A-Z ]+)",', rows)
    assert len(labels) == 9
    fields = sorted(
        (c for c in table.values() if c["surface"] == "standalone_settings" and c["kind"] == "field"),
        key=lambda c: c["pos"][1],
    )
    assert [c["label"] for c in fields] == labels
    for i, field in enumerate(fields):
        y = v["ROW_Y"] + i * v["ROW_H"]
        assert field["hit"] == [v["X"], y, v["X"] + v["WIDTH"], y + v["ROW_H"]]
    assert "WIDTH - 70.0" in draw and "ROW_H - 12.0" in draw
    print("Audio & MIDI source draw/press rows: " + " → ".join(labels))
    actions = re.findall(r"if \((X [^.]*?\d+\.0)\.\.(X [^.]*?\d+\.0)\)\.contains\(&x\)", s)
    assert len(actions) == 3, actions
    y = v["BUTTON_Y"]
    for i, (name, (lo, hi)) in enumerate(zip(("refresh", "cancel", "apply_done"), actions)):
        a, b = (eval(expr, {"__builtins__": {}}, v) for expr in (lo, hi))
        c = table[f"standalone_settings.{name}"]
        assert c["hit"] == [a, y, b, y + 75]
        def hit(x, py):
            return a <= x < b and y <= py < y + 75
        assert hit(a, y) and hit(b-.01, y+74.99)
        assert not (hit(a-.01,y) or hit(b,y) or hit(a,y+75))
        assert ("X + 45.0, 285.0" if i == 0 else hi) in s
        print(f"Audio & MIDI {name}: pointer {c['hit']} half-open; keyboard focus {9 + i}")
    for snippet in ("self.local_error = self.app.refresh().err()", "f if f == ROWS + 1",
                    "f if f == ROWS + 2", "self.focus = row;", "if x >= VALUE_X - 30.0",
                    "if x < left + width / 2.0 { -10 } else { 10 }",
                    "Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
                    "status_y + 67.0", "fn move_by", "Key::Home", "Key::End",
                    "if self.focus == button + ROWS", "% (ROWS + 3)",
                    "self.visible() as f64 * 64.0 + 72.0", "self.top = self.highlighted - 9;",
                    "self.snapshot.actual_sample_rate, self.snapshot.actual_buffer_frames",
                    ".or_else(|| self.snapshot.error.clone())",
                    ".or_else(|| self.validation().err())",
                    ".or_else(|| self.snapshot.warning.clone())"):
        assert snippet in s, snippet
    assert s.count("self.local_error = self.app.refresh().err();") == 2
    print("Refresh leaves focus where it was on pointer press. Tab/Shift+Tab traverse 12 focus stops.")
    print("Status: phase, negotiated sample rate, callback frames/duration, optional RT priority.")
    print("Issue precedence: local refresh error, engine error, validation, then engine warning.")
    # Synthetic catalog exercises the pinned source's windowing and clamped highlight.
    count, highlighted, first = 24, 0, 0
    for step in (10, 10, 10, -10, -10, -10):
        highlighted = max(0, min(count - 1, highlighted + step))
        first = max(highlighted - 9, min(highlighted, first))
        print(f"  Device page {step:+}: focus {highlighted}, visible {first}..{min(first + 10, count) - 1}")
    assert (highlighted, first) == (0, 0)
    e = (PLUGIN / "editor.rs").read_text()
    pointer = e.index("// ULTRA's note showing: the press closes it, read.")
    section = e[pointer:pointer + 300]
    assert all(f in section for f in ("if self.ultra_note", "self.ultra_note = false;",
                                      "self.keep_settings(Change::NoteRead);", "return;"))
    press = e[e.index("    fn press(&mut self, modifiers:"):pointer]
    assert press.index("notes.press(x, y)") < press.index("dialog.press(x, y)")
    assert press.index("dialog.press(x, y)") < press.index("!self.expanded() && y >= DRAWER_TOP")
    assert press.index("!self.expanded() && y >= DRAWER_TOP") < press.index("self.knob_entry")
    assert "&& !self.ultra_note" in press
    key = e[e.index("        let allowed = self.note_typing_allowed();"):]
    assert key.index("self.playing.key(k, allowed)") < key.index("dialog.key(k)")
    assert key.index("dialog.key(k)") < key.index("self.rename_key(k)")
    assert "Settings::read(p).ultra_note_read" in e
    assert table["notices.ultra_notice_dismiss"]["hit"] == [0, 0, WIDTH, HEIGHT]
    print(f"ULTRA first-use: viewport [0,0,{WIDTH},{HEIGHT}] expanded; [0,0,{WIDTH},{COMPACT}] collapsed")
    print("ULTRA: pointer consumes press and persists NoteRead. Enter is not a dismiss action.")


def keyboard_replay(table):
    source = (PANEL / "keyboard.rs").read_text()
    assert 'MAPPING: &str = "awsedftgyhujkolp;"' in source
    assert "pub const KEYS: usize = 44;" in source
    e = (PLUGIN / "editor.rs").read_text()
    press = e[e.index("    fn press(&mut self, modifiers:"):e.index("    fn press_target(")]
    assert "self.playing.drag_at(Some(note), v)" in e
    assert "keyboard::hit(self.playing.root, x, y)" in press
    assert "self.playing.key(k, allowed)" in e
    note_gate = e.split("fn note_typing_allowed(&self)",1)[1].split("\n    }",1)[0]
    for gate in ("!self.browser.open", "!self.browser.sliding()", "self.typing.is_none()",
                 "self.macro_view.typing.is_none()", "self.knob_entry.is_none()",
                 "!self.learning.holds_keys", "!self.fx_view.list_open()",
                 "!self.standalone_dialog_open()", "self.whats_new.is_none()"):
        assert gate in note_gate
    keys = [c for c in table.values() if c["kind"] in ("black_key", "white_key")]
    assert Counter(c["kind"] for c in keys) == {"black_key": 18, "white_key": 26}
    bed = [float(n) for n in re.search(r"pub const BED: \[f64; 4\] = \[(.*)\];", source)[1].split(",")]
    x0, y0, x1, y1 = bed
    width = (x1 - x0) / 26
    root = int(re.search(r"keyboard_root: (\d+),", (PLUGIN / "settings.rs").read_text())[1])
    black_offsets = {1: -.12, 3: .12, 6: -.15, 8: 0, 10: .15}
    white_count = 0
    for c in sorted(keys, key=lambda c: int(c["id"].split(".")[-1])):
        note = root + int(c["id"].split(".")[-1]) - 1
        x = x0 + white_count * width
        if note % 12 in black_offsets:
            centre = x - 1 + black_offsets[note % 12] * width
            box = [centre - width * .25, y0, centre + width * .25, y0 + (y1 - y0) * .66]
            assert c["kind"] == "black_key"
        else:
            box = [x, y0, x + width - 2, y1]
            white_count += 1
            assert c["kind"] == "white_key"
        assert all(abs(a-b) < 1e-8 for a, b in zip(c["hit"], box)), c["id"]
    dark = [k["hit"] for k in keys if k["kind"] == "black_key"]
    for c in keys:
        px, py = c["pos"]
        matches = []
        for k in keys:
            l, t, r, b = k["hit"]
            if k["kind"] == "white_key" and py < y0 + (y1 - y0) * .66 + 5:
                l = next((z[2] + 3 for z in dark if z[0] < l < z[2]), l)
                r = next((z[0] - 3 for z in dark if z[0] < r < z[2]), r)
            if l <= px < r and t <= py < b:
                matches.append(k)
        matches.sort(key=lambda k: k["kind"])
        assert matches and matches[0] == c, c["id"]
    print("KEYS: 44 distinct stock key centres resolve black-first; draw uses notched natural shapes.")
    print("Typing: A W S E D F T G Y H U J K O L P ; uses a separate octave; source releases held notes.")


def rail_geometry(control):
    if control["id"] == "rail.name":
        control["hit"] = bounds(control["pos"], 1582, 74)
    else:
        l, t, r, b = control["hit"]
        control["hit"] = [l - 4, t - 6, r + 4, b + 6]



def upper_geometry(table):
    upper = [c for c in table.values() if c["surface"] == "upper"]
    for c in upper:
        l, t, r, b = c["hit"]
        x, y = c["pos"]
        assert 0 <= l < x < r <= WIDTH and TOP <= t < y < b <= 925, c["id"]
    for a, b in combinations(upper, 2):
        u, v = a["hit"], b["hit"]
        assert max(u[0], v[0]) >= min(u[2], v[2]) or max(u[1], v[1]) >= min(u[3], v[3]), (
            "upper: overlap", a["id"], b["id"])
    print(f"Upper geometry: {len(upper)} in-bounds distinct source extents, all pairwise nonoverlapping.")
    print("Static fixtures: nameplate, cabinet, controller and scope screws are drawn landmarks.")
    print("Fixture inventory includes inert PHONES, GLIDE and DECAY jacks.")

def check_compiled_stock(planning):
    """Reconcile the supplemental native dump before translating to themed geometry."""
    compiled = STOCK.with_name("ca-72-stock-455.toml")
    subprocess.run(
        ["sha256sum", "-c", str(compiled.with_suffix(".sha256"))], cwd=Path.home(), check=True
    )
    provenance = compiled.with_name("ca-72-stock-455-provenance.txt").read_text()
    print(provenance.splitlines()[0] + " (compiled stock-455)")
    native = read(compiled)
    expected_rows = {c["id"]: c for c in planning["controls"]}
    rows = {}
    for control in native["controls"]:
        cid = control["id"]
        if cid == "notices.ultra_first_use_dismiss":
            # The supplement calls the same viewport-wide action "first use".
            cid = "notices.ultra_notice_dismiss"
            assert control["label"] == "CLICK TO CLOSE" and control["kind"] == "dismiss"
            assert control["states"] == ["hidden", "first_use_whole_core", "first_use_split_voice", "dismissed"]
            named = ("id", "element", "label", "kind", "states")
            control = dict(control, **{key: expected_rows[cid][key] for key in named})
        assert cid not in rows, cid
        rows[cid] = control
    assert len(rows) == 455
    assert rows.keys() == expected_rows.keys(), rows.keys() ^ expected_rows.keys()
    for cid, row in expected_rows.items():
        assert row == rows[cid], (cid, row, rows[cid])
    assert native["excluded"] == planning["excluded"]
    print("Compiled stock-455 agrees field by field with stock-453 plus both source-drawn jacks.")
    print("ULTRA taxonomy: stock-455 first-use core modes vs stock-453 viewport and persistence states.")
    print("One action reconciled by geometry and behavior: notices.ultra_first_use_dismiss ↔ notices.ultra_notice_dismiss.")


def expected():
    subprocess.run(
        ["sha256sum", "-c", str(STOCK.with_suffix(".sha256"))], cwd=Path.home(), check=True
    )
    stock = read(STOCK)
    assert len(stock["controls"]) == 453
    assert STOCK.with_name("ca-72-stock-453-source-commit.txt").read_text().strip() == SUPPLEMENT
    art = (PANEL / "art.rs").read_text()
    strip = (PANEL / "strip.rs").read_text()
    assert "art::LH_X + 20.0, PANEL_H + 78.0" in strip
    left = float(re.search(r"const LH_X: f64 = (\d+)", art)[1]) + 20
    x = left + float(re.search(r"const LH_JACK: f64 = (\d+)", art)[1])
    rows = re.search(r"const LH_ROWS: .*? = \[(.+)\];", art)[1]
    assert "jack(s, 22.0, true);" in art
    assert "opacity='0.5'" in art
    assert "LH_ROWS" in art and ".map(|y| (lx + LH_JACK, ly + y, 22.0, true))" in art
    lower = (PANEL.parent / "examples/export_lower_3d.rs").read_text()
    assert "art::jacks(arrangement)" in lower
    assert '.zip(["glide_jack", "decay_jack", "velocity_jack"])' in lower
    for name, offset in zip(("glide", "decay"), map(float, rows.split(",")), strict=True):
        cid = f"{name}_jack"
        pos = [x, 925 + 78 + offset]
        stock["controls"].append(dict(
            id=cid, label=cid.replace("_", " ").upper(), kind="jack", param=[],
            surface="wheels", element=cid, states=["inactive"], pos=pos,
            hit=bounds(pos, 44, 44),
        ))
    interact = (PANEL / "interact.rs").read_text().split("pub fn hit(", 1)[1].split("\n}", 1)[0]
    velocity = (PANEL / "strip/velocity.rs").read_text()
    editor = (PLUGIN / "editor.rs").read_text()
    dispatch = editor.split("    fn press(&mut self, modifiers:", 1)[1].split("    fn press_target(", 1)[0]
    assert all(token in interact for token in ("arrangement.controls", "POWER_BOUNDS", "GRIP"))
    assert "jacks" not in interact and "LH_JACK" not in dispatch
    assert "self.velocity_press((x, y))" in dispatch
    assert "(x - jx).hypot(y - jy) <= JACK_R + 10.0" in velocity
    velocity_at = float(re.search(r"const LH_VELOCITY: f64 = (\d+)", art)[1]) + 925 + 78
    for c in stock["controls"][-2:]:
        assert abs(velocity_at - c["pos"][1]) > 22 + 10
        print(f"  {c['id']}: art centre {c['pos']}; half-opacity nut; no parameter; outside VELOCITY hit.")
    print("Stock omissions: inert GLIDE and DECAY jack fixtures, now mapped at their source positions.")
    check_compiled_stock(stock)
    layout = source_geometry(stock)
    table = {c["id"]: c for c in stock["controls"]}
    dialog_replay(table)
    keyboard_replay(table)
    centres = read(DESIGN / "concept/upper.toml")["centres"]
    assert centres.keys() == {c["id"] for c in table.values() if c["surface"] == "upper"}
    for cid, pos in centres.items():
        translate(table[cid], pos)
    for control in stock["controls"]:
        if control["surface"] == "rail":
            rail_geometry(control)
        elif control["id"] == "standalone.tempo":
            control["hit"] = bounds(control["pos"], 261, 82)
    upper_geometry(table)
    assert "key_y <= key_h / 2.0 + 6.0" in strip and "w / 2.0 + 4.0" in strip
    for variant, window_w, count in (("KEYS",1682,12),("KEYS_FX",1582,13)):
        body = strip.split(f"const {variant}:",1)[1].split("];",1)[0]
        keys = [(float(x),float(w),label) for x,w,label in
                re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)",body)]
        assert len(keys)==count
        assert f"(262.0, RAIL_Y - 25.0, {window_w}.0, 50.0)" in strip
        last = 0
        for x,w,label in keys:
            assert x-w/2-4 >= last, (variant,label)
            last = x+w/2+4
            assert last <= WIDTH, (variant,label)
        print(f"{variant} source rail: {count} keys, ±37 y strip; name [262,{262+window_w})")
    render = (PANEL / "render.rs").read_text()
    assert "hidden: !scene.shape[n].continuous" in render and "hidden: t.inert" in render
    assert 'silent && c.param == "feedback"' in render
    assert "if o.hidden {" in (PANEL / "ultra.rs").read_text()
    print("Conditional fixtures: TIMED hidden away from LO, MOD hidden in stepped mode, silent FEEDBACK dimmed.")
    return stock, layout


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def emit_manifest(data):
    lines = ["# Glacier Optics preview inventory. Dynamic rows use source-owned templates.",
             "[excluded]"]
    lines.extend(f"{k} = {quote(v)}" for k, v in data["excluded"].items())
    for control in data["controls"]:
        lines += ["", "[[controls]]"]
        lines += [f"{k} = {quote(v)}" for k, v in control.items()]
    return "\n".join(lines) + "\n"


def emit_layout(data, official):
    centres = {c["id"]: c["pos"] for c in data["controls"] if c["surface"] == "upper"}
    lines = ["# GPL-3.0-or-later. Official control kinds and sizes with themed centres.",
             f'format = {official["format"]}', f'controls = {official["controls"]}', "", "[fixtures]"]
    for field, cid in (("power", "power"), ("lamp", "power_lamp"), ("overload", "overload"),
                       ("ultra", "quality_indicator"), ("phones", "phones")):
        x, y = centres[cid]
        radius = official["fixtures"][field][2:] if field == "phones" else []
        lines.append(f"{field} = {quote([x, y - TOP, *radius])}")
    for field in ("plate", "screws"):
        lines.append(f"{field} = {quote(official['fixtures'][field])}")
    for c in official["control"]:
        x, y = centres[c["param"]]
        lines.extend(["", "[[control]]"])
        lines += [f"{k} = {quote([x, y - TOP] if k == 'at' else v)}" for k, v in c.items()]
    return "\n".join(lines) + "\n"


def check(data, actual):
    ids = [c["id"] for c in actual["controls"]]
    elements = [c["element"] for c in actual["controls"]]
    params = [p for c in actual["controls"] for p in c["param"]]
    params_source = (PLUGIN / "params.rs").read_text().split("pub struct Ca72Params {", 1)[1].split("\n}", 1)[0]
    lfo_source = (PLUGIN / "lfo.rs").read_text()
    field_ids = r'#\[id = "([^"]+)"\]'
    declared = set(re.findall(field_ids, params_source))
    for prefix, struct in re.findall(r'\bnested\(id_prefix = "(lfo[1-4])", [^\n]+\n\s+pub \w+: crate::lfo::(\w+)', params_source):
        body = lfo_source.split(f"pub struct {struct} {{", 1)[1].split("\n}", 1)[0]
        declared.update(f"{prefix}_{field}" for field in re.findall(field_ids, body))
    expected_controls = {c["id"]: c for c in data["controls"]}
    duplicate = [k for items in (ids, elements, params) for k, n in Counter(items).items() if n > 1]
    missing = sorted(expected_controls.keys() - set(ids))
    extra = sorted(set(ids) - expected_controls.keys())
    unmapped = [c["id"] for c in actual["controls"] if c["id"] in expected_controls
                and c != expected_controls[c["id"]]]
    print(f"{len(ids)} placements; {len(params)} mapped parameter declarations; "
          f"{sum(not c['param'] for c in actual['controls'])} non-parameter placements")
    print(f"missing {len(missing)}, duplicate {len(duplicate)}, extra {len(extra)}, unmapped {len(unmapped)}")
    assert not (missing or duplicate or extra or unmapped), (missing, duplicate, extra, unmapped)
    assert actual["excluded"] == data["excluded"]
    assert set(params) | actual["excluded"].keys() == declared
    assert not set(params) & actual["excluded"].keys()
    print(f"{len(declared)} parameter declarations including exclusions: {', '.join(actual['excluded'])}")
    for name, count in sorted(Counter(c["surface"] for c in actual["controls"]).items()):
        print(f"  {name}: {count}")
    controls_source = (PANEL / "controls.rs").read_text()
    panel = controls_source.split("pub const CONTROLS:", 1)[1].split("\n];", 1)[0]
    count = int(re.search(r"\[Control; (\d+)\]", panel)[1])
    columns = controls_source.split("const LFO_COLUMNS:", 1)[1].split("\n];", 1)[0]
    lfo_columns = re.findall(r'"(lfo[1-4]_[a-z]+)"', columns)
    panel_ids = re.findall(r'^    (?:[a-z_]+\(\s*"|param: ")([\w]+)"', panel, re.M)
    panel_ids += re.findall(r'^        param: "(\w+)"', panel, re.M)
    panel_ids += [lfo_columns[10*int(col)+int(row)]
                  for col, row in re.findall(r'LFO_COLUMNS\[(\d)\]\[(\d)\]', panel)]
    assert len(panel_ids) == len(set(panel_ids)) == count
    assert set(panel_ids) <= set(ids), sorted(set(panel_ids) - set(ids))
    print(f"All {count} live panel control table IDs present.")
    print("Verified IDs: " + " ".join(ids))
    print("Stock-supplement source differences:")
    print(git("diff", "--stat", SUPPLEMENT, "HEAD", "--", "crates/ca72-panel/src", "crates/ca72-plugin/src"))
    print("Exact commit ships the same panel/editor implementation as its pinned origin/main base.")
    assert not git("diff", "--name-only", BASE, "HEAD", "--", "crates/ca72-panel/src", "crates/ca72-plugin/src")
    print("Runtime Params::param_map, Arrangement and native hits require the committed Rust test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", type=Path, help="Write candidate manifest and layout to an external directory")
    parser.add_argument("--manifest", type=Path, default=DESIGN / "controls.toml")
    args = parser.parse_args()
    print(f"Source commit {git('rev-parse', 'HEAD')}")
    print(f"Stock supplement {SUPPLEMENT}; pinned editor base {BASE}")
    data, official = expected()
    if args.emit:
        args.emit.mkdir(parents=True, exist_ok=True)
        (args.emit / "controls.toml").write_text(emit_manifest(data))
        (args.emit / "layout.toml").write_text(emit_layout(data, official))
    else:
        check(data, read(args.manifest))
        assert (DESIGN / "layout.toml").read_text() == emit_layout(data, official)
