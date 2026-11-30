# Pneumatic Works · CA-72

**Themed preview** for `idlefoundry/ca-72`, on `ui3d/ca-72/themed-pneumatic-works` from `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. Pneumatic Works is the base for Brass Orrery. All editor surfaces are in scope. This draft covers the design brief, surface audit and annotated 2D proof.

## Canonical entry

> 4. **Pneumatic Works** ★(3: S O G). Cast iron, oiled walnut, engraved brass, glass manometers, oil-lamp light. The ornament is plumbing, not gears. **Flow:** a bolted pipe run carries the audio, and cloth leads carry only modulation. **Best:** IF-20.

Verified verbatim against `~/plugin-ui-themes/inputs/themes-50.md`, line 29. The catalog's “Best” is a recommendation. This brief applies that entry to the CA-72's own circuit and editor.

## Form and layout

A bench instrument with a dark cast-iron face, symmetric oiled walnut rails and small brass legends. The audio path is a shallow, bolted pipe run above the controls. Oscillator branches visibly join at the mixer, with elbows entering only where there is a real feed or return. Glass sight windows frame existing signals and readouts. The overload window takes its proportions from a manometer, and the power lamp takes its finish and compact amber core from an oil lamp. The CA-72's running hamster, amber valve and Tesla coil stay in the QUALITY opening as live content.

```text
OSC 1 / OSC 2 / OSC 3 / NOISE ───────────┐
HOST AUX → EXTERNAL INPUT / PREAMP ───────┴→ MIXER → FILTER → VCA → VOICE OUT
               ↑                                              ↑        │
               └────────────── FEEDBACK (audio) ────────────────────────┤
                                            A-440 (audio) ─────┘        │
                                                                         ↓
                                        VOICE SUM / SPREAD → MAIN OUTPUT
                                                              ├→ HOST OUT
                                                              └→ [FX] → STANDALONE OUT

OSC 3 / NOISE ··· MOD MIX / MOD WHEEL ··· OSC MOD / FILTER MOD
FILTER CONTOUR ··· FILTER          LOUDNESS CONTOUR ··· VCA
LFO / MACRO / EXP ··· assigned destinations only
```

The optional standalone FX chain follows the synth output and its metering. Feedback returns from the per-voice VCA output to the external-input preamp, ahead of main output gain and FX. The host auxiliary input enters the same external-input path. A-440 enters at the VCA circuit. Tune, Glide, Voices, Quality and Power sit off the pipe. Main Output Volume and its switch sit at the outlet. The KEYS and ARP surfaces operate notes and timing. The thin woven leads are reserved for modulation, with live assignments drawn by the compositor. The static pipe and the fixed routing marks serve as panel graphics. The dim PHONES fixture stays inert.

Use the shipped `URW Gothic` legend faces and plain control names, including CUTOFF, EXTERNAL INPUT VOLUME and MAIN OUTPUT VOLUME. Brass headings may use wider tracking. Retain the CA-72 seven-segment digits and amber dot-matrix display lettering. Centre captions by measured ink bounds, to within one pixel at 4K, and check the fallback default logical width of 1380 px. Keep the existing 3108-unit width and 1775-unit expanded drawing as a reversible layout baseline. Keep original hit geometry in drawing units, including the keyboard polygons and hit order. Use the same placement transform for the hit region and art. Draw the pipe, brackets and leads in clear space. Probe their clearance from hits at the next proof check.

The surface scope includes the upper controls and fixtures, expanded and compact views, preset rail, WHEELS, KEYS, GLOBAL, LFO, MACRO and EXP, ARP and standalone FX drawers, presets and MIDI mappings, settings and nested menus, value entry and modulation overlays, resize, tempo, Typing and Panic, standalone device settings and contextual notices. The source audit follows in `surfaces.md`.

## Material and part recipes

These are proposed starting values and stable reuse IDs. Hex colors are sRGB design swatches. Convert to linear for material color inputs. Use one world-space `studio_rig.py` rig and AgX grade across the assembly, per-surface assets and sprites. Use restrained specular on the broad matte materials and a single warm lighting treatment. Highlight the existing lamps in linear light.

| Material ID | Palette | Surface recipe |
| --- | --- | --- |
| `pw.iron.sandcast` | `#272725` body, `#393732` high grain | Charcoal oxide finish on sand-cast iron. Metalness near 0.15 for the oxidized surface, roughness 0.72–0.84, low-amplitude grain at roughly 0.2 and 1 mm. Add a small worn edge mask where flanges meet the panel. Clearcoat 0. |
| `pw.walnut.oiled` | `#442A20` base, `#684530` grain | Longitudinal, low-contrast walnut grain with end grain confined to rail ends. Roughness 0.47–0.60, dielectric, clearcoat 0. Soften pore bump and expose gentle handling wear near the front edge. |
| `pw.brass.satin` | `#AA8052` body, `#715133` patina | Brass with metalness 1, roughness 0.34–0.47. Use linear brushing on tags and concentric brushing on turned parts. Restrict dark patina to recesses. |
| `pw.engraving.ivory` | `#F2E4CA` fill, `#221A14` dark fill | Matte inlay, roughness around 0.65. Light fill on iron, dark fill on brass. Keep type separate from the wear mask and keep engraving shallow. Use vector-derived legend textures at least 1.4× the 4K face width. |
| `pw.glass.clear` | `#F2EEE3` edge catchlight, `#252A26` liner | Glass with IOR about 1.46, roughness 0.05–0.12, transmission 1. Keep bevel highlights out of the live display area. Use the same glass recipe for the manometer-type window and beveled display cover. |
| `pw.cloth.braid` | `#9F8770` light, `#5E4C43` braid | Rough dielectric (0.82–0.94), shallow directional weave and soft edge sheen. Use only for modulation; preserve the compositor's route and state colors. |
| `pw.lamp.amber` | `#503322` unlit, `#EBA353` warm, `#FFE3A6` core | Tinted glass and a dark brass seat. Drive the existing indicator signal in linear RGB with a tight inverse-square spill and visible bezel. Sample unlit, 22%, 55% and full. |

