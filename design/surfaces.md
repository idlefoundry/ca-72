# Ligne Claire Explorer · CA-72 editor surfaces

Census for the GitHub editor at `7f8ffe37`. The concept scene has 456 mapped objects. Alternate pages and templates are grouped in separate Blender collections, with flat proofs for each secondary collection. The main assembly shows the standalone rail variant so FX is visible. The host rail omits the FX key.

| Surface | Controls and states | Concept evidence |
| --- | --- | --- |
| Audio face | Oscillator ranges, waveforms and frequencies, conditional MOD and TIMED keys, mixer, sidechain and noise color, filter poles and mode, contours, output and feedback | Hero, angled hero, native-width front |
| POWER, OVERLOAD and QUALITY | Rocker and lamp, overload intensity, quality detents, shutter, LO hamster wheel, HI amber lens and ULTRA Tesla lens | Main and hardware states, reusing the source quality artwork |
| Left bay | Glide and decay switches and passive sockets, pitch and mod wheels, priority, retrigger, velocity jack and ten LEDs | Main assembly |
| Header and window | Current fixed badge, hover tip, resize grip, compact panel and expanded lower configurations | Main, state sheet and individual lower studies |
| Preset and navigation rail | MACRO, favorite, preset name, previous/next, save, PANEL, GLOBAL, KEYS, LFO, ARP, FX in standalone, EXP and settings | Main assembly |
| GLOBAL | Mono, poly and unison, voices, stereo mode, placement, detune, width, inner, entropy, drive, level and auto gain | `pages/global.png` |
| KEYS | 26 notched white keys and 18 black keys, octave steps and range | `pages/keys.png`, white and black travel on the state sheet |
| MACRO | Six pots, names and routing sockets, independent of the selected lower page | `pages/macro.png`, routing and value templates |
| LFO | Four lanes with wave, rate, phase, fade, polarity, on, mode, mono, time/sync, level and routing | `pages/lfo.png`, LFO menu proof |
| EXP | Expression input, response, pressure and timbre routing, velocity floor and curve, readouts and last input | `pages/exp.png` |
| ARP | On, hold, five patterns, rate, swing, gate and octaves | `pages/arp.png` |
| Preset browser | Search, filters, tags, list, star, Save As, Init, Rename, Delete, Restore, Revert, Close and update | `pages/presets.png`, list and edit proofs |
| Context and routing | Parameter modes and ranges, assignment paths, mod source and target, route depth, removal, LFO and macro edits, numeric entry, hover and MIDI marks | Context, modulation overlay and LFO menu proofs |
| Settings and MIDI | Skins, lettering, dials, zoom, hover cables, wheel source, MPE, quality shutter, MIDI Learn and mapping list | `pages/settings.png`, submenu and MIDI proofs |
| Standalone corner | Tempo, Typing, Panic and MIDI map access | Standalone proof |
| Standalone Audio & MIDI | Devices, channels, rate, buffer, MIDI inputs, tempo, menu paging, status, Refresh, Cancel and Apply/Done | `pages/standalone_settings.png` |
| Standalone FX | Four slots, bypass, locking, search, sorting, replacement, parameter pinning and modulation | `pages/fx.png`, browser and pin proofs |
| Notices | Release notes, updates, real-time capacity, standalone error and first-use ULTRA dismissal | Notices proof and warning on the state sheet |

GLOBAL, KEYS, LFO and EXP are alternate lower pages. MACRO replaces the wheels independently. ARP and FX share the sliding drawer slot. The preset drawer spans the lower area. The ten native-width page renders show representative layouts and sample values in place below the shared upper instrument and rail. Context menus and repeatable rows are templates.

`controls.toml` records canonical source poses and hit bounds. `upper-placement.json` and `concept/placement.py` move the instruments' fixtures into the concept. `concept/pages.py` preserves source axes for fixed pages and lays out study templates for overlays. The Rust check walks `Params::param_map()`, `Arrangement::official()`, rail banks, keyboard and drawer APIs, and editor routes. Hosted bypass, circuit lock and the legacy filter mode are the three documented host-only or compatibility parameters.

The current badge is fixed. The round-1 reverse badge is retained as a separate study for comparison.
