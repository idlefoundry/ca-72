# Marble Run concept replay

The concept combines a checked CA-72 skin layout, editorial proofs for the alternate surfaces,
and a flat orthographic Cycles render. The two Cycles hero sizes use independent renders with
the same camera and lighting. The display samples come from the CA-72 dot-matrix and segmented
renderers. LO, HI and ULTRA reuse the source QUALITY artwork. PHONES is inert in the source and is drawn in place. The output marble is a permanent decorative endpoint with no input or
metering role.

The concept reuses the live inventory, panel art exporter and proof scripts from
`9c5200df53606abe7362cff8b5bc7da7789a8e6f` and the layout metrics from
`453ae31bb3d041067db32d693ffd1234cfc3677a`. The initial annotated draft is
`b6ef14527410b390f0adcb1da30c1420f309212c`. The draft's performance column, three curved
branches, single mixer junction and end cup carry through to the checked layout. The lower
geometry and editor-width basis come from the existing panel and editor.

## Commands

From a clean checkout of the frozen commit, reserve a compatible fleet slot and use a local
output directory separate from the builder's. Set `out` to that directory. Python 3.11+,
Fontconfig and librsvg are needed for the flat proofs. The raster audit also needs Pillow 12.2 or later. Blender 5.1.2 provided Metal Cycles on
the Mac. The batch wrapper handles Mac power, cutoff and the shared Cycles lock.

```sh
mkdir -p "$out"
export CARGO_TARGET_DIR="$out/target"
printf 'controls = []\n' > "$out/empty-controls.toml"
negative_rc=0
CA72_3D_MANIFEST="$out/empty-controls.toml" \
  nice -n 10 cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture \
  > "$out/completeness-empty.log" 2>&1 || negative_rc=$?
test "$negative_rc" -eq 101 && rg '449 missing' "$out/completeness-empty.log"

CA72_3D_PACK="$PWD/design/pack" CA72_3D_DUMP=1 \
  nice -n 10 cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture \
  > "$out/live-inventory.log" 2>&1
nice -n 10 cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture \
  > "$out/completeness-filled.log" 2>&1
nice -n 10 cargo run --locked -j2 -p ca72-panel --example check_pack -- \
  design/pack --metrics --scale 0.444015444015444 > "$out/check-pack.log" 2>&1
nice -n 10 cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- \
  "$out/source-layout" > "$out/source-layout.log" 2>&1
nice -n 10 cargo run --locked -j2 -p ca72-panel --example export_concept_art -- \
  "$out/native-art" > "$out/native-art.log" 2>&1
python3 -B design/concept/draw.py "$out" > "$out/flat-proof.log" 2>&1
python3 "$HOME/plugin-ui-themes/shared/render_batch.py" --eta 8 -- \
  /Applications/Blender.app/Contents/MacOS/Blender -b -t 4 --python-exit-code 1 \
  --python design/concept/hero.py -- "$out" --samples 28 > "$out/cycles.log" 2>&1
python3 -B design/concept/audit.py "$out" | tee "$out/render-audit.log"
```

See [the round-three changes](changes-round-3.md) and [the previous round](changes-round-2.md). Review `cycles-hero.png`, `default-hero.png`, `console-profile.png`, the `crop-*.png` and
`study-*.png` files, and `static-plate.png`. Lower pages and overlays have full-size
`layout-*.png` and `default/layout-*.png` proofs. See the
[surface evidence map](../surfaces.md#concept-evidence) for file names.

The inventory covers 449 placements. 139 controls carry 155 distinct exposed host
parameters. The other 310 placements are non-parameter controls. The three documented host
parameter exclusions are in [controls.toml](../controls.toml). The positive replay expects
zero missing, duplicate, extra or unmapped. The concept does not yet supply atlas or
interactive preview evidence. The independent concept gate precedes either of those.
