# Fabrication and rendering recipe

Use the existing CA-72 `tools/panel-3d` studio rig, exporter and shadow calibration as
the starting point. Proposed fabrication dimensions describe the concept. Set the final
metric scale once, before creating parts, and preserve drawing coordinates at export.

| Assembly | Geometry and finish | Runtime layer |
| --- | --- | --- |
| Case | Two equal folded 1.5 mm steel returns on a black enamel shell. Break exposed edges by 0.4 mm. Thin charcoal fields are flush ink on the face. Roughness 0.52–0.62, nonmetal enamel, no clearcoat. | Face |
| Diagonal strap | 2 mm steel, oxide-red baked enamel, with a crisp folded edge. The bright edge comes from the profile and lighting. Use four 4 mm exposed fasteners per stage cleat and a single fastener line where the strap spans a gap. Fine metal abrasion stays on edges and fastener heads. | Face |
| Fasteners | Cold-headed rivet profiles and slightly chamfered cleat bolts. Dark zinc or black oxide, directional roughness 0.35–0.48, exposed rim 0.25–0.32. Avoid a bright ring around every cap. | Face |
| Rotary parts | Two pot sizes with rolled steel skirts, matte phenolic grip, engraved ivory witness line and subdued metal edge. Pressed-metal selector blade on the same spindle. Scan the source ranges and detents before generating sprite frames. | Angle atlas and locked cast shadow |
| Rockers, toggle and timing keys | Folded steel slot frame and phenolic roller or pressed cap. Rockers pivot about a pin, lever toggles have three source-defined angles, buttons travel roughly 1.2 mm. Retain timed-note and waveform glyph data from the existing panel. | Neutral pocket, moving cap and live legend/light |
| Wheels and keys | Wheels are ribbed dark phenolic over steel hubs. Natural keys use matte warm-ivory resin, accidentals use satin charcoal phenolic. Keep the stock notch/offset geometry and real pivot, with a target 3 mm or 5 mm front drop for the accidental or natural key, respectively. The side section in the proof shows intended travel. | Moving key and wheel atlases |
| Jacks | Blackened steel collars over a shallow counterbore. Preserve mechanical depth at the opening and no connection state on the plate. GLIDE, DECAY and PHONES get their own source-backed dormant study. | Physical sleeve, live patch state separately |
| Glass and indicators | Recessed smoked glass and dark lip over the stock seven-segment cells and dot arrays. Give pilot and overload jewels a distinct unlit dome, with linear-light drive and preserved bezel. The velocity meter has ten lamps. Use the existing QUALITY hamster, lamp, and Tesla artwork as the reference and preserve its shutter behavior. | Aperture and bezel fixed, all live content composited |
| Rails, lower bay and overlays | Match black folded shells across both trims. Apply the angled cut at the face and keep control rectangles level. Mount subordinate drawers within the same rig. Inset overlay windows keep one crisp border with warm ivory text. | Rail/body fixed, drawers, texts and selection live |

Start with a single grazing key from the upper left and a lower-energy diffuse fill. Use
one world frame, camera at 0° orthographic, AgX grade and fixed exposure. Position the key
to show the folded lip and leave enough fill for lettering. Check luma at every adjoining
plate, then tune the directional catcher envelope, zero the atlas cell borders and protect
body pixels. Freeze only after the steel reads as satin, the red stays red, and legends
remain legible beside all state shadows.

Render the same geometry to 3,840 pixels of width and use at least 5,376-pixel ink maps
for native export. Reuse `ca72-panel::panel3d` for scene compositing, stock glyphs and
buttons, and the existing dirty-region path where applicable. Crops should show adjacent
knobs during rotation, LED drive at several values, every detent, pressed states, and
uninterrupted grain at the rail and bay seams. Both the plate overview and detached state
studies use the same proposed parts.
