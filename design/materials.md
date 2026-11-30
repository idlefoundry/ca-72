# Surface finishes and travel study

The source studies propose a part language and travel in panel coordinates. Use a
single flat orthographic camera and one world-space Cycles rig with AgX for the
production proof. Use the same material parameters for the hero, all surfaces,
all moving parts, and the matched state studies.

| Part | Design | Production starting point |
|---|---|---|
| Jigsaw face | Flush steel plates with opaque ochre, coral and cerulean vitreous enamel. The deep-blue outline is ink along a seam. | Satin sheen, roughness 0.54–0.62, zero clearcoat, subtle fine grain. A shallow matched edge break across each butt joint. |
| Domes and detent selectors | Matte warm ivory phenolic with a recessed blue-black witness line. Large and standard sizes share a section profile. | Roughness 0.56–0.65, zero clearcoat. Keep the pivot and cast shadow stationary as the witness rotates. |
| Rockers, tabs, and lever | Ivory phenolic caps and bead-blasted metal lever. Smoke-tinted amber tab inserts only in lit states. | Cap roughness 0.55–0.63. Seven degrees of rocker tilt, 0.9 mm rail or tab throw, three discrete lever stops. |
| Piano keys and wheels | Warm ivory naturals, blue-black accidentals, satin grip ribs and a recessed wheel well. | Starting reconstruction scale 0.15 mm per drawing unit, 4 mm white and 3 mm black front travel about the rear hinge. Keep natural stems and offset accidentals. |
| Trim, grip, screws, and jacks | Low-sheen blue-grey shell and brushed steel fasteners. Polished metal restricted to contacts. | Shell roughness 0.54, satin steel 0.35, contacts 0.27. Retain the dimmer source appearance of the dormant jacks. |
| Glass and emitters | Smoked glass with amber source bitmaps and segment shapes. Reuse CA-72's hamster, HI lamp, and ULTRA coil art inside the source shutter geometry. | Dark wells and local specular response only on glass and emitters. Bring up the emitters and spill in linear light. |

Use three separate textures for enamel albedo, roughness and bump with a minimum
width of 5376 pixels for a 3840-wide render. Save the unlit plate and glass as
separate layers from the glows, live readouts, switch settings, user cables and
QUALITY aperture. The vector parts board shares the panel colors and top-down
projection. Its side elevation shows the common hinge and exaggerates the
vertical travel so it is visible. Inspect the labelled released and depressed
white, black, and rail key parts at the same scale in the eventual render rig.
