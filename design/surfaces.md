# Source surfaces and drawing coverage

The 3108 × 1959-unit drawing expands to 1380 × 870 px at the default width and 860 × 542 px at minimum width. Folding the lower bay has its own 1201-unit stop. The host and standalone share a synth path. The standalone adds tempo, TYPING, MIDI, PANIC, Audio & MIDI setup and FX.

All proof stems below have default, compact and 4K SVGs and matching PNGs. The indexed overlays illustrate representative states. Open menus, selected tabs, live screens and cables are compositor layers. The neutral upper print is in static-plate. The manifest records hit coordinates, natural-key polygons, state plans, both rail variants and conditional availability.

| Source surface | IDs | Drawing evidence | Native coverage still needed |
|---|---:|---|---|
| Upper synth and fixtures | 53 | global, static-plate, fixture-states, parts. Dormant PHONES appears only in the part study. | Timed and continuous selector choices, switches, detents, modulation, power and Quality transitions. |
| Host and standalone rail | 14 | global, standalone-global, host-collapsed, standalone-collapsed. | Draw state/light, favourites, preset actions, page and fold transitions. |
| Left hand | 17 | global, lfo, keys and other compatible elevated bays, first-patch. | Wheel spring/drag, priority, velocity levels and patch availability. |
| GLOBAL | 24 | global. Voice mode, stereo, placement, gain, seven dials and displays. | Voice positions, direct readout entry, enable/disable and gain states. |
| KEYS | 47 | keys, key-travel. 26 naturals, 18 accidentals, octave controls and range display. | Native physical travel, disabled range, note hold/release and typing. |
| LFO | 48 | lfo. Four waveform/rate/phase/fade columns and scopes, output jacks/displays. | Trace, playhead, mute, gate modes, timed rate and target assignments. |
| LFO context menus | 8 | lfo-menu. Reverse and Waveform Mode families per column. | Anchored menu choices and continuous-mode conditions. |
| MACRO | 18 | macro. Six names, knobs and sockets replace the left hand. | Rename and caret, output colour, route depth, preset state. |
| EXP | 16 | exp. Pressure, timbre and velocity, curve, floor, response and routed values. | Signed values, MPE and response/meter layers. |
| ARP | 15 | arp. ON/HOLD, direction and knob/readout pairs. | Rate detents, order, gated note states and correct tempo source. |
| Standalone FX | 9 | fx. Four names, ON buttons and LOCK. | Empty, occupied, faulted, inserted, locked and reordered states. |
| FX pins | 48 | fx. Four pin controls, fields and menus per slot. | Occupied and first-free logic, bypass, right-click choices and browser priority. |
| FX browser | 19 | fx-browser. Search, sort, lists, commands, confirmations and error families. | Contextual list frames with scrolling, matching, parameter/FX selection and menu actions. |
| Preset drawer | 15 | presets. Search, tabs, INIT, actions, MIDI Learn, update and close. | Source navigation across factory, saved, edited, dirty and empty states. |
| Preset lists, tags, status | 6 | presets. Amber glyph layer in separate glass. | Virtual result rows, favourites, tag/list scroll and live update phase. |
| Preset edit | 7 | preset-edit. Partitioned catalogue of save, edit and delete forms. | Actual contextual forms and valid/cancel/error states. |
| MIDI mapping | 7 | midi-list. Learn, remove, controller, reserved and status families. | Map/list scrolling, learn/clear and keyboard focus. |
| Modulation and direct entry | 16 | modulation-overlay and first-patch. Assignment, colour, depth, remove, rename, tooltip and direct entry. | Ropes, rings, entry status, assignment and valid targets under actual interaction. |
| Parameter menus | 5 | parameter-menu. Oscillator waveform modes, glide range, standalone bend. | Native anchoring, selection and filter/switch state. |
| Settings | 19 | settings. Looks, print, dials, sizing, cable visibility, MPE, audio and agents. | Host/standalone visibility and local status. |
| Settings submenus | 10 | settings-submenu. Wheel source/CC, window size, MPE, shutter and learn/menu variants. | Anchored choices, focus and policy/source availability. |
| Notices | 8 | notices. Release scroll/close, update, settings, realtime, device error/close. | Individual notice content, focus, gating, scroll and close. |
| Standalone corner | 4 | standalone-global, standalone-collapsed. Dot-matrix tempo and keyboard pictogram. | Tempo, MIDI and typing modes, panic press and release. |
| Standalone Audio & MIDI | 16 | standalone-settings, standalone-rate-menu. Nine setting rows, menus, footer actions, info and status. | Live device enumeration, choices, refresh, focus, validation/apply/device restart and errors. |
| Resize grip | 1 | All windows, located at their individual lower-right edges. | Aspect-locked resize and host/standalone behaviour. |

Source replay covers 155 visible parameters mapped across 139 placements, 311 other placements and 117 panel IDs. A control can multiplex parameters, such as stepped and continuous oscillator waveforms. The manifest records three host parameters omitted by the existing editor and explains why.

Audio & MIDI Refresh was absent from the planning snapshot. The pointer condition at [standalone_settings.rs](../crates/ca72-plugin/src/standalone_settings.rs) yields [405, 1510, 690, 1585] in the original editor coordinates. Its keyboard focus stop is ROWS and both routes reach app.refresh(). The drawing translates these bounds to [405, 1670, 690, 1745].

The live Rust geometry replay covers official upper body targets, both rail variants, keyboard, and the standalone dialog. Lower widgets reuse the snapshot dimensions with corrections read from the source for toggle, cap, macro and FX hit padding. Virtual overlay families use proposed drawing boxes because row size and precedence depend on the source widget and content. The native manifest test must enumerate actual target/state rules and confirm dynamic menus and repeated data rows under the compositor.
