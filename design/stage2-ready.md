# Pneumatic Works — Stage 2 (native 4K runtime pack)

The approved Stage 1 scene (`design/hero.py`, unchanged) is rendered on the RTX 4080 into a
runtime pack at `crates/ca72-panel/assets/pneumatic-works/` for the generic `panel3d` compositor.

## What is in the pack

- `face-3d.png`, 3840 × 1340: the bare face. No moving control, no lit lamp, no display text
  and no cable is baked in. The pilot jewel renders unlit, the display glasses render empty, the
  QUALITY well renders without its insert, and the cloth modulation leads are removed.
- 34 border-0 RGBA atlases (373 frames), each rendered in place through a window of the face's
  pixel grid in the same studio light:
  - knobs, 49 frames over −132°…+132°, in four light zones (west, mixer, filter, east) because
    the key light hangs left of centre
  - the large FREQUENCY knob, 49 frames
  - 6- and 4-detent selectors at the Stage 1 detent angles
  - QUALITY LO/HI/ULTRA
  - 7 rocker models (off/on)
  - 18 buttons (released/pressed)
  - the OVERLOAD meter, 65 needle frames
- `modulation-leads.png`: the cloth modulation leads as a live cable layer (`manifest.cables`).
  The runtime draws it over the face and under the controls.
- `manifest.json` (`ca72-3d-sprite-pack-v1`):
  - 66 controls, each with a calibrated `light_gain` for a shared sprite placed away from the
    control it was rendered at
  - the POWER pilot as a procedural lamp
  - `quality_opening` for the stock animated QUALITY insert
  - `use_quality_sprite`
- `stage2-manifest.json` accounts for all 73 main-face controls of the live inventory:
  - 66 sprites
  - 2 live displays (`strip::mpe::screen_overlay`)
  - 1 lamp
  - 1 QUALITY opening
  - 3 static (nameplate, phones, resize grip)
- `seam-audit.json`: composite (face + leads + sprites at the Stage 1 poses) against the unified
  Cycles render.

## Audit (`seam-audit.json`)

| check | result |
| --- | --- |
| worst seam (mean \|Δ\| on the 3-px ring inside each cell) | 2.59 sRGB (limit 4.0), `osc3_shape_mod` |
| border alpha, every frame of every atlas | 0 |
| open face outside all cells, MAE | 0.095 sRGB |
| full frame, MAE | 0.94 sRGB |
| shadow halos, MAE | 1.80 sRGB |
| moving controls / cables / display ink baked | 0 / 0 / 0 |

## Runtime additions to `panel3d`

- `cables`: live layers drawn after each dirty-rect restore.
- `ControlSpec::light_gain`.
- The `meter` kind: shown, never hit-tested.
- Ported from Marble Run: `use_quality_sprite`, `studio_light_x`, and the `button` kind.

A knob drag redraws one 57 k-pixel cell in 1.9 ms on average (3.3 ms worst), including the
1480-px softbuffer blit. An idle frame does no work.

## Reproduce

```sh
export PNEUMATIC_TITLE_FONT=~/.local/share/fonts/dejavu/DejaVuSerif.ttf   # if DejaVu is not system-wide
R=~/plugin-ui-renders/ca-72/pneumatic-works/stage-2
python3 design/artwork.py > $R/source/display-spec.tsv
cargo run -p ca72-panel --example pneumatic_reference -- $R/source - $R/source/display-spec.tsv
blender -b --factory-startup -P design/stage2/export_stage2.py -- --out $R/raw --assets $R/source --samples 128
uv run --no-project --with numpy --with scipy --with pillow python design/stage2/build_pack.py \
    --raw $R/raw --pack crates/ca72-panel/assets/pneumatic-works --out $R
cargo run --release -p ca72-panel --example render_pneumatic_stage2
```

## Checks

- Rust: `cargo test -p ca72-panel --test pneumatic_works_stage2`.
- Plug-in: `cargo test -p ca72-plugin --test panel_3d_pneumatic_works_stage2`.
- Python: `uv run --no-project --with pytest --with numpy --with scipy --with pillow pytest design/stage2`.

## Evidence

Evidence is in `~/plugin-ui-renders/ca-72/pneumatic-works/stage-2/`:

- `composite-4k-stage1-pose.png`, `composite-4k-alternate-state.png` and `backdrop-4k-bare.png`
- `window-1480-softbuffer-blit.png`
- `crops/` (all at 1:1): knob seams, rotation blend at t = 0…1, knob sweep, pilot at
  0/22/55/100 %, both selectors in every detent, rockers off/on, buttons released/pressed,
  QUALITY LO/HI/ULTRA, the meter sweep, live display text, and four section crops
- `audit/seam-diff-8x.png`
