# Pressure Hull fabrication and rendering notes

The exterior is a shallow titanium instrument case with two equal 15-unit edge trims. The upper bulkhead carries five recessed, clipped-corner chambers. A continuous titanium web carries the controls beneath each viewport. At the OSC MOD and OSC 3 CONTROL boundary, jog the web to preserve access. The filter chamber extends down at its left for MOD and keyboard tracking while the amplifier sits below the filter’s contour area. Keep the POWER and QUALITY column outside the audio path. Use its existing three-state scene for the hamster wheel, HI lamp and ULTRA shutter and coil.

## Cross section and placement

The front elevation and section are in [proof.svg](proof.svg) and [deck.svg](deck.svg). Treat 1 drawing unit as 0.25 mm for modeling and keep the width and state coordinates unchanged in the proof. Five header windows are defined by their outer seat rectangles in drawing units.

| Chamber | Outer seat (x,y,w,h) |
| --- | --- |
| Oscillators | (515,25,478,69) |
| Mixer | (1196,25,540,69) |
| Filter | (1935,25,536,69) |
| Amplifier | (1972,581,512,48) |
| Output | (2635,25,258,69) |

Recess the aperture into a 3 mm depression. Use a 2.4 mm clear acrylic slab with an 0.45 mm outer bevel and a clear, flat middle. Seat the pane above a blackened legend carrier. Draw the title on that carrier and keep the readable optical zone free of emission, heavy reflections and visible fasteners. Below the pane’s bevel, use a dark nitrile face seal with a shallow compressed cross section. Expose a roughly 0.7 mm band in the elevation. Fit a thin titanium lip flush with the deck. Add just one 0.6–0.9 mm cyan segment to the dark seam below each header. Keep it out of the active controls and out of the audio arrows. Lower page partitions use occasional short segments of the same diffuser. A dim physical reflection at the bevel can show the depth without tinting the pane center.

For narrow views, keep the existing clear apertures and move the seal and highlight outward only where there is room. Preserve existing display cell pitch. Rail buttons have a low cap with a satin rim over a mechanical stem, a full opaque label face and visible press travel. The existing 62-unit rail key hit basis and hit margins stay intact. Use the installed URW Gothic Book/Demi for print, with 24–31 drawing units as the proof’s regular label range. In the production comparison, measure the actual glyph ink centering and use the editor’s large-lettering layout. Keep the shipped numbers, detent symbols and button legends where the proof uses short labels or schematic ticks.

Recess the PHONES sleeve and the modulation sockets into turned metal shoulders with black insulating cores. PHONES keeps its source inset and disabled treatment. For the macro, LFO and velocity jacks, machine the seal groove into the top edge of the shoulder. Add no broad collar to the velocity or LFO control area. Keep plug, ring and cable overlays live. The host input is a printed route legend by the existing EXT controls.

## Material recipes

These are look-development starting values. Hex codes are sRGB swatches. Noise amplitudes refer to local microtexture, with tiny features filtered at editor scale.

| Part | Finish and shader |
| --- | --- |
| Hull web and lower trays | Bead-blasted anodised titanium. #303D43, metallic 1, roughness 0.45–0.52, anisotropy 0.16, no clearcoat. Use 0.04–0.12 mm blast grain at 3–7 μm bump height, softly filtered. |
| Pocket walls | Dark oxide titanium, #19262C, metallic 1, roughness 0.54. Keep a dark seating edge and no painted plastic sheen. |
| Seats, sleeves and tool cuts | Exposed turned titanium, #617078, metallic 1, roughness 0.24–0.34. Use radial brushing on round sockets and grain along straight seats. Limit the brightest highlights to narrow facets. |
| Acrylic | Clear optical PMMA, IOR 1.49, transmission 1, roughness 0.04–0.09. Keep volume absorption slight and neutral. Use #0C171B as the opaque backing, with #F1F3EB and #B9CAD0 for the print. |
| Seals and insulators | Nitrile #10191C, metallic 0, roughness 0.73–0.84, no clearcoat. Separate it from the metal using contour and roughness rather than bright color. |
| Moving hardware | Titanium knobs with cut flutes and an ivory witness inlay. Switch caps and keytops in satin polymer, with low specular contrast, zero coat and different roughness from the turned rings. Key hits continue to use the existing natural-key polygons and black-key precedence. |
| Light and display | #55D7DB for the seam diffuser only. Existing lamps, amber dots, segmented values, learn states and user-configurable source colors keep their functions and dynamic rendering. The concept depicts sample readings with SVG text. Production uses the existing glyph generators. |

At render stage, reuse `tools/panel-3d/studio_rig.py` in instrument coordinates for every face and sprite, with its AgX grade and zero-degree orthographic camera. Reuse the exporter, shadow calibration and `ca72_panel::panel3d` compositor. Derive texture dimensions at ≥1.4× native output width. Export closed metric parts, calibrate sprite borders and shadows, and use linear-light lamps and dirty rectangles. Calibrate seams against adjacent diffuse plates without per-page relighting. The 4K full preview should follow its own final drawing geometry, while the upper and lower component exports share the same pixel scale.
