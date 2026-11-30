# Draft evidence and verification

This is the CPU-light drawing assignment for the themed CA-72 preview. The branch starts at `a561a27e135c699823a4360534b3fca5af26348a`. The design brief was committed before the drawings. The exact draft commit and the source replay logs are identified in the external handoff receipt under `~/plugin-ui-themes/evidence/ca-72/sculpted-biodesign-colani/<commit>/`.

## Placement drawings

- [Full at 1380](proofs/full-default.svg), [compact at 1380](proofs/compact.svg), [compact at 860](proofs/compact-minimum.svg) and [upper at 3840 vector pixels](proofs/upper-placement-3840.svg). The drawings use the stock 3108-unit width. Full height is 1775 units (788 px at 1380), and compact is 1041 (462 px at 1380). The 3840 vector drawing projects the same 925-unit upper face to 1143 px. Final native raster framing follows the preview exporter.
- [Hit-guide overlay](proofs/upper-hit-overlay.svg) and [upper placements](proofs/upper-placements.tsv). An overlay makes the conservative rectangle bounds explicit. The 53 snapshot upper roles include the dormant PHONES, shown separately. The 52 remaining rectangles fit the proposed upper frame with zero pairwise overlaps. This is a geometry check of the proposal. It covers rectangular stock centre bounds and switch caps before applying source selector-legend hits. A 124-unit knob target is 55.1 px at 1380 and 34.3 px at 860.
- [Standalone rail and lower bay](proofs/lower-rail.svg), [all surface links and remaining states](surfaces.md), and [physical parts and key travel](proofs/parts-travel.svg). The keyboard retains its 26 natural keys, 18 sharps, aligned fronts and notch clearance.
- The [preset drawer](proofs/preset-drawer.svg), [save edit](proofs/preset-save.svg), [MIDI mappings](proofs/midi-list.svg), [FX browser](proofs/fx-browser.svg), [control menu](proofs/control-menu.svg), [live cable](proofs/modulation-overlay.svg), [compact settings](proofs/compact-settings.svg), [compact release notes](proofs/release-notes.svg) and [Audio & MIDI](proofs/audio-midi.svg) are drawn over the theme frame at their intended placements. The marks and strings are illustrative. [GLOBAL readout](proofs/readout-overlay.svg), [KEYS range](proofs/keys-range-overlay.svg) and [standalone corner](proofs/standalone-top.svg) samples are confined to overlay layers.

## Reproduce the draft checks

From the CA-72 checkout root, using the synchronized inventory and the checked-out `plugin-kit` dependency at `91faf69ae98045b9c1d3b4846c7831262353be98`:

```sh
(cd ~ && shasum -a 256 -c plugin-ui-themes/inputs/overnight-checksums.sha256)
uv run --no-project --with fonttools==4.69.1 python design/draw-proof.py
git diff --exit-code -- design/proofs
git diff --check
```

The generator reads the upstream layout TOML, reuses stock upper dimensions where the source gives them directly, measures upper fixed letters from the source glyph outlines, and reads the original printable ASCII dot masks and segment maps. The tightest measured upper fixed glyph gap is 0.57 cap heights. Lower caption fitting, selector legends and actually rasterized contrast still need review. The commit replay also compares the upper group geometry in the 3840, default and compact SVGs and parses each SVG as XML. The bundle's `SHA256SUMS` includes the whole `design/` tree and the replay and package logs.

## §1 status

| Requirement | Current evidence |
| --- | --- |
| 1. All controls present | Pending. The planning snapshot has 449 unique IDs on 25 groups. Counts for a live `Params::param_map()` comparison, manifest and scene remain open. |
| 2. All surfaces and states | Pending. The [surface inventory](surfaces.md) records source paths, placement studies and outstanding states. |
| 3. Native 4K and crops | Pending. The vectors share placement. Native raster images, a default-size visual comparison and actual part crops are required before a concept freeze. |
| 4. Visual checklist | Draft evidence below. Actual rendered review is pending. |
| 5. Tests and Clippy | Pending. CPU-light scripts checked the draft geometry. Cargo and rendering are outside this pass. |
| 6. Committed and pushed | See the exact commit and branch in the external receipt, verified against `refs/heads/ui3d/ca-72/themed-sculpted-biodesign-colani` on origin. |
| 7. Critic PASS at both stages | Pending. The orchestrator owns critic dispatch once there is complete concept evidence. |
| 8. Final report and attached proofs | This report covers the drawing assignment. The final build report needs native images, live check outputs and both critic verdicts. |

