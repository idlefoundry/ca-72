# Clear Shell ’99 surface inventory

The draft uses 3,108 × 1,775 drawing units. An expanded editor is 1,380 × 788 at stock default width and 860 × 491 at the minimum width. The closed bay stops at drawing y=1,041, or 1,380 × 462 and 860 × 288. The 3,840 × 2,193 raster is the same elevation drawn at 3,840 wide. Every dimension uses the official editor aspect and its rounding rule.

| Surface | Source authority and state | Draft proof |
| --- | --- | --- |
| Voice and service deck | `controls::CONTROLS`, `Arrangement`, `interact`, `art`. Oscillator dial and mode states, contingent TIMED and MOD marks, feedback, power and lamps. | `default.png`, `compact.png`, `hit-boxes.png`, `quality-states.png` |
| Dormant PHONES | Official `fixtures.phones` and `art::face`. Inert socket and dimmed legend in source. | `dormant-phones.png` |
| Rail and window | `strip::Rail::{Plugin, Effects}`, `strip::hit_with_key_height`, `editor::height_in`. Preset, favourite, pager, save, panel, page keys, settings and resize. | `default.png`, `standalone.png`, `collapsed.png`, `collapsed-compact.png` |
| Wheels and Global | `art`, `interact`, `strip::Bank`, `strip::Readout`, `strip::velocity`, `editor/velocity.rs`. Wheel travel, note priority, retrigger, glide, decay, live velocity jack and ten lamps, voices, stereo, output, readouts and stereo field. | `global.png`, `velocity-routing.png` |
| Keys | `keyboard::{rect, white_shape, hit}`. 26 naturals and 18 accidentals, OCTAVE ± and range. Each key should travel at a hinge. A key's rectangular bound includes area removed from the actual white-key polygon. | `keys.png`, `parts.png` |
| LFO | `strip::lfo`, `editor/lfo_page.rs`. Four scopes, waveforms, modes, rates, levels, fade, phase, timing, polarity, mono, on and routing targets. OUT and LEVEL share a jack. Waveform menu has its own mode/reverse actions. | `lfo.png`, `lfo_menu.png`, `routing.png` |
| Macro | `strip::macros`, `editor/macros.rs`. Six named sources with six separate patch jacks. Macro replaces the wheel column and can coexist with the selected right page. | `macro.png` |
| Expression | `strip::mpe`, `editor.rs`. Pressure and timbre to modulation and cutoff, input and destinations, velocity curve, floor, last value and response. | `exp.png` |
| Arpeggiator | `strip::arp`, `editor.rs`. On/hold, five direction keys, tempo divisions, octaves, gate and swing. | `arp.png` |
| Standalone effects | `strip::fx`, `editor/fx_pins.rs`, `editor.rs`, `lib.rs`. Four slots with on/off and lock, four pins per slot, pin values and menus. FX, scan retry, effect selection, order and the parameter browser depend on the standalone effects chain. | `fx.png`, `fx_browser.png` |
| Presets and edits | `presets::drawer`, `editor.rs`. Search, filters, tags, names, favourites, row scroll, init, revert, restore, update, save, rename, tag edit, MIDI Learn and delete confirmation. | `presets.png`, `preset_edit.png` |
| Settings and child menus | `editor.rs`, `editor/mapping.rs`, `editor/agent.rs`. Installed and built-in looks, print, lettering, dials, hover cables, size, wheel, MIDI mapping, MPE, shutter, agents and What's New. | `settings.png`, `settings_submenu.png`, `midi_list.png` |
| Parameter and modulation overlay | `editor.rs`, `editor/entry.rs`, `editor/lfo_page.rs`, `editor/macros.rs`. Value entry/errors, MIDI marks, targets, route depth, remove/remove all, colour, edges, tooltip and patch. | `parameter_menu.png`, `modulation_overlay.png`, `routing.png` |
| Notices | `editor.rs`, `whats_new.rs`, `standalone_error.rs`. Update, realtime, release notes with scroll and dismissal, standalone start error and settings status. | `notices.png` |
| Standalone header | `art::{tempo_window, tempo_key_hit}`, `editor.rs`. Tempo, TYPING, MIDI and PANIC. Hosts use their own tempo. | `standalone.png` |
| Standalone Audio & MIDI | `standalone_settings::Dialog`. Nine settings rows, selection list and scroll, backend and config status, exact Refresh, Cancel and Apply/Done. | `standalone_settings.png`, `refresh-focused.png`, `audio-selection.png` |

Default, compact and closed drawings show the plug-in rail. The standalone drawings show the wider feature set enabled by an effects chain. Standalone with effects disabled uses the plug-in rail and its larger name window. CLAP, VST3 and AU editor scope is represented by the common plug-in view. This theme targets the dedicated preview. Real host UI and standalone executable integrations have separate acceptance tests if the target changes.

The 450 rows in [controls.toml](controls.toml) are scene mappings. Live lists and menus repeat their row templates according to runtime data, and a contextual menu consumes input over its parent. Their snapshot template rectangles are planning envelopes. They are not absolute stock hit rectangles. The source styles for typing, focus, disabled, errors and modal dismissal still need a compositor. The optional audio backend row in the snapshot is a heading in the live source. Its tempo-source entry describes live tempo context. Neither becomes a separate clickable setting. The sample values in the drawings are illustrative.

The [source comparison](source-comparison.md) distinguishes independent interactive hit geometry, display envelopes and conditional targets.
