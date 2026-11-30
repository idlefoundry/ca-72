#!/usr/bin/env python3
"""Compare the read-only planning snapshot, Rust source declarations and draft placements."""

import argparse
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path
import re
import tomllib

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
WIDTH, HEIGHT, CLOSED = 3108, 1775, 1041
OFFICIAL = ROOT / "crates/ca72-panel/packs/official/layout.toml"
PLUGIN = ROOT / "crates/ca72-plugin/src"
PANEL = ROOT / "crates/ca72-panel/src"
AUDIO = "standalone_settings."
REFRESH = AUDIO + "refresh"


def load(path):
    return tomllib.loads(path.read_text())


def upper_design():
    with (DESIGN / "upper.tsv").open() as f:
        return {r["id"]: (int(r["x"]), int(r["y"]), r["caption"])
                for r in csv.DictReader(f, delimiter="\t")}


def constant(source, key):
    return float(re.search(rf"const {key}: f64 = ([\d.]+);", source)[1])


def place(control, rect):
    l, t, r, b = rect
    return dict(control, hit=list(rect), pos=[(l + r) / 2, (t + b) / 2])


def translated(control, x, y):
    dx, dy = (x - control["pos"][0], y - control["pos"][1])
    l, t, r, b = control["hit"]
    return dict(control, pos=[x, y], hit=[l + dx, t + dy, r + dx, b + dy])


def audio_rectangles():
    source = (PLUGIN / "standalone_settings.rs").read_text()
    x, y, w, h, ry, step = (constant(source, key)
                            for key in ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H"))
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in source
    assert 'if (BUTTON_Y..BUTTON_Y + 75.0).contains(&y)' in source
    assert 'X + 45.0..X + 330.0' in source and '(X + 45.0, 285.0, "REFRESH", true)' in source
    assert re.search(r'f if f == ROWS => \{\s+self.local_error = self.app.refresh\(\).err\(\);',
                     source)
    button_y = y + h - 125
    rows = ("output_device", "output_channels", "external_input", "input_channels",
            "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo")
    rects = {AUDIO + name: (x, ry + i * step, x + w, ry + (i + 1) * step)
             for i, name in enumerate(rows)}
    rects.update({AUDIO + "audio_backend": (415, 270, 2690, 328),
                  AUDIO + "menu_choice": (895, 680, 2730, 744),
                  AUDIO + "tempo_source": (415, 1230, 2690, 1280),
                  AUDIO + "error": (415, 1290, 2690, 1460),
                  REFRESH: (x + 45, button_y, x + 330, button_y + 75),
                  AUDIO + "cancel": (x + w - 710, button_y, x + w - 405, button_y + 75),
                  AUDIO + "apply_done": (x + w - 365, button_y, x + w - 50, button_y + 75)})
    return rects


def adapt(snapshot):
    positions = upper_design()
    dialog = audio_rectangles()
    controls = []
    for row in snapshot["controls"]:
        key = row["id"]
        if row["surface"] == "upper":
            x, y, _ = positions[key]
            row = translated(row, x, y)
        if key == "quality":
            row["hit"] = [x - 58, y - 64, x + 29, y + 64]
        if key == "note_priority":
            x, y = row["pos"]
            row["hit"] = [x - 60, y - 44, x + 64, y + 48]
        if key in {"pitch_wheel", "mod_wheel"}:
            x = 114 if key == "pitch_wheel" else 254
            y = row["pos"][1] + 4
            row = place(row, (x-63, y-138.25, x+63, y+138.25))
        if row["surface"] == "macro" and key.endswith(".jack"):
            x, y = row["pos"]
            row = translated(row, x, y + 13)
        if row["surface"] == "macro" and key.endswith(".name"):
            l, t, r, b = row["hit"]
            row = dict(row, hit=[l-4, t-4, r+4, b+4])
        if row["surface"] == "lfo" and row["kind"] == "jack":
            x, y = row["pos"]
            row = place(row, (x-30,y-30,x+30,y+30))
        if row["surface"] == "lfo" and key.endswith("_mode"):
            x, y = row["pos"]
            y -= 11
            row = dict(row, pos=[x,y], hit=[x-60,y-44,x+64,y+48])
        if row["surface"] == "rail":
            l, t, r, b = row["hit"]
            if key != "rail.name":
                l, r = l - 4, r + 4
            row = dict(row, hit=[l, 943, r, 1017])
        if key == "phones":
            x, y = row["pos"]
            radius = load(OFFICIAL)["fixtures"]["phones"][2]
            row = place(row, (x-radius,y-radius,x+radius,y+radius))
        if key == "standalone.tempo":
            row = place(row, (269, 24, 530, 106))
        if key in {"standalone.typing", "standalone.midi", "standalone.panic"}:
            x = {"standalone.typing": 587, "standalone.midi": 687,
                 "standalone.panic": 787}[key]
            row = place(row, (x - 47, 28, x + 47, 102))
        if key in dialog:
            row = place(row, dialog[key])
        controls.append(row)
    controls.append(place(dict(id=REFRESH, label="REFRESH", kind="button", param=[],
                               surface="standalone_settings", element="standalone_settings/refresh",
                               states=["released", "focused", "pressed"]), dialog[REFRESH]))
    return {"excluded": snapshot["excluded"], "controls": sorted(controls, key=lambda r: r["id"])}


def write_manifest(manifest, path):
    lines = ["# Clear Shell '99 draft scene manifest. Rectangles are in 3108-unit editor coordinates.",
             "# See surfaces.md for modelled controls, conditional overlays, and template geometry.",
             "[excluded]"]
    lines.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in manifest["excluded"].items())
    for row in manifest["controls"]:
        lines += ["", "[[controls]]"]
        lines.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in row.items())
    path.write_text("\n".join(lines) + "\n")


