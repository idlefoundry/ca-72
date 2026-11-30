# CA-72 surface audit

The proof names below identify SVG and PNG pairs in the exact-commit evidence
directory. The number is a manifest-role count. Repeated menu, browser, and
popup rows describe roles whose extent is computed from source data and fonts.
The fixed drawing coordinates and hit envelopes are in
[controls.toml](controls.toml). Each row has a source-vector example. Live native
rendering and interaction are pending for every row.

| Surface | Roles | Source owner | Proof |
|---|---:|---|---|
| Upper | 53 | `Arrangement::official`, `interact::hit`, `art::panel`, `Editing::off_panel`, `ultra::Opening` | `global`, `compact`, `oscillator-conditional`, `quality-hi`, `quality-ultra`, `quality-hidden` |
| Rail | 14 | `strip::Rail::{Plugin,Effects}`, `strip::hit_with_key_height`, `presets` | `global`, `compact`, `standalone-compact` |
| Wheels and velocity | 19 | `Place::Column`, `art::column`, `strip::velocity` | `global`, `keys` |
| Global | 24 | `strip::{Bank,Readout}`, `Place::Strip` | `global`, `macro` |
| Keyboard and octave | 47 | `keyboard::{rect,white_shape,hit,OCTAVE_BUTTONS}` | `keys`, `parts-and-travel` |
| LFO | 48 | `strip::lfo::{places,title,hit}`, `editor/lfo_page.rs` | `lfo`, `modulation_overlay` |
| LFO menus | 8 | `editor/lfo_page.rs`, `learning.rs` | `lfo_menu` |
| Macros | 18 | `strip::macros::hit`, `editor/macros.rs` | `macro` |
| Expression | 16 | `strip::mpe`, `expression.rs` | `exp` |
| Arpeggiator | 15 | `strip::arp::{inside,hit}`, `arp.rs` | `arp` |
| FX chain | 9 | `strip::fx::{inside,hit,FxScene}`, `fx_view.rs` | `fx` |
| FX pin fields | 48 | `FxScene::{depth,hit,pin}`, `editor/fx_pins.rs` | `fx-pins` |
| FX browser, parameters and actions | 20 | `strip::fx::{list_rect,list_hit,FxScene::hit}`, `fx_view.rs`, `fx_view/parameters.rs` | `fx_browser`, `fx-parameters`, `fx-actions` |
| Preset browser | 15 | `presets::{PresetKey,Tab,drawer_hit}` | `presets` |
| Preset results | 6 | `presets/drawer.rs`, `library.rs` | `presets` |
| Preset edits | 7 | `preset_actions.rs`, `editor/entry.rs` | `preset_edit` |
| MIDI assignment list | 7 | `learning.rs`, `presets/drawer.rs` | `midi_list` |
| Modulation overlays | 16 | `modulation.rs`, `value_entry.rs`, `learning.rs` | `modulation_overlay` |
| Parameter menus | 5 | `Editing::context_menu`, `learning.rs` | `parameter_menu` |
| Settings | 19 | `learning::open_settings_menu`, `settings.rs` | `settings` |
| Settings submenus | 10 | `learning.rs`, `editor.rs` | `settings_submenu` |
| Notices | 9 | `Editing::{move_opening,ultra_note_for,press}`, `whats_new.rs`, `standalone_error.rs`, `update.rs` | `notices`, `ultra-split`, `ultra-unsplit` |
| Standalone corner | 4 | `art::{tempo_hit,tempo_key_hit,TempoKey}`, `playing.rs` | `standalone-compact`, `standalone-no-fx` |
| Standalone Audio & MIDI | 20 | `standalone_settings.rs::{Dialog,SelectionMenu}` | `audio-midi-ready`, `audio-midi-error`, `audio-midi-page1`, `audio-midi-page2` |
| Resize grip | 1 | `art::GRIP`, `Editing::hit`, `COMPACT_GRIP` | `global`, `compact` |

## Source behavior to verify in the native pass

- **Standalone Refresh.** The footer's first action has the half-open hit box
  `[405,1510,690,1585)` (285 × 75). Tab reaches it at focus index 9 and Enter
  runs the same refresh dispatch as a click. The dispatch stores an error in
  the dialog. The open picker consumes its own events before Refresh.
- **Picker paging.** The representative MIDI CHANNEL menu has 17 choices, at
  most 10 visible 64-unit rows, and a 72-unit footer. At this anchor its footer
  is `[895,1423,2705,1495)`. The split at x = 1800 changes the highlighted
  index by ±10. PageUp/PageDown take the same path, clamped at each end. In
  shorter lists the caption changes and the footer still receives clicks.
- **Standalone status.** STOPPED, STARTING, RUNNING, RECOVERING and ERROR share
  a read-only line with the actual sample rate, callback frame count, buffer
  duration and priority when available. The following issue line chooses the
  local error, host error, validation error, or host warning in order. The
  realtime warning may add detail and remedy below it, moving the footnote.
- **ULTRA first use.** The editor opens the note after the coil reaches its
  fully raised state. It selects the one-core or six-thread text from the
  computer's split-voice capability. The editor consumes the dismissal press,
  persists `NoteRead`, and suppresses repeat prompts after a saved read. The
  dialog box anchors 83 units left of the aperture and 52 above its centre.
  The release-notes and Audio & MIDI modals receive presses first. A typed
  knob entry owns its cancellation press before ULTRA dismissal. Replay that
  precedence with the native editor.
- **Dormant fixtures and conditional controls.** PHONES remains on the output
  plate. GLIDE and DECAY jacks remain in the left-hand controls with no hit or
  cable. The Worn jack art supplies their appearance. VELOCITY is live and may
  route. Oscillator MOD keys appear only in continuous mode. OSC 2/3 TIMED
  appears only when its RANGE is LO. A lit TIMED key changes the oscillator
  FREQUENCY dial to the DIVISION value. The conditional proof uses LO for both
  applicable ranges and the shipped FreeSerif note outline.
- **Visibility.** The compact grip occupies the bottom-right 44-unit square
  in the effective rounded-height view. Compact hides all lower pages.
  Standalone adds TEMPO/TYPE/MIDI/PANIC and exposes FX when its chain is
  available. MACRO replaces the wheels in the left column. ARP and FX
  overlay part of the lower page. An empty FX drawer has no knobs. An
  occupied slot has one knob per pin and a free field at the next position.
