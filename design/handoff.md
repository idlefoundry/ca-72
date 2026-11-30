# Atomic Utility ’58 Windows concept handoff

The themed CA-72 preview passed the Windows live source and stock layout gates. The brief supersedes `07567f2`. The design uses cream and teal enamel, fluted Bakelite controls, swept chrome with rivets, two needles and five amber stage pilots. The layout is 3108 by 1010 units at the upper face and 3108 by 1860 with the lower bay. The taller upper face adds 85 units while keeping the stock width. Panel center changes are confined to the unsigned draft skin pack. The stock pack uses deep teal behind the renderer’s fixed cream ink. The concept artwork and hero source use the brief’s dark ink on warm enamel.

## Review files and commands

- [Canonical brief and references](brief.md)
- [Expanded Global vector proof](layout.svg) and [compact vector proof](layout-compact.svg)
- [Surface and state ledger](surfaces.md)
- [Canonical placements](controls.toml) and [passive concept fixtures](preview-fixtures.toml)
- [Portable hero source](hero.py)
- [Unsigned skin pack](skin-pack/skin.toml)

The live source checker was brought over from Flight Director commits `2405f26` and `0296112`. It walks `Ca72Params::param_map()`, reconciles the editor inventory, checks upper centers through the selected pack and compares stock hit dimensions. The cabinet-local transform accounts for the taller panel. QUALITY keeps the extent of the visible toggle and its clickable positions.

The Windows run used lease `81e902f7f7` and two Cargo jobs. Logs and isolated target are under `%USERPROFILE%/plugin-ui-renders/ca-72/atomic-utility-58/concept-1`. Run from the theme worktree.

```powershell
$run = "$env:USERPROFILE\plugin-ui-renders\ca-72\atomic-utility-58\concept-1"
$env:CARGO_TARGET_DIR = "$run\target"
$env:CA72_3D_PACK = (Resolve-Path design/skin-pack).Path
$env:CA72_3D_MANIFEST = "$run\empty-manifest.toml"
cargo test -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
$env:CA72_3D_MANIFEST = (Resolve-Path design/controls.toml).Path
cargo test -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo run -j2 -p ca72-panel --example check_pack -- design/skin-pack --metrics --scale 0.444015444015444
python design/check-draft.py
```

| Log | Observed result |
| --- | --- |
| `empty-manifest.log` | Cargo exited 101 with all 449 canonical IDs missing. |
| `filled-manifest.log` | 449 canonical controls, 155 mapped host parameters and 310 non-parameter controls. Zero missing, duplicate, extra or unmapped. Exclusions are bypass, legacy filter mode and circuit lock. |
| `stock-check-pack-final.log` | Unsigned pack loads. No clipped print, out-of-bounds labels or missing glyphs reported. The marketplace declaration review is expected for this preview. |
| Python draft check | 449 canonical placements and seven passive fixtures. All 25 surfaces and compact generated and parsed as SVG. Checks include stock-size bounds and key envelope conventions. |

At 1380 logical px the smallest explicit pack label measures 10.7 px nominal in both lettering modes, compared with 6.7 px Standard and 7.5 px Large for stock. The smallest target stays 46.6 × 16.0 px. The three setup dial anchors moved up 32 design units for print clearance, including GLIDE’s LONG legend. The scan covers source glyphs, print bounds and target sizes. Visual legibility at the real preview size remains for the render host.

### Hero source for the orchestrator

```sh
python design/hero.py --parts "$HOME/plugin-ui-renders/shared/parts" \
  --output "$HOME/plugin-ui-renders/ca-72/atomic-utility-58/concept-1/cycles-hero.png" \
  --samples 24 --width 1920 --lit-stages 3
```

Use the Blender-enabled Python on the authorized render host and the shared rig from this checkout. The script covers the upper material study. It uses the shared metric GLBs, dark Bakelite, cream and teal enamel, machined chrome, mechanical meters and one static lamp snapshot in route order. The material study has provisional fixture geometry and display content. Only Python syntax was checked on Windows. The first omarchy study was rejected because cached part instances lost their anchors. The candidate generator uses parent-local transforms and checks evaluated root and mesh origins before rendering. The candidate render and runtime evidence remain pending.

## §1 and §4 status

| Requirement | Evidence |
| --- | --- |
| Canonical data and manifest | Live Rust inventory and static placement checks passed. Placement and behavior of dynamic rows remain preview checks. |
| Scene, render and interaction completeness | Pending. Manifest element names and states specify targets for the export. |
| Surfaces and control states | Layout proof generation checked for all manifest surfaces. Finished states, 4K panels and close-up crops are pending. |
| Visual report | See the evidence matrix below. |
| Tests and builds | Rust empty/filled inventory tests, skin-pack load and sizing, Python draft check, Rust formatting and Git whitespace checks ran. Full panel tests and Clippy remain pending. |
| Commit and push | Check the theme branch history. |
| Independent critic | Concept and full-build reviews pending. The concept gate still needs the orchestrator’s hero. |
| Final report | This document covers the Windows package. The full report depends on the render and critic evidence. |

## §6 visual evidence

