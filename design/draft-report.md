# Deco Waterfall Radio source and drawing draft

The CA-72 themed preview uses a stock-width cabinet with a central tombstone,
bookmatched burl walnut, stepped chrome, honey and oxblood cast-phenolic parts and a
gold fan around the cutoff dial. The brief was committed first, at `16f95673d4cda13542c8c7c2af3c3a2d1bd3b3be`.
The source base is `a561a27e135c699823a4360534b3fca5af26348a` on `origin/main`.

## Review files

- [Design brief and period references](brief.md)
- [Surface inventory](surfaces.md), [control placements](controls.toml),
  [stock/snapshot/Deco comparison](upper-placement.tsv), [arrangement pack](pack/layout.toml)
- [Stock width elevation](drawings/default.svg), [compact](drawings/compact.svg),
  [plugin rail](drawings/rail.svg), [standalone and FX rail](drawings/standalone.svg)
- [Preset drawer](drawings/overlay-presets.svg), [FX chooser](drawings/overlay-fx-browser.svg),
  [settings](drawings/overlay-settings.svg), [state studies](drawings/parts-and-states.svg)
- [Physical recipes](materials.md), [recipe parameters](materials.toml),
  [draft verification log](draft-checks.txt), [proof checksums](draft-checksums.sha256)

The signal trace starts with the oscillator bank, noise and the external input at the
mixer. The gold line rises to the ladder filter at the crown, crosses toward the loudness
contour and VCA, and goes to the main output. A-440 is supplied at the voice output.
The dotted feedback return taps the voice output before effects and rejoins at the
external-input preamp. FX is a post-synth branch in the standalone. This sequence is
grounded in `crates/ca72/src/light.rs` (voice sample path),
`crates/ca72/src/voice.rs` (feedback) and `crates/ca72-plugin/src/lib.rs` (FX processing).

## Verified for the draft

The pinned planning snapshot has 449 unique placements, 155 unique mapped parameter
IDs and 310 non-parameter rows. The proposed mapping has zero missing, duplicate,
extra or unmapped entries **against that snapshot**. It preserves the ID, parameter
bindings, states, surface, type and role across all 449. The 48 official upper
controls matched the snapshot's upper inventory once the five fixture IDs were added.
The source comparison records their actual stock centres rather than reading stock
geometry from the snapshot. The SVG checks confirmed the 44-key source topology,
layer sizes and consistent placement at 1380 px, the projected fit at 1204 px
(1920 × 1080 usable screen) and the 860 px minimum. The upper and rail captions in the
expanded drawing have a minimum measured ink-to-ink gap of 0.77 times the shorter ink
height, using the bundled URW Gothic Demi. Native pixels and lower/overlay typography
still need visual verification. The vector cabinet is taller than the stock face and
keeps the lower bay's original depth. The geometry-only settings menu is an expanded
two-column example. The source will determine wrapping from the active state and window.

The drafting pass was CPU-light under shared Omarchy lease `3ea4dfc7b4`. It used source
reads, Pillow font metrics and SVG generation. The generator reads the synced inventory
and the printable ASCII dot masks from the locked plugin-kit materials source. The
separate state study also uses the seven-segment dimensions and skew from
`strip/worn.rs`. All 17 SVGs and the static source comparison log are checksummed.
No build, test binary, native scene, GUI, render, or critic run was executed.

## Completion gates

| Skill gate | Draft evidence | Pending |
| --- | --- | --- |
| §1.1 and §4.1–4.3, completeness | Snapshot and official upper IDs match. The reused live inventory test is staged against the proposed skin pack. Static bounds and upper separation pass | Run the empty-manifest failure and the live `Ca72Params::param_map()`/panel replay. Compare live IDs, parameter states, and geometry. Check scene objects, exported states, pixels, hit centres and interaction |
| §1.2, surfaces and states | All 25 manifest groups are mapped in the surface register. Bay and representative overlay geometries are drafted | Native combinations, remaining overlay proofs, all control states and dynamic fixtures |
| §1.3, imagery | Scalable SVG drawings are checked in | Actual native 4K and default-size images, side-by-side comparison and 1:1 parts crops |
| §1.4 and §6, appearance | Table below | Render-based verdict per item |
| §1.5, tests | Rust formatting and static source checks | Rust completeness test, panel tests and Clippy. Host builds are outside the preview target |
| §1.6, branch | Brief and draft committed to the isolated theme branch | Freeze a later concept review commit with the actual rendered evidence |
| §1.7, independent critic | Orchestrator handoff after evidence freeze | Independent concept PASS before full build, then an independent full-build PASS |
| §1.8, final report | This is the design draft report | Attach native images, crops and the independent verdicts in the final report |

| §6 item | Draft evidence and remaining verification |
| --- | --- |
| 1, materials | Physical recipe. Verify under the shared rig and grade |
| 2, reference comparison | Five references and original forms documented. Compare native parts at matching scale |
| 3, atlas borders | Check alpha and overlap after shadow calibration |
| 4, shadows and text | Ink bounds checked for the elevations' upper and rail captions. Verify actual shadow clearances on every surface |
| 5, light and seams | Shared rig specified. Measure rendered luma continuity and edge framing |
| 6, static/dynamic layers | Drawings keep live values, indicators and selection in separate studies. Inspect the exported static plate |
| 7, rotation/detents | States mapped. Verify smooth continuous motion, exact snap and small gestures |
| 8, lamp drive | Linear-light recipe. Verify a 0/22/55/100% study |
| 9, states and travel | Key hinge direction drawn. Verify every cycling state and real travel |
| 10, text | Upper and rail SVG ink metrics pass. Verify source glyphs and actual 4K/default placement, including lower and overlays |
| 11, proportions | Symmetric cabinet and stock rail spacing drafted. Verify native readability and fit |
| 12, geometry | Recessed trim intent. Inspect the actual scene for unwanted raised geometry |
| 13, pixel density | Native width and texture targets specified. Check the actual 4K exports |
| 14, lower bay | Full stock bay retained. Verify each page and popover at the native fitted sizes |
| 15, host editor | N/A for the preview target |
| 16, performance | Reuse of the dirty-rect compositor specified. Verify idle and motion |
| 17, routing | Static DSP trace documented above. Independent reading from the native concept pending |
| 18, completeness | Planning check passes. Live source, scene, render and interaction pending |

## Reproduction

```sh
python3 design/draw.py \
  ~/plugin-ui-themes/inputs/inventories/ca-72.toml \
  ~/.cargo/git/checkouts/plugin-kit-18c194b6c1504a54/91faf69/crates/plugin-kit-materials/src/lib.rs
sha256sum -c design/draft-checksums.sha256
```

The second path points to the materials crate from plugin-kit
`91faf69ae98045b9c1d3b4846c7831262353be98` in CA-72's Cargo.lock. Equivalent checkouts
can pass the same file. The script expects Python 3.11+ and Pillow.

At the next authorized stage, pick a fleet host and use an isolated Cargo target. The
test adapter is reused from the Flight Director source gate at
`47f8530ace39834436982c69c528ba7a01769317`. Its arrangement check translates from
fixed panel-foot coordinates to the Deco cabinet top. These commands are pending.

```sh
CA72_3D_MANIFEST=/dev/null cargo test -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo run -p ca72-panel --example check_pack -- design/pack
```

The first command should fail and print missing IDs. At the actual concept freeze, hash
the replay logs, each rendered surface proof and the final layout, and identify the
exact review commit. The orchestrator dispatches the independent concept critic.