## §4 live check to implement before concept review

1. Walk the plug-in's `Params::param_map()`, compare with `ca72_panel::controls::CONTROLS` and add input/drawn non-params from the editor and the surface paths above. Check conditional and repeated targets by active surface. The snapshot suggests bypass, compatibility `filter_mode` and lock exclusions. Verify each against current editor routes before freezing it. Keep the visible FILTER MODE selector distinct from the legacy parameter.
2. Extend the existing layout exact-once and centre-hit tests to the theme manifest for missing, extra, duplicate and unmapped roles. Structure dynamic/repeated targets and state lists in the manifest. Prove the failure on an empty manifest before filling it. Reuse the preview's existing runtime names, state and hit adapters.
3. Feed those same IDs and states into the Blender scene/export acceptance check. At native scale, test within-face bounds, per-surface hit priority and rendered-vs-bare centre pixels. Black keys and overlay z-order must follow source precedence.
4. Operate each live control in the preview, including repeat actions and discrete horizontal/vertical small drags, click and scroll. Collect observed parameter/non-parameter counts and output for the orchestrator. The flat vector generator is independent of those checks.

## §6 status

| # | Check | Draft result |
| --- | --- | --- |
| 1 | Material finish | Recipe specified. Same-rig roughness and highlight crops pending. |
| 2 | Reference comparison | Five primary references compared to the design in [source comparison](references.md). Same-scale visual render comparisons pending. |
| 3 | Atlas edge alpha | Pending sprite export and border measurement. |
| 4 | Shadows and print | Pending native shadow and text crops. |
| 5 | Lighting, seams and grade | Shared rig recipe specified. Seam luma and grade comparisons pending. |
| 6 | Static plate | Upper moulded plate group contains the shell, bowls, channel and fixed legends. Example display values, rings and cables live in separate overlay drawings. Verify the export layers after rendering. |
| 7 | Rotation and detents | Pending reuse and interaction replay. |
| 8 | Linear-light lamps | Pending bezel and drive strip. |
| 9 | Every state | Flat travel study shows the intention for both key classes. Hinged 3D travel and every other state pending. |
| 10 | Text and display glyphs | Upper fixed glyph spacing measured. Dot and segment data verified from pinned source. Native 1 px centring and lower/overlay contrast pending. |
| 11 | Proportions | Equal lower side returns and stock rail/window dimensions drawn. Final bezel width and stock hit proof pending. |
| 12 | Stray geometry | No secondary raised control platform called for in the draft. Scene inspection pending. |
| 13 | Native 4K | Pending. The 3840 drawing is an SVG placement proof. |
| 14 | Lower panel capacity | Retains source lower-page depth with surface proofs. Final active/cropped states pending. |
| 15 | Linux host integration | Editor-only criterion is N/A for this preview target. Preview-window runtime proof remains pending. |
| 16 | Idle/drag cost | Pending dirty-region and 4K interaction measurements. |
| 17 | Signal flow | Three oscillator wells join the NOISE and EXT INPUT legs at the MIXER collector, pass through FILTER then LOUDNESS, and leave at OUTPUT. Standalone FX is downstream. An independent trace remains pending. |
| 18 | Completeness | Pending live checks in §4. |

Assumptions for the drawing pass are a stock-size rectangular preview with an asymmetric moulding inside it, one geometry shared across default and minimum widths, and a lower bay at source depth. The supplied lease is shared with other drafts. No heavy build, GUI, render or critic dispatch formed part of this assignment. Nolan does not need to decide a design issue to close this pass. The orchestrator can assign native concept work using the drawings and receipt.
