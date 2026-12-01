# CA-72 editor surfaces

Inventory for base `edf1c721`. All present surfaces are included in the Stage 1 layout.

| Surface | Source of truth | Stage 1 coverage |
| --- | --- | --- |
| Oscillator bank and tuning | `ca72-panel/src/controls.rs`, `art.rs` | Three range and three waveform selectors with six targets each, two oscillator frequency knobs, OSC 3 keyboard control, tune and pitch modulation. |
| Mixer and external input | `controls.rs`, `art.rs::overload`, `ca72-plugin/src/lib.rs::layout` | Five level/switch pairs, noise color, external sidechain and overload lamp. |
| Filter | `controls.rs`, `art.rs` | Cutoff, emphasis, contour amount, filter contour, filter modulation and two keyboard tracking switches. |
| Amplifier and output | `controls.rs`, `art.rs`, `ca72/src/voice.rs` | Loudness contour, A-440 reference, feedback, phones socket, main volume and output enable. |
| Power | `interact.rs::hit`, `art.rs`, `editor.rs::set_power` | POWER maps to the inverted host bypass parameter. Separate power lamp. |
| Left-hand performance bay | `controls.rs`, `art.rs`, `editor.rs::update_scene` | Glide amount and enable, decay enable, glide and decay sockets, pitch and mod wheels including their MIDI-driven motion, mod mix. |
| Nameplate and resize | `interact.rs::Target`, `art.rs::PLATE_NAMES` | Turnable CA-72 / Model DEEZ badge and corner grip. |
| Transient readout | `editor.rs::tip`, `render.rs` | Hover or operated parameter with source value format; hidden when idle. Alternate example in flat proof. |
| Plug-in strip | `strip.rs::StripTarget`, `editor.rs::strip_press` | Poly, voice steps and count, capacity readout including dropout warning, analog and spread sliders, their percentage readouts, and off/restore switches. |
| Standalone window | `ca72-plugin/examples/standalone.rs`, `nih-plug/src/wrapper/standalone.rs` | Same editor surfaces; standalone's backend/device options come from its launcher arguments. |

The source draws three decorative sockets without hit targets. They each get a mapped element. VOICES, ANALOG and SPREAD each have one primary parameter binding. Their companion gestures point back to that binding. The MIDI bend-range parameter is host-only, and editor width and noise seed are persisted fields outside `Params::param_map()`. This revision exposes no keyboard, lower pages, preset rail, browser, settings modal or quality selector.
