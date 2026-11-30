# Verification and handoff

Design stage on `ui3d/ca-72/themed-clear-shell-99`, from `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. The first commit records the launch brief before the drawings. This assignment stops after CPU-only proof and source replay. Each local evidence freeze names its full commit in `review-commit.txt` and lists all files in `SHA256SUMS`.

Reproduce the drawings and comparison from the same commit with Python 3.11+, Pillow and the pinned plugin-kit bitmap source. The defaults use the supplied home-directory inputs and the Cargo cache for plugin-kit. The optional second and third arguments select a mirrored inputs directory and the pinned plugin-kit materials `src/lib.rs`.

```sh
bash design/replay.sh /path/to/new/evidence
cd /path/to/frozen/evidence
sha256sum -c SHA256SUMS
```

`source-replay.log` records parameter, panel and snapshot coverage. `placement-comparison.tsv` identifies every record's source, proposed bounds and projection at three widths. `drawing-replay.log` and the caption boxes TSVs record the static spacing tests. `source-input-verification.log`, `shared-input-verification.log` and `plugin-kit-font.sha256` pin read-only inputs. `surfaces.md` maps the proof filenames to every editor surface. The source raster path uses URW Gothic and the recorded seven-segment and dot-matrix source maps.

## §1 and §4

| Gate | Evidence from this pass | Remaining verification |
| --- | --- | --- |
| §1.1 / §4.1–4.2 | 158 Rust parameter declarations, 155 mapped, 3 excluded, 117 panel declarations. A 449-entry snapshot plus the exact standalone Refresh action yields 450 mappings. No missing, duplicate, extra or unmapped ID relative to those inputs. | Walk live `Params::param_map()` and all live editor targets. Reconcile scene mappings with canonical hit masks for selectors, dynamic lists and layered states. |
| §4.3 source | The draft source audit fails on ID, binding, state or rectangle drift. Official upper centres and snapshot rectangles are compared by ID. | Implement and run the Rust test described in `source-comparison.md`, including the empty-manifest failure and a missing Refresh regression. |
| §4.3 scene | Unique element names and state lists in `controls.toml`. | Tie each manifest row to an actual scene object or procedural compositor element. Fail export on missing elements or states. |
| §4.3 render and interaction | Drawn bounds and stock-size spacing. | Hit-test centers, visible pixels versus plate, effective geometry and every input path in the real preview. |
| §1.2 | Proofs for the surfaces in `surfaces.md` and representative active states. | Render all states, settings and conditional branches at each supported viewport with the real compositor. |
| §1.3–1.4 | 3,840-wide drawing, stock and compact counterparts, same-coordinate ladder crops, named evidence for §6 below. | Native 4K plates and state crops, then checklist from actual rendered frames. |
| §1.5 | CPU replay and checksum checks. | Panel/plug-in tests, live completeness and clippy. |
| §1.6 | Theme-only branch, brief and drawing commits. | Commit and push each later frozen review on the same theme ref. |
| §1.7–1.8 | This draft report and handoff. | Concept critic after native concept proof and compiled source check. Full-build critic on the final commit. Attach both verdicts and rendered evidence to the final report. |

## §6

| # | Item | Draft evidence and pending check |
| --- | --- | --- |
| 1 | Materials | Material recipes and part drawings. Confirm actual transmission, roughness and satin response with same-rig crops. |
| 2 | References | The four mood references in the brief guide shell, ribs, inset and colour. Compare the concept hero against them at like size. |
| 3 | Sprite boundaries | Export requirement specified. Verify four zero-alpha borders and no shadow veil on actual atlases. |
| 4 | Shadow and print | Stock drawing captions are spaced. Measure contrast under physical parts and between ribs in renders. |
| 5 | Light and seams | Existing shared world rig specified. Sample both sides of each seam and calibrate against the actual plate. |
| 6 | Plate isolation | Static plate contains fixed marks and openings. Live example uses a distinct routing layer and state drawings. Check exported plates for baked state. |
| 7 | Pots and selectors | Manifest includes stock detents and interpolation requirements. Test continuous turns and all input paths on the preview. |
| 8 | Lamp intensity | Four reference intensities and dark bezels in the quality study. Compare the actual linear-light implementation. |
| 9 | State coverage | Manifest lists each enum choice and representative studies include hinge motion. Export all actual states and compare travel. |
| 10 | Caption fit and glyphs | 99 stock static captions, 1.22× minimum gap in cap heights, 1.00× compact, 1.27× at 3,840. Check final rendered aperture-centering within 1 px, source glyph geometry and conditional legends. |
| 11 | Proportions | Symmetric trim, rail, wheels, and independent bounds in the stock proof. Inspect actual parts at stock size. |
| 12 | Extra geometry | Insets drawn as ink boundaries, ribs at shell wall. Verify actual geometry in the render and scene. |
| 13 | Native pixels | 3,840 × 2,193 draft drawing uses the stock aspect. Native Cycles render pending. |
| 14 | Lower bay | Full-height lower pages and a closed view retain the stock aspect and keybed. Inspect 4K lower pages and stock-width controls. |
| 15 | Real hosts | Preview target. The hosted and standalone variants are drawn. Host editor capture applies if delivery switches to editor. |
| 16 | Idle/drag performance | Reuse compositor dirty rects and damaged presents. Measure at 4K after implementation. |
| 17 | Flow | Oscillator lanes, mixer with noise/external feeds, ladder, VCA and output. Separate voice feedback and example LFO assignment. Verify trace from full native proof at default size. |
| 18 | Completeness | CPU source and snapshot audit green for its inputs. Compiled and preview checks pending. |

## Next-stage commands

After the orchestrator assigns the native concept phase, reuse `tools/panel-3d/studio_rig.py`, the exporter and `crates/ca72-panel/examples/render_full_3d.rs`. Stage the exact-commit pack and output paths outside the checkout. Use one GPU batch under the assigned lease. Keep the native plate, default-size view, all surface proofs and replay logs in the new exact-commit checksums.

```sh
# Run after the preview layout and completeness harness are wired in.
cargo run -p ca72-panel --example check_pack -- /path/to/theme-skin-pack
CA72_3D_PACK=/path/to/theme-skin-pack CA72_3D_MANIFEST="$PWD/design/controls.toml" \
  cargo test -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test -p ca72-panel
cargo clippy -p ca72-panel -p ca72-plugin --all-targets -- -D warnings
cargo run --release -p ca72-panel --example render_full_3d -- \
  /path/to/upper-pack /path/to/lower-build /path/to/native-proof
```

The draft is neither a native render nor a critic submission. The orchestrator owns the next assignment and critic launch.
