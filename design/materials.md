# Freighter parts and finish

Use the flat orthographic scene and `tools/panel-3d/studio_rig.py` in world coordinates. Build the upper panel, dock, displayed drawer and state studies at their actual coordinates. Start with a 680 mm chassis width (0.219 mm per drawing unit) and 2 mm molded wall thickness. The bay radii are molded transitions inside one shell. The deck strip, sockets, glass, moving parts and fasteners carry the physical seams.

| Part | Construction and sample targets |
|---|---|
| Ivory chassis and control bays | `#d7cfb3` molded ABS, roughness 0.62–0.71, zero coat, grained at 0.20–0.42 mm and bump no higher than 0.035 mm. Scuff only high points, where hands or tools would rub. Lower roughness there by about 0.09 and keep scratches outside glyph boxes. |
| Yellow isolation service door | `#e3b33e` through-colored ABS, roughness 0.59–0.66, shallow draft and 1.2 mm edge breaks. Print `#343b31` hazard stripes along the flush seam. |
| Dark bulkhead and rail | `#262d2b` powder-coated aluminum. Nonmetallic paint, roughness 0.64 with fine grain. Expose metal only at a few worn corners. Equal side rails and recessed cross-head fasteners. |
| Conduit and grease pencil | 1–1.5 mm recessed channels in charcoal nylon. The schematic is printed into the albedo. Grease pencil above it uses a broken wax stroke and angled arrowheads. Leave clear gaps at bay divisions. |
| Deck strip | Warm pale resin diffuser recessed behind the upper lip and lighting into it. Hold spill constant at page edges. |
| Tuning pot and selector | Black nylon skirts and radial flutes. Satin roughness 0.52–0.60, zero coat. Flush light pointer insert. Preserve all selector detents and CA-72's stock waveform and range legends. |
| Rocker, toggle and transport key | Recessed charcoal pockets. Rocker tilts roughly 6° around its hinge. Toggle sits in a machined nickel nut with three distinct lever positions. Transport key travels 1.0–1.4 mm with cap bevel and shadow following it. |
| Wheels and keyboard | Rubber around the wheel drum, roughness 0.77–0.84. Natural keys in ivory ABS, accidentals in graphite phenolic. Preserve the source key spacing and cut-outs. Press moves a physical hinge under the rear retainer. |
| Route socket and PHONES | Brushed nickel `#8c9388`, metallic 0.9, roughness 0.33–0.43. Recessed nylon insert. Use shared jack geometry as a starting point. Keep dormant PHONES in the separate study. |
| Pilot, OVERLOAD and velocity | Smoked tinted epoxy in dark bezels. Use `render_lamp_linear` over the modeled bezel at 0%, 22%, 55% and 100%. Keep overload amber and the ten velocity lenses discrete, with source velocity color semantics. |
| QUALITY well | Three live fixtures from `ultra.rs`. Reuse the worn hamster wheel and moving hamster, HI lamp and ULTRA Tesla lens. The SVG study reduces them to silhouettes. Preserve the hidden state, raised/lowered transitions and source light response. |
| Green glass | Dark `#10271c` lens, narrow lip and green phosphor `#a6e6a0`. Rail, TEMPO, macro names, FX titles and source matrix screens use the exact dot bitmap. Global, EXP and ARP numeric readouts keep CA-72 segment masks, pitch, decimal dot and skew. OCTAVE/range use the source text behavior. |
| Resize grip | Cut three grooves into the shell. Maintain the expanded 90 × 60 rectangle and the fold's 44 × 44. |

Export directly at 3,840 px wide with at least 5,376 px albedo and print textures. The proposed full geometry is 3,840 × 2,193 with the dock and 3,840 × 1,286 at the fold. These sizes follow the retained editor aspect. Draw hardware state, live glyphs, QUALITY content, lamps and active cables in compositor layers. The SVGs show placement and part travel. Material roughness, physical shadows and emission require the common-rig renders.
