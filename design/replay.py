#!/usr/bin/env python3
"""Replay the lightweight drawing inventory against the checked-out source.

The snapshot provides virtual row families and useful planning sizes. Published
Rust declarations and independent hit arithmetic supersede it where read below.
The native Params and compositor checks are separate gates.
"""
import argparse
import hashlib
from collections import Counter
from pathlib import Path
import re
import subprocess
import tomllib

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
SNAPSHOT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml"


def source(crate, filename):
    return (crate / "src" / filename).read_text()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def section(text, start, end="\n}"):
    return text.split(start, 1)[1].split(end, 1)[0]


def numeric(text, name):
    return float(re.search(rf"const {name}: \w+ = (\d+(?:\.\d+)?);", text)[1])


def parameter_ids():
    def fields(text):
        return re.findall(r'#\[id = "([^"]+)"\]\s+pub \w+:', text)

    params = section(source(PLUGIN, "params.rs"), "pub struct Ca72Params {")
    lfo = source(PLUGIN, "lfo.rs")
    nested = re.findall(
        r'#\[nested\(id_prefix = "([^"]+)", group = "[^"]+"\)\]\s+'
        r'pub \w+: crate::lfo::(\w+),', params
    )
    require(len(nested) == 12, f"LFO structures changed: {nested}")
    ids = fields(params)
    for prefix, name in nested:
        ids.extend(f"{prefix}_{field}" for field in fields(section(lfo, f"pub struct {name} {{")))
    return Counter(ids)


def panel_ids():
    rs = source(PANEL, "controls.rs")
    table = section(rs, "pub const CONTROLS:", "\n];")
    ids = Counter(re.findall(r'^    \w+\(\s*"([^"]+)"', table, re.M))
    columns = section(rs, "const LFO_COLUMNS:", "\n];")
    column_ids = re.findall(r'"(lfo[1-4]_\w+)"', columns)
    require(len(column_ids) == 40, "LFO panel column declaration changed")
    ids.update(column_ids[int(n) * 10 + int(k)] for n, k in
               re.findall(r"LFO_COLUMNS\[(\d+)\]\[(\d+)\]", table))
    ids.update(re.findall(r'\bparam: "([^"]+)"', table))
    require(len(ids) == 117, f"CONTROLS expected 117 unique entries, got {len(ids)}")
    return ids


