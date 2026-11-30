# CA-72 · Pocket Instrument

Themed preview for `idlefoundry/ca-72`, based on `origin/main` at `a561a27e` and developed on `ui3d/ca-72/themed-pocket-instrument`. This is an original CA-72 interpretation. The theme index recommends Highstead, and this assignment applies the entry to CA-72.

## Canonical entry

`~/plugin-ui-themes/inputs/themes-50.md`, line 32, SHA-256 `d0b7b40fb426eba7f960c7a68e7dcf9342dfdabf774e6dcdf19c7b3d9d0b6339`.

> 7. **Pocket Instrument** ★(4: S O G N). Bead-blasted aluminium or one-colour ABS, visible screws, big type with tiny legends, one accent colour, softbox light. **Flow:** a numbered block grid with a single orange trace. **Best:** Highstead.

## Physical direction

A bead-blasted silver instrument with graphite controls, four flush fasteners, broad softbox light and a single printed safety-orange trace. Large headings identify the signal stages, with small, high-contrast control legends set at the existing default editor scale. Use shallow chamfers and etched dividers in one plane. A shallow dark recess is reserved for active glass and switches where their motion needs clearance.

| Part | Study colour | Initial finish |
| --- | --- | --- |
| Bead-blasted aluminium face | `#C7CBCB` | broad, fine-grained satin reflection |
| Etch / main type | `#21272A` | dense matte ink |
| Neutral dividers | `#737B7C` | thin scored marks |
| Caps / wells | `#333A3E` / `#191E21` | textured ABS / smoked glass |
| Cap print | `#F1F2EE` | matte off-white |
| Main route | `#C74B18` | orange ink reserved for the audio path |

Use CA-72's URW Gothic for physical lettering. Preserve seven-segment digits and amber dot-matrix lettering, including their cell metrics. Live lamps, notes, scopes, rings and colour assignments keep their established meanings. The one accent rule governs the static graphics.

## Signal grid

```text
01 SOURCE ───► 02 MIX ───► 03 FILTER ───► 04 AMP ───► 05 OUTPUT
OSC 1–3        gain/on     drive → ladder   loudness    voice placement
NOISE          EXT pre     filter contour   contour     → main gain / switch
EXT IN ──────► / bus                        A-440 ↗     → [06 FX, standalone] → out
                ▲                            │
                └── FEEDBACK to EXT IN ──────┘
```

The single orange line carries the forward audio route. Neutral marks distinguish the feedback loop and the oscillator 3/noise modulation branch. Place oscillator pitch and wave controls opposite the corresponding mixer row, then place contour controls alongside their destination. The FEEDBACK tap is the voice output, before stereo summing, main gain and standalone FX. A-440 enters the voice output section. GLOBAL holds the cross-voice stereo and output adjustments and the filter DRIVE adjustment. FX sits downstream of synth output and its meters, and only appears when available in the standalone.

## Scope and assumptions

All current editor surfaces are in scope, including the compact view, upper controls, preset rail, performance wheels, GLOBAL, KEYS, LFO, MACRO, EXP, ARP, standalone FX/FX pins/browser, preset browser/edit actions, modulation/MIDI learning/popup layers, settings, notices and standalone controls/dialogs. Page, overlay and availability rules come from the live editor. The concept uses the existing 3108-unit scale at 1380 logical pixels and retains the source hit footprints. The original grid is on the upper face. Existing lower-bay and overlay geometry anchors the theme on the same control bindings.

The assigned delivery is source and drawings. The 3D preview, live test run and critic gates follow in a later pass. Keep the existing CA-72 panel crate, the `tools/panel-3d` export and compositor path and the patched plugin-kit windowing code as the implementation baseline.

## Mood references

- Broad highlights and a compact aluminium enclosure. [Teenage Engineering CM–15 product photographs](https://teenage.engineering/store/cm-15)
- A restrained face with precise spacing around a small number of controls. [Braun T3 pocket radio, MoMA collection](https://www.moma.org/collection/works/4134)
- A compact control cluster with distinct markings and apertures. [Sony Design Walkman archive, TPS-L2](https://www.sony.com/en/SonyInfo/design/bside/01_throwback_walkman/)
