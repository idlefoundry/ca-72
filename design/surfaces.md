# Preview surface register

The synchronized inventory supplies planning IDs and state families. The table tracks all CA-72-owned surfaces found in the stock editor and standalone. “2D sample” means a static SVG at the stock logical scale. Live validation and production proofs are pending throughout.

| Surface | Source owner | Current proof and states to cover |
| --- | --- | --- |
| Upper panel | `Arrangement::official`, `controls::CONTROLS`, `interact::hit`, `Editing::off_panel` | 2D full and compact samples. Continuous pots, each selector legend/detent, waveform mode and shape, timed frequency/division, switches/rockers, MOD direction, hidden versus shown MOD and TIMED keys. |
| POWER, overload, QUALITY and passive fixtures | `art::POWER_BOUNDS`, `ultra.rs`, upper `render.rs`, official fixtures | Neutral 2D bezels. Cover power fade/off/on, overload intensity, LO hamster, HI lamp, ULTRA coil and hidden shutter. Separate off-state study for passive PHONES. |
| Preset/page rail | `strip::Rail::{Plugin, Effects}`, `presets::BarTarget`, `strip::worn` | 2D plug-in and Effects rail samples. Prev/next, name/dirty/edit, star, save, panel collapse, page tabs, settings and standby/active light levels. Preserve host-specific FX presence and geometry. |
| Wheels and velocity | `Place::Column`, `strip::LEFT_HAND`, `strip::velocity` | 2D wheels. Bend/mod travel, priority/retrigger/glide/decay, velocity jack, cable and ten lamp levels. |
| GLOBAL | `strip::{Bank, Readout, Field}`, `Scene` | 2D lower-bay sample. Voice mode/count, entropy, stereo mode/placement/voice field, width/inner/detune, drive/auto gain/level, typed fields and displayed measurements. |
| KEYS | `keyboard::{rect, white_shape, hit, Target}` | 2D full frame and separate travel sketch. 44 keys, both travel states of each, octave ± and range, disabled/disallowed pitches and typing or MIDI feedback. |
| LFO | `strip::lfo::LfoTarget`, `editor/lfo_page.rs` | Planned. Four channels, waveform/shape, mode, rate/time division, polarity, reverse, phase, fade, level, mono, on, scopes, jacks, routing menus and editing/assignment states. |
| MACRO | `strip::macros::MacroTarget`, `editor/macros.rs` | Planned. Six named and colourable lanes, values, jacks, typing/rename and assignment states. Show alternate wheels-area layout. |
| ARP | `strip::arp::ArpTarget`, editor and `arp.rs` | Planned. On, hold, five directions, rate, octaves, gate and swing, typed input and playable-key context. Current 3D compositor needs this page. |
| EXP | `strip::mpe::MpeTarget`, `strip::velocity`, `editor/velocity.rs` | Planned. Pressure/timbre routing, signed targets and depths, velocity curve/floor, response plot, readout edit/invalid and assignment states. |
| Preset browser, list and edits | `presets::{DrawerTarget, FieldId, Edit}`, `presets/drawer.rs` | 2D drawer sample. Open/reveal/close, search, category, tags, preset selection and favourite, save-as/rename/delete/revert/restore/init prompts, metadata and update status. |
| MIDI Learn and assignment list | `presets::MidiAction`, `learn.rs`, `editor/mapping.rs` | Planned. Waiting/active/cancel/remove/clear, per-control marks, dynamic rows, scroll and blank list. |
| Settings and submenus | `editor.rs` settings actions, `learn.rs` | Planned. Looks and installed packs, type size, print and dials, size, cable hover, wheel source/CC, MPE/timbre, QUALITY shutter and standalone AGENTS status/setup. Include compact placement. |
| Parameter menus and live overlays | `Editing::context_menu`, `learn.rs`, `modulation.rs`, `value_entry.rs`, editor entry/mapping | Planned. Menus, alt modes, assignment/rings/cables, hover tip, raw entry/invalid, editing, dismissal and feedback. |
| Notices and release notes | `whats_new.rs`, editor notices and settings | Planned. First-run and update notices, links, dismissal, session and failure feedback, scrolling and compact/large-lettering forms. |
| Window | `height_in`, `Editing::hit`, `art::GRIP` | 2D expanded/compact profiles. Both grips, size presets and scaling, transient expansion for presets, refused host resize and restoration of page/preferences. |
| Standalone transport and Audio/MIDI | `art::TempoKey`, `tempo_window`, `bin/standalone.rs`, editor settings | Planned. Tempo and tempo editing, typing toggle, MIDI status, panic, audio backend/device/channels/rate/buffer, external input, MIDI input/channel, apply/cancel/error. |
| Standalone FX strip, pins and browser | `strip::fx::{FxTarget, FxOrder}`, `editor/fx_pins.rs`, `docs/fx-host.md` | Planned. Slots, on/bypass, plug-in name/load/error, reorder/clear/open editor, pins/value entry/menu/learn, search/filter/order/scroll and unavailable states. Third-party UI is the external plug-in's own window. |

Before the concept review, render the 4K Cycles hero and its default-size counterpart, compare placement and caption gaps, and capture each physical part type in the hero or a labelled same-rig study. Keep supported dormant fixtures in a separate study. Full-build evidence must cover each surface and its states, preserve values and selected states as live layers, and pair each canonical entry with its source and interaction checks.
