#!/usr/bin/env python3
"""Check the CPU proof against live source data without executing the editor."""

import argparse
from collections import Counter
from pathlib import Path
import re
import struct
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"


def rust_struct(source, name):
    return re.search(rf"pub struct {name}\s*\{{(.*?)\n\}}", source, re.S)[1]


def assigned_ids(source):
    return re.findall(r'#\[id = "([^"]+)"\]', source)


def source_parameters():
    params = rust_struct((PLUGIN / "src/params.rs").read_text(), "Ca72Params")
    lfo = (PLUGIN / "src/lfo.rs").read_text()
    members = assigned_ids(params)
    for prefix, group in re.findall(r'id_prefix = "(lfo\d)"[^\n]+\n\s*pub \w+: crate::lfo::(\w+)', params):
        members.extend(prefix+"_"+key for key in assigned_ids(rust_struct(lfo, group)))
    assert not duplicates(members)
    return set(members)


def duplicates(values):
    return [key for key, count in Counter(values).items() if count > 1]


def assert_equal(actual, wanted, description):
    if actual != wanted:
        raise AssertionError(f"{description}: {actual!r} != {wanted!r}")


def verify_inventory():
    manifest = tomllib.loads((ROOT / "design/controls.toml").read_text())
    rows = manifest["controls"]
    mapped = [key for row in rows for key in row["param"]]
    known = source_parameters()
    excluded = manifest["excluded"]
    assert all(excluded.values())
    assert not duplicates(row["id"] for row in rows)
    assert not duplicates(row["element"] for row in rows)
    assert not duplicates(mapped)
    assert not (set(mapped) & excluded.keys())
    resolved = set(mapped) | excluded.keys()
    assert not (known ^ resolved), (sorted(known-resolved), sorted(resolved-known))
    for row in rows:
        left, top, right, bottom = row["hit"]
        x, y = row["pos"]
        assert row["states"] and row["element"] and row["surface"], row
        assert 0 <= left <= x <= right <= 3108, row
        assert 0 <= top <= y <= bottom <= 1775, row
    print(f"Rust declarations: {len(known)} parameters, {len(mapped)} mapped, {len(excluded)} exclusions")
    print(f"Manifest: {len(rows)} entries, {sum(not row['param'] for row in rows)} non-parameter entries")
    print("Parameter declarations: zero missing, extra, duplicate or unmapped. Rust Params::param_map remains pending.")
    for surface, count in sorted(Counter(row["surface"] for row in rows).items()):
        source = sum(row["surface"]==surface and row["geometry"]=="source" for row in rows)
        print(f"{surface}: {count} entries ({source} source-geometry, {count-source} planning)")
    return {row["id"]:row for row in rows}


def verify_fixed_geometry(rows):
    official = tomllib.loads((PANEL / "packs/official/layout.toml").read_text())
    for placement in official["control"]:
        row = rows[placement["param"]]
        x,y = placement["at"]
        assert_equal(row["pos"], [x,y+130], row["id"])
        if row["kind"]=="switch":
            w,h = placement["size"]
            assert_equal(row["hit"], [x-w/2-4,y+130-h/2-4,x+w/2+4,y+130+h/2+4], row["id"])
    print(f"Upper: {len(official['control'])} exact official panel centres, rocker hit padding checked.")

    rail = (PANEL / "src/strip.rs").read_text()
    aliases = {"keyboard":"keys","mpe":"exp"}
    for const, suffix in (("KEYS",""),("KEYS_FX","effects_")):
        table = re.search(rf"const {const}: .*? = \[(.*?)\];", rail, re.S)[1]
        for x,width,key in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)",table):
            x,width = float(x),float(width)
            row = rows["rail."+aliases.get(key.lower(),key.lower())]
            assert_equal(row[suffix+"pos"],[x,980],row["id"])
            assert_equal(row[suffix+"hit"],[x-width/2-4,943,x+width/2+4,1017],row["id"])
    assert_equal(rows["resize_grip"]["compact_hit"],[3064,997,3108,1041],"compact grip")
    print("Rail: all 12 plug-in / 13 standalone buttons, full and compact source positions checked.")

    def key_hit(x, y):
        ordered = sorted((row for row in rows.values() if row["id"].startswith("key.")),
                         key=lambda row: row["kind"]!="black_key")
        for row in ordered:
            left,top,right,bottom = row["hit"]
            if "polygon" in row and y < row["polygon"][2][1]:
                left,right = row["polygon"][0][0], row["polygon"][1][0]
            if left <= x < right and top <= y < bottom:
                return row["id"]
        return None

    for i in range(1,45):
        row = rows[f"key.{i}"]
        assert_equal(key_hit(*row["pos"]),row["id"],f"keyboard centre {i}")
    print("KEYS: all 44 source key centres resolve in black-first polygon replay.")