def parameter_declarations():
    def struct(text, name):
        return re.search(rf"pub struct {name} \{{(.*?)\n\}}", text, re.S)[1]

    def ids(text):
        return re.findall(r'#\[id = "([^"]+)"\]', text)

    params = struct((PLUGIN / "params.rs").read_text(), "Ca72Params")
    nested = re.findall(r'#\[nested\(id_prefix = "([^"]+)"[^\n]+\n\s*pub \w+: crate::lfo::(\w+),', params)
    assert len(nested) == 12, nested
    lfo = (PLUGIN / "lfo.rs").read_text()
    all_ids = ids(params) + [f"{prefix}_{id_}" for prefix, type_ in nested
                             for id_ in ids(struct(lfo, type_))]
    assert len(all_ids) == len(set(all_ids))
    return set(all_ids)


def overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def dimensions(hit):
    return hit[2] - hit[0], hit[3] - hit[1]


def audit(snapshot, manifest, evidence):
    source = {r["id"]: r for r in snapshot["controls"]}
    target = {r["id"]: r for r in manifest["controls"]}
    assert len(source) == len(snapshot["controls"]) == 449
    assert len(target) == len(manifest["controls"]) == 450
    assert source.keys() | {REFRESH} == target.keys()
    assert len({c["element"] for c in target.values()}) == len(target)
    assert manifest["excluded"] == snapshot["excluded"]
    params = [param for c in target.values() for param in c["param"]]
    assert len(params) == len(set(params))
    declared = parameter_declarations()
    assert declared == set(params) | set(manifest["excluded"]), declared ^ set(params)
    upper = [c for c in target.values() if c["surface"] == "upper"]
    official = load(OFFICIAL)
    stock = {c["param"]: c for c in official["control"]}
    stock_centres = {key: (c["at"][0], c["at"][1] + 130) for key, c in stock.items()}
    for key, field in (("power", "power"), ("power_lamp", "lamp"), ("overload", "overload"),
                       ("quality_indicator", "ultra"), ("phones", "phones")):
        x, y, *_ = official["fixtures"][field]
        stock_centres[key] = (x, y + 130)
    for key, c in stock.items():
        if source[key]["kind"] == "switch":
            assert tuple(round(v,6) for v in dimensions(target[key]["hit"])) == tuple(
                round(v + 8,6) for v in c["size"]), key
    assert set(stock) | {"power", "power_lamp", "overload", "quality_indicator", "phones"} == {
        c["id"] for c in upper}
    assert set(upper_design()) == {c["id"] for c in upper}
    controls_source = (PANEL / "controls.rs").read_text()
    definitions = controls_source.split("pub const CONTROLS: [Control; 117] = [", 1)[1].split("\n];", 1)[0]
    panel_ids = re.findall(r'"([a-z][a-z_0-9]+)"', definitions)
    columns = controls_source.split("const LFO_COLUMNS:", 1)[1].split("\n];", 1)[0]
    panel_ids += re.findall(r'"(lfo[1-4]_[a-z_]+)"', columns)
    assert len(panel_ids) == len(set(panel_ids)) == 117, (len(panel_ids), len(set(panel_ids)))
    assert set(panel_ids) <= target.keys(), set(panel_ids) - target.keys()
    for c in target.values():
        l, t, r, b = c["hit"]
        x, y = c["pos"]
        assert 0 <= l < x < r <= WIDTH and 0 <= t < y < b <= HEIGHT, c["id"]
        if c["id"] == REFRESH:
            continue
        old = source[c["id"]]
        for field in ("param", "kind", "states", "surface", "element", "label"):
            assert old[field] == c[field], (c["id"], field)
        if c["surface"] != "standalone_settings":
            assert all(a + .0001 >= b for a, b in zip(dimensions(c["hit"]), dimensions(old["hit"]))), c["id"]
    exclusive = ("upper", "rail", "global", "keys", "wheels", "lfo", "macro", "exp", "arp", "fx", "fx_pins", "presets", "standalone")
    for surface in exclusive:
        rows = [c for c in target.values() if c["surface"] == surface]
        for a, b in combinations(rows, 2):
            if {a["kind"], b["kind"]} == {"white_key", "black_key"}:
                # keyboard::white_shape removes the overlapping parts of the AABBs.
                continue
            assert not overlap(a["hit"], b["hit"]), (a["id"], b["id"])
    for c in upper:
        assert 30 <= c["hit"][0] and c["hit"][2] <= WIDTH - 30 and 130 <= c["hit"][1] < c["hit"][3] <= 922, c["id"]

    with (evidence / "placement-comparison.tsv").open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(("surface", "id", "kind", "parameter_ids", "snapshot_hit",
                      "stock_upper_centre", "theme_hit", "default_hit_px", "compact_hit_px", "3840_hit_px",
                      "geometry_basis"))
        for key, c in sorted(target.items(), key=lambda item: (item[1]["surface"], item[0])):
            stock_centre = stock_centres.get(key)
            basis = ("source dialog button" if key == REFRESH else
                     "source row/action or display envelope" if c["surface"] == "standalone_settings" else
                     "relocated upper placement" if c["surface"] == "upper" else
                     "source transport geometry" if c["surface"] == "standalone" else
                     "source hit expansion or relocated lower target" if c["hit"] != source[key]["hit"] else
                     "snapshot")
            out.writerow([c["surface"], key, c["kind"], ", ".join(c["param"]),
                          source.get(key, {}).get("hit", ""),
                          stock_centre or "",
                          c["hit"], [round(v * 1380 / WIDTH, 3) for v in c["hit"]],
                          [round(v * 860 / WIDTH, 3) for v in c["hit"]],
                          [round(v * 3840 / WIDTH, 3) for v in c["hit"]], basis])
    counts = Counter(c["surface"] for c in target.values())
    print(f"Snapshot 449 + source Refresh = {len(target)} draft placements")
    print(f"Rust declarations {len(declared)}; {len(params)} bound; 3 exclusions; "
          f"{sum(not c['param'] for c in target.values())} non-parameter entries")
    print("117 panel controls; 0 missing, duplicate, extra or unmapped against snapshot plus Refresh")
    print("Surfaces:", ", ".join(f"{s}={counts[s]}" for s in sorted(counts)))
    print("53 upper placement rectangles: inside extent, no pairwise overlaps")
    print("Independent fixed surface rectangles are pairwise disjoint, except source key AABBs")
    print("Refresh [405, 1510, 690, 1585], keyboard focus ROWS, separate from Cancel and Apply/Done")
    print("Rust declaration audit and source-text checks only; compiled/runtime verdicts deferred")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--write-manifest", action="store_true")
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    snapshot = load(args.snapshot)
    inferred = adapt(snapshot)
    path = DESIGN / "controls.toml"
    if args.write_manifest:
        write_manifest(inferred, path)
    manifest = load(path)
    assert manifest == inferred, "replayed manifest differs"
    audit(snapshot, manifest, args.evidence)


if __name__ == "__main__":
    main()
