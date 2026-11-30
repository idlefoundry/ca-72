# Reproduce the evidence

Run the CPU-light source checks from the theme worktree root. The planning snapshot is pinned by the shared checksums. The vector tool uses Pillow, URW Gothic Demi and the Cargo.lock plugin-kit checkout. It writes SVG source without rasterizing.

```sh
(cd ~ && sha256sum -c plugin-ui-themes/inputs/overnight-checksums.sha256) > design/evidence/shared-inputs.txt
python design/layout.py > design/evidence/static-source.txt
python design/elevations.py > design/evidence/outline-captions.txt
python design/check_elevations.py > design/evidence/vector-coverage.txt
rustfmt --edition 2024 --check crates/ca72-plugin/tests/panel_3d_inventory.rs
git diff --check
```

The static source check reads 158 host parameter declarations and 117 panel-control declarations, including the LFO constructors. The theme maps 155 host parameter IDs and 311 non-parameter placements across 450 total placements. The checker accounts for three exclusions and fails on duplicate IDs, elements and bindings. The placement comparison records source and theme coordinates. It enforces fixed hit sizes and bounds and checks overlap across visible groups. Natural key bounding boxes intersect accidentals, so the vector check uses notched key shapes and their centers. Popup layouts need live focus and scroll replay.

The Rust gate reuses CA-72 Grid Mimic Board's independent inventory approach (`63973c4f24a28db9478e1d89a225895c713b6737` on origin). It walks `Params::param_map()` for bindings and detents, verifies the empty manifest fails, opens the draft layout through the panel crate and checks upper assembly center hits. The standalone tempo key checks use existing hit helpers. Execution is pending.

## Live source replay, when assigned

Use a suitable fleet lease and replay from the evidence commit. Save the complete logs into the next exact-commit checksum set.

```sh
cargo test -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
CA72_3D_DUMP=1 cargo test -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo run -j2 -p ca72-panel --example check_pack -- design/pack
cargo test -j2 -p ca72-panel
cargo clippy -j2 -p ca72-panel -p ca72-plugin --all-targets --features ca72-plugin/standalone-production
```

Replay every hit in the compositor with actual visibility and values. Check QUALITY, fold, alternate octave roots, preset and FX list scroll, focus and value entry. Exercise every selector with small accumulated drags, click and scroll. Test both conditional oscillator key families and the stock waveform legends. Confirm routes attach to the moved knob and jack geometry, clip to the current page, and invalidate previous and current damage regions. Keep popup focus above the panel. Trigger Audio & MIDI Refresh at its center and by pressing Enter with footer focus 9. Verify the same action submits in both cases and draft edits survive. Check picker precedence, local error presentation, Cancel and Apply/Done separately.

Export the same-rig concept hero and state studies first. Compare actual raster placement at 3,840 and 1,380 px, inspect caption ink at both and save source replay logs with the images. Prove every manifest scene element and atlas state in the appropriate view, then check compositor center hits and compare center pixels against the bare plate. The orchestrator starts independent concept review after freezing that evidence. The full build starts after the concept gate passes.
