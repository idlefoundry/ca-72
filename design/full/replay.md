# Pneumatic Works full preview replay

The independent concept PASS applies to `f331211ce11287a8e90c4cb59b9ad7a7250ec340`. The
material notes record the approved brass treatment. Replay the full build at the exact SHA in
the artifact folder's `full-commit.txt` on the same isolated branch. Use a current Omarchy lease,
a private target and the shared OptiX lock. The commands below leave the theme brief alone.

## Source and build

```bash
set -euo pipefail
out="$HOME/plugin-ui-renders/ca-72/pneumatic-works/full-replay"
mkdir -p "$out"/{checks,pack,tmp}
export CARGO_TARGET_DIR="$out/cargo-target" TMPDIR="$out/tmp" RUST_TEST_THREADS=1
export CA72_3D_PACK="$PWD/design/pack"
uptime
cat /proc/pressure/{cpu,memory,io}
free -h
df -h "$out"
printf 'controls = []\n' > "$out/checks/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture > "$out/checks/empty.log" 2>&1 || status=$?
test "$status" -eq 101
expected=$(rg -c '^\[\[controls\]\]' design/controls.toml)
rg "$expected missing" "$out/checks/empty.log"
nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
env -u CA72_3D_PACK CA72_3D_DUMP=1 nice cargo test --locked -j2 -p ca72-plugin \
  --test panel_3d_inventory panel_3d_manifest_covers_the_live_editor -- --nocapture \
  > "$out/checks/stock-census.log"
sed -n '/BEGIN CA72 MANIFEST/,/END CA72 MANIFEST/{/CA72 MANIFEST/!p}' \
  "$out/checks/stock-census.log" > "$out/checks/stock-controls.toml"
nice cargo test --locked -j2 -p ca72-panel --lib
nice cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib \
  standalone_settings::tests -- --test-threads=1
for check in clicks_flip_switches_pick_legends_and_turn_power \
             the_mouse_wheel_turns_a_knob_until_it_rests \
             the_pitch_wheel_settles_in_its_detent \
             the_velocity_meter_is_dark_until_assigned \
             knob_entry_opens_every_operable_knob_and_selector_without_a_gesture; do
  nice cargo test --locked -j2 -p ca72-plugin --features pneumatic-preview --lib "$check"
done
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- \
  design/pack "$out/default-pack.png" --scale 0.444015444015444
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- "$out/native-art" design/pack
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$out/source-layout"
nice cargo clippy --locked -j2 -p ca72-panel --features native-preview --lib -- -D warnings
nice cargo clippy --locked -j2 -p ca72-plugin --features pneumatic-preview \
  --example pneumatic_preview -- -D warnings

build() {
  nice cargo --config 'profile.dev.package.ca72-panel.opt-level=3' \
    --config 'profile.dev.package.ca72-plugin.opt-level=2' "$@"
}
build build --locked -j2 -p ca72-plugin --features pneumatic-preview --example pneumatic_preview
nice cargo build --locked -j2 -p ca72-fx-helper
```

## OptiX and native review

```bash
flock --verbose "$HOME/plugin-ui-themes/shared/omarchy-cycles.lock" bash -c '
  set -eu
  hostname
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$1"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
  export XDG_CACHE_HOME="$1/cache"
  exec nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/concept/hero.py --native "$1"
' pneumatic "$out" > "$out/checks/cycles.log" 2>&1
nice python -B design/full/pack_assets.py "$out"
nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/full/verify_scene.py "$out"
export CA72_PNEUMATIC_LAYOUT="$PWD/design/pack"
export CA72_PNEUMATIC_ART="$out/pack" CA72_PNEUMATIC_REVIEW="$out/replay"
build test --locked -j2 -p ca72-panel --features native-preview --lib \
  pneumatic_native_artwork -- --ignored --nocapture > "$out/checks/native-artwork.log" 2>&1
for name in selector context drawer fx rail notices effect_browser audio_midi lower; do
  build test --locked -j2 -p ca72-plugin --features pneumatic-preview --lib \
    "pneumatic_${name}_witness" -- --ignored --nocapture > "$out/checks/$name.log" 2>&1
done
build test --locked -j2 -p ca72-plugin --features pneumatic-preview --lib \
  pneumatic_preview_replay -- --ignored --nocapture > "$out/checks/native-interactions.log" 2>&1
design/full/capture-window.sh "$out" 1380
design/full/capture-window.sh "$out" 3840
bash design/full/capture-startup-error.sh "$out" "$CARGO_TARGET_DIR/debug/examples/pneumatic_preview"
nice python -B design/full/verify_outputs.py "$out"
nice python -B design/full/verify_witnesses.py "$out" --require-complete
```

The native drawer replay enters the same source renderers and input dispatch used in the
window. Its device fixture uses the standalone host with device access disabled. Its FX list
uses the shipped editor with the existing fake catalog for deterministic entries. The X11
captures use a temporary memory-backed state directory and the real device-free standalone wrapper.
They open Settings and Audio & MIDI with pointer clicks at both viewport widths, then press
the source Refresh button.
The native cabinet and its fixed circuit loom are separate images. Dynamic source cables,
QUALITY, panel indications and display ink are drawn by the preview at runtime.
The locked render also emits a MACRO substrate from the same rig and a cabinet pass with
all three performance sockets hidden. The latter is the pixel comparison baseline. Check
source press, release and scroll on both passive sockets and a live Velocity patch.

For a second theme, reuse the integration commit identified in the freeze's
`integration-commit.txt` together with the inventory contracts already present on the branch.
`Panel3DAssets` loading, registered hardware poses, source keyboard and rail integration and
dirty compositing are reusable. The Pneumatic environment and example names, popup colours,
drawer pipe and cloth styling belong to this theme. Use the next theme's own pack, layout and
art at the same installation scale. Runtime art links the exported registered parts to source
IDs. A reused generic lower sprite keeps its originating body and uses the lower control's
source position and size.
