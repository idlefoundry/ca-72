# CA-72 Field Green Shortwave drawing handoff

This is the themed preview concept, drawn on the isolated `ui3d/ca-72/themed-field-green-shortwave` branch from `a561a27e135c699823a4360534b3fca5af26348a`. The brief was committed first as `6a274ed0b974e3812d655c993d4a791081c65c55`. The render handoff uses the commit named in `source-commit.log`, with evidence indexed by that exact SHA on the lab share.

Read the [brief](brief.md), [surface audit](surfaces.md), [references](references.md) and [native part recipes](parts.md). The plate has a single olive enamel substrate with painted screening lines, phenolic rotary shapes and a fine ripstop surround. The live examples show the assignment cable and lit displays; the bare plate contains engraving and no loaded state. PHONES has separate dormant evidence because the source intentionally draws a dimmed jack with no parameter or action.

## Reading the signal path

Oscillators 1–3 run into their corresponding mixer level and ON lanes. Noise and external input join the same mixer. The bus feeds the filter and then the loudness VCA. Filter contour and loudness contour belong to their respective stages. A-440 sits in the VCA stage. The synth’s main output gain and gate precede the host output or, in standalone with an FX chain, the four FX slots and audio device. The feedback return branches from the voice output before the main volume and returns to the external input. The dashed modulation stencil shows the internal OSC 3 and noise mix through the mod wheel and the oscillator and filter modulation switches. Separate LIVE EXAMPLE drawings show assignable modulation from the native LFO jacks; macros and velocity have their own source points. Relevant source is `crates/ca72/src/voice.rs` around `Voice::tick_with`, `loops` and `ControlPart::tick`, `crates/ca72-plugin/src/engine.rs` at `output_gain`, and `crates/ca72-plugin/src/lib.rs` at `fx.process_modulated`.

## Exact replay

On a host with the verified overnight inputs, Cairo bindings for Python, Liberation Sans, librsvg and ImageMagick, verify the mounted destination and run from the theme worktree:

```bash
out=/mnt/lab/artifacts/ca-72/field-green-shortwave/review-$(git rev-parse HEAD)
bash design/replay.sh "$out"
(cd "$out" && sha256sum -c SHA256SUMS)
```

For a repeat, provide a fresh destination. The replay can take the checksummed `plugin-kit-materials.rs` as its second argument for an offline run. For another drawing round, the optional third argument accepts an earlier checksum-verified review directory and reuses only PNGs whose entire SVG input is byte-identical. The raw file, exact component hashes, generated control manifest, source declaration audit, overlay drawings and all SVG and PNG proofs are in the checksum list. Full elevations use 3108 × 1970 drawing units, collapsed elevations 3108 × 1170. Output widths are 3840, 1380 and 860 for SVG. PNG proofs use 3840 and 1380. The drawing replay compares placement and paths at both widths, audits caption ink extents and non-overlap, and records the image dimensions. The report includes same-coordinate crops for the selector panel and lower performance bay.

## §1 and §4

| Requirement | Drawing evidence and open native gate |
|---|---|
| All controls and completeness | Source replay reports 158 declared parameter IDs, 155 mapped, three deliberate omissions with explanations, and all 117 panel table entries accounted for. The fixed snapshot plus source-derived Refresh gives 450 placements, 139 owning one or more parameter IDs, 311 non-parameter placements. Zero unmatched declaration IDs and zero duplicate ownership. The generator verifies size and non-overlap on interactive drawing variants, round-trips the keyboard bounds against source and validates Refresh against source draw, click and Enter. The live `Params::param_map()`, full source hit-test census, official `Arrangement` pack validation, scene/atlas export and rendered centre/interaction checks remain pending. |
| Every surface and state | Surface audit enumerates all families and their host or standalone context. The representative overlay drawings preserve actions and structure. Stateful, repeated context rows and exact options require live replay. Numeric values, status, routing, POWER, quality, selections and all detents still need native state captures. |
| 4K and crops | Native-resolution **drawing** PNGs rasterize the SVG at 3840 width directly. Cycles native 4K, 1:1 state crops and postprocessing verification are pending. |
| Visual checklist | Drawing outcomes and native gates are listed below. |
| Tests | The Python source reconciliation and geometry validation ran on Legion. Cargo checks, the required Rust completeness test and clippy are pending under the drawing-only assignment. Real editor host builds are outside the preview target. |
| Git evidence | Design brief first, then drawing and replay commit on the theme branch. The exact next-stage input is the pushed SHA and its replay folder. |
| Independent verdicts | Pending. The orchestrator owns the native concept assignment and fresh critic launch. Full build is gated by the concept verdict. |
| Standalone report and media | This file, the coverage table, part design and full checksum bundle are the drawing-stage handoff. Final native captures and independent reports are pending. |

## §6

| # | Drawing verdict |
|---|---|
| 1 | Phenolic, painted metal, nylon and glass have separate recipes and drawing cues. Physical material response pending. |
| 2 | Primary object and period source references checked against the material direction. Same-scale native part comparisons pending. |
| 3 | Sprite borders and shadow calibration pending atlas export. |
| 4 | Drawing lettering clears neighboring ink by at least half a cap height on the interactive views. Native shadow legibility pending. |
| 5 | A single global drawing gradient spans compartments. Native seam luma, exposure and edge calibration pending. |
| 6 | Bare plate proof contains engraved paths and no live readout, cable, selection, lamp drive or QUALITY animation. Native export/compositor separation pending. |
| 7 | Selector stop order and source oscillator and filter pictograms appear in the drawing. Drag, scroll and runtime interpolation pending. |
| 8 | Separate lens brightness illustrations show a preserved dark bezel. Linear-light lens rendering pending. |
| 9 | Two drawn key types and a pushbutton have distinct released and depressed forms. Every native state and travel validation pending. |
| 10 | Source dot and seven-segment structures used in dedicated examples. Vector cap boxes are centred and audited in the main views. Dynamic glyph centring within one native 4K pixel and all contextual text remain pending. |
| 11 | Symmetric padded shoulders, flush bezels and distinct control shapes in default and collapsed proofs. Runtime scale and native proportions pending. |
| 12 | Screening is painted on one panel. Drawings include only the intended seats, shell and source fixtures. Scene inspection pending. |
| 13 | 3840-wide PNGs rasterized directly from the vector paths; compare with 1380-wide proofs. Native 4K render pending. |
| 14 | Expanded lower panel has 800 units beneath the collapsed height, enough for the source key bed and performance controls. Native review pending. |
| 15 | N/A for real-host editor integration in preview target. Dedicated native preview still required. |
| 16 | Idle and 4K drag profiling pending the compositor. |
| 17 | Drawing route from sources to mixer, filter, loudness VCA, main output and optional standalone FX is traceable from the captions and arrows. |
| 18 | Drawing-level source census and geometry checks pass. The runtime, Rust, scene and interaction gates are open. |

Use Omarchy for the native concept batch if fleet capacity permits. Verify one shared rig and compare actual pixel crops against the drawing, then submit the frozen native evidence to the independent critic.
