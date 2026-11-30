# Streamline Broadcast concept round three

The round-two critic checked `e89f4d8340aab6c98c248e195c2cbcee163ad196`. The
critic confirmed all thirteen round-one repairs and reported two major defects
and three minor observations on that build. The final concept addresses those
five findings using the same orthographic scene and stock-size editor geometry.

| Round-two finding | Change | Review files under `concept-3` |
|---|---|---|
| D01 Lower nickel sill crossed captions and keys | The lower plate and left-hand well extend to a plain phenolic return. The upper nickel sill stays under the synth face. The lower divider rules end above the return. The source LFO title ink is scaled evenly around its existing centre. ON and UNI caps sit in smaller wells centred at the original source positions. | `crops/global-footer.png`, `crops/lfo-footer-pressed.png`, `crops/expression-footer.png`, `plates/lfo-pressed.png` and its default counterpart |
| D02 Screw and sill on the MACRO jacks | The two lower fasteners seat from the underside. The four upper screws remain on the fascia. MACRO 5 and 6 retain their original knobs, jack centres and circular hit regions, now on the flat well surface. The neighbouring dot-matrix names have padding inside their glass. | `crops/macro-bottom-jacks.png`, `plates/macro.png`, `default/macro.png` |
| D03 Tight OVERLOAD cluster | The label sits lower and farther left. The lens has space from the source EXT IN scale and both input caps. The neighbouring mixer keys have released and actuated renders. | `crops/mixer-overload-clearance.png`, `plates/mixer-pressed.png`, `default/mixer-pressed.png` |
| D04 Transport seated against the shoulder | TEMPO, TYPING, MIDI and PANIC are 10 drawing units lower through the source plate mirror. The housings are shorter than their click targets. The fitted caps give the TYPING word side padding in the released, pressed and selected proofs. | `crops/transport-and-stage-titles.png`, `plates/transport-pressed.png`, `default/transport-pressed.png` |
| D05 Right-hand falloff | The existing shared fill rises from 2.2 to 3.3 W across all surfaces. The key and rim still produce the original direction and material gradients, with more light at OUTPUT and QUALITY. | `hero.png`, `hero-default.png`, `checks/lighting.tsv` |

## Source transitions and checks

- The LFO title is a second hit region of its own ON control. `lfo::title` and
  `lfo::places` supply four title rectangles and the eight cap centres to
  `source-layout/footer-hits.json`. The integration test resolves each region
  against the source panel before export. The editor replay checks ON from its
  key and title, and UNI from its own key. `lfo-pressed` is a simultaneous
  mechanical travel study. The released page and source transition test show
  the independent and latched states.
- MACRO 5 and 6 are centred at `(102, 1723)` and `(274, 1723)`. The source
  tester verifies a 26.5-unit circular hit and a miss just below it. The editor
  replay routes each jack to a knob and verifies its assignment depth.
- The TEMPO test sends a source tempo change. The existing editor tests exercise
  TYPING and PANIC on every lower page with standalone-only handling. The
  standalone dialog tests cover device REFRESH by pointer and Enter, both page
  controls and the normal Apply/Done transition.
- FIRST-USE ULTRA still consumes the pointer press before POWER in both editor
  sizes. Its open, compact and dismissed proofs use the source note art and
  bounds. The isolated negative removes exactly its one modal action.

The geometry and mask replay compares the lower print alpha, projected body and
cap bounds, source hit regions and fixture footprints at 3840 and 1380 pixels.
The affected caption pairs clear at least half a cap height. The macro bores are
checked in the real rendered frames. The captured Blender bounds and source hit
regions allow the reviewer to repeat the measurements independently.
