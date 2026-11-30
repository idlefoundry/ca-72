# Pocket Instrument materials and lettering

Treat these as starting values for the first hero study. Palette values are sRGB swatches. Convert to linear for shader inputs.

| Part | Construction | Cycles starting point |
| --- | --- | --- |
| Face and bay | 2 mm bead-blasted aluminium, `#C7CBCB`. Small edge break, shallow dark etched borders, symmetric 32-unit face margins. | Metallic 1, roughness 0.49 ± 0.035, isotropic fine micrograin, no coat. Start with 0.09–0.18 mm grain scale and 0.015 mm bump distance. No wear field. |
| Fasteners | Four flush neutral stainless heads, `#A4ABAC`, with dark straight slots. Same finish family as face. | Metallic 1, roughness 0.38, gentle edge catches, no coat. Centre at (64,65), (3044,65), (64,902), (3044,902), all radius 12 units. |
| Rotaries and selectors | Graphite ABS, `#333A3E`, short fluted caps with pale witness strokes. Neutral metal is visible at the cut edge of the plate. Geometry stays inside the existing dial envelope. | Metallic 0, roughness 0.58 ± 0.035, IOR 1.46, no coat. Reserve distinct pivots for smooth pots and selector atlases. |
| Keys, rockers and wheels | Graphite cap family with pale legend ink. White and black piano keys retain their distinct contrast and profiled outlines. | ABS roughness 0.55, no coat. Model rocker pivot, toggle travel and piano hinge; retain the native cap hit padding. |
| Ink | `#21272A` labels, `#737B7C` rules, `#F1F2EE` on dark caps, `#C74B18` for the one forward route. | Roughness ~0.64, metallic 0. Ink and neutral etching live in plate texture maps. Keep bump low enough that the lettering edge stays sharp. |
| Glass and status | Smoked wells, `#191E21`. Plug-in-supplied amber dots and seven-segment digits, plus live colour for existing feedback and meter cues. | Tight edge catchlights. Composite emission, brightness and glyphs at runtime. Reuse the approved hamster wheel, amber lamp and Tesla coil states. |

Use the existing shared `tools/panel-3d/studio_rig.py` world coordinates, AgX and a broad softbox. Start at flat 0° orthographic. Material scale can start at 0.12 mm per drawing unit, about 373 mm wide. Keep the same world, exposure and grade through every plate and state. Static print maps should be at least 5376 pixels wide for 3840 native output. Check at least one labelled seam across a bay transition and a switch-to-knob seam before scaling the scene to all surfaces.

The upper proof uses 19-unit legends and 15-unit fine print, the current standard sizes in `art::Lettering`. Preserve the 22/17-unit LARGE variants, shared 44-unit seven-segment digit pitch and source glass/dot metrics. At 1380 logical pixels, the nominal 19-unit legend is 8.44 px and a 124-unit knob hit diameter is 55.06 px. Big stage titles are 38 units. Measure the actual ink bounds when centring captions, especially rocker and glass text. The SVG text is an annotation and placement aid, so it uses a font fallback if URW Gothic is unavailable in the viewer.
