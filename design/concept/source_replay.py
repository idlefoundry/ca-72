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
    print(f"Output-device first page bounds: {dialog_bounds(0, 10, c)}")
    print("From zero, Next highlights item ten at the bottom of the newly visible range 1–10.")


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
                            "render.rs", "strip.rs", "strip/arp.rs", "strip/fx.rs", "strip/lfo.rs",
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
    controls = check_manifest(tomllib.loads(STOCK.read_text()), tomllib.loads(args.manifest.read_text()))
    placed = [p for c in controls.values() for p in c["param"]]
    exclusions = set(tomllib.loads(STOCK.read_text())["excluded"])
    checked_equal("exposed Param IDs", sorted(parameter_ids() - exclusions), sorted(placed))
    check_upper(controls)
    check_dialog(controls)
    check_pinned()
    fixtures = sum(not c["param"] for c in controls.values())
    print(f"{len(controls)} placements, {len(placed)} parameter IDs, {fixtures} non-parameter placements")
    print("0 missing, 0 duplicate, 0 extra, 0 unmapped against the verified stock export")
    print("Independent text extraction covered parameter IDs, upper centres and the Audio & MIDI target geometry.")
    print("Rust Params::param_map(), runtime hit testing and Blender exports require the next stage.")
    print("Surface counts:", sorted(Counter(c["surface"] for c in controls.values()).items()))


if __name__ == "__main__":
    main()
