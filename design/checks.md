# Whiplash concept draft handoff

CA-72 themed preview, all source surfaces. The branch is
`ui3d/ca-72/themed-whiplash-art-nouveau`. The committed SVGs are drafting evidence for
the orchestrator. Modal and browser data is illustrative. A separate [upper static
plate](proofs/upper-static-plate.svg) keeps the upper material and engraving geometry
apart from the neutral hardware and live overlay examples.

## Read and reproduce

1. Read the [brief](brief.md), [surface inventory](surfaces.md), [signal and source
   comparison](source-comparison.md), and [materials](materials.md). The [SVG proof
   folder](proofs/) contains annotated page, default and compact drawings, plus
   the 3840-wide vector counterpart, real-context overlays, parts and gated fixtures.
2. Run the source and layout replay from the theme worktree on the draft Mac. It uses
   Python 3.11+, Pillow and the Mac Helvetica and Times font files. Specify the cached
   pinned plugin-kit checkout from Cargo.lock. The output can go in a fresh temp directory.

   ```sh
   kit="$HOME/.cargo/git/checkouts/plugin-kit-18c194b6c1504a54/91faf69/crates/plugin-kit-materials/src/lib.rs"
   proof_dir=$(mktemp -d -t whiplash-vector)
   python3 design/draw_whiplash.py "$HOME/plugin-ui-themes/inputs/inventories/ca-72.toml" "$kit" "$proof_dir"
   ```

3. Consult the [source replay log](proofs/source-replay.log), [drawing verification log](proofs/drawing-verification.log)
   and [input verification log](proofs/input-verification.log). The pinned
   plugin-kit dependency is `91faf69ae98045b9c1d3b4846c7831262353be98`. SHA-256
   evidence for the pushed commit lives in the external, commit-named package.

## §1 status

| Item | Verified in this pass | Pending for completion |
|---|---|---|
| 1. Controls | Static replay resolved 158 host field IDs into 155 mapped and three source-hidden IDs. All 117 Rust panel-table entries were represented in the source-readable snapshot comparison. The snapshot has 449 unique placement and element names, including 310 without a host binding. | Live source and manifest equality test, Blender export check, render/hit check and interaction. |
| 2. Surfaces and states | Surface index from source draw/hit branches and 25 snapshot categories. SVGs show representative page, drawer, menu and status variants, including key travel and conditional fixtures. | Render and operate each state. |
| 3. 4K and crops | Matched SVG geometry at 1380 and 3840 widths, plus distinct compact composition. | Inspect actual native 3840-wide renders side by side with default-size counterparts. Capture 1:1 crops. |
| 4. Visual checklist | See draft observations below. | Judge the full checklist from native frames. |
| 5. Tests | Python source replay, XML and deterministic-output checks under the Mac group lease. | Panel crate tests, required completeness test and touched-crate Clippy. Host and bundle tests apply if the target changes to editor. |
| 6. Own branch | Brief committed before drawing. Branch and evidence verified by exact SHA in the external receipt. | Subsequent implementation and review commits. |
| 7. Critics | Orchestrator receives the evidence at this stage boundary. | Independent concept PASS after hero render and the live completeness output, then independent full-build PASS on its review commit. |
| 8. Reporting | This handoff, page index and checksums. | Attach 4K renders, crops and independent PASS reports to the final acceptance report. |

## §4 completeness gate

Static Rust comparison covered source-declared identifiers, explicit nested LFO
prefixes, and the panel table's constructors and indexed entries. `bypass` is host
bypass, `filter_mode` is legacy host compatibility behind the visible
`filter_shape` selector, and `lock` is circuit lock exposed through automation
and presets. All three exclusions come from the synced snapshot.

The runtime completeness test is required and pending. Implement it beside the existing
`Arrangement::read` / `a_layout_places_every_control_once_and_only_the_panels`,
`every_control_operates_a_parameter` and `every_control_is_found_at_its_centre`
checks. Compare the themed manifest with `Params::param_map()`, the panel table and
the editor's non-param surfaces. Report missing/extra/duplicates by ID. Each manifest
element and listed state must resolve to scene and export names. Verify face containment,
correct center hits and pixel differences using the actual compositor. Exercise every
user action, including small selector drags, live values and page-dependent availability.
Keyboard corner overlaps are handled by the source's shaped white keys and black-key
priority. Overlays have their own priority and clip regions.

## §6 draft review

“Pending” requires native evidence. SVG placement evidence supports only the experiment
described in each row.

| Item | Draft evidence | Status |
|---|---|---|
| 1. Material realism | Walnut, recessed bronze and opal material recipes plus flat part study. | Pending Cycles material inspection. |
| 2. Same-scale comparison | Official and Whiplash seats share one drawing scale. Five historical objects document the construction and lettering sources. | Pending part-by-part review from the actual renders. |
| 3. Atlas alpha | Plan reuses directional shadow cleanup. | Pending all-border alpha and neighbour crops. |
| 4. Caption shadows | Print positions and caption spacing checked in vector space. | Pending shadow and engraving crops. |
| 5. Rig continuity | One rig, world origin and grade specified. | Pending seam luma and edge checks over all plates. |
| 6. Static versus live | Upper plate drawing holds engraving and unlit material, with independent routing, display and fixture studies. | Pending native static plate audit. |
| 7. Rotation and detents | Source detents, position tables and existing bicubic blend traced. | Pending frame blend, selector legends and input tests. |
| 8. Lamps | Dark and lit opal lens sketches and a brightness recipe. | Pending actual 0/22/55/100% proof in linear light. |
| 9. Travel and states | Released and depressed light/dark key and rocker drawings. | Pending 3D hinge travel, state atlas and interaction evidence. |
| 10. Text placement | Bounding boxes from Mac font metrics. Default and compact share a 0.58 cap-height minimum among measured captions. Source dots and segment tables appear in live examples. | Pending native scale legibility, final legends and 1-pixel centering check. |
| 11. Proportions | Equal side cheeks and stock rail hit pitch, with source-sized upper reservations and compact grip. | Pending same-scale native crops and exact hit shape replay. |
| 12. Stray geometry | Working geometry calls for flush inlay and flush apertures. | Pending mesh and render inspection. |
| 13. Native density | 3840-wide SVG repeats the default coordinates. | Pending native 4K pack and mip/print audit. |
| 14. Lower bay space | Full stock-height vector bay and separate lower proofs. | Pending native review on each page. |
| 15. Linux editor host | Dedicated preview target. | N/A for preview. |
| 16. Performance | Existing dirty path identified for reuse. | Pending idle and 4K drag timing. |
| 17. Audio trace | Bronze stem follows sources → mixer → filter → amp → main output. Standalone FX comes after that output path. | Verified in source and vector placement. Independent concept and full-build traces pending. |
| 18. Completeness | Static counts above. | Pending live §4 evidence. |

The Mac lease covered CPU-light source work and vector drawings. Native rendering, GUI,
Cargo builds/tests, signing, release and critic dispatch sit outside this assignment.
The orchestrator assigns the next stage.
