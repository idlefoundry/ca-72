# Grid Mimic Board draft handoff

**CA-72 · themed preview · Grid Mimic Board**
Branch `ui3d/ca-72/themed-grid-mimic-board`. Source base `a561a27e135c699823a4360534b3fca5af26348a`. The exact review commit is in the external evidence bundle’s `review-commit.txt`.

The CPU-light assignment is complete. The package includes 36 vector proofs across 25 surfaces, with 450 manifest placements. It preserves 449 snapshot IDs, adds the source’s Audio & MIDI Refresh, and maps 155 distinct visible host parameter IDs. The parsed source has 158 parameter IDs including three documented exclusions. There are 311 placements without a host parameter. Coverage is a source-declaration and snapshot comparison. The manifest has zero unmatched, duplicate or unmapped entries against those inputs.

| Drawing | Size and purpose |
|---|---|
| [Default host](proofs/default-host.svg) | 1380×788, representative GLOBAL state |
| [Minimum-width host](proofs/compact-host.svg) | 860×491, same state and proportional geometry |
| [Folded host](proofs/collapsed-host.svg) | 1380×462, collapsed lower bay |
| [3840-wide elevation](proofs/layout-3840.svg) | 3840×2193 vector coordinates, for print/layout reference |
| [Default hit boxes](proofs/default-hit-boxes.svg) | Face/rail/global/wheels placement overlay |
| [Standalone](proofs/standalone.svg), [Audio & MIDI](proofs/standalone_settings.svg) | Local tempo, TYPING, MIDI, PANIC, FX rail and independent Refresh |
| [Static plate](proofs/static-plate-default.svg), [part transitions](proofs/parts-and-states.svg), [live routing](proofs/routing-active.svg) | Separation of fixed paint and runtime overlays, representative state geometry |
| [All surfaces](surfaces.md), [manifest](controls.toml), [rectangle comparison](placement-comparison.tsv) | Complete inventory including data-driven menus, original snapshot vs. source override vs. proposal |

Two-dimensional PNGs were produced locally with librsvg and inspected at actual default and minimum widths. The 3840-wide SVG is a vector layout proof. Native 4K surface renders and the 4K ↔ default Cycles placement inspection are pending.

## Required verification

| Skill §1 | Draft result and remaining evidence |
|---|---|
| 1. Completeness | Snapshot and source declarations compared, including all 117 panel IDs. Rust, Blender scene and interaction replay pending. |
| 2. Surface and state scope | All 25 surface classes have proofs and state entries. Rest of the native state atlas, repeated menus and runtime behavior pending. |
| 3. Native renders | Native 4K surfaces and 1:1 crops pending. |
| 4. Visual checks | Draft evidence below. Render-based review pending. |
| 5. Tests | Draft scripts and rustfmt executed. Cargo tests, pack check and Clippy pending under the CPU-light assignment. |
| 6. Git | Brief committed before drawings. Draft frozen on the exact theme ref. |
| 7. Independent critic | Concept and full-build verdicts pending. The orchestrator owns reviewer assignment. |
| 8. Report | This is the CPU-pass handoff. Attach native screenshots and critic verdicts to the later report. |

| Skill §4 | Verified in this pass | Pending |
|---|---|---|
| Source | [Declaration and snapshot replay](evidence/source-replay.txt), source overrides for Refresh, rail and modal dimensions | Rust `Params::param_map()` and arrangement replay, intentionally empty test then populated test |
| Scene | Unique planned manifest element names and nonempty state metadata from the snapshot plus Refresh | Blender named objects and state sprites, export fails loudly on missing parts |
| Render | [Vector replay](evidence/vector-check.txt) checks 450 IDs in drawings, fixed plate chrome and both rails. Boxes are in bounds at full size, and the default-root key shapes are disjoint. | Native compositor position/visible pixels/overlap checks, all keys at alternate roots, modal scope and hit precedence |
| Interaction | Refresh pointer geometry and Enter action traced to the same source call | Actual mouse/keyboard activation of every hit target, including selector drags below one step and refresh errors |

