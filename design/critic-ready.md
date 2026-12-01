# Pneumatic Works · Stage 1 · Round 2

- Branch `ui3d/ca-72/themed-pneumatic-works-rework`
- Concept commit `52704d63c747eb5e4c1c02af34c91a27cc2cf229`
- Source authority `github/main` at `bd7f5ad8082c73f67ca5702effa574dd42316102`
- Original design brief committed before modeling at `9f58b1c`

The old mirror and GitHub main have unrelated histories. The work-branch merge at `762a0ba0` preserves the published branch's history and takes its editor, DSP and panel source from GitHub main. The later preset-name event fix was merged into the work branch at `0c183477`. It adds no control identifiers or surface placements.

## Review files

- [Brief](brief.md), [surface census and image index](surfaces.md), [control manifest](controls.toml), [layout spec](spec.json), and [outlined flat proof](layout-proof.svg)
- `/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/round-2/` contains `hero.png`, `hero-angled.png`, `quality.png`, the separate surface plates, and the packed `pneumatic-works.blend`.
- `completeness.txt` records the source check. `cycles.log` records the centre-ray and named-object checks. `layout-geometry.txt` records the layout bounds and separation check. `hero-final.log` records the final lever, GLOBAL and LFO render pass.

The two main views are 3840 × 1512. The lower bays and overlay templates have separate Cycles concept views. The CA-72 panel library suite passed with 129 tests and 9 ignored. The representative settings and browser entries show how the different row types occupy the theme. The primary hero uses the standalone rail variant to show its FX key and tempo corner.

## Completeness and reproduction

**117 panel controls, 458 placements, 155 mapped parameters, 319 non-parameter controls, 3 exclusions, 0 missing, 0 duplicate, 0 extra, 0 unmapped.** Multiple host parameters can share one physical control, such as discrete waveform and continuous shape.

```sh
cargo test -j 4 -p ca72-plugin --test panel_3d_inventory -- --nocapture
python3 design/check_layout.py
out="$HOME/plugin-ui-renders/ca-72/pneumatic-works/concept/round-2"
mkdir -p "$out"
python3 design/proof.py "$out/layout-source.svg"
cargo run -j 4 -p ca72-panel --example pneumatic_reference -- "$out" "$out/layout-source.svg"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  --python design/hero.py -- --out "$out" --samples 24 --pages --wait-for-gpu
```

The source check walks `Params::param_map()`, the source's `CONTROLS` arrangement and the editor's non-parameter hit targets. The proof verifies the concept positions, including selector legends and the source keyboard's notched profiles. The scene check resolves the representative control centres against modeled objects on each board.

## Audio and modulation

The upper bolted pipe reads Sources → Mixer → Filter → VCA → Main Out. All five mixer rows join the riser. The external input's manometer reads overload. A-440 enters at the VCA. The brass return taps voice output before main gain and leads back to External Input. Cloth runs from fixed sockets beside Mod Mix to OSC MOD and FILTER MOD and from the envelope banks to fixed CV fittings at their respective filter and VCA collars. The audio return lifts over the cloth crossing.

## Changes from round 1

| Defect | Change |
| --- | --- |
| D-01 | Updated to current GitHub source, rebuilt the inventory and added the missing editor and standalone concept plates. |
| D-02 | Added visible casting pores, variable roughness, recess shading and wear around handled spindles. Three of the critic's bare 30 × 30 px patches now measure about 2.9–3.2 luma standard deviation, up from 1.3–1.4. |
| D-03 | Cut the resize grooves into the iron inside the frame. |
| D-04 | Centred the rail controls in the available band and used measured glyph centres. GLOBAL has its own full bay. |
| D-05 | Separated Mod Mix and its scale from the Glide and Tune legends. |
| D-06 | Re-routed the cloth onto fixed sources and destinations, including actual filter and VCA collar fittings. |
| D-07 | Removed the floating MODULATION caption. |
| D-08 | Moved the stage plaques away from the raised pipe. |
| D-09 | Outlined the current editor's stock URW Gothic in the proof. The editor switched from Adventor after the stale base. The scope and rail preserve the native display glyph styles. |
| D-10 | Added the worn ivory service-tag tooltip to the overlay plate. |
| D-11 | Broad warm fill balances the lower left and keeps the panel in the same grade. |
| D-12 | Steeper blackened levers have explicit I/O witnesses. All five mixer switches have pipe branches. |

Stage 1 stops here for independent review.
