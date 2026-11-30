# Jacquard Loom source and vector replay

The branch is `ui3d/ca-72/themed-jacquard-loom` based on pinned main `a561a27e135c699823a4360534b3fca5af26348a`. See the [launch brief](../launch.md), [material brief](../brief.md), [references](../references.md) and [surface audit](../surfaces.md).

## Reproduce on the review commit

Run from the theme checkout. The planning TOML and its producer SHA must be present in the shared inputs, and the producer commit must be available in the Git object store. Keep generated data outside the tree.

```sh
export PYTHONDONTWRITEBYTECODE=1
(cd "$HOME" && sha256sum -c plugin-ui-themes/inputs/inventories/ca-72-stock-453.sha256)
out="$HOME/plugin-ui-renders/ca-72/jacquard-loom/replay-$(git rev-parse HEAD)"
mkdir -p "$out"
python design/concept/source.py > "$out/source-replay.log"
uv venv --no-project "$out/venv"
uv pip install --python "$out/venv/bin/python" fonttools==4.69.1 pillow==13.0.0
"$out/venv/bin/python" design/concept/draw.py "$out" > "$out/vector-replay.log"
```

With the packet's compiled stock and themed dumps available, add `--stock-dump "$packet/checks/stock-rust.log" --theme-dump "$packet/checks/theme-rust.log"` to the source replay to compare every field. The empty-manifest control uses `--manifest "$packet/checks/empty-controls.toml"` and must fail with 453 missing placements. The prebuilt supplement checker is corroboration and ran the real panel arrangement, upper hit testing and selector legend hit testing against this theme's layout. Its stale draw-size hits for the rail and Tempo are recorded as 15 differences. Source replay derives the corrected click extents from pinned main. Audio & MIDI has equivalent inline geometry and action handling on pinned main, and ULTRA has the source's existing viewport check and NoteRead action.

The source inventory has 453 placements across 25 surface buckets, including 139 placements that bind 155 parameter IDs and 314 parameter-free placements. Three hidden IDs are excluded with reasons. The manifest preserves the control kinds, hit sizes and state domains. The Python replay checks declarations, ids, source geometry, exact field parity and dispatch order. It exercises the paging and black-key-priority calculations from source against fixed examples. The Rust inventory test reads `Params::param_map()`, the panel's `Arrangement`, and source draw/hit helpers. It and the CPU drawing scaffolding reuse shared approach from CA-72 Haute Horlogerie commit `178d8168`; the beech, linen, warp layout treatment and card rail are Jacquard Loom's design.

## Inspect the packet

The whole-panel proofs are drawn directly from vectors at 3840, 1380 and 860 pixels wide. The source aspect ratio yields 3840×2193 expanded and 3840×1286 collapsed. The startup error is a separate window of another aspect ratio. The physical study uses the same palettes and unit scale and includes released/depressed key profiles. The dots come from the locked plugin-kit materials source, seven-segment masks from the panel, and musical notation from the bundled FreeSerif subset. The plate witness keeps fixed apertures, markings and inert fixtures. The assembly witnesses show pointers, illumination, live values and assignments.

The packet indexes every proof, crop and replay under `SHA256SUMS` and records the exact branch SHA in `commit.txt`. The coverage TSV associates each vector view with placement IDs. A menu row template can stand for multiple repeatable source rows. It is evidence for planning coverage, with runtime clipping, condition combinations and exact compositor interaction still to verify.

## Review gate

- **§1 and §4** The source/vector lane and its push can be verified from this packet. The production scene, atlas/state export, compositor centre and interaction checks, Cargo tests and Clippy need the next authorized stage. The orchestrator routes both independent reviews.
- **§6 items 2, 4, 6, 10–14 and 17** inspect the hero at 3840 and 1380, the 1:1 crops and bare plate, the physical study and the surface witnesses. The optical check uses actual font outline and illuminated dot bounds with a half-cap-height threshold for neighbouring captions on the same visible layer. The warp goes oscillator/noise/external input → mixer → ladder filter → VCA → output, with a branch back to external input and standalone FX downstream.
- **§6 items 1, 3, 5, 7–9, 16 and 18** the vector studies express material, lighting direction, movement and brightness intent. Native material, shadow, alpha, interpolation, linear-light, all-state, performance and scene/render-level completeness verification remain pending. Item 15 applies to editor integration. This is a preview target.

For the next authorized runtime pass, use an external target directory under the appropriate host lease.

```sh
export CARGO_TARGET_DIR="$out/cargo-target" RUST_TEST_THREADS=2
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo clippy --locked -j2 -p ca72-plugin --tests -- -D warnings
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
```

The Rust test also accepts `CA72_3D_MANIFEST` for the empty-manifest check and `CA72_3D_LAYOUT` when dumping the themed arrangement with `CA72_3D_DUMP=1`.
