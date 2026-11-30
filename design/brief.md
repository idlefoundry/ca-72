# CA-72 Marble Run

Themed preview for idlefoundry/ca-72 on `ui3d/ca-72/themed-marble-run`, based on
`origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. Marble Run is an original theme.
Every editor surface is in scope for the eventual preview.

## Form and materials

A bright tabletop marble run built into an instrument. The chassis is ivory-painted beech
with a thin natural edge and a fine, visible grain. Cobalt-painted twin rails carry the eye
from the three oscillator rows into the mixer. Vermilion knobs have shallow flutes and a
cream witness mark. A single red glass marble sits in a recessed catch cup at the output.
Use bright, broad studio light. Keep the wood and knob finish matte or satin. Reserve sharp
reflections for the glass marble and metal hardware.

| Part | Colour |
| --- | --- |
| Painted beech face | `#f5ecd9` |
| Beech edge | `#cfad7d` |
| Rail enamel | `#2251ac` |
| Recesses and legends | `#233552` |
| Vermilion controls and marble | `#c93d2b` |
| Lit display accent | `#ffb35c` |

Use the CA-72's existing sans-serif legend family and weight hierarchy for eventual panel art.
Keep the stock seven-segment and amber dot-matrix display typography. Measure actual glyph bounds
when centring captions in caps and windows. Keep the LO hamster wheel, HI lamp and ULTRA Tesla
coil treatments as separate dynamic art.

## Signal path

```text
OSC 1 ──────────────╲
OSC 2 ───────────────┼─ MIXER ── FILTER ── AMP ── OUTPUT ●
OSC 3 ──────────────╱      ↑       ↑        ↑
                 NOISE / EXT   FILTER EG  LOUDNESS EG
```

Give each oscillator its own continuous branch and put the switch and level for that voice on
the same row. Noise and EXT get shorter mixer inlets. Keep the same cobalt pair through filter
and amp to the output cup. Place filter and loudness envelopes directly beneath their stages.
Keep controls and legends clear of the rails. Draw routing and modulation overlays only when
their corresponding editor state calls for them. Show standalone FX in its existing drawer and
present its controls in chain order. In the draft, the marble is a stationary endpoint marker.

## Surfaces and first package

Survey the stock editor's face, performance column, preset and page rail, GLOBAL, KEYS, LFO,
MACRO, EXP, ARP, standalone FX, preset browser, settings and context menus, and modal/temporary
overlays. Include compact and expanded views, POWER, QUALITY and other indicators, standalone
tempo and audio/MIDI surfaces. Record current-source ownership and the planned treatment in
`surfaces.md`.

Assume an editable SVG layout with a max-width working grid of 3840 units. Treat its dimensions
as provisional so the canonical inventory can supply stable IDs, exact hit geometry and state
requirements. Keep the lower bay deep enough for the real keyboard and the densest visible
drawer state. A section may use a painted rule or a recess instead of a raised plate.

The checked concept uses the panel crate's 3108-unit width and 1380 px default editor width.
The three tracks bend into the mixer within the upper section, with auxiliary inlets beneath
the oscillator feed. The marble marks the main output and the standalone FX chain occupies the
existing drawer. The first concept renders use Metal Cycles on the authorized Mac with the
shared studio rig. See [the replay](concept/replay.md) and [the surface proof map](surfaces.md#concept-evidence).
The full preview is gated on independent concept approval.

## Mood references

- Hape Quadrilla **The Cyclone**. Take the readable sequence of curved rails, a junction and
  a collection point. Use only the bends needed to explain the CA-72 signal path.
  [Hape product photographs](https://toys.hape.com/products/the-cyclone)
- Charles and Ray Eames **Hang-It-All**, blue frame with red balls. Use the deliberate contrast
  between thin coloured members and red rounded endpoints.
  [Eames Office colourway](https://www.eamesoffice.com/product/eames-hang-it-all-new-colorway/)
- GRIMM'S **Rainbow Rolling Wheel**. Use the softly eased rims and a colour finish that lets
  wood texture show subtly in broad light.
  [GRIMM'S product photographs](https://www.grimms.eu/en/products/rainbow-rolling-wheel)
- Enzo Mari **16 animali**. Use the clarity of cut contours and plain printed wood as a
  reference for stage outlines and the catch-cup recess.
  [Danese Milano catalogue photographs](https://www.danesemilano.com/en/productDetails?idProduct=60)
