# CA-72 editor surface census

Source authority is GitHub main at `bd7f5ad8082c73f67ca5702effa574dd42316102`. The [manifest](controls.toml) records source positions and hit bounds. The concept spec moves the upper placements and the rail into the Pneumatic Works case. The separate lower plates preserve keyboard shapes and the established page groupings. Menu views show contextual compositions on the common instrument rail. The preset browser shows eight records, and repeated affordances are bound once per source template. The object-index witness table identifies the controls visible in each final render.

| Surface | Source and coverage | Concept render |
| --- | --- | --- |
| Upper panel | `controls::CONTROLS`, `Arrangement`, `interact::hit`. All three oscillator rows, TIMED and MOD keys, mixer, both contours, filter shape and poles, feedback, output and fixed nameplate. | `hero.png`, `hero-angled.png` |
| POWER and OVERLOAD | `art::{power,lamp,overload}`. Instrument power lever, separate pilot jewel and manometer driven by input overload. | Heroes |
| QUALITY | `ultra::{Opening,ultra_worn}`. Three quality choices, original LO hamster, HI lamp and ULTRA coil in a brass aperture, in a matching walnut frame. | Heroes, `quality.png` |
| Rail and frame | `strip::Rail`, `presets::BarTarget`, `art::GRIP`. Preset name, navigation, favourite and save, page tabs, settings and resize. Standalone rail variant includes FX. Cast grip stays within the single iron face. | Heroes |
| GLOBAL | `strip::{Bank,Readout}`. Voice mode and count, stereo options and field, drive, level, auto gain, entropy, detune, width and inner. | `global.png` |
| Wheels | `art::jacks`, `strip::velocity`, `Place::Column`. Pitch and mod wheels, glide and decay, priority/retrigger, velocity jack and ten lamps. | `wheels.png` |
| KEYS | `keyboard::{rect,white_shape,hit,OCTAVE_BUTTONS}`. 44 keys, two hinged pressed examples, enlarged octave controls and range display. | `keys.png`, `keys-ortho.png`, `keys-travel.png` |
| LFO and lane options | `strip::lfo`, `editor/lfo_page.rs`. Four lanes, scopes, wave and sync controls, MODULATES, reverse and wave mode. | `lfo.png`, `lfo-menu.png` |
| MACRO | `strip::macros`, `editor/macros.rs`. Six named pots and source sockets. MACRO replaces the wheels independently of the active bay page. | `macro.png` |
| EXP | `strip::mpe`. Input, last value, response, modulation display, pressure and timbre assignments and velocity response. | `exp.png` |
| ARP | `strip::arp`. On, hold, five directions, rate, swing, gate and octave span with readouts. Opens in the lower drawer slot. | `arp.png` |
| Preset drawer | `presets::{PresetKey,Tab,drawer_hit}`. Search, filters, list and star/tag templates, metadata, save, rename, tags, delete, restore, revert, init and close. | `presets.png`, `preset-list.png`, `preset-edit.png` |
| Settings and MIDI Learn | `editor.rs::open_settings`, `learn`, `learning`. Looks, lettering, window, dials, wheel and MPE options, QUALITY shutter, MIDI Learn actions and list, What's New and standalone options. | `settings.png`, `settings-submenu.png`, `midi-list.png` |
| Context and value overlays | `editor.rs::context_menu`, `modulation`, `value_entry`. Parameter choices, route endpoints, depth and removal, edit states and weathered ivory tooltip. | `parameter-menu.png`, `modulation-overlay.png` |
| Standalone corner and device settings | `art::TempoKey`, `standalone_settings.rs`. Tempo, typing, panic and MIDI activity. Audio and MIDI device fields, menus, refresh, cancel, apply and status. | Heroes, `standalone-settings.png`, `standalone-menu.png`, `standalone-status.png` |
| Standalone FX | `strip::fx`, `fx_view`, `editor/fx_pins.rs`. Four slots, bypass and lock, chooser and sort, pin controls and their editor templates. The post-synth effects are a separate drawer. | `fx.png`, `fx-pins.png`, `fx-browser.png` |
| Notices | `whats_new`, `standalone_error`, `Editing::ultra_note`. Release notes, update, realtime, error and status templates, and ULTRA first-use dismiss. | `notices.png` |

The three host exclusions are `bypass` (host facility), `filter_mode` (legacy compatibility parameter behind the visible `filter_shape` selector) and `lock` (circuit lock for presets or automation). The instrument's POWER parameter and standalone FX lock have their own mapped targets.
