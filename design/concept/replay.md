# Board-Form Concrete source and drawing replay

The [launch brief](../launch.md), [design](../brief.md), [references](../references.md) and
[surface audit](../surfaces.md) apply to the themed preview of the entire CA-72.

## CPU-light replay

Run from the theme checkout at the review commit. The stock supplement commit must be reachable
locally. Fetch the published CA-72 theme branches from GitHub to obtain it. Write all output
outside the checked-out tree. The scripts use the previously verified stock-453 input, the
installed source assets and the locked plugin-kit glyph data.

```sh
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/board-form-concrete/replay-$(git rev-parse HEAD)"
mkdir -p "$out"
python design/concept/source.py > "$out/source-replay.log"
printf 'controls = []\n[excluded]\n' > "$out/empty.toml"
if python design/concept/source.py --manifest "$out/empty.toml" > "$out/source-negative.log" 2>&1; then
  exit 1
fi
rg -q '^missing 455,' "$out/source-negative.log" || exit 1
uv venv --no-project "$out/tools"
uv pip install --python "$out/tools/bin/python" fonttools==4.69.1 pillow==13.0.0
"$out/tools/bin/python" design/concept/draw.py "$out" > "$out/vector-replay.log"
```

The Python replay verifies the stock-453 checksum in its original home-relative working
directory and reads the pinned source declarations and draw/hit data. It adds the two source-visible
inert GLIDE and DECAY nuts to the stock inventory. The resulting manifest contains 455 placements,
155 parameter bindings and 316 placements without parameter bindings. Three parameters are
excluded for documented source reasons. The manifest uses the FX variant for the canonical rail
coordinates. The check reads and verifies the hosted rail variant as well. Physical screws and
plates are drawn landmarks. The state witnesses use representative user-provided preset and
device names.

The raster step requires `rsvg-convert`. It generates 3840 px `viewBox` proofs and 1380 and
860 px counterparts at the same coordinates, measures optical cap gaps and checks the union of
manifest IDs associated with the proof views. Menu/list association is by template. It also
writes unscaled crops directly out of 4K PNGs. The drawings use the committed CA-72 outlines and
source seven-segment masks, the plugin-kit's dot-matrix glyphs, the bundled note type and the
source QUALITY/PHONES images. The bare plate is separately drawn.

The vector UI is an orthographic concept and has drawn approximations for material relief,
shadow and light intensity. The project compositor and render kit remain the production
foundation. The branch adds an `Arrangement` layout and regression tests using the pinned
panel and editor source. The inventory and drawing scaffold came from the published CA-72
Haute Horlogerie work, with the inert fixture mapping adapted from Lagos Sign Shop. The
terraces, cast-iron parts, geometry and material direction are original to this theme.

## Native gate under the next assignment

With a fleet lease and scratch target directory, use the committed source test to enumerate
`Params::param_map()`, read the themed `Arrangement` and exercise stock panel hit helpers.

```sh
export CARGO_TARGET_DIR="$out/cargo-target" RUST_TEST_THREADS=2
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
```

The native negative control uses `CA72_3D_MANIFEST="$out/empty.toml"` on the first command
and should name missing IDs. The separate scene/render/interaction gates need the named
Cycles parts and preview compositor. The current assignment ends at the frozen vector and
source packet. The orchestrator owns the independent concept review and next assignment.
