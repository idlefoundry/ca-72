# CA-72 Pneumatic Works full preview

Pneumatic Works is a themed preview of CA-72 on `ui3d/ca-72/themed-pneumatic-works`.
The artifact folder's `full-commit.txt` identifies this freeze. The standalone preview opens
the same editor and input dispatch used by CA-72. The window is captured at native
3840 × 2193 and stock 1380 × 788. Each of the 25 inventoried surfaces has a source-rendered
plate at both widths. The scene and pack contain 99 named physical atlases and 419 rendered
poses. The independent full-build verdict is pending.

Start with `window/3840-keys.png` and `window/1380-keys.png`. The press sequence and page
artifacts are in `replay/3840` and `replay/1380`. The six crops cover the mixer scales,
feedthroughs and POLES, preset glass, materials, Audio & MIDI Refresh, and key travel.
The native window captures also open Settings and Audio & MIDI and press Refresh.
The 4K studio plate is `studio.png` and the packed Blender scene is
`pneumatic-works.blend`. See `full.sha256` and the [exact replay](replay.md).

## Source and completeness

| §4 gate | Result | Evidence |
| --- | --- | --- |
| 1. Source inventory and failure sensitivity | PASS | 453 placements, 155 exposed parameters, 314 non-parameter placements, 0 missing, 0 duplicate, 0 extra and 0 unmapped. Includes 18 Audio & MIDI entries and the source ULTRA dismiss action. The empty file reports 453 missing. Omitted-action and incorrect hit-bound probes fail. The layout preserves all approved hit sizes. |
| 2. Named scene parts and states | PARTIAL | The named Blender bodies, export states, transparent borders and distinct pose pixels pass for 99 registered parts and 419 poses. Lower controls share physical parts. Contextual rows and live indicators use the source renderer and don't all have individual Blender objects or exported atlases. |
| 3. Representative pixels and source hits | PARTIAL | All 25 surface proofs at each width differ from the bare face. The comparison table also checks 21 meaningful view changes. The 99 registered placements have atlas center-ink evidence. The cloth alpha clears the tested source hit rectangles and frame bounds at both widths. The original manifest contains fixed concept template rectangles for context menus. Their runtime rows move with the source view. Coverage does not claim per-element pixel and overlap tests for those rows. |
| 4. Preview interactions | PARTIAL | At each width, replay confirms note on and off and corresponding drawn state changes on all 44 keys, records host events on 110 parameter control IDs, checks ULTRA precedence and confirms a dirty drag gives the same final pixels as a full render. It exercises actual menus, modulation and Audio & MIDI. It does not assert an outcome for every contextual command, every disabled variant or every gesture listed in the manifest. |

Re-run the source gate with
`CA72_3D_PACK="$PWD/design/pack" cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture`.
The exact commands for the deliberate failure, themed pack load, scene and pose inspection,
editor replay and native X11 captures are in [replay.md](replay.md).
The generated interaction tables contain the individual gesture IDs and host responses.
`checks/placement-mapping.tsv` identifies the registered physical parts and source view for
each placement.

## §6 render review

