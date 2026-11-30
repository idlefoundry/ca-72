# Classroom Trainer drawing handoff

CA-72 themed preview concept on ui3d/ca-72/themed-classroom-trainer, based on origin/main at a561a27e135c699823a4360534b3fca5af26348a. The review head and exact checksums are in the evidence directory. See the [brief](brief.md), [references](references.md), [surface audit](surfaces.md) and [part recipes](parts.md).

Start with the matching global-default and global-4k images, first-patch-default, parts-default, key-travel-default and fixture-states-default. Every proof has its own 1380, 860 and 3840 px raster from the same SVG geometry. The six 1:1 crops show the selector, adjacent filter knobs, velocity source, rail glass, keyboard notches and Quality openings.

**Signal path.** Oscillator feeds, noise and the enabled external input reach the mixer. Mixer output enters the filter, then the loudness amplifier, then Main Output. Filter and loudness contours sit with their respective stages. A-440 enters at the VCA, and internal feedback returns via the external input. The standalone-only series FX follow the synth. The first patch is the CA-72 Velocity modulation route: drag its GLOBAL socket onto Cutoff, release, and compare notes played at different velocities. This route is exercised in the source editor test the_velocity_jack_is_patched_from_and_shows_its_cords.

## §1 and §4

| Gate | Drawing evidence | Pending native requirement |
|---|---|---|
| §1.1 / §4.1–4.3 | Source replay covers 158 declarations, 155 visible parameter IDs, 117 panel controls, 311 other placements, 450 unique IDs and all drawing states planned. SVG generation checks bounds, physical hits, keyboard geometry and presence of all 450 IDs. | Rust Params::param_map() and required red/green completeness test, exact runtime menu and conditional-body sets, Blender/export mapping, rendered pixel/centre checks and live interaction. |
| §1.2 | Each broad source surface has an elevation or representative overlay index. See the surface audit for states. | Model/export all surfaces and actual states. |
| §1.3 | Direct 3840 px raster, default and minimum-width equivalents, six 1:1 crops. | Native Cycles and per-surface hardware/material captures. |
| §1.4 | §6 drawing status below. | Review against native renders. |
| §1.5 | CPU source and geometry replay. | Panel tests, required completeness test, clippy, preview execution. |
| §1.6 | Brief committed first, then drawing work. Remote branch and exact head in evidence. | Freeze and push subsequent native review heads. |
| §1.7 | Drawing package for the orchestrator. | Independent concept PASS after native concept proof and independent full-build PASS on exact review commits. |
| §1.8 | Standalone drawing report, surface audit and checksummed proof set. | Final native proof report and attached independent verdicts. |

## §6 status

| Item | Drawing verification | Native status |
|---|---|---|
| 1. Materials | Matte aluminium finish targets and fabrication references recorded. | Actual render comparison pending. |
| 2. Reference scale | Primary period manuals and fabrication references reviewed. Source selector glyphs are from CA-72 paths. | Same-scale physical part comparison pending. |
| 3. Atlas borders | Zero-alpha borders and shadow calibration specified. | Atlas export pending. |
| 4. Legibility/shadows | Caption ink clearances and component placement inspected at drawing sizes. | Shadows and lamp/cap spill pending. |
| 5. Shared rig | One light recipe and pale-blue continuous panel. | Cross-seam luma and edge calibration pending. |
| 6. Static plate | Static SVG and raster keep lit displays, selected states and cabling in other layers. | Native pack separation pending. |
| 7. Motion/detents | Dial positions and separately mapped selector legend hits. | Continuous blend and keyboard/mouse/scroll interactions pending. |
| 8. Lamp levels | Off/dim/mid/full tonal illustration. | Linear-light draw and measured bezel preservation pending. |
| 9. States | White and black key plans and hinge sections, released/depressed. Part and fixture studies show component families. | Native part motion and every state pending. |
| 10. Text | Outlined glyph centring and half-cap spacing measured. Pinned source numeric/dot-matrix glyphs. Default/compact projected registration checked. | Native centring within 1 px, readability and state coverage pending. |
| 11. Proportions | Symmetrical rails, source-sized body targets, full lower bay and 2-unit min key gap. | Native part footprints and edges pending. |
| 12. Stray geometry | Flush plate, cutouts, no raised sub-panels in elevation. | Mesh inspection pending. |
| 13. 4K | Author inspected direct 3840 px raster beside 1380 px proof. | Cycles assets pending. |
| 14. Lower bay | Full-height usable keyboard and mode layouts shown. | Verify native clipping/compact interactions. |
| 15. DAW host | N/A for preview. | Applies if changed to editor. |
| 16. Runtime | Plan reuses dirty-rectangle and present_with_damage path. | Live idle and drag measurements pending. |
| 17. Signal flow | Audio trace and distinct Velocity exercise verified visually. | Independent native concept trace pending. |
| 18. Completeness | Source declaration replay and drawn-ID coverage passed. | All native §4 checks pending. |

## Replay

Run from the exact worktree head. Required external inputs are the checksummed overnight snapshot and a local Git object store for the pinned plugin-kit-materials revision. Set PLUGIN_KIT_GIT_DIR if outside the Cargo Git object store. The flat rasterizer is librsvg rsvg-convert. Python drawing dependencies are pinned in the script.

~~~sh
(cd "$HOME" && sha256sum -c "$HOME/plugin-ui-themes/inputs/overnight-checksums.sha256")
python -B design/replay.py
python -B design/replay.py --negative
PYTHONDONTWRITEBYTECODE=1 uv run --no-project design/draw.py "$output" --raster
(cd "$output" && sha256sum -c SHA256SUMS)
~~~

The SHA-256 list covers all raster and vector proofs, the drawing manifest, crops and replay logs. The drawing lane ran on oma-laptop under shared lease 40bc19a6ea, whose fleet label is Legion. No Cargo compile, CI, Blender, GPU, GUI or critic was used in this lane.
