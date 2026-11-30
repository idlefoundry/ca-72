# Urushi Gold River concept handoff

The commitments here cover the drawing package for the preview. The first theme commit is the design brief. The panel proportions are the official look's, with the fixed proof width set to the unknown-screen fallback of 1380 logical pixels. The live opening size can vary by host and screen.

## Source and drawing evidence

- The quoted entry matches `themes-50.md` line 75 character for character. The Urushi Gold River section of `craft-references.md` leads to the three Met sources recorded in the brief. The illustrated source objects inform edge depth, polished color and powder density. The SVG gold path derives from the routing and contains no source imagery.
- The synchronized inventory (SHA-256 `939e2ffdd0b2f8f2f03bf6da6346010f4a365c479f83e1a8e465e35f`) has 449 distinct placement IDs. The 139 parameter-bound rows cover 155 distinct host IDs, with 310 companion or non-parameter rows. A static comparison expanded the `Ca72Params` attributes and its four LFO nests per parameter family. All 158 declared IDs were accounted for by the 155 planned bindings and three named exclusions. The comparison found zero repeated, extra or missing parameter IDs. `CONTROLS` declares 117 entries. The inventory has example scenes and reusable list rows, so these counts describe the synchronized planning input.
- Cross-checked 48 upper centers from the official layout plus five fixture centers against the 53 upper IDs and coordinates in [layout-proof.svg](layout-proof.svg). Cross-checked the original compact and expanded bounds, both rails, keys, drawers and fit rules in [surfaces.md](surfaces.md). The drawings use representative states. Small glyphs, note readouts, controls and menu contents stand in for the production assets.
- Both SVGs were parsed and rendered headlessly with `rsvg-convert`. The top-level rasters measure 1460×1980 and 1460×1530, with 1380-pixel-wide panel compositions inside. Inspected crops at nominal scale for clipping, caption crowding and overlay order. The main 33-unit legends yield about 11 logical pixels of cap height using the bundled URW Gothic Demi. Final proof images must use the production display glyphs and include measurements of all small legends at the opening and minimum scales.

## Audio and modulation trace

Oscillators 1–3, noise and external input feed the mixer bus. The external path enters through its switched preamp. The ladder takes the mixed signal and feeds the VCA, which receives the loudness contour and the A–440 injection. The voice output returns to external input when feedback is active. The return occurs before the engine's main output gain and optional effects. Voices are combined and placed into the output channels, with main gain, auto-gain correction and power fade applied at output. When present, the standalone's stereo FX chain follows the synth and its meters. [Voice signal and feedback](../crates/ca72/src/voice.rs) · [VCA](../crates/ca72/src/vca.rs) · [Engine output](../crates/ca72-plugin/src/engine.rs) · [Standalone FX dispatch](../crates/ca72-plugin/src/lib.rs)

OSC 3 and noise feed MOD MIX, with the mod wheel setting the analog modulation line against its loads. OSC MOD and FILTER MOD admit it to their destinations. The filter also takes the filter contour and key tracking. The VCA receives the loudness contour. Pitch wheel, expression, LFOs and macros act through their existing routes. The drawing traces the fixed modulation paths with silver. The currently assigned LFO, macro and velocity destinations need their live cables and ring colors.

## Material and hero-render directions

Start with a flush gold path about 6 drawing units wide (2.66 logical px at the fallback size), with fine asymmetric speckles and a slightly denser deposit near the mixer. Use a seeded particle mask with a continuous readable center at fallback size. Start with 0.45–1.6 drawing-unit flecks biased toward the line, roughness varying within the brief's range and no emission. Create the thinner silver route at about 3 units with a satin finish. Use the dashed muted metal accent for feedback. Ensure the silver branches and feedback dashes remain distinguishable when downsampled.

Use a fine, mostly level polished lacquer substrate, with highlights much wider than the powder flecks. Put the strongest reflection on the 15-unit edge trims and crown. Keep knobs, keys and switch caps matte. Let the small vermilion burnished edge reveal a deep red base `#45201B`; keep the body of the face black. Reserve the brightest ivory for legends and index marks. Center the readout glass and cap ink by measured glyph bounds. Use vector PBR maps at a minimum width of 5376 for a 3840-pixel render. Use one 0° orthographic rig, world-space register and AgX grade for everything.

The first concept render should show the full compact gold path under the proposed raking light. Include close-ups of the gold and silver against black lacquer, the vermilion edge across a seam, a selector and toggle, a pressed key, a lamp at several brightnesses, and dot-matrix and seven-segment glass. Include an expanded right-bay shot and one layered drawer. Use the original window proportions when measuring full visibility. At width 3840 that yields about 1286 pixels high in compact and 2193 in expanded view, distinct from the earlier 3D pack's image framing.

## Remaining build checks

**§1.** The concept source package is committed. Remaining gates are the runtime manifest and completeness suite, all rendered surfaces and their states, native 4K imagery and crops, visual checklist on those images, panel tests and Clippy, independent concept and full-build reviews, and the final build report. The selected target is the preview.

**§4.** The static inventory reconciliation above is preliminary evidence. The source completeness test still needs `Params::param_map()`, panel-base controls and non-parameter targets from actual draw/hit paths, with the manifest's final IDs, states and scene bindings. Then check object/atlas exports, alpha and visible pixels at each center, hit bounds/priority by visible state, and live drag/click/scroll changes. Use the original selector-legend and piano key precedence where shape bounds overlap.

| §6 item | Evidence at this stage and remaining check |
| --- | --- |
| 1 Materials | Recipe defined. Inspect lacquer and matte caps under the shared rig. |
| 2 Reference comparison | Three museum references checked. Compare hero crops for finish, edge depth and fine powder scale. |
| 3 Atlas borders | Verify zero alpha at four edges and the shadow envelope after export. |
| 4 Readable shadows | SVG legend placement inspected. Check under real parts, also at nominal viewport scale. |
| 5 One light | Shared-rig recipe defined. Measure luminance across panel, sprite and drawer seams. |
| 6 Dynamic content | Inventory identifies dynamic areas. Inspect clean base exports and states composited at runtime. |
| 7 Rotary behavior | Original centers and input paths identified. Verify smooth blended rotation and every detent in the preview. |
| 8 Lamps | Compare 0/22/55/100% linear-light brightness with the bezel preserved. |
| 9 Motion states | Inventory and overlay conditions recorded. Render and operate all positions, traveling buttons and 44 keys. |
| 10 Text | Default-size main legend sample measured. Use actual CA-72 glyphs and measure centers within 1 px at 4K, plus minimum-size readouts. |
| 11 Proportions | Proof preserves both rails, nominal panel proportions and equal visible side trim. Confirm modeled bezels, caps and hit target extents. |
| 12 Added geometry | Proof uses flush surface groups. Inspect the exported mesh for seams, collars and unsupported platforms. |
| 13 Native 4K | Export at native density and review 1:1. |
| 14 Lower space | Both proofs document inherited depth. Inspect production labels, lists and mod overlays across all expanded pages. |
| 15 Linux host | Preview target. A native host capture belongs to editor integration. |
| 16 Performance | Measure native 4K idle and live drag damage regions. |
| 17 Signal flow | Traced in the source and annotated in the proof. Recheck legibility after shading and at scale. |
| 18 Completeness | Static audit recorded above. Run and record the live §4 checks. |

No independent verdict has been issued.
