# Solarpunk Glasshouse source and vector handoff

The review target is the CA-72 preview. The first branch commit records the exact Solarpunk Glasshouse theme. The base is `a561a27e135c699823a4360534b3fca5af26348a`. Stock hit geometry is retained deliberately. The vector proof explores the materials and shape family without changing the input dispatcher. These proofs are the CPU-only precursor to the native concept, under the Legion group lease.

## Evidence and CPU replay

The evidence folder is `~/plugin-ui-renders/ca-72/solarpunk-glasshouse/source-vector/`. `revision.txt` names the exact theme commit. `SHA256SUMS` covers the original stock inputs, source proof exports and replay logs, every SVG and three independently rasterized sizes, and the 1:1 crops. The three proofs of the same view use one master viewBox. Pixel comparison against the normalized 3840 image is in `checks/raster-placement.tsv`. Caption ink is outlined using the repository's URW Gothic Demi. `checks/optical-gaps.tsv` records any gap below half the smaller cap height after outward pixel rounding. The source SVG overlays supply their own text. The gap audit applies to the themed outlined captions.

From the frozen worktree, with Python 3.11+ and `fonttools==4.69.1`, `pillow==13.0.0` installed in a virtual environment outside the repo, and `rsvg-convert` available:

```sh
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/solarpunk-glasshouse/source-vector"
inputs="$HOME/plugin-ui-themes/inputs/inventories"
python -B design/concept/replay_source.py "$inputs" "$out"
python -B design/concept/draw.py "$out"
python -B design/concept/verify_proofs.py "$out"
(cd "$out" && sha256sum -c SHA256SUMS)
```

To render fresh evidence, use an empty external scratch directory with the checked `native-art`, `native-dialog`, `source-layout` and `plugin-kit-materials.rs` inputs copied from the frozen evidence. Copy the stock source inputs only as data. The primary assets are the CA-72 artwork exporter and lower layout exporter from the stock-mapped Pneumatic Works concept, and the pinned plugin-kit source at `91faf69ae98045b9c1d3b4846c7831262353be98`. The source glyph samples and keyboard shapes are invariant under that concept's upper control relocations. The archived ULTRA SVG text was cross-checked, then positioned using `source-layout/ultra-stock.json` from the compiled stock checker. The native Dialog SVG had Tempo focused at capture time. The vector replay applies the stock Refresh focus stroke at the source action rectangle. The native harness now captures that focus directly when rebuilt.

The stock-455 headless test executable was built at `81447484be547af4d18553b6dd755b1a7e784902` with SHA-256 `f1f6a50ba439eef87b1ec60f023b16f3845bbd7008528977b691f0f6d2aefae9`. Its source provenance and original test logs are under `stock-native/`. On Legion the same executable ran against the theme commit's untouched 455-row manifest using stock `Arrangement::official`, with no display set. `checks/archived-checker-theme-manifest.log` reports the live stock `Params::param_map()` result. `checks/source-replay.log` records the distinct comparison and handler audit from the exact theme worktree. The archived executable is a baseline, so it cannot catch native compile errors introduced after its source commit.

## Native assignment after handoff

Use a separate output and target directory and an authorized fleet lease. The vector drawing positions remain an input to the native work. Run these without `CA72_3D_PACK` unless an actual candidate pack has been introduced:

```sh
env -u CA72_3D_PACK CA72_3D_DUMP=1 CA72_3D_MANIFEST="$PWD/design/controls.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
nice cargo test --locked -j2 -p ca72-panel
nice cargo clippy --locked -j2 -p ca72-panel -p ca72-plugin --tests --examples -- -D warnings
CA72_DIALOG_EVIDENCE="$out/native-dialog" nice cargo test --locked -j2 -p ca72-plugin \
  --features standalone-production --lib standalone_settings::tests -- --test-threads=1 --nocapture
CA72_ULTRA_NOTICE_EVIDENCE="$out/native-dialog" nice cargo test --locked -j2 -p ca72-plugin \
  --features standalone-production --lib ultra_notice_consumes_pointer_and_persists_read -- --nocapture
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$out/source-layout"
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- "$out/native-art"
```

Replay the empty manifest and remove Refresh, ULTRA dismissal and each passive jack in turn to prove the exact native checker rejects omissions. Then use the existing CA-72 studio rig and lower exporter to model and render the concept hero and full instrument. Do not proceed into the production asset pass until the orchestrator has returned the independent concept verdict. Complete the scene/atlas check, compositor pixel and hit test, all-state interaction, and a second independent critic round on the full build. The dedicated preview is the target.
