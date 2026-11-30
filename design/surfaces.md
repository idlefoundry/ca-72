# CA-72 Subway Interlocking surface inventory

Base source is `a561a27e135c699823a4360534b3fca5af26348a`. This is the
source-and-drawing handoff for the preview. [Placement manifest](controls.toml) ·
[Annotated proof](proof.html)

## Fixed panels and fixtures

| Surface | Draft entries | Source and visibility | Proof coverage |
| --- | ---: | --- | --- |
| Upper panel | 53 | `ca72-panel/src/{controls,art,interact,arrangement,render}.rs` and `packs/official/layout.toml`. Oscillators, mixer, filter, loudness amp, main output, performance, A-440, overload, PHONES, POWER, power lamp, QUALITY and its window. | Every position. Selected detents, on/off samples and conditional TIMED/MOD positions. |
| Preset and utility rail | 14 | `strip.rs` `Rail::keys`, `Rail::name`, `hit_with_key_height` and `key_light_of`. MACRO, favourite, name/browser, previous/next, SAVE, PANEL, GLOBAL, KEYS, LFO, ARP, EXP and SETTINGS. FX adds one key on standalone's effects rail. | Both rail variants, selected/glow state samples and resize layouts. |
| GLOBAL | 24 | `strip.rs` `Bank`, `Readout`, `StripTarget`. Includes AUTO GAIN, voice-mode bank, placement, meters, typed readouts and conditional stereo controls. | All slots, with example POLY and SCATTER selections. |
| Left hand | 17 | `controls.rs` `Place::Column`, `strip/velocity.rs`. Wheels, switches, priority and velocity source with ten lamps. | Wheels and partial meter lighting. |
| MACRO | 18 | `strip/macros.rs` `MacroTarget`, `editor/macros.rs`. Six knobs, name fields and assignment jacks displace the left-hand controls. Runs beside each main lower page. | LFO with MACRO, plus a sample assignment cable. |
| KEYS | 47 | `keyboard.rs` `hit`, `rect`, `white_shape` and `OCTAVE_BUTTONS`. 44 notes, octave −/+, range glass, typing and held notes. | Original notches and black-key offsets at MIDI root 41, plus pressed C3 and G♯3. |
| LFO | 48 | `strip/lfo.rs` `places`, `hit`, `editor/lfo_page.rs`. Four columns with scopes, waveform, rate, phase, fade, timing, mode, mono, polarity, activation, level/output jack and MODULATES display. | Four columns and their aliases. The title is a second hit zone for its ON key. |
| EXP | 16 | `strip/mpe.rs` `MpeTarget`, `editor/velocity.rs`. Input, last-event status, velocity response, what is modulated, pressure and timbre destinations, curve and floor. | Both rows and response aperture. |
| ARP | 15 | `strip/arp.rs` `ArpTarget`, `editor.rs` `Lower::Arp`. One drawer across the top of the selected lower page, with seven keys and four knob/readout pairs. | Open drawer over GLOBAL, with the selected direction lit. |
| FX and pins | 9 + 48 | `strip/fx.rs` `FxTarget`, `editor/fx_pins.rs`. Standalone effects rail. Four slots, enable, chain lock; each has four pin knobs with value fields and menu arrows. | Occupied slot and three empty slots. One illustrated slot of pins, repeated at manifest positions on slots 2–4. |
| Tempo corner | 4 | `art.rs` `tempo_window`, `tempo_key_hit`, `editor/lfo_page.rs` `open_tempo_menu`. Standalone tempo display, TYPING, MIDI and PANIC. Tempo supports direct entry and assignment menu. | Both compact rails show the difference. Standalone setup supplies the tempo/source choice sample. |
| Resize and compact arrangement | 1 | `editor.rs` `height_in`, `toggle_panel`, `follow_drawer`, `hit`. Compact mode hides lower pages. Opening presets temporarily expands the editor if accepted by the host. | Both compact arrangements and their right-hand grip. |

## Drawers, overlays and dialogs

