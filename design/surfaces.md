# CA-72 shipped surfaces and input ownership

Pinned base is `a561a27e135c699823a4360534b3fca5af26348a`. Stock-453 is a
planning supplement generated on `f331211c`. See the replay log for source
checks and the corresponding views in the evidence bundle.

| Surface | Shipped layout and behavior | Concept proof |
| --- | --- | --- |
| Upper | Oscillators into mixer, filter and amp; each voice's feedback returns through External Input. Noise and physical external input enter before the filter, A-440 is a reference, MAIN OUTPUT after voice sum. PHONES stays dim and inert. TIMED and OSC. 3 CONTROL depend on range, quality and timing. | Upper, conditional and part studies |
| Rail and sizing | Plugin/standalone-without-chain rail and shifted standalone FX rail. On stock keys hit extends 4 units out at each side and 6 vertically. Name opens preset drawer. PANEL collapses or restores. Already selected GLOBAL/KEYS/LFO/EXP button consumes the press without changing the view. | Plugin, standalone, collapsed |
| Left hand / MACRO | Wheel, priority, glide, decay, retrigger and velocity while left hand is showing. GLIDE/DECAY jacks are dim and inert, VELOCITY is live. MACRO replaces left hand with six knobs, jacks and editable displays. Its glow can show while hidden. | GLOBAL, macro and routing study |
| GLOBAL | Voices, stereo scatter/double, placement, auto gain, drive and level. Readout and knob applicability follows operability; inert options stay on the panel. | Global |
| KEYS | 44 keys, accidental hits before white keys, notched white stems. Pointer glissando/release outside, octave buttons, live note range and limits. MIDI and mouse holds compose. | Keyboard, white/black travel |
| LFO | Four sources with scopes, phase/fade/rate, polarity, trigger mode, timed and mono, context menu and route jacks. Disabled/jack assignment overlays are live. | LFO and LFO context |
| EXP | Velocity response and last input, pressure/timbre amounts and routing summaries; settings can alter MPE input and timbre rest. | Expression and MPE settings |
| ARP | Overlay begins under the rail, conceals corresponding underlying page pixels, keeps left hand. Hold, direction, rate, octave, gate and swing. | ARP and edited readout |
| Presets | Drawer covers lower content. Search/tags left, list and favourite star centre, current preset/actions/status right. Conditional edit/delete/save-as and update. | Presets and preset edit |
| MIDI Learn | Per-target menu, arm/cancel/unassign/map marks and drawer list. Its reserved CCs occupy tag area; list rows replace preset rows. | MIDI list and context |
| Standalone corner | Live TEMPO, TYPE, MIDI, PANIC. A..; layout `awsedftgyhujkolp;`, starts C3, independent typing octave; release ownership preserved during takeovers. Host editor omits corner. | Standalone and keyboard |
| Standalone FX | Only available with chain. Four slots, enable, lock, names. Pins appear for occupied slots; only assigned pins have knobs, first free offers + PIN. Browser supports search/sort, parameters, pin/repin, replace/remove/retry and errors. | FX empty/loaded, browser and parameters |
| Settings and parameter menus | Anchored at settings key or target and fitted to current viewport. Includes looks/installed, lettering, print, dials, size, cable hover, wheel source/CC, MPE, Audio & MIDI where available, agent status/setup, MIDI Learn, QUALITY shutter, waveform and glide modes. | Settings, settings submenus, parameter/LFO menus |
| Audio & MIDI | Standalone-production adapter. Nine settings, backend, running/status/issue, Refresh, Cancel, Apply/Done, menus and device paging. | Focus, device page, status |
| Notices | QUALITY shutter and unlit, LO hamster, HI lamp, ULTRA coil. First-use ULTRA consumes a valid pointer press and persists NoteRead. Compact clip ends at drawer top. Release notes, update status, realtime warning, standalone startup error and settings status are separate. | Quality states and notice studies |
| Modulation / value overlays | Cables, assignment rings, contextual source/depth/remove, color/edges, rename, value entry/invalid, tooltip and MIDI mark layer above active view. | Context and routing studies |

## Input order checked in source

- `editor.rs::press` dispatches Release Notes and Audio & MIDI first. It rejects
  a hidden lower-area press when collapsed, protects the active page key and
  in-progress fields, ends gestures, consumes the first-use ULTRA dismissal and
  then handles menus, standalone controls, rail/drawers, modulation and panel
  gestures. Pointer chords preserve drag, double-click, typed input and scroll
  entry. `keyboard::hit`, `interact::hit` and `strip::hit_with_key_height`
  retain precedence over the shapes inside their drawing bounds.
- `Editing::keyed` routes standalone quit first, then Release Notes, held/typing
  notes, Audio & MIDI, macro/readout/value typing, MIDI/FX menus and lists,
  preset arrows and browser input. Escape cancels fields and menus in their
  owning path. Enter commits value/name fields. The ULTRA notice has a pointer
  dismissal path. The existing code supplies no ULTRA-specific keyboard action.
- `standalone_settings.rs::Dialog::press` uses Refresh x [405,690), y
  [1510,1585). Pointer activation leaves the previous focus in place. On a row,
  the body selects focus and x ≥ 890 opens the list. Tab/Shift-Tab and up/down
  wrap nine rows plus Refresh, Cancel and Apply/Done. Enter on focus 9 refreshes,
  focus 10 cancels, focus 11 applies or closes; Enter on a row opens its list.
  Left/right cycle rows. Space opens a row; it does not dispatch Refresh.
- When a device list is open, it gets the press before the dialog actions.
  At most ten 64-unit rows are visible. The 72-unit footer pages by ±10 at its
  horizontal midpoint. Keyboard arrows/PageUp/PageDown/Home/End navigate;
  Enter or Space selects. MIDI inputs can stay open for multi-select.
  Escape or outside click closes the menu and consumes that event. Refresh
  requests inventory asynchronously, retains draft edits, reconciles open
  choices and reports local error before snapshot/validation/warning. A clean
  draft says DONE, dirty says APPLY, and in-flight/invalid apply is disabled.
