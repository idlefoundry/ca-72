# CA-72 Bathysphere source-stage handoff

Bathysphere is a themed CA-72 preview on `ui3d/ca-72/themed-bathysphere`, based on `a561a27e135c699823a4360534b3fca5af26348a`. This handoff covers the Legion source and vector assignment. Native concept work and the independent concept and full-build reviews remain open. The orchestrator owns the next assignment and critic launch.

Read [the design brief](brief.md), [the surface inventory](surfaces.md) and [materials and motion](materials.md). The artifact's `source-commit.log` gives its exact revision. `SHA256SUMS` includes every SVG, raster and crop, the generated manifest, all source replay logs and the locked dot font source. See `03-global` and `02-compact-host` first, then the conditional and hardware studies `04`, `14` and `15`. The output uses equal left/right hull rails, the official screen's full and compact proportions and the original CA-72 hit target sizes where derived.

## §1 and §4 status

| Gate | Verified at this stage |
|---|---|
| §1.1 and §4.1 source census | Current Rust declarations and the supplied inventory were compared by ID, including the four nested LFO groups. 158 host IDs, 155 assigned and 3 exclusions. The 117-entry panel table and official upper placements were checked. 457 proposed elements include 318 parameter-free fixtures/targets, up from the flat inventory's 449. The additions are Refresh, both picker paging halves, Preferences status and realtime detail/remedy, the ULTRA first-use note and the two dormant GLIDE/DECAY jacks. Zero duplicate IDs, element names or parameter owners in the vector replay. |
| §1.2 surface and state scope | `surfaces.md` maps each group to source owners and proof files. Drawings include representative reachable states. Actual combinations, overlay precedence, data-dependent rows and all states need a native replay. |
| §1.3 native 4K | Default and 3840-wide SVG bodies were compared byte-for-byte and rasterized from the same paths. Native 4K Cycles images and their crops are pending. |
| §1.4 visual gate | The table below gives vector evidence and the remaining render checks. |
| §1.5 tests | Rust compatibility test staged. Run the successful and deliberate empty-manifest checks below, the panel tests, and Clippy on an approved build host. |
| §1.6 branch | The brief was committed first on the authorized branch. Source evidence log captures the revision and its base. |
| §1.7 critic gates | Pending. Start the concept review after its native inputs and live source check exist. The full-build gate follows the concept verdict. |
| §1.8 report | Source/vector handoff complete. Final §8 report and critic attachments depend on the other stages. |
| §4.2 manifest | One ID and intended element per slot, with state list, parameter links, coordinates and bounds. Runtime-specific rows explicitly carry state anchors. The official arrangement supplies the upper centre or fixture geometry. |
| §4.3 source | Staged test walks live `Params::param_map()`, `Arrangement`, and grouped panel/control APIs. Inventory helper reused from Flight Director ’65, with Bathysphere's supplemental source fixtures and bounds. Its build and negative-case run are pending. |
| §4.3 scene | Pending named 3D objects and their state atlases. |
| §4.3 render | Geometric bounds, matching SVG placement and 44 keyboard positions were checked. The inherited wheel and macro hit intersections in `source-replay.log`, dynamic legends, pointer precedence, native center pixels and actual captures remain open. |
| §4.3 interaction | Source handler audit only. Run native mouse, key and value replays listed in `surfaces.md`. |

## §6 visual checklist

| Item | Status and evidence |
|---|---|
| 1. Materials | Pending native. Matte phenolic, yellow enamel and satin-metal draw recipes in `materials.md`; need direct studio inspection of reflectance. |
| 2. Reference scale | Pending native. Reference list ties named design features to historic viewport/rim and equipment photos. Compare part crops at matched scale. |
| 3. Atlas borders | Pending export. Measure alpha on all four cell edges after shadow cleanup. |
| 4. Shadow legibility | Vector captions have at least half a cap height of neighbour clearance. Native cast shadow test pending at default size. |
| 5. One light | Same vector value ramp on plates and hardware. Rig-lit luma at seams and edges pending. |
| 6. Static plate | Vector plate proof contains inactive hardware, structure, the printed route and unlit glass. Live digits, screen marks, cable, selected tabs and lit QUALITY are separate drawing states. Verify the exported plate and runtime layers. |
| 7. Rotation and detents | Positions and state inventory present. Native pivot, smooth transition and small-drag replay pending. |
| 8. Lamps | Four brightness states in study 15. Pending actual linear-light ramp and intact bezel. |
| 9. State travel | Released/pressed dark and light keys use the same hinge in study 14. Buttons shown with plunger shift in 15. Pending actual rig-lit travel and comprehensive export. |
| 10. Captions | Engraved glyph extrema set vertical centres in the vectors. Tightest measured separation is 0.57 cap heights. Dot-matrix pixel masks, rail arrow/star, seven segments and timing notes use the shipped definitions. Native screenshot and <1 px alignment gate pending. |
| 11. Proportions | Equal outer rails and source-matched default/compact control placements verified by drawings. Native comparison pending. |
| 12. Stray geometry | Draft shows the cabinet, inlaid route, part-local lips and fasteners. Native geometry review pending. |
| 13. Native 4K | Source-sized vectors rasterized directly at 3840 wide. Cycles native render gate pending. |
| 14. Lower panel space | Full 734-unit bay shown under the rail with KEYS, GLOBAL, LFO, EXP, MACRO, ARP and standalone FX placements. Actual drawer animation and every nested state pending. |
| 15. Editor opens in host | N/A for preview. Hosted and standalone variants still have in-scope surface proofs. |
| 16. Performance | Pending native dirty-rect and drag measurements. |
| 17. Signal flow | OSC 1–3, noise and EXT enter the mixer. The ladder has a single filter station, then Loudness VCA and MAIN OUTPUT gain/power fade. The voice's feedback tap returns to EXT before main gain. Only standalone with FX enabled adds the four-slot chain after MAIN, on the way to the device. |
| 18. Completeness | Textual census and vector mapping checked. Live Rust test, scene, native render and interaction gates pending. |

## Repeat the source stage

`bash design/concept/replay.sh <new-folder-outside-worktree> <locked-plugin-kit-materials-src-lib.rs>` draws, measures and verifies the outputs. It uses Python with pycairo, fontconfig, librsvg and ImageMagick. Get the glyph source from plugin-kit's pinned `91faf69ae98045b9c1d3b4846c7831262353be98:crates/plugin-kit-materials/src/lib.rs`. Keep the artifact on Legion or copy it to a mounted lab share. In the output directory, use `sha256sum -c SHA256SUMS`.

Later, on the allocated build host, run `cargo test -p ca72-plugin --test bathysphere_manifest -- --nocapture`. For the negative case, place `controls = []` in an external scratch TOML and run the same command with `CA72_3D_MANIFEST` set to that file. Expect a failure listing missing IDs. The source drawing keeps the official defaults. A later skin pack can supply its candidate arrangement via `CA72_3D_PACK`. Run `cargo test -p ca72-panel` and `cargo clippy -p ca72-panel -p ca72-plugin --all-targets` at the appropriate gate. No Cargo, builds, Blender, native UI or independent critique was run in this assignment.