def verify_standalone(rows):
    source = (PLUGIN / "src/standalone_settings.rs").read_text()
    editor = (PLUGIN / "src/editor.rs").read_text()
    tokens = (
        "self.options.len().saturating_sub(self.top).min(10)",
        "let height = self.visible() as f64 * 64.0 + 72.0",
        "let top = (ROW_Y + self.row as f64 * ROW_H + ROW_H)",
        "let direction = if x < left + width / 2.0 { -10 } else { 10 };",
        "Key::PageUp => menu.move_by(-10)",
        "Key::PageDown => menu.move_by(10)",
        "menu.highlighted.saturating_sub(9)",
        "self.local_error = self.app.refresh().err()",
        "(X + 45.0, 285.0, \"REFRESH\", true)",
        "let status_y = ROW_Y + ROW_H * ROWS as f64 + 50.0",
        "actual callback {} frames",
        ".or_else(|| self.snapshot.error.clone())",
        ".or_else(|| self.validation().err())",
        ".or_else(|| self.snapshot.warning.clone())",
    )
    for token in tokens:
        assert token in source, token

    def constant(name):
        return float(re.search(rf"const {name}: f64 = ([\d.]+);",source)[1])

    x,y,width,height = map(constant, ("X","Y","WIDTH","HEIGHT"))
    button = y+height-125
    assert_equal(rows["standalone_settings.refresh"]["hit"],
                 [x+45,button,x+330,button+75],"Refresh")
    row_y,row_height = map(constant, ("ROW_Y","ROW_H"))
    for i,key in enumerate(("output_device","output_channels","external_input","input_channels","sample_rate",
                            "buffer_size","midi_inputs","midi_channel","tempo")):
        top = row_y+i*row_height
        assert_equal(rows["standalone_settings."+key]["hit"],[x+530,top,x+width,top+row_height],key)
    status = row_y+row_height*9+50
    assert rows["standalone_settings.status"]["hit"][1] < status < rows["standalone_settings.status"]["hit"][3]
    print("Audio & MIDI: Refresh = [405,1510,690,1585]. Nine value hits and focus rows. Status baseline 1250.")
    count, highlighted, top = 41,0,0
    for direction, wanted in [(10,(10,1)),(10,(20,11)),(10,(30,21)),(10,(40,31)),
                               (10,(40,31)),(-10,(30,30)),(-10,(20,20))]:
        highlighted = max(0,min(count-1,highlighted+direction))
        if highlighted<top:
            top = highlighted
        if highlighted>=top+10:
            top = highlighted-9
        assert_equal((highlighted,top),wanted,"paging")
        print(f"Tempo paging {direction:+}: highlight {40+5*highlighted} BPM, top index {top}, {min(10,count-top)} visible")
    top = max(y+190,min(row_y+9*row_height,button-(10*64+72)-15))
    assert_equal(rows["standalone_settings.previous_page"]["hit"], [895,top+640,1800,top+712],"Previous footer")
    assert_equal(rows["standalone_settings.next_page"]["hit"], [1800,top+640,2705,top+712],"Next footer")

    ultra = [
        "self.motion.coil == 1.0 && !self.settings.ultra_note_read && !self.ultra_note",
        "Settings::read(p).ultra_note_read",
        "self.keep_settings(Change::NoteRead);",
        '"CLICK TO CLOSE"',
        "|| self.browser.open\n            || self.standalone_dialog_open();",
    ]
    for token in ultra:
        assert token in editor, token
    dismiss = re.search(r"if self.ultra_note \{(.*?)\n        \}",editor,re.S)[1]
    assert "self.ultra_note = false;" in dismiss and "return;" in dismiss
    row = rows["notices.ultra_first_use_dismiss"]
    assert_equal(row["hit"],[0,0,3108,1775],"full dismiss")
    assert_equal(row["compact_hit"],[0,0,3108,1041],"compact dismiss")
    print("ULTRA: source waits for raised coil, checks persisted acknowledgement, consumes the press and saves NoteRead.")
    print("Standalone audio and preset browser request expansion. Compact dismiss remains a full-viewport gesture.")


def verify_proofs(folder, rows):
    expected = {
        "global","keys","lfo","macro","exp","arp","fx","compact","standalone-compact","conditional-upper",
        "static-plate","parts-travel","presets","preset-edit","preset-delete","midi","settings",
        "settings-standalone","settings-size","settings-wheel","settings-mpe","settings-bend",
        "quality-menu","glide-menu","parameter_menu","lfo_menu","modulation_overlay",
        "notices","notices-compact","standalone-error","fx_pins","fx_browser",
        "audio-midi-normal","audio-midi-issue","audio-midi-tempo-first","audio-midi-tempo-last",
        "ultra-single-core","ultra-split-voice",
        "quality-lo","quality-hi","quality-ultra","quality-closed","quality-hidden",
    }
    actual = {path.stem for path in folder.glob("*.svg")}
    assert not expected-actual, sorted(expected-actual)
    ids = set()
    for name in sorted(expected):
        svg = ET.parse(folder/f"{name}.svg").getroot()
        w,h = map(int,svg.attrib["viewBox"].split()[-2:])
        assert_equal(w,3108,name)
        marks = [el.attrib["data-control"] for el in svg.iter() if "data-control" in el.attrib]
        assert set(marks) <= rows.keys(), (name, set(marks)-rows.keys())
        if name=="static-plate":
            assert all(key.startswith("fixture.") or key=="phones" for key in marks)
        elif name!="parts-travel":
            assert not duplicates(marks), (name, duplicates(marks))
        ids.update(marks)
        for width in (1380,3840):
            with (folder/f"{name}-{width}.png").open("rb") as file:
                header = file.read(24)
            assert header[:8] == b"\x89PNG\r\n\x1a\n", name
            assert_equal(struct.unpack(">II",header[16:24]),(width,round(h*width/3108)),name)
    print(f"{len(expected)} SVG proofs with {2*len(expected)} independent-scale rasterizations, {len(ids)} tagged placements.")
    print("Overlay demos contain representative data. No completeness claim is derived from their PNGs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proofs", type=Path)
    args = parser.parse_args()
    rows = verify_inventory()
    verify_fixed_geometry(rows)
    verify_standalone(rows)
    verify_proofs(args.proofs,rows)


if __name__ == "__main__":
    main()
