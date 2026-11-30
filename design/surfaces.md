# CA-72 De Stijl Grid surface inventory

Scope is the full preview. The synchronized Flight Director inventory provides 449 planning IDs across 25 surfaces. Its positions belong to that design. The count below records the snapshot, including contextual and repeated-surface controls. A live source derivation in this worktree is pending. Named source paths are relative to the repository root.

| Snapshot surface | IDs | Source and required states | Status |
|---|---:|---|---|
| Upper | 53 | `crates/ca72-panel/packs/official/layout.toml`, `src/art.rs` and `src/interact.rs` in the panel crate. Pots, selector caps and clickable legends, horizontal and vertical rockers, buttons, three-position QUALITY, POWER, overload, QUALITY shutter and dim PHONES. TIMED appears only in LO range, and shape MOD only in continuous mode. | 2D placement and source comparison. Physical parts and states pending. |
| Rail | 14 | `strip.rs`, `presets.rs`. Preset name, star, previous and next, save, panel, GLOBAL, KEYS, LFO, MACRO, ARP, EXP and settings. FX variant uses the alternate rail. Include off, glow, selected, pressed, hover and disabled as applicable. | 2D sample of both rails. |
| Window | 1 | `editor.rs` and `interact.rs`. Full and compact grip positions, collapse and reopen, temporary preset expansion, min/max and host resize acceptance or refusal. | 2D grip sample at both stock sizes. |
| Wheels | 17 | `controls.rs`, `strip/velocity.rs`. Pitch and modulation travel, note priority, glide, decay, retrigger, velocity meter segments and its routing jack. Stays at left unless MACRO covers it. | 2D sample. |
| Global | 24 | `strip.rs` and `strip/worn.rs`. Voice modes/count, entropy, width, inner, detune, stereo modes and placement, auto gain, drive, level, voice field and switchable or editable readouts. | 2D sample. |
| Keys | 47 | `keyboard.rs`. 44 keys, octave ± and range, released, depressed, hover, disabled range limit and standalone typing ownership. The source's black-key offsets and hit priority apply. | 2D 44-key placement sample. Travel and range values pending. |
| LFO | 48 | `strip/lfo.rs`, `editor/lfo_page.rs`. Four LFOs, sync/divisions, waveform and mode, phase, fade, mono, polarity, rate, level, ON, scopes and assignment jacks. | Source and snapshot only. |
| LFO menu | 8 | `editor/lfo_page.rs`, `editor.rs`. Per-LFO wave mode and reverse, colour, hard/soft edges, and source routing controls. | Source and snapshot only. |
| Macro | 18 | `strip/macros.rs`, `editor/macros.rs`. Six knobs, name displays, renaming, assignment jacks, colours and mapped states. Coexists with right-bay pages. | Source and snapshot only. |
| EXP | 16 | `strip/mpe.rs`, `editor/velocity.rs`. Expression input/current reading, response, velocity curve/floor, pressure and timbre filter and modulation amounts, destination text. | Source and snapshot only. |
| ARP | 15 | `strip/arp.rs`, `editor.rs`. ON, HOLD, five directions, rate, octave count, gate, swing and readouts. A rail drawer layered over the lower page. | Source and snapshot only. |
| FX | 9 | `strip/fx.rs`, `editor.rs`. Standalone-only supported rail. Four slots with name/enable, lock, empty/populated/bypassed, and drawer state. | Rail position sampled in 2D. Drawer pending. |
| FX pins | 48 | `strip/fx.rs`, `editor/fx_pins.rs`. Four assignable pins per slot, parameter labels/values, menus, value entry, drag/reorder and routing states. | Source and snapshot only. |
| FX browser | 19 | `strip/fx.rs`, `editor.rs`. Effect list/search, sorts, selection, confirmation, parameter lists and pin/repin/unpin, replace/remove, retry, busy/error/empty and value gestures. | Source and snapshot only. |
| Presets | 15 | `presets/drawer.rs`, `editor.rs`. FIND/tags, filters, save/restore/rename/tag/delete/revert/init/MIDI learn/close and update. Drawer occludes lower controls. | 2D open drawer sample. Behavior pending. |
| Preset list | 6 | `presets/drawer.rs`. Search results, visible rows, tags, per-row stars and status. Include empty and scrolling states. | 2D glass and glyph sample. |
| Preset edit | 7 | `presets/drawer.rs`, `editor.rs`. Save/name/tags and confirmation, delete/edit/status, caret, cancel, accept and errors. | Source and snapshot only. |
| MIDI list | 7 | `presets/drawer.rs`, `editor/mapping.rs`. MIDI rows, reserved controllers, learn/cancel/remove, controller values and status. | Source and snapshot only. |
| Settings | 19 | `editor.rs`, `learn.rs`. Look/packs, lettering, ticks and titles, frequency dials, window/size, mod-wheel source, MPE, notices and standalone/agent rows where available. | Source and snapshot only. |
| Settings submenu | 10 | `editor.rs`, `learn.rs`. Size choices, MIDI learning, wheel CC/source, MPE input, timbre rest and QUALITY shutter. Verify anchoring in both heights. | Source and snapshot only. |
| Parameter menu | 5 | `editor.rs`, `editor/entry.rs`, `learn.rs`. Glide range, bend range, oscillator stepped/continuous mode, learn/remove and contextual value entry. | Source and snapshot only. |
| Modulation overlay | 16 | `modulation.rs`, `value_entry.rs`, `editor.rs`, `editor/fx_pins.rs`. Rings, depth, sources, targets, drag cable, assignment, colours, edges, popups, value entry, MIDI marks, and removal. Runtime layer. | Source and snapshot only. |
| Standalone | 4 | `art.rs`, `editor.rs`. TEMPO glass and type/MIDI/panic keys including MIDI mode and keyboard focus states. | 2D positions in lower-rail study header. |
| Standalone settings | 15 | `crates/ca72-plugin/src/standalone_settings.rs`. AUDIO & MIDI devices and channels, buffers/rate, MIDI, external input, tempo/source, menu scrolling, apply/cancel/error. | Source and snapshot only. |
| Notices | 8 | `editor.rs`, `whats_new.rs`, `crates/ca72-plugin/src/standalone_error.rs`. Tooltips, release notes and scrolling/close, realtime/setup/error and update status. | Source and snapshot only. |

Panel source filenames above are under `crates/ca72-panel/src/`. Editor filenames are under `crates/ca72-plugin/src/`. Source determines which controls coexist. For example, the preset drawer is in front of ARP and FX, and MACRO replaces wheels while KEYS, LFO or EXP can occupy the right bay. Optional standalone features keep their platform and feature gates.

The final evidence must include native 4K and default-size captures, state and hit proofs for every applicable surface, source-replay logs, and checksums tying those files to the exact review commit.