| Surface | Draft entries | Source and behaviour | Proof coverage |
| --- | ---: | --- | --- |
| Preset drawer and list | 15 + 6 | `presets/drawer.rs` `drawer_hit` and `presets.rs` `DrawerTarget`. Search, tag filters, scrolling list, tabs, star, current name, tag data and update status. | Representative list and controls on Presets and save. |
| Preset edit | 7 | `presets.rs` `FieldId` and `presets/drawer.rs`. Save, rename, tags, delete confirmation and cancel, including saved status. | Save example. Same field, banner and confirm/cancel treatments cover rename, tags and delete. |
| MIDI learn/list | 7 | `presets/drawer.rs` `midi_hit`, `editor/mapping.rs`, `learn.rs`. Learn, cancel, remove, assigned controller, reserved controls and map marks. | MIDI list and cutoff CC badge. |
| FX and parameter browser | 19 | `strip/fx.rs` `FxTarget`, `FxWord`, `FxList`; `editor/fx_pins.rs`. Includes find, grouping, effect/parameter rows, select, replace, retry, remove, pin/repin/unpin, step, confirmation and status. | Anchored sample by the four slot controls. Search rows and pinned variants use the same glass and item grid. |
| LFO parameter menus | 8 | `editor/lfo_page.rs` waveform operations and `lfo_rows`. STEPPED/CONTINUOUS and Reverse for each column. | Menu examples in Routing and entry overlays. |
| Oscillator / glide / bend parameter menus | 5 | `editor/lfo_page.rs` and `editor.rs` knob menus. Waveform mode, glide range and MIDI bend range. | Representative entries in Routing and entry overlays, on sample cards. |
| Modulation, name and entry overlays | 16 | `modulation.rs`, `learn.rs`, `value_entry.rs`, `editor/{entry,macros,lfo_page,mapping}.rs`. Target/source rings, dragging/connected cables, assignments, depth, removal, color, edges, rename, numeric entry and invalid status, MIDI marks and tips. Also supplies OSC MOD direction, tempo menu, velocity and FX pin routing variants. | Source-to-target cable, ring, entered value, CC badge and menu styles. |
| Settings and submenus | 19 + 10 | `editor.rs` `open_settings`, `settings_menu_corner`, `settings.rs`, `learn.rs` `Menu`. Look, installed skin, lettering, print, dials, window size, release notes, cable visibility, wheel source/CC, MPE and timbre rest, QUALITY shutter, MIDI actions and agent setup/status. | Compact settings and size submenu. Multi-column expanded, large-lettering and unavailable choices need live fitting. |
| Standalone settings | 15 | `standalone_settings.rs` `Choice`/dialog. Audio backend/device/channels/rate/buffer, external input, MIDI mode/device/channel, tempo/source, options, apply/done, cancel and problems. | Expanded modal and sample values. Drop-downs and device error lengths need live fitting. |
| Notices and errors | 8 | `whats_new.rs`, `standalone_error.rs`, `editor.rs` render and status dispatch. Release notes scroll/close, update status, realtime warning, settings status and standalone error/close. | Typography and message samples. Full release text and sizing need live fitting. |

## Coordinate and state contract

- All positions are in full-window drawing units with upper-left origin, +x
  right and +y down. Use width 3108, face/rail boundary 925, bay top 1041
  and full height 1775. Scale by `1380 / 3108` for the proofs. The existing
  skin layout uses a different y-origin for its face. Convert through
  `art::Panel` and `Arrangement` when building the pack.
- `hit` is a rectangle or a circle's bounding box, with `polygon` where
  white keys are notched. Use black-key-first hit priority and keyboard
  geometry regenerated for the current MIDI root. Preserve click/hold and
  glissando semantics. `plugin_pos` and `plugin_hit` override effects rail
  geometry; absent FX data in that variant means hidden. The grip's
  `compact_*` values replace its expanded geometry.
- `states` names the expected states for each design object. `param` is the
  manifest's once-only ownership of each parameter. Shared gestures still
  operate through existing dispatch. For example, the ARP direction bank
  owns `arp_direction` at UP, with four other direction keys selecting
  values of that same parameter. The LFO title shares its ON parameter
  and uses `alias_hits`. Legacy UI control `filter_mode` maps to
  `filter_shape`.
- The source snapshot supplies planning geometry. This draft repositions the
  entire upper surface and standalone tempo corner, restores both source
  rail variants and the keyboard shapes, preserves larger source hit
  allowances where checked, and separates neighboring wheel and macro
  targets. Overlay rectangles are sample templates. Use the actual
  `Menu::placed`, drawer/list scroll offsets, value caret layout and native
  dialog fit as authorities for runtime hit anchors. In the proof only a
  lower-page control fully clear of a drawer's edge is shown, so clipped
  pieces of its caption cannot resemble active drawer controls.
- Static target boxes are only the starting geometry. Check them against
  the live footprint for each control and legend in standard/large
  lettering at default width and supported sizes. Keep numeric and
  dot-matrix display glyphs from the live panel. Amber text in the proof
  gives example contents and placement.

## Detents

| Controls | Live states and drawing recipe |
| --- | --- |
| Oscillator RANGE | Six places: LO, 32′, 16′, 8′, 4′, 2′. Retain original angles −83.75°, −50.25°, −16.75°, +16.75°, +50.25°, +83.75°. |
| Oscillator and LFO WAVEFORM | Six STEP positions at those angles. Triangle, shark tooth, saw, square, wide, narrow. Oscillator 3 uses reverse saw at the second position. In CONTINUOUS mode use the source shape curve, the six landmark clicks and the pulse-width floor click. Continuous drags between them carry through. |
| FILTER MODE and POLES | Middle four of the six angles. MODE is LO, BAND, STEEP HIGH, NOTCH (LO, BP, HP, N in the proof); POLES is 1–4. The proof's inline legend boxes preserve each selector's separate click target. |
| Oscillator 2/3 FREQUENCY and LFO RATE | Free mode continuous. TIMED substitutes an 18-position DIVISION, from four bars to 1/32, including dotted and triplet values in source order. Oscillator TIMED exists at LO only. The manifest enumerates those values. |
| VOICES, ARP RATE, ARP OCTAVES | VOICES 2–10. ARP RATE 13 positions, from 1/2 to 1/32 including dotted/triplet values. ARP OCTAVES 1–5. |
| QUALITY, NOTE PRIORITY, LFO MODE | Three positions each. QUALITY LO/HI/ULTRA bottom/mid/top with independent dynamic window. Priority LOW/LAST/HIGH left/mid/right. LFO FREE/RETRIG/ENV. |
| PITCH wheel and LFO FADE | Continuous travel with a release detent at center, respectively zero bend and OFF, as in `interact::release`. MOD wheel is continuous without a center detent. |

References for the angles and release are `art.rs` `SIX`,
`controls.rs` `Dial::steps` and `Legends::places`,
`interact.rs` `continuous_click` and `release`, and
`ca72-plugin/src/{params,lfo}.rs`.
