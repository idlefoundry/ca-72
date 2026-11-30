"""Read the current checkout and cross-check the drawing inputs without a Cargo build."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
BASE = "a561a27e135c699823a4360534b3fca5af26348a"
STOCK = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml"
PANEL = ROOT / "crates/ca72-panel/src"
PLUGIN = ROOT / "crates/ca72-plugin/src"


def source(path):
    return path.read_text()


def checked_equal(name, want, got):
    if want != got:
        raise SystemExit(f"{name}\n  source {want!r}\n  drawing {got!r}")


def check_manifest(reference, candidate):
    for key in ("id", "element", "param"):
        values = (
            [p for c in candidate["controls"] for p in c[key]]
            if key == "param" else [c[key] for c in candidate["controls"]]
        )
        duplicates = sorted(k for k, count in Counter(values).items() if count > 1)
        checked_equal(f"duplicate {key}", [], duplicates)
    want = {c["id"]: c for c in reference["controls"]}
    got = {c["id"]: c for c in candidate["controls"]}
    checked_equal("missing IDs", [], sorted(want.keys() - got.keys()))
    checked_equal("extra IDs", [], sorted(got.keys() - want.keys()))
    checked_equal("unmapped entries", [], sorted(k for k in want if want[k] != got[k]))
    checked_equal("exclusions", reference["excluded"], candidate["excluded"])
    return got


def rust_body(rust, struct):
    return rust.split(f"pub struct {struct} {{", 1)[1].split("\n}", 1)[0]


def parameter_ids():
    ids = r'#\[id\s*=\s*"([^"]+)"\]'
    params = rust_body(source(PLUGIN / "params.rs"), "Ca72Params")
    found = re.findall(ids, params)
    nested = re.findall(r'#\[nested\(id_prefix = "(\w+)"[^\]]+\]\s+pub \w+: crate::lfo::(\w+)', params)
    for prefix, kind in nested:
        found.extend(prefix + "_" + name for name in re.findall(ids, rust_body(source(PLUGIN / "lfo.rs"), kind)))
    checked_equal("duplicate source parameter", len(found), len(set(found)))
    return set(found)


def source_dialog():
    rust = source(PLUGIN / "standalone_settings.rs")
    constants = {}
    for name, expr in re.findall(r"^const (\w+): f64 = ([\w .+*-]+);", rust, re.M):
        if name in ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H", "VALUE_X", "NEXT_X", "BUTTON_Y"):
            constants[name] = eval(expr, {"__builtins__": {}}, constants)
    return rust, constants


def dialog_bounds(row, visible, c):
    x, y, w, _, ry, rh, vx, _, by = (c[k] for k in
        ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H", "VALUE_X", "NEXT_X", "BUTTON_Y"))
    h = visible * 64 + 72
    t = max(y + 190, min(ry + (row + 1) * rh, by - h - 15))
    return vx - 25, t, x + w - 35, t + h


def check_dialog(controls):
    rust, c = source_dialog()
    for fragment in (
        "x >= VALUE_X - 30.0", "self.focus = row;", "self.app.refresh().err()",
        "f if f == ROWS =>", "f if f == ROWS + 1 => return true",
        "f if f == ROWS + 2 => return self.finish_or_apply()",
        "let direction = if x < left + width / 2.0 { -10 } else { 10 }",
        "Key::PageDown => menu.move_by(10)", "Key::PageUp => menu.move_by(-10)",
        "let height = self.visible() as f64 * 64.0 + 72.0;",
        "top: highlighted.saturating_sub(9)", "self.top = self.highlighted - 9;",
    ):
        if fragment not in rust:
            raise SystemExit(f"Audio & MIDI source changed at {fragment!r}")
        print(f"Audio & MIDI source: {fragment}")
    x, w, ry, rh, by = (c[k] for k in ("X", "WIDTH", "ROW_Y", "ROW_H", "BUTTON_Y"))
    press = rust.split("pub fn press", 1)[1].split("pub fn key", 1)[0]
    draw = rust.split("for (button,", 1)[1].split("if let Some(menu)", 1)[0]
    for name, left, right, draw_width in (
        ("refresh", "X + 45.0", "X + 330.0", 285),
        ("cancel", "X + WIDTH - 710.0", "X + WIDTH - 405.0", 305),
        ("apply_done", "X + WIDTH - 365.0", "X + WIDTH - 50.0", 315),
    ):
        assert f"({left}..{right}).contains(&x)" in press
        draw_prefix = f"{left}, {draw_width}.0,"
        assert draw_prefix in " ".join(draw.split())
        a, b = (eval(expr, {"__builtins__": {}}, c) for expr in (left, right))
        rect = [a, by, b, by + 75]
        checked_equal(name, rect, controls[f"standalone_settings.{name}"]["hit"])
        print(f"Audio & MIDI draw and press {name}: {rect}")
    definitions = ("output_device", "output_channels", "external_input", "input_channels",
                   "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo")
    for row, name in enumerate(definitions):
        rect = [x, ry + row * rh, x + w, ry + (row + 1) * rh]
        checked_equal(name, rect, controls[f"standalone_settings.{name}"]["hit"])
    l, t, r, b = dialog_bounds(8, 10, c)
    for name, rect in (
        ("choice", [l, t, r, t + 64]),
        ("previous", [l, b - 72, (l + r) / 2, b]),
        ("next", [(l + r) / 2, b - 72, r, b]),
    ):
        checked_equal(name, rect, controls[f"standalone_settings.menu_{name}"]["hit"])
        print(f"Audio & MIDI TEMPO menu {name}: {rect}")
    in_order("Audio & MIDI focus/key actions", rust.split("pub fn key", 1)[1],
             "Key::PageUp => menu.move_by(-10)", "Key::Home", "Key::End", "Key::Enter",
             "Choice::Midi", "Key::Tab => self.menu = None", "Key::Escape => return true",
             "Key::Tab =>", "Modifiers::SHIFT", "% (ROWS + 3)", "Key::ArrowDown",
             "Key::ArrowUp", "Key::ArrowLeft", "Key::ArrowRight", "Key::Enter",
             "self.app.refresh().err()", "self.finish_or_apply()")
    in_order("Audio status", rust.split("pub fn svg", 1)[1],
             "Phase::Running => \"RUNNING\"", "audio_thread::summary", "buffer_duration_ms()",
             "self.snapshot.actual_sample_rate", "self.snapshot.actual_buffer_frames",
             ".or_else(|| self.snapshot.error.clone())", ".or_else(|| self.validation().err())")
    print(f"Output-device first page bounds: {dialog_bounds(0, 10, c)}")
    print("From zero, Next highlights item ten at the bottom of the newly visible range 1–10.")


def section(rust, start, end):
    return rust.split(start, 1)[1].split(end, 1)[0]


def in_order(label, rust, *fragments):
    cursor = 0
    for fragment in fragments:
        at = rust.find(fragment, cursor)
        if at < 0:
            raise SystemExit(f"{label} changed near {fragment!r}")
        cursor = at + len(fragment)
        print(f"{label}: {fragment}")


def plugin_kit_materials():
    library = "crates/plugin-kit-materials/src/lib.rs"
    cargo = (PANEL.parent / "Cargo.toml").read_text()
    revision = re.search(r'plugin-kit-materials = .*?rev = "([a-f0-9]+)"', cargo)[1]
    cache = Path.home() / ".cargo/git/db"
    for kit in sorted(cache.glob("plugin-kit-*")):
        rendered = subprocess.run(["git", "--git-dir", str(kit), "show", f"{revision}:{library}"],
                                  capture_output=True, text=True, check=False)
        if rendered.returncode == 0:
            return rendered.stdout, revision
    raise SystemExit(f"plugin-kit materials {revision} is absent from {cache}")


def check_editor(controls):
    editor = source(PLUGIN / "editor.rs")
    in_order("Editor key ownership", section(editor, "fn keyed(", "impl Drop for Editing"),
             "self.quits(k)", "self.whats_new", "self.playing.key(k, allowed)", "dialog.key(k)",
             "self.rename_key(k)", "self.type_key(k)", "self.knob_key(k)", "self.fx_view.key(k)",
             "self.learning.list_key", "self.map_key(k)", "self.preset_keys_allowed()",
             "self.browser.step(by", "self.browser.key(k")
    press = section(editor, "fn press(&mut self, modifiers: Modifiers)", "fn press_target")
    in_order("Editor pointer ownership", press, "notes.press(x, y)", "dialog.press(x, y)",
             "!self.expanded() && y >= DRAWER_TOP", "self.knob_entry", "self.typing",
             "self.end_gestures()", "if self.ultra_note", "self.ultra_note = false",
             "self.keep_settings(Change::NoteRead)", "return;", "self.learning")
    in_order("First-use ULTRA", section(editor, "fn move_opening(", "fn ultra_note(&self)"),
             "self.motion.coil == 1.0", "!self.settings.ultra_note_read", "!self.ultra_note",
             "Settings::read(p).ultra_note_read", "Change::NoteRead", "self.ultra_note = true")
    checked_equal("ULTRA overlay inside keyboard dispatcher", False,
                  "ultra_note" in section(editor, "fn keyed(", "impl Drop for Editing"))
    checked_equal("ULTRA expanded viewport", [0, 0, 3108, 1775],
                  controls["notices.ultra_notice_dismiss"]["hit"])
    in_order("Conditional draw/hit", section(editor, "fn off_panel(", "fn drawer_span("),
             "self.page_shows()", "self.macros_show()", "TIMED_KEYS", "timed_inert",
             "MOD_KEYS", "!self.params.continuous(n)")
    in_order("Inert targets", section(editor, "fn operable(", "fn set_switch("),
             "self.params.doubled.value()", "!voices_inert", "!osc3_control_inert")
    in_order("PHONES fixed fixture", source(PANEL / "art.rs"),
             "PHONES jack has no parameter", "arrangement.phones", "opacity='0.5'", "jack(s, r, false)")
    checked_equal("PHONES target", False,
                  "phones" in section(source(PANEL / "interact.rs"), "pub fn hit(", "fn hit_control("))
    keyboard = source(PANEL / "keyboard.rs")
    in_order("Key hit priority", section(keyboard, "pub fn hit(", "pub struct"),
             "for dark in [true, false]", "black(note) != dark", "white_contains")
    keys = [c for c in controls.values() if c["id"].startswith("key.")]
    checked_equal("keyboard parts", {"white_key": 26, "black_key": 18},
                  dict(Counter(c["kind"] for c in keys)))
    digest, revision = plugin_kit_materials()
    print(f"plugin-kit materials {revision}: {sha256(digest.encode()).hexdigest()}")


def fixed_column_jacks():
    art = source(PANEL / "art.rs")
    strip = source(PANEL / "strip.rs")
    literal = lambda name: float(re.search(rf"const {name}: f64 = ([0-9.]+);", art)[1])
    lx, ly = re.search(r"LEFT_HAND: .*? = \(art::LH_X \+ ([0-9.]+), PANEL_H \+ ([0-9.]+)\)", strip).groups()
    x = literal("LH_X") + float(lx) + literal("LH_JACK")
    top = literal("TOP") + literal("PH") + float(ly)
    rows = re.search(r"LH_ROWS: .*? = \[([^\]]+)\];", art)[1]
    drawing = section(art, "pub fn jacks(", "fn wood(")
    in_order("Fixed jack placement", drawing, "LH_ROWS", "chain([&LH_VELOCITY])", "lx + LH_JACK, ly + y")
    radius = float(re.search(r"ly \+ y, ([0-9.]+), true", drawing)[1])
    in_order("Fixed jack appearance", section(art, "fn column(", "fn fluted("),
             "GLIDE and DECAY jacks have no parameter", "for y in LH_ROWS", "opacity='0.5'", "jack(s, 22.0, true)")
    for name, row in zip(("glide", "decay"), rows.split(","), strict=True):
        y = top + float(row)
        id = f"{name}_jack"
        print(f"Stock-453 omission reconciled: {id} centre ({x}, {y}) radius {radius}; dim and inert")
        yield dict(id=id, label=f"{name.upper()} JACK", kind="jack", param=[], surface="wheels",
                   element=id, states=["inactive"], pos=[x,y],
                   hit=[x-radius,y-radius,x+radius,y+radius])


def check_upper(controls):
    layout = tomllib.loads((PANEL.parent / "packs/official/layout.toml").read_text())
    top = float(re.search(r"pub const TOP: f64 = (\d+\.\d+)", source(PANEL / "art.rs"))[1])
    for control in layout["control"]:
        x, y = control["at"]
        checked_equal(control["param"], [x, y + top], controls[control["param"]]["pos"])
    for fixture, id in (("power", "power"), ("lamp", "power_lamp"), ("overload", "overload"),
                        ("ultra", "quality_indicator"), ("phones", "phones")):
        x, y, *_ = layout["fixtures"][fixture]
        checked_equal(id, [x, y + top], controls[id]["pos"])
    print(f"Upper: {len(layout['control'])} placed controls and five exact fixture centres")


def check_pinned():
    paths = [
        PANEL / n for n in ("art.rs", "arrangement.rs", "controls.rs", "interact.rs", "keyboard.rs",
                            "render.rs", "strip.rs", "notes.rs", "strip/arp.rs", "strip/fx.rs", "strip/lfo.rs",
                            "strip/macros.rs", "strip/mpe.rs", "strip/velocity.rs", "strip/worn.rs",
                            "presets.rs", "presets/drawer.rs", "learn.rs", "modulation.rs", "ultra.rs")
    ] + [
        PLUGIN / n for n in ("editor.rs", "editor/entry.rs", "editor/fx_pins.rs", "editor/lfo_page.rs",
                              "editor/macros.rs", "editor/mapping.rs", "fx_view.rs", "learning.rs",
                              "playing.rs", "standalone_settings.rs", "standalone_error.rs",
                              "params.rs", "lfo.rs", "engine.rs", "lib.rs")
    ]
    for path in paths:
        name = path.relative_to(ROOT)
        original = subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        checked_equal(str(name), sha256(original).hexdigest(), sha256(path.read_bytes()).hexdigest())
        print(f"pinned source unchanged {sha256(original).hexdigest()}  {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "design/controls.toml")
    args = parser.parse_args()
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), flush=True)
    subprocess.run(["sha256sum", "-c", str(STOCK.with_suffix(".sha256"))], cwd=Path.home(), check=True)
    canonical = tomllib.loads(STOCK.read_text())
    canonical["controls"].extend(fixed_column_jacks())
    controls = check_manifest(canonical, tomllib.loads(args.manifest.read_text()))
    placed = [p for c in controls.values() for p in c["param"]]
    exclusions = set(tomllib.loads(STOCK.read_text())["excluded"])
    checked_equal("exposed Param IDs", sorted(parameter_ids() - exclusions), sorted(placed))
    check_upper(controls)
    check_dialog(controls)
    check_pinned()
    check_editor(controls)
    fixtures = sum(not c["param"] for c in controls.values())
    print(f"{len(controls)} placements, {len(placed)} parameter IDs, {fixtures} non-parameter placements")
    print("0 missing, 0 duplicate, 0 extra, 0 unmapped against stock-453 plus the two source-derived fixed jacks")
    print("Source extraction checked parameter IDs, upper centres, keyboard and pointer routing, and Audio & MIDI action geometry.")
    print("Rust Params::param_map(), runtime hit testing and Blender exports require the next stage.")
    print("Surface counts:", sorted(Counter(c["surface"] for c in controls.values()).items()))
    print("Verified ids:", " ".join(sorted(controls)))


if __name__ == "__main__":
    main()
