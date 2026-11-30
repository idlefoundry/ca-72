# Celadon Kiln source and 2D handoff

CA-72 themed mode, preview target, all surfaces. This pass delivers the source audit and flat placement studies. The design brief was committed first at `ec5bf4bc`. The evidence is pinned at `b2250a43bfedcd3a3d582fa7999f73883fcb6a78` on `ui3d/ca-72/themed-celadon-kiln`, based on `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`.

Open the [default](proofs/default.svg), [compact](proofs/compact.svg) and [part study](proofs/parts-study.svg) at 1380 logical pixels. Every other SVG is indexed in [surfaces](surfaces.md). See the [source placement comparison](evidence/upper-placement.csv), [routing trace](routing.md), [five craft references](references.md) and [material recipes](materials.md). The experimental label shifts, clay-to-glaze palette and retaining source control centres are reversible proof decisions.

The brush reads **oscillators, noise and external input → mixer → filter → VCA → output**. Standalone FX are post-synth. FEEDBACK returns voice output to external input, and A-440 enters at the VCA/output circuit. Filter and loudness contour controls retain their source positions. Branch details are in the routing trace.

## Replay and evidence

From the repository root, with Python 3.11+, HarfBuzz’s `hb-shape`, the synchronized CA-72 inventory and a local plugin-kit checkout at materials revision `91faf69ae98045b9c1d3b4846c7831262353be98`:

```sh
(cd ~ && shasum -a 256 -c plugin-ui-themes/inputs/overnight-checksums.sha256)
python3 design/prove.py ~/plugin-ui-themes/inputs/inventories/ca-72.toml /path/to/plugin-kit-at-91faf69
shasum -a 256 -c design/evidence/SHA256SUMS
for proof in design/proofs/*.svg; do xmllint --noout "$proof" || exit; done
```

The SHA-256 file includes all 26 SVGs, the source and caption replay outputs, the placement comparison, the input verification and the design inputs in this repository. For SVG raster inspection, configure fontconfig to use `third_party/urw-gothic`, then use `rsvg-convert` at the embedded width and at `--width 3840`. The 1380-wide default and 3840-wide raster use a common viewBox and preserve placement. The architecture proof for a native 4K Cycles pack remains pending.

Static replay parses Rust parameter declarations, including nested LFOs. It found 158 IDs and 155 mapped owners in the synchronized inventory with 0 missing, 0 extra and 0 duplicate after exclusions. The exclusions are host bypass, legacy `filter_mode` and circuit lock. The visible filter selector operates `filter_shape`. The panel declares 117 controls. The inventory has 449 entries, including 310 entries without a host parameter and representative runtime rows. These snapshot counts cannot stand in for the live canonical inventory. The upper comparison covers all 48 packed controls plus the proof has four fixture placements. The SVG caption replay measured a minimum of 0.504 cap heights across the official upper text/title block. Inspect the other glyphs and captions at both sizes when the preview pack is available.

## Skill verification

| §1 gate | Evidence at handoff |
|---|---|
| 1. Completeness | Static declaration reconciliation and source placement replay. The live §4 test, manifest scene/state check, compositor pixel/hit check and interaction check are pending. |
| 2. Surface and state coverage | Source coverage in the surface inventory. Twenty-six representative SVGs cover the fixed views and the main overlays. Dynamic states, notices, exact adaptive menu layout and hardware part travel need further proof. |
| 3. Native 4K and crops | Stock-size and 3840-wide SVG raster checks. Native 4K 3D and close-up crops are pending. |
| 4. Visual checklist | See below. The preview has yet to be rendered. |
| 5. Build and test | CPU-light source replay, XML parse, rasterization and SHA-256 checks were performed. Rust tests, completeness test, Clippy and preview builds are pending. |
| 6. Theme branch | The source and design evidence is committed on the dedicated theme branch. |
| 7. Independent critic | Concept and full build gates are pending. |
| 8. Report | This source and 2D handoff accompanies the proofs. The final 3D report and critic evidence are pending. |

| §4 check | Verification required for the preview |
|---|---|
| Source | Walk live `Params::param_map()`, panel `CONTROLS` and actual dynamic targets. Use the existing arrangement and hit checks against the theme manifest. Record hidden host IDs with reasons. |
| Scene | Validate each manifest object, export mapping and state atlas. |
| Render | Check centre pixels and target geometry against the actual raster and compositor. Include conditional variants and drawer hit precedence. |
| Interaction | Operate every target in the preview harness, including selectors’ small drags and key/button travel. |

| §6 | Current result |
|---|---|
| 1. Materials | Pending. Material recipes and flat swatches only. |
| 2. Reference scale | Flat placement comparison done. Same-scale physical comparison pending. |
| 3. Atlas borders | Pending shadow-catcher export and alpha checks. |
| 4. Shadows | Pending rendered legibility and adjacent-control crops. |
| 5. Shared light | One rig specified. Exposure, seam luma and grading checks pending. |
| 6. Static plate | Flat base uses blank glass and no connected cable or lit indicators. Verify exported plate separately. |
| 7. Rotation and detents | Source control positions and selected dial pictograms retained in the proof. Compositor and drag checks pending. |
| 8. Linear lamps | Reuse existing linear lamp paths. Brightness and bezel crops pending. |
| 9. States and travel | Released/depressed key geometry sketch plus inactive and conditional views. Same-rig 3D state evidence pending. |
| 10. Text | The official upper text/title block was checked with the source typeface. Source bitmap and seven-segment glyphs appear in studies. Check lower captions, glass text, conditional note glyphs and 4K physical centering. |
| 11. Proportions | Matched upper centres and rail geometry at the stock width. Verify 3D bezels and trim. |
| 12. Stray geometry | Pending geometry review. The proof specifies shallow formed basins. |
| 13. Pixel density | SVG scaled directly at stock and 3840 widths. Verify native 3D render and texture resolution. |
| 14. Lower panel | Stock 734-unit lower envelope in the expanded proof. Verify 3D fit and all overlays. |
| 15. Editor host | N/A for preview target. |
| 16. Performance | Pending idle and dirty-rect drag measurements. |
| 17. Signal flow | Source trace and 2D route are recorded above. Verify again on the rendered and fully populated preview. |
| 18. Completeness | Pending live canonical, scene, render and interaction checks. |

The next concept gate requires a same-rig hero and parts studies, live completeness output and the independent critic’s verdict. Reuse `tools/panel-3d`, `ca72-panel::panel3d`, `render_full_3d` and the pinned plugin-kit display/compositor code. The 2D proofs use fixed example menu sizes and partial dynamic states. Preserve the source behavior and placement rules during preview integration.
