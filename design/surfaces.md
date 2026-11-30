# CA-72 surface map

CA-72 uses a 3108-unit drawing width. The official face starts at y 130 and the
preset rail at y 925. Compact stops at y 1041. Expanded stops at y 1775. The
source editor's 1380-wide default gives 1380×462 or 1380×788. Rasterizing these
same extents at width 3840 gives 3840×1286 or 3840×2193. The faithful 3D
preview's crop is a different aspect ratio.

The preview target includes every row below. The filenames are SVG and paired
PNGs in the frozen review folder. The inventory distinguishes fixed source
geometry from position-dependent menu and overlay planning entries.
For noninteractive objects, the manifest rectangle is the draw extent. For
consumable overlays it describes the active region, with nested targets owned by
the view on top. Keyboard rectangles have explicit white-key hit polygons.

| Surface | Source and geometry | Vector evidence and pending native work |
| --- | --- | --- |
| Upper | [Official layout](../crates/ca72-panel/packs/official/layout.toml), [hit testing](../crates/ca72-panel/src/interact.rs). Official control centres plus y 130. Standard pot radius 62, big pot 73, selector 60, switches use their cap plus 4 on every edge. Selector legends get their own source hit regions around the appropriate detent. | `global`, `compact`, `conditional-upper`. Replay compared all 48 listed upper placements. Native selector legend hits and all detents are pending. |
| Power and quality | [Art](../crates/ca72-panel/src/art.rs), [opening](../crates/ca72-panel/src/ultra.rs), [editor](../crates/ca72-plugin/src/editor.rs). POWER hit is 52×128. QUALITY's asymmetric 86×128 target includes its positions. The opening's source drawing extent is 176×176 before clipping. | `quality-lo`, `quality-hi`, `quality-ultra`, `quality-closed`, `quality-hidden`, `parts-travel`. Source quality assets used in the studies. Full opening travel, light, shutter transition and animation are pending. |
| Rail and compact | [Rail tables and hit](../crates/ca72-panel/src/strip.rs), [compact hit and height](../crates/ca72-plugin/src/editor.rs). Ordinary rail targets are 94×74, GLOBAL 112×74, SAVE 178×74. Standalone adds FX, shortens the name and shifts the intervening keys. The grip changes from 90×60 to 44×44 at the compact foot. | `global`, `compact`, `standalone-compact`. Source rail cap centres and padded targets replayed. Input, tooltip and resize negotiation are pending. |
| Left hand | [Art and inactive jacks](../crates/ca72-panel/src/art.rs), [velocity](../crates/ca72-panel/src/strip/velocity.rs), [hit testing](../crates/ca72-panel/src/interact.rs). Wheels are 126×276.5 hit targets. Velocity has a 32-unit hit radius and ten 17×12 display windows. GLIDE and DECAY jacks are drawn dimly as 44-unit rings. | `global`, `keys`, `lfo`, `exp`, `arp`. Modulation routes and live meter response are pending. |
| GLOBAL | [Strip banks, knobs and readouts](../crates/ca72-panel/src/strip.rs). Tabs 150×68, readouts 156×84, knob radius 62. The position display is a distinct wide window. VOICES, DETUNE and inactive dependent fixtures stay visible in place. | `global`. Shows MONO/SCATTER with VOICES and DETUNE dim. Typing, toggled readouts, placement, voice trails and level are pending. |
| KEYS | [Keyboard](../crates/ca72-panel/src/keyboard.rs). 44 note positions, black-first hit priority and notched natural-key polygons. Bed 414,1122 to 3038,1728. Octave keys 54×38. | `keys`, `parts-travel`. All 44 centres resolve in a geometry replay. MIDI 41 is F2. The released and depressed drawings are travel studies. Native key angles, all 44 states, held notes and octave limits are pending. |
| LFO | [Four source columns](../crates/ca72-panel/src/strip/lfo.rs), [hit testing](../crates/ca72-panel/src/interact.rs). 440×176 scope, 332×50 screen, 30-unit OUT jack radius, the source toggle, knob and key targets. | `lfo`, `lfo_menu`, `modulation_overlay`. The page shows scopes, keys, OUT and destination screens in place. Live trace settings, fade, clocked rate and the routing harness are pending. |
| MACRO | [Macro layout and hits](../crates/ca72-panel/src/strip/macros.rs). Six cells replace the left hand column. Name hit 156×36, jack radius 26.5, knobs radius 62. | `macro`. Unassigned name and jack stay dim in the six original cells. Rename, parameter entry and routed states are pending. |
| EXP | [Expression and velocity](../crates/ca72-panel/src/strip/mpe.rs). Input and last note 240×50, curve 440×160, modulation 332×50 and numeric fields 198×84. | `exp`. Physical windows, signed-display geometry and a response example. Native input modes, note values, typed amounts and active/inactive states are pending. |
| ARP | [Arpeggiator](../crates/ca72-panel/src/strip/arp.rs). A 265-unit drawer above the underlying lower bay. Seven 140×68 action and direction tabs. Four readouts 156×84 and four knob targets. | `arp`. Shows the drawer in the expanded view. Playback, latch, direction states, source-gated ARP and alternative underlays are pending. |
| FX and learned pins | [Slot UI and FX list](../crates/ca72-panel/src/strip/fx.rs), [editor gestures](../crates/ca72-plugin/src/editor/fx_pins.rs). Four standalone slot areas. 400×50 glass with 6-unit hit surround, 150×68 ON. Loaded slots may use 370-unit pin height, 66-unit pot radius and a 34-unit arrow at the end of each field. | `fx`, `fx_pins`, `fx_browser`. Empty, occupied/pinned and search examples. Host inventory, replacement/confirmation, list selection, scrolling, availability, four positions per loaded slot and lock behavior are pending. |
| Presets | [Preset drawer](../crates/ca72-panel/src/presets/drawer.rs), [editor compose and resize](../crates/ca72-plugin/src/editor.rs). Drawer expands from compact. FIND 687×47, tags 687×597, list 1476×656, status 678×463. Nine cap targets including INIT and separate TAGS edit. | `presets`, `preset-edit`, `preset-delete`, `midi`. Original drawer split and repeated list template. Row contents and text selection, caret, scroll, edit/confirm and all update/MIDI states need live replay. |
| Settings and context menus | [Settings groups](../crates/ca72-plugin/src/learning.rs), [menu fit and hits](../crates/ca72-panel/src/learn.rs), [inputs and gestures](../crates/ca72-plugin/src/editor.rs). Automatic row widths, group column wrapping and viewport constraints determine actual hits. | `settings`, `settings-standalone`, `settings-size`, `settings-wheel`, `settings-mpe`, `settings-bend`, `parameter_menu`, `glide-menu`, `quality-menu`, `lfo_menu`. Representative view examples. These overlays require live source menus for exact layout and hit replay. |
| Entry and modulation | [Editor entry](../crates/ca72-plugin/src/editor/entry.rs), [LFO routing](../crates/ca72-plugin/src/editor/lfo_page.rs), [macro routing](../crates/ca72-plugin/src/editor/macros.rs) and [velocity routing](../crates/ca72-plugin/src/editor/velocity.rs). Hits depend on origin, destination and chosen action. | `modulation_overlay`. Demonstrates the dynamic cord, ring and depth entry. Direct entry, valid destinations, removes, MIDI marking, tips and cable states remain native work. |
| Standalone corner | [Tempo corner](../crates/ca72-panel/src/art.rs). 261×82 tempo window and three 94×74 key hits. The source mirrors the name plate to place Tempo and follows it with typing, MIDI mapping and PANIC. | `standalone-compact`, `fx`. The corner ships only with the applicable standalone view. Timing, held PANIC and active mapping states are pending. |
| Standalone Audio & MIDI | [Dialog geometry, draw, press and key](../crates/ca72-plugin/src/standalone_settings.rs). Rect x 360/y 155/w 2380/h 1480, nine rows from y 390 at pitch 90, value hit x 890–2740. Menu choices use 64-high rows and a 72-high footer with two independently operable halves. | `audio-midi-normal`, `audio-midi-issue`, `audio-midi-tempo-first`, `audio-midi-tempo-last`. Includes Refresh, status and page footer. Draw positions and paging arithmetic replayed. Device enumeration, apply/recovery, short inventory and selection states are pending. |
| Release notices and error | [What’s New](../crates/ca72-panel/src/whats_new.rs), [startup error](../crates/ca72-plugin/src/standalone_error.rs) and [editor notices](../crates/ca72-plugin/src/editor.rs). GOT IT is 315×75 at the bottom right of the current notice. Startup error is a separate 720-wide window with a 136×38 Close hit at x 552, y height−58. Other notices size to their content. | `notices`, `notices-compact`, `standalone-error`. Source window proportions and representative notice text. Scroll/close, settings status, update and real-time detail remain pending. |
| First-use ULTRA | [Trigger and dismissal](../crates/ca72-plugin/src/editor.rs). After coil lift completes, read the saved acknowledgement and show the appropriate single-core or split-voice text. Any press in the view consumes the click and records `NoteRead`. The card's right edge is Quality x−83 and its top is Quality y−52. | `ultra-single-core`, `ultra-split-voice`. Both source messages and the full/compact dismissal bounds. Native persistent replay is pending. |

