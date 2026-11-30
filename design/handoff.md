# Atomic Utility ’58 Windows concept handoff

The themed CA-72 preview has a source and 2D drafting package. The brief supersedes `07567f2`. The design uses cream and teal enamel, fluted Bakelite controls, swept chrome with rivets, two needles and five amber stage pilots. The layout is 3108 by 1010 units at the upper face and 3108 by 1860 with the lower bay. The taller upper face adds 85 units while keeping the stock width. Panel center changes are confined to the unsigned draft skin pack. The shipped editor stays on its current artwork.

## Review files and commands

- [Canonical brief and references](brief.md)
- [Expanded Global vector proof](layout.svg)
- [Surface and state ledger](surfaces.md)
- [Placement manifest](controls.toml)
- [Unsigned skin pack](skin-pack/skin.toml)

```powershell
python design/check-draft.py
python design/draw-layout.py keys > design/keys-proof.svg
```

The Python check rejected an empty manifest, then checked 456 placements and generated and parsed 26 SVG views. It reconciled the refreshed snapshot with 158 current host parameter declarations, of which 155 are mapped and three are intentionally excluded. It found all 117 panel IDs and all 48 official upper layout entries. There are 139 placements bearing parameters and 317 other placements including the seven new passive fixtures. No missing, duplicate, unbound or overlapping rows were found in the checked sets. Axis-aligned key envelopes use the stock sharp-over-natural convention. The Rust hit path, menus and compatibility of every combined surface remain runtime checks.

Run these on the authorized layout/render host before the concept critic sees the package.

```text
cargo test -p ca72-plugin --lib atomic_utility_completeness -- --nocapture
cargo run -p ca72-panel --example check_pack -- design/skin-pack <artifact-folder>/checked-pack.png
```

The Rust test walks `Ca72Params::param_map()`, checks `CONTROLS`, the keyboard count and the upper `Arrangement::read` and hit path. It was written and formatted on Windows. Its compile, execution and empty-manifest failure run are pending. The Python declaration comparison has its own empty-manifest check. The orchestrator needs the full checked layout and a quick hero with a representative sample of each upper part, using the shared rig, before the critic. Reuse the existing panel compositor and export pipeline for scene and render proof.

## §1 and §4 status

| Requirement | Evidence |
| --- | --- |
| Canonical data and manifest | Static comparison passed against current declarations and snapshot. Runtime source test and accurate placement of dynamic rows are pending. |
| Scene, render and interaction completeness | Pending. Manifest element names and states specify targets for the export. |
| Surfaces and control states | Layout proof generation checked for all manifest surfaces. Finished states, 4K panels and close-up crops are pending. |
| Visual report | See the evidence matrix below. |
| Tests and builds | Python draft check, Rust formatting and Git whitespace checks ran. Panel tests, the Rust completeness test, skin-pack load and Clippy await an authorized build. |
| Commit and push | Check the theme branch history. |
| Independent critic | Concept and full-build reviews pending. The concept gate still needs stock layout validation and the orchestrator's hero. |
| Final report | This document covers the Windows package. The full report depends on the render and critic evidence. |

## §6 visual evidence

| Item | Status |
| --- | --- |
| 1 Materials | Specified in the brief. Shader appearance awaits the hero. |
| 2 Reference comparison | Four mood sources linked in the brief. Same-scale comparison awaits the hero. |
| 3 Atlas edges | Pending atlas export and alpha scan. |
| 4 Shadows | Pending hero and native crops. |
| 5 Lighting seams | Single rig specified. Pending luma measurements and seam crops. |
| 6 Dynamic artwork | The skin art contains the conduit and stamped marks. Pilot, needle and other live states await compositor separation and export inspection. |
| 7 Rotation and detents | Manifest records modes and states. Pending live movement and detent checks. |
| 8 Lamp brightness | Pending linear-light drive and brightness strips. |
| 9 State renders | Pending, including key hinge and button travel. |
| 10 Text | Draft labels and stock font requirements recorded. Pending actual glyph bounds and default-size readability. |
| 11 Proportions | Draft has equal 56-unit cabinet side rails. Physical fixture proportions await the hero. |
| 12 Geometry | Flat art defines placement. Pending scene inspection. |
| 13 Native 4K | Pending render. The supplied proof is vector. |
| 14 Lower room | Stock-size bounds and draft panel footprint checked. Live composed layouts are pending. |
| 15 Real-host editor check | N/A for the dedicated preview target. |
| 16 Performance | Pending dirty-region preview check at 4K. |
| 17 Signal trace | Flat proof verified for this pass. Sources → Mixer → Filter → Amplifier → Output via the riveted chrome conduit. Feedback returns from the per-voice amp to the mixer external-input leg. Hero and independent review pending. |
| 18 Completeness | Draft counts above. Runtime source, scene, render and interaction gates pending. |

The meters are proposed diagnostics and the pilot sequence is visual only. Their final signal taps and timing envelope need to be specified when wiring the preview. The branch has no concept critic verdict yet.
