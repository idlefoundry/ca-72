# Red Diagonal source and vector check

The red strap runs from **SOURCES → MIXER → LADDER VCF → LOUDNESS VCA → OUTPUT**.
Noise and external input join at the mixer. The VCA return feeds the external preamp.
A-440 enters at the VCA and hardware modulation is shown as a separate control path.
The standalone FX branch is downstream of synth output.

## Reproduce this pass

```sh
kit_source="$(find ~/.cargo/git/checkouts -path '*/91faf69/crates/plugin-kit-materials/src/lib.rs' -print -quit)"
python3 design/draw_proofs.py ~/plugin-ui-themes/inputs/inventories/ca-72.toml "$kit_source"
python3 design/check_proofs.py
sha256sum -c design/evidence.sha256
```

The generator reads the stock Rust and TOML and the shared planning snapshot. The proof
checker uses Pillow, fontconfig with Liberation Sans Bold and librsvg. The [check
transcript](checks.txt) records 449 snapshot placements, 155 unique mapped parameter IDs,
310 entries without a primary parameter binding and three exclusions. The snapshot check
found zero missing or duplicate records and zero unassigned scene names. These are
planning counts. Live parameter walking, complete target ownership and state validation
remain pending.

The native-width SVG and the fallback-size SVG have identical layout. I inspected the
fallback raster and a 3,840-wide raster detail, then measured the upper captions using
Liberation Sans glyph bounds and checked the final artwork at both sizes. Each of the 96
upper text captions clears at least half the larger neighboring glyph box height.
Pixel-level optical centering and clearance around every caption and shadow across the
native scenes are still open.

## Skill §1 and §4

| Required gate | Result at this handoff |
| --- | --- |
| §1.1 and §4.1–§4.3 source completeness | Static snapshot coverage and extent checks pass. Extend the existing `a_layout_places_every_control_once_and_only_the_panels` and `every_control_operates_a_parameter` tests with a live `Params::param_map()` comparison and editor-target replay. That test and its replay log are pending. |
| §1.2 surface and state coverage | All named source families have vector placements or state studies. See [surfaces](surfaces.md). Complete native state export is pending. |
| §1.3 native 4K proof | The default, compact, 3,840-wide vector and supporting proofs rasterize successfully. Native Cycles renders and 1:1 crops are pending. |
| §1.4 visual checklist | The vector checks and pending native checks are listed below. |
| §1.5 tests and builds | CPU-light static and vector validation only. Panel, plugin and Clippy runs are pending. |
| §1.6 branch | Theme brief committed before artwork. The vector handoff follows on the assigned theme branch. |
| §1.7 critic | Concept and full-build independent critic PASS are pending. The concept requires the native hero and live source replay before submission. |
| §1.8 report | This is the vector handoff. The final native report and critic attachments are pending. |
| §4.3 scene, render and interaction | Element/state lists and same-layer upper and rail hit extents pass the static check. Named Blender objects, sprite state files, actual pixel differences, compositor hit targets, small-delta input and host behavior are pending. |

## Skill §6

| Item | Result at this handoff |
| --- | --- |
| 1. Materials | Steel, enamel, phenolic and glass have proposed roughness and finish in [materials](materials.md). Native material appearance pending. |
| 2. Compare references | Four period and fabrication sources informed the facing strap, palette and visible fasteners. Native same-scale comparisons pending. |
| 3. Atlas alpha | Pending sprite export and border checks. |
| 4. Shadow legibility | Checked upper caption separation in the SVG. Native shadow and label inspection pending. |
| 5. Shared light | Rig and seam-measurement recipe recorded. Native luma measurement pending. |
| 6. Static plate | Upper SVG layers separate plate, moving parts, live displays and dormant studies. Native export audit pending. |
| 7. Rotation and detents | Source detent legend targets and continuous semantics documented. Native interpolation and small gesture checks pending. |
| 8. Lamps | Dark lens and source brightness behavior specified. Native linear-light states pending. |
| 9. State travel | Parts sheet shows released and depressed natural and accidental caps in side section. Complete moving states pending. |
| 10. Text and stock glyphs | Upper SVG caption gap passes. Dot and numeral samples use the pinned glyph source, and dynamic states live on separate proof sheets. Native optical centering within 1 px pending. |
| 11. Proportions | Equal side trims and both toolbar layouts are visible. Native review pending. |
| 12. Geometry | Proposed hardware sits on the main face, except the theme's strap, cleats and actual fasteners. Mesh review pending. |
| 13. Native 4K | 3,840×2,193 SVG raster verified. Cycles art and atlas density pending. |
| 14. Lower panels | The stock-size 734-unit lower bay covers the keyboard and full lower pages. Native spacing review pending. |
| 15. Real host | Preview target. Host editor integration is outside the requested target. |
| 16. Performance | Pending preview rendering and drag measurement. |
| 17. Signal flow | Readable in upper vector artwork and checked against voice and output DSP. |
| 18. Completeness | Snapshot check passes. The live source, scene, render and interaction gates are pending. |

The handoff keeps the stock breakpoints and lower-page geometry as a reversible choice.
The stage heights, exact panel silhouette, live overlay packing, larger lettering and
all operational interactions still need verification. The artwork remains vector proof
geometry. It uses source glyph definitions for the representative live displays, with
stock rendering delegated to the existing CA-72 compositor in the native implementation.
