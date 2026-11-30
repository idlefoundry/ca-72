# CA-72 surface inventory and drawing coverage

All surfaces are in scope for the preview. The 449 records in the synchronized snapshot are
represented in [placements.tsv](placements.tsv), including its per-control states and parameter
bindings. The four additional rows for three dial indicators and AUDIO & MIDI Refresh are
explicitly sourced or proposed. Alternate rail geometry is listed by variant. The same action ID
in both rail variants belongs to one control, with the variant selected by the host.

| Surface | Source authority and states to cover | Draft proof |
| --- | --- | --- |
| Upper controls | Official layout, arrangement, controls, art and interact. Continuous sweeps, discrete range/waveforms/poles/shape, oscillator timing and MOD keys, both rocker states, source detents and gate states. | [Default](drawings/default.svg), [minimum width](drawings/minimum-width.svg), [compact](drawings/compact.svg) |
| Fixtures | Art and ultra. POWER and OVERLOAD lens response and off states, QUALITY LO wheel, HI amber, ULTRA blue and coil, shutter motion and setting. PHONES is dormant in the source. | [Default](drawings/default.svg), [dormant PHONES study](drawings/parts-study.svg) |
| Dial | New route cue, dark/powered states and blue moving index. Left and right final-output channel peaks require telemetry. Show unpowered and unavailable distinctly from active metering during the next pass. | [Static dial](drawings/compact.svg), [example response](drawings/dial-study.svg) |
| Rail | Strip, strip/worn and presets supply name, previous/next, star, save and tab buttons. Draw off, pressed, glow and selected keys, with no FX key in the plug-in. | [Plug-in rail](drawings/compact.svg), [standalone rail](drawings/standalone-rail.svg) |
| Wheels | Shared left bay in art, strip, velocity and editor. Note priority, retrigger, glide, decay, pitch centre and sweep, mod wheel and velocity jack/light ladder. | [Default](drawings/default.svg) |
| GLOBAL | Strip and strip/worn. Voice mode, count, entropy, stereo mode and placement, drive, auto gain, level, voice field; typed readouts and driven markers. | [Default](drawings/default.svg) |
| KEYS | Keyboard rect, white_shape and hit. 44 initial keys including the accidental offsets, octave buttons, range display and transposed out-of-MIDI disabled keys. | [KEYS](drawings/keys.svg), [key travel study](drawings/parts-study.svg) |
| LFO | Strip/lfo, controls and editor/lfo_page. Four scopes, tempo and free modes, phase, fades, toggle/hold states, source menus and routing jacks. | [LFO](drawings/lfo.svg), LFO menus inventoried |
| MACRO | Strip/macros and editor/macros. Left bay swap, six knob/name/jack triples, name entry, color options and routing. Other right bays can coexist. | [MACRO + GLOBAL](drawings/macro.svg), [drag example](drawings/routing-overlay.svg) |
| EXP | Strip/mpe and editor/velocity. Input/response, pressure and timbre amounts, velocity curve/floor, active/idle readings and value entry. | [EXP](drawings/expression.svg) |
| ARP drawer | Strip/arp and editor Lower. Off/on, hold, five directions, rate divisions, gate, swing and octaves. Preserve the drawer’s TOP, left edge and depth over the active bay. | [ARP overlay](drawings/arp-overlay.svg), source segment sample |
| FX drawer | Strip/fx and editor/fx_pins. Four standalone slots, on/off, chain lock, empty/loading/ready/error, drag and reorder, effect window launch and pin bank. | [FX overlay](drawings/fx-browser-overlay.svg), pin states inventoried |
| FX browser | Strip/fx list layout and fx_view. Search/group/order; scroll rows; remove, replace and retry; parameters all/pinned, pin/repin/unpin, step and value entry, status/confirmation. | [Representative slot-1 browser](drawings/fx-browser-overlay.svg) |
| Preset browser | Presets and presets/drawer. Search/tags, list filters, row metadata and favourites, status text, update/init, scroll and drawer transition. | [Preset drawer](drawings/presets-overlay.svg) |
| Preset editing | Presets/drawer and editor entry and preset actions. Rename, tags, save as/update, delete, revert, restore and confirm/cancel/feedback. | Preset action keys drawn, modal and state inventory only |
| MIDI learn/map | Learn, presets/drawer and editor/mapping. Learn/remove/cancel; waiting, assigned/reserved controllers, source list, status and map mode. | Inventory, browser entry drawn |
| Parameter context | Learn and editor context_menu. Wave shape modes and modulation direction, glide range, standalone bend range, LFO waveform mode/reverse and color/edge choices. | Inventory |
| Value/route overlays | Value_entry, modulation and editor/entry. Typed and invalid fields, assignment/remove/depth, source ring and cord, tempo modulation rail, target highlight, hover tooltip, and MIDI map marks. | [Representative route overlay](drawings/routing-overlay.svg), other states inventoried |
| Settings and submenus | Settings and editor context menu. Look, lettering/print/dials, scale and size, wheel source, MPE and timbre rest, hover cables, Quality shutter, agents/setup, audio/MIDI and release notes. | Inventory |
| Notices | Whats_new, standalone_error, realtime and editor. Release notes, scroll/close, realtime/update/device/agent status. | Inventory |
| Standalone header | Art tempo_window and tempo_key_hit. TEMPO editable/readout, typing, MIDI map and momentary PANIC. | [Standalone upper](drawings/standalone-upper.svg) |
| AUDIO & MIDI | Standalone_settings Dialog. Backend and I/O, channels, sample/buffer, MIDI input/channel and tempo, refresh and apply/done/cancel, menu choice and error. | [Audio and MIDI modal](drawings/audio-midi-overlay.svg), additional states inventoried |
| Window and presentation | Editor height_in and fit, render compact grip, expanded grip, resizing, reopened windows and temporary expansion on opening the preset drawer. | [Compact grip](drawings/compact.svg), [expanded grip](drawings/default.svg) |

Drawing evidence records placement and neutral geometry. Every surface still has native scene,
dynamic states, interaction checks and critic review pending. Menu contents and repeated list items
must come from the live source rather than the template rows of the snapshot.
