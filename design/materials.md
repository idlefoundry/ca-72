# Physical recipe

Dimensions below are modeling starts. Use a 520 mm chassis across 3,108 drawing units and preserve each drawing-space hit area. Place final parts in the CA-72 rig's shared coordinates. The vector samples in [parts.svg](proofs/parts.svg) describe construction and travel.

| Part | Material and construction |
| --- | --- |
| Surround and rail | Pigmented mineral-filled composite, with 0.6–3 mm irregular pale and coloured chips exposed in a single satin lapping plane. Mill both rail ends to the same width. Add a dark 0.6 mm divider flush to the surface. Keep fragments out of the printed fields. |
| Terrace fields | 0.8 mm matte HPL on folded metal-backed carriers. Step the field edges in plan, with a 1.2 mm shadow detail from the narrow core edge. Seat components directly on the laminate. Use two-pass dark ink and silkscreen texture at least 5,376 px wide for the 3,840 px face. |
| Knobs and selectors | Satin molded nylon, 14–18 mm across and 8–12 mm high. Four rounded flutes and a two-shot cream witness bar. Broad satin crown with a 1 mm fillet. The selector has a low flattened wedge and a deeper grip at the witness end. Respect the current source detents and print scales. |
| Switches and toggles | A 1.2 mm matte dark bezel set flush. Rockers hinge about an axis at mid-body and tilt about 8° either way. Toggles use a satin bead-blasted bush with a thin polished lever and every stock lever pose. POWER uses the same pivot principle in a tall cap. |
| Buttons, tabs and octave keys | Warm nylon square caps on amber diffusers. Travel 1–1.4 mm, with a darker exposed sidewall at rest and distinct tilt on hinge types. Use separate release, press, hover and selected overlays as available in source. |
| Wheels and keyboard | Satin acetal wheels with fine ribs in recessed slots. Keep stock Pitch line, Mod dot and detent behavior. Make the keyboard from ivory and plum satin keycaps over a common hidden hinge rail. Rotate around the rear datum so the front moves by 2.5 mm. Preserve the stock black-key offsets and cut-outs. |
| Windows, lamps and jacks | Recessed smoked acrylic with satin edge walls. Draw stock amber dot-matrix and segment content over the glass. Reuse the original LO hamster, HI amber lamp and ULTRA Tesla coil artwork. Overlay LED die and dome contribution in linear light while holding the bezel. Jack sockets use a thin brushed ring and a shadowed bore. The PHONES ring is a dormant fixture study. |
| Fasteners and grip | Four shallow slotted inserts with flush heads on the outer strip. Three narrow routed slots for the bottom-right grip, repeated at the compact edge. |

For material and state review, put the main instrument and the close-up cameras on the same world axes. Use the existing `tools/panel-3d/studio_rig.py` as the starting rig. Keep one bright broad key and broad fill, controlled highlights with AgX, and one exposure for each plate, state and crop. Use the existing atlas and shadow calibration tools. Export moving parts separately, including snapped states, dial atlases and released and depressed keys. Bake silkscreen and unlit apertures into the face. Draw live state in the existing CA-72 compositor.
