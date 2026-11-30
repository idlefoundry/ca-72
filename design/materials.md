# De Stijl Grid material and part recipe

These are starting shader inputs for the concept model. Adjust on a shared swatch board with the whole instrument's lighting and export settings. Hex values are sRGB targets. Convert them to linear albedo once at the shader input. Judge the finished white, red and yellow planes together after AgX.

| Part | Construction | Cycles starting values |
|---|---|---|
| White body and panel | White satin enamel over folded steel, shallow return lip, smooth 0.25 mm edge breaks and symmetric trimming | `#F4F1E8`, metalness 0, roughness 0.62 ± 0.025, coat 0. Use 0.02 mm bump at roughly 0.20 mm grain pitch. |
| Red and yellow planes | Same steel, enamel and plane as the white ground. Crisp mask edges at the filter sweep and output header. | `#D84B3B` and `#F1CD47`, same roughness and micrograin as white. One contiguous field per colour. |
| Black bars and legends | Carbon screen print on enamel, with square terminations and hairline panel divisions | `#1D1D1B`, roughness 0.70, coat 0, relief under 0.01 mm. Generate albedo, roughness and bump at 6144 px wide from one vector source. |
| Knob and selector | Eased round phenolic cylinder, short functional grip and ivory witness mark. Selector has the same family of caps with distinct source detents. | `#252421`, metalness 0, roughness 0.59 ± 0.03, coat 0. Keep skirt and witness visible against the white ground. |
| Rocker, button, toggle and wheel | Square phenolic rocker and button, actual hinge or cap travel. Wheels have straight functional ribs. Toggle lever and pivot retain source travel. | Phenolic as above. Satin nickel pivot `#A8A7A1`, metalness 0.88, roughness 0.38. Keep individual bezels flush with the face. |
| Glass, lamps and jacks | Smoke glass recessed flush. Satin nickel jack rim and dark socket. Lamp has a small dome with a recessed bezel. | Smoke `#302922`, roughness 0.30, small controlled highlight, dark interior. Use linear-light lamp/cell rendering from the compositor. Power, overload, QUALITY and velocity remain live. |
| Keys | Warm white satin mineral-filled key cap and charcoal black key. Keep keyboard geometry and source offsets. Model a hinged release and depression for both types. | White `#EAE6D9`, black `#272624`, metalness 0, roughness 0.54, coat 0, minimal grain. The state difference comes from travel and lighting. |

Use metric, closed-manifold Y-up parts with each base at Y=0, and pointers along −Z. Start with `tools/panel-3d/studio_rig.py`, 0° orthographic, AgX, common exposure and a single broad diffuse source plus restrained shared glossy response. Keep the world frame fixed across the scene, sprite exports and later studies. Measure adjoining enamel on either side of seams under this same grade. Adjust the lighting and common material before final calibration. Use the existing QUALITY artwork and display glyph pipelines.

The study sheet must include pots, selectors, rockers, momentary buttons, toggle positions, wheels, both key materials released and depressed, jacks, lamps, screws, glass and grips. Include dim PHONES only in a separately labelled dormant-fixture study. Clear the static plate of live positions, selections, values and cables. Separate atlas visuals from interactive hit bounds, retain stock hit dimensions, and use the existing shadow and sprite calibration rather than adding a second renderer.