## Source behavior that the preview must preserve

- PHONES stays dim, unassigned and visible. The GLIDE and DECAY jacks stay
  visible and inert in the left hand, under the MACRO replacement when it is open.
  VELOCITY is a separate live modulation source.
- OSC. 3 CONTROL stays in place and dim when Oscillator 3 is TIMED. VOICES and
  its readout stay present when mono routing makes the count immaterial. DETUNE
  stays visible in SCATTER. FEEDBACK dims when external input is off and retains
  its setting.
- Oscillators 2 and 3 show TIMED only in LO. Each oscillator shows MOD only in
  CONTINUOUS. The conditional proof deliberately demonstrates both conditions.
  LFO, velocity and macro jacks carry source modulation gestures. The audio bus
  on the panel depicts the internal signal path.
- FX slots and the corner are standalone-only. FX pins appear only on loaded
  slots with the appropriate current pin state. Slot dragging, empty pin places
  and the parameter browser have their own source behavior.
- A dialog’s status, field text, selection and disabled states remain dynamic.
  Audio status has stopped, starting, running, recovering and error phases,
  actual sample rate/callback duration and optional real-time priority details.
  The issue line prefers refresh/apply error, then host error, then validation,
  then warning. The real-time detail and remedy follow as space permits.
- Refresh calls `app.refresh` and displays any error. Both footer halves and
  Page Up/Down move by ten options, with highlight clamping and automatic scroll.
  Home and End bring the first/last highlight into view. A MIDI input toggle keeps
  its menu open. Tempo changes apply immediately and use a 40–240 BPM list in
  steps of five. Escape and outside click close the selector before the dialog.
