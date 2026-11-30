#!/usr/bin/env bash
# Replay the existing source behaviours under the affected fixtures and caps.
set -euo pipefail

out=${1:?directory for evidence and replay logs}
mkdir -p "$out/checks" "$out/tmp"
out=$(realpath "$out")
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$out/cargo-target"}
export TMPDIR="$out/tmp"
{
  hostname
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$out"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
} > "$out/checks/transitions-metrics.log"

suite=(nice cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib)
CA72_DIALOG_EVIDENCE="$out/source-layout/dialog" "${suite[@]}" standalone_settings::tests \
  -- --test-threads=1 > "$out/checks/standalone-footer-source.log" 2>&1

"${suite[@]}" ultra_first_use_dismiss_consumes_press_on_both_window_sizes \
  > "$out/checks/ultra-dismiss-action.log" 2>&1

"${suite[@]}" -- --test-threads=1 \
  an_lfos_polarity_reverse_and_on_show_and_operate \
  the_stereo_and_output_knobs_take_lfos_and_macros \
  a_macro_is_assigned_from_its_jack_and_its_rings_show \
  the_standalone_s_tempo_screen_sets_the_tempo \
  typing_and_panic_sit_beside_tempo_and_work_from_every_page \
  keyboard_type_and_panic_are_only_available_in_standalone \
  > "$out/checks/source-transitions.log" 2>&1
rg -q '6 passed; 0 failed' "$out/checks/source-transitions.log"
