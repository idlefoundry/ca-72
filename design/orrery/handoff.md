# Brass Orrery · Legion source and drawing handoff

The themed preview uses the approved Pneumatic Works layout lineage and parts. It retains all 453 entries from the independently replayed stock list, including 155 exposed parameter IDs and 314 parameter-free placements. Three host or legacy exclusions retain their original reasons. Upper controls follow the Brass Orrery coordinates and retain the base hit extents. Capture and review are organized by all 25 canonical surfaces.

## Replay the source and drawings

Use the exact Brass Orrery commit recorded in `evidence-commit.txt`. The proof folder is under `/mnt/lab/artifacts/ca-72/brass-orrery/legion-source/` and on Omarchy under the equivalent `/mnt/lab-ca72` export. Each commit's own folder contains `SHA256SUMS`.

```sh
export PYTHONDONTWRITEBYTECODE=1
nice python design/orrery/replay.py
bash design/orrery/source-audit.sh
bash design/orrery/live-replay.sh "$checker" "$out/checks"
# Use a Python environment with fontTools and Pillow. Supply the proof folder's
# native-art, native-dialog and source-layout as inputs to a fresh scratch directory.
nice python design/orrery/draw.py "$out"
bash design/orrery/raster-check.sh "$out"
(cd "$evidence" && sha256sum -c SHA256SUMS)
```

- `4k/` and `default/` contain matched SVG/PNG pairs for expanded and compact states, lower pages, representative drawers and popups, and studies. The full source aspect draws at 3840×2193 and 1380×788. See `checks/surface-coverage.tsv` for the source-to-plate map.
- `crops/` holds native-scale vector raster crops, released/depressed key studies and the same-scale lower bay and overlay comparison. The visual proof uses a fixed viewBox across both resolutions.
- `checks/legend-geometry.tsv` carries the upper legend and waveform/filter sign ink bounds and centring results. The audit compares the stepped, continuous and timed versions. `checks/input-routes.log` records CA-72 and CA-74 source lines and revisions. `checks/source-replay.log` and `checks/drawing-replay.log` record the exact source-stage checkout and proof commands. The `live-*.log` files record the expected empty-manifest failure, live stock replay and successful live theme replay.
- The borrowed CA-72 source glyphs and dialogs were retrieved from the approved base's artifact folder, checked against its signed-off evidence list, and stored as evidence inputs. The translated ULTRA note matches the moved opening. The Output Device menu has two page studies using source geometry and sample names. These are raster and vector concept proofs. The prebuilt inventory executable exercises `Params::param_map()`, the pack loader and Rust hit tests using the committed Brass Orrery files. It came from the base build whose Rust files are byte-identical to this revision. Source input dispatch is audited statically. No editor window was opened.

## Omarchy native concept assignment

Read the Brass Orrery brief, materials, surface list and input audit. The inherited Pneumatic Works scene/plate scripts are recipes. Reuse their parts, but drive the new scene with the Brass Orrery arrangement and art. Use one world-coordinate rig and the base's `#AE904D` satin brass. Keep live states in separate assets, retain PHONES and the two dormant left-controller sockets, and use the existing CA-72 glyph renderers. Produce native 4K and default-size counterparts and same-rig part and travel studies. Read the final raster proof at actual size before freezing the concept.

In a leased Omarchy worktree with an external Cargo target, run the existing live inventory test against the Brass Orrery pack. Use the inherited [native replay recipe](../concept/replay.md) for the empty-manifest failure, then the filled manifest, pack geometry, dialog and ULTRA interaction tests. Re-run stock dump in official-layout mode and compare to the independently verified snapshot. Review actual compositor hit priority at all selector legends and pages, including special cases for overlays. Any generated manifest difference should be reconciled and reverified before freezing. Test glyph placement and both compact variants at the actual editor scale. The base-built Rust checker accepted the proposed coordinates and clicked every upper control centre and selector legend through the arrangement in its source test. The Omarchy run should rebuild the test from the exact theme commit.

No concept critic verdict exists for Brass Orrery yet. Hand the exact candidate commit and native proof to the orchestrator for §12 concept review before beginning the full build. The later full build needs live source, scene/export, render-hit, interaction and performance evidence, plus a fresh independent verdict. The preview target makes an editor-mode Linux host capture in §6.15 inapplicable.

## Skill gate status

| Gate | Evidence at this handoff |
| --- | --- |
| §1.1 and §4.1–2, §4.3 source | Stock checksum, exact comparison of both Rust dumps against their manifests, empty-manifest rejection and three passing Rust inventory tests. The test loads the theme and checks upper hit centres and click-through selector legends. |
| §1.2–3 | All canonical surfaces have paired vector proofs. Conditional hardware and representative dialog states are shown. Omarchy still owns the native render and exhaustive state sweep. |
| §1.4 and §6 | See the review matrix below. Vector review is a placement check. |
| §1.5 | The prebuilt inventory suite passed. Panel crate tests and Clippy belong to the native stage. |
| §1.6 | The theme revision is on its dedicated branch. |
| §1.7–8 | Native concept evidence and both independent critic verdicts are pending. This handoff reports the Legion assignment. |

| §6 | Legion evidence and remaining native proof |
| --- | --- |
| 1. Materials | Checked the named base recipe and drawing swatches. Judge satin brass, steel, glass and velvet from native lighting. |
| 2. References | Compared circular aperture, orbit arms and annular scale against the brief references. Native same-scale comparisons remain due. |
| 3. Sprite borders | Atlas border and overlap verification awaits export. |
| 4. Shadow legibility | Reviewed type placement on both raster scales. Cast-shadow legibility needs Cycles. |
| 5. Shared light and seams | The plan uses the inherited shared rig. Native cross-seam luma measurement remains due. |
| 6. Static face | The separate face layer contains fixed geometry and ink. Lamp/QUALITY output, selected states and example readings are drawn separately. |
| 7. Knob and detent input | The Rust check hits every upper body centre and selector legend. Rotation blends, detent input and scroll need compositor checks. |
| 8. Lamps | Reviewed source POWER/OVERLOAD and QUALITY state routing. Verify actual linear-light rendering and spill. |
| 9. States and travel | Drawings include stepped, continuous, TIMED, three QUALITY states and released/depressed keys. Native state and hinge coverage remains due. |
| 10. Text | Checked the source waveform/filter paths and stock display samples. Measured 248 upper legend/glyph boxes per base view and audited neighbours across four states. Native caption/cap checking remains due. |
| 11. Proportions | Compared the 1380 and 3840 proofs and confirmed matching positions and symmetric outer trim. Native hardware silhouettes remain due. |
| 12. Stray geometry | Vector assembly uses a flush face, rings and seats. Inspect native geometry for unintended raised parts. |
| 13. Pixel density | Tested raster dimensions at 3840 px and 1380 px. Native 4K target and texture checks remain due. |
| 14. Lower clearance | Compared alternate lower panels and the overlay at matched pixel scale. The keybed retains source height and cutouts. Native fit remains due. |
| 15. Hosted editor | Inapplicable to the preview target. |
| 16. Performance | Runtime dirty-rect and native drag performance remain due. |
| 17. Signal route | Traced orbital oscillator feeds to mixer, inward to filter, then VCA, voice sum and main out, with a feedback return into the external input. Standalone FX follows the main out. |
| 18. Completeness | Rust source replay passed with 453 placements, 155 parameters, 314 parameter-free placements and zero missing, duplicate, extra or unmapped entries. Scene, render and interaction checks remain due. |
