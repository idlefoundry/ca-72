# Puebla Tile source and SVG handoff

**CA-72 · themed · Puebla Tile · preview target.** Branch `ui3d/ca-72/themed-puebla-tile`. The parent of this work package is the frozen brief at `0960b4db90306d5f5308b0cb044967f25602fc80`, directly based on `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. The proof revision is the Git commit containing this handoff and the generated proofs. The exact pushed commit is recorded in the accompanying evidence receipt.

Start with the [expanded plug-in](proofs/layout-default.svg), [compact plug-in](proofs/layout-compact.svg), [standalone rail](proofs/layout-compact-standalone.svg) and [conditional hardware study](proofs/study-states.svg). The [surface inventory](surfaces.md) links the other pages and overlays. The [placement sheet](placement.md) explains the comparison and routing. [Materials](materials.md) and [references](references.md) record the ceramic, brass, lighting and lettering decisions.

## Verification in this package

- The two local skills were read in the requested order. All 26 synchronized files matched the overnight SHA-256 list, and the frozen brief's line for entry 36 matched the catalogue verbatim.
- The source pass traced DSP nodes from oscillator/noise/external input to mixer, ladder, VCA and main output, including A-440, the feedback return and the standalone FX boundary. It checked rails, conditional parts, lower pages and overlay precedence against the source functions in the surface inventory.
- The generator checks equal official and Puebla upper placement ID sets, centre/envelope bounds, 44 keys in the planning input, the two source rail sizes and identical geometry between the regular and 3840-wide expanded vectors. Its outlined caption check uses glyph bounds and a gap of half the smaller caption's height within a visible layer. It does not judge luminance, antialiasing, printed tick collisions, per-state glyph legibility or modal content from a running host.
- Both URW Gothic faces come from the CA-72 tree. The source seven-segment masks and proportions and the locked plugin-kit 5×7/5×9 dots produce the illustrative display content. The SVGs use selected source legend sets and representative examples. The preview should use the panel's full generated dial print, editable values and dropdown contents. The full register of parameter IDs, current state, hidden conditions and selector legend hit areas still needs the live check.
- [Generator output](proofs/source-replay.log) and [checksums](proofs/SHA256SUMS) cover the individual SVGs and the placement comparison. The exact-revision receipt records an independent replay from the commit's files and includes its replay logs in the evidence checksums.

To replay from this checkout with Python 3.11+ and FontTools 4.60.1 installed, use the synchronized inventory and the plugin-kit revision locked by CA-72. An existing Cargo source cache is sufficient.

```sh
kit="$HOME/.cargo/git/checkouts/plugin-kit-18c194b6c1504a54/91faf69"
git -C "$kit" rev-parse HEAD
python3 design/draw-proofs.py \
  --inventory "$HOME/plugin-ui-themes/inputs/inventories/ca-72.toml" \
  --plugin-kit-glyphs "$kit/crates/plugin-kit-materials/src/lib.rs" \
  --out /path/to/empty/replay-directory
shasum -a 256 -c design/proofs/SHA256SUMS
```

## Gate status

| Skill §1 item | Evidence in this pass |
| --- | --- |
| 1. Completeness | Static upper placement comparison covers 53 records. §4 still needs the canonical Rust test walking `Params::param_map()` and panel/non-parameter controls, the scene/export check, the render and compositor check, and every interaction. |
| 2. Surfaces and states | Source inventory and vector examples. All physical travel, selected/dim/disabled states, dormant fixtures and live behaviors still require implementation and verification. |
| 3. Native 4K and detail crops | Placement comparison at two vector canvas sizes. Native Cycles images and 1:1 crops remain pending. |
| 4. Visual checklist | Source and vector observations below. Render-based verdicts remain pending. |
| 5. Tests and builds | CPU-light SVG and source verification only. Panel tests, new completeness test and clippy remain pending. Editor-format builds and host checks apply to the separately authorized editor target. |
| 6. Commit and push | The design source package is on the theme branch. The matching remote SHA is in the evidence receipt. |
| 7. Independent critic | Concept and full-build reviews remain pending. This pass did not contact a critic. |
| 8. Report | Source handoff and SVGs delivered. Final build report will attach the render and critic evidence. |

| Skill §6 item | Source or SVG finding and remaining verification |
| --- | --- |
| 1. Materials | Recipes distinguish glazed ceramic, satin brass, and matte phenolic. Inspect shader response in the hero. |
| 2. Reference and scale | Four craft sources, official placement comparison, and shared-scale vectors. Compare the actual render and parts at the same scale. |
| 3. Atlas borders | Pending export and border-alpha measurement. |
| 4. Shadows and print | Glyph outline spacing checked. Inspect native render crops beside controls. |
| 5. Consistent light | One world-space rig specified. Measure luma across joints and page edges after export. |
| 6. Static plate | Static brush trace and print are planned apart from dynamic values and artwork. Inspect the bare exported plate. |
| 7. Motion and detents | Source selector mapping preserved in the placement plan. Verify small drag, click, wheel, interpolation and cast shadow in preview. |
| 8. Lamp intensity | Source fixtures and brightness plan recorded. Verify linear-light ramp and bezel. |
| 9. States | SVG key/press and conditional studies. Render the complete supported state set. |
| 10. Text | Source display shapes and centered URW outlines in the SVG examples. Inspect the rendered 4K baseline, all source legends, and stock-size glyph legibility. |
| 11. Proportion | Equal outer trim, fixed rail and compact cut in the vectors. Inspect physical caps and bezels in the render. |
| 12. Geometry | Face-seated hardware specified. Inspect models and plates. |
| 13. Pixel density | 3840-wide vector comparison only. Native raster proof pending. |
| 14. Lower depth | Full source lower bay and actual shallow ARP/FX drawer spans represented. Inspect composed lower renders. |
| 15. Editor host | N/A for the requested preview target. |
| 16. Performance | Pending compositor and idle/drag measurement. |
| 17. Audio route | Source trace checked and painted across the tile joints. Confirm independent readability from the actual concept render. |
| 18. Completeness | §4 remains open. The 53-record comparison measures upper placement coverage only. |

This pass assumes the official stock aspect and lower grid, the drawn examples' short sample strings, and a five-tile upper face. The menu styling examples preserve anchor and layer context, with exact wrapping, responsive sizing, and live state delegated to the existing renderer when integrated. The grouped fleet lease also serves other themes. No rendering process was started for this pass.
