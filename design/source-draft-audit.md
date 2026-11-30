# Orbital Module source draft audit

**Status:** CPU-only concept drawings and source mapping for the CA-72 Orbital Module preview, based on `a561a27e135c699823a4360534b3fca5af26348a`. The brief was committed first. Native concept rendering, native interaction, scene export, and independent review are pending.

## §1 and §4

| Gate | Evidence at this commit |
| --- | --- |
| §1.1 / §4.1 inventory | Planning inventory plus four source-derived Audio & MIDI placements. 155 mapped host parameter IDs, 314 parameter-free placements, and three documented hidden host parameters. All 453 placements have unique IDs, unique elements, and state recipes. The live Rust inventory test is authored and pending. |
| §1.2 every surface | Source inventory and SVG elevations in `surfaces.md`. Menus and conditional rows have representative geometry; actual states and pointer precedence await replay. |
| §1.3 renders | Native 4K plates and close-ups pending. The drawings have 3840-wide projections plus matching 1380-wide proof views. |
| §1.4 visual checklist | Source-draft checklist below. Texture, lighting and live frame items need native evidence. |
| §1.5 build and tests | Source drawing checks and source excerpts only under the CPU-light assignment. Both Rust tests are authored and formatted. Cargo and Clippy are pending. |
| §1.6 branch | `ui3d/ca-72/themed-orbital-module`. The frozen evidence records the exact commit, ancestry, and branch. |
| §1.7 independent gates | Orchestrator starts the concept critic following native evidence. Full build and its independent critic follow concept PASS. |
| §1.8 final report | This is source-draft handoff. The native report with renders and critic verdict remains due. |
| §4.2 manifest | `controls.toml` maps kind, parameter(s), surface, part, named element, state and pose/hit geometry. Live menus defer to source anchors. |
| §4.3.1 source | Same parameter ID multiset as the shared inventory, plus live Rust walk test. The source log also records direct and nested attribute parity as a textual cross-check. |
| §4.3.2 scene | Pending actual Blender object/sprite/state export. |
| §4.3.3 render | Drawing geometry audit reports 342 fixed placements and 24,071 compatible pairs. Keyboard shapes account for the cutouts, hosted and standalone rails are checked separately, and explicitly modal content owns its plane. Painted pixels and native hit/compositor mapping await replay. |
| §4.3.4 interaction | Replay is specified in `replay.md`, including pointer and key paths for Audio & MIDI Refresh. Native execution is pending. |

## §6 visual review

| Item | Source-draft result |
| --- | --- |
| 1 Materials | Matte beta cloth, enamel and graphite phenolic recipes. Need same-rig light response and grain/detail crops. |
| 2 References | Four NASA references tied to handrails, sewn checklists, fasteners and insulation. Need material and construction comparisons at native scale. |
| 3 Atlas borders | Need exported cells, zero-alpha measurement and shadow cleanup. |
| 4 Shadow legibility | Source caption rectangles measured. Need actual projected shadows and default-scale contrast. |
| 5 Single rig and seams | Shared origin and grade specified. Need enamel luma scans and edge-band check. |
| 6 Static plate | Static SVG keeps values, selected states, active emitters and virtual modulation cables in separate layers. It includes the fixed enclosed harness and printed signal routes. Need native plate isolation. |
| 7 Controls and detents | Source states mapped. Need small drags, angle-aligned bicubic blend and shadow stability. |
| 8 Lamps | Amber material and linear drive planned. Need bezel-preserving brightness series. |
| 9 State travel | Released and depressed rear-hinged key side elevations and per-control states. Need native geometry for all states. |
| 10 Typography | Caption geometry uses the vendored URW Gothic Book and Demi font metrics. The 1380-wide expanded drawing has 92 captions, with 0.87× minimum neighbour gap. The smallest full-elevation caption is 5.11 px high. Overall surface minimum spacing is 0.69×. Dot and segment studies reuse source tables and segment dimensions. Default-size raster readability and native centering remain unverified. |
| 11 Proportions | Equal outer margins and handrail dimensions. Full and compact proofs preserve control projection across 3840, 1380 and 860 widths. Need rendered comparison. |
| 12 Geometry discipline | Handrails, clips and fasteners follow the theme. The layout uses one flush control deck. Need native silhouette and occlusion. |
| 13 Native 4K | 3840-wide vector drawings are a dimensioned input. Need native 4K Cycles output. |
| 14 Lower panels | Full bay drawn at 734 units below the rail and includes all pages. Need real output with drawers open. |
| 15 Real editor host | N/A for a preview target. Standalone and host-specific behaviors remain in scope for source replay. |
| 16 Performance | Existing dirty-rectangle compositor identified. Need native idle and continuous drag measurement. |
| 17 Signal flow | Numbered procedure strip plus VCA-to-external-input feedback return. The source trace in `replay.md` gives audio, modulation and standalone FX ordering. |
| 18 Completeness | Source-draft counts above. Live Params, scene, render and interaction checks remain pending. |

The small performance captions should receive particular attention at native default and minimum scale. Representative menu drawings need real source layouts before critic review. The source draft uses the existing CA-72 editor width and keeps the numbered checklist and harness in the cabinet margin. Relative to the source geometry, the keybed, wheels, macro jacks and four LFO MODE controls have the offsets listed in `surfaces.md`. No change to the shipping editor is required for this drawing stage.
