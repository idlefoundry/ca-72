# Subway Interlocking draft evidence and remaining checks

The source-and-drawing package is for the CA-72 preview. The design adapts the
original theme's routing graphic to this instrument's single ladder and
internal feedback. The cream main line reads **Oscillators → Mixer → Ladder
Filter → Loudness Amp → Main Output → Host Out**, with **Main Output →
standalone FX → Device Out** on the optional downstream branch. The mixer
also receives noise and preamplified external input. A separate ochre line
returns voice-amp audio to the input. The named lower pages and rail retain
their own roles.

## Evidence available now

- [Brief and three mood sources](brief.md). The exact source entry was compared
  with the local `themes-50.md` and the brief was committed first.
- [Surface inventory and detents](surfaces.md). The 24 manifest groups reflect
  the panel, rail, page, drawer, hit and draw sources. The fixed shapes and
  overlay samples are exposed at 1380 logical pixels in the [14-sheet flat
  proof](proof.html). Toggle the target outlines to inspect placement data.
- Run `python design/check_draft.py`. Expected result is 449 unique entries,
  155 parameter declarations mapped exactly once, 3 named exclusions and 310
  entries without parameter ownership. The source scan derives 102 direct IDs
  and 56 from nested LFO declarations. It checks bounds, probe placement,
  fixed rectangle overlap and manifest IDs and element-name uniqueness.
  This check reads the Rust declarations and snapshot-derived manifest. Its
  coverage ends at design geometry and declaration identity.
- Run `python design/proof.py` with Python 3.11+ and Pillow. It checks every
  generated SVG parses and measures printed legends using the bundled URW
  Gothic Demi at the native logical size. The compact view is 1380 × 462
  and expanded view is 1380 × 788. Sample glyph bounds at 1×: MACRO
  38.0 × 7.6 px in 38.7 × 25.9 px, 32′ 14.1 × 7.6 px in 15.0 × 11.4 px,
  CONTOUR AMT 85.9 × 9.1 px in 89.0 × 30.0 px. MACRO and range numbers have
  under 1 px horizontal slack, so use the untracked font as measured and
  recheck when compositing at fractional scale. The proof models functional
  limits and representative label lengths. It uses amber display sample
  text, and retains the native fonts as a build requirement.
- The 2D sheets were raster-checked headlessly at 1380 px. The draft uses
  rounded flat silhouettes and sample lit/pressed states. Materials,
  mechanical travel and native 4K centering are render-stage questions.

## §1 and §4 handoff

| Requirement | Status and next proof |
| --- | --- |
| Every control (§1.1, §4.1–4.3) | Declaration and static geometry checks above. The required Rust test still needs to walk `Ca72Params::param_map()`, `ca72_panel::controls::CONTROLS` (117), and editor dispatch targets, including dynamic rows, conditional cases, and aliases, against the theme pack. Reuse `a_layout_places_every_control_once_and_only_the_panels`, `every_control_operates_a_parameter` and `every_control_is_found_at_its_centre`. Run the new test with an empty mapping to demonstrate its failure, then with the theme mapping. |
| Surface/state coverage (§1.2) | Drawn slots and state inventory. Implement the pack/preview, exercise dispatch, and capture all surfaces and states, including LFO, ARP and FX and compact variants. |
| Scene/export and render-level checks (§4.3, §1.3) | Named element placeholders exist. Build/export a pack and cross-check scene and exported atlas IDs and frame counts, sample each control's rendered pixels versus its bare plate, hit-test centers in each visible state, and run click/drag/scroll/entry gestures. Render the concept material hero first. Native 4K pages and 1:1 crops follow the concept gate. |
| Visual checklist (§1.4) | Current evidence by item below. Do a full render review after pack export. |
| Build tests (§1.5) | Pending. Once the theme pack and test exist, run `cargo run -p ca72-panel --example check_pack -- <pack>`, `cargo test -p ca72-panel`, the plugin-side completeness test, and `cargo clippy -p ca72-panel -p ca72-plugin` on the scheduled host. Preview target uses `render_full_3d` as the composition entry point. |
| Version control (§1.6) | Brief commit `2fb46eb4bbaf1674c4c914fe1e3fd44cf98308f6`. This package is on the named theme branch. |
| Independent critique and final artifact report (§1.7–8) | Pending. The orchestrator owns the concept and full-build reviews and associated render delivery. |

## §6 evidence at draft stage

| Item | Evidence or pending verification |
| --- | --- |
| 1. Materials | Recipes specified. Compare enamel, phenolic and metal under the common rig in the material hero and crops. |
| 2. Reference comparison | Three linked primary references inform the palette, line weight and typography. Compare the hero visually in the concept review. |
| 3. Sprite borders | Pending export, four-border alpha and neighboring-sprite check. |
| 4. Shadows | Text checked on the flat proof. Check each legend after calibrated shadows. |
| 5. Shared light | Rig and grade specified. Measure seam luminance and inspect edges on the composed renders. |
| 6. Dynamic parts | Manifest assigns lamps, QUALITY, displays and assignments independently. Verify the bare exported plate and compositor. |
| 7. Knob motion | Ordered positions and legend targets specified. Verify rotational interpolation and click/scroll/small-drag behaviour. |
| 8. Lamps | Samples and color specified. Verify linear-light brightness and bezel preservation. |
| 9. State atlas | State model and example states drawn. Check real travel for pressed keys/caps and every switch and indicator frame. |
| 10. Text | Glyph-space width/height measured in the flat drawing. Test existing numeric and matrix fonts, real 4K pixel centering and default/compact visibility in the compositor. |
| 11. Proportion | Equal trims and rail fit shown. Check bezel, row height, compact grip and footprints after asset integration. |
| 12. Geometry | Flat proof uses the face and its fixtures. Inspect seated parts in the hero. |
| 13. Native 4K | Pending native render. Declared preview target is 3840 wide with height derived from pack proportions. |
| 14. Lower bay | Expanded drawing retains the 734-unit bay beneath the rail. Check all page/drawer renders and clipping at supported heights. |
| 15. Real Linux host | Editor-only requirement. This package targets preview. |
| 16. Performance | Pending preview profiling and compositor damage checks. |
| 17. Signal-flow trace | Labelled on the proof and checked against voice, engine and standalone FX source. Independent trace pending. |
| 18. Completeness | Draft scan results above. Live source test, scene/export, render and interaction checks pending. |
