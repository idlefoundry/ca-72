# Haute Horlogerie source and vector handoff

The scope is all CA-72 source-owned surfaces, themed mode, preview target. The exact launch request and materials are in [launch.md](../launch.md) and [brief.md](../brief.md). The [surface audit](../surfaces.md) maps each source path to the numbered vector proofs.

## CPU-light commands

Run at the review SHA with the published Pneumatic Works supplement commit available in the Git object store. Work in the theme checkout and write generated files outside it.

```sh
export PYTHONDONTWRITEBYTECODE=1
cd "$HOME"
sha256sum -c plugin-ui-themes/inputs/inventories/ca-72-stock-453.sha256
cd -
out="$HOME/plugin-ui-renders/ca-72/haute-horlogerie/replay-$(git rev-parse HEAD)"
mkdir -p "$out"
python design/concept/source.py > "$out/source-replay.log"
uv venv --no-project "$out/tools"
uv pip install --python "$out/tools/bin/python" fonttools==4.69.1 pillow==13.0.0
"$out/tools/bin/python" design/concept/draw.py "$out" > "$out/vector-replay.log"
```

The manifest carries 453 source-derived placements, with 155 parameter declarations assigned to 139 placements and 314 non-parameter placements. Three hidden parameters are excluded with reasons. The Python check compares IDs, declarations (including nested LFO fields), labels, state lists, geometry and unique element names. It recomputes the upper coordinates from the shipped layout against the separately verified supplement, the keyboard from stock source dimensions, and dialog bounds/focus from the inline draw/press/key implementation on pinned main. The rail and Tempo display carry their click extents in the theme manifest. Their separately produced art stays at the source draw size. GLIDE/DECAY jacks, case screws and the nameplate are passive artwork and do not add interaction inventory IDs.

The supplement producer split the dialog geometry out of `standalone_settings.rs` and added a reusable editor viewport helper. Pinned main has inline geometry with the same Refresh, paging and dismissal behavior. The source replay records the textual delta. The branch includes the prior inventory test, adapted to read this theme's `Arrangement` and pinned-main dialog geometry. Generic menus and list rows use repeatable templates. Their final coordinates, clipping and actionable hit priorities remain tied to live context. No production editor code changed.

## Next authorized runtime check

Under the orchestrator's next stage and the appropriate host lease, replay:

```sh
export CARGO_TARGET_DIR="$out/cargo-target" RUST_TEST_THREADS=2
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
```

For the inventory failure check, set `CA72_3D_MANIFEST` to an external file containing `controls = []` and expect exit status 101 mentioning the missing IDs. The test's `CA72_3D_DUMP=1` mode without a layout override emits the official inventory with current click padding. To inspect themed hits in dump mode set `CA72_3D_LAYOUT="$PWD/design/layout.toml"`. The Rust gate reads `Params::param_map()`, the panel `Arrangement` and source draw/hit helpers. The Legion assignment allowed Python source-text replay and vector rasterization only.

## Materials and visual replay

Narrow top-down metal gradients share one lighting direction across the vectors, and the exported study uses the same palette and physical scale. The 4K vector proofs draw directly at width 3840, with matching 1380 and 860 px versions from identical coordinates. The case and aperture remain in the static plate while moving and lit parts live in the populated assembly. The script uses the locked plugin-kit's dot mask table and the panel's seven-segment masks, and embeds the installed source QUALITY artwork. The crops show output pixels at 1:1.

The exact-commit evidence lists checksum entries for every SVG, PNG, crop and source replay log. It contains the builder's stage-level verification limits. A production pack still needs the shared rig, native Cycles sprites and states, runtime windows, full render checks and both independent verdicts.
