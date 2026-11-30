# CA-72 Silver-Face Receiver ’78

Themed concept for the dedicated preview of idlefoundry/ca-72. All editor and standalone surfaces are in scope. This is an original design, based on origin/main, with no base theme.

The verified entry from ~/plugin-ui-themes/inputs/themes-50.md reads:

> 18. **Silver-Face Receiver '78** ★(2: O G). Brushed silver or champagne aluminium, a blue backlit dial window, fluted knobs. **Flow:** a glowing bar in a long dial window moves through the stages, with meters at the output. **Best:** CA-72.

## Face and hierarchy

Use a single horizontal satin silver face (#C5C6C1) with shallow chamfered edges, symmetrical charcoal end trims (#272D31) and dark printed legends (#1D252A). Set the long recessed dial under blue-gray glass (#101E2D at rest), with cool blue illumination (#79C9F3) and pale ticks (#B9D9E6). Use shallow fluted aluminum skirts with darker bead-blasted caps and one off-white witness slot. Reserve amber for existing CA-72 indicators and dot-matrix glyphs, and preserve the original segment shapes and colors of numeric readouts. The design takes no product names, dial scales or distinctive panel layouts from the period references.

The dial occupies the height of the stock upper trim. It groups stages above the controls. Stage names, ticks and the etched routing line stay visible at power-off. The moving light is a route cue. Separate output meters read the final output channels when preview telemetry is available. Keep powered lighting, meter values, user values, selections and indicator animation in the compositor.

OSC 1–3, NOISE and EXT IN → MIXER → FILTER → AMPLIFIER → FX / OUTPUT → L/R.

The filter and loudness contours modulate their respective stages. Voice output feeds back via the external-input preamp. Keep oscillator tuning and detents together, filter contour under the filter, loudness contour toward the amplifier side, and tune/glide/mod mix in the separate controller block. Keep GLOBAL, KEYS, LFO, MACRO and EXP as alternate lower-bay pages. Preserve ARP and FX drawers, preset browser and editing, settings and their submenus, value and routing overlays, MIDI learn, notices, window/resize and standalone controls. Park PHONES as a dormant fixture study. Retain the source QUALITY art and behavior, including its shutter.

## Assumptions and checks

Use 3108 drawing units and the stock 1380 px fallback width for drawings. Check minimum-width geometry at 860 px. Preserve original hit bounds and default source geometry unless a labeled draft proposes a move. Use condensed dark face legends and preserve source glyph routines for dynamic displays. Centre captions using measured glyph extents and leave half a cap height between neighbors. Native 4K/default-size glyph and contrast checks follow the vector checks.

Reuse the repository’s panel compositor and tools/panel-3d rig and export pipeline for later scene work. This pass produces the source inventory and vector placement proofs. Live completeness, native render and critic gates follow the drawing pass.
