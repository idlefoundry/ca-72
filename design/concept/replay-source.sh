#!/usr/bin/env bash
# Run from the repository root. The output directory is private to this replay.
set -euo pipefail

out=${1:?directory for evidence and replay logs}
mkdir -p "$out/checks" "$out/tmp"
out=$(realpath "$out")
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$out/cargo-target"}
export TMPDIR="$out/tmp"
export CA72_3D_PACK="$PWD/design/pack"

{
  uptime
  free -h
  df -h "$out"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
} > "$out/checks/source-replay-metrics.log"

gate=(nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture)
printf 'controls = []\n' > "$out/checks/empty-controls.toml"
python - "$out/checks/without-refresh.toml" <<'PY'
from pathlib import Path
import sys
import tomllib

data = Path("design/controls.toml").read_text().split("[[controls]]")
slices = [entry for entry in data if '\nid = "standalone_settings.refresh"\n' not in entry]
assert len(data) == len(slices) + 1
mutant = "[[controls]]".join(slices)
assert len(tomllib.loads(mutant)["controls"]) == 451
Path(sys.argv[1]).write_text(mutant)
PY

empty_status=0
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" "${gate[@]}" \
  > "$out/checks/completeness-empty.log" 2>&1 || empty_status=$?
test "$empty_status" -eq 101
rg '452 missing' "$out/checks/completeness-empty.log"

refresh_status=0
CA72_3D_MANIFEST="$out/checks/without-refresh.toml" "${gate[@]}" \
  > "$out/checks/completeness-without-refresh.log" 2>&1 || refresh_status=$?
test "$refresh_status" -eq 101
rg '1 missing, 0 duplicate, 0 extra, 0 unmapped' "$out/checks/completeness-without-refresh.log"
rg 'missing: \["standalone_settings\.refresh"\]' "$out/checks/completeness-without-refresh.log"

CA72_3D_DUMP=1 "${gate[@]}" > "$out/checks/live-inventory.log" 2>&1
sed -n '/^BEGIN CA72 MANIFEST$/,/^END CA72 MANIFEST$/p' "$out/checks/live-inventory.log" \
  | sed '1d;$d' > "$out/checks/replayed-controls.toml"
cmp design/controls.toml "$out/checks/replayed-controls.toml"

"${gate[@]}" > "$out/checks/completeness-filled.log" 2>&1
rg '452 controls, 155 mapped parameters' "$out/checks/completeness-filled.log"
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- \
  design/pack "$out/default-pack.png" --scale 0.444015444015444 \
  > "$out/checks/check-pack.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- \
  "$out/native-art" design/pack > "$out/checks/native-art.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- \
  "$out/source-layout" > "$out/checks/export-lower.log" 2>&1
