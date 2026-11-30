# Materials and part recipes

Reuse the pinned CA-72 `tools/panel-3d` studio, cabinet and switch builders, texture
export, shadow calibration and `ca72-panel::panel3d`. Use the existing locked
plugin-kit material and display helpers. Build at flat orthographic 0°, in meters,
with closed manifold Y-up GLBs, bases at Y=0 and knob pointers at −Z. Reuse the
existing world camera and diffuse/glossy rig for plates, parts, hero and crops.
The SVG gradients are shape/contrast indications for this draft.

| Part | Physical recipe and state requirement |
| --- | --- |
| Enclosure | Folded 1.5 mm steel with 1.5–2 mm external bends, shallow return flange, even rails, hard seam at the panel/toolbar boundary. Mount two slotted captive screws in the rail. Keep the face continuous between printed blocks. |
| Hammertone | Blue-grey binder `#50636D`. Start with 2–5 mm irregular cell contours and a fine 0.15–0.35 mm pigment scale. Bias albedo by ±6% at cell boundaries, roughness around 0.51 with ±0.05 variation, and relief at 25–60 μm. Keep the substrate and coating shaders separate. The 80–100 μm manufacturer film recommendation sets the scale, not the apparent height of each cell. Use one world-space phase at joins. |
| Screen print | Opaque ivory, lower contrast blue-white Czech, and ochre routing ink. Keep fine hammertone bump from displacing glyph outlines and avoid a second treatment at joins. Export vector-derived PBR print maps at 5500 px or wider for a 3840 px face. |
| Hex pot | Dark moulded phenolic, a softened six-flat skirt and shallow recessed crown. Standard 21 mm and large 26 mm starting footprints, 0.5 mm mould radius, roughness 0.42–0.53, subtle mould flow and ivory witness in a shallow groove. No clearcoat. Scale the part from its supported hit and caption clearance. |
| Chickenhead selector | Original tapered nose and broad tail with a raised top ridge, 20–23 mm swept diameter and bevel. Give the pale line clear endpoint contrast. Use a proper shaft pivot and the exact source detents, including the distinct continuous waveform and timed variations. Keep rotation within the body envelope. |
| Lever, rocker and keycap | Captive toggles and short phenolic rockers, no ornamental subplates. PA/phenolic cap roughness 0.48–0.58, muted switch bezel. Separate cap and well, and rotate the cap on its hinge or translate the momentary cap through actual travel. Include neutral, held, pressed and sourced lit/dim states. |
| Wheels and keyboard | Reuse CA-72's wheel geometry and source key bed/offsets. Ribbed dark satin wheels in flush openings, warm ivory natural keys and graphite accidentals. Natural rear notches follow adjacent accidentals. Render both key types released and hinged down with occlusion and travel visible. |
| Jack and screw | Turned satin nickel jack bush with a narrow fastened edge and dark socket. Keep plugs and cables runtime-drawn. A separate de-energized PHONES fixture study records the source's intentionally dormant part. Slot fasteners have a shallow screw cut and satin edges. |
| Lamps and displays | Smoked amber glazing held by a shallow flush steel cutout. Preserve each source dot and seven-segment cell, and use reference CA-72 QUALITY parts with the shutter, wheel, amber lamp and coil. Model a lens and dark bezel for POWER/OVERLOAD and the velocity strip. Use linear-light emission and check 0/22/55/100% against retained bezel detail. |
| Drawers and menus | Common blue-grey steel edge and dark display glass. Thin folded lip for real pull-down drawers, flat floating UI for menus and fields. Keep cursor, search, selected rows, values, fault states, help and menus in their live layers. |

Colour/rig measurements, angular cell art, exact inlay heights and worn textures belong
to the authorized material study. Begin with the [parts and travel drawing](proofs/parts-and-travel.svg).
Use the same rig for each solid part and for released/depressed comparisons. Keep
physical materials at inspection scale without clipping shadows onto the labels.

Relevant construction references and period scope photographs are linked in the [brief](brief.md).
