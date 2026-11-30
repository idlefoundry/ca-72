# CA-72 Memphis Terraces

Mode B, original themed concept for the CA-72 preview. All editor and standalone surfaces are in scope. The branch starts at `a561a27e` on `origin/main`. This delivery is the CPU-light source and vector pass under the shared Omarchy lease. Native renders, runtime integration, live source replay and independent concept and full-build gates follow in later passes.

## Theme and composition

The canonical entry is 11 in `~/plugin-ui-themes/inputs/themes-50.md`. It specifies Memphis Terraces, a rating of four (S O G N), terrazzo, pastel laminates, squiggles, chunky toy knobs and bright light. Its route steps through one terrace per stage without crossing itself. The entry identifies Highstead as the best fit. This treatment adapts the rule to the CA-72's three oscillators, dedicated filter and loudness contours, and much larger lower bay.

Five laminate fields rise from left to right. Each has a clear header, an audio line below the header, and a small riser at its right edge. The panel reads like a single folded instrument with separate fields of inlaid colour. The cream mineral surround shows a sparse pattern of original, irregular stone cuts. A blueberry stroke and one salmon squiggle in the performance field reflect the asymmetry of the period. Neither decoration touches a caption or imitates a signal line.

| Use | Colour |
| --- | --- |
| Chassis and terrazzo binder | Porcelain `#F4E8D4` |
| Sources | Peach `#F6B8A4` |
| Mixer | Butter `#F6D77E` |
| Filter | Seafoam `#A9DCCB` |
| VCA | Lilac `#C5B7E9` |
| Output | Sky `#AECDEA` |
| Performance field and lower frame accents | Shell pink `#F2CBD0` |
| Silkscreen ink and dark hardware | Aubergine `#29203E` |
| Glass and lower work surface | Plum `#241F36` |
| Active readouts | Stock amber geometry and colour |

Use the bundled URW Gothic for durable high-contrast legends. Use the stock five-column dot matrix and stock seven-segment digits for live screens. Treat hero or proof values as compositor examples and keep the static plate clear of all live positions, highlights, lamps, cables and characters. Target a gap of at least half the taller cap height between neighbouring captions. Give mechanically paired controls explicit legending.

## Audio and control

```text
SOURCES
 VCO 1–3 ╲
          MIXER
 noise ────┤  ╲
 ext ──────┘   FILTER ─╲
              filter     AMP ─╲
              contour   loudness OUTPUT ──▶ host out
                        contour              ╲ standalone FX ─▶ device
```

Noise and the external preamp enter the mixer, with their level and switch beside the bus. The dedicated Oscillator 3 and noise modulation branch uses MOD MIX and the wheel and reaches the enabled pitch, filter and shape destinations. The filter contour changes cutoff and the loudness contour drives the VCA. A‑440 joins the amp path downstream of the filter. FEEDBACK recirculates to the input stage when External Input is on. Annotate these auxiliary routes in short local captions and in the routing study, so the main terrace line stays simple. The standalone's optional FX chain comes after the synth and its meters. Set POWER, QUALITY, tuning and glide in the performance field.

[Routing study](proofs/routing.svg)

## Geometry and deliverables

Retain the stock 3,108-unit width and the upper, rail and lower rows. The full editor-width proof is 1,380 px, the narrow proof is 860 px, and PANEL collapse is a separate height. Preserve the lower interaction topology, including irregular black-key offsets and the independent left wheel or MACRO bay. Draw translated upper controls with at least their stock hit reach and record the placements separately from state examples. Dynamic menus have conditional controls and rows with scrolling or repeated instances. Their snapshot boxes are placement guides; the actual panel hit and draw functions govern those states.

The physical concept uses thin matte laminate bonded to rigid carriers, satin lapped mineral edges, moulded satin caps, and recessed smoked glass. Use one broad bright orthographic rig for later scene work, with no added cosmetic platforms. The 2D proof set covers the upper and collapsed views, rail variants, lower pages, overlays, source comparison and part studies. [Surface scope](surfaces.md) · [Material references](references.md)
