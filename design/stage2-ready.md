# Ligne Claire Explorer — Stage 2 (native 4K runtime pack)

The approved Stage 1 scene (`design/concept/hero.py`, round 4) is rendered on the RTX 4080 into
a runtime pack at `crates/ca72-panel/assets/ligne-claire/` for the generic `panel3d` compositor.
hero.py gains only a `--scene-only` exit and a per-control `fixture_parts` record; its models,
materials, studio softboxes, AgX look and exposure are unchanged.

## What is in the pack

- `face-3d.png`, 3840 × 1958: the bare upper face, header to resize grip.
  - No moving control is baked in.
  - The twelve lamp lenses render unlit.
  - The rail display glass renders empty.
  - The QUALITY well renders without its insert or state caption.
- 48 border-0 RGBA atlases (479 frames). Each is rendered in place through a window of the face's
  pixel grid, in the same studio light:
  - Knobs: 49 frames over −150°…+150°, in seven atlases (three knob models, each split by light
    zone: west, mixer, filter, east). The runtime rotates the frame below a value by the fractional
    step, so every Stage 1 pose is drawn at its exact angle.
  - 6- and 4-detent selectors at the Stage 1 detent angles.
  - Rockers and slide switches: 17 controls, off and on.
  - Buttons: 18 (5 key caps and 13 rail keys), released and pressed, with the Stage 1 6.2-unit travel.
  - Toggles: PRIORITY and QUALITY, 3 positions each.
  - PITCH and MOD wheels: 25 roll positions each, rebuilt by hero.py's own fixture builder.
- `manifest.json` (`ca72-3d-sprite-pack-v1`):
  - 68 controls, each with a calibrated `light_gain`.
  - 12 procedural lamps: POWER, OVERLOAD and VELOCITY 1–10.
  - `quality_opening` and `quality_opening_px_per_unit` for the stock animated QUALITY insert.
  - `use_quality_sprite`.
- `stage2-manifest.json` accounts for all 88 controls of the upper, wheels, rail and window
  surfaces of the live inventory (`design/controls.toml`):
  - 68 sprites
  - 12 lamps
  - 1 live display (the preset name, `strip::mpe::screen_overlay`)
  - 1 QUALITY opening
  - 6 static (nameplate, resize grip, four passive sockets)

  The standalone corner and the lower pages are outside the upper face.
- `seam-audit.json`: the composite (face + sprites at the Stage 1 poses) against the unified
  Cycles render of the same face.

## Audit (`seam-audit.json`)

| check | result |
| --- | --- |
| worst seam (mean \|Δ\| Rec.709 luma on the 3-px ring inside each cell) | 2.365 sRGB (limit 4.0), `osc3_timed`; 0 of 68 over |
| border alpha, every frame of every atlas | 0 |
| open face outside all cells, MAE | 0.115 sRGB |
| full frame, MAE | 0.755 sRGB |
| shadow halos, MAE | 2.85 sRGB |
| moving controls / lit lamps / display ink baked | 0 / 0 / 0 |
| unlit lamp dome peak luma | ≤ 78 (lit threshold 120) |
| bare face vs truth over each control body, minimum | 34.7 sRGB |

The audit composites knobs at their nearest frame. The body deltas therefore include up to half
a 6.25° step of pointer offset, which the runtime's rotation removes.

`truth.png` shows z-fighting where the audio-path rule crosses its coplanar node dots, at three
places on the filter and output plates. The bare face renders those dots solid, as Stage 1 does.

## Matte

Each frame was rendered with the scene and with the scene held out. Under the silhouette the
sprite is `P = I − (1 − A) B`, as in Pneumatic Works.

Outside the silhouette the sprite is pure darkening, `P = 0` and `A = 1 − s`. The shadow ratio
`s` is measured on open paper only: pixels at 80 % or more of the brightest face within 4 px.
Over face print, `s` is taken from the surrounding paper. This keeps a shared knob sprite from
carrying its representative's scale numerals onto another knob's face (`test_shadow_carries_no_face_print`).

## Runtime additions to `panel3d`

- The `wheel` kind: shows the nearest roll position and drags like a knob.
- `Manifest::quality_opening_px_per_unit`. The stock insert's 50-unit aperture fills the Stage 1
  shutter well (r × 0.86, 54 px), so its lamp bezel lands at the approved r × 0.78. At the face's
  own 2.56 px/unit, it would have covered the ULTRA/HI/LO legends and run onto the side cheek.
- From Pneumatic Works (`6ec08479`): live cable layers, `ControlSpec::light_gain`, the `meter`
  kind, `use_quality_sprite`, `studio_light_x` and the `button` kind.
- `render::put` saturates its over operator. A resampled stock picture can carry a channel one
  count above its alpha. Debug builds panicked on it; release builds wrapped it to a dark speck.

A knob drag redraws one 112 k-pixel cell in 2.64 ms on average (2.89 ms worst), including the
1480-px softbuffer blit. An idle frame does no work.

## Known differences from Stage 1

- The QUALITY state caption under the well (LO / HI / ULTRA) is not drawn. The toggle's own
  legends and the live insert show the state.
- The preset name uses the stock dot-matrix overlay (orange dots with dim unlit cells). Stage 1
  used peach dots. Glyph size, pitch and centring match.

## Reproduce

```sh
R=~/plugin-ui-renders/ca-72/ligne-claire/stage-2
~/.local/bin/blender -b --factory-startup --python-exit-code 1 -P design/stage2/export_stage2.py -- \
    --out $R/raw --samples 128 --sprite-samples 64
uv run --no-project --with numpy --with scipy --with pillow python design/stage2/build_pack.py \
    --raw $R/raw --pack crates/ca72-panel/assets/ligne-claire --out $R
cargo run --release -p ca72-panel --example render_ligne_claire_stage2
```

The export takes about 25 minutes on the RTX 4080.

## Checks

- Rust:
  - `cargo test -p ca72-panel --test ligne_claire_stage2`
  - `cargo test -p ca72-plugin --test panel_3d_ligne_claire_stage2`
  - `cargo test -p ca72-plugin --test panel_3d_inventory`
- Python, run as two invocations because both folders have a module named `layout`:
  - `uv run --no-project --with pytest --with numpy --with scipy --with pillow pytest design/stage2`
  - `uv run --no-project --with pytest --with pillow pytest design/concept`

## Evidence

Evidence is in `~/plugin-ui-renders/ca-72/ligne-claire/stage-2/`:

- `composite-4k-stage1-pose.png`, `composite-4k-alternate-state.png` and `backdrop-4k-bare.png`.
- `window-1480-softbuffer-blit.png`.
- `crops/`, all at 1:1:
  - knob seams, rotation blend at t = 0…1 and knob sweep
  - POWER and OVERLOAD at 0/22/55/100 %, and the velocity row at the same drives
  - both selectors in every detent
  - rockers off/on, the toggles in three states, the wheels at 0/50/100 % and buttons released/pressed
  - QUALITY LO/HI/ULTRA and the live display text
  - eight section crops, plus two in the alternate state
- `audit/seam-audit.json`, `audit/python-composite-stage1.png` and `audit/seam-diff-8x.png`.
- `cycles-export.log`.