| Item | Status |
| --- | --- |
| 1 Materials | Specified in the brief. Shader appearance awaits the hero. |
| 2 Reference comparison | Four mood sources linked in the brief. Same-scale comparison awaits the hero. |
| 3 Atlas edges | Pending atlas export and alpha scan. |
| 4 Shadows | Pending hero and native crops. |
| 5 Lighting seams | Single rig specified. Pending luma measurements and seam crops. |
| 6 Dynamic artwork | The skin art contains the conduit and stamped marks. Pilot, needle and other live states await compositor separation and export inspection. |
| 7 Rotation and detents | Manifest records modes and states. Pending live movement and detent checks. |
| 8 Lamp brightness | Pending linear-light drive and brightness strips. |
| 9 State renders | Pending, including key hinge and button travel. |
| 10 Text | The stock checker passed glyph coverage and print bounds and reported default-width label sizes. Hero text placement and visual readability remain pending. |
| 11 Proportions | Draft has equal 56-unit cabinet side rails. Physical fixture proportions await the hero. |
| 12 Geometry | Flat art defines placement. Pending scene inspection. |
| 13 Native 4K | Pending render. The supplied proof is vector. |
| 14 Lower room | Stock-size bounds and draft panel footprint checked. Live composed layouts are pending. |
| 15 Real-host editor check | N/A for the dedicated preview target. |
| 16 Performance | Pending dirty-region preview check at 4K. |
| 17 Signal trace | Flat proof verified for this pass. Sources → Mixer → Filter → Amplifier → Output via the riveted chrome conduit. Feedback returns from the per-voice amp to the mixer external-input leg. Hero and independent review pending. |
| 18 Completeness | Live source counts above. Scene, render and interaction gates pending. |

The meters are proposed diagnostics and the pilot sequence is visual only. Their final signal taps and timing envelope need to be specified when wiring the preview. The branch has no concept critic verdict yet.

## Candidate caption and display evidence

On the 1380 px proof for `233dde3`, the OSC 2 TIMED cap at the top of the OSC 3 row touched that row's RANGE caption. The label for the feedback return also crossed the dashed key-control trace. The candidate moves RANGE to the gap at (318, 670) and moves the return legend along the return line to (2215, 786), past the dashed trace. Ordinary upper legends went from 23 to 28 units in the hero. At 1380 logical px, URW Gothic Demi metrics put uppercase RANGE at about 9.4 px of ink, compared with about 7.7 px at the previous size. The supplied image was inspected at 1380 px. The corrected type and clearances still need inspection on the candidate raster. Canonical control centres, hit geometry, IDs and the stock skin-pack layout retain their tested values.

Run from the theme checkout on omarchy after getting the render lease. Choose a new directory for this candidate and run the two Cycles jobs serially. The example uses the stock QUALITY HI lamp and the exact Expression overlay functions for the amber dot matrix and seven-segment numbers. The SVG export embeds those PNGs with no external image links. The key study covers the natural and sharp shared GLBs that do not appear in the upper hero.

```sh
set -eu
render_root="$HOME/plugin-ui-renders/ca-72/atomic-utility-58"
candidate="$render_root/candidate-$(git rev-parse --short HEAD)"
shared="$HOME/plugin-ui-renders/shared/parts"
bpy_python="$HOME/tmp-ms20-blender/.venv/bin/python"
batch="$HOME/plugin-ui-themes/shared/render_batch.py"

CARGO_TARGET_DIR="$candidate/target" cargo run -j2 -p ca72-panel \
  --example atomic_proof_art -- "$candidate/stock-art"
python3 design/draw-layout.py --export-dir "$candidate/flat" --stock-art "$candidate/stock-art"
rsvg-convert -w 1380 "$candidate/flat/compact.svg" -o "$candidate/compact-1380.png"
rsvg-convert -w 1380 "$candidate/flat/expanded.svg" -o "$candidate/expanded-1380.png"
rsvg-convert -w 1380 "$candidate/flat/exp.svg" -o "$candidate/expression-1380.png"

python3 "$batch" -- "$bpy_python" design/hero.py --parts "$shared" \
  --output "$candidate/cycles-hero-4k.png" --samples 24 --width 3840 --lit-stages 3
python3 "$batch" -- "$bpy_python" design/hero-parts.py --parts "$shared" \
  --output "$candidate/keys-study.png"
magick "$candidate/cycles-hero-4k.png" -resize 1380x "$candidate/cycles-hero-1380.png"
```

Inspect the candidate at `cycles-hero-1380.png` and compare the two caption areas with the supplied proof. The critic's flat inputs are `flat/compact.svg`, `flat/expanded.svg` and `flat/<surface>.svg` for the other 24 surface names in the manifest. The expanded proof represents Global. `flat/exp.svg` shows the seven-segment sample; compact and expanded show the stock QUALITY and dot-matrix samples. The other flat views remain placement proofs for alternate states, templates and controls. Windows checked Python syntax, formatting, SVG generation and source geometry. The new Rust exporter and Blender scripts await execution on omarchy.

The `concept-1` render remains the first, rejected study.
