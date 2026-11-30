# Alpine Cartography source and vector handoff

The preview concept retains the official placement grid. The lid's engraved trace runs down
from the oscillator bank into the mixer. Noise and external input enter the same mixer.
From there the signal goes through the filter and VCA to main output. Standalone effects, if
installed and enabled, follow the synth output. This follows `crates/ca72/src/voice.rs` and
`crates/ca72-plugin/src/lib.rs`. The birch patterns are original contour drawings. References
and palette are in [the brief](../brief.md).

The proof packet contains the progress report, source and raster checks, exact commit, hashes,
the full-size hero and every vector surface proof, and six detail crops. List data and live
values in the proofs are examples. The retained geometry for ordinary views comes from the
official layout and the source inventory. Placement templates document transient surfaces whose
position or number of rows depends on the current data. The four upper selector artwork sets
read the waveform and filter paths from the CA-72 panel source. Dot matrices read the pinned
plugin-kit ASCII glyph table, and numeric glass reads the panel's seven-segment table. The
stock QUALITY stills in the vector previews approximate the aperture composition. The native
art exporter exercises the source composition when run in the next stage.

## CPU-only replay

Run at the review commit. Put the artifact directory outside the worktree. The first two
inputs are independently checksummed stock snapshots. The 453 snapshot plans all interactive
placements. The later compiled 455 snapshot also derives the passive sockets. Three Audio &
MIDI menu regions use the wider hit geometry from pinned main. The menu row, both halves of
the footer, and the draw origin all share the extracted standalone geometry with the editor.

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/alpine-cartography/replay-$(git rev-parse HEAD)"
stock="$HOME/plugin-ui-themes/inputs/inventories"
mkdir -p "$out"
(
  cd "$HOME"
  sha256sum -c plugin-ui-themes/inputs/inventories/ca-72-stock-453.sha256
  sha256sum -c plugin-ui-themes/inputs/inventories/ca-72-stock-455.sha256
)
gh api 'repos/idlefoundry/plugin-kit/contents/crates/plugin-kit-materials/src/lib.rs?ref=91faf69ae98045b9c1d3b4846c7831262353be98' \
  --jq .content | base64 -d > "$out/plugin-kit-materials.rs"
python design/alpine/source.py --stock "$stock/ca-72-stock-453.toml" \
  --compiled-stock "$stock/ca-72-stock-455.toml"
printf 'controls = []\n' > "$out/empty.toml"
if python design/alpine/source.py --stock "$stock/ca-72-stock-453.toml" \
  --manifest "$out/empty.toml"; then
  exit 1
fi
uv run --no-project --with fonttools --with pillow python design/alpine/draw.py \
  --plugin-kit-source "$out/plugin-kit-materials.rs" --out "$out/views"
uv run --no-project --with pillow python design/alpine/verify.py "$out/views"
```

Rasterize with librsvg and Noto Serif. The scripts work at 3840, 1380, and 860 pixels.
The 860-pixel proof preserves the stock minimum editor width. The collapsed window clips the
lower area separately. The static plate omits knob positions, glass values, live lamps,
selections and cables. The GLIDE and DECAY sockets remain in the static artwork as translucent
passive hardware, exactly where `art::jacks` and `export_lower_3d` find them. In normal
views they belong to the wheels. Preset browser, MACRO replacement, and collapsed views
respectively cover, replace and clip them.

## Runtime audit

| Area | Source behavior to preserve in the native preview |
| --- | --- |
| Input ownership | `Editing::press` gives release notes and Audio & MIDI the click before it resolves rail or panel targets. First-use ULTRA consumes a press before underlying dispatch and stores `NoteRead`. `Editing::keyed` handles quit and tracked key release, then respects the current typing, dialog, MIDI, FX or browser owner. ULTRA uses pointer dismissal. |
| Rail and pointer | The editor uses `Rail::Effects` only when the standalone effects chain is available. The plugin rail omits FX and has wider name glass. The shape, selector legend and keybed hit paths continue through the panel crate. The standalone corner uses the tempo and dedicated key hits with their original gating. |
| Audio & MIDI | The focus order is the nine settings rows in draw order, then Refresh, Cancel, and Done or Apply. Tab and Down advance. Shift+Tab and Up reverse. While the menu owns focus, up/down steps one item, Page Up/Down steps ten, Home/End jumps to an end, Enter/Space selects, and Escape/Tab closes the menu. A click in the footer's left or right half pages by ten. MIDI multiselect stays open. |
| Refresh and status | Pointer and Enter both call the shared Refresh action. Refresh calls the standalone app handle and preserves the draft configuration. Phase, actual buffer progress and realtime status derive from the snapshot. Local error, runtime error, validation and runtime warning have source priority. |
| Conditional fixtures | The hit and draw paths suppress TIMED away from LO range and MOD in stepped waveform mode. Expanded, collapsed, split and whole-core ULTRA proofs cover first-use copy and the readable state after dismissal. |

## Native validation for the next assignment

Use the exact head in an isolated worktree. A fleet lease is required before the build and
before Cycles. On this source/vector assignment these commands were staged for handoff.

```bash
export CARGO_TARGET_DIR="$out/native-target"
export RUST_TEST_THREADS=2
CA72_3D_MANIFEST="$out/empty.toml" cargo test --locked -j2 -p ca72-plugin \
  --test panel_3d_inventory panel_3d_manifest_covers_the_live_editor -- --nocapture
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo test --locked -j2 -p ca72-plugin --lib passive_left_jacks_do_not_operate_the_editor
CA72_ULTRA_NOTICE_EVIDENCE="$out/native" cargo test --locked -j2 -p ca72-plugin --lib \
  ultra_notice_consumes_pointer_and_persists_read
CA72_DIALOG_EVIDENCE="$out/native" cargo test --locked -j2 -p ca72-plugin \
  --features standalone-production --lib standalone_settings::tests -- --test-threads=1
cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$out/native-lower"
cargo run --locked -j2 -p ca72-panel --example export_concept_art -- "$out/native-art"
cargo clippy --locked -j2 -p ca72-panel -p ca72-plugin --all-targets --features ca72-plugin/standalone-production
```

The empty manifest command should fail with 455 missing IDs. The filled test walks the
nih-plug parameter map, the panel controls, and source fixture and overlay definitions.
For physical production, export the named scene objects and their states with the existing
`tools/panel-3d` studio/export/calibration path. Run real draw, centre hit and state change
checks for each normal and contextual view. Review the complete native concept and full build
at their separate independent critic gates.