| Skill §6 | Draft result or subsequent proof |
|---|---|
| 1. Materials | [Recipes](materials.md) specify low-lustre enamel/phenolic, nickel and glass. Cycles close-ups pending. |
| 2. References | [Four references](references.md) anchor diagram grammar, materials and parts. Same-scale rendered comparison pending. |
| 3. Atlas alpha | Pending border-alpha scans and neighbour crops. |
| 4. Shadows | Caption placement checked in flat drawing. Cast-shadow legibility pending. |
| 5. Light/seams | Shared rig and grade specified. Seam luma, edge band and calibration checks pending. |
| 6. Static plate | Vector replay confirms no live mapped controls or amber live fill. [Routing proof](proofs/routing-active.svg) is separate. Native bake audit pending. |
| 7. Knobs/selectors | Representative positions drawn. Smooth inter-frame rotation and small-input detent replay pending. |
| 8. LEDs | Dark and energized study. Linear-light output and 0/22/55/100% crops pending. |
| 9. States | Pressed/released white key, black key and cap in the study, plus wheel/toggle on the elevation. Exhaustive physical travel and state coverage pending. |
| 10. Text | Fixed upper/rail frame print, 75 captions measured using the repository’s URW Gothic ink bounds. Minimum gap 0.59 cap heights, 5.08 px at stock size. Proofs read plugin-kit’s pinned dot glyph table and CA-72’s production seven-segment masks. Per-dynamic-caption 1 px centring and native-size readability pending. |
| 11. Proportion | Matching rails and preserved hit boxes checked in elevations. Render-based check pending. |
| 12. Stray geometry | Flat assembly specified, dormant PHONES has its own page. Mesh review pending. |
| 13. Native density | Vector layout proof only. Native export dimensions and sharpness pending. |
| 14. Lower panels | Full-height bay drawn with scoped LFO, 44-key bed and overlay examples. Actual pages and legibility pending. |
| 15. Linux host editor | Editor delivery is out of target for this preview. Preview still needs to demonstrate both host-context and standalone-context surfaces. |
| 16. Performance | Native dirty rects, idle cost and 4K drag benchmark pending. |
| 17. Signal flow | Solid feeders → mixer bus → filter → VCA → output, with the pre-main-output voice return and conditional standalone FX. [Trace and source anchors](materials.md#read-the-diagram). |
| 18. Completeness | 450 placements in SVGs, zero missing against the planning/source union. All four runtime gates pending. |

## Exact replay

Run in the review worktree. CPython 3.11+, Pillow, the read-only shared inputs and the Cargo.lock-pinned plugin-kit source are required. `rsvg-convert` is needed only for 2D PNG exports. The plugin-kit font lookup expects the pinned source in Cargo’s standard checkout directory.

```sh
(cd ~ && sha256sum -c plugin-ui-themes/inputs/overnight-checksums.sha256)
python design/grid_layout.py > /tmp/ca72-grid-source-replay.txt
PYTHONDONTWRITEBYTECODE=1 python design/grid_draw.py > /tmp/ca72-grid-captions.txt
PYTHONDONTWRITEBYTECODE=1 python design/check_proofs.py > /tmp/ca72-grid-vector-check.txt
cmp /tmp/ca72-grid-source-replay.txt design/evidence/source-replay.txt
cmp /tmp/ca72-grid-vector-check.txt design/evidence/vector-check.txt
git diff --exit-code
```

The Rust harness adapts the CA-72 inventory helper carried by the Memphis Terraces concept at `fc96ea0e0b686c0e8929827c43742296f7420cd6`, with a separate Refresh action and translated/elevated fixtures. It is opt-in during the draft. On a later leased build host, use a dedicated target directory. First expect a red run with a temporary empty manifest containing `[excluded]`. Then require a pass with the checked-in manifest. Keep both logs. No build ran in the current pass.

```sh
CA72_3D_PACK="$PWD/design/pack" CA72_3D_MANIFEST="$PWD/design/controls.toml" \
  cargo test -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo run -p ca72-panel --example check_pack -- "$PWD/design/pack"
cargo test -p ca72-panel
cargo clippy -p ca72-panel -p ca72-plugin --all-targets
```

The pack’s `layout.toml` preserves official control kinds and uses theme positions. Its `classic` base supplies the existing geometry reader. The prototype SVG and manifest are the paint and drawn proof for this pass. The next assignment needs to wire the theme data into the existing preview renderer, preserve source glyph logic, compare actual 4K/default placement, and freeze all the surface and source-replay evidence before the independent critic runs.

## Decision record

Stock dimensions, the lower overlay templates, and sample display values were chosen to make the drawing reviewable at familiar scales. The concept’s feedback path and meter are the distinct changes. A true ammeter appearance is proposed using the existing overload telemetry, with no new parameter. The source-compatible drawing pack keeps plugin behavior under the owner’s existing paths. Context overlay proofs represent placement templates and sample states. The independent critic owns the concept verdict once native evidence exists.
