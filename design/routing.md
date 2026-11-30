# Signal flow and placement comparison

Read the main brush stroke left to right. The OSCILLATOR BANK sits in buff slip. The mixer is the first pale glazed basin. The FILTER and its contour share the celadon MODIFIERS area with a separate lower loudness contour. The AMPLIFIER label on the route points to what that second contour controls. OUTPUT is the darkest pooled glaze. The board puts CONTROLLERS and QUALITY/POWER outside that stroke.

| Connection | Source |
|---|---|
| Oscillators 1–3 and switched WHITE/PINK noise feed independent mixer channels. External audio enters through the input pot and preamp before it joins the mixer. | `crates/ca72/src/voice.rs::FrontPart::tick` and `PreampPart::tick` |
| Mixer bus → VCF → VCA. DRIVE raises the signal at the filter input. Keyboard control, modulation and filter contour reach filter control; the loudness contour drives the VCA. | `voice.rs::set_drive`, local `Contouring`, filter and `BackPart::tick` paths |
| A-440 enters the VCA/output circuit independently of the oscillator mixer. FEEDBACK returns the processed voice output to the external input path, subject to the external mixer channel’s state. | `voice.rs::tick_jacks/tick_looped`, `vca.rs::signal` |
| Voices are assembled to the engine’s output lanes. MAIN OUTPUT and VOLUME determine output gain. Stereo FX, when available, run after the synth and its meters. | `crates/ca72-plugin/src/engine.rs::render_voices/output_gain`, `lib.rs::process` |
| The OSC.3/noise MODULATION MIX and wheel feed the modulation line for oscillator and filter switches. LFOs, macros, pressure/timbre and velocity enter the control path. ARP changes the played notes before synthesis. | `voice.rs::FrontPart::tick`, `engine.rs`, `editor/lfo_page.rs`, `editor/macros.rs` |

The static brush shows the main audio route only. The alternate connections above preserve their distinct meaning in the legends and runtime overlays. The PHONES fixture has no hit target, and the feedback return is internal. Use the verified routing when adding any secondary brush marks.

[Source placement](proofs/source-placement.svg) uses the same 1380-wide canvas and official upper control centres as [compact](proofs/compact.svg). It approximates source separators and includes conditional positions. The [comparison table](evidence/upper-placement.csv) records all 48 upper centres in editor units and the different coordinates in the shared planning snapshot. The proposed geometry keeps every one of those 48 centres. Basin borders, raised material studies, text spacing and the route are independent of those hit positions. The lower proofs use snapshot placements checked against the source page and drawer envelopes. The ordinary rail and FX rail use their distinct source arrays directly. Full 3D hit and selector-legend agreement remains a preview requirement.
