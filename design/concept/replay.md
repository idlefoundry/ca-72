# Source and vector handoff

The Idle Foundry Forge concept uses the stock 3108-unit footprint and source positions. The cast shell, recessed steel beds, heat-blued hardware and ember runner are original drawings. See the [brief](../brief.md), [craft sources](../references.md), [control map](../controls.toml) and [surface audit](../surfaces.md). In a frozen packet these documents sit together under `inputs/`.

The 453-row planning file comes from stock-export commit `f331211ce11287a8e90c4cb59b9ad7a7250ec340`. The inventory TOML and its source-commit file were verified using `ca-72-stock-453.sha256`. The live source adds two fixed fixtures. `art::column` and `art::jacks` place the dim, nut-mounted GLIDE and DECAY jacks in the wheel column at (88, 1268) and (88, 1348). Both have 22-unit rings and no action. The source-derived map has 455 placements, including 155 exposed parameter IDs and 316 placements with no parameter binding. Three editor-hidden or legacy parameter IDs have reasons in the manifest.

The offline drawing and source replay reuse the CA-72 Luthier's Soundboard proof tooling from the published theme branch at `f8c906b5`. The Rust source harness reuses the stock-export inventory reader and the pinned-base standalone geometry shim. The source replay independently extracts its Audio & MIDI constants and verifies the draw, pointer and keyboard dispatch logic. It also checks the parameter IDs, upper and fixed-jack geometry, source hashes, conditional and inert fixtures, typing and pointer dispatch, and ULTRA input ownership. Production source remains at the pinned base.

## Replay the CPU packet

Use Python 3.11 or newer with Pillow and FontTools, librsvg's `rsvg-convert`, and the pinned plugin-kit Git objects in the standard Cargo Git cache. The stock input bundle must be available under `~/plugin-ui-themes/inputs`. From a clean checkout at the review commit:

```sh
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/idle-foundry-forge/cpu-source-$(git rev-parse --short HEAD)"
design/concept/replay.sh "$out"
(cd "$out" && sha256sum -c SHA256SUMS)
```

The packet includes the exact revision, inputs, positive source replay, rejection of an empty manifest, rejection of unamended stock-453, caption measurements and placement and crop logs. Each SVG has direct 3840-, 1380- and 860-wide raster witnesses. Expanded 4K is 3840 × 2193 and folded is 3840 × 1286. The default expanded and folded images are 1380 × 788 and 1380 × 462. Label boxes are measured from the actual outline ink. For each neighboring pair, the Euclidean gap between their ink boxes must reach half of the larger cap height. The raster replay samples identifiable feature edges at all three widths and compares centers in drawing units. The white and black key travel comparison uses identical 1:1 crop coordinates in the released and actuated drawings.

The static upper plate contains the cast runner, engraved captions and passive PHONES fixture. Positions for movable parts and the lit or selected artwork belong to the composite. Drawings for menus, preset records, status, values and device names use representative content. Native rendering will use live plugin data and the stock input priorities, including circular knob hits, selector legends, padded button edges, and the modal action regions. The vector parts and keyboard studies illustrate the shared upper-left lighting direction and hinge travel.

## Native review gates

On the assigned host, run the Rust inventory test and intentional empty-map failure with a separate Cargo target directory. The live walk uses `Params::param_map()`, the panel arrangement and source hit functions. The first-use ULTRA and standalone settings tests exercise the interaction paths recorded by the CPU replay.

```sh
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" \
  cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
cargo test --locked -j2 -p ca72-plugin --lib quality_s_opening_follows_quality_and_ultra_s_note_is_read_once
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

Use `tools/panel-3d/studio_rig.py` for the native scene and shared lights. Reuse the stock pivot and mounting geometry. Preserve the forge's fine-grained casting, satin heat-tint and directional steel lay in the material maps. The recessed trough runs under the silkscreen plane. Render the source QUALITY art in its dynamic opening and preserve dark bezels around the other animated lenses. Native scene objects, exports, 4K atlas checks, full input and performance checks, and both independent critic verdicts remain gates. The orchestrator owns the review launch and next assignment.
