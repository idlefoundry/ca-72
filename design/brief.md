# CA-72 Red Diagonal (Constructivist)

Themed preview, all editor surfaces including standalone, on
`ui3d/ca-72/themed-red-diagonal-constructivist` from `origin/main` at
`a561a27e135c699823a4360534b3fca5af26348a`. This is an original theme.
The assigned pass ends at source inventory and vector design. Native rendering, live source
replay and independent review come after this pass.

The canonical catalog entry in `~/plugin-ui-themes/inputs/themes-50.md` reads:

> 12. **Red Diagonal (Constructivist)** ★(2: G N). Riveted steel, red and black, heavy stencil, hard side light. **Flow:** a diagonal strap from lower left to upper right with the stages bolted to it. **Best:** IF-20.

Apply that entry to CA-72 as assigned. Lay a single red steel strap across folded black steel
with a wide, rising diagonal. Bolt five stage anchors to it. Set the stage names on the level,
with squared-off stencil lettering and ivory legends. The eye follows one red route across
the instrument, with rectangular control fields hanging from their anchors. Keep parallel
fasteners at real laps or mounts. A hard light from the upper left grazes each steel edge.
The only orange comes from the existing displays and indicators when active.

| Part | Finish |
| --- | --- |
| Folded case and flush fields | Satin black enamel `#20201e`, charcoal fields `#2b2925` |
| Signal strap and stage anchors | Oxide red enamel `#a62620`, edge `#d14b3e` |
| Legends | Warm ivory stencil ink `#f4e8d3`, secondary `#c9bbab` |
| Rivets and cleats | Dark steel `#56534c` with directional edge wear |
| Dynamics behind smoked glass | Stock amber dot matrix and seven segments `#ff7028` |

## Signal path

```text
                                                            MAIN OUT → host
                                       LOUDNESS VCA ───────╱          → standalone FX → device
                            LADDER VCF╱
                 MIXER ────╱
OSC 1–3 ────────╱
NOISE + EXT PREAMP ──────→ MIXER
VCA tap ── FEEDBACK ─────→ EXT PREAMP
```

The field names identify where the user shapes the sound. The voice code mixes switched oscillator
channels, noise and the external preamp onto the ladder input. The ladder drives the loudness VCA.
A-440 enters the back end at the VCA. The internal feedback return takes the voice output back to
the external input path. Main Output and Volume act at engine output, with optional FX processing
after synth output in the standalone. The dimmed PHONES art is a stock dormant fixture.

Use thin dashed lines for modulation and the return path, labelled separately. Oscillator 3 and
noise feed the hardware modulation mix, which can affect oscillator pitch, filter cutoff and
continuous waveform position. Filter contour feeds cutoff and loudness contour feeds gain.
The LFO, macro, expression and wheel facilities live off the main audio strap. Tune, glide,
A-440, quality and power occupy labelled support fields. ARP belongs to the note path.

Source anchors are [voice.rs](../crates/ca72/src/voice.rs),
[engine.rs](../crates/ca72-plugin/src/engine.rs) and [lib.rs](../crates/ca72-plugin/src/lib.rs).

## Geometry and scope

Use the stock 3,108-unit width and 1,380 logical-pixel fallback width. Keep the stock upper,
rail and bay breakpoints to preserve room for the lower controls. Place upper hit shapes
explicitly at the new stage locations. Carry lower geometry through where it already works.
Retain the keyboard hierarchy, which gives black keys precedence over white bodies.
Use the stock rail variants, display glyph logic, step semantics, edit focus and overlay
ownership in a later live implementation. All 449 snapshot entries get planned placements or
state studies, with differences from current source documented in `surfaces.md`.
The inventory includes upper, both rails, compact, wheels, GLOBAL, KEYS, LFO, MACRO, EXP, ARP,
preset and MIDI drawers, FX, settings, menus, modulation, entries and notices. Follow the
source layout for host-only, standalone-only, exclusive and dormant states.

The whole face is front-on at 0° orthographic. Target future native raster widths of 3,840
pixels with matching coordinate transforms at default size. Leave live values, selected
states and dormant fixtures out of the static plate. Use separate state studies to verify
part travel, stock glyphs and dormant fixtures.

The vector draft assumes local compact stencil letterforms for stage headings and legible
upright sans for control text. Existing preset and macro matrices and all segment numeric
readouts retain their source geometry and logic. No source behavior changes are needed for
this pass.

See [references](references.md) for the period and fabrication sources.
