# Streamline Broadcast · round two changes

The independent round-one report reviewed `bb01e0a1c225f5c6cb585ac5ac29724dedfee177`.
The original theme, stock drawing envelope and one-world studio carry forward. All
affected surfaces were re-rendered in the isolated theme worktree. The evidence lives
in `~/plugin-ui-renders/ca-72/streamline-broadcast/concept-2`, with a fresh scene,
artifact checksums and explicit native/default proof sizes.

| Defect | Change | Round-two proof |
|---|---|---|
| D01 PHONES | The idle jack and fixed legend are in the common upper assembly for both host variants. It stays fitted on the blank plate and is also shown in isolation. | `checks/fixture-and-rib.tsv` samples the jack at the canonical centre on nine complete frames. `crops/quality-power-and-phones.png` |
| D02 Stage title | The source layout moves the standalone TEMPO/typing/MIDI/Panic group between mixer and filter. OSCILLATORS is fixed over its lanes in both variants. | `checks/standalone-title-fit.txt`, `crops/transport-and-stage-titles.png` |
| D03 Wheel labels | PRIORITY, RETRIGGER, GLIDE and DECAY are set beside their source centres, with a short rule within each row. | `crops/wheel-control-labels.png`, `default/wheels.png` |
| D04 Noise | NOISE and EXT IN have separate labeled switches and their own channels into the same sum as the three oscillator ribs. The aux switches clear the oscillator level and lower input dial rings. | `crops/mixer-rib-junction.png` and both full frames. The source at `ca72/src/voice.rs` adds the noise channel's current and conductance to the mixer bus. |
| D05 Shoulder and output | A closed, rolled shoulder mesh carries the burgundy case. The broad common nickel rib is a shallow, shaped part with a flat highlight and stamped direction marks. | `crops/phenolic-and-nickel-shoulder.png`, `checks/fixture-and-rib.tsv` |
| D06 OVERLOAD | The lamp and caption move above the lower input level scales. A raster check measures the caption against the actual stock dial-ink mask. | `crops/mixer-rib-junction.png`, `checks/plates.log` |
| D07 KEYS state | KEYS is selected in the full hosted and standalone keybed views, including the directly rendered 1380 px frame. The source `strip::worn::key_light` uses panel plus keyboard state. | `hero.png`, `hero-default.png`, `default/keys.png`, `default/plugin.png` |
| D08 Sill | One continuous nickel part spans the upper bottom under all the groups. | `crops/continuous-nickel-sill.png` |
| D09 FX header | NAME, MAKER, TYPE and RECENT are placed independently inside the dot-matrix list aperture. | `default/fx-browser-open.png` |
| D10 QUALITY group | The aperture moves down into the same shallow recess as the selector and its legends. | `crops/quality-power-and-phones.png` |
| D11 Lower ink | TUNE, GLIDE and MOD MIX have more clearance above the sill. TUNE and GLIDE move up in the source layout and keep their original hit size and dial marks. | `checks/check-pack.log`, `crops/continuous-nickel-sill.png` |
| D12 Physical travel | Button and PANIC specimens use a stronger depression with a tipped cap and changed edge shadow. Both sizes are exported. | `travel-button.png`, `travel-panic.png`, their `-default.png` companions and `checks/travel.tsv` |
| D13 Dashed top edge | The top perimeter is a continuous rolled phenolic surface, with no thin coplanar trim at that edge. | `crops/phenolic-and-nickel-shoulder.png` and the blank plate |

## First-use ULTRA

The production `Editing::press` handler consumes the first click while the note is
open, before the panel controls. This is one modal dismissal action, with full
window capture on either hosted or standalone. The compact clip stops at the source
rail break. The notice itself is read-only ink and does not get a second click target.
The source test clicks POWER in both window sizes, observes the note being marked
read, and asserts that the press does not operate POWER. The proof export calls the
same note builder as the editor for the whole-core and split-voice wording.

The standalone 18-entry Audio & MIDI census is unchanged from round one. The new
`notices.ultra_first_use_dismiss` is a separate non-parameter target. Empty-manifest,
REFRESH-only and ULTRA-dismiss-only omissions are replayed against the live source.
The note is shown separately from the static plate in full and compact proofs. The
dismissed proof keeps the ULTRA selection and the coil but removes the note.

The production atlas, live interaction and performance gates remain the full-build
stage. Independent round-two concept review is the next gate.
