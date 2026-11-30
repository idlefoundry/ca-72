# Brass Orrery · CA-72

Themed preview of idlefoundry/ca-72, all surfaces. Branch `ui3d/ca-72/themed-brass-orrery`. Variation of Pneumatic Works at `f331211ce11287a8e90c4cb59b9ad7a7250ec340`, descended from `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`.

## Canonical entry

> 5. **Brass Orrery** (N). Blued steel, satin brass, bevelled glass, velvet rings, a circular astrolabe body. **Flow:** the oscillators orbit the outer ring and spiral in to a central filter aperture. **Best:** Highstead (steampunk variation).

The catalog's Highstead recommendation leaves this brief free to apply its materials and orbit to CA-72. Use the panel's original dimensions and input extents as the first drawing envelope. Set an astrolabe into the upper chassis with separate flanking banks for performance and output. The lower console can remain rectangular so the 44-key keybed, deep drawers and preset browser retain usable dimensions.

```text
OSC 1 / OSC 2 / OSC 3 (outer ring)
NOISE + EXTERNAL INPUT → MIXER (inward turn) → FILTER (central aperture)
                                      → LOUDNESS / VCA → VOICE SUM → MAIN OUTPUT
                                                                    → STANDALONE FX
        VCA feedback → EXTERNAL INPUT / PREAMP
        OSC 3 / NOISE → modulation mix → oscillator and filter modulation
        FILTER CONTOUR → FILTER   LOUDNESS CONTOUR → VCA
```

Use solid satin brass for audio, and smaller muted textile routing marks for modulation. Keep Tune, Glide, Voices, Power and Quality clear of the audio paths. Keep CA-72's URW Gothic legends, seven-segment readouts and amber dot patterns. Keep live values, lamp drive and selected states on the compositor layer. Preserve the source's inert PHONES and conditional standalone controls where they ship.

| Recipe | Finish and role |
| --- | --- |
| `orrery.steel.blued` | #202C38 in the broad face, #34495A at a turned bevel. Fine directional brushing, no clearcoat, restrained 0.44–0.54 roughness. |
| `pw.brass.satin` | Keep the independently checked #AE904D, its satin roughness, concentric brushing and recess patina. Use for rings, flush tags and cap faces. |
| `pw.glass.clear` | Keep the beveled display window and the manometer liner construction. Use a broad flush glass aperture at the filter. |
| `orrery.velvet.ring` | #482B36 oxblood pile with #291C28 shadow, roughness 0.9, low sheen. Recess as ring liners and keep it clear of hits. |
| `pw.engraving.ivory` | Keep #F2E4CA on steel and #221A14 on brass, with a vector-derived texture and live stock display masks. |

Reuse the Pneumatic Works fluted pots, selector bodies, lever switches, window and lamp seats, tag parts, and directional lighting setup. The orbit, spiral and velvet liners are the variation. Native rendering uses the same world-coordinate studio rig and one grade.

## Mood references

- Use a broad drum and discrete orbit arms from the [George Adams brass orrery](https://collection.sciencemuseumgroup.org.uk/objects/co56870/orrery-planetary-model).
- Use a fine annular scale with dark field clearance from the [Newton and Company orrery](https://collection.sciencemuseumgroup.org.uk/objects/co56210/orrery-planetary-model).
- Use a central pivot, concentric scale and independently readable internal tracery from the [Met astrolabe survey](https://resources.metmuseum.org/resources/metpublications/pdf/Masterpieces_from_the_Department_of_Islamic_Art_in_The_Metropolitan_Museum_of_Art.pdf).

## Evidence stages

The Legion stage owns the stock source and input-path audit, geometry and vector proofs. The Omarchy stage owns native renders and live Cargo replay. The orchestrator owns critic dispatch, with a concept PASS required before the full build.
