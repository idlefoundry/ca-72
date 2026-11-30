# Materials and routing

| Part | Concept finish and later modeling requirement |
| --- | --- |
| Tray and solid label lands | Brushed brass, warm face `#A98147`, bronze recess `#302419`. Use subtle anisotropy and patina. Roll the outside rim and cut the star lattice through the flat bridge lands. Keep the metal sections flush. |
| Stage beds and lower bays | Satin teal enamel `#123B3C`. Use rough diffuse enamel with no clearcoat or under-text grain. Share one material and one lighting/grade across the plates. |
| Pots, selectors and wheel | Brass crowns, dark molded or phenolic skirts, pointer inlay. Use the source small/large pots, selector skirts and actual detents. Keep the wheels matte with source travel. |
| Rockers and buttons | Rocker and three-position toggle travel follows the mounted hinge. Use machined bronze keys with restrained edges. The hardware elevation shows the stock physical roles. |
| Glass and indicators | Neutral glass apertures on the static plate. Amber driven jewels with dark bezels. Reuse CA-72's hamster, amber and Tesla illustrations for QUALITY. Preserve the source unlit state and shutter. |
| Ports | Active mod/velocity/macro ports remain real routing controls. PHONES is a dim round opening. GLIDE and DECAY are dim hex-nut fixtures with source cap colors, hole geometry and 0.5 opacity. |
| KEYS | Natural and sharp keys retain the 44 source positions, the source offsets and white-key notches. The side elevations show separate released and depressed geometry about the same rear pivot. |
| Displays | Amber dots and seven segments are sampled from the source masks. Leave slide positions, cursor, values, selected states, cables and lighting on live layers. |

## Signal paths

1. Oscillators 1–3 enter their own mixer switches and gains. Noise enters the same mixer via its type, switch and gain, and External Input through its switch and gain. Thin bridges from the oscillator rows join the wider star path at the mixer.
2. The ladder receives the mix. Its filter envelope and keyboard tracking sit next to the filter bay. Follow the arrow and the down-run from the lower edge of the filter to LOUDNESS / VCA, then follow the right run up to MAIN OUTPUT. The return runs underneath the VCA and back to External Input upstream of the mixer. It follows `voice.rs`'s `j.ext + self.feedback * self.fed_back` and `self.vca.signal(y, d)`. This is an internal, per-voice return before the voice sum and main output gate.
3. The `engine.rs` main gain and fade follow the voice sum. Production standalone can pass that result through the optional effects host in `lib.rs`. The standalone FX drawer identifies this separate path.
4. Modulation Mix feeds oscillator and filter modulation, with its controls in the performance bay and at the destinations. The narrower perforated line identifies that branch. The left velocity outlet, LFO OUT and macro ports use the source modulation actions. The LFO → cutoff image illustrates one user-created cable on the live layer. The fixed star apertures do not take pointer events. PHONES, GLIDE and DECAY retain their source-inert appearance and behavior.

## Placement assumptions

Use the shipped Worn arrangement at 3108 × 1775 drawing units and a 1041-unit compact height. The 1380-pixel fallback is 788 px high expanded and 462 px high compact. The full-width vector proof is 3840 × 2193 and the compact proof is 3840 × 1286. These are the stock window proportions retained for the draft. A future native pack can use additional space to resolve inherited hit-bound intersections while maintaining source target sizes. Use the same 0° orthographic rig, fixed exposure and physical plate/material library for subsequent Blender work.
