# Exact-commit replay

Run from a clean checkout of the Exchange Switchboard drawing commit. The CPU-only replay uses
Python 3.11+, fontTools 4.61.1, librsvg, ImageMagick 7 and the checksummed overnight inputs under
`~/plugin-ui-themes/inputs`. GitHub CLI supplies the pinned plugin-kit source. A verified local
copy can be used by setting `CA72_KIT_SOURCE`.

```bash
uv venv /tmp/ca72-exchange-replay
uv pip install --python /tmp/ca72-exchange-replay/bin/python fonttools==4.61.1
PATH="/tmp/ca72-exchange-replay/bin:$PATH" design/concept/replay.sh /absolute/new/evidence/directory
cd /absolute/new/evidence/directory
sha256sum -c evidence.sha256
```

`drawing-commit.txt` identifies the commit. `evidence.sha256` covers every SVG, all 1380/860/3840
rasters, the 1:1 crops, the exact source-file hashes, the input checks, and the manifest/standalone
source replay log. The drawings can be made again without a graphical session.

The drawing inventory contains 450 placements. 139 of those bind 155 distinct host parameters.
311 are non-parameter placements. The original planning inventory provides 449 entries. The
standalone settings implementation supplies the extra Refresh action. The three excluded host
parameters and reasons appear in the manifest. Planar checks use bounding targets for most parts.
The stock notched keys follow the original black-key precedence and use translated source shapes.
FX pin menu and value fields share an edge intentionally. Some popup rows are lifetime-specific
templates, and the catalogue shows representative design. Runtime bounds still require proof
against the device and preset lists.

The reused Rust check walks the live `Params::param_map()`, the arranged panel control list and
native geometry helpers. It validates identifiers, bindings, states, minimum target sizes and
upper control centres. The drawing-only assignment did not compile it. On the next native
assignment, use a separate cargo target dir on the chosen leased host. Run the failure probe
and the filled check against this commit before rendering a hero.

```bash
export CARGO_TARGET_DIR=/absolute/native-target
logs=/absolute/native-evidence
mkdir -p "$logs"
printf 'controls = []\n' > "$logs/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$logs/empty-controls.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture \
  > "$logs/source-empty.log" 2>&1 || status=$?
test "$status" -eq 101 && rg '450 missing' "$logs/source-empty.log"

CA72_3D_DUMP=1 CA72_3D_PACK="$PWD/design/pack" CA72_3D_MANIFEST="$PWD/design/controls.toml" \
  nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture \
  > "$logs/source-filled.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- design/pack \
  > "$logs/check-pack.log" 2>&1
nice cargo test --locked -j2 -p ca72-panel > "$logs/panel-tests.log" 2>&1
nice cargo clippy --locked -j2 -p ca72-panel -p ca72-plugin --all-targets -- -D warnings \
  > "$logs/clippy.log" 2>&1
```

After the native source tests and hero work, re-freeze evidence at the native review commit.
Include the native source logs, pack validation, all surface renders, the same-rig part proofs, the
default-size comparison and the scene export check in the new checksums. Then deliver the §12.6
brief to the orchestrator so they can start the independent concept critic. Full-build work waits
for the concept verdict.
