# Ulm Bench

CA-72 themed 3D preview · all editor and standalone surfaces · original theme

The canonical entry in `~/plugin-ui-themes/inputs/themes-50.md` matches entry 8 supplied in
the launch brief.

> 8. **Ulm Bench (Braun school)** ★(4: S O G N). Off-white and warm grey, one ochre or green accent, grotesque type, shadowless light. **Flow:** audio on one horizontal line and modulation in a quieter row beneath. **Best:** Highstead. G and S both picked it as the legibility pilot.

“Best” is the source's recommendation. This brief applies the theme to CA-72.

## Face and flow

The face should read like a bench instrument. A folded, warm off-white enamel shell frames a
horizontal audio line. Fine vertical rules group the controls. Warm-grey plates sit flush below
the audio line for modulation, settings and performance. Symmetrical edges and short dark
controls leave the text and the audio trace readable from straight above.

```text
Oscillators, noise, external in ─→ Mixer ─→ Filter ─→ Amp ─→ Output ─→ host
                                     ↑                        │
                                     └── internal feedback ──┘
                                       (external input path)
                                                        Output ─→ FX ─→ device
                                                                   (standalone)

  Osc / wheel modulation          Filter contour  Amp contour       System / power
                      Wheels, Macro, LFO, Expression, Keys, Arp
```

Across the main face, one ochre rule with arrowheads leads from Sources through Mixer, Filter
and Amp to Output. A fine return under the main line identifies feedback to the external mix;
the return stays off the principal ochre line. The standalone uses a small `FX → DEVICE`
continuation at Output and the existing FX rail key opens the four-slot drawer. Tune, glide,
quality and power have distinct utility groups. The filter and loudness contours sit directly
under their destinations. Lower pages keep a steady rail and share the warm-grey treatment.

## Colour and parts

These hex values are display-palette targets for the flat drawing. Cycles input values
are starting points and will be adjusted from measurements under the shared AgX rig.

| Part | Target | Recipe |
| --- | --- | --- |
| Folded audio face | `#F1EDE2` | Fine eggshell baked enamel over steel; roughness 0.60–0.67, metalness 0, coat 0. |
| Modulation, page and rail plates | `#C9C3B7` | Warm-grey powder coat; roughness 0.63–0.72, metalness 0, coat 0. Flush joins with the face. |
| Knobs, rocker and button caps | `#53514A` | Dark warm-grey matte mineral-filled phenolic; roughness 0.66–0.76, metalness 0, coat 0. Short cylinders and squared rockers with a small edge break. |
| Dial witnesses and light keys | `#F7F3E8` | Infilled paint or satin keytop. Dark keys stay the cap colour and retain their original offsets. |
| Main and secondary ink | `#242420`, `#45423C` | Fine printed ink, no artificial emboss. Contrast carries hierarchy alongside size and weight. |
| Audio signal | `#98601A` | Ochre screen ink for the directed audio rule and the main output witness. |
| Display wells | `#2B2924` | Smoked, shallow glass or lens set flush in the plate. Keep existing amber dot-matrix and seven-segment glyphs. |

Use one broad, soft studio rig in a shared coordinate system and a single AgX grade at 0°
orthographic. Limit shadows to soft contact cues and apply the existing atlas shadow cleanup.
Hold both enamel tones apart from the caps under the same light. Reuse or match the existing
Quality hamster wheel, HI lamp and ULTRA coil. Keep display values, lit indicators, animated
parts and modulation cables dynamic. Use engraved clear geometry only where needed for seats,
bezels and wells.

## Lettering and envelope

Use Liberation Sans as the grotesque proof face and confirm production font licensing and
availability before baking it. Use regular mixed-case control captions, bold stage names,
dark secondary ink, and explicit mode labels. Preserve the CA-72 display glyphs in production.
Measure glyph boxes in the proof at the editor's 1380 px fallback width and recheck within one
pixel of the intended vertical centre at 4K. Retain the official proportions for this draft
and match or exceed original hit sizes. Compact mode keeps the upper panel and active rail.

## Scope

Upper face and all control states, plugin and standalone rails, Global and wheel strip, Keys,
Macro, LFO, Expression, Arp, standalone FX and browser/pins, preset browser and editing, MIDI
Learn and mapping, Settings and submenus, dynamic overlays, notices, standalone transport and
Audio/MIDI settings, and compact and expanded window variants. The source inventory will record
placements and state families.

The immediate delivery is source and drawings at the assigned base. Snapshot mapping, draft
colour and draft geometry are review inputs. The source, scene, render and interaction checks,
4K views and crops, and the independent concept and build reviews are later gates.

## Mood sources

- Ulm's permanent exhibition establishes the school context for designing a family of usable
  parts around one system. [HfG Archiv Ulm](https://hfg-archiv.museumulm.de/en/permanent-exhibition/)
- The SK 4/10 supplies the pale folded case and the change of value at an instrument well.
  [The Met collection](https://www.metmuseum.org/art/collection/search/491975)
- The T3 radio supplies a restrained face and a clear control hierarchy with very few shapes.
  [MoMA collection](https://www.moma.org/collection/works/4134?locale=en)
- Aicher's Munich visual system supplies the structural grid, repeated alignments and a
  functional role for colour. [SFMOMA exhibition](https://www.sfmoma.org/exhibition/otl-aicher/)
