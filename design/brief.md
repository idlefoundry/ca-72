> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Alpine Cartography. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-alpine-cartography` from `origin/main` (worktree).
> **Done when:** the skill's §1 list is all true, including an independent critic PASS (§12)
> on the concept and on the full build. Before you call it finished, check your work against
> §1, §4 and §6 and say how each was verified.
> **Keep going:** don't stop while an approved next step exists. Make reasonable, reversible
> assumptions and state them. Stop only for a scope change, a real blocker, a decision only
> Nolan can make, or an action on the ask-first list.
> **Ask first before:** pushing to main, opening or merging a PR, tagging, releasing, signing,
> or deleting anything you didn't create. Never run `scripts/validate.sh`.
> **Style:** reuse the existing panel crate, `tools/panel-3d` and `plugin-kit` code, and keep the
> behaviour other code relies on. Add tests only where they catch a regression; the completeness
> test is required. Keep code readable, with no needless abstraction.
> **Shared machine:** check load first, one GPU render batch at a time, modest parallel builds;
> clean up background jobs at the end.
> **Final report:** per §8, readable without your work log.

## Canonical theme entry

47. **Alpine Cartography** ★(2: N G). Milled birch contour terrain, vellum aluminium plates, vernier dials, map serif type. **Flow:** the signal flows downhill from the oscillator peaks through a filter gorge to the output valley. **Best:** CA-72.

## Design

A surveying instrument cut into pale, oiled birch laminations. Milled contours show offset
shadow and endgrain on exposed edges. Flush, finely etched aluminium plates read as warm
vellum. Engraved charcoal serif captions sit outside dark, scalloped vernier dials with
needle indexes and alternating graduations. Use satin metal on the dial skirt and deeply
matte grip faces. Use the source amber dot matrix and seven-segment glyphs in dark glass.

| Material or ink | Colour |
| --- | --- |
| Oiled birch | `#c4a274` |
| Birch endgrain | `#795838` |
| Vellum aluminium | `#e1d8c2` |
| Engraving | `#263334` |
| Satin slate | `#434f4e` |
| Signal trace | `#176367` |
| Display glass | `#252821` |
| Amber phosphor | `#f7ac56` |

```text
 OSCILLATORS + NOISE + EXTERNAL INPUT
       ╲
         MIXER
             ╲
               FILTER ← Filter contour, keyboard tracking and modulation
                    ╲
                      VCA ← Loudness contour
                         ╲
                           OUTPUT → FX (when enabled)
```

One descending trace marks the audio path. The source inserts A-440 downstream of the voice
VCA at the output. Tuning, modulation and performance controls sit apart from the trace.
The lower bay and transient sheets retain their stock navigation and source targets.

Keep the stock 3108-unit coordinate system and lower-bay cut lines as the starting grid.
The drawing proof uses 1380 px default, 860 px minimum-width, and 3840 px review sizes.
Panel collapse is also a separate view. This is an original theme and an orthographic
concept. The first stage uses vector shading on Legion. Physical materials and lighting
remain for the later Cycles stage.

## References

- Brown contours, index weighting and the convention of treating rock and relief separately.
  [Swisstopo, contour lines](https://www.swisstopo.admin.ch/en/contour-lines)
- Relief and rock representation alongside a high-information map.
  [Swisstopo, map reading](https://www.swisstopo.admin.ch/dam/en/sd-web/LQOiovlrcX-c/Broschuere_Kartenlesen_Internet_2025_E.pdf)
- Pale cross-bonded veneer and machined profiles.
  [UPM, WISA Birch Premium](https://www.wisaplywood.com/siteassets/documents/brochures/wisa-birch-premium-en-fs.pdf)
- Spacing and emphasis of the main and vernier graduations.
  [Mitutoyo, Vernier Scale Caliper](https://mitutoyo.com/products/small-tool-instruments-and-data-management/calipers/vernier-calipers/vernier-scale-caliper/)

Full surface inventory is in [surfaces.md](surfaces.md). Artwork uses original relief and
instrument geometry. The references inform the materials and conventions.
