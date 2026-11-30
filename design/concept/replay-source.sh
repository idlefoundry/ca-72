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
printf 'controls = []\n' > "$out/checks/empty.toml"
counts=$(python - "$out/checks" <<'PY'
from pathlib import Path
import sys
import tomllib

folder = Path(sys.argv[1])
source = Path("design/controls.toml").read_text()
data = source.split("[[controls]]")
original = len(tomllib.loads(source)["controls"])
for name, id in (
    ("refresh", "standalone_settings.refresh"),
    ("ultra-dismiss", "notices.ultra_first_use_dismiss"),
    ("glide-jack", "glide_jack"),
    ("decay-jack", "decay_jack"),
):
    slices = [entry for entry in data if f'\nid = "{id}"\n' not in entry]
    assert len(data) == len(slices) + 1
    mutant = "[[controls]]".join(slices)
    assert len(tomllib.loads(mutant)["controls"]) == original - 1
    (folder / f"without-{name}.toml").write_text(mutant)
print(original)
PY
)

negative_gate() {
  local sample=$1 status=0
  CA72_3D_MANIFEST="$out/checks/$sample.toml" "${gate[@]}" \
    > "$out/checks/completeness-$sample.log" 2>&1 || status=$?
  test "$status" -eq 101
}
negative_gate empty
rg "$counts missing" "$out/checks/completeness-empty.log"
for sample in refresh ultra-dismiss glide-jack decay-jack; do
  negative_gate "without-$sample"
  rg '1 missing, 0 duplicate, 0 extra, 0 unmapped' "$out/checks/completeness-without-$sample.log"
done
rg 'missing: \["standalone_settings\.refresh"\]' "$out/checks/completeness-without-refresh.log"
rg 'missing: \["notices\.ultra_first_use_dismiss"\]' "$out/checks/completeness-without-ultra-dismiss.log"

rg 'missing: \["glide_jack"\]' "$out/checks/completeness-without-glide-jack.log"
rg 'missing: \["decay_jack"\]' "$out/checks/completeness-without-decay-jack.log"

mkdir -p "$out/source-layout"
export CA72_ULTRA_EVIDENCE="$out/source-layout/ultra-first-use.json"
export CA72_FOOTER_EVIDENCE="$out/source-layout/footer-hits.json"

CA72_3D_DUMP=1 "${gate[@]}" > "$out/checks/live-inventory.log" 2>&1
sed -n '/^BEGIN CA72 MANIFEST$/,/^END CA72 MANIFEST$/p' "$out/checks/live-inventory.log" \
  | sed '1d;$d' > "$out/checks/replayed-controls.toml"
cmp design/controls.toml "$out/checks/replayed-controls.toml"

"${gate[@]}" > "$out/checks/completeness-filled.log" 2>&1
rg "$counts controls, 155 mapped parameters" "$out/checks/completeness-filled.log"
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- \
  design/pack "$out/default-pack.png" --scale 0.444015444015444 \
  > "$out/checks/check-pack.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- \
  "$out/native-art" design/pack > "$out/checks/native-art.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- \
  "$out/source-layout" > "$out/checks/export-lower.log" 2>&1
