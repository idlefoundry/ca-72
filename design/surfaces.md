# Surface inventory

Every surface is in preview scope. Each drawing is a draft placement or state study. Popup and scrolled list rows are templates over data, and source precedence resolves popup ownership. The two rail arrangements share one canonical ID per action. Part geometry, state exports and interactions remain to be verified in the native preview.

| Manifest surface | Count | Editor source | Draft |
|---|---:|---|---|
| Upper | 53 | controls.rs, official/layout.toml, interact.rs, editor.rs, art.rs, ultra.rs | [Board](proofs/upper.svg), [part states](proofs/parts-and-states.svg), [dormant PHONES](proofs/dormant-phones.svg) |
| Rail | 14 | strip.rs Rail::{Plugin,Effects}, presets.rs | [Effects rail](proofs/rail.svg), [host version](proofs/default-host.svg), [host geometry](host-rail.json) |
| Wheels | 17 | controls.rs, strip/velocity.rs, editor.rs | [Left hand](proofs/wheels.svg) |
| Global | 24 | strip.rs, strip/lower.rs | [Global](proofs/global.svg) |
| Keys | 47 | keyboard.rs | [44 keys, octave controls and range](proofs/keys.svg) |
| LFO | 48 | strip/lfo.rs, editor/lfo_page.rs, lfo.rs | [Four LFOs](proofs/lfo.svg) |
| LFO menu | 8 | editor.rs, learning.rs | [Wave mode/reverse](proofs/lfo_menu.svg) |
| Macro | 18 | strip/macros.rs, editor/macros.rs | [Six macro strips](proofs/macro.svg) |
| Expression | 16 | strip/mpe.rs, expression.rs, editor.rs | [Expression](proofs/exp.svg) |
| ARP | 15 | strip/arp.rs, arp.rs, editor.rs | [ARP](proofs/arp.svg) |
| FX | 9 | strip/fx.rs, fx_view.rs, editor.rs | [FX](proofs/fx.svg) |
| FX pins | 48 | strip/fx.rs, editor/fx_pins.rs | [Pin positions](proofs/fx_pins.svg) |
| FX browser | 19 | strip/fx.rs, fx_view/{parameters,search}.rs | [Browser and choices](proofs/fx_browser.svg) |
| Presets | 15 | presets.rs, presets/drawer.rs, preset_actions.rs | [Drawer](proofs/presets.svg) |
| Preset list | 6 | presets/drawer.rs, library.rs, editor.rs | [List row templates](proofs/preset_list.svg) |
| Preset edit | 7 | preset_actions.rs, editor/entry.rs | [Entry/actions](proofs/preset_edit.svg) |
| MIDI list | 7 | learning.rs, learn.rs, presets/drawer.rs | [Mapped controls](proofs/midi_list.svg) |
| Modulation overlay | 16 | modulation.rs, value_entry.rs, learning.rs | [Targets](proofs/modulation_overlay.svg), [active routing](proofs/routing-active.svg) |
| Parameter menu | 5 | editor.rs context_menu, learning.rs | [Parameter menu](proofs/parameter_menu.svg) |
| Settings | 19 | settings.rs, learning.rs | [Settings](proofs/settings.svg) |
| Settings submenu | 10 | learning.rs, editor.rs | [Submenu](proofs/settings_submenu.svg) |
| Notices | 8 | editor.rs, whats_new.rs, standalone_error.rs, update.rs | [Notices and update actions](proofs/notices.svg) |
| Standalone corner | 4 | art.rs TempoKey, playing.rs, editor.rs | [Standalone elevation](proofs/standalone.svg) |
| Standalone Audio & MIDI | 16 | standalone_settings.rs press/key/svg, plugin-kit standalone | [Modal and Refresh](proofs/standalone_settings.svg), [open device picker](proofs/audio-and-midi-picker.svg) |
| Window | 1 | editor.rs, resizing.rs | [Collapsed](proofs/window.svg), [expanded](proofs/default-hit-boxes.svg) |

Source area uses 3,108 × 1,775 units, with a fold after y=1,041. Stock fallback width is 1,380 pixels, compact minimum width is 860, and the collapsed state is separately drawn at the stock width. The source can choose a screen-fitted initial width. The minimum-width elevation uses the same proportional geometry. The standalone-only corner includes TEMPO, TYPING, MIDI and PANIC. The FX rail requires an available chain. Host mode keeps an independent 13-target rail and excludes the standalone corner, FX chain, Audio & MIDI device dialog and standalone-only notices/actions.

## Refresh source comparison

The frozen 449-row snapshot lists no Refresh row. The current `standalone_settings.rs` source renders REFRESH as the first bottom action, with `X=360`, `Y=155`, `HEIGHT=1480`, `BUTTON_Y=1510`, and label frame 285×75. The mouse uses half-open `[405, 1510, 690, 1585)` bounds. Keyboard focus `ROWS=9` invokes the same `self.app.refresh().err()` path on Enter. The focused picker consumes its own input first. Cancel and Apply/Done keep separate targets. Plugin-kit’s `Command::Refresh` advances the device poll. The modal displays a local error if command submission fails. It does not acquire any new parameter binding.

The modal geometry uses the current source rows and action strips in place of snapshot placeholder boxes. Each row focuses across its lane, and a pointer in the value part (x≥890) opens its picker. The backend and status lines are display templates. The picker proof uses the first visible 64-unit output-device choice template. The source moves the picker according to its selected row and available height.

## Geometry check

[Placement comparison](placement-comparison.tsv) records the frozen source rect, draft rect and scaled default/compact rect for every manifest row, with exact-source modal overrides identified. Upper controls translate source-sized boxes, with widened QUALITY to include its interactive legend, enlarged OVERLOAD to contain the meter, and a 68-unit diameter for official dormant PHONES. The host rail uses the exact stock button hit padding, separately from the Effects variant. The 36 keyboard bounding-box intersections are natural/accidental cut-outs. The proof checks disjoint key shapes at the default F2 root. The later Rust/compositor pass must reproduce the alternate octave roots, repeated rows, pointer focus and interaction down to the minimum window size.
