# Ulm Bench surface inventory

Source base `a561a27e135c699823a4360534b3fca5af26348a`. The inventory covers the preview of
the plugin and standalone editor, including feature-gated surfaces. Counts below describe the
[planning manifest](controls.toml), which uses the CA-72 snapshot in the overnight inputs.
Shared controls keep one ID across visual states and window variants. For example, the plugin
and standalone rails share the preset-name ID and have separate bounds.

| Surface | Draft entries | Source of geometry and behavior | Drawing and states to carry forward |
| --- | ---: | --- | --- |
| Upper instrument | 53 | `ca72-panel/src/{controls,art,interact,arrangement}.rs`, `packs/official/layout.toml` | Relocated in the face proof. Include knob sweeps, individual detents and their clickable legends, rockers, hidden and timed controls, power and overload, passive PHONES, and QUALITY shutter/LO hamster/HI lamp/ULTRA coil. |
| Plugin and standalone rails | 14 | `ca72-panel/src/strip.rs` (`Rail::Plugin`, `Rail::Effects`) and `strip/worn.rs` | Both variants drawn. Preset window, star, previous, next, save, panel, pages, settings. FX appears in standalone. Show pressed and selected states, as well as the dim activity indication for closed pages. |
| Wheels and left hand | 17 | `ca72-panel/src/{art,controls,interact,strip/velocity}.rs`, `ca72-plugin/src/editor/velocity.rs` | In the face and page proofs. Include pitch and mod wheel sweeps, priority, retrigger, glide, decay, velocity source and meter. Macro replaces this column. |
| Global | 24 | `ca72-panel/src/strip.rs` (`Bank`, `Readout`, `KNOBS`) | Expanded face proof. Voice mode, voice count, entropy, stereo and placement, voice field, width, inner, detune, drive, level, and Auto Gain. Test typed values and readouts that switch. |
| Keys | 47 | `ca72-panel/src/keyboard.rs` (`KEYS`, `rect`, `white_shape`, `hit`) | Page proof. 44 hinged keys, two octave keys, range readout. Keyboard geometry follows the displayed root, with black-key hit priority and notched white backs. Test typing and MIDI as well as mouse. |
| LFO and local menus | 48 + 8 | `ca72-panel/src/strip/lfo.rs`, `ca72-plugin/src/editor/lfo_page.rs` | Four columns drawn with scope, on/title, mode, mono, wave, rate/time, phase, fade, polarity, output jack and Modulates. Keep reversal/wave mode and scope colour/edges via their existing menus. |
| Macro | 18 | `ca72-panel/src/strip/macros.rs`, `ca72-plugin/src/editor/macros.rs` | Six knobs, six named cells, six jacks. Draw the replacement left column and preserve editable names, colours and cable gestures. |
| Expression | 16 | `ca72-panel/src/strip/mpe.rs`, `ca72-plugin/src/expression.rs` | Page proof. MPE input, last event, response graph, modulation target display, pressure and timbre depth, velocity curve and floor, and typed readouts. |
| Arp | 15 | `ca72-panel/src/strip/{arp,lower}.rs`, `ca72-plugin/src/arp.rs` | Drawer over the active lower page. On, Hold, five patterns, Rate, Octaves, Gate and Swing with live readouts. Exercise open/settled/closing stages. |
| Standalone FX, pins and browser | 9 + 48 + 19 | `ca72-panel/src/strip/fx.rs` (`FxTarget`, `list_hit`), `ca72-plugin/src/{fx_view,editor/fx_pins}.rs` | Four slots with enable, lock, and four knob/value/menu pin triads each. Draw collapsed and expanded pin layouts. Browser sample shows search and ordering. Exercise catalogue and parameter rows, pin/repin/unpin, typed and detented values, confirmations and faults/retry. |
| Presets, preset rows and editing | 15 + 6 + 7 | `ca72-panel/src/presets{,/drawer}.rs` (`DrawerTarget`, `PresetKey`) | Expanded drawer sample includes filters, preset rows and rename. Preserve tag chips, list scrolling, favorites, rename/tags/save, init/revert/delete/restore confirmation, MIDI Learn, close and update/status. |
| Routing, MIDI and value overlays | 16 + 7 + 5 | `ca72-panel/src/{modulation,learn,value_entry}.rs`, `ca72-plugin/src/editor/{entry,mapping}.rs`, `ca72-plugin/src/learning.rs` | Routing cable, source, target, assignment ring, depth and entry overlays sampled. Include assign/remove/remove all, MIDI marks and MIDI list, tooltip, valid/invalid entry, stepped/continuous waveform mode, glide range and bend range. |
| Settings and submenus | 19 + 10 | `ca72-plugin/src/editor.rs` (settings menu, sizing and input), `settings.rs`, `editor/agent.rs` | Settings and size overlay sampled. Include installed looks, lettering, print, dials, wheel assignment, hover cables, MPE, quality shutter, What's New, controller mappings and agent setup/status. |
| Notices | 8 | `ca72-plugin/src/{editor,whats_new,standalone_error,update}.rs` | Planned overlay treatment. Verify first-use ULTRA/realtime, What's New, configuration and startup error, and update states with their active dismiss/scroll behavior. |
| Standalone transport | 4 | `ca72-panel/src/art.rs` (`tempo_window`, `tempo_key_at`), `ca72-plugin/src/editor.rs` | Compact proof includes Tempo, Typing, MIDI and Panic with lifted hit bounds based on live rail and display surrounds. Exercise editing, input/mapping state, and momentary panic. |
| Standalone Audio/MIDI settings | 15 | `ca72-plugin/src/standalone_settings.rs` (`Dialog`) | Overlay sample. Device, backend, rate, buffering, external input and channels, MIDI input/channel, tempo, nested choices and cancel/apply/error. |
| Resize grip and window variants | 1 | `ca72-panel/src/art.rs` (`GRIP`, `Panel`), `ca72-plugin/src/editor.rs` (`height_in`, compact `hit`) | Expanded and compact bounds share one ID. At 1380 px fallback width, official proportions give 788 px expanded and 462 px compact. Test page activation and temporary expansion for modal drawers. |

## Geometry handoff

- `pos` is a centre in full editor drawing units. `hit` stores rectangular extents
  `[left, top, right, bottom]`. Knobs and circular jacks use a circular action region
  within those extents. Use the key shape and priority from `keyboard.rs`.
- For an upper `layout.toml` adapter at the official size, keep x and subtract
  `art::TOP` (130 units) from y. Convert from full-editor units once at the preview
  boundary and use the same mapping for sprites, hit testing and text.
- Rail bounds include the live padding in `strip::hit_with_key_height`. Use
  `plugin_pos` and `plugin_hit` when there is no standalone FX. Preserve focused page
  states and dim activity states independently of the underlying DSP. `compact_*`
  bounds apply to the grip only.
- The draft keeps selector cap centres and ordered states. Populate the separate detent
  legend hits from each selector's `Legends` and the themed adapter's
  `Layout::legend_at`. Each legend click must resolve to its selector and detent;
  include conditional shape and timed variants in the test.
- For open drawers, coordinates describe their settled placement. Reveal animation,
  focus, hit priority and browser clipping come from the editor. Repeated lists,
  nested menus, routing marks and screens carry sample rectangles in the snapshot.
  Resolve those templates against live row, source, target or modal geometry. The
  overlay sheet illustrates sample compositions of those elements.
- Values and labels in glass wells are sample strings. Use the existing seven-segment
  and amber dot-matrix renderers in production. Routes and lamps sit on separate dynamic
  layers.
