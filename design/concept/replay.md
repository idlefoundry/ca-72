# Drawing replay and handoff

The drawing-only assignment uses the [brief](../brief.md), [craft references](../references.md), [stock-aligned manifest](../controls.toml) and [surface audit](../surfaces.md). Source geometry starts at the pinned origin/main commit in the brief. The proof reuses stock control centres. The new cabinet, peg caps, tailpiece, filter aperture, engraving and routing are original proposals.

The 453-row stock supplement was exported from `f331211ce11287a8e90c4cb59b9ad7a7250ec340` and verified against its separate SHA-256 manifest under `~/plugin-ui-themes/inputs/inventories`. The inventory format includes composite controls, repeated row templates, and viewport-owned modal actions. Its stored rail represents standalone. The generator reads the plug-in rail spacing separately from the pinned Rust source. It preserves both keyboard shape and point-priority conventions. Runtime true hit geometry takes precedence over a planning rectangle, including circular pots, clickable selector legends, title gutters, padded buttons and preset/FX list rows.

The Rust completeness harness reuses the inventory reader from the stock-export commit. The standalone geometry shim is scoped to tests here. It mirrors `Dialog::svg`, `Dialog::press` and the menu arithmetic on the pinned branch, and `source_replay.py` independently compares their key geometry with the manifest. Production code follows the pinned commit byte-for-byte. The source text replay extracts direct/nested parameter IDs, upper centres and standalone pointer geometry from the current checkout. It compares sensitive source files to the pinned base and every stock-exported manifest entry to the checked-in manifest. The native `Params::param_map()` test is the next gate.

## Reproduce the CPU proofs

The input bundle must be available at `~/plugin-ui-themes/inputs`. The source dot glyphs load from the Cargo Git cache at the exact plugin-kit materials revision in the panel crate's Cargo manifest. The tool requires Python 3.11 or newer, FontTools, Pillow and rsvg-convert. On Legion the drawing environment used FontTools 4.69.1 and Pillow 13.0.0. Fonts and stock QUALITY art come from this checkout. Run from the theme root and set an output directory outside the checkout.

```sh
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/luthiers-soundboard/replay-drawing"
mkdir -p "$out/checks"
python -B design/concept/source_replay.py > "$out/checks/live-source-text.log"
printf 'controls = []\n' > "$out/checks/empty-controls.toml"
if python -B design/concept/source_replay.py --manifest "$out/checks/empty-controls.toml" \
    > "$out/checks/empty-rejection.log" 2>&1; then
  exit 1
fi
python -B design/concept/draw.py "$out" > "$out/checks/drawing.log"
python -B design/concept/verify_rasters.py "$out" > "$out/checks/raster-replay.log"
```

The proof is drawn in the source 3108-unit coordinate system. The width and height use the stock runtime aspect, giving 3840 × 2193 for expanded, 3840 × 1286 for folded, 1380 × 788 and 1380 × 462 at the default width. The 860 proofs describe minimum-width layouts. Each PNG rasterizes its source SVG at the named size. Dim and active parts, display ink, cables and modal elements belong in the dynamic compositor. `static-upper` is the bare fixed artwork study.

## Rig and materials for later modeling

Reuse `tools/panel-3d/studio_rig.py` and the shared zero-plane Y-up GLBs for the rocker, toggle, jack, lens and keys. Reuse the knob pivot/base and replace the grip silhouette with the ebony paddle from the parts study. The key travel study moves the hinge edge and front silhouette. Use one orthographic camera scale and one broad key from upper left throughout. The vector proofs share a single wood palette and gradient direction. In the physical rig, keep the bookmatched spruce quiet beneath the print, the maple cross figure distinct, and the clearcoat at zero. The purfling and bezel lip sit flush. Reserve bright catches for the exposed metal and lenses. Export fixed print at ≥ 1.4× 4K width.

Treat state labels in inventory as production requirements. Stock art is GPL repository material and remains within the theme branch's source licensing. The museum references are links. FX title, status and device values in the drawings are illustrative. Source styling and input behavior remain authoritative if a stand-in row or overlay in the drawings differs from its runtime rendering.

## Gates after this assignment

With coordinator authorization on the native-build host, run the Rust inventory walk and an intentional empty-manifest failure using a separate target dir.

```sh
CA72_3D_DUMP=1 cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
CA72_3D_MANIFEST="$out/checks/empty-controls.toml" \
  cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory
cargo test --locked -j2 -p ca72-panel --lib
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
cargo test --locked -j2 -p ca72-plugin --lib quality_s_opening_follows_quality_and_ultra_s_note_is_read_once
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

The orchestrator owns the independent review and the next authorization. Scene coverage, atlases, physical previews, compositor interaction at every hit/state and native performance follow on the assigned host.
