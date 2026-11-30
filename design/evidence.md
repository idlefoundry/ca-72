# CPU-light source and drawing handoff

Source baseline `a561a27e135c699823a4360534b3fca5af26348a` on `origin/main`. Exact launch brief first committed as `8b1784f7d4c18648ed79a3bdb9445135a98f641b`. The drawing commit adds design data and a CPU-only replay. Production rendering and editor code are unchanged.

## Reproduce

From the clean review checkout on Omarchy, with the verified shared inputs and cached plugin-kit revision `91faf69ae98045b9c1d3b4846c7831262353be98`:

```sh
bash design/draft/replay.sh \
  "$HOME/plugin-ui-renders/ca-72/themed-bubble-era-tokyo-hi-fi/$(git rev-parse HEAD)"
```

The replay requires Python 3.11+ with Pillow (verified with 13.0.0), the bundled URW Gothic Demi installed in fontconfig, and librsvg's `rsvg-convert`. It reads the original shared snapshot in place. `checksums.sha256` covers every SVG, matching PNG, draft manifest and replay log in the evidence folder. `source-identity.log` records the exact Git commit, author and committer, source files, dependencies and tool versions. `shared-inputs.log` records the shared checksums. Replay logs are part of the checksum set and identify the exact checkout replayed.

## §1 completion conditions

| Item | Verified in this pass | Later proof |
| --- | --- | --- |
| 1. Completeness | `source-replay.log` reports 158 declared host parameter IDs, 155 mapped, 3 exclusions and 117 panel controls present. The 459 draft entries retain all 449 shared snapshot IDs. The parameter check found zero missing, duplicate or extra mappings. | Independent live `Params::param_map()`, compositor, scene state and interaction checks. |
| 2. Every surface and state | [Surface comparison](surfaces.md) indexes the flat pages, context diagrams and physical part study. Representative active pages illustrate source glyphs, illuminated trace and key travel. | Native atlas and visual proof of every source state, menus, drawer transitions, overlays and alternate viewports. |
| 3. Native 4K and crops | Flat 3840 px vector raster proofs at 3840 × 2193 have been compared against stock-size and 860 px output. | Native Cycles full/page renders and 1:1 crops, including the illuminated hero and fixture studies. |
| 4. Visual checklist | Draft evidence and risks by item below. | Judge the native renders item by item. |
| 5. Tests | The CPU-only drawing replay runs the declaration comparison, target checks, stock caption spacing and raster landmark comparison. | CA-72 panel tests, the new runtime completeness test and clippy. Host integration checks apply if target becomes editor. |
| 6. Git | Launch-first commit, dedicated branch based on origin/main and exact evidence identity. The handoff records the verified remote head. | Commit and push the separate implementation changes. |
| 7. Independent critics | Handoff goes to the orchestrator for the next stage. | Independent concept and full-build PASS on their exact commits. |
| 8. Report | This index, [materials](materials.md), [sources](references.md), [signal flow](signal-flow.md), manifest and visual artifacts. | Native renders, crops, live test counts and actual critic reports in the §8 completion report. |

## §4 checks

| Check | Draft result | Later verification |
| --- | --- | --- |
| Canonical IDs and manifest | The replay walks root and nested Rust parameter declaration forms, reconstructs the 117-entry panel array, then compares with all manifest slots and the reasoned exclusions. One role per element. Refresh, grip variants and visible fixtures are checked separately from host parameters. | Extend the existing panel/plug-in tests. Run `Params::param_map()` and compare runtime editor hit/draw inventory at the committed layout. Add the failing empty-manifest case before filling a runtime fixture. |
| Scene/export | Distinct planned names and nonempty state lists. | Blender export must reject missing objects, sprites and states. |
| Render/geometry | The replay checks fixed surface rectangles, upper selector legend pockets, both compact rail variants and 44 stem-aware key polygons. Template studies illustrate contextual rows. `raster-replay.log` registers five fixed landmarks at each size. | Confirm visible pixels, each compositor hit center, host and standalone dispatch, contextual precedence, selector labels and every resized octave shape on native output. |
| Interaction | Source references and proposed state transitions recorded, including pointer and keyboard Refresh. | Exercise every mapped control through the actual preview or editor harness. |

## §6 evidence by item

| Item | Draft evidence | Native/runtime proof pending |
| --- | --- | --- |
| 1. Materials | Flat alloy, graphite, clear facets and glass palette plus documented shader recipe. | Inspect metal roughness, anisotropy and fixture reflections in the same rig. |
| 2. References | Five primary visual/technical references mapped to specific geometry and materials. | Side-by-side hero and parts at matching scale. |
| 3. Atlas edges | Planned atlas and shadow pipeline in the materials notes. | Zero-alpha borders, ambient removal and adjacent cells. |
| 4. Shadow legibility | Stock-size static ink-box separation measured. | Inspect silkscreen under calibrated shadows. |
| 5. Consistent light | A shared rig and baseline grade are nominated. | Luma sample on both sides of seams and every plate edge. |
| 6. Static vs. live | Default and compact plates have dark displays, unlit traces, neutral axes and no selection. PHONES is isolated. Active layers are illustrated separately. | Inspect static textures and compositor transitions. |
| 7. Rotary behavior | Continuous and discrete parts plus legend pockets in draft. | Measure sub-frame blend/pivot and exact detents. Exercise fine horizontal/vertical drags and scroll. |
| 8. LED behavior | Lens/bezel and linear-light recipes. | Render off/dim/medium/high swatches and compare bezel and spill. |
| 9. Every state | Manifest state plan and released/depressed natural and accidental diagrams. | Native dark/active, pressed, disabled, finite selector sets and source-driven states. |
| 10. Caption centering | URW Gothic Demi shaped bounds used to center and measure fixed captions. Source dot matrix and seven-segment geometry used in active display diagrams. | License and fit Eurostile, remeasure native glyphs to 1 px, verify every display's runtime value and scale. |
| 11. Proportions | Full and compact proofs at 1380 and 860, plus host and standalone rail variants. Symmetric 15-unit rails. | Recheck native capsule clearances and full editor geometry. |
| 12. Extra geometry | Flush inset groups and slim machined caps in elevation. | Inspect real part sections and their seats. |
| 13. Native resolution | 3840 px flat scale proofs at source-matched proportions. | Native Cycles art and atlas density. |
| 14. Lower panel room | Source-height 734-unit lower bay with full keybed and library studies. | Native all-page output and viewport fitting. |
| 15. Real host | Preview target. Host vs standalone feature variants in plan. | Real host test becomes a gate for editor integration. |
| 16. Performance | State overlays keep redraw regions identifiable. | Trace idle and drag frames at 4K via dirty-rect/presentation code. |
| 17. Signal flow | Switch rows feed one collector and a centered filter aperture, then VCA and output. Source-grounded A-440, feedback and standalone FX branches. | Independent critic reads the same path from native active evidence. |
| 18. Completeness | See §4 replay outline above. | Full live, scene, render and interaction green gates. |

The source pass treats floating menu and drawer rectangles as templates. A later run needs the CA-72 runtime for placement, focus, scrolling and pointer precedence. The elevation's nominal widths are 1380 stock, 860 minimum and 3840 proof. The static style uses bundled URW Gothic Demi as a reversible stand-in. The native pack does not exist yet.
