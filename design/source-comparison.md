# Signal flow and placement comparison

Base `a561a27e135c699823a4360534b3fca5af26348a`. The [matched-scale drawing](proofs/source-comparison.svg)
places proposed control-seat rectangles at the official and Whiplash centers. The [upper
placement table](proofs/upper-placements.tsv) gives both centers in the same 3108-unit frame.
The stock layout uses a face-relative origin, so stock y values include the 130-unit face
offset. The rectangles compare location and the proposed reservation. The stock hit
resolver remains the authority for exact shapes, including clickable selector legends.

| Path | Source evidence | Drawing |
|---|---|---|
| Oscillators and noise to mixer | `ca72/src/voice.rs` 2589–2747. Oscillator and noise channels build the loaded Norton mixer bus. Oscillator 3 and noise also feed modulation. | Three oscillator rows and the noise type sit under SOURCES. The MIXER column has OSC 1–3, NOISE and EXT INPUT with their switches. The first stem chevron points into that column. |
| External input and feedback | `voice.rs` 1827–1844, 2448–2523, 2530–2563. External voltage enters via the preamp. Per-voice feedback returns to this stage through the supported delayed or internally closed path. The overload detector follows the external preamp. | FEEDBACK and OVERLOAD sit beside the external channel. The bronze line reads in the forward direction. The optional return is explained here and can remain in help. |
| Mixer to filter | `voice.rs` 2748–2785 and 2918–2955. The mixer bus enters the filter. Cutoff, contour, key tracking and modulation drive the control node. | FILTER has cutoff/emphasis/contour amount, mode, poles, key tracking and filter modulation. Its three envelope controls sit in the Filter Contour band. |
| Filter to amplifier | `voice.rs` 2918–2955. The backend advances the VCF and then passes its output to the VCA, with quality-dependent rates. A-440 follows the VCA output stage's path. | AMP marks the fourth bud. Its Loudness Contour is local. The A-440 switch stays in the output section, apart from the oscillator bank. |
| Amplifier to Main Output | `ca72-plugin/src/engine.rs` 3502–3537, 3612–3636, 4820–4835. The engine combines voices, applies main gain, auto-gain correction and power fade. `ca72-plugin/src/lib.rs` 1133–1179 publishes synth meters and then processes available standalone FX. | The last bud marks the shared MAIN OUT. The FX rail and drawer appear in the standalone variant. The headphone graphic is dim source-supported furniture, with no editor hit action. |

## Placement choices

- Keep the plug-in's upper/rail/full heights of 925/1041/1775 drawing units for the SVG
  pass. At 1380 logical pixels, the full SVG is 788 pixels high. At the 860-pixel minimum,
  compact is 288 pixels high. A 3840-pixel full SVG at this aspect is 2193 pixels high.
  The native export needs to confirm the preview pack's actual aspect. The faithful pack
  uses different artwork dimensions.
- Keep 24-unit walnut cheeks on both sides. Give the stem and heading inlays the first
  130 units. The relocated upper seats start below them. Keep the original main rail's
  hit pitch and the source plug-in/FX positions. The planning replay retains the snapshot's
  dimensions or restores official rocker, wheel and quality-toggle footprints where the
  snapshot undersizes them. Selector legend hit boxes and their exact source ordering remain
  a live geometry requirement.
- The browser proof uses the four source glass apertures from `presets/drawer.rs` and
  uses the left/center/right functions already available there. The FX picker uses the
  source 1480×540 plate, first-slot anchor and ordering columns. Settings opens from
  the rail's right edge and the source places Audio & MIDI in a centered modal. Fixture
  text is illustrative.
- Keep static plate exports to materials, engraving, inlay, apertures and fixed bezels.
  Default artwork is shown with dark windows and unenergized lamps. Lit ranges, menu
  contents, preset names, effect rows and patch depth are live compositing examples. The
  seven-segment sample replays `strip/worn.rs`'s segment table and pitch. The source
  dot matrices use the pinned `plugin-kit-materials::font::glyph` table.
- English menu names keep their original meaning. Original hand-cut initials emphasize
  the signal path. The wood figure and glass translucency remain tonal proposals until
  actual rig renders establish them.
