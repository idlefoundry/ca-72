# CA-72 Whiplash

Themed preview for `idlefoundry/ca-72`, branch
`ui3d/ca-72/themed-whiplash-art-nouveau`, from `origin/main` at
`a561a27e135c699823a4360534b3fca5af26348a`. This is an original CA-72 design.

> 15. **Whiplash (Art Nouveau)** (G). Walnut, bronze, opalescent glass lamps, hand lettering, dappled light. **Flow:** one bronze stem buds at each section, with glass-fruit knobs. **Best:** Highstead.

The exact entry appears in `~/plugin-ui-themes/inputs/themes-50.md` and the synchronized
`theme-entries.md`. Apply it to the commissioned CA-72.

## Cabinet and typography

A rubbed walnut cabinet frames a dark, fine-grained walnut face. A shallow patinated bronze
inlay curls once across the face like a growing stem. Small cast branches end in closed buds
beside the stage headings. Thick, pale celadon glass inserts sit in bronze knob skirts, with
a single ivory index. Milky lamp glass has a warm edge, as on a small opalescent shade.
Broad dappled illumination falls over the grain and perimeter. Caption lanes receive even
light. The quiet lower plates use the same materials with a straight walnut edge.

| Walnut | Recess | Patinated bronze | Rubbed edge | Opal glass | Engraving | Display amber |
|---|---|---|---|---|---|---|
| `#39251C` | `#1C1412` | `#8E6840` | `#CA9C61` | `#B3C7AC` | `#F2E0BA` | `#FFB956` |

Draw open, hand-lettered English section initials on a measured baseline. Use quiet,
high-contrast roman caps for operating legends and reserve flourishes for the larger
section headings. Use the CA-72's own amber dot-matrix and seven-segment draw routines
where the source uses them. Display glass is dark on the static plate. Route buds use
solid bronze, while translucent domes mark only the source's actual lamps.

## Signal flow

```text
  OSC 1–3 + NOISE             FILTER CONTOUR        LOUDNESS CONTOUR
          │                         ↓                      ↓
       SOURCES  ──────►  MIXER ─────► FILTER ──────────────► AMP ─────► MAIN OUT
                           ↑                                              │
                      EXT INPUT                                standalone FX after synth
```

The bronze path follows the five named audio stages from left to right. The source's
pitch/glide setting sits apart from the stem. Modulation, pedal and expression routing
belong beside their destinations or on their source pages. Keep feedback at the external
channel and annotate the real return in the comparison sheet. Keep the main-output
setting near the output bud and keep power, quality and voice setup apart from the stem.
FX availability, the headphone fixture and A-440 each follow source behavior.

## Scope and assumptions

All surfaces are in scope. Cover the upper instrument, both toolbar layouts, compact
panel, wheels, GLOBAL, KEYS, LFO, MACRO, EXP, ARP, standalone FX and pins, the preset and
FX browsers, editing and routing overlays, settings and child menus, notices and modals,
standalone controls and Audio & MIDI, and resize. Carry every source state into its
appropriate sprite or live layer. A labelled part sheet accompanies the orthographic
layout. Start with stock drawing units, hit sizes and the 1380 logical-pixel default.
Use the 860-pixel minimum for compact legibility and stock panel-only behavior for the
compact composition. Preserve the source behavior and plan to reuse the existing panel
crate, renderer, kit and export tooling.

This assignment is the CPU-light source and vector drawing pass under Mac group lease
`8f2cffd47a`. Review-sized vector drawings will share geometry across sizes. Native
renders, runtime completeness and critic review belong to the orchestrator's next
assignment. The existing CA-72 3D camera and rig are the starting point for the planned
material test.

## References

- Guimard's walnut armchair shows how an organic contour can be built into a structural
  member. Apply the taper at the bronze-to-walnut edge. [MoMA collection](https://www.moma.org/collection/works/3264)
- Guimard's Métro entrance uses repeatable cast-iron components and amber glass lamps.
  Translate the thickening stalk and small terminal into original bronze inlay geometry.
  [MoMA collection](https://www.moma.org/collection/works/2393)
- Tiffany Studios' Daffodil lamp pairs opalescent glass with a bronze vine base. Use its
  material hierarchy and close color transitions in the glass. [Met collection](https://www.metmuseum.org/art/collection/search/811029)
- Tiffany Studios used templates, a curved forming model and metal joints for individual
  glass pieces. Use a fitted metal seat for the cast insert and a removable retainer for
  each lamp. The knob insert is a proposed construction for this panel.
  [Met fabrication collection](https://www.metmuseum.org/art/collection/search/7105)
- Mucha's Job lithograph integrates broad, readable letterforms with curving contours.
  Use that hierarchy with new English lettering and no borrowed marks.
  [LACMA collection](https://collections.lacma.org/object/57059)
