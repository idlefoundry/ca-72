# Surface inventory

Every listed surface has an SVG source elevation. Dynamic rows and popup cells represent repeatable source roles. Native preview composition and interaction remain pending. The canonical identities and state lists live in [controls.toml](controls.toml).

| Surface | IDs | Source owner | Elevation |
|---|---:|---|---|
| Upper | 53 | `Arrangement`, `controls.rs`, `interact.rs`, `art.rs`, `ultra.rs`, `editor.rs::off_panel` | [Upper](proofs/upper.svg), [conditional controls](proofs/conditional-oscillator-controls.svg), [dormant PHONES](proofs/dormant-phones.svg) |
| Rail | 14 | `strip::Rail`, `presets.rs`, editor page selection | [Standalone FX rail](proofs/rail.svg), [host rail](proofs/default-host.svg) |
| Wheels and velocity | 17 | `Place::Column`, `strip/velocity.rs`, editor wheel and routing handlers | [Wheels](proofs/wheels.svg) |
| Global | 24 | `Place::Strip`, `strip::Bank`, `strip::VoiceField` | [Global](proofs/global.svg) |
| Keyboard and octave | 47 | `keyboard::{rect, white_shape, hit, OCTAVE_BUTTONS}` | [Keys](proofs/keys.svg), [travel](proofs/key-travel.svg) |
| LFO | 48 | `strip::lfo`, `editor/lfo_page.rs` | [LFO](proofs/lfo.svg) |
| LFO menus | 8 | `editor/lfo_page.rs`, `learning.rs` | [Wave mode and reverse](proofs/lfo_menu.svg) |
| Macro | 18 | `strip::macros`, `editor/macros.rs` | [Macro](proofs/macro.svg) |
| EXP | 16 | `strip::mpe`, `expression.rs`, `editor.rs` | [Expression](proofs/exp.svg) |
| ARP | 15 | `strip::arp`, `arp.rs`, `editor.rs` | [ARP](proofs/arp.svg) |
| Standalone FX chain | 9 | `strip::fx`, `fx_view.rs`, `editor.rs` | [FX](proofs/fx.svg) |
| FX pins | 48 | `strip::fx`, `editor/fx_pins.rs` | [Controls, values and menus](proofs/fx_pins.svg) |
| FX browser | 19 | `fx_view.rs`, `fx_view/{parameters,search}.rs` | [Browser and parameter templates](proofs/fx_browser.svg) |
| Preset browser | 15 | `presets::{PresetKey, Tab}`, `presets/drawer.rs`, `preset_actions.rs` | [Presets](proofs/presets.svg) |
| Preset results | 6 | `presets/drawer.rs`, `library.rs` | [Rows and tags](proofs/preset_list.svg) |
| Preset edits | 7 | `preset_actions.rs`, `editor/entry.rs` | [Preset edits](proofs/preset_edit.svg) |
| MIDI assignments | 7 | `learning.rs`, `learn.rs`, `presets/drawer.rs` | [MIDI Learn and mapped rows](proofs/midi_list.svg) |
| Modulation overlays | 16 | `modulation.rs`, `value_entry.rs`, `learning.rs` | [Overlay roles](proofs/modulation_overlay.svg), [LFO to cutoff](proofs/routing-active.svg) |
| Parameter menus | 5 | `editor.rs::context_menu`, `learning.rs` | [Parameter menus](proofs/parameter_menu.svg) |
| Settings | 19 | `settings.rs`, `learning.rs`, agent setup | [Settings](proofs/settings.svg) |
| Settings submenus | 10 | `learning.rs`, `editor.rs` | [Size, wheel, expression and MIDI Learn choices](proofs/settings_submenu.svg) |
| Notices | 8 | `editor.rs`, `whats_new.rs`, `standalone_error.rs`, `update.rs` | [Notices](proofs/notices.svg) |
| Standalone controls | 4 | `art::{TempoKey, tempo_key_hit, tempo_hit}`, `playing.rs`, `editor.rs` | [Standalone](proofs/standalone.svg) |
| Standalone Audio & MIDI | 16 | `standalone_settings.rs::{press, key, svg}`, plugin-kit device poll | [Dialog](proofs/standalone_settings.svg), [picker](proofs/audio-and-midi-picker.svg) |
| Resize grip | 1 | `art::GRIP`, `editor.rs::hit`, `resizing.rs` | [Expanded](proofs/window.svg), [compact](proofs/compact-host.svg) |

## Standalone Audio & MIDI Refresh

The 449-row planning snapshot omitted Refresh. The source draws it first on the footer at `X + 45`, `BUTTON_Y`, at 285 × 75. Its exact half-open pointer rectangle is `[405, 1510, 690, 1585)`. Keyboard focus index `ROWS = 9` dispatches Enter to the same `self.app.refresh().err()`. Tab and Shift+Tab cycle between nine rows and three footer actions. The open picker consumes Enter and pointer clicks first. Space in the modal opens the focused row's picker. The backend error stays local to the modal. Plugin-kit's `Command::Refresh` advances the device inventory poll.

The drawing carries the source modal box, nine pointer-row lanes and three footer bounds. Its picker depicts one output-device list. The native picker will use its source position, visible options and paging buttons. The label region focuses the row, with value clicks at x ≥ 890 opening the picker.

## Visible variants

The FX rail and TEMPO, TYPE, MIDI and PANIC are standalone only. The FX button also requires the chain capability. Host mode keeps its own 13-target rail. Oscillator MOD keys appear in continuous waveform mode. OSC 2/3 TIMED appears at LO range. The conditional study covers both families. PHONES belongs to the official fallback art as an inactive fixture.

Expanded pages keep the wheels unless the macro page takes their place. The KEYS draft raises the bed 18 units to clear the full-size grip while keeping each key's length, notches and offsets. The keyboard range and octave buttons stay in their source row. The grip moves to the rail in compact mode. The browser, menu and notice plates represent placement of source roles. Repeated data and interaction precedence will use the real source behavior.
