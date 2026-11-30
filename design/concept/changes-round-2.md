# Marble Run concept revision 2

Round one reviewed `19f5644de001320bd076def31a8ad2758fbef00e`. The design keeps the same
3108-unit panel width, stock lower control geometry, original control IDs and host bindings.
Only the themed upper placements changed. Review the new round separately from the original.

| Finding | Round-two change | Evidence |
| --- | --- | --- |
| D01 · Preset name | The stock amber dot field uses the whole visible glass. The lit name is centered in that glass. | `crop-rail-and-range.png`, `layout-proof.png`, both hero sizes and `render-audit.log` |
| D02 · Keyboard range | The original dot glyphs use a pitch that fits the shallower glass. The texture is centered on measured lit bounds and sits inside the bezel. | The same crop now includes the entire range readout. Both hero and flat sizes are measured. |
| D03 · Track clearance | The three row rails and the main rail have dedicated space. The clearance check samples the rendered path against full knob sweeps, tick ends, bezel bounds and source-font outlines. | `crop-oscillator.png`, `crop-mixer.png`, `crop-filter.png`, `render-audit.log` |
| D04 · Input routing | The labelled NOISE IN and EXT IN tracks start exactly in line with their own physical IN switches. They meet at the small lower combiner and feed the bottom edge of the MIX collector. Its right outlet is a separate continuous pair. The output tap aligns with VOLUME, and the track ends in the cup labelled MAIN OUTPUT. | Frontal hero and profile, mixer and output crops |
| D05 · OSC 3 key control | Moved the cap and its caption apart in their own row. | `crop-oscillator.png` |
| D06 · Mixer print bounds | Moved both auxiliary level controls and their labels inside MIXER and placed the noise-type caption below its own switch. Removed redundant labels close to the two input switches. | `crop-mixer.png`, source pack and geometric audit |
| D07 · QUALITY | The selector says QUALITY, with the stock ULTRA, HI and LO detent order. Its indicator shows the source HI aperture in the hero. The whole selector/indicator group sits below the audio stages. | `crop-output.png`, `study-quality-{lo,hi,ultra}.png`, `static-plate.png` |
| D08 · PHONES | The real jack geometry and PHONES label sit at the canonical coordinates. The socket remains inactive. | `crop-output.png` and live-vs-bare pixel test |
| D09 · Preset navigation | The hero uses cream chevrons with 15 design units of vertical ink, centered on the caps. The flat rail shows equivalent larger chevrons. | `crop-rail-and-range.png` and both hero sizes |
| D10 · Mechanical travel | The same oblique framing stays fixed between states for each pair. White and black keys hinge at the rear, the rocker flips around its pivot, and the same plunger moves 3.9 mm through an open frame. | `study-{white-key,black-key,rocker,button}-*.png` and recorded geometry |
| D11 · Lamp states | POWER, OVERLOAD and the velocity row each have off, dim, medium and bright scene exposures. The lens uses linear emission strength. Its housing, bezel and rig stay fixed. | Twelve named lamp studies and monotonic lens-center measurements |
| D12 · Modal contrast | Modal titles, body and actions use ivory or amber on navy, with pale blue group labels. The right-side browser panel sits beneath a dimmer and the modal covers its status text. | Edit, delete, update, parameter, modulation, notices and standalone proof pairs |
| D13 · Lower bay | The flat frame extends below the lowest stock controls and captions. Both views put DECAY beside the switch and reserve its own lower line for VELOCITY. | `layout-lfo.png`, `layout-proof.png`, wheel crop and bottom clearance checks |
| D14–D18 · Finish | Shared full-height rules for the left four groups and a deliberate shorter step for amplifier/output utilities. The full range crop, consistent wheel label placement, stronger beech grain and centered tempo readout are included. Filter envelope print moves down, and a directional arrow crosses the VCA section. | Hero, profile, proof pairs and crop set |

The interactive preview, compositor-wide hit and interaction verification, per-state atlas export,
and the second independent gate are outside this concept revision. The independent concept
critic decides whether the full-build stage can start.
