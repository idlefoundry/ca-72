#!/usr/bin/env bash
# Run the live source checks and export their art from the current checkout.
set -euo pipefail
out=$(realpath -m "${1:?provide a fresh external evidence directory}")
root=$(git rev-parse --show-toplevel)
cd "$root"
mkdir -p "$out"/{checks,tmp,native-dialog}
export PYTHONDONTWRITEBYTECODE=1 CARGO_TARGET_DIR="${ORRERY_CARGO_TARGET:-$out/cargo-target}"
export TMPDIR="$out/tmp"
export RUST_TEST_THREADS=2
export CA72_3D_PACK="$root/design/pack"
export CA72_DIALOG_EVIDENCE="$out/native-dialog" CA72_ULTRA_NOTICE_EVIDENCE="$out/native-dialog"
stock="$HOME/plugin-ui-themes/inputs/inventories/ca-72-stock-455.toml"

git rev-parse HEAD
git status --short
python design/orrery/replay.py
run() {
    local log=$1
    shift
    printf '%s\n' "$log"
    nice "$@" > "$out/checks/$log.log" 2>&1
}

printf 'controls = []\n' > "$out/checks/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" run live-empty cargo test --locked -j2 \
    -p ca72-plugin --test panel_3d_inventory panel_3d_manifest_covers_the_live_editor \
    -- --nocapture || status=$?
test "$status" -eq 101
rg '0 controls.*455 missing' "$out/checks/live-empty.log"

run live-stock env -u CA72_3D_PACK CA72_3D_DUMP=1 CA72_3D_MANIFEST="$stock" \
    cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
    panel_3d_manifest_covers_the_live_editor -- --nocapture
CA72_3D_DUMP=1 CA72_3D_MANIFEST="$root/design/controls.toml" run live-theme \
    cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture

python - "$out" "$root/design/controls.toml" "$stock" <<'PY'
from pathlib import Path
import re
import sys
import tomllib

out, theme, stock = map(Path, sys.argv[1:])
for log, expected in ((out/"checks/live-theme.log", theme), (out/"checks/live-stock.log", stock)):
    dump = re.search(r"(?ms)^BEGIN CA72 MANIFEST\n(.*?)^END CA72 MANIFEST", log.read_text())
    assert dump, log
    assert tomllib.loads(dump[1]) == tomllib.loads(expected.read_text()), log
print("The two live dumps equal the exact stock and themed manifests.")
PY
run check-pack cargo run --locked -j2 -p ca72-panel --example check_pack -- \
    design/pack "$out/default-pack.png" --scale 0.444015444015444
run export-art cargo run --locked -j2 -p ca72-panel --example export_concept_art -- \
    "$out/native-art" design/pack
run export-lower cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$out/source-layout"
run panel-tests cargo test --locked -j2 -p ca72-panel --lib
for test in standalone_settings::tests ultra_notice_consumes_pointer_and_persists_read \
    quality_s_opening_follows_quality_and_ultra_s_note_is_read_once passive_sockets_do_not_dispatch_editor_actions; do
    run "$test" cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib \
        "$test" -- --test-threads=1 --nocapture
done
run clippy-panel cargo clippy --locked -j2 -p ca72-panel --examples -- -D warnings
run clippy-plugin cargo clippy --locked -j2 -p ca72-plugin --features standalone-production \
    --test panel_3d_inventory --lib -- -D warnings
