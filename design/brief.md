# Basalt Strata · CA-72

Themed concept for idlefoundry/ca-72, all editor surfaces, eventual target preview.
This is an original theme on `ui3d/ca-72/themed-basalt-strata` from
`origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. The Windows
assignment covers source study and annotated 2D vector drawings.

## Source entry

Entry 41 matched both local `plugin-ui-themes/inputs/themes-50.md` and
`theme-entries.md`. The catalogue SHA-256 matched the overnight checksum
`d0b7b40fb426eba7f960c7a68e7dcf9342dfdabf774e6dcdf19c7b3d9d0b6339`.

> 41. **Basalt Strata** ★(3: S O N). Polished banded stone or basalt composite, pale engraving, low raking light. **Flow:** each stage is its own layer, which colour-codes the sections without graphics. **Best:** CA-72.

## Panel

Imagine a flat cut through a dense, dark basalt composite. Five adjacent, flush
layers read from left to right through changes in stone colour and grain.
Engrave the stage names in pale mineral fill. Let narrow contact seams and faint
mineral streaks follow the grain at the edges. Keep the area behind each legend
quiet. Use one broad, low raking light across the whole panel for the eventual
orthographic preview. Polish the stone to a muted sheen and leave the knobs
satin. Use no clearcoat on the composite, phenolic or nylon.

| Surface | Finish and base sRGB |
| --- | --- |
| Sources | Cool charcoal basalt, `#242B30` |
| Mixer | Iron-bearing grey basalt, `#383331` |
| Ladder filter | Green-grey fine basalt, `#2D3D37` |
| Amplifier | Warm grey basalt, `#423935` |
| Output | Blue-grey basalt, `#35434B` |
| Performance and rail | Dark honed basalt, `#1D2327` |
| Hardware | Satin graphite phenolic `#151B20`, dark nickel edge `#75818A` |
| Engraving | Pale fill `#F4ECDD`, secondary text `#D2CBBE` |
| Modulation | Cool green `#A7D9C4` with broken-edge treatment and explicit labels |
| Display wells and lamps | Smoked glass `#15181A`, existing amber `#FFBE70` and existing lamp art |

Use the panel's existing condensed legend typography in production, with
normal weight for captions and a stronger face for stage names. Keep the
seven-segment digits and amber dot-matrix lettering. The vector uses system
font approximations. Preserve the existing QUALITY artwork and motion, including
the hamster and its wheel, the amber lamp and the Tesla coil.

## Signal path and layout

```text
Oscillators 1–3 + noise        Loudness contour (control)
         ↓                            ↓
   SOURCES  →  MIXER  →  LADDER FILTER  →  VCA  →  MAIN OUTPUT
                  ↑                ↑                   ↓
   External input preamp     Filter contour     Standalone FX, if present
                  ↑
   FEEDBACK from the voice's VCA output
```

The diagram explains the layout. The face uses the five layers and headings to
carry the order. Noise and external input each have separate mixer channels.
The external input preamp is also where FEEDBACK returns. DRIVE sets drive in
the voice's filter path. The stereo sum uses MAIN OUTPUT gain and AUTO GAIN
correction, then POWER fade and latency alignment. Optional standalone effects
process the stereo output after the synth's metering. See
[`voice.rs`](../crates/ca72/src/voice.rs),
[`engine.rs`](../crates/ca72-plugin/src/engine.rs) and
[`lib.rs`](../crates/ca72-plugin/src/lib.rs).

Keep keyboard tracking and the filter contour adjacent to the ladder, and the
loudness contour at the amplifier. Give OSC MOD, shape MOD, the MOD MIX, the
contours, LFOs, MACROs and EXP a distinct cool treatment so a modulation
destination, source or depth reads as control voltage or control data. Retain
per-source colours for live assignments and amber for readouts. Put tune,
glide, A-440, quality and power on a separate performance footing. The ARP
drawer is a note sequencer. The standalone FX drawer belongs to the output
stage even though it opens from the common rail.

Plan for the current 3108-unit editor span at 1380 logical pixels and the same
rail, page and overlay geometry. The custom upper panel may relocate controls
by translating their original hit shapes. Keep upper and lower exposures in
the same coordinate system. The shared Flight Director inventory is a planning
comparison. The live editor's draw and hit paths govern geometry and states.

All surfaces include the upper deck, both rails and compact mode, GLOBAL,
KEYS, LFO, EXP, the local MACRO swap, ARP, presets and MIDI assignments,
parameter/settings menus and submenus, modulation and entry overlays, notices,
resize, and the standalone corner, FX and Audio/MIDI surfaces.

## Mood references

- Take near-parallel seams and varied grey faces from the exposed columns.
  [Devils Postpile geology photographs, NPS](https://www.nps.gov/depo/learn/nature/geology.htm)
- Take flush joints and isolated natural highlights from the glacier-polished
  tops. [Ralph H. Anderson's basalt polish photograph, NPS Archive](https://npgallery.nps.gov/YOSE/AssetDetail/5a14add9d2ce40bcac42854256db2a52)
- Compare raw, honed and brushed finishes for face, hand-contact edges and
  shallow recesses. [Basalt slab finish samples, W Basalt](https://www.wbasalt.com/basalt-slab)
- Use the close honed and leathered samples to judge the grain scale and keep
  the engraving fields smooth. [Black basalt finish photographs, Agrawal Stone](https://kotastone.co/gallery-basalt.html)
