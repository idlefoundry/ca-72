# CA-72 Subway Interlocking

Themed mode for idlefoundry/ca-72, preview target. Original theme on
`ui3d/ca-72/themed-subway-interlocking` from
`a561a27e135c699823a4360534b3fca5af26348a` (fetched `origin/main`).
All editor surfaces and states are in scope, including standalone-only surfaces.
This assignment stops at the source and drawing package. The orchestrator owns
live checks, the first rendered material study and independent review.

## Canonical entry

> 22. **Subway Interlocking** (S; S's #1 pick). Charcoal enamel, cream track lines, coloured socket washers, transit lettering. **Flow:** the fixed voice path is the main line with HP and LP stations, and the jacks are branch lines. **Best:** IF-20.

The submitted entry matches line 56 of the local `themes-50.md` verbatim. Adapt
it as a dark enamel control board from a subway signal cabin. Cream painted
track and plain station lettering carry the audio path across the face. Changes
of direction are reserved for the input, feedback and modulation branches.
Small amber lamps and colored fixture rings provide the accents.

## Audio main line

```text
OSCILLATORS ──▶ MIXER ──▶ LADDER FILTER ──▶ LOUDNESS AMP ──▶ MAIN OUTPUT ──▶ HOST OUT
           noise ↗  ↑      ↑ filter contour       ↑ loudness contour       ╰─ FX → DEVICE OUT
             ext in │      └─ dashed control routes                             (standalone)
           preamp ←─┴──── internal feedback from voice amp, before main volume
```

The diagram above shows the optional standalone effects downstream of the synth
output. The proof will show HOST OUT and standalone FX → DEVICE OUT as alternate
destinations. The mixer sums three oscillator channels, noise and external
audio through its preamp. The filter station is a single ladder with the visible
LO, BAND, STEEP HIGH and NOTCH responses and 1–4 poles. A-440 feeds the amp at its
existing injection point. The voice amp supplies the internal return to the
external-input path. LEVEL and MAIN OUTPUT act in the synth engine before
standalone effects. The sources are `voice.rs` (`AudioPart::tick`,
`FrontPart::tick`, `BackPart::tick`, `Voice::tick_jacks`),
`vcf.rs` (`mix`), and the plugin's `engine.rs` and `lib.rs`.

Retain the dim PHONES fixture, the real macro and velocity assignment targets
and the external sidechain input. Color their existing washer or collar where
applicable. Use a painted input branch for the host sidechain and dashed lines
for the control routes to pitch, cutoff and contours. Draw the feedback return
in a distinct thin solid stroke. No IF-20 jack field or serial HP/LP stages are
needed on the CA-72.

## Paint, parts and lettering

| Part | Recipe starting point |
| --- | --- |
| Face and lower bays | Charcoal enamel `#26282B`, dielectric, roughness 0.51 ± 0.04, coat 0. Fine grain at about 0.20 mm and weaker broad grain at 1.5 mm. Start with 0.04 mm bump distance and tune by macro crop. |
| Main track and print | Bone `#F1E5CB` in opaque, near-flat silkscreen, roughness 0.33 and ~15 µm ink relief. Secondary branch `#B6C2C9` and return `#D3A979`. Shapes distinguish routes at a glance. |
| Knobs and keys | Satin dark phenolic `#35373A`, roughness 0.48, coat 0. Rounded-edge cream pointer, 0.3–0.5 mm chamfer. Button travel and hinged piano-key action come from geometry. |
| Washers and framing | Cyan `#71C1C4` for macro, ochre `#D3A979` for velocity and subdued graphite `#55575A` for PHONES. Dielectric enamel roughness 0.43, only exposed metal threads metallic. Equal left and right trim. |
| Indicator wells and readouts | Dark glass face `#141619`, sealed metal bezel, amber `#FFBB62` drawn dynamically. Retain the seven-segment digits, amber dot matrix and existing QUALITY artwork and states. |

Use the bundled URW Gothic Demi for transit-style uppercase station and control
legends. Preserve panel meaning and center each line on measured ink bounds.
Use the current 1380 × 788 expanded and 1380 × 462 compact logical pixels for
proofs. Treat this aspect ratio and equal flat trims as draft constraints.
Reuse the panel crate, `tools/panel-3d` and `plugin-kit` for live work. Set
flat orthographic, one shared studio rig, AgX and one grade for all plates.
Start with 6144-wide silkscreen maps for native-width 3840 renders. Keep lamps,
wheels, QUALITY, keys, control moves and routing indicators dynamic.

## Surface scope

Upper panel and indicators, preset/utility rail, compact panel, GLOBAL and wheel
bank, KEYS, LFO and its menus, MACRO, EXP, ARP, FX drawer and pinned parameters,
preset browser and editing dialogs, MIDI learn/list, modulation and direct
entry overlays, settings/submenus and notices, resize, standalone rail and
audio/MIDI setup. The detailed inventory comes from editor hit and draw code and
the supplied CA-72 snapshot.

## Mood references

- The Court Street signal board uses compact colored status lights against a legible track diagram. Take the lamp hierarchy and keep the drawing original. [New York Transit Museum, Signal School in Session](https://www.nytransitmuseum.org/program/signal-school/)
- The Essendon track-occupancy board shows straight runs, disciplined corners and separate train indicators. Take this geometry for the voice path and its junctions. [Marcus Wong, 1962 Essendon track diagram](https://railgallery.wongm.com/north-williamstown-railway-museum/F152_2820.jpg.html)
- The lettering section shows how weight and clear spacing distinguish station names from instructions. Use the CA-72 typeface and the synth's own labels. [Transport for London, Underground Signs Manual, section 1.3](https://foi.tfl.gov.uk/FOI-0092-2526/lu-signs-manual.pdf#page=14)
