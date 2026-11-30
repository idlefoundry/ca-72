# Placement and routing

The [official and Puebla placement drawing](proofs/placement-upper.svg) uses the same stock scale for both panels. Its numbered points share the order of [upper-placement.csv](proofs/upper-placement.csv). The CSV includes the official centre, the proposed centre, the difference and the Flight Director planning centre for every upper placement. Official face y values use the +130 origin offset from `art.rs`. This includes the five upper fixture placements, including the POWER switch. Fasteners and the badge use their separate official fixture records.

| Area | Official → Puebla |
| --- | --- |
| Continuous upper face | Five square-shouldered stage tiles with equal outer trim. Oscillator routes align across x=825 into the mixer. POWER, OVERLOAD and QUALITY stay easy to locate. |
| Mixer / filter | FILTER MODE moves from (1907, 452) to (1609, 513). The cobalt route enters the filter tile at (1450, 449), arcs under the mode selector and leaves toward the VCA at y=449. Response icons sit above the selector. POLES remains a separate selector. |
| Contours | The shared MODIFIERS field becomes a filter contour under the ladder and a loudness contour under the VCA. Performance modulation stays on the source side. |
| Upper effects and output | FEEDBACK moves closer to the external input so its return is short at the mixer. A-440 is beside the VCA's output circuit. Main output volume/switch and QUALITY/POWER sit in the output tile. |
| Lower and overlays | Retain the source coordinate system and stock cut. Lettering and backdrop follow Puebla, while the lower control grid remains based on the snapshot and is checked against the source functions listed in [surfaces.md](surfaces.md). The browser's screen wells and control well sizes use its own drawer coordinates. |

The solid cobalt trace follows **oscillators 1, 2 and 3, noise and external input → mixer summing bus → filter input with DRIVE → ladder filter → loudness VCA → MAIN OUTPUT**. Noise enters via its own color choice, level and switch. External audio passes through its input level/preamp path. OVERLOAD reports that preamp. The mixer channels meet at the vertical cobalt line and cross the tile joint on one axis. The filter arc is a visual cue for the four filter responses. The filter is downstream of the point at which DRIVE raises the mixer signal.

The dashed return starts **after the VCA**, before host output gain and standalone effects. It passes through FEEDBACK and joins the EXTERNAL INPUT path before the input level/preamp. In the engine this can be a stored voice sample or the higher-rate feedback loop. The fine dotted path represents modulation from oscillator 3 and noise through MODULATION MIX and the wheel-controlled bus, with separate OSCILLATOR MODULATION and FILTER MODULATION destinations. It carries control signal. Filter contour and keyboard tracking enter the filter control node, while loudness contour drives the VCA bias. A-440 enters at the VCA's output circuitry. Standalone FX follows the synth and its meters, so its drawer is downstream of MAIN OUTPUT.

Source replay for the routing:

- `crates/ca72/src/voice.rs` at `tick_looped`, `PreampPart::tick`, `FrontPart::tick` and `BackPart::tick` establishes the external and feedback junctions, mixer load, modulation branches, filter configuration and VCA.
- `crates/ca72/src/vca.rs` at the A-440 R40/C8 path locates the tone feed.
- `crates/ca72-plugin/src/engine.rs` at `Controls`, `model`/DRIVE gain and `output_gain` establishes the scope of DRIVE, AUTO GAIN and MAIN OUTPUT. `crates/ca72-plugin/src/lib.rs` at `fx.process_modulated` places standalone FX after the synth meters.
- `crates/ca72-plugin/src/editor.rs` at `FilterModeSelector`, `off_panel`, `drawer_span`, `lower_top` and `compose` establishes selector mapping, conditional hardware and overlay precedence. `crates/ca72-panel/src/strip.rs` defines the two rails.

The stock and 3840-wide SVGs serialize the same outline geometry and use the same `viewBox`. At 3840 px wide this official proportion gives a 2193 px tall drawing. It is separate evidence from the faithful preview's 4K framing. In the first render pass, compare two actual images at those display sizes and inspect the edge shadows and nearby captions at pixel scale.
