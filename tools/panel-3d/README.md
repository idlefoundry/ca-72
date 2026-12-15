# REALISTIC cabinet

The editor and the inspection example use the same Cycles actuator atlases and
lamp coordinates. The editor has separate plates under `assets/cycles3d/live`.
The upper plate leaves the adjustable silkscreen to the editor. The lower ones
leave out every moving part, so only the live controls and their current values
are drawn over them. Keep the unlit rail caps in place. The two rail widths
accommodate the standalone FX key and the longer plug-in preset window.

## Rebuild

Start at the repository root with Blender on the path and Pillow and NumPy
available to Python. Use a fresh output directory for each bake. The rig
selects a compatible Cycles device and reports the backend in the render log.

```sh
out=$(mktemp -d)
tools="$PWD/tools/panel-3d"
cargo run --release -p ca72-panel --example export_silkscreen -- "$out"
cargo run --release -p ca72-panel --example export_lower_3d -- "$out"

bake() {
    script="$1"
    shift
    blender -b --factory-startup --python-exit-code 1 \
        --python-expr "import sys; sys.path.insert(0, '$tools')" \
        --python "$tools/$script.py" -- --out "$out" "$@"
}
bake build_knobs
bake build_cabinet
bake build_switches
python3 "$tools/build_textures.py" --out "$out"
bake export_pack_4k --samples-face 128 --samples-sprite 48
python3 "$tools/calibrate_shadows.py" --raw "$out/vst-pack-raw" --dst "$out/pack"
python3 "$tools/export_live.py" --out "$out" --prepare
bake export_live --render
python3 "$tools/export_live.py" --out "$out" --pack
cargo run --release -p ca72-panel --example render_3d -- "$out/pack" "$out/inspection"
```

Review the calibrated face and atlases in `$out/pack` before replacing the
corresponding files in `crates/ca72-panel/assets/cycles3d`. Install `$out/live`
as its `live` subdirectory. Keep all other intermediates outside the repository.

The wheel sheets contain 49 positions each. The keyboard travel sheet has
alternating rows for adjacent naturals and a separate row for accidentals.
The rectangles in `travel.json` are local to one row, in ascending note order.

## Check the live assembly

The review test writes 3840-pixel editor frames for both rails. It uses the
test effects chain. The timing test automates two parameters while drawing at
1920 pixels and reports the warm CPU frame times for each view.

```sh
CA72_REVIEW="$out/review" cargo test --release -p ca72-plugin --lib realistic_review_frames -- --ignored
cargo test --release -p ca72-plugin --lib realistic_frame_times -- --ignored --nocapture
```
