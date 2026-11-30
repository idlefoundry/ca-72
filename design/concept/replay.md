# Lagos Sign Shop concept replay

Run from the exact review commit in its own checkout. The stock-453 file is a
planning input. The source replay rereads the pinned CA-72 panel and editor,
compares the checked-in manifest, and checks the source differences listed in
the resulting log. The source comparison covers all 117 panel IDs and 158
parameter declarations, including the three reasoned exclusions. It also
checks the shipped layout centres and the Audio & MIDI and ULTRA paths.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/lagos-sign-shop/replay-$(git rev-parse HEAD)"
stock="$HOME/plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml"
mkdir -p "$out"
(cd "$HOME" && sha256sum -c plugin-ui-themes/inputs/inventories/ca-72-stock-453.sha256)
gh api 'repos/idlefoundry/plugin-kit/contents/crates/plugin-kit-materials/src/lib.rs?ref=91faf69ae98045b9c1d3b4846c7831262353be98' \
  --jq .content | base64 -d > "$out/plugin-kit-materials.rs"
uv venv "$out/venv"
uv pip install --python "$out/venv/bin/python" fonttools==4.69.1 pillow==13.0.0
printf 'controls = []\n[excluded]\n' > "$out/empty.toml"
if python design/concept/source_replay.py "$stock" --check "$out/empty.toml" > "$out/empty.log" 2>&1; then
  exit 1
fi
rg '455 missing' "$out/empty.log"
python design/concept/source_replay.py "$stock" > "$out/source-replay.log"
nice "$out/venv/bin/python" design/concept/draw.py "$out/proof" "$out/plugin-kit-materials.rs"
"$out/venv/bin/python" design/concept/check_rasters.py "$out/proof"
```

## Native gate for the next assigned stage

The CPU drawing reservation allows source checks and direct SVG rasterization.
This checkout adds a Rust completeness test using `Params::param_map()`, the
current arrangement and hit helpers, with a small test-only geometry adapter
for the stock standalone dialog. Run the empty manifest and filled manifest on
the authorized native host. The existing application source is byte-identical
to the pinned base. The test geometry is checked against that source by
`source_replay.py`.

```sh
CA72_3D_MANIFEST="$out/empty.toml" \
  cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory \
  panel_3d_manifest_covers_the_live_editor -- --nocapture
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

The first native command is expected to fail with missing controls. The native
interaction checks must also replay the two effects rail variants, typed and
pointer keyboard events, Audio & MIDI Refresh and menu focus, and first-use
ULTRA at both window heights. Use the CA-72 preview compositor and shared
metric studio rig before a full-build gate.

## Proof index

Each name appears at 860, 1380 and 3840 pixels. `face` is the blank upper
painted plate. The `*-plate` views have unlit displays and free caps. Composed
views demonstrate values, selection, routing leads and conditional fixtures
on transient overlays. Key travel and the six part details are in `crops/`.

- Main pages and alternate width: `upper`, `global`, `collapsed`,
  `keyboard`, `lfo`, `macro`, `expression`, `arp`.
- Standalone: `standalone`, `fx-empty`, `fx-loaded`, `fx-browser`,
  `fx-parameters`, and the `audio-*` dialog and menu states.
- Presets, MIDI, context and notices: see [surface audit](../surfaces.md).
  `conditional` shows continuous WAVEFORM keys and LO-range TIMED keys.
  `quality-state-*`, `ultra-split`, `ultra-whole` and `collapsed-ultra`
  show indicator and dismissal contexts.
- `parts-and-travel` and the `key-travel-*` proofs use the same front-on
  scale, positions and finish palette. Physical travel is a vector silhouette
  proposal. Lit lamps and display values are compositing samples.
