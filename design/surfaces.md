# Alpine Cartography surfaces

| Surface | Source and dispatch | Drawing evidence |
| --- | --- | --- |
| Upper and output | `Arrangement::official`, `art`, `interact::hit`, `Editing::press_target` | Oscillators, mix, filter, envelopes, main output, POWER, PHONES and the QUALITY well. TIMED appears only in LO RANGE. MOD appears only in continuous waveform mode. |
| Rail and compact window | `strip::Rail::{Plugin,Effects}`, `strip::hit`, `Editing::on_rail`, `Editing::hit` | Both layouts, narrow and collapsed windows, dot-matrix preset name, matching grip clipping. |
| Wheels | `art::column`, `art::jacks`, `strip::velocity`, `Editing::off_panel` | PITCH and MODULATION wheels, priority and contour switches, active VELOCITY jack and meter. Dim GLIDE and DECAY sockets have physical bounds and no hit targets. |
| GLOBAL | `strip::{Bank,Readout}`, `Editing::strip_press` | Modes, placements, readouts, controls and voice field. |
| KEYS | `keyboard::{rect,hit,OCTAVE_BUTTONS}`, `Editing::press` | 44 notes, octave keys and range. Part studies show white and black key travel. |
| LFO | `strip::lfo`, `interact::hit_lfo`, `editor/lfo_page.rs` | Four LFOs, sockets, traces and contextual options. |
| MACRO | `strip::macros`, `interact::hit_macro`, `editor/macros.rs` | Left-bay replacement with six controls, sockets and editable names. |
| EXP | `strip::mpe`, `Editing::mpe_press` | Expression, pressure, timbre and velocity with data and readout variants. |
| ARP | `strip::arp`, `Editing::arp_press` | Drawer over right-hand page, controls and direction keys. |
| Presets | `presets::{DrawerRenderer,drawer_hit}`, `Editing::in_drawer`, `Editing::keyed` | Browser over lower bay, list, tags, search, save, rename, delete, restore, status and keyboard navigation. |
| FX | `strip::fx`, `fx_view`, `editor/fx_pins.rs` | Standalone effects drawer, optional pin tray and browser, loading/bypass/error and reorder paths. |
| Menus and editing | `learning.rs`, `editor/{entry,macros,lfo_page}.rs`, `value_entry.rs` | Settings, submenus, MIDI list, modulation, tooltips and value entry. Dynamic menu and list items are reusable placement templates. |
| Standalone corner | `art::{tempo_window,tempo_key_hit}`, `Editing::{tempo_press,keyed}` | TEMPO, TYPING, MIDI and PANIC on standalone, including collapsed view. |
| Audio & MIDI | `Dialog::{svg,press,key,frame}`, `standalone_dialog`, plugin-kit standalone `AppHandle` | Initial values, full focus order, Refresh result, list paging, status, error and apply/done states. |
| Notices | `Editing::{ultra_note_for,press,keyed}`, `learn.rs`, `whats_new.rs`, `standalone_error.rs` | First-use ULTRA, release notes and update, realtime, and standalone errors. |

The source/vector replay records placement and coverage. Representative menu, notice, and
browser studies use placement templates or synthetic list values. Native draw and dispatch
use the indicated source entry points. They need the native replay at the next stage.
