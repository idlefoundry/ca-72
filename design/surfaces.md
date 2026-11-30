# Surface inventory

The full-preview source census has **455 placements** across 25 surfaces. It adds the
passive GLIDE and DECAY sockets drawn by `art::column` beside the active rockers. Both
are visible on the wheel bay and disappear when the MACRO shelf replaces it. They have
one inactive state, no host parameter, and no input target. The final concept census
recorded 453 placements.
The [round-two proof index](concept/changes-round-2.md) and
[replay guide](concept/replay.md) report the current concept. The table below
preserves the overnight snapshot counts and what that first drawing pass covered.


The checked-in base is `a561a27e135c699823a4360534b3fca5af26348a`. Counts come from the
synced Flight Director ’65 snapshot and represent its inventory rows. Repeated rows in
lists and menus are templates, with their runtime instances sized and hit-tested by the
source. The two columns on the lower panel can switch independently. Tabs, drawers,
modals, and conditional controls have different visibility and hit priority. The status
below refers to this drawing pass. All surfaces still need native proofs.

| Surface | Snapshot rows | Source owner and states to carry forward | Draft |
|---|---:|---|---|
| Upper shell and instrument | 53 | `arrangement.rs`, `interact.rs`, `render.rs`, official `layout.toml`. Selector legends and detents, wave shapes/continuous modes, timed frequency and keys, switches and POWER. LO hamster, HI shutter, ULTRA lamp, overload brightness, dormant PHONES. | New placement |
| Compact window and resize | 1 | `editor.rs::height_in/hit`, `art::GRIP`. Distinct compact and expanded grip, aspect/zoom/window presets. | Both drawn |
| Preset rail | 14 | `strip.rs::Rail`, `strip::worn`. Plug-in and standalone FX variants, panel and page keys, preset name, favourite, previous/next, save, settings, off/glow/lit caps. | Both drawn from rail arrays |
| Wheel bay | 17 | `art.rs`, `interact.rs`. Pitch return/live bend, mod wheel, glide/decay/retrigger, note-priority three throws, passive GLIDE and DECAY sockets, and the active Velocity jack and lamps. | Footprint |
| GLOBAL | 24 | `strip.rs::Bank/Readout`. Mono/poly/unison, stereo mode and placement, voice-field plot, auto gain, typed and live field states. | Footprint |
| KEYS | 47 | `keyboard.rs`. 44 keys, two octave keys and range glass, source key offsets, pressed, sounding, typing and MIDI states. | Full bed and travel study |
| LFO | 48 | `strip/lfo.rs`, `editor/lfo_page.rs`. Four scopes and modulation targets, jacks, phase/fade/level, sync/phase/polarity/mode, waveshape/orb, tempo divisions. | Footprint |
| LFO menus | 8 | `editor/lfo_page.rs`. Each LFO's waveform mode and reverse, dynamic rows and setting marks. | Mapped |
| MACRO | 18 | `editor/macros.rs`, `modulation.rs`. Six knobs with jacks and editable name glass, name editing and colouring. Replaces wheels. | Footprint |
| EXP | 16 | `strip/mpe.rs`, `editor/velocity.rs`. Pressure, timbre, velocity curve and floor, value entries, status/last note/response/assignment previews. | Footprint |
| ARP | 15 | `strip/arp.rs` and `Editing::lower_top`. ON/HOLD and five direction choices, timing and octave detents, gate and swing entry. Slides over the active right page. | Footprint |
| Preset drawer | 15 | `presets.rs`, `presets/drawer.rs`. Find/search, categories, actions, MIDI Learn, restore, update, close, reveal/scroll. | Source windows and action grid drawn |
| Preset list | 6 | `presets/drawer.rs::drawer_hit`. Repeated row, stars, names/tags, tag chips, current/hover/scroll and update status. | Representative grid and glyphs |
| Preset edit | 7 | `presets.rs::Edit`. Save As, rename, tags, delete/hide confirmation, factory/user states, validation and cancellation. | Mapped |
| MIDI list | 7 | `presets/drawer.rs`, `editor/mapping.rs`. Precise per-row hit, learn/removal/cancel, reserved CCs, values and status. | Mapped |
| Parameter context menus | 5 | `learning.rs`, `editor/entry.rs`, `editor.rs::off_panel`. Glide/bend ranges, three wave modes, timed divisions, typed values, reset/default/invalid entry. | Mapped |
| Modulation overlays | 16 | `modulation.rs`, `editor/lfo_page.rs`, `editor/macros.rs`. Assignment and depth rows, remove/all, cables, rings, colours, waveform edge/orb, MIDI marks, drag/hover tooltips and input. | Mapped |
| Settings | 19 | `learning.rs::open_settings_menu`, `learn.rs::Menu`. Realistic/classic/installed looks, lettering, ticks/titles, tuning dials, window, notes, cables, mod wheel, MPE, audio/MIDI and agent permission/setup/status. | Source-shaped menu study |
| Settings submenus | 10 | `learning.rs` and `editor.rs`. Size presets/Fit, wheel source/CC, MPE input/timbre rest, quality shutter and MIDI learn/remove/list/cancel. | Mapped |
| Notices | 8 | `whats_new.rs`, `standalone_error.rs`, `editor.rs`, preset update status. Scrollable release notes, normal/compact extents, busy/warn/error/dismiss and status. | Mapped |
| Standalone corner | 4 | `art.rs::tempo_window/tempo_key_at`. TEMPO readout/edit/source, typing/MIDI map toggle and momentary Panic. | Source positions drawn |
| Standalone Audio & MIDI | 15 | `standalone_settings.rs`. Device, sample rate, buffer, channels, MIDI and tempo choices, hotplug, chooser scroll, status, Apply/Done/Cancel. | Source modal footprint |
| Standalone FX | 9 | `strip/fx.rs`, `editor/fx_pins.rs`, `fx_view.rs`. Four ordered slots, name displays, bypass/on, lock and empty/missing/crashed states. | Footprint |
| FX pins | 48 | Same source. Four pins per slot, continuous/discrete/enum values, typed entry, menu, assignments and no-selection/locked states. | Footprint |
| FX browser and parameter picker | 19 | Same source. Query, order by name/maker/type/recent, effect list, selection, replace/remove/retry, pin/unpin/repin, all/pinned parameters, scroll and confirmation. | Mapped |
| **Total** | **449** | **155 unique parameter IDs on 139 rows, 310 rows with no parameter.** | **Source replay pending** |

