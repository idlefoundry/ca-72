# Atomic Utility ’58 surface ledger

All 25 manifest surfaces are in scope. The seven theme fixtures sit in a separate manifest and share the upper surface with the 53 canonical upper rows. “Placement” means the Windows package locates the inventory's targets and draws their 2D placeholders. Every surface still needs its production materials, state artwork and preview interaction checks. Menu rows, list rows, dynamic values and floating affordances are reusable templates. Their draft coordinates illustrate one placement. The preview must resolve their final positions on open, scroll and resize.

| Surface | Rows | Placement and source anchor | Evidence still needed |
| --- | ---: | --- | --- |
| Upper | 60 | Redrawn from the 48 `Place::Panel` layout entries and five stock fixtures. Added five pilots and two meters. `arrangement.rs`, `art.rs`, `editor.rs`. | Actual metering taps, lamp sequence and dynamic state renders. Verify selectors in both stepped and continuous modes and the TIMED button states. |
| Preset rail | 14 | Stock ordering, translated below the taller upper face. `presets.rs::bar_hit`. | Active, hover, held, disabled and standalone-only FX composition. |
| Global | 24 | Stock-size dial, readout and mode placements. `strip.rs`, `strip/worn.rs`. | Conditional mono/poly/unison, spread, detune and auto-gain states, voice field and editable readouts. |
| Wheels | 17 | Stock left-hand placements. `strip.rs`, `strip/velocity.rs`. | Pitch, modulation and velocity behavior, assignment cable and preset-driven changes. |
| Keys | 47 | 44 keys plus octave down, octave up and range display. `keyboard.rs`. | White-key shoulder polygons, sharp precedence, every pressed key, octave changes and range text. |
| LFO | 48 | Four banks, each with scope and modulation output. `strip/lfo.rs`, `editor/lfo_page.rs`. | All waveforms and conditional rate/division, scopes, mode, assignment and linked states. |
| LFO menus | 8 | Wave mode and reverse for four banks. `editor/lfo_page.rs`. | Parent-relative placement, stack order and hover/selection. |
| Macro | 18 | Six knobs, nameplates and output jacks. Jack positions move 11 units down in the draft for separate bounds. `strip/macros.rs`, `editor/macros.rs`. | Inline rename, routing and co-visible Macro/Keys, Macro/Global and other permitted combinations. |
| Expression | 16 | Curve, pressure, timbre, velocity and live/typed readouts. `strip/mpe.rs`. | Input/response/modulation displays, every entry state and populated MPE input. |
| ARP | 15 | Seven buttons and four knob/readout pairs. `strip/arp.rs`. | All directions, discrete rates and octaves, hold, sync and running indication. |
| Preset browser | 15 | Drawer-local control band in the manifest, translated in the draft view. `presets/drawer.rs`. | Open/close, temporary expansion from compact, filters and selection. |
| Preset list | 6 | Repeatable rows, stars, tags and status. `presets/drawer.rs`. | Empty, selection, hover, scroll and viewport clipping. |
| Preset edit | 7 | Save, rename, tags and delete templates. `presets/drawer.rs`, `editor.rs`. | Entry, validation and confirmation with focus and cancel paths. |
| Settings | 19 | Stock menu actions as row templates. `settings.rs`, `editor.rs`. | Installed looks, audio/MIDI, agent access, sizing, print and lettering states. |
| Settings submenus | 10 | Stock submenu templates. `learn.rs`, `editor.rs`. | MIDI, MPE, wheel, size and QUALITY shutter choices and conditional rows. |
| Parameter menus | 5 | Oscillator shape mode, glide range and pitch bend range. `editor.rs`. | Parent and edge placement, disabled entries, focus and value feedback. |
| MIDI list | 7 | Repeatable mapping rows, controller value and status. `learn.rs`, `editor/mapping.rs`. | Learn/remove/cancel, reserved mappings and empty and populated lists. |
| Modulation overlay | 16 | Cables, target rings, source, depth, values and tooltips. `modulation.rs`, `editor/entry.rs`. | Cable geometry, z-order, drag and click assignment, removal and error/entry states. |
| Notices | 8 | Settings status, real-time status, update, release notes and standalone error templates. `editor.rs`. | Modal layering, scroll, dismiss and focus. |
| Window | 1 | Expanded resize grip and compact grip placeholder. `editor.rs`, `render.rs`. | Aspect lock and grip precedence including lower-page overlap, compact state and resize drag. |
| Standalone transport | 4 | Tempo, typing, MIDI and panic in the cabinet strip. `art.rs::tempo_hit`, `editor.rs`. | Host/standalone variants, external clock and tempo entry. |
| Standalone settings | 15 | Device and MIDI configuration templates. `standalone_settings.rs`. | Device lists, channels, apply/cancel and transient error. |
| Standalone FX | 9 | Four slot names and power buttons plus lock. `strip/fx.rs`. | Loading, bypass, unavailable/failed plug-in, lock and helper status. |
| Standalone FX pins | 48 | Four pins per slot with a value field and menu each. `editor/fx_pins.rs`, `strip/fx.rs`. | Sparse pins, readback, value entry, menus, detents and MIDI mapping. |
| Standalone FX browser | 19 | Inventory's search, sort, status, effects and parameters. `strip/fx.rs`, `editor.rs`. | Scrolling results, selection, replace/remove confirmation, failed plug-in recovery and pin/re-pin/unpin. |

The 449 stock rows come from the refreshed `inputs/inventories/ca-72.toml` with SHA-256 `939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f`. Its 32 FX menu and value rows were added by the inventory owner during this pass and are included. The seven theme-only rows describe passive fixtures. The live checker verifies 449 canonical controls. The seven passive fixtures bring the combined placement total to 456.
