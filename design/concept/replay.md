# Pneumatic Works · concept replay

The base brief is frozen at `af8eb9a18c75da6d3e03189832502973ca12b3af`. The first 2D layout and editor audit are at `0ede85d31c2d4026c426a2041333b026ac52278d`. The loadable [theme pack](../pack/skin.toml) keeps the 3108-unit instrument width. The proof check moved Modulation Mix and the standalone corner inboard to clear the original dial and hit extents. The hero and live [manifest](../controls.toml) use the pack's positions. [Round-three changes](changes-round-3.md) record the findings, evidence, and builder checklist.

## Inputs

- [Design brief and references](../brief.md), [source surface audit](../surfaces.md), and [initial routing proof](../layout-proof.svg).
- Reusable inventory and checker from `9c5200df53606abe7362cff8b5bc7da7789a8e6f` and native-art exporter from `47f8530ace39834436982c69c528ba7a01769317`. The themed pack, geometry, materials and plates are Pneumatic Works. The panel crate supplies the URW Gothic, the actual CA-72 waveform symbols and dial ticks, amber dot and seven-segment artwork, keyboard geometry and the three QUALITY illustrations.
- Builder evidence is under `~/plugin-ui-renders/ca-72/pneumatic-works/concept-3` on Omarchy. The checksum list covers the source test logs, asset exports, the scene, and the 4K and default proof plates. Build caches and temporary files are outside that list.

## Replay

Use the exact review commit in a read-only checkout and a separate artifact directory. A current Omarchy GPU lease and the shared lock are required for the Cycles step.

```sh
set -eu
out="$HOME/plugin-ui-renders/ca-72/pneumatic-works/replay-round-3"
mkdir -p "$out/checks" "$out/tmp"
export CARGO_TARGET_DIR="$out/cargo-target" TMPDIR="$out/tmp" RUST_TEST_THREADS=2
export CA72_3D_PACK="$PWD/design/pack"

printf 'controls = []\n' > "$out/checks/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture > "$out/checks/completeness-empty.log" 2>&1 || status=$?
test "$status" -eq 101
rg '0 controls.*[1-9][0-9]* missing' "$out/checks/completeness-empty.log"

CA72_3D_DUMP=1 nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture > "$out/checks/live-inventory.log" 2>&1
nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  -- --nocapture > "$out/checks/completeness-filled.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- \
  design/pack "$out/default-pack.png" --scale 0.444015444015444
nice cargo test --locked -j2 -p ca72-panel --lib
CA72_DIALOG_EVIDENCE="$out/native-dialog" \
  nice cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib \
  standalone_settings::tests -- --test-threads=1 --nocapture
CA72_ULTRA_NOTICE_EVIDENCE="$out/native-dialog" \
  nice cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib \
  ultra_notice_consumes_pointer_and_persists_read -- --nocapture
nice cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib \
  quality_s_opening_follows_quality_and_ultra_s_note_is_read_once -- --nocapture
nice cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
nice cargo clippy --locked -j2 -p ca72-plugin --features standalone-production --lib -- -D warnings
nice cargo clippy --locked -j2 -p ca72-panel --example export_concept_art -- -D warnings
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- \
  "$out/native-art" design/pack
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$out/source-layout"

flock --verbose "$HOME/plugin-ui-themes/shared/omarchy-cycles.lock" bash -c '
  set -e
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$1"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
  export XDG_CACHE_HOME="$1/cache"
  exec nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/concept/hero.py "$1"
' pneumatic-works "$out" > "$out/checks/cycles.log" 2>&1

nice python -B design/concept/plates.py "$out"
```

## Evidence

| Area | Files under the evidence directory |
| --- | --- |
| Geometry and finish | `pneumatic-works.blend`, `cycles-hero.png`, `cycles-face.png`, `hero.png`, `crops/` |
| Moving and lit parts | `travel-switch.png`, `travel-keys.png`, paired 1:1 frames, `quality-states.png`, `dynamic-ink.png` |
| Source art and font | `native-art/`, `source-layout/`, `default-pack.png`, `default-pack-large.png`, `checks/dot-centering.tsv` |
| Page and contextual proof | `plates/` and corresponding 1380 px `default/` plates, `checks/plate-coverage.tsv`, `native-dialog/`, `checks/dialog-read-only.tsv` |
| Lead and mixer clearance | `*-obstacles.png`, `mixer-seat-mask.png`, `modulation-*-mask.png`, `checks/clearance.tsv` |
| Counts and replay evidence | `checks/completeness-empty.log`, `checks/completeness-filled.log`, `checks/check-pack.log`, `checks/panel-tests.log`, `checks/clippy-*.log`, `concept-commit.txt`, `concept.sha256` |

The exact pack check hits the centres of the upper controls and their clickable selector legends, compares upper hit sizes with the official layout and checks the standalone key extents. The live parameter map contains 155 exposed IDs across 139 physical or composite placements. The non-parameter count includes the modal action `notices.ultra_notice_dismiss`. Dynamic menus and list rows contribute reusable templates to the source comparison. Audio & MIDI draws from the same geometry and action definitions used by the standalone editor. Menu templates use the ten-row Tempo menu as the representative viewport.

The proof plates show the upper casting, manifold and keyboard as Cycles geometry and the alternate pages as drawn concept plates. Menus and list states are representative. The dot-field measurement uses pixels that differ from the native unlit grid, so the lit glyph itself remains centred in the glass. The same camera and grade cover both travel frames. Audio reaches the mixer from the oscillator bank, noise and External Input, then runs through FILTER, AMPLIFIER, voice sum and MAIN OUTPUT. Feedback returns to External Input ahead of the mixer. The optional standalone effects follow MAIN OUTPUT. The woven leads belong to modulation.

The concept is for independent review. Atlas coverage, full-page physical production, all-state interaction and render completeness, and 4K live performance remain full-build checks.

## Stock layout inventory

Use a distinct output directory so the stock export can be used for planning. With
`CA72_3D_DUMP=1`, clearing `CA72_3D_PACK` selects the official layout. Keep dump mode on
while validating the stock file because normal test mode defaults to the checked-in theme pack.

```sh
stock="$HOME/plugin-ui-renders/ca-72/pneumatic-works/stock-inventory/replay"
mkdir -p "$stock"
env -u CA72_3D_PACK -u CA72_3D_MANIFEST CA72_3D_DUMP=1 \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture > "$stock/dump.log" 2>&1
sed -n '/BEGIN CA72 MANIFEST/,/END CA72 MANIFEST/{/CA72 MANIFEST/d;p}' \
  "$stock/dump.log" > "$stock/ca-72-stock.toml"
env -u CA72_3D_PACK CA72_3D_DUMP=1 CA72_3D_MANIFEST="$stock/ca-72-stock.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  -- --nocapture > "$stock/validate.log" 2>&1
git rev-parse HEAD > "$stock/source-commit.txt"
(cd "$stock" && sha256sum ca-72-stock.toml source-commit.txt > SHA256SUMS)
```
