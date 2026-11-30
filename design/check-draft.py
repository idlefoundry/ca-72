"""Check the flat draft against its input snapshot and current CA-72 source.

This supplements the Rust test. It checks source declarations and vector
geometry without compiling the plug-in or evaluating any renderer.
"""
from collections import Counter
from itertools import combinations
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
INPUT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
STOCK = ROOT / "crates/ca72-panel/packs/official/layout.toml"
SVG = "{http://www.w3.org/2000/svg}"
ADDED = {"meter.input", "meter.output"} | {f"pilot.stage{i}" for i in range(1, 6)}


def load(path):
    with path.open("rb") as source:
        return tomllib.load(source)


def assert_ids(actual, expected, name):
    counts = Counter(actual)
    missing = expected - counts.keys()
    extra = counts.keys() - expected
    duplicates = {key for key, count in counts.items() if count > 1}
    assert not (missing or extra or duplicates), (
        f"{name}: missing {sorted(missing)}, extra {sorted(extra)}, duplicates {sorted(duplicates)}"
    )


def host_declarations():
    folder = ROOT / "crates/ca72-plugin/src"
    params = (folder / "params.rs").read_text(encoding="utf-8")
    lfo = (folder / "lfo.rs").read_text(encoding="utf-8")

    def section(source, name):
        return source.split(f"pub struct {name} {{", 1)[1].split("\n}", 1)[0]

    def ids(source):
        return set(re.findall(r'#\[id = "([^"]+)"\]', source))

    base = section(params, "Ca72Params")
    return ids(base) | {
        f"{prefix}_{param}"
        for prefix, name in re.findall(
            r'#\[nested\(id_prefix = "(\w+)", [^\n]+\)\]\s+pub \w+: crate::lfo::(\w+)',
            base,
        )
        for param in ids(section(lfo, name))
    }


def panel_declarations():
    source = (ROOT / "crates/ca72-panel/src/controls.rs").read_text(encoding="utf-8")
    columns = source.split("const LFO_COLUMNS:", 1)[1].split("\n];", 1)[0]
    controls = source.split("pub const CONTROLS:", 1)[1].split("\n];", 1)[0]
    return set(re.findall(r'"(lfo[1-4]_\w+)"', columns)) | set(
        re.findall(r'(?:\b\w+\(\s*|param: )"([a-z_][a-z_0-9]*)"', controls)
    )


