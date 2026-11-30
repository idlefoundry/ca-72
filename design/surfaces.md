# Surface and state audit

All rows are in scope for the CA-72 preview. The elevation filenames below refer to the files in the
drawings handoff. Each SVG has a 1380 px default raster, 860 px minimum-width raster and a 3840 px
drawing raster. Modal catalogue sheets depict representative templates under the same desk palette.
Repeated or conditional rows are populated by the source, including installed devices, presets and
third-party FX parameter lists.

| Surface | Live source | Drawing proof and state coverage |
| --- | --- | --- |
| Upper voice, performance, power and QUALITY | `Arrangement`, `controls::CONTROLS`, `interact`, `art`, `ultra` | `host-global`, `static-plate`, `neutral-global`. The source maintains continuous values, oscillator/filter detents, on/off switches, timed values, LO/HI/ULTRA and lamps. QUALITY ink and animation are native follow-up. `dormant-phones` shows the source's sole upper inactive jack. |
| Preset and page rail | `strip::Rail`, `StripTarget::Bar` | `host-global`, `standalone-global` show host and standalone rail positions and their source-sized targets. Standalone FX is available when that rail is present. Name/favourite/dirty, glow and held states belong to runtime. |
| Collapsed panel and resize | `Editor::height_in`, `COMPACT_GRIP`, `art::GRIP` | `host-compact`, `standalone-compact`, `host-global`; expanded and compact grip extents differ. |
| GLOBAL and wheel column | `strip::Bank`, `Readout`, wheel source and `strip::velocity` | `host-global`. Mode, stereo placement, output trim, readouts, voice field, PRIORITY, GLIDE, RETRIGGER and DECAY. Velocity jack and ten indicators, plus pitch/mod wheels. |
| KEYS | `keyboard::rect`, `white_shape`, `hit` | `host-keys`, `parts-study`. 44 notes, width and notch precedence, octave ± and range glass. Pressed and released natural/sharp specimens. |
| LFO | `strip::lfo::places`, `interact::hit_lfo`, `editor/lfo_page.rs` | `host-lfo`, `lfo-menu`. Four channels, scope, mode, mono, rate/phase/fade, waveform and reverse/shape, timed, bipolar/unipolar, on/off, levels, targets and route sockets. |
| MACRO | `strip::macros`, `editor/macros.rs` | `host-macro`, `routing-example`. Six sets of pot, name and jack in place of the wheels. Names, colour, assignment, ring and hover overlays are dynamic. |
| EXP | `strip::mpe`, `editor/velocity.rs` | `host-exp`. Input, latest note, response and modulation display, pressure/timbre amounts, velocity curve/floor and signed readouts. |
| ARP | `strip::arp`, editor drawer stack | `host-arp`. Enabled/latch/direction banks, rate, octave count, gate and swing. Remembered KEYS page remains visible underneath. |
| Preset browser and tag list | `presets::DrawerTarget`, `presets/drawer.rs` | `host-presets`, `preset-list` and `preset-edit`. Factory/mine/favourites/all, search, tag chips, name and tag rows, star, save, rename, delete, restore, revert, init, current update and confirmations. |
| MIDI map, learn and assignments | `editor/mapping.rs`, `learn`, `presets/drawer.rs` | `midi-list`, `settings-submenu`. Learn/cancel/remove, assigned and reserved rows, CC value and status. |
| Modal controls and typed values | `editor::context_menu`, `value_entry`, `modulation` | `parameter-menu`, `lfo-menu`, `modulation-overlay` and `routing-example`. Menus and text, assignment colour/routes, assign/remove, editable depth, MIDI marks, invalid values and tooltips. |
| Settings and submenus | `Editorial::settings` actions in `editor.rs`, `settings.rs` | `settings`, `standalone-settings`, `settings-submenu`. Appearance, text/print, dials, size, updates, cable visibility, wheel source, MPE, standalone audio and agent settings. Audio & MIDI entry is conditional on standalone. |
| Notices and errors | `whats_new`, editor notifications and standalone errors | `notices`, `standalone-notices`, `standalone-audio-midi-error`; update, release notes scrolling and close, real-time audio status, settings status and device errors. |
| Standalone top corner | `art::tempo_key_hit`, `art::tempo_hit` | `standalone-global`, `standalone-compact`; tempo dot matrix, typing, MIDI and panic. |
| Standalone Audio & MIDI | `standalone_settings.rs::Dialog` pointer, key and SVG paths | `standalone-audio-midi-open`, `-choices`, `-error`. Nine value rows, backend and tempo status, Refresh, Cancel, Apply/Done and menu/focus/error states. Refresh's 285 × 75 rectangle, pointer, keyboard and draw branches are checked from source. |
| Standalone FX and pins | `strip::fx::FxTarget`, `editor/fx_pins.rs`, `ca72_plugin::Ca72::process` | `standalone-fx`, `fx-browser`. Four slots, supported pin fields, knobs and menus, lock, on/bypass, search/order/filter, replace/remove/retry, step and confirmation. Standalone external effect windows use each effect's own editor. |

State lists are in [controls.toml](controls.toml). Every row still awaits its native scene, runtime
state and interaction proof. The drawing package provides representative visual states under the
CPU-light assignment.
