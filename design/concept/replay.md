# Glacier Optics source and vector replay

Use the [launch brief](../launch.md), [design brief](../brief.md), [references](../references.md)
and [surface map](../surfaces.md) for the review. The native layout is [layout.toml](../layout.toml)
and the themed inventory is [controls.toml](../controls.toml).

## Legion replay

Run from a clean checkout at the review commit. The checksum manifests use paths relative to
the home directory. Keep both supplied stock inventory versions and their sidecars in
`~/plugin-ui-themes/inputs/inventories`. The Git object for the stock-453 supplementary source
commit must be reachable locally for the source diff.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
out="$HOME/plugin-ui-renders/ca-72/glacier-optics/replay-$(git rev-parse HEAD)"
mkdir -p "$out"
python design/concept/source.py > "$out/source-replay.log"
printf 'controls = []\n[excluded]\n' > "$out/empty.toml"
if python design/concept/source.py --manifest "$out/empty.toml" > "$out/source-negative.log" 2>&1; then
    exit 1
fi
rg -q '^missing 455, duplicate 0, extra 0, unmapped 0$' "$out/source-negative.log"
venv=$(mktemp -d "$HOME/plugin-ui-themes/glacier-replay.XXXXXXXX")
uv venv --no-project "$venv"
uv pip install --python "$venv/bin/python" fonttools==4.69.1 pillow==13.0.0
"$venv/bin/python" design/concept/draw.py "$out" > "$out/vector-replay.log"
```

The Python check reads declarations, upper positions and the editor's draw, hit and dispatch
source at the selected commit. It verifies both supplied inventories, records source
differences and checks the staged geometry. The compiled stock-455 dump confirms the two
passive jacks and the rest of the physical inventory. It calls the same viewport-wide ULTRA
action `notices.ultra_first_use_dismiss` and records core modes where the staged manifest
records viewport and persistence states. The source replay verifies this single coordinate
and behavior mapping explicitly. The compatibility exclusions are documented in the manifest.

The drawing uses existing CA-72 geometry and cabinet fixtures, source URW Gothic outlines,
note glyphs, seven-segment letter masks and the pinned plugin-kit dot matrix. The stock
QUALITY illustration and PHONES image remain in the composite. Optical hardware, slab and
routing graphics are Glacier Optics designs. The source and draw harnesses reuse the CA-72
Board-Form Concrete branch's inventory and drawing scaffold. No production editor code or
plugin-kit code changes are required for the vector proof.

The draw step needs `rsvg-convert`. It creates SVGs and direct PNGs at 3840, 1380 and 860 px
widths with a common viewBox. The full vector artboard has aspect ratio 3108:1775. The collapsed
artboard uses 3108:1041. Menu rows use representative content and templates. The check measures
visible caption ink boxes per layer, samples paint at representative control centres against
the bare plate, verifies the passive jacks across lower layouts and samples the brightness step
at the optical coupler.

## Native checks for the next assignment

Use the selected fleet build host and a scratch target directory. The staged Rust checker uses
`Params::param_map()`, `Arrangement::read`, panel hit helpers and editor inventory. The
current CPU-light assignment ran the source-text and vector replays. The runtime checker
still needs to be compiled and executed on this exact ref.

```sh
export CARGO_TARGET_DIR="$out/cargo-target" RUST_TEST_THREADS=2
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test --locked -j2 -p ca72-panel --lib
cargo test --locked -j2 -p ca72-plugin --features standalone-production --lib standalone_settings::tests
cargo test --locked -j2 -p ca72-plugin --lib quality_s_opening_follows_quality_and_ultra_s_note_is_read_once
cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

For a negative native run, set `CA72_3D_MANIFEST` to the empty fixture on the first command.
The native draw/hit/dispatch, Blender scene and exported sprite checks, composition, runtime
performance and independent reviews remain with the next assignment.