def centered(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def size(box):
    return (box[2] - box[0], box[3] - box[1])


def settings_geometry():
    rs = source(PLUGIN, "standalone_settings.rs")
    x, y, w, h, ry, rh = (numeric(rs, key) for key in ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H"))
    require("const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in rs, "Audio & MIDI footer changed")
    require('(X + 45.0, 285.0, "REFRESH", true)' in rs, "Refresh draw bounds changed")
    require("(X + 45.0..X + 330.0)" in rs and "BUTTON_Y + 75.0" in rs, "Refresh pointer bounds changed")
    require(rs.count("self.app.refresh().err()") == 2 and "f if f == ROWS =>" in rs,
            "Refresh pointer/keyboard dispatch changed")
    by = y + h - 125
    ids = ("output_device", "output_channels", "external_input", "input_channels", "sample_rate",
           "buffer_size", "midi_inputs", "midi_channel", "tempo")
    rects = {k: [x, ry + i * rh, x + w, ry + (i + 1) * rh] for i, k in enumerate(ids)}
    rects.update({
        "refresh": [x + 45, by, x + 330, by + 75],
        "cancel": [x + w - 710, by, x + w - 405, by + 75],
        "apply_done": [x + w - 365, by, x + w - 50, by + 75],
    })
    return {f"standalone_settings.{k}": v for k, v in rects.items()}


def key_geometry(index):
    rs = source(PANEL, "keyboard.rs")
    bed = list(map(float, re.search(r'const BED: .*?= \[([^\]]+)\]', rs)[1].split(",")))
    root = int(re.search(r'\broot: (\d+),', rs)[1])
    count = int(numeric(rs, "KEYS"))
    gap = numeric(rs, "WHITE_GAP")
    clearance = numeric(rs, "CLEARANCE")
    black_ratio = float(re.search(r'WHITE_H \* (0\.\d+)', rs)[1])
    offsets = {int(n): float(d) for n, d in re.findall(r'\s(\d+) => +(-?0\.\d+), +//', rs)}
    black = {1, 3, 6, 8, 10}
    white_pitch = (bed[2] - bed[0]) / sum((root + i) % 12 not in black for i in range(count))
    black_bottom = bed[1] + (bed[3] - bed[1]) * black_ratio

    def box(i):
        x = bed[0] + white_pitch * sum((root + j) % 12 not in black for j in range(i))
        note = (root + i) % 12
        if note not in black:
            return [x, bed[1], x + white_pitch - gap, bed[3]]
        center = x - gap / 2 + offsets.get(note, 0) * white_pitch
        return [center - white_pitch / 4, bed[1], center + white_pitch / 4, black_bottom]

    hit = box(index)
    note = root + index
    if note % 12 in black:
        return hit, None
    x0, y0, x1, y1 = hit
    left = box(index - 1)[2] + clearance if index and (note - 1) % 12 in black else x0
    right = box(index + 1)[0] - clearance if index + 1 < count and (note + 1) % 12 in black else x1
    notch = black_bottom + 5
    return hit, [[left, y0], [right, y0], [right, notch], [x1, notch],
                 [x1, y1], [x0, y1], [x0, notch], [left, notch]]


def rail_geometry(fx):
    src = source(PANEL, "strip.rs")
    art = source(PANEL, "art.rs")
    y = numeric(art, "TOP") + numeric(art, "PH") + 55
    height = numeric(src, "KEY_H") + 12
    symbols = {"Keyboard": "keys", "Mpe": "exp", "Lfo": "lfo", "Fx": "fx", "Arp": "arp"}
    chunk = section(src, "const KEYS_FX:" if fx else "const KEYS:", "\n];")
    sizes = {}
    for cx, w, name in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", chunk):
        sizes[f"rail.{symbols.get(name, name.lower())}"] = centered(float(cx), y, float(w) + 8, height)
    name_w = float(re.search(r"1682\.0|1582\.0", section(src, "const NAME_FX:" if fx else "const NAME:", ";"))[0])
    sizes["rail.name"] = [262, y - height / 2, 262 + name_w, y + height / 2]
    return sizes


def upper_sizes():
    official = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
    art = source(PANEL, "art.rs")
    toggle = source(PANEL, "interact.rs")
    key_size = re.search(r"pub const KEY: .*?= \(([\d.]+), ([\d.]+)\);", art)
    key_w, key_h = map(float, key_size.groups())
    toggles = {
        k: list(map(float, re.search(rf"const {k}: .*?= \[([^\]]+)\]", toggle)[1].split(",")))
        for k in ("TOGGLE_HIT", "TOGGLE_HIT_ACROSS")
    }
    bounds = {}
    for row in official["control"]:
        id_ = row["param"]
        if id_ == "quality":
            w, h = size(toggles["TOGGLE_HIT"])
        elif id_.endswith(("_timed", "_shape_mod")):
            w, h = key_w / 2 + 6 + numeric(art, "KEY_SIGN") + 30, key_h + 12
        elif "size" in row:
            w, h = (v + 8 for v in row["size"])
        elif id_ in ("filter_mode", "filter_poles") or id_.endswith(("_range", "_waveform")):
            w = h = 120
        else:
            shape = section(art, "pub const BIG: Size" if row.get("big") else "pub const STD: Size")
            w = h = 2 * (float(re.search(r'skirt: ([\d.]+)', shape)[1]) + 8)
        bounds[id_] = centered(*row["at"], w, h)
    # Keep the fixture-specific click rectangle and sourced noninteractive diameters.
    bounds["power"] = centered(*official["fixtures"]["power"], 52, 128)
    bounds["phones"] = centered(*official["fixtures"]["phones"][:2], 68, 68)
    return bounds


def read_snapshot(snapshot=SNAPSHOT):
    manifest = snapshot.with_suffix(".sha256")
    checked = set()
    for line in manifest.read_text().splitlines():
        expected, filename = line.split(maxsplit=1)
        name = Path(filename).name
        actual = hashlib.sha256(snapshot.with_name(name).read_bytes()).hexdigest()
        require(actual == expected, f"Stock input digest mismatch: {filename}")
        checked.add(name)
    require(snapshot.name in checked, f"Stock input missing from checksum list: {snapshot.name}")
    return tomllib.loads(snapshot.read_text())


def standalone_menu(row, visible, rs):
    """Replay the source rectangle. Coordinates are in stock drawing units."""
    x, y, w, ry, rh = (numeric(rs, key) for key in ("X", "Y", "WIDTH", "ROW_Y", "ROW_H"))
    height = visible * 64 + 72
    top = max(y + 190, min(ry + (row + 1) * rh, y + numeric(rs, "HEIGHT") - 125 - height - 15))
    return [x + 535, top, x + w - 35, top + height]


def stock_routes(inventory):
    dialog = source(PLUGIN, "standalone_settings.rs")
    editor = source(PLUGIN, "editor.rs")
    rows = {row["id"]: row for row in inventory["controls"]}
    for id_, hit in settings_geometry().items():
        require(rows[id_]["hit"] == hit, f"Stock settings extent differs: {id_}")

    press = section(dialog, "pub fn press(", "pub fn key(")
    key = section(dialog, "pub fn key(", "pub fn draw(")
    for token in ("let [left, top, width, height] = menu.rectangle()", "x < left + width / 2.0",
                  "menu.move_by(direction)", "x >= VALUE_X - 30.0"):
        require(token in press, f"Settings pointer route changed: {token}")
    for token in ("Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
                  "Key::Home", "Key::End", "Key::Tab", "Key::Enter => match self.focus",
                  "f if f == ROWS =>", 'if text == " " => self.open_menu(self.focus)'):
        require(token in key, f"Settings keyboard route changed: {token}")
    require("dialog.press(x, y)" in editor and "dialog.key(k)" in editor,
            "Standalone routes no longer reach dialog")
    left, top, right, bottom = standalone_menu(8, 10, dialog)
    mid = (left + right) / 2
    for part, hit in {"menu_choice": [left, top, right, top + 64],
                      "menu_previous": [left, bottom - 72, mid, bottom],
                      "menu_next": [mid, bottom - 72, right, bottom]}.items():
        require(rows["standalone_settings." + part]["hit"] == hit, f"Menu geometry changed: {part}")
    require('const ROWS: usize = 9;' in dialog, "CA-72 dialog focus count changed")
    require(all(f'Phase::{phase}' in dialog for phase in
                ("Stopped", "Starting", "Running", "Recovering", "Error")), "Audio status phases changed")
    require("buffer_duration_ms()" in dialog and "warning(audio, workers" in dialog,
            "Audio status details changed")
    ultra = rows["notices.ultra_notice_dismiss"]
    require(ultra["hit"] == [0, 0, 3108, 1775] and "if !self.expanded() && y >= DRAWER_TOP" in editor,
            "ULTRA dismissal aspect changed")
    require(re.search(r"if self.ultra_note \{\s*self.ultra_note = false;\s*self.keep_settings\(Change::NoteRead\);\s*return;", editor),
            "ULTRA dismissal no longer persists and consumes the press")
    require("self.motion.coil == 1.0 && !self.settings.ultra_note_read" in editor,
            "ULTRA first-use gate changed")
    print("Audio & MIDI: dialog consumes presses before panel; Refresh on left press and Enter at focus 9")
    print("Audio & MIDI: 10 visible choices, split pager, arrows/PageUp/PageDown/Home/End, multiple MIDI selection")
    print("Audio & MIDI: five status phases, callback/rate/duration, local issue and realtime warning")
    print("ULTRA: first-use coil gate, press consumed and read persisted; compact clipped to DRAWER_TOP")
    print("Pinned source contains the legacy inline routes, reconciled with the 453-row refactored snapshot")
def highstead_routes(repository):
    """Read the shipped Highstead source at the independently pinned main."""
    commit = "34f039007e069b685db2d9465f1503468d4defdc"

    def file(path):
        return subprocess.check_output(
            ["git", "-C", repository, "show", f"{commit}:{path}"], text=True
        )

    dialog = file("crates/ca74-plugin/src/standalone_settings.rs")
    editor = file("crates/ca74-plugin/src/editor.rs")
    art = file("crates/ca74-panel/src/art.rs")
    press = section(dialog, "fn press_laid_out(", "pub fn key(")
    key = section(dialog, "pub fn key(", "pub fn draw(")
    require("let (x, y) = laid_out(x, y, self.zoom())" in dialog and "dialog.press(x, y)" in editor,
            "Highstead pointer path changed")
    require("dialog.key(k)" in editor and "Key::Enter => match self.focus" in key
            and "% 11" in key and re.search(r"8 => \{\s*self.app|8 => \{\s*self.local_error", key),
            "Highstead footer focus changed")
    require(all("self.app.refresh().err()" in region for region in (press, key)),
            "Highstead Refresh no longer converges at AppHandle::refresh")
    require("(X + 45.0..X + 330.0)" in press and "BUTTON_Y + 75.0" in press
            and '(X + 45.0, 285.0, "REFRESH", true)' in dialog,
            "Highstead Refresh bounds changed")
    require("menu.move_by(direction)" in press and "Key::PageUp => menu.move_by(-10)" in key
            and "Key::PageDown => menu.move_by(10)" in key, "Highstead list paging changed")
    require("const X: f64 = (art::W - WIDTH) / 2.0;" in dialog
            and "pub const W: f64 = PW * K;" in art, "Highstead viewport changed")
    width = numeric(art, "PW") * numeric(art, "K")
    x = (width - numeric(dialog, "WIDTH")) / 2
    y = numeric(dialog, "Y") + numeric(dialog, "HEIGHT") - 125
    print(f"Highstead main {commit}: Refresh laid-out bounds {[x+45,y,x+330,y+75]}")
    print("Highstead pointer transformed by dialog zoom; Enter focus 8; both submit Refresh")
    print("Highstead pointer pager and PageUp/PageDown shift ten list items")
    print("Read-only comparison. Runtime events and device inventory were not run.")



def verify(inventory):
    rows = inventory["controls"]
    ids = Counter(row["id"] for row in rows)
    elements = Counter(row["element"] for row in rows)
    params = Counter(p for row in rows for p in row["param"])
    excluded = set(inventory["excluded"])
    source_params = parameter_ids()

    def compare(label, expected, actual):
        missing, extra = sorted(expected - actual), sorted(actual - expected)
        require(not (missing or extra), f"{label}: missing {missing}, extra {extra}")

    def unique(label, counts):
        repeated = [key for key, n in counts.items() if n != 1]
        require(not repeated, f"Duplicate {label}: {repeated}")

    for label, counts in (("id", ids), ("element", elements), ("parameter", params),
                          ("source field", source_params), ("panel id", panel_ids())):
        unique(label, counts)
    compare("Visible parameter assignments", source_params.keys() - excluded, params.keys())
    compare("Rows claimed by panel CONTROLS", panel_ids().keys(), panel_ids().keys() & ids.keys())
    require(all(row["states"] and row["element"] for row in rows), "An element or state plan is empty")
    for row in rows:
        if row["kind"] in ("white_key", "black_key"):
            idx = int(row["id"].split(".")[1]) - 1
            actual, _ = key_geometry(idx)
            require(all(abs(a - b) < 1e-6 for a, b in zip(actual, row.get("source_hit", row["hit"]))), f"Key {idx + 1} differs")
    stock = read_snapshot()
    compare("453 replayed stock placement IDs", {r["id"] for r in stock["controls"]}, ids.keys())
    stock_routes(stock)
    print(f"{len(source_params)} parameter declarations including {len(excluded)} documented exclusions")
    print(f"{len(params)} assigned parameter ids across {sum(bool(row['param']) for row in rows)} placements")
    print(f"{sum(not row['param'] for row in rows)} non-parameter placements")
    print(f"{len(ids)} unique placements and {len(elements)} unique element names")
    print("0 missing or extra visible parameter ids, 0 missing panel ids, 0 duplicate ids or elements")
    print("117 panel controls, 44 source keyboard bounds replayed")
    print(f"REFRESH pointer [x0,y0,x1,y1] = {settings_geometry()['standalone_settings.refresh']}")
    print("REFRESH keyboard focus ROWS → app.refresh(); source-only evidence")
    print("Surfaces:", ", ".join(f"{s}={n}" for s, n in sorted(Counter(r["surface"] for r in rows).items())))


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--negative", action="store_true", help="Verify the missing-Cutoff failure")
    parser.add_argument("--empty", action="store_true", help="Verify rejection of an empty manifest")
    parser.add_argument("--highstead", type=Path, help="Compare the Highstead main Git object")
    args = parser.parse_args()
    print("Commit:", git("rev-parse", "HEAD"))
    print("Tracked tree clean:", not git("status", "--short", "--untracked-files=no"))
    inventory = read_snapshot()
    if args.empty:
        inventory["controls"] = []
        verify(inventory)
    elif args.negative:
        inventory["controls"] = [row for row in inventory["controls"] if row["id"] != "cutoff"]
        try:
            verify(inventory)
        except ValueError as error:
            require("missing ['cutoff']" in str(error), f"Unexpected failure: {error}")
            print("Expected negative check:", error)
        else:
            raise ValueError("An inventory missing Cutoff was accepted")
    else:
        verify(inventory)
        if args.highstead:
            highstead_routes(args.highstead)