def check(draft, snapshot, fixtures):
    rows = draft["controls"]
    old = {row["id"]: row for row in snapshot["controls"]}
    assert_ids((row["id"] for row in rows), old.keys(), "placement IDs")
    assert_ids((row["id"] for row in fixtures), ADDED, "preview fixtures")
    assert all(not row["param"] for row in fixtures), "preview fixture has a host binding"
    rows = [*rows, *fixtures]
    by_id = {row["id"]: row for row in rows}
    elements = [row["element"] for row in rows]
    assert len(set(elements)) == len(rows), "duplicate scene element names"
    assert draft["excluded"] == snapshot["excluded"], "changed exclusions"
    host = host_declarations()
    assert_ids(
        [*draft["excluded"], *(p for row in rows for p in row["param"])],
        host,
        "static host declarations",
    )
    panel = panel_declarations()
    assert panel <= by_id.keys(), f"missing panel declarations: {panel - by_id.keys()}"

    upper = {row["id"]: row for row in rows if row["surface"] == "upper"}
    layout = load(DESIGN / "skin-pack/layout.toml")
    stock_layout = load(STOCK)
    original = {c["param"]: c for c in stock_layout["control"]}
    assert_ids((c["param"] for c in layout["control"]), original.keys(), "skin pack controls")
    assert layout["controls"] == stock_layout["controls"], "skin pack control revision"
    for cell in layout["control"]:
        control = cell["param"]
        x, y = cell["at"]
        assert upper[control]["pos"] == [x, y + layout["panel"]["wood"]], control
        assert {k: v for k, v in original[control].items() if k != "at"} == {
            k: v for k, v in cell.items() if k != "at"
        }, control

    for row in rows:
        control = row["id"]
        x, y = row["pos"]
        l, t, r, b = row["hit"]
        bottom = 1010 if row["surface"] == "upper" else 1860
        assert 0 <= l < x < r <= 3108 and 0 <= t < y < b <= bottom, control
        assert all(row[key] for key in ("label", "kind", "surface", "element", "states")), control
        if control in old:
            previous = old[control]
            for field in ("kind", "param", "surface", "element", "states"):
                assert row[field] == previous[field], f"{control}: {field}"
            a, c, d, e = previous["hit"]
            assert r - l >= d - a - 1e-8 and b - t >= e - c - 1e-8, control

    for first, second in combinations(rows, 2):
        surfaces = {first["surface"], second["surface"]}
        if len(surfaces) > 1 and surfaces != {"fx", "fx_pins"} and not (
            "wheels" in surfaces and surfaces & {"global", "keys", "lfo", "exp", "arp"}
        ):
            continue
        if {first["kind"], second["kind"]} == {"white_key", "black_key"}:
            continue  # Stock keyboard hit testing gives the sharp the upper part of this footprint.
        l1, t1, r1, b1 = first["hit"]
        l2, t2, r2, b2 = second["hit"]
        overlap = min(r1, r2) - max(l1, l2) > 1e-8 and min(b1, b2) - max(t1, t2) > 1e-8
        assert not overlap, f'overlap: {first["id"]}, {second["id"]}'

    default_proofs = {
        "global": ("layout.svg", "0 0 3108 1860"),
        "compact": ("layout-compact.svg", "0 0 3108 1106"),
    }
    for surface in {row["surface"] for row in rows} | {"compact"}:
        rendered = subprocess.check_output(
            [sys.executable, str(DESIGN / "draw-layout.py"), surface],
        )
        proof = ET.fromstring(rendered)
        if surface in default_proofs:
            filename, viewbox = default_proofs[surface]
            checked = (DESIGN / filename).read_bytes()
            assert rendered.splitlines() == checked.splitlines(), f"regenerate design/{filename}"
            assert proof.get("viewBox") == viewbox, f"{surface}: wrong canvas"
        ids = [node.get("id") for node in proof.iter(SVG + "g")
               if node.get("id") and node.find(SVG + "title") is not None]
        expected = upper.keys() | {row["id"] for row in rows if row["surface"] == surface}
        if surface in {"global", "keys", "lfo", "exp", "arp"}:
            expected |= {row["id"] for row in rows if row["surface"] == "wheels"}
        if surface in {"fx", "fx_pins"}:
            expected |= {row["id"] for row in rows if row["surface"] in {"fx", "fx_pins"}}
        if surface != "upper":
            expected |= {row["id"] for row in rows if row["surface"] == "rail"}
        assert_ids(ids, expected, f"{surface} vector proof")
    return len(host), len(panel), len(upper)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    snapshot = load(Path(sys.argv[1]) if len(sys.argv) > 1 else INPUT)
    draft = load(DESIGN / "controls.toml")
    fixtures = load(DESIGN / "preview-fixtures.toml")["controls"]
    try:
        check({"excluded": draft["excluded"], "controls": []}, snapshot, fixtures)
    except AssertionError as error:
        assert str(error).startswith("placement IDs: missing ["), error
        print("Empty manifest rejected for missing placement IDs.")
    else:
        raise AssertionError("empty manifest accepted")
    host, panel, upper = check(draft, snapshot, fixtures)
    mapped = sum(len(row["param"]) for row in draft["controls"])
    bound = sum(bool(row["param"]) for row in draft["controls"])
    print(f"{host} static host declarations, {mapped} mapped, {len(draft['excluded'])} excluded.")
    print(f"{panel} panel IDs, {upper} upper placements, {len(draft['controls'])} canonical placements and {len(fixtures)} passive fixtures.")
    print(f"{bound} parameter-bearing placements, {len(draft['controls']) - bound} other placements.")
    print("0 missing, duplicate, unbound or overlapping rows in the checked draft sets.")
    print("Checked 25 surface proofs plus compact. Keyboard sharp precedence is a runtime check.")
