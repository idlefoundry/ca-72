# Kowloon Street-Deck vector handoff

**Status** · CPU source and vector stage for the CA-72 preview. The native concept,
independent concept verdict, and full build are separate gates. The exact source
commit and artifact hashes are recorded in the review folder's `source-commit.txt`
and `SHA256SUMS`.

[Design brief](brief.md) · [Surface proofs and source geometry](surfaces.md) ·
[Materials and travel](materials.md) · [Manifest](controls.toml)

## Audio trace

Oscillators 1–3, noise, and the external input preamp converge at the mixer. The
mixer signal goes through the filter and then the loudness VCA, with main output
volume/switch at the output. The chevrons read left to right. The two short lines at
MIXER show where noise and EXT IN join. The A-440 tone sums after the VCA. FEEDBACK
returns a delayed per-voice signal from the voice output, before main output gain,
to the switched external input. The standalone FX chain processes the stereo
output after the synth and meters. Modulation cords are dynamic gestures on a
different layer.
[Voice path](../crates/ca72/src/voice.rs) · [LO VCA, tuning and feedback](../crates/ca72/src/light.rs) ·
[Output gain](../crates/ca72-plugin/src/engine.rs) · [Standalone FX](../crates/ca72-plugin/src/lib.rs)

## §1 and §4 completion audit

| Gate | Finding |
| --- | --- |
| §1.1, §4.1–2 canonical coverage | Static replay derives 158 host IDs from Rust declarations, including all nested LFO groups. 155 mapped, 3 exclusions. No missing, extra, duplicate or unmapped host ID in that comparison. There are 464 manifest entries, 325 without a host ID. These include repeated fields and draw-only fixtures. The 449-row planning snapshot had generic overlay positions and omitted individual live targets. |
| §4.3 source check | Two Rust tests are staged for `Params::param_map()`, all 117 `CONTROLS` via `Arrangement::official()`, and source draw/hit groups including rails, keyboard, macro jacks, presets and expression. The CPU lane ran the declaration and fixed-geometry replay. Rust tests were outside the lane and remain unrun. |
| §1.2 all surfaces and states | View-by-view evidence and limits are in [surfaces.md](surfaces.md). The rasterized views cover the main fixed panels and representative overlay states. Variable menus, all detents/states and live interactions need native captures. |
| §1.3 render evidence | 43 SVG views with separately rasterized 1380-wide and 3840-wide PNGs. Source aspect yields 3840×2193 expanded and 3840×1286 compact. The preserved 4K crops are 1:1. Native Cycles full-panel renders, matching crops and exported assets are pending. |
| §4.3 scene, render and interaction | The SVG replay checks dimensions, unique scene tags and that the static plate carries only fixed fixtures. The Blender manifest, native raster hit tests and actual control input checks are pending. |
| §1.4 visual checklist | See below. Findings are limited to CPU vector evidence. |
| §1.5 tests and builds | Static source replay, rasterization, caption geometry and artifact checksum verification only. No Cargo, Clippy, native UI or Blender run. |
| §1.6 commit and push | Branch `ui3d/ca-72/themed-kowloon-street-deck` starts at `a561a27e135c699823a4360534b3fca5af26348a`. The exact brief was committed first at `ad448c06`. |
| §1.7–8 review and final report | Both critic gates are pending. This handoff supplies the vector evidence and remaining verification. The orchestrator owns the native concept and launches the independent critic. |

## §6 checklist

| Item | Vector finding | Native gate |
| --- | --- | --- |
| 1. Materials | Smoke, metal and black PCB specified, with satin control cap and restricted highlights. | Judge materials and diffuse/gloss separation under Cycles. |
| 2. References | M+ archive and conservation sources checked. Original trace developed from CA-72 DSP. | Compare same-size Cycles renders against the reference material and photographed inserts. |
| 3. Atlases | Pending. | Measure all four alpha borders, no shared shadow rectangles. |
| 4. Shadows | Text is separated from pot faces, glyphs and engraved rules in the main vector proof. | Verify 1:1 shadow and text crops under the studio rig. |
| 5. Lighting | Cabinet and part drawings use a shared highlight direction and palette. | Measure the seam luma and inspect edge masking. |
| 6. Static and live | Static plate shows fixed print, screws, nameplate and the three inert jacks. Views add selection, instrument values, lamps, quality art and modulation cords. | Verify plate vs. full compositor export. |
| 7. Pots and detents | Source selector glyphs and stops carried into the vector surface. | Verify smooth angle-aligned blend and shadow lock, plus click, wheel and small drags. |
| 8. Lamps | Four nominal brightness references on the study. | Render a physical ramp in linear light with preserved bezels. |
| 9. States and travel | Natural and sharp keys, cap depression, quality states and conditional upper fixture examples included. | Render all actual states and verify hinged travel. |
| 10. Text | Check the paired rasters and `caption-geometry.log` for main-view label positions and clearances. Source matrix and seven-segment shapes carry the displays. | Validate all text, including larger lettering and live menus, within one native 4K pixel of optical centre. |
| 11. Proportions | Matched symmetric outer rails and original source hit extents in the main views. | Compare final caps and margins at real size. |
| 12. Geometry | Proposed flat cover and flush hardware. | Inspect GLB parts and 1:1 edges. |
| 13. Native pixel density | 3840-wide proof rasterizes the vector at its actual size. | Export native 4K Cycles artifacts and textures at ≥1.4× width. |
| 14. Lower room | Full and compact source extents retained. Major bay and standalone variants drawn. | Confirm full viewport with each panel, drawer, and overlap. |
| 15. Host | Preview target. | Host-specific editor opening is outside this target. |
| 16. Performance | Pending. | Check idle and 4K drag with the compositor and damage writes. |
| 17. Flow | Follow the gold bus and cyan arrows through OSCILLATORS, MIXER, FILTER, LOUDNESS VCA, OUTPUT. | Repeat on the native render with a fresh critic. |
| 18. Completeness | Declaration and fixed-geometry replay ran. | Rust source test, atlas/GLB checks and native interactions pending. |

## Reproduce when assigned

From the root of this exact commit, use plugin-kit material source at
`91faf69ae98045b9c1d3b4846c7831262353be98`. The proof reads its dot-matrix
tables and this checkout's wave shapes, layout and seven-segment definitions.

```sh
export PYTHONDONTWRITEBYTECODE=1
git -C "$PLUGIN_KIT" show 91faf69ae98045b9c1d3b4846c7831262353be98:crates/plugin-kit-materials/src/lib.rs > "$OUT/materials.rs"
python3 tools/panel-3d/draw_kowloon.py --materials-source "$OUT/materials.rs" --output "$OUT/proofs" --rasterize
python3 tools/panel-3d/replay_kowloon.py "$OUT/proofs"
```

Native acceptance commands for the next assigned lane, after fleet coordination.

```sh
cargo test -p ca72-plugin --lib kowloon_manifest -- --nocapture
cargo test -p ca72-panel
cargo clippy -p ca72-panel -p ca72-plugin --all-targets -- -D warnings
```

The 110 planning rows describe font- or state-dependent menu/overlay controls
and the ULTRA note card extent. Resolve them with the live renderer in the next
lane. The full-viewport ULTRA dismissal itself has fixed source geometry.
The vector studies use source proportions and representative values. The
proposed millimeter travel and shader settings remain adjustable in the native
concept. No PR, merge, release, signing or tag is part of this handoff.
