#!/usr/bin/env bash
# Capture source routes from the exact CA-72 HEAD and the current CA-74 origin/main.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

ca74=${CA74_SOURCE:-"$HOME/Projects/Code/ca-74"}
ca74_commit=$(git -C "$ca74" rev-parse origin/main)
printf 'CA-72 exact checkout %s\n' "$(git rev-parse HEAD)"
printf 'CA-74 origin/main %s\n' "$ca74_commit"

git grep -n -E 'Action::Refresh|apply_tracked|menu.layout\(\).hit|MenuHit::(Previous|Next)|Key::(PageUp|PageDown|Enter|Tab)|status_y|realtime' HEAD -- \
    crates/ca72-plugin/src/standalone_settings.rs crates/ca72-plugin/src/standalone_dialog.rs
git grep -n -E 'fn (press|scrolled|moved|hit|keyed|off_panel|standalone_dialog_open)\(|host_key_event|dialog\.(key|press|poll)|Change::NoteRead|ultra_notice_consumes_pointer|TempoKey::(Typing|Panic|Midi)' HEAD -- \
    crates/ca72-plugin/src/editor.rs
git grep -n -E 'fn (arc|hit_control)|selector_marks_with|WAVES3_CONTINUOUS|jacks\(|dimmed|readout_overlay|screen_overlay|fn white_shape|BLACK_OFFSETS|TEMPO_KEY_GAP' HEAD -- \
    crates/ca72-panel/src/art.rs crates/ca72-panel/src/interact.rs crates/ca72-panel/src/render.rs \
    crates/ca72-panel/src/keyboard.rs crates/ca72-panel/src/strip/mpe.rs
git grep -n -E 'fn (tick_jacks|tick_looped|before_filter|output_gain)|set_a440|aux.inputs|fx.process' HEAD -- \
    crates/ca72/src/voice.rs crates/ca72/src/vca.rs crates/ca72-plugin/src/engine.rs crates/ca72-plugin/src/lib.rs

git -C "$ca74" grep -n -E 'fn (press|key|open_menu)\(|app.refresh\(|Key::(PageUp|PageDown|Enter|Tab)|status_y|direction = if x' "$ca74_commit" -- \
    crates/ca74-plugin/src/standalone_settings.rs
git -C "$ca74" grep -n -E 'dialog\.(key|press)|ultra_note_read|ultra_note_shown' "$ca74_commit" -- \
    crates/ca74-plugin/src/editor.rs