| Part ID | Reusable construction |
| --- | --- |
| `pw.pipe.flanged` | Round pipe, elbow, tee and four-bolt union. Dark iron pipe body with a thin satin brass joint edge. Flat-orthographic projected height stays clear of labels and hit regions. |
| `pw.knob.fluted` | Large and small continuous pots, plus detented selectors. Iron skirt, satin brass cap and pale witness line. Atlas pivot and hit size come from the arrangement. |
| `pw.switch.lever` | Small brass-faced toggle and rocker families, each with modeled travel and a flush seat. Use actual detent and pressed states. |
| `pw.window.manometer` | Low brass seat, compact clear glass and dark liner with fine engraved ticks where an existing value warrants ticks. Meter and display content are live. |
| `pw.window.beveled` | Thin glass insert in a flush brass bezel. Use for dot-matrix or seven-segment readouts. |
| `pw.lamp.seat` | Dark liner, fine brass lip and compact tinted lens; dynamic lamp brightness inside the seat. |
| `pw.tag.engraved` | Thin satin-brass legend stock with dark infill. Flat mounting and reusable lettering contrast. |
| `pw.rail.walnut` | Matching side rails with lengthwise grain and small end bevels. |

Brass Orrery can reuse `pw.brass.satin`, `pw.glass.clear`, `pw.engraving.ivory`, `pw.knob.fluted`, `pw.window.beveled` and `pw.tag.engraved` under the same IDs, then add blued steel and velvet and arrange its own plugin's controls around the ring. The CA-72 pipe geometry and routing belong to this base concept.

## Mood references

- Parsons' turbine catalog records an iron body and separate flanged right-angle pipes. Adopt the legible elbow and union construction for the audio route. [Science Museum Group, Parsons axial-flow steam turbine](https://collection.sciencemuseumgroup.org.uk/objects/co51132)
- The John Davis manometer photograph shows a long, narrow glass-and-metal assembly with support concentrated at the ends. Use the silhouette for the OVERLOAD lens, driven by the existing overload signal. [Science Museum Group, metal manometer](https://collection.sciencemuseumgroup.org.uk/objects/co8417976/metal-manometer-pressure-gauge)
- The Budenberg photograph shows a thin brass lip, tight glass seating and a fine graduated arc. Keep the lip narrow and leave the active readout unobstructed. [Science Museum Group, 6-inch Bourdon pressure gauge](https://collection.sciencemuseumgroup.org.uk/objects/co51662/6-bourdon-type-pressure-gauge)
- The walnut chest photo places warm brass fittings against darker, restrained wood framing. Carry that finish relationship over to the rails, drawer edges and switches. [Science Museum Group, medicine chest](https://collection.sciencemuseumgroup.org.uk/objects/co198694)
- The Argand pair shows narrow brass highlights beside broad dark surfaces and a separately seated glass shade. Use a similarly compact glass-and-brass transition at POWER under one warm rig. [The Met, Argand lamp](https://www.metmuseum.org/art/collection/search/17490)

## Preview handoff

Reuse the panel crate's arrangement, existing preview compositor, `tools/panel-3d` export and shadow calibration, and plugin-kit integration. The next wave owns the live `Params::param_map()` reconciliation, themed arrangement and manifest, the source test's empty-manifest failure and completed-manifest pass, and the hero render. Before the concept critic, attach the proof, hero and exact completeness output. Export and verify all surfaces and states only after the independent concept gate. Target native 3840 px width and provide 1:1 review crops. At full build, use source, scene/export, rendered hit and interaction checks and obtain a fresh critic verdict at that exact commit.
