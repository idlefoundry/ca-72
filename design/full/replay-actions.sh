#!/usr/bin/env bash
# Exercise the stock production paths with the preview feature compiled in.
set -euo pipefail

out=$(realpath "${1:?full preview output directory}")
mkdir -p "$out"/{checks,tmp}
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$out/cargo-target"}
export TMPDIR="$out/tmp"
{
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$out"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
} > "$out/checks/action-test-load.log"

nice cargo test --locked -j2 -p ca72-panel --features native-preview --lib \
  -- --test-threads=2 > "$out/checks/panel-tests.log" 2>&1
bash design/concept/replay-transitions.sh "$out"

nice cargo test --locked -j2 -p ca72-plugin --features native-preview --lib -- --test-threads=1 \
  midi_map_mode_chooses_a_control_learns_it_and_stays_on \
  knob_entry_preserves_reset_alt_click_and_midi_learning \
  the_settings_key_chooses_an_installed_pack \
  the_settings_key_chooses_the_lettering \
  the_settings_key_chooses_quiet_ticks_and_titles \
  the_settings_mpe_menu_chooses_the_input_and_the_timbre_rest \
  the_fx_drawer_operates_the_chain \
  the_fx_chooser_takes_typing_and_arrows_and_escape_clears_before_closing \
  the_fx_drawer_says_why_an_effect_is_off_and_tries_it_again \
  the_drawers_midi_list_is_operated_from_the_keyboard \
  a_drag_is_one_gesture_of_its_knob \
  a_continuous_switch_dragged_slowly_moves_smoothly_through_its_places \
  grip_drag_remembers_its_final_width_when_released \
  compact_settings_stay_inside_the_view_and_are_operable \
  the_rail_drops_the_drawer_over_the_strip_and_a_row_sets_the_plugin \
  an_assignment_dragged_from_out_lands_on_a_knob_at_a_quarter \
  depths_are_set_by_the_pop_up_the_ring_alt_drag_and_the_menu \
  > "$out/checks/production-actions.log" 2>&1
rg -q '17 passed; 0 failed' "$out/checks/production-actions.log"

nice cargo clippy --locked -j2 -p ca72-panel --features native-preview --lib -- -D warnings \
  > "$out/checks/clippy-panel.log" 2>&1
nice cargo clippy --locked -j2 -p ca72-plugin --features native-preview --test panel_3d_inventory \
  --example native_preview -- -D warnings > "$out/checks/clippy-preview.log" 2>&1
