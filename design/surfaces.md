# CA-72 surface inventory

The 449-entry Flight Director '65 source snapshot supplies the IDs, conditional states and initial lower geometry. This draft inherits the source pages and expresses them in Memphis materials. The proofs illustrate representative states and show placements. Native rendering and live interaction are pending for every row.

| Surface | Source and behavior | Vector proof |
| --- | --- | --- |
| Upper, POWER, OVERLOAD, QUALITY, dormant PHONES | `Arrangement`, `interact::hit`, `art`, `ultra`. LO hamster, HI lamp, ULTRA coil, shutter and live intensity. | [Default](proofs/default.svg), [compact](proofs/compact.svg), [parts](proofs/parts.svg), [dormant jack](proofs/dormant-phones.svg) |
| Plug-in and standalone preset rails | `strip::Rail`, preset display, MACRO, favourites, arrows, save, PANEL, GLOBAL, KEYS, LFO, ARP, standalone FX, EXP and settings. | [Rail](proofs/rail.svg), [collapsed](proofs/collapsed.svg) |
| Wheels and GLOBAL | `strip`, `strip::velocity`. Pitch/mod wheels, glide, decay, retrigger, note priority, velocity source and indicators, voice/stereo/output banks and readouts. | [Global](proofs/default.svg) |
| KEYS | `keyboard::hit`, 44 irregular keys, octave buttons and range. | [Keys](proofs/keys.svg), [parts](proofs/parts.svg) |
| LFO | `strip::lfo`, four lanes with scope, controls, OUT/LEVEL assignment and target list. Wave mode/reverse context menu. | [LFO](proofs/lfo.svg), [menu](proofs/lfo_menu.svg) |
| MACRO | `strip::macros`, six knobs, assignment jacks and editable names coexist with the active right bay. | [Macro with keys](proofs/macro.svg) |
| EXP | `strip::mpe`, pressure, timbre, velocity, input and destination displays and response graph. | [Expression](proofs/exp.svg) |
| ARP | `strip::arp`, on, hold, direction, timing, octaves, gate and swing. | [Arpeggiator](proofs/arp.svg) |
| Standalone FX | `strip::fx`, slots and lock, pinned controls and their menus, scan/retry, effect search and parameter browser. | [FX and pins](proofs/fx.svg), [FX browser](proofs/fx_browser.svg) |
| Preset browser and edit states | `presets::drawer`, search, filter, tags, favourite, source lists, init, revert, restore, update, MIDI Learn, save, rename and delete confirmation. | [Presets](proofs/presets.svg), [edit states](proofs/preset_edit.svg) |
| Settings and submenus | `editor.rs`, `learning.rs`, look, print, lettering, dial units, window size, wheel source, MPE, quality shutter, agents and update history. | [Settings](proofs/settings.svg), [submenus](proofs/settings_submenu.svg) |
| Parameter menu, MIDI and assignments | `editor.rs`, `learning.rs`, direct entry, context actions, mapping marks, patch cables, target list, depth, colour, edges and popups. | [Parameter menu](proofs/parameter_menu.svg), [MIDI list](proofs/midi_list.svg), [overlays](proofs/modulation_overlay.svg) |
| Notices | `editor.rs`, `whats_new.rs`, `standalone_error.rs`. Status, update, realtime, release notes and standalone error with dismissal. | [Notices](proofs/notices.svg) |
| Standalone top corner and audio/MIDI setup | `art::tempo_window`, `art::tempo_key_at`, `standalone_settings.rs`. Manual tempo, typing, MIDI, panic, audio and MIDI configuration and error states. | [Standalone](proofs/standalone.svg), [setup](proofs/standalone_settings.svg) |
| Resize and collapsed panel | `editor.rs`, `interact::hit`. Source grip in both window heights. | [Compact](proofs/compact.svg), [collapsed](proofs/collapsed.svg) |
