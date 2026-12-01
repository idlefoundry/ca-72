# CA-72 Marble Run

Themed concept for the 3D preview. The case should feel like a workshop-built
instrument that happens to have a ball run. A single ivory-painted beech slab
carries shallow, machined cobalt channels. The paint is satin, with fine grain
showing through, softened corners and small signs of use. The track is enamel
over metal, with slightly burnished shoulders. Vermilion knobs have fluted
sides, a flared skirt, a recessed top and an ivory witness mark. Bright, broad
light reveals the step from skirt to body and the contact shadow. The only
highly reflective object is the steel output ball.

| Part | Finish |
| --- | --- |
| Face and sides | Warm ivory paint `#E7DDC4`, with beech `#B68B58` visible at worn edges |
| Track walls / channel | Cobalt `#234BA6` / deep blue `#18366D` |
| Rotary hardware | Vermilion `#B74329`, darker red skirts `#743325` |
| Legends and hardware recesses | Ink blue `#192A3B` / darkened steel `#33363A` |
| Switches, output marker and fixings | Brushed or burnished steel, with restrained amber glass for lamps |

## Layout

```text
OSC 1 ════╗
OSC 2 ════╠══ MIXER ═══ FILTER ═══ LOUDNESS / VCA ═══ OUTPUT ●
OSC 3 ════╝     ↑  ↑
              NOISE  EXT / FEEDBACK RETURN

TUNE / MOD / WHEELS    FILTER CONTOUR ↗     LOUDNESS CONTOUR ↗
POLY / VOICES / REAL-TIME READOUT / ANALOG / SPREAD
```

The oscillator banks feed three parallel lanes. They bend toward the middle
at the mixer, then share one groove through the filter and loudness stages to
the output ball. Noise and external input join the mixer via smaller feed
markings. The external feed also receives the output through the FEEDBACK
control, shown as a dashed return. Glide, tune, modulation mix and wheels
form a separate left-hand section. Filter and loudness contour controls sit
under their respective stages. The original voice strip remains immediately
below the panel.

Use the bundled TeX Gyre Adventor for the legends, strip readouts and original
flip-plate text. Use a bolder title treatment for Marble Run. Preserve the
source's readout typography and content. This base uses Adventor and has no
seven-segment or dot-matrix widget in its editor. Size hit targets against
the original editor at the same width. Use an orthographic layout and hero,
and an angled product view under the same studio lighting.

## Scope and assumptions

Cover the full front panel, left-hand bank, voice strip and all its states,
the two faces and transition of the nameplate, resize grip, meter lamps,
MIDI-driven wheel movement, and the tooltip overlay. The standalone example
opens the same CA-72 editor. See the source inventory in
[surfaces.md](surfaces.md).

The rework uses the branch's specified `origin/main` snapshot, `edf1c721`.
Its editor has a different surface inventory from the later CA-72 named in
the skills. The local mirror did not advertise an overnight Marble Run ref.
The ball is a static route marker. The hero uses representative control
positions to communicate the design. The ball and the deeper section spacing
are reversible choices for the concept review.

## Mood references

- Routed curves, channel thickness and rounded wood geometry. [Kaden catalogue, Wellen S](https://gerdkaden.de/KADEN_KATALOG_PDF/Katalog2024_WEB.pdf#page=7)
- Fine beech pores and ray flecks that can come through at worn edges. [European beech, The Wood Database](https://www.wood-database.com/european-beech/)
- Compact, bold colour placement on a physical instrument enclosure. [Norman Bel Geddes, Patriot radio, The Met](https://www.metmuseum.org/art/collection/search/490786)