The snapshot's three exclusions are host bypass, the legacy `filter_mode` override, and circuit
lock. Live source draws the filter selector under panel ID `filter_mode` and binds it to
`filter_shape`. Keep the legacy parameter and the panel ID distinct. The FX lock is a separate
button from the hidden circuit lock parameter.

The snapshot also leaves physical trim, screws, cabinet, hinge hardware and name plate
outside its control rows. Include them in the part proof. PHONES is a visible dim fixture
with no pointer action. Selector legends are secondary hit regions of their selector.
Expanded and compact grip are two placements of one action. Each variant records the
live source bounds. TIMED and MOD use conditional visibility. QUALITY's internals and
live display, MIDI and modulation states remain separate compositor layers.

## Source details beyond the snapshot rows

- Audio & MIDI has an explicit **REFRESH** button in `standalone_settings.rs::Dialog`.
  It needs a separate entry in the live manifest. Its stock box is
  `[405, 1510, 690, 1585]` in the expanded modal. The draft includes it.
- Agent setup can expose two copy actions plus their feedback. The snapshot has one
  template row. Derive the actual actions from the source state at replay time.
- Installed looks, preset rows and tag chips, MIDI controller rows, FX/FX parameter
  browser entries and device chooser rows are repeatable instances. Their logical IDs,
  visibility, state and hit precedence should come from the runtime owner. A single
  snapshot template box is insufficient to check any of those surfaces.
- Voice field dots, macro/LFO displays, modulation cables, controller marks, typing cursor,
  overload level, the QUALITY shutter/jewel/hamster, and held keys are runtime layers.
  Use the source states and draw boundaries when the preview manifests are implemented.


## Native first-use ULTRA notice

The editor's once-per-computer note appears after the ULTRA coil reaches its
open state. One modal pointer target, `notices.ultra_first_use_dismiss`, owns a
press over the active window, including over another control. Compact capture
stops at the rail. The click stores `NoteRead` and consumes the press. The
whole-core and split-voice copy come from the source note builder, with standalone
full and compact render proofs and a dismissed-state proof. The 18 standalone
Audio & MIDI actions, regions and read-only lines remain a separate census.
