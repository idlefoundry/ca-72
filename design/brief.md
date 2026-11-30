# CA-72 · Deco Waterfall Radio

Themed preview for all CA-72 surfaces. Original theme on
`ui3d/ca-72/themed-deco-waterfall-radio`, based on `origin/main` at
`a561a27e135c699823a4360534b3fca5af26348a`.

> 17. **Deco Waterfall Radio** ★(3: O N S). Burl walnut, stepped chrome, Catalin knobs, gold sunburst, amber dial glow. **Flow:** a tall tombstone radio that reads bottom to top, rising to the filter dial at the crown. **Best:** CA-72.

Source: `~/plugin-ui-themes/inputs/themes-50.md:48`. The cabinet is shaped like a narrow,
upright receiver set into a wider instrument. A stepped arch encloses a gold fan around the
cutoff dial. Broad, bookmatched walnut shoulders frame the inset dark escutcheons. Small chrome
returns pick up light along the arch and at the bay seam. Honey and oxblood cast-phenolic parts
let the control groups read before the ornament. Amber is reserved for the instrument's live
displays and lamps. The silhouette, fan, furniture, lettering and control arrangements are
original. The face carries CA-72 identification only.

## Placement and signal path

```text
                         FILTER / CUTOFF ──→ LOUDNESS / VCA ──→ OUTPUT
                               ↑                                    │
                             MIXER ←────── FEEDBACK / EXT IN        └→ FX / host
                               ↑
              OSCILLATORS 1–3 · NOISE · EXT
```

The filter dominates the crown, and the audio leaves it through the right shoulder. The output
block has a branch to the lower FX bay, where the post-synth chain lives. Feedback taps the
voice output and returns at the external-input preamp, upstream of the mixer. Its line must
start before FX. The left shoulder holds pitch, glide, the modulation blend, quality and power.
Filter contour and tracking cluster beside cutoff. The loudness contour sits with the VCA.
The LFO, expression and macro pages carry control signals. They sit off the audio path. ARP,
keys and the left-hand wheels remain performance surfaces.

The drawing keeps the stock 3108-unit width, with 1380 px as the stock-width reading proof
and 860 px as the minimum-width check. Give the center stack vertical room by extending the
compact face. Keep the expanded lower bay full-width. The wide chassis around the tombstone
allows the right shoulder's post-filter controls to remain visible and prevents a tall,
narrow host window. Fit-to-screen and page heights need native validation. The compact
composite retains the upper face and rail. The rail also gets a standalone drawing to check
tab, settings and preset text.

## Materials and lettering

| Part | Finish | Initial sRGB swatch |
| --- | --- | --- |
| Cabinet | Open-pore satin burl walnut, mirrored leaves at the centerline | `#593421` |
| Escutcheons | Near-black brown enamel with shallow stipple | `#251c18` |
| Chrome | Three shallow drops with rounded exposed edges | `#bab4a7` |
| Knobs | Honey cast phenolic, with oxblood function accents | `#b57635` / `#632d26` |
| Routes and fan | Low-sheen gold inlay | `#c79a51` |
| Control print | Warm ivory, flat and clear of moving silhouettes | `#f5dfba` |
| Glass and light | Smoked brown window, amber glyphs when driven | `#2d1c12` / `#f0a030` |

Use a geometric uppercase title and CA-72's URW Gothic for fixed legends. Keep the source
amber dot-matrix and seven-segment geometry in live glass, including the rail, key range,
FX, ARP, LFO and expression readouts. Center captions by measured glyph ink and keep
neighbouring captions a half cap height apart. Print and hardware must retain their clearances
at 1380 px. Each label keeps the control's existing meaning. Live values, selections, lamp
emission and moving witness marks belong to the runtime layers.

## Surface scope

Upper instrument and fixtures, normal and compact rails, all lower pages and the left-hand bay,
preset drawer and editing, FX browser and pins, settings and submenus, MIDI and modulation
overlays, notifications and release notes, standalone transport and audio/MIDI settings,
resize affordances, and the source-supported dormant states.

## References

- Wooden tombstone proportions and a dial set into a cabinet, c. 1934. The stepped crown and
  wide side cheeks are original to the theme. [National Museum of American History](https://americanhistory.si.edu/collections/object/nmah_740695)
- Narrow chrome reflections next to broad dark glass, 1934. Use short beveled returns around
  an arch. [The Met](https://www.metmuseum.org/art/collection/search/487118)
- Cast phenolic color depth and separately machined surfaces. Use restrained marbling and satin
  grip faces. [SFO Museum](https://www.sfomuseum.org/exhibitions/radio/gallery)
- Brown and orange phenolic color separation in an extant receiver. Use honey as the primary
  grip color with a smaller oxblood accent. [Science Museum Group](https://collection.sciencemuseumgroup.org.uk/objects/co10395)
- Book and slip matching, open pores and specified sheen. Center two mirrored figured leaves
  and keep the pores shallow at 4K. [Smithsonian Design Standards, Division 6](https://www.sifacilities.si.edu/sites/default/files/Files/AE/Design/Volume_1_Design_Guidelines_Technical_Sections.pdf)

## Draft boundary

This pass uses source inspection and vector drawings under shared Omarchy lease `3ea4dfc7b4`.
The compiled inventory replay and completeness test, Blender scene, native imagery, runtime
integration and independent concept and full-build verdicts are pending. The orchestrator owns
the critic handoff once the concept evidence is frozen.
