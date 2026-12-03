# CA-72 Brass Orrery — Stage 2 Production Build

- **Branch:** `ui3d/ca-72/themed-brass-orrery-rework`
- **Stage 1 base commit:** `8be9c98d` (approved with finer satin brass paddles; unlocked for Stage 2)
- **Native resolution:** `3840 × 2480` (`scale_k = 1.6×` of `2400 × 1550` design space)
- **Render backend:** Blender 5.1.2 Cycles Metal GPU (`Apple M4 Pro`, AgX – Medium High Contrast, exposure `-0.22`), single centered 3-light studio rig shared identically across backdrop and all 16 sprite atlases

## Stage 1 Minor Cleanups Addressed

1. **`OSC 3 CONTROL` clearance:** Stacked into crisp two-line `OSC 3` / `CONTROL` caption centered cleanly above the switch (`x = 1194`, `y = 294 / 310`). Exact Blender glyph-box clearance to the nearest `OSC 3 FREQUENCY` scale dot is `20.83` design units (**`33.3 px` at 4K**) for `CONTROL` and `34.70` design units (**`55.5 px` at 4K**) for `OSC 3`, while remaining `> 47 px` inside the pierced brass chapter flange.
2. **Crisp small captions:** Raised selector range labels (`LO / 32′ / 16′ / 8′ / 4′ / 2′`) and wheel captions, and rendered the static 4K backdrop at 64 Cycles samples (`adaptive_threshold = 0.015`).
3. **Unmistakable paddle ON/OFF legibility:** Preserved the approved `8be9c98d` finer satin brass finish (`PADDLE`, `PADDLE_VERTICAL`, `PADDLE_EDGE`), fixed vertical rocker single-axis tilt, widened mechanical throw to reveal the recessed petrol velvet slot, parented all 5 grip flutes flush onto the tilted paddle face, and added a recessed warm ivory enamel witness bar on the raised ON shoulder (plus muted rose witness cue for PINK noise).

## Production Assets (`crates/ca72-panel/assets/orrery-3d/`)

- **1 native-4K static backdrop:** `face-3d.png` (`3840 × 2480`, **0 moving controls baked**, **0 lit lamps baked**, **0 dynamic display text baked**)
- **16 calibrated RGBA sprite atlases (`198` total frames, `border_max == 0` verified across every cell of every atlas):**
  - `knob_std.png` (`49` frames, `7×7`, `208×208`), `knob_freq.png` (`49` frames, `7×7`, `248×248`), `knob_cutoff.png` (`49` frames, `7×7`, `264×264`)
  - `selector.png` (`6` exact detent frames, `208×208`)
  - `rocker_horiz.png`, `rocker_wheels.png`, `rocker_power.png`, `rocker_osc3.png`, `rocker_noise.png` (`2` frames each)
  - `wheel.png` (`21` frames, `7×3`, `200×384`)
  - `badge.png` (`3` frames: `CA-72`, `turning`, `Model DEEZ`, `688×160`)
  - `slider_thumb.png` (`2` frames), `strip_button.png` (`4` frames with physical Z press travel), `strip_switch_poly.png` (`2` frames), `strip_switch_toggle.png` (`2` frames), `tooltip_plate.png` (`1` frame)
- **Single source of truth:** `manifest.json` covering all **64** canonical controls (`50` `Params::param_map()` IDs: `49` editor-mapped + `1` excluded `midi_bend_range`; `44` `CONTROLS` entries + `15` non-parameter placements; `0` missing, `0` duplicate, `0` unmapped) and all **36** clickable selector legend targets (`99` face footprints + `1` overlay).

## Single-Light Seam Audit

- **Max calibrated sprite border alpha:** `0` across all 16 atlases (`198` frames)
- **Astrolabe-to-sidecar seam delta luma:** `2.78` sRGB (`69.21` vs `71.99`, limit `<= 8.0`)
- **Sidecar top-to-bottom delta luma:** `8.79` sRGB (`73.85` vs `65.06`, limit `<= 12.0`)
- **Voice strip left-to-right delta luma:** `1.00` sRGB (`62.49` vs `61.49`, limit `<= 6.0`)
- **Apron left vs right edge symmetry:** `1.08` sRGB (`64.27` vs `65.35`)
- **Verdict:** **PASS**

## Verification Renders & §6 1:1 Crops (on `mac`)

Output directory: `/Users/idlewile/plugin-ui-renders/ca-72/brass-orrery/stage-2/`

- `backdrop-bare-4k.png` (`3840×2480`) — bare static backdrop, 0 moving controls baked
- `composite-default-4k.png` (`3840×2480`) — default operating patch through Rust `OrreryRenderer`
- `composite-alt-states-4k.png` (`3840×2480`) — Model DEEZ badge, POLY ON, 8-voice dropout warning, active sliders, pressed `+`, high overload, tooltip
- `crops/crop-01-osc3-clearance.png` — `OSC 3 CONTROL` vs `FREQUENCY` tick clearance & selector legends
- `crops/crop-02-knob-seams.png` — adjacent knobs seam & shadow check
- `crops/crop-03-filter-aperture-cutoff.png` — central Cutoff knob over smoked-blue optical glass & reticle
- `crops/crop-04-paddles-on-off.png` — horizontal, vertical power, and white/pink paddles OFF vs ON
- `crops/crop-05-knob-rotation-blend.png` — 5-stage Catmull-Rom mid-frame rotational blend (`t = 0.0 / 0.25 / 0.50 / 0.75 / 1.0`)
- `crops/crop-06-lamps-linear-light.png` — 4-stage linear-light `OVERLOAD` (`0% / 22% / 55% / 100%`) + `POWER` (`off / on`)
- `crops/crop-07-wheels-strip-badge.png` — badge (`CA-72` / `turning` / `Model DEEZ`), wheels, tooltip, and voice strip
- `crops/crop-08-seam-astrolabe-sidecar.png` — astrolabe ↔ sidecar ↔ voice strip single-light seam check

## Verification Commands

```sh
cargo clippy --locked -j4 -p ca72-plugin -p ca72-panel --all-targets -- -D warnings
cargo test --locked -j4 -p ca72-panel
cargo test --locked -j4 -p ca72-plugin --lib
python3 -m unittest -v design/orrery/test_stage2.py
```
