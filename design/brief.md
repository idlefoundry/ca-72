# CA-72 De Stijl Grid

A new themed design for Idle Foundry CA-72, targeting the dedicated preview. Every source surface is in scope, including compact, expanded, and standalone-only surfaces. The design has no base theme. This brief starts from `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a` on `ui3d/ca-72/themed-de-stijl-grid`.

## Theme and material

> 10. **De Stijl Grid** (G). Black bars, white ground, one red plane and one yellow plane, flat light. **Flow:** horizontal bars are audio and vertical bars are modulation inputs, with the filter sweep as the long horizontal. **Best:** Highstead.

This is the entry in `~/plugin-ui-themes/inputs/themes-50.md`. Apply it to CA-72 as assigned. The filter sweep is CA-72's continuous cutoff travel, with its own four response shapes and one to four poles.

The panel should read like a white enamel instrument with square black screen-printed tracks and two uninterrupted planes of colour. Use warm white `#F4F1E8`, carbon `#1D1D1B`, iron red `#D84B3B` for the filter, and yellow `#F1CD47` for the output header. Use matte, machined black phenolic for plain knobs and rockers, satin nickel at functional pivots, and smoke glass for recessed readouts. The white and coloured coats share one surface and one material family. Keep the outer trim symmetric. Use CA-72's standard and large lettering behavior for plain labels and preserve its amber dot-matrix and seven-segment glyphs for live displays. Separate adjacent caption ink by at least half a cap height and measure centered captions to within one pixel at 4K.

## Signal path

```text
OSC 1 ── gate / level ──┐
OSC 2 ── gate / level ──┤ Sum → FILTER / CUTOFF SWEEP → VCA → MAIN OUTPUT / VOLUME → Out
OSC 3 ── gate / level ──┤            ↑                  ↑                     ↳ FX → Out¹
NOISE ── gate / level ──┤     filter contour,      loudness contour
EXT → PRE → gate/level ─┘      key tracking, mod
       ↑
       └── internal feedback from the voice output after VCA, before master gain
```

Audio travels horizontally, with short summing junctions and a clearly marked audio return. Modulation inputs rise into stage bars with vertical arrowheads. Section boundaries are finer than signal strokes. Place the modulation mix and oscillator modulation at the sources, filter contour and tracking directly below the filter, and loudness contour directly below the VCA. The wheel-controlled mix takes oscillator 3 and noise and reaches pitch, filter, or continuous shape as enabled. LFO, MACRO and EXP keep their source-defined assignment behavior. ARP supplies note events. Tunings, quality and power have a separate header. A-440 enters at the VCA stage. Overload belongs to the external preamp.

¹ In a supported standalone configuration with FX active, the effects follow the synth and its output meter. Trace verified against `FrontPart::tick`, `Voice::tick_jacks`, `BackPart::tick` and `tick_looped` in `crates/ca72/src/voice.rs`, the gain stage in `crates/ca72-plugin/src/engine.rs`, and `process_modulated` in `crates/ca72-plugin/src/lib.rs`.

## Surfaces and design assumptions

Include upper hardware and its conditional buttons and fixtures, plug-in and standalone preset rails, compact and full views, GLOBAL, wheels, 44 KEYS and octave controls, LFO, MACRO, EXP, ARP, FX slots and pins, presets and FX browsers, edit fields, context and app settings, value entry, MIDI learn, modulation overlays and notices. See [surface inventory](surfaces.md) for source locations and proof status. Keep live values, selections, cables, presses and active lamps in overlays. Dormant fixtures go in a dedicated study where the editor has that state.

Keep the stock logical width and vertical stack for the 2D study. Lower controls and overlay anchors start from stock placements. The upper controls move into the route, with the original hit sizes and selector legend targets as minimums for the eventual preview. Reuse the panel crate, `tools/panel-3d` and the existing compositor and input paths. Before the concept is frozen, compare the actual 4K image and default-size counterpart, and show each part type in the hero or a same-rig study, including released and depressed keys.

## Museum references

- Take the straight routes and unequal rectangular fields from Piet Mondrian's *Composition in Red, Blue, and Yellow* (1937–42). Derive the exact geometry from the CA-72 signal path. [MoMA](https://www.moma.org/collection/works/80160)
- Take the painted wood stage model's discrete flat planes and square edges as a finish reference for the two enamel fields. [Mondrian, *Stage Set Model for Michael Seuphor's “L'Ephémère est éternel”* (1926, reconstructed 1963), MoMA exhibition checklist, p. 61](https://www.moma.org/interactives/exhibitions/2012/inventingabstraction/inventingabstractionchecklist.pdf#page=61)
- Take the spatial distinction between fixed planes and sliding interior walls as a cue for the rail and its drawers. [Rietveld Schröder House model, Centraal Museum](https://prod.centraalmuseum.nl/en/collection/12589-maquette-rietveld-schroederhuis-gerrit-rietveld)
- Take the legibility of exposed, plainly finished transverse members as a cue for functional straight tracks and clean edge junctions. [Gerrit Rietveld, *Armchair for Til Brugman*, Rijksmuseum](https://www.rijksmuseum.nl/en/collection/object/Armchair-for-Til-Brugman--6eb3027831bbb127ee3a6c346d73644b)

Use original placement and part silhouettes with plain control names. These sources inform composition and finish.
