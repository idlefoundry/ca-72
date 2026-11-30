# Memphis Terraces source and vector check

The CA-72 themed preview concept covers the full surface inventory at the stock 3,108-unit width and drawing height. The upper audio line rises across OSCILLATORS → MIXER → FILTER → AMPLIFIER → OUTPUT. The noise and external strips feed the mixer. OSC 3 and noise also feed MOD MIX and the wheel, which drive modulation destinations. The two contours control cutoff and loudness. A‑440 enters at the VCA. FEEDBACK returns to the external preamp and mixer. The standalone may process the synth output through FX after the synth's meters. [Signal study](proofs/routing.svg)

## Proofs and checks

- [Default](proofs/default.svg), [compact](proofs/compact.svg), [4K-width vector](proofs/layout-3840.svg), [collapsed](proofs/collapsed.svg), [rail](proofs/rail.svg), [standalone](proofs/standalone.svg), [parts and key travel](proofs/parts.svg), and [surface index](surfaces.md).
- Confirmed the canonical theme and input inventory SHA-256 values against the overnight checksums. The exact theme entry and four researched references drove the stepped pastel fields, terrazzo and material intentions. [Brief](brief.md) · [References](references.md)
- Replayed all 449 entries against the supplied snapshot, including 155 distinct host parameter IDs and 310 non-parameter entries. Zero missing, duplicate, extra or unmapped entries against that snapshot. Preserved source control sizes and switch orientations in the pack layout. The 53 upper placement boxes are contained and pairwise clear, including the larger QUALITY click rectangle. [Comparison SVG](proofs/source-comparison.svg) · [Comparison TSV](placement-comparison.tsv) · [Replay log](evidence/source-vector-replay.txt)
- Confirmed identical geometry in the 860 px, 1,380 px and 3,840 px vector files. Rasterized all 28 proof sheets with librsvg. Visually inspected the 3,840 px oscillator crop against the 1,380 px and 860 px layouts, including the lower panels and rail. The tightest measured ordinary caption gap was 0.50 cap heights, from the bundled Demi font's bounds. The checks covered vector legends and button captions. Live menus and compositor values need their own pixel audit. [Caption log](evidence/captions.txt) · [Raster log](evidence/raster-proof-check.txt)
- The preset, tempo, macro and range illustrations sample the pinned plugin-kit 5-column matrix and CA-72 segment tables. The preview uses representative numbers, unrolled overlay specimens and a blank QUALITY aperture. The final runtime needs the native widget behavior, full string and glyph coverage, actual fixture artwork and exact per-state rendering. PHONES appears as its own dormant study.
- The reuse of Flight Director '65's live inventory test provides a Rust entry point for the next gate. It was syntax- and format-checked with rustfmt. The empty-manifest failure, live replay, pack load, scene export, hit-test replay, Clippy and all native renders are pending under the CPU-light scope.

## §1 readiness

| Item | State |
| --- | --- |
| 1. Completeness | Snapshot passes. Live source, compositor, scene and interaction gates pending. |
| 2. Surfaces and states | All inventoried surfaces have a vector treatment. The overlay sheets are representative specimens. Its runtime state and dynamic behavior remain pending. |
| 3. Renders | Default, compact and 4K-width SVGs checked. Native 4K and rendered detail crops pending. |
| 4. Visual checklist | Vector checks below. Native checklist pending. |
| 5. Tests | Python replay and Rust formatting check passed. Live panel suites and Clippy pending. |
| 6. Branch | Theme source and vectors committed on the assigned branch. |
| 7. Critic | Concept and full-build independent PASS gates pending. |
| 8. Report | This report accompanies the vector proofs. Native captures and critic reports follow the relevant gates. |

## §6 visual checklist

| # | Vector result and native gate |
| --- | --- |
| 1 | Material and finish specified. Physical appearance pending Cycles. |
| 2 | Same-scale placement SVG generated. Part-by-part native material comparison pending. |
| 3 | Sprite edge alpha and shadow falloff pending atlas export. |
| 4 | Clear vector captions checked. Silkscreen under cast shadows pending. |
| 5 | Shared rig specified. Seam luma, grade and frame measurements pending. |
| 6 | Static upper contains empty apertures and stationary print. Live glyphs and sample states appear over proof artwork. Dormant PHONES has a separate proof. |
| 7 | Knob rotations and actual selector detents, drag and scroll pending interaction replay. |
| 8 | Lamp and bezel drawn as vector specimens. Multi-brightness and linear-light verification pending. |
| 9 | Released and depressed key profiles are drawn with hinge travel. Native presses, lamps, detents and transitions pending. |
| 10 | Caption bounds audited with stock URW Gothic. Stock bitmap and segmented glyph tables drive the illustrative screens. Verify visual centring within 1 px in native renders. |
| 11 | Equal outer rails, stock hit sizes and slim control caps checked in the vector layout. Native proportions pending. |
| 12 | The molding plan seats parts directly on the laminate fields. Scene inspection pending. |
| 13 | 3,840 px vector raster inspected. Native Cycles pixel density pending. |
| 14 | Lower layout reviewed at the default and narrow sizes. Native lower page capture pending. |
| 15 | Host load gate is outside the preview target. |
| 16 | Dirty-rect performance pending native integration. |
| 17 | The five-stage audio trace is legible and monotone in x. Feedback, noise and Osc 3 modulation, contours, A‑440 and FX are documented in the routing study. |
| 18 | Snapshot geometry and inventory pass. Live §4 checks pending. |

## Reproduction

Run from this branch with CPython 3.11+, Pillow, and the plugin-kit materials source pinned in `crates/ca72-panel/Cargo.toml`.

```bash
python -B design/draw.py /path/to/inventories/ca-72.toml /path/to/plugin-kit-materials/src/lib.rs
python -B design/check_vectors.py /path/to/inventories/ca-72.toml
rsvg-convert design/proofs/default.svg -o /path/to/review/default.png
rsvg-convert design/proofs/layout-3840.svg -o /path/to/review/layout-3840.png
```

For the later fleet-approved source gate, use a dedicated target directory. First check that the empty control manifest produces the expected missing IDs. Run the populated manifest and the scene/layout gate at the same exact commit as the review files.

```bash
cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo run --locked -j2 -p ca72-panel --example check_pack -- design/pack
```
