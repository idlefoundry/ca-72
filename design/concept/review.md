# Source and vector review

The copper roots start at Oscillators 1, 2 and 3, Noise and External Input and join at the mixer. The trace crosses the ladder filter and VCA, then reaches the main output bloom. The contour generators shape the filter and VCA around the audio path. Feedback returns internally to the external-input preamp. Standalone effects follow the output. See `FrontPart::tick`, `PreampPart::tick` and `BackPart::tick` in [voice.rs](../../crates/ca72/src/voice.rs) and the FX process path in [lib.rs](../../crates/ca72-plugin/src/lib.rs).

## §1 and §4

| Requirement | Source and vector result |
| --- | --- |
| Every control present | Both stock snapshots verified. The theme manifest is byte-for-byte the compiled 455 inventory. On Legion its archived executable returned 155 mapped host parameters in 139 parameter-bearing placements, 316 non-parameter placements, and zero missing, duplicate, extra or unmapped. The exact-commit structural replay audits the active handler paths and passive jack source. |
| Every surface and state | The register covers all 25 inventory surfaces. 38 view/study proofs at each width cover the current surface families and the key conditional states. Template rows document variable overlays. Full state and interaction coverage in the themed compositor remains pending. |
| Native 4K and crops | SVGs rasterized directly at 3840, 1380 and 860. The full-size proof and matching default-size crops were inspected. There are also 1:1 socket, Refresh, ULTRA and key-state crops. Native 3D rendering remains pending. |
| Completeness scene and render gates | The vector drawing reconciles its represented IDs and verifies range/shape keys and passive fixture visibility. The center-pixel check uses a small representative sample. Named meshes, atlas states, full compositor render/overlap checks and end-to-end parameter dispatch remain pending. |
| Tests and publishing | The archived headless Rust checker was reused. Fresh Cargo tests and Clippy require the native stage. This branch is the only publication. |
| Gates and report | The evidence is frozen for the orchestrator. Concept and full-build independent verdicts are pending. |

## §6

| Item | Verification at this stage |
| --- | --- |
| 1 Materials | Vector shades distinguish matte terracotta and sage, glass and copper. Cycles material reflectance requires review. |
| 2 References | Conservatory framing and copper finish are sourced in the brief. The native same-scale physical comparison is pending. |
| 3 Atlas edges | Pending atlas generation and alpha scan. |
| 4 Shadow legibility | Vector caption separation audit and surface crops were inspected at 3840 and 1380. Native cast shadows remain pending. |
| 5 One light | The vector system shares one palette and top-left light direction. Native rig, seam and luma measurements are pending. |
| 6 Static plate | Checked that the static SVG includes no raster live-state asset and only the three passive socket IDs. The route is fixed engraved artwork. |
| 7 Rotation and detents | Selector glyphs and displayed detents come from source. The archived stock checker re-hit the upper selector's legends. Runtime interpolation and discrete drag/wheel interaction are pending. |
| 8 Lamps | Off and three brightness samples share a bezel in the vector study. Native linear-light and falloff validation remain pending. |
| 9 States and travel | Orthographic studies and crops show the white and black keys, button travel, switches, QUALITY, and conditional oscillator keys. Complete native state atlases remain pending. |
| 10 Text | Measured true outline bounds for themed captions, with half-cap-height separation at 3840, 1380 and 860. Dot-matrix and seven-segment source art used. The original native dialog SVG captions retain their stock geometry. |
| 11 Proportions | The three widths share one coordinate system. Stock hit sizes are retained. Side rails are equal. |
| 12 Geometry | The vector shapes sit on one shell. No modeled mesh clearance has been verified yet. |
| 13 Density | All 3840 proofs rasterize directly from vector with source display artwork composited separately. Native Cycles export remains pending. |
| 14 Lower panel | The left panel and lower bay keep stock proportions. All four right-hand views, overlaid drawers and the independent MACRO view have proofs. |
| 15 Host | Preview target. A real plug-in host test applies to the editor target. |
| 16 Performance | Native dirty-rect, present-with-damage and 4K drag measurements are pending. |
| 17 Flow | The single copper line reads from the five sources through Mixer, Ladder Filter, VCA and Output. The source path was checked in the DSP. |
| 18 Completeness | Source-baseline reconciliation passed. Native exact-commit source, scene, render and interaction gates remain pending. |

The preserved native replay samples in the evidence folder were produced by the Streamline Broadcast branch and serve as source behavior references. The Solarpunk Glasshouse screenshots are the vector proofs. Fresh native replay of Solarpunk Glasshouse is a distinct stage.
