# Zellige Courtyard concept handoff

This is the themed vector draft for the CA-72 preview. The orthographic elevations share one coordinate system and use a cedar frame, five discrete tile families, flush brass routings and stock display glyphs. The published theme commit and all generated proofs are tied together in the evidence manifest.

## Reproduce the evidence

Run from the exact theme worktree, with the two checked stock input files and their manifest in `~/plugin-ui-themes/inputs/inventories/`. `draw.py` reads the pinned materials crate from the existing Cargo Git object database. Set `PLUGIN_KIT_GIT_DIR` to a local plugin-kit Git object database if it lives elsewhere. Draws use `uv`, pinned FontTools and Pillow, and `rsvg-convert`. Always choose an output directory outside the checkout.

```sh
export PYTHONDONTWRITEBYTECODE=1
python design/replay.py
python design/replay.py --negative
python design/replay.py --empty     # Must fail with missing IDs.
python design/replay.py --highstead "$HOME/Projects/Code/ca-74"
nice -n 12 uv run --script design/draw.py "$out" --raster
(cd "$out" && sha256sum -c SHA256SUMS)
```

`controls.json` records source and drawing geometry, per-control state lists and the placement provenance. `legend-audit.csv` gives the outline bounds at drawing scale. Negative replay removes CUTOFF and checks the precise failure. Empty replay confirms that a blank manifest is rejected. All visible control families must occur in a drawing or a conditional study.

The source-derived helpers started from the earlier CA-72 Classroom Trainer proof at `6432dc9c031faafb0186f9c6df2632d0eb6a1261`. This keeps the numeric hit, glyph outline and per-page drawing checks consistent while changing the cabinet, controls, tile/strap routing, conditional fixtures, and audio overlays.

## §1 and §4 status

| Gate | Evidence and status |
|---|---|
| §1.1 / §4 source completeness | 158 field declarations replayed, three hidden exclusions, 155 assigned parameter IDs, 117 panel control IDs and 453 stock placement IDs. Missing/extra/duplicate checks passed for the Python replay. True Rust `Params::param_map()` and the native test remain open. |
| §1.2 scope | All 24 surface families mapped across the vector drawings. Some menu views are catalogues of exclusive contexts. Complete native state coverage remains open. |
| §1.3 images | Vector elevations rasterized at 3840 px plus default/compact and unscaled crop proofs. Native Cycles scene and art pack remain open. |
| §1.4 checklist | See the per-item status below. |
| §1.5 tests | Source, negative, outline/raster registration and geometry replay for this CPU-only assignment. Cargo panel tests and clippy await the later build stage. |
| §1.6 version control | Exact brief parentage and theme-only changes tracked in Git. The checksum folder records the exact reviewed hash. |
| §1.7 independent review | Orchestrator assignment. Concept and full-build PASS required. |
| §1.8 report | This handoff and the checksummed drawings cover this stage. Final build and critic reports await the gate. |
| §4 scene, render, interaction | Element names and states planned. Geometry checks verify source-sized physical target bounds and co-visible separation, including selector legend regions and keyboard polygons. The compositor hit/paint tests, modal priority replay, scene inventory and all native gestures are still open. |

## §6 visual status

| Item | Result on drawing evidence |
|---|---|
| 1. Materials | Palette, form and low-sheen intent illustrated. Physical material review still open. |
| 2. Craft references | Discrete cut tile, visible joints, separate legend fields and wood surround compared to the documented craft references. Same-scale material comparison awaits the rendered hero. |
| 3. Atlas shadows | Pending native atlas export and alpha-border check. |
| 4. Legibility in shadows | Draft uses restrained shading and separated ornament. Native shadow coverage still open. |
| 5. Unified rig | Shared gradient in world drawing space. Native seam luminance and grade checks pending. |
| 6. Live content off plate | Static upper proof omits control state, cable, lit quality and numeric sample layers. Native plate must prove the same. |
| 7. Knobs and detents | Source selector outlines and physical dial hit regions audited. Live movement and small-drag accumulation pending. |
| 8. Lamps | Unlit and three driven looks shown as drawings. Native linear-light and bezel preservation pending. |
| 9. States | Representative windows, analog fixtures and physical key travel studies. Native state matrix remains open. |
| 10. Text | Visible captions use deterministic outline placement and measured half-cap separation. Source glyph data comes from plugin-kit, the panel and FreeSerif. Native 4K caption and display centering remain open. |
| 11. Proportions | Same-scale compact/default/4K registration and matched cedar rails checked. |
| 12. Geometry | Vector elevation shows flush tiles/strap and clearance between co-visible targets. Scene geometry pending. |
| 13. Pixel density | Native-width 3840 vector raster, evaluated against direct default and compact rasters. 4K Cycles export pending. |
| 14. Lower pages | Full KEYS and each alternative lower panel share a tall, fixed viewport. |
| 15. Editor host | Preview target. |
| 16. Performance | Native dirty rectangles and live frame pacing pending. |
| 17. Signal flow | The visible brass line goes from oscillators to the mixer, ladder filter, loudness VCA and output. The controller band names added mixer inputs, reference tone and feedback. Standalone FX continuation sits in its own drawer. |
| 18. Completeness | Source and vector pass for the defined scope. Native completeness still open. |

Independent critic should receive this evidence package as a concept drawing handoff. It contains source/design checks and representative state proof. The native render and full-build requirements remain open. The shared Legion reservation belongs to the coordinator.
