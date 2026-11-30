# Same-rig part recipes

Reuse CA-72's studio_rig.py, the panel crate and the source part library. The neutral top view shows intended placements. Use a single fixed world frame and broad classroom key and diffuse fill, with restrained glossy fill and one AgX grade. Aim for an even light falloff across the pale-blue face. Check median luma across the plate boundaries and calibrate shadow-catcher cells to zero alpha on all four edges.

The proposed sheet is 540 mm wide at 3108 drawing units, or approximately 0.174 mm per unit. Paint 2 mm aluminium with a fine satin powder finish around .58 roughness and zero coat. Screen-print matte navy design and subsidiary steel-blue lines. Keep the fit trimmings flush, with symmetrical eased rails and a pale satin nickel edge. Render directly from print textures at least 5376 px wide. Use reference materials from [references.md](references.md).

| Part | Mesh or material | State plan |
|---|---|---|
| Continuous pot | Dark matte nylon grip with shallow axial flutes, flush skirt, satin ivory pointer insert. Source larger pitch-knob footprint. | Reuse CA-72 knob shader and tune 49 angles, exact pivot and fixed-shadow off-body blend. |
| Selector | Distinct cap and collar under the source-shaped click legends. | Exact four/six-position stops, separate timed or continuous overlays where source allows. |
| Rocker / POWER | Low matte ivory and ink-blue surfaces, one hinge and recessed key well. | Animate both tilt positions along each source-defined axis. |
| Three-position toggle | Satin nickel stem and nut with a dark cutout. Across for priority and LFO mode, upright for Quality. | Model all three detents and accompany them with independent lit states. |
| Button or tab | Thin eased cap, amber backlight only as source applies. | Real 0.8 mm cap travel, hover, released, pressed, selected, disabled. |
| Piano keys | Ivory natural with source notches and graphite-blue asymmetric accidentals. | Separate white/black released and depressed hinge meshes, 4.0/3.2 mm proposed drop at nose. Disabled/hover rendering as required. |
| Wheels | Ribbed grip in its own cutout. | Spring return for pitch and persistent mod position. |
| Active jack | Machined satin collar with matching thin coloured bushings. Velocity yellow, LFO blue, macro red. | Reuse source colour logic and live cable placement. No source-jack cable baked into plate. |
| Dormant PHONES | Gray dim receptacle, 68-unit diameter of native official fixture. | Separate study only. |
| Lamp | Amber or reddish translucent dome in dark bezel. | 0%, 22%, 55%, 100% linear-light compositor states, with bezel preserved. |
| Quality window | Smoked glass, no baked readout. | Preserve source LO hamster/hamster-wheel animation, HI amber lamp, ULTRA Tesla coil and iris. Fixture study uses source LO and HI art plus an ULTRA silhouette. |
| Readout/scope | Flush dark glass with simulated amber elements. | Pinned dot-matrix and seven-segment geometry, source traces and LED timing. |
| Screws, trims and grip | Flush satin screws, eased edge ending in a three-cut grip. | Bottom-right grip follows full and folded window bounds. |

The pinned glyph source is plugin-kit-materials and CA-72 strip/worn.rs. Proposed roughness and travel are reversible. Compare actual native materials, travel, edge clearances, diffuse shadows and specular response against the drawing and reference evidence before the concept review.
