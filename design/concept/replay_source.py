#!/usr/bin/env python3
"""Reconcile the manifest and the editor's conditional draw/input paths on a frozen revision."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PANEL = "crates/ca72-panel/src/"
PLUGIN = "crates/ca72-plugin/src/"
PINNED = "a561a27e135c699823a4360534b3fca5af26348a"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).rstrip()


def read(path):
    return tomllib.loads(path.read_text())


def index(doc):
    rows = doc["controls"]
    ids = {c["id"]: c for c in rows}
    assert len(ids) == len(rows), "duplicate ID"
    assert len({c["element"] for c in rows}) == len(rows), "duplicate element"
    params = [p for c in rows for p in c["param"]]
    assert len(set(params)) == len(params), "duplicate parameter"
    assert not set(params).intersection(doc["excluded"]), "an excluded ID was assigned"
    for row in rows:
        x,y = row["pos"]
        a,b,c,d = row["hit"]
        assert a < x < c and b < y < d, row["id"]
        assert all(row[key] for key in ("label","kind","surface","states","element")), row["id"]
    return ids, params


def require_order(source, *snippets):
    cursor = 0
    for snippet in snippets:
        pos = source.find(snippet, cursor)
        if pos < 0:
            raise RuntimeError(f"missing or out of order: {snippet}")
        cursor = pos + len(snippet)


def source_paths():
    editor = (ROOT/(PLUGIN+"editor.rs")).read_text()
    keys = editor.split("    fn keyed(&mut self, k:",1)[1].split("impl Drop for Editing",1)[0]
    require_order(keys, "if self.quits(k)", "&mut self.whats_new", "self.playing.key(k, allowed)",
                  "&mut self.standalone_dialog", "dialog.key(k)", "self.rename_key(k)",
                  "self.type_key(k)", "self.knob_key(k)", "self.fx_view.key(k)",
                  "self.learning.list_key(k", "self.preset_keys_allowed()", "self.browser.key(k")
    print("Editor keyboard order: quit → release notes → typing → device dialog → text entry → "
          "FX → MIDI list → preset arrows → browser")
    presses = editor.split("    fn press(&mut self, modifiers:",1)[1].split("    fn press_target(",1)[0]
    require_order(presses, "&mut self.whats_new", "&mut self.standalone_dialog",
                  "dialog.press(x, y)", "if !self.expanded()", "if self.ultra_note {",
                  "self.keep_settings(Change::NoteRead)", "Pressed::Nothing",
                  "self.macro_press", "self.velocity_press", "self.page_press", "keyboard::hit",
                  "strip::hit", "self.hit(x, y)")
    print("Editor press: modal notices/device dialog before controls; ULTRA press consumes event "
          "and writes NoteRead; macro/velocity/page/keys/strip precede the general hit path")
    assert "self.ultra_note" not in keys, "re-audit ULTRA keyboard behavior"
    require_order(editor, "let note = note.or_else(|| self.ultra_note", "macros_shown.then(||",
                  "if let Some(dialog) = &self.standalone_dialog", "dialog.draw(")
    require_order(editor, "fn off_panel(", "DrawerPlace::Column && self.macros_show()",
                  "render::TIMED_KEYS", "timed_inert", "render::MOD_KEYS", "!self.params.continuous")
    drawing = (ROOT/(PANEL+"render.rs")).read_text()
    assert "hidden: !scene.shape[n].continuous" in drawing and "hidden: t.inert" in drawing

    dialog = (ROOT/(PLUGIN+"standalone_settings.rs")).read_text()
    geom = (ROOT/(PLUGIN+"standalone_dialog.rs")).read_text()
    require_order(geom, '("output_device", "OUTPUT DEVICE")', '("tempo", "TEMPO")',
                  "FOCUS_COUNT: usize = ROWS.len() + Action::ALL.len()")
    assert "Self::Refresh, Self::Cancel, Self::ApplyDone" in geom
    require_order(dialog, "fn activate(", "Action::Refresh => {", "self.app.refresh().err()",
                  "Action::Cancel => true", "Action::ApplyDone => self.finish_or_apply()",
                  "pub fn press(", "menu.layout().hit(x, y)", "Action::at(x, y)",
                  "self.activate(action)", "geometry::row_at")
    require_order(dialog, "pub fn key(", "Key::PageUp => menu.move_by(-10)", "Key::PageDown => menu.move_by(10)",
                  "Key::Home", "Key::End", "Key::Tab => self.menu = None", "Key::Escape => return true",
                  "Modifiers::SHIFT", "Key::ArrowDown", "Key::ArrowUp", "Key::ArrowLeft", "Key::ArrowRight",
                  "checked_sub(ROWS)", "self.activate(*action)")
    require_order(dialog, "snapshot.buffer_duration_ms()", "self.snapshot.actual_sample_rate",
                  "self.snapshot.actual_buffer_frames", "let issue = self", ".or_else(|| self.snapshot.error.clone())",
                  ".or_else(|| self.validation().err())", ".or_else(|| self.snapshot.warning.clone())")
    print("Audio & MIDI: nine fields followed by Refresh, Cancel, Apply/Done. Refresh uses the "
          "same action for Enter and click. Device list supports arrows, PageUp/Down, Home/End; "
          "Tab closes the list without advancing. Backend/phase/actual buffer and issues are read-only.")

    velocity = (ROOT/(PLUGIN+"editor/velocity.rs")).read_text()
    require_order(velocity, "self.expanded() && !self.macros_show()", "fn velocity_press(",
                  "!velocity_ui::hit_jack(x, y)", "return false;", "Patching {")
    art = (ROOT/(PANEL+"art.rs")).read_text()
    require_order(art, '["glide_jack", "decay_jack"]', "pub fn jacks(",
                  "passive_left_jacks()", "fn column(", "passive_left_jacks()", "opacity='0.5'",
                  "jack(s, r, true)")
    lower = (ROOT/"crates/ca72-panel/examples/export_lower_3d.rs").read_text()
    require_order(lower, "art::passive_left_jacks().chain", 'p["param"] = json!(param);')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventories",type=Path)
    parser.add_argument("evidence",type=Path)
    args = parser.parse_args()
    snapshots = args.inventories
    for name in ("453","455"):
        subprocess.run(["sha256sum","-c",str(snapshots/f"ca-72-stock-{name}.sha256")],
                       cwd=snapshots.parents[2],check=True)
    source453, _ = index(read(snapshots/"ca-72-stock-453.toml"))
    source455, _ = index(read(snapshots/"ca-72-stock-455.toml"))
    theme, params = index(read(ROOT/"design/controls.toml"))
    assert theme==source455 and (ROOT/"design/controls.toml").read_bytes()==(snapshots/"ca-72-stock-455.toml").read_bytes()
    delta_added = source455.keys()-source453.keys()
    delta_removed = source453.keys()-source455.keys()
    assert delta_added=={"glide_jack","decay_jack","notices.ultra_first_use_dismiss"}
    assert delta_removed=={"notices.ultra_notice_dismiss"}
    assert all(source453[k]==source455[k] for k in source453.keys()&source455.keys())
    print(f"453→455: added {', '.join(sorted(delta_added))}; replaced {', '.join(delta_removed)}")
    data = json.loads((args.evidence/"source-layout/lower.json").read_text())
    jacks = {c.get("param"):c for c in data["controls"] if c["kind"]=="jack"}
    for ident in ("glide_jack","decay_jack"):
        item = jacks[ident]
        x,y = item["x"], item["y"]+925
        assert theme[ident]["pos"]==[x,y] and theme[ident]["states"]==["inactive"]
        assert theme[ident]["hit"]==[x-item["w"]/2,y-item["h"]/2,x+item["w"]/2,y+item["h"]/2]
        assert not theme[ident]["param"]
        print(f"{ident}: ({x:g}, {y:g}), Ø{item['w']:g}, stock dim 0.5, no dispatch or parameter")
    direct = (ROOT/(PLUGIN+"params.rs")).read_text()
    direct = direct.split("pub struct Ca72Params {",1)[1].split("\n}",1)[0]
    field_ids = set(re.findall(r'^    #\[id = "([^"]+)"\]', direct, flags=re.M))
    plain = set(params) | set(read(ROOT/"design/controls.toml")["excluded"])
    # Nested LFO fields use generated prefixes in nih-plug's Params implementation.
    known_nested = set.union(*(set(k.removeprefix(p) for k in plain if k.startswith(p))
                               for p in ("lfo1_","lfo2_","lfo3_","lfo4_")))
    assert not field_ids-(plain|known_nested), sorted(field_ids-(plain|known_nested))
    assert git("merge-base",PINNED,"HEAD")==PINNED
    assert git("diff","--name-only",PINNED,"HEAD","--",PLUGIN+"params.rs",PANEL+"controls.rs",
               PANEL+"interact.rs",PANEL+"strip.rs","crates/ca72-panel/packs/official/layout.toml")==""
    source_paths()
    print(f"Exact worktree commit: {git('rev-parse','HEAD')}; inspected tracked sources in this checkout.")
    nonparam = sum(not c["param"] for c in theme.values())
    print(f"{len(theme)} placements, {len(params)} host parameters, {len(theme)-nonparam} parameter "
          f"placements, {nonparam} non-parameter placements, 0 missing/duplicate/extra/unmapped "
          "against the compiled stock baseline")
    print("Surface counts:", dict(sorted(Counter(c["surface"] for c in theme.values()).items())))
    print("This command audits source and reconciles the stock export. The Rust test compiles the "
          "renderer/hit contracts and walks Params::param_map on the review commit in the native stage.")


if __name__=="__main__":
    main()
