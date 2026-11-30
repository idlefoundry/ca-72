# CPU-light draft handoff

This pass produced an original themed CA-72 preview design, source comparison, placement
studies and reusable fabrication recipes. It used the Mac's shared group lease `8f2cffd47a`
for source and vector drawing only. The lease also covers two other drafts. At entry
the host had a 6.43/3.40/3.30 load average and 19 GiB free. The package checks ran
from the home directory because the checksum paths are relative to it.

## Draft evidence and replay

1. Match the canonical line in both `themes-50.md` and `theme-entries.md` after
   verifying the synchronized inputs from the home directory.
2. Replay the source-to-SVG script from the theme worktree. Use Python 3.11+ with
   FontTools available and the source of the locked plugin-kit revision present.
   The checker reads the official layout and hosted/FX rail definitions from the
   checkout. It parses 95 ASCII glyphs and uses the source hollow star and
   seven-segment definitions. The checked log and 48 individual SVGs are indexed
   alongside their exact-commit archive checksums.
3. Confirm that the regenerated SVGs, placement TSV and source log match the
   committed files byte for byte. The proof geometry is separate from the planned
   runtime manifest and test.

```sh
(cd ~ && shasum -a 256 -c plugin-ui-themes/inputs/overnight-checksums.sha256)
rg -n -F '13. **Eastern Bloc Lab Instrument**' ~/plugin-ui-themes/inputs/{themes-50,theme-entries}.md
proof_replay_dir=$(mktemp -d)
python3 design/draw-proofs.py \
  --inventory ~/plugin-ui-themes/inputs/inventories/ca-72.toml \
  --glyph-source ~/.cargo/git/checkouts/plugin-kit-*/91faf69/crates/plugin-kit-materials/src/lib.rs \
  --output "$proof_replay_dir" > "$proof_replay_dir/source-replay.log"
for proof in "$proof_replay_dir"/*; do
  cmp "$proof" "design/proofs/${proof##*/}" || exit 1
done
```

Input checks and the canonical line are captured in [package log](proofs/synchronized-inputs.log)
and [canonical entry](proofs/canonical-entry.log). The [source replay](proofs/source-replay.log)
and [placement table](proofs/upper-placement.tsv) establish 53 source-matched upper IDs,
with no missing, extra or duplicate IDs and no positive-area overlap of the proposed
core envelopes. The synchronized snapshot records 449 unique planning placements
across 25 groups. The vector-default and 3840-wide geometry compared equal. Minimum
measured neighboring outline-caption gap was 0.60 cap height across the vector set.
Dot-matrix and seven-segment example values are separately layered. Text readability,
pixels, hit interaction and runtime selector marks still need direct verification.

## §1 and §4 gate state

| §1 | At this commit |
| --- | --- |
| 1. Every control | Static upper inventory checked. Live §4 source, scene/export, rendered-pixel, hit-test and interaction checks pending. |
| 2. Every surface | Source inventory and placement examples in [surfaces](surfaces.md). Complete native surfaces and every state are pending. |
| 3. Native 4K and crops | Pending. The 3840-wide file is vector geometry. No native hero or 1:1 material crops exist for this theme yet. |
| 4. §6 checklist | Drawing evidence and remaining checks listed below. |
| 5. Tests | Pending. The scoped pass did not run Cargo builds, tests, Clippy, native render or GUI. |
| 6. Commit and push | Exact draft commit and remote ref are recorded in the evidence archive. |
| 7. Independent critic | Pending at both gates. The orchestrator dispatches the concept critic after the authorized concept assets and live output exist. |
| 8. Final preview report | This handoff covers the source-and-drawing pass. Full preview report and native proof bundle are pending. |

The required §4 source test should reuse the panel's `Arrangement::read` invariant
(`a_layout_places_every_control_once_and_only_the_panels`) and center/legend tests
(`every_control_is_found_at_its_centre`, `a_legend_is_found_where_it_is_printed`).
The plugin-side test should walk `Ca72Params::default().param_map()` and map through
the editor alongside the existing `every_control_operates_a_parameter` pattern.
Reconcile the 117-entry source `CONTROLS` and the non-parameter controls derived
from the draw and hit branches. Carry these three planning exclusions only after
reviewing the live mapping:

- `bypass` is host bypass. The front has the separate POWER control.
- `filter_mode` is the legacy host compatibility param. The similarly named panel
  element reads `filter_shape` and clears the older override through the adapter.
- `lock` is the legacy circuit-lock host param with no editor hit. The FX LOCK key
  operates the effect chain's distinct preset behavior.

Complete the theme manifest with parameter IDs, scene/sprite IDs, anchors/hit areas
and all visible states. Exercise the initially missing mapping and verify that the new
check detects it. Then run `cargo run -p ca72-panel --example check_pack -- <pack>`
on the pack, the theme-specific test, panel tests and Clippy. Named Blender elements
and atlas frames must match the manifest. Render composite-vs-bare center pixels
and test compositor hits and gestures in all visible layers, including hosted vs
FX rail, dynamic rows and small detent drags. Capture stdout for the exact commit.
These are future check names and commands, with the new test and pack entry point
still to be implemented.

## §6 checks

| §6 | Draft evidence | Gate remaining |
| --- | --- | --- |
| 1. Materials | Physical recipes and reference sources. | Same-rig shader and part crops. |
| 2. Reference comparison | Four source references, part choices documented. | Same-scale physical comparison, by part. |
| 3. Sprites | Export criteria in recipes and skills. | Four zero-alpha edges and overlap/shadow inspection. |
| 4. Shadows | Caption outlines clear in SVG. | Read actual crops under each shadow. |
| 5. Light and seams | One world rig and phase specified. | Sample luma across all plate joins; inspect calibration borders. |
| 6. Static layers | Neutral SVG blank glass, no active selections or cables. | Audit real albedo/PBR maps and rendered blank face. |
| 7. Knobs and detents | Knob family and source positions documented. | Rotation strip, fixed shadow and fine gesture proof. |
| 8. Lamps | Dark lens and glazing, linear-light recipe. | 0/22/55/100% strip and bezel check. |
| 9. States | Vector examples for released/depressed white and black keys and pushed buttons. | Physical key travel, all detents, switch states and motion. |
| 10. Text | Glyph-box centering and half-cap spacing tested in SVG; source display masks sampled. | Actual 4K center tolerance and stock/minimum-width legibility. |
| 11. Proportions | Even rails, stock-width proof and source rail dimensions. | Inspect actual bevel/trim and control crops. |
| 12. Geometry | Flush mounts and clear paths specified. | Inspect physical render and fixtures. |
| 13. Native 4K | Paired vectors with equal layout. | Inspect actual native 4K hero and default-size render at matched placement before critic freeze. |
| 14. Lower surfaces | Dedicated right bay, persistent left side and correctly layered overlays. | Live panel sizes and overlay fit at all supported widths. |
| 15. Editor/host | Preview target. | N/A for the editor-only real-host gate. |
| 16. Performance | Reuse dirty renderer and patched presentation. | Measure idle and drag at full resolution. |
| 17. Signal flow | Reviewed source path and continuous printed route. | Independent reading of the native render. |
| 18. Completeness | 53 upper positions checked statically. | Full §4 proof with runtime and parameter counts. |

The synchronized handoff contains one checksum per surface study and replay log;
the final visual gate will need the corresponding native images and runtime
reports. The Mac group assignment ends here before any rendering or critic dispatch.
