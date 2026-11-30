# CA-72 surfaces

This inventory covers the themed preview, including standalone surfaces. The source is
`origin/main` at `a561a27e`. The 449-entry shared Flight Director inventory is planning data.
The [placement map](placement.json) records each entry's part type, binding, states, source
anchor and proposed geometry. Menu and modal entries describe state examples. Their actual
bounds come from the source layout and focus rules at runtime.

| Surface | Stock owner and behavior to carry through | Vector proof |
| --- | --- | --- |
| Upper and 53 placements | `Arrangement::read`, `interact::hit`, and `editor.rs` own rotary, stepped and continuous waveform controls, small drag, mouse wheel, modifier, and double-click semantics. Retain the wider timed/MOD hits, separate legend targets, power and overload. | [Default](proofs/default.svg), [compact](proofs/compact.svg), [face only](proofs/upper-plate.svg), [source placement](proofs/source-placement.svg) |
| Quality and power | `ultra.rs` and `render.rs` own shutter and off/LO/HI/ULTRA, animated wheel, amber and Tesla states, and the live power jewel. The small dormant circuits share the material study. | [Parts](proofs/parts.svg), [dormant and quality](proofs/dormant.svg) |
| Plug-in and standalone rails | `strip::Rail::keys`, `Rail::name`, `strip::hit`. MACRO, favourite, preset name/drawer, previous, next, SAVE, PANEL, GLOBAL, KEYS, LFO, ARP, EXP, settings. Standalone adds FX and has a shorter name aperture. Layers cover off, hover, pressed, background-active and shown states. | [Rails](proofs/rails.svg), [preset display sample](proofs/preset-display-state.svg) |
| Compact and expanded resize | `editor.rs` keeps separate compact grip and expanded `art::GRIP`. Preset open can force an expanded window. Keep host resize and window fit behavior. | [Compact](proofs/compact.svg), [expanded](proofs/default.svg) |
| Standalone corner | `art::tempo_window`, `tempo_key_hit`, and editor backend. TEMPO, typing, panic and MIDI. Tempo follows the source's host/standalone choice. MIDI map and warning paths use overlays. | [Standalone corner](proofs/standalone-corner.svg) |
| Left-hand controllers | `art.rs`, `strip/velocity.rs` and `controls.rs`. Both wheels, note priority, retrigger, glide, decay, velocity jack and ten meter lamps. GLIDE/DECAY jacks are stock dormant fixtures. | [Default](proofs/default.svg), [parts](proofs/parts.svg), [dormant](proofs/dormant.svg) |
| GLOBAL | `strip.rs` banks, knobs, typed/read-only segment readouts and voice field. Preserve the three voice modes, stereo selection, placement, AUTO GAIN and readout interactions. | [Default](proofs/default.svg) |
| KEYS | `keyboard.rs` octave controls, range glass, and the 44-key F2–C6 layout. Preserve notched natural-key bodies, accidental precedence, octave limits and typing status. | [Keys](proofs/keys.svg), [key travel](proofs/parts.svg) |
| LFO | `strip/lfo.rs`, `interact::hit_lfo` and editor. Four separate scopes, toggles, selectors, output/level jacks, controls and MODULATES displays. Scope and assignment context actions have separate hit ownership. | [LFO](proofs/lfo.svg), [parameter overlays](proofs/overlay-parameter.svg) |
| MACRO | `strip/macros.rs` overlays the wheels while the right-hand page persists. Six names, jacks and knobs. Preserve rename/numeric entry, route creation and removal. | [MACRO with GLOBAL](proofs/macro.svg), [parameter overlays](proofs/overlay-parameter.svg) |
| EXP | `strip/mpe.rs` owns pressure, timbre, velocity and the signed depths, response trace, last value and destinations. Preserve dark, lit and editable readout states. | [Expression](proofs/exp.svg) |
| ARP | `strip/arp.rs` opens a drawer over the underlying right page. Retain hold, direction, rate, octaves, gate and swing with timed glyphs, editable values and preset behavior. | [Arpeggiator](proofs/arp.svg) |
| Standalone effects | `strip/fx.rs` and plugin FX view own four slots, lock/on, effect identity, pin knobs/fields and row menus. Preserve late/busy, browse/replace/remove, sorting, app-only availability and pin occupancy. | [FX](proofs/fx.svg), [pins](proofs/fx-pins.svg), [effect browser states](proofs/overlay-effects.svg) |
| Presets and MIDI list | `presets/drawer.rs` has search, tags/favourites, list, status, edits/save/rename/tag/delete/restore/revert/init and update. MIDI rows use separate list state. The drawer owns pointer focus until closed and can expand compact view. | [Preset browser](proofs/presets.svg), [display sample](proofs/preset-display-state.svg), [library overlays](proofs/overlay-library.svg) |
| Settings and menus | `learn.rs`, `editor.rs`, `standalone_settings.rs`. Rail settings plus size, font, print, skin, MIDI/wheel/MPE, agent settings, release notes, and standalone audio, MIDI and tempo configuration. Dynamic device, skin and CC lists come from source. | [Settings open](proofs/overlay-settings-open.svg), [settings states](proofs/overlay-settings.svg) |
| Modulation, mapping and value entry | `modulation.rs`, `learn.rs`, `value_entry.rs` and editor mapping. Preserve transient source/target cables, hang/hover, assignment rings, colours, depth, tooltip, learn/remove and typed validation. | [Parameter overlays](proofs/overlay-parameter.svg) |
| Notices | `whats_new.rs`, editor and standalone status/error logic. Release notes scroll/close, update, real-time hint, settings status and error dismiss. | [Library overlays](proofs/overlay-library.svg) |

The artwork shows neutral hardware, with representative live display and overlay states on
separate sheets. The 449 records include 310 with no primary parameter binding. A displayed
button can share a parameter through a bank or act on a selected row. The live source gate
must validate that relationship and dynamic field ownership. The plans for host bypass,
legacy filter mode and circuit lock retain the snapshot's reasoned exclusions.

## Source geometry comparison

Stock upper centres come from the official TOML, translated by the 130-unit header. The
proposed centres are explicit in [upper-layout.json](upper-layout.json). For example, CUTOFF
moves from `[2081, 300]` to `[1489, 335]`; its radius remains 62. Exact values for every part
are in the placement map. Rockers use the official body size plus the hit margin, momentary
keys retain the asymmetric sign allowance, and selectors use the 60-unit body radius plus
separate 36×28 legend rectangles. The vector plan chooses a 93-unit legend radius. Stock
legend radii depend on the source's lettering and live layout.

The lower proof keeps the snapshot's positions, reconstructing the stock rail variants, default
keyboard outlines, and the standalone TEMPO assembly. It also carries through the source
padding for button banks, wheels, macro names and the LFO output jacks. Rail proof caps can be
smaller than their click bounds, and the compact grip is clipped to the compact window.
Notched key polygons, LFO/MACRO pointer priority and overlay occlusion determine real hit
ownership. The snapshot's newer-context menu rows get examples on overlay sheets, with actual
anchor/packing subject to live `learn.rs` and editor verification.

The default proof and 3,840-wide vector proof use the same 3,108×1,775 coordinates. At 1,380
logical pixels the expanded view is 788 pixels tall and the compact view is 462 pixels tall.
The 3,840-wide expanded vector raster is 2,193 pixels high. The native exporter and runtime
pixel-centre check are pending.
