# Surface inventory

All CA-72 surfaces are in scope for the preview. The manifest maps the synced Flight
Director ’65 inventory onto the Deco cabinet and carries forward each ID's kind, bindings
and states. All surfaces await native scene, glyph rendering and interaction proof.

| Surface and manifest group | Rows | Source and state coverage | Drawing |
| --- | ---: | --- | --- |
| Upper, `upper` | 53 | `Arrangement`, `interact`, `art`, `ultra`. Oscillators, contours and output, rotations and detents, rockers, timed and MOD keys, POWER, OVERLOAD, QUALITY and inactive PHONES | [Default](drawings/default.svg), [parts and states](drawings/parts-and-states.svg) |
| Rail, `rail` | 14 | `strip::Rail`, `presets::BarTarget`. Plugin and FX variants, name and star, previous/next, save, page keys, settings, off/dim/selected/pressed | [Plugin rail](drawings/rail.svg), [FX rail](drawings/rail-fx.svg) |
| Window, `window` | 1 | `art::GRIP`, `editor::COMPACT_GRIP`. Compact and expanded corners, hover, drag, fit and restored size | [Compact](drawings/compact.svg), [default](drawings/default.svg), [fit at 1080](drawings/fitted-1080.svg), [minimum](drawings/minimum.svg) |
| Left-hand bay, `wheels` | 17 | `Place::Column`, `strip::velocity`. Pitch/mod wheels, priority, glide, retrigger, decay, velocity jack and ten lamps | [Default](drawings/default.svg) |
| GLOBAL, `global` | 24 | `strip::Bank`, `Readout`, `StripScene`. Voice and stereo choices, placement, output shaping, live field and value entry | [Default](drawings/default.svg) |
| KEYS, `keys` | 47 | `keyboard::rect`, `white_shape`, `hit`. 44 positions, octave −/+, live range, released and depressed, disabled range edge | [Keys](drawings/bay-keys.svg), [hinge section](drawings/parts-and-states.svg) |
| LFO, `lfo`, `lfo_menu` | 56 | `strip::lfo` and `editor::lfo_page`. Four scopes, active/timed/reverse, waveform and edge choices, drag route and disabled states | [LFO](drawings/bay-lfo.svg). Context menu geometry pending |
| MACRO, `macro` | 18 | `strip::macros` and `editor::macros`. Six named controls and jacks, edit, assignment and color | [Macro with Global](drawings/bay-macro.svg) |
| EXP, `exp` | 16 | `strip::mpe`, `editor::velocity`. Channel/MPE, pressure, timbre, velocity, routing, live/last and response displays | [EXP](drawings/bay-exp.svg) |
| ARP, `arp` | 15 | `strip::arp`. Run, hold, five directions, four values and seven-segment readouts including timed rate | [ARP](drawings/bay-arp.svg) |
| Preset drawer, `presets`, `preset_list`, `preset_edit` | 28 | `presets::drawer_hit` and drawer scene. Search, tags, four filters, list, favourite, save, rename, edit tags, delete, revert, restore, init and update | [Preset browser](drawings/overlay-presets.svg). Edit and confirmation use its status aperture |
| MIDI list, `midi_list` | 7 | `presets::DrawerTarget`, `editor::mapping`. Rows, reserved choices, learn, remove, cancel, controller value and status | List aperture in [preset browser](drawings/overlay-presets.svg) |
| FX row, `fx` | 9 | `strip::fx::FxTarget`. Four names and on switches plus lock. Empty, active, unavailable and error states | [Standalone](drawings/standalone.svg) |
| FX pins, `fx_pins` | 48 | `strip::fx::pin_at` / `pin_screen`, `editor::fx_pins`. Four per slot, knob, name/value and action | [FX pins](drawings/bay-fx-pins.svg) |
| FX browser, `fx_browser` | 19 | `strip::fx::list_rect`, `list_hit`, `editor::fx_pins`. Search, sort, rows, selection, retry/error, remove/replace, all/pinned views, edit pins and value entry | [FX chooser](drawings/overlay-fx-browser.svg). Parameter views and confirmations pending |
| Parameter settings, `parameter_menu` | 5 | `editor::context_menu`, `editor::mapping`. Waveform modes, glide range, MIDI bend range | Anchored menu geometry pending |
| Modulation, `modulation_overlay` | 16 | `modulation`, `learn`, `value_entry`. Source/target, assignment, removal, depth, route, ring, tooltip, rename, color, MIDI map, entry and errors | Anchored overlays and routing pending |
| Settings, `settings`, `settings_submenu` | 29 | `editor::open_settings`, `editor::mapping`. Size and fit, looks, print, lettering, dials, cables, MIDI, wheel source, expression, shutter, Agents and What's New | [Settings](drawings/overlay-settings.svg). Submenus use source fit rules |
| Notices, `notices` | 8 | `whats_new`, realtime state, updates, settings notices, standalone errors. Scroll, dismiss and fallback states | Dialog geometry pending |
| Standalone corner, `standalone` | 4 | `art::tempo_window`, `TempoKey`. Tempo text/entry, typing, MIDI map and panic | [Standalone](drawings/standalone.svg), [glyph study](drawings/parts-and-states.svg) |
| Standalone audio/MIDI dialog, `standalone_settings` | 15 | `standalone_settings::Dialog`. Backend, device, channels, rate, buffer, tempo/source, MIDI, apply, cancel and errors | Dialog geometry pending |
| **Total** | **449** | 155 mapped parameter IDs spanning 139 rows. 310 non-parameter rows | |

## Geometry and ownership

- The origin is the cabinet top. The stock width is 3108 units. The 1380-unit
  upper uses 180 units of wood and the supported 1200-unit face. The rail begins at
  1380 and the full bay at 1496. The stock bay is 734 units, ending at 2230.
  Native ARP/EXP/LFO/FX page heights and screen fit still follow the editor's source
  rules. The bay sheets give those surfaces a common drawing canvas for comparison.
- [Upper positions](upper-placement.tsv) compare the official layout, snapshot and draft
  centre and box. Below the upper, the drawing shifts the source positions down 455
  units and keeps their spacing. Transport follows the stock mirrored name plate at its new
  position. The two rails share IDs and use their respective source key and glass sizes.
- Scrolling rows, menus, dialogues, cables and tooltips use runtime template placement.
  Their manifest rectangles identify draw roles. The draft geometry check proves bounds
  and upper non-overlap. The live check must evaluate each visible lower-layer combination.
  Keyboard bounding boxes overlap as in the source. The white polygons are notched and
  black keys keep hit priority.
- PHONES is source-dormant and appears in the separate parts study. The static elevation
  carries empty glass and lens housings. The source drives the QUALITY shutter, LO hamster,
  HI lamp and ULTRA coil. The parts study has sample live glyphs and key hinge travel.
- The standalone FX route depends on `fx-host`. Third-party effect editors and OS-native
  dialogs are owned by their applications. CA-72-owned launch, menu, status and error
  affordances are in scope.