| Item | Result | Evidence or remaining exposure |
| --- | --- | --- |
| 1. Material finish | PASS | The 4K casting shows grain, the walnut has an oil sheen and the machined brass shows anisotropy. See the studio plate and material crop. |
| 2. Theme and references | PASS | The installed parts use the original references for pump casting, oiled walnut, engraved brass, instrument glass and cloth-tethered electrical routing. See the frozen brief and the material record. |
| 3. Sprite alpha | PASS for exported atlases | All 419 pose cells have zero alpha at their edges and nonzero center ink. Hardware is clipped inside the source footprint. Black and white key passes are separate because their projected bounds overlap. |
| 4. Legibility under shadows | PASS on the reviewed pages | Mixer rows and POLES were re-spaced after inspection at both widths. The middle mixer numerals still sit close together at 1380 px. They and the noise scale remain readable. This review sampled contextual text. |
| 5. Shared lighting and seams | PASS on native hardware | Cabinet, keys, loom, atlas passes and rail caps use the same world-fixed studio rig and AgX. Source drawers intentionally use flat source lighting and the preview's palette. |
| 6. Dynamic ink and parts | PASS | Cabinet, fixed modulation cloth and live editor render are separate. QUALITY, meter and lamp output, display glyphs, live cords and hardware states are drawn by the preview. |
| 7. Knobs and detents | PARTIAL | Scoped controls use angle-aligned interpolation and selector detents from existing panel logic. Replay tests the cutoff drag and representative source gestures. Every selector at every entry path remains unverified. |
| 8. Lamps | PARTIAL | QUALITY uses shipped linear-light artwork. The source renderer owns power, overload and velocity states. Review plates give the three QUALITY modes. A brightness sweep of every lamp and LED is absent. |
| 9. State coverage | PARTIAL | Registered poses have per-state pixel checks. All keys show press travel at runtime. Representative rail, PANIC and contextual modes are shown. Some menu states and dialog transitions are unrecorded. |
| 10. Typography | PARTIAL | The upper labels use the source family and shipped dial glyphs. The preset, range and tempo keep the source dot-matrix drawing. The source renderer retains seven-segment displays. Independent concept proof measured cap centering. The full preset glass and individual label placements were reviewed. There is no 1 px bounding-box result for every live caption. |
| 11. Proportions | PASS | The wood rails are symmetric and approved hit sizes match in the source census. |
| 12. Geometry | PASS on reviewed views | The raised flanges, feedthroughs, meter and bezels belong to the pneumatic design. |
| 13. Native density | PASS | 3840 × 2193 Cycles studio and cabinet, native registered poses, source glyphs rendered at the installed viewport and actual 3840 and 1380 X11 captures. |
| 14. Lower-panels space | PASS | Stock proportions preserved. GLOBAL, KEYS, LFO, MACRO, ARP, EXP and the two FX drawer depths use source layout. |
| 15. Real hosted plug-in install | N/A | Preview target. Real window capture uses the device-free standalone wrapper. A separate CLAP renderer proof shows the hosted rail. |
| 16. Idle and drag | PASS for the measured compact path | Thirty idle draws repaint zero frames. The thirty cutoff frames carry dirty rectangles, and the final dirty frame equals a fresh full compose. Timings and exact damaged pixel totals are in both interaction tables. |
| 17. Audio and modulation path | PASS | Oscillators 1–3 and noise enter the mixer through the upper collectors. Host aux and feedback join through External Input. The main pipe runs through the filter and amplifier, with A-440 entering at the amplifier, then to main output. The standalone FX drawer continues through slots 1–4. Fabric connects Mod Mix and contours to their modulating circuits. Live velocity, LFO and macro routes use the source patch system. |
| 18. Full completeness | PARTIAL | All source placements match. Full per-element scene, pixel and interaction coverage remains open as recorded above. |

## §1 handoff checklist

| Item | Status |
| --- | --- |
| Every control present | Source PASS. Render and interaction exceptions are above. |
| Every surface and state | All surface classes captured at both widths. Some individual states remain unrecorded. |
| Native 4K and close-ups | Native studio plate, both window widths, paired surface proofs and six crops. |
| Visual review | §6 recorded above. |
| Tests | Results and exact build commands are in the artifact logs and replay. |
| Commit and push | The artifact commit file records the exact checkout handed to the critic. |
| Independent reviews | Concept PASS at `f331211ce11287a8e90c4cb59b9ad7a7250ec340`. Full verdict pending. |
| Handoff | This report includes the concept PASS and indexed local artifacts. |

The panel suite passed 129 tests with 9 pre-existing ignored tests. The source inventory
suite passed 3 tests and the standalone settings suite passed 7. The dedicated example
compiled, and Clippy with warnings denied passed for the panel preview library and the
standalone preview example. Five focused editor tests passed for switch and selector input,
wheel interaction and detent, velocity feedback, and value entry. The themed pack loaded.
Its unsigned status and missing seller declaration are consistent with a private preview.

The compact cutoff drag measured 190 ms for 30 rendered frames at 3840 px and 228 ms at
1380 px on the shared Omarchy host. The compositor reported an average of 73,167 dirty
pixels per frame at 3840 px and 13,982 at 1380 px. These measurements cover the editor
compositor. The X11 captures independently verify visible output and pointer dispatch.

## Review context

The independent concept record covers all three Claude Opus 5.5 rounds. It is
`design/critic.md` in the checkout and `critic-index.md` in the freeze.
The third round's full report is frozen alongside this build. Its seven notes were addressed
by separating the mixer scales, seating the fixed cloth at feedthroughs, centering POLES,
using the actual contextual views, documenting the ULTRA dispatch order, identifying the
shared code for Nolan's review and recording the approved `#AE904D` brass in the
[materials record](materials.md).

The preview is feature-gated. The branch still contains the earlier shared production
extractions of Audio & MIDI geometry and the editor viewport. The dialog footer alignment
changed with that extraction. The full preview adds optional renderer paths, held-state
tracking and a source editor wrapper, with no default feature enabling them. Nolan should
review the existing shared production changes before any future merge.

Audio & MIDI uses a device-free standalone host so the preview doesn't claim the user's
devices. The FX replay uses the existing deterministic effect catalog to exercise the real
drawer and discovery-facing UI. External device enumeration and audio processing are outside
the evidence from that fixture. Two 3840 px captures reached the standalone wrapper's
two-second shutdown deadline after Refresh. Both produced the full image sequence and left
no preview process running. The replay uses a private memory-backed state directory, closes
the dialog and lets the host settle before quitting. This replay exited cleanly at both
widths. The earlier timeout logs are in `checks/`.
This is a review preview and needs an independent full critique on the exact freeze.
