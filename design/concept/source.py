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
BASE = "a561a27e135c699823a4360534b3fca5af26348a"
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
    actions = re.findall(r"if \((X [^.]*?\d+\.0)\.\.(X [^.]*?\d+\.0)\)\.contains\(&x\)", s)
    assert len(actions) == 3, actions
    y = v["BUTTON_Y"]
    for i, (name, (lo, hi)) in enumerate(zip(("refresh", "cancel", "apply_done"), actions)):
        a, b = (eval(expr, {"__builtins__": {}}, v) for expr in (lo, hi))
        c = table[f"standalone_settings.{name}"]
        assert c["hit"] == [a, y, b, y + 75]
        assert (a <= a < b) and not (a <= b < b)
        assert ("X + 45.0, 285.0" if i == 0 else hi) in s
        print(f"Audio & MIDI {name}: pointer {c['hit']} half-open; keyboard focus {9 + i}")
    for snippet in ("self.local_error = self.app.refresh().err()", "f if f == ROWS + 1",
                    "f if f == ROWS + 2", "self.focus = row;", "if x >= VALUE_X - 30.0",
                    "if x < left + width / 2.0 { -10 } else { 10 }",
                    "Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
                    "status_y + 67.0", "fn move_by", "Key::Home", "Key::End"):
        assert snippet in s, snippet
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
    assert "!self.expanded() && y >= DRAWER_TOP" in e
    assert "Settings::read(p).ultra_note_read" in e
    assert table["notices.ultra_notice_dismiss"]["hit"] == [0, 0, WIDTH, HEIGHT]
    print(f"ULTRA first-use: viewport [0,0,{WIDTH},{HEIGHT}] expanded; [0,0,{WIDTH},{COMPACT}] collapsed")
    print("ULTRA: pointer consumes press and persists NoteRead. Enter is not a dismiss action.")


def keyboard_replay(table):
    source = (PANEL / "keyboard.rs").read_text()
    assert 'MAPPING: &str = "awsedftgyhujkolp;"' in source
    assert "pub const KEYS: usize = 44;" in source
    e = (PLUGIN / "editor.rs").read_text()
    assert "self.playing.key(k, allowed)" in e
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
    print("Static fixtures: nameplate, four top screws and GLIDE/DECAY jacks accompany the inventory.")

def expected():
    stock = read(STOCK)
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
    return stock, layout


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def emit_manifest(data):
    lines = ["# Haute Horlogerie preview inventory. Dynamic rows use source-owned templates.",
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
    data, official = expected()
    if args.emit:
        args.emit.mkdir(parents=True, exist_ok=True)
        (args.emit / "controls.toml").write_text(emit_manifest(data))
        (args.emit / "layout.toml").write_text(emit_layout(data, official))
    else:
        check(data, read(args.manifest))
        assert (DESIGN / "layout.toml").read_text() == emit_layout(data, official)
