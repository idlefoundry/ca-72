# Source surfaces and drawing status

The proof stems below each have vector and raster files at 1380, 860 and 3840 px wide. Pages share the same viewport and scale. The compact-width files narrow the whole elevation. The two separately named collapsed views fold the lower bay. The contextual overlay drawings use sample content, and several use a catalogue of mutually exclusive choices. Their layout and native focus still need replay.

| CA-72 surface | Stock placements | Vector proof and state coverage |
|---|---:|---|
| Upper synth and fixtures | 53 | `global`, `oscillator-conditions`, `static-plate`, `fixture-states`, `parts`. PHONES ships dimmed in the upper output bank. TIMED appears at LO and MOD in continuous-wave mode. FEEDBACK is shown dimmed. |
| Preset rail | 14 | `global`, `standalone-global`, `host-collapsed`, `standalone-collapsed`. Standalone adds FX. |
| Left-hand controller | 17 | `global`, `keys`, `lfo`, `first-patch`. Dim GLIDE and DECAY jack fixtures and live velocity source. |
| GLOBAL | 24 | `global`, voice mode, stereo, placement, gain, seven dials and their fields. |
| KEYS | 47 | `keys`, `key-travel`. 26 naturals, 18 accidentals, octave controls and range display, released and depressed travel studies. |
| LFO | 48 | `lfo`. Four columns with controls, scopes, output jacks and display. |
| LFO context | 8 | `lfo-menu`. Reverse and Waveform Mode families for each column. |
| MACRO | 18 | `macro`. Six editable names, pots and output jacks replace the left hand. |
| EXP | 16 | `exp`. Pressure, timbre, velocity, curve, floor, response and target values. |
| ARP | 15 | `arp`. ON/HOLD, direction choices and knob/readout pairs. |
| Standalone FX | 9 | `fx`. Four names and ON buttons, LOCK, standalone output routing. |
| FX pins | 48 | `fx`. Four pin controls, fields and menus per slot, representative configured route. |
| FX browser | 19 | `fx-browser`. Search, sort, results, commands, confirmations and error families. |
| Preset drawer | 15 | `presets`. Search, tabs, INIT, preset actions, MIDI Learn, update and close. |
| Preset result and status | 6 | `presets`. List row, star, preset name/tags, tag chip and update status. |
| Preset editing | 7 | `preset-edit`. Save, edit and delete form catalogue. |
| MIDI mapping | 7 | `midi-list`. Learn, remove, controller, reserved and status families. |
| Modulation and direct entry | 16 | `modulation-overlay`, `first-patch`. Assignment, colour, depth, removal, rename, tooltip and entry. |
| Parameter menus | 5 | `parameter-menu`. Waveform mode/direction, glide range and standalone bend. |
| Settings | 19 | `settings`. Look, print, dial, sizing, cables, MPE, audio, agents. |
| Settings submenus | 10 | `settings-submenu`. Wheel source/CC, window size, MPE, shutter and learn/menu families. |
| Notices | 9 | `notices`, `ultra-expanded`, `ultra-collapsed`. Release, update, settings, realtime/device error and conditional ULTRA first use. Compare dismissed state to `global` or `host-collapsed`. |
| Standalone corner | 4 | `standalone-global`, `standalone-collapsed`. Tempo, TYPE, MIDI and PANIC. |
| Standalone Audio & MIDI | 18 | `standalone-settings`, `standalone-rate-menu`, `standalone-device-page`, five `standalone-audio-*` cases. Fields, backend, status, issue, Refresh, Cancel, Done/Apply and choice pager. |
| Resize grip | 1 | Lower-right corner on all expanded and folded instrument proofs. |

Total is 453 placements, 155 mapped host parameter IDs across 139 placements, 314 other placements, and all 117 stock panel control IDs. A placement may multiplex multiple parameters or name a virtual instance family. Three exclusions come from the checked stock input. Static screws and the dormant GLIDE and DECAY jacks are fixture geometry outside the placement count. Dormant PHONES has its own ID and no route.

The source editor and standalone pointer and keyboard paths are in [input-routes.md](input-routes.md). Materials, part roles and source routing are in [parts.md](parts.md). State arrays in the generated control manifest describe the later native coverage. The files in this handoff cover the drawing stage.
