# Pressure Hull concept handoff

The CA-72 Pressure Hull is a themed concept for the dedicated 3D preview. This commit supplies drawings and source evidence. The concept and full-build critic gates both await their review inputs.

## Evidence from this draft

- The first commit is the design brief, checked against line 66 of the shared themes file. The source baseline is GitHub `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`.
- The synchronized CA-72 inventory (`939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f` SHA-256) contains 449 distinct placement records, 310 with no parameter directly attached. Static comparison with the current Rust declarations found 102 direct host IDs plus 56 IDs from 12 nested LFO groups. After the three exclusions, all 155 expected visible IDs were represented once in the planning inventory, with zero extra or missing parameter IDs in this comparison. The three host exclusions are `bypass` (host bypass, with POWER able to request its release), `filter_mode` (legacy override, with the visible selector operating `filter_shape`) and `lock` (automation and presets). Many non-parameter families have conditional or repeated instances. The standalone Refresh action is present in live editor source and explicitly carried in the surface inventory and proof.
- The official layout’s 48 upper-control centers and five additional fixture centers match all 53 indexed positions in `upper.tsv` and `proof.svg`. The proof uses the larger editor hit shapes from `interact.rs` as its placement contract. Distinct selector legend hits, conditional visibility and draw order remain source-driven. `deck.svg` contains 44 distinct keys, with 26 naturals and 18 accidentals. The rail x positions were generated from `strip.rs`. The sizing, drawer and overlay precedence and coordinates in [surfaces.md](surfaces.md) were traced through their live source.
- Parsed both SVGs as XML, checked unique SVG IDs and absence of external image dependencies, and rasterized headlessly with `rsvg-convert --width 1380` on both and `--width 860` on the main proof. The outputs with annotations are 1380×892, 1380×3914 and 860×556 respectively. The main drawing’s actual editor region ends at y=1775 (about 788 px at 1380 wide). Visually checked the main and LFO concepts at editor scale and adjusted the timed-key captions, amplifier labels and rail text. The proof uses schematic ticks, selected states and text stand-ins for displays.
- Flat palette samples give ivory-to-titanium 10.0:1 and slate-to-titanium 6.6:1 against `#303D43`. In the brighter `#35454D` plate they give 8.9:1 and 5.9:1. These calculations describe the supplied swatches. Reflections, shadows, complete legends and glyph centering need measurement on the hero and final frames.

## Signal trace

The engraved spine crosses OSCILLATORS → MIXER → FILTER, drops to AMPLIFIER and rises to OUTPUT. Oscillator channel levels and switches, noise and the external preamp feed the audio mixer. DRIVE on GLOBAL changes the filter input drive. The filter contour and tracking feed cutoff, the loudness contour controls the VCA, and A-440 injects at the amplifier. The modeled feedback path taps the voice output and returns to the external input/preamp. VOLUME, MAIN OUTPUT and GLOBAL output LEVEL affect the downstream voice sum. Standalone FX runs after the synth and its meters.

The modulation mix takes noise and Oscillator 3 through the wheel to the oscillator and filter destinations when enabled. Keyboard pitch, tracking, contours and glide retain their voice dependencies. ARP generates note events. EXP, the velocity jack, LFO and macro sources use the editor’s existing destinations and dynamic overlays. The audio trace contains no patch cable. Relevant source is `crates/ca72/src/voice.rs` (`FrontPart::tick`, `BackPart::tick`, `tick_looped`), `crates/ca72-plugin/src/engine.rs` (`Engine::faded` and `take`) and `crates/ca72-plugin/src/lib.rs` (`process`).

## Gates still open

Under §1, the draft commit and branch delivery are complete. The preview implementation, complete surface/state review, native 4K renders, close-up crops, tests, independent reviews and final build report remain open.

Under §4, the static evidence above is ready for manifest work. The implementation needs to walk live `Params::param_map()`, reconcile `CONTROLS` and hit/draw-only elements, then run a theme-manifest completeness test. Reuse the existing source tests `a_layout_places_every_control_once_and_only_the_panels`, `every_control_is_found_at_its_centre` and `every_control_operates_a_parameter`. Exercise a missing and duplicate case. The scene/export ID and state audit, pixel/overlap and compositor hit check and live input pass all remain open. Run the panel and plugin tests and Clippy against the actual implementation. Cargo, Cycles, preview interaction and agent review were outside the source-and-drawing assignment.

| §6 | Draft evidence and outstanding live check |
| --- | --- |
| 1. Materials | Cross section and recipes supplied. Check titanium, nitrile and acrylic differences in the hero. |
| 2. References | Four specific references in the brief. Compare hero details side by side. |
| 3. Atlas edges | Verify alpha on all four borders and inspect adjacent shadows after calibration. |
| 4. Legibility in shadows | Check every legend beneath and beside controls at default width and both lettering modes. |
| 5. Light continuity | Shared rig specified. Measure side-to-side plate luminance and check the lower edges and EXP seam. |
| 6. Base versus dynamic | Static/dynamic ownership documented. Inspect face exports without active indicators or cords. |
| 7. Knobs and selectors | Verify continuous blend and locked shadow, select detents by short vertical/horizontal moves, clicks and scroll. |
| 8. Lamps | Render a linear-light intensity strip with intact bezels, including velocity and OVERLOAD. |
| 9. States | Render both key materials pressed and released, rocker/toggle/selector positions and all overlay and rail states. |
| 10. Text | Proof rasterized at 1380 and 860. Check existing display glyphs, complete dial markings, long names, range digits and ≤1 px ink centering at 4K. |
| 11. Proportions | Proof has equal 15-unit edge trims and original rail hits. Check acrylic rim thickness and densely packed buttons. |
| 12. Geometry | The modeled seats must have the viewport and jack sections shown, with clear moving parts and no stray ridges. |
| 13. Native resolution | Export native 3840-pixel-wide plates, deriving height from final framing and matching the component scale. Check 1:1 crops. |
| 14. Lower bay | Proof preserves expanded geometry and drawer occlusion. Check every lower page with the real assets. |
| 15. Host | Target is preview. A host capture applies if the target is changed to editor. |
| 16. Performance | Verify idle is work-free and capture 4K drag performance using dirty updates. |
| 17. Flow | The 2D arrow trace above is checked against the audio source. Confirm it stays readable in the hero and full render. |
| 18. Completeness | Live source, exported scene, composited pixels and interaction are still required. |

## Hero renders for the concept critic

1. Render the whole upper plus rail head-on at 1380 logical width and at native 4K, with a close crop of the mixer/filter seam and a dark plate luminance sample on each side. The crop should show glass depth, the seal and adjacent full legends.
2. Render an optical stack sample with the knob, switch, selector, rail cap, PHONES and a live jack. Include a rail cap pressed and released, a four-level lamp strip and a small QUALITY strip showing LO/HI/ULTRA with their retained scene. Use the same world-coordinate lighting.
3. Render an expanded lower sample and a compact alternate rail beside it. Include the KEYS range and pressed key crops, EXP values and the preset drawer’s live text, caret and selected row. Bring the complete manifest and live completeness output to the concept reviewer.
