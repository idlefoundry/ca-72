# Flight Director ’65 concept revision three

Revised from the independent round-two review of `9c5200df53606abe7362cff8b5bc7da7789a8e6f`. The hero, corresponding same-rig profile and review files are together under `concept-3/reviewed-evidence/`. The parent round remains unchanged.

| Finding | Revision and evidence |
| --- | --- |
| D17 · TIMED and FREQUENCY | Put TIMED to the left and below its lamp center in both oscillator rows and gave the second row divider more room. In the hero caption masks at 1380 and 3840 px, the TIMED and FREQUENCY clearances are 58 and 165 px for both rows. The minimum requirements are 6 and 16 px. `crop-default-source.png`, `crop-source.png`. |
| D17 · DECAY and VELOCITY | Moved VELOCITY over its jack at the left of the meter, away from DECAY. Moved the jack up 15 units to keep its hit box clear of the lifted pitch wheel. The hero clearances are 35 and 99 px, with minima of 5 and 13 px. `crop-default-performance.png`, `crop-performance.png`. |
| D17 · Lower-frame clipping | Raised the themed wheel assemblies 19 units and set their legends above the inner lower edge. Raised all eight LFO ON and BI/UNI controls 21 units. Hero wheel legends clear the stricter proof frame by 7 and 22 px at the two widths. All affected flat proofs and their LFO markings pass their half-cap-height thresholds. `caption-clearance.tsv`, `default/layout-lfo.png`, `crop-lfo-footer.png`. |
| D11 · Ivory and amber | Warmed legend fill and shifted the painted bus toward amber under the unchanged cool fluorescent rig. `cycles-hero.png`. |
| D18 · QUALITY versus MODE | QUALITY now labels its toggle, STATUS labels its display, and the filter retains MODE. `crop-quality.png`. |
| D19 · Filter heading | Lowered FILTER ENVELOPE away from KEY FOLLOW and separated it from its rule. `crop-filter.png`. |
| D20 · Feedback routing | Moved the return inward from the output’s right border and below the bay rules. Powder-blue dashes differentiate the return while a solid arrow still terminates at EXT IN. `layout-proof.png`. |
| D21 · Expression | Used native seven-segment sample values in all six readouts and gave the six knob captions the same size. `layout-exp.png`, `default/layout-exp.png`. |
| D22 · Preset field | Exported the complete stock dot field across the preset glass. Kept NIGHT WATCH in the CA-72 dot matrix. `crop-displays.png`, `native-art/display-preset.png`. |
| D23 · Modulation routing | Routed the cable below SYNC and through the gutter between the LFO 1 and LFO 2 scopes. Kept the source, target and assignment controls. `layout-modulation.png`, `crop-modulation.png`. |
| D24 · Preset dialogs | Rendered SAVE AS, DELETE and UPDATE as replacements for the status content. Suppressed the status header beneath them and separated the keyboard shortcuts. `layout-preset-edit.png`, `layout-preset-delete.png`, `layout-update-notice.png`. |
| D25 · MIDI rows | Used named parameters, realistic CC assignments and distinct available actions in aligned columns. `layout-midi-list.png`. |
| D26 · Range glass | Exported a centered, padded stock bitmap with every dot row. Inset and optically centered the artwork in the same range glass. Its measured top/bottom margins are 2/2 px at 1380 and 7/6 px at 4K. `crop-displays.png`, `native-art/display-range.png`, `layout-audit.txt`. |

## Verification

The caption check isolates the actual rsvg text from the layout SVGs, including the hero’s engraving outlines. It measures alpha bounds on the 1380 and 3840 px grids, with a conservative one-axis gap and the taller of the two measured cap heights. For edge tests it uses the inner lower-frame edge on all proofs, including the hero. The smallest measured gaps were 0.70 cap heights at 1380 px and 0.74 at 4K. The proof set and actual Cycles crops were also inspected visually. The source check compares 449 controls, 155 host parameters and 310 non-parameter entries, with zero missing, duplicate, extra and unmapped. The empty manifest still fails with 449 missing. The live geometry difference is limited to documented positions for MACRO knobs, wheels, the velocity jack and LFO buttons.

Both phases of the source and layout checks passed, as did Clippy for the artwork exporter and inventory check. The fixture set still includes the same modeled rocker in both states, all three original QUALITY pictures, and the same-rig 9.5° cabinet profile. The painted forward path still runs **oscillators and noise → mixer → filter → amplifier → output**, with the two envelopes below their stages and a return from output to EXT.

The §1 and §4 concept evidence covers live bindings, hit geometry, named hero objects, proofs at both widths and native Cycles art. The table identifies the §6 corrections and the earlier contrast and lighting decisions remain in the round-two report. The independent concept verdict is pending. Per-page Cycles state exports and runtime checks follow the concept gate.
