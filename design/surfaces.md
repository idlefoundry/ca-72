# CA-72 Marble Run surface survey

Source baseline `a561a27e135c699823a4360534b3fca5af26348a`. This is the design handoff for
the preview. The [layout draft](layout-draft.svg) shows one full editor state, alt surface
studies and design annotations. Every surface below is in scope. Status describes the draft
work only. The canonical inventory will supply control IDs, instances, visibility, states and
hit geometry.

## Editor frame and permanent hardware

| Surface | Source and current behaviour | Marble Run plan and draft status |
| --- | --- | --- |
| Upper control panel | [Official arrangement](../crates/ca72-panel/packs/official/layout.toml), [controls and placement classes](../crates/ca72-panel/src/controls.rs#L625), [face input](../crates/ca72-panel/src/interact.rs#L32). Controllers, three oscillators, five mixer inputs, filter, two contours, output, feedback and QUALITY. TIMED for OSC 2/3 shows only in LO range. Shape MOD shows only for continuous waveforms. Selector legends are hit targets. Waveform operation switches between shape and detent modes. | **Drawn.** Three independent rails and corresponding mixer enable/level pairs. Dedicated inset wells for filter and loudness contours. Leave space for real legends and conditional caps. FEEDBACK has a local legend with return arrow. PHONES stays explicitly dim/inert. |
| Lower left wheel column | [Face fixtures](../crates/ca72-panel/src/art.rs), [velocity input and overlay](../crates/ca72-plugin/src/editor/velocity.rs), [velocity fixtures](../crates/ca72-panel/src/strip/velocity.rs). Pitch and modulation wheels, glide and decay switches, velocity source jack and ten-lamp meter. | **Drawn.** Deep navy wheel recess with eased wood edge. Use existing routing/assignment feedback and meter logic. MACRO replaces this column. |
| POWER, QUALITY and face feedback | [Fixture coordinates](../crates/ca72-panel/packs/official/layout.toml#L17), [upper render scene](../crates/ca72-panel/src/render.rs#L110), [motion and levels](../crates/ca72-plugin/src/editor.rs#L2460). POWER switch/lamp, OVERLOAD, LO wheel, HI lamp, ULTRA coil, shutter, output/voice response and ULTRA explanatory note. | **Drawn with representative states.** Keep lamp and QUALITY motion as layers. Preserve dim, idle and driven response and display visibility preference. The decorative output marble has no hit target and conveys no metering state. |
| Tempo and keyboard performance corner | [Tempo draw state](../crates/ca72-plugin/src/editor.rs#L4828), [tempo input](../crates/ca72-plugin/src/editor.rs#L3079). Standalone TEMPO drag, scroll and typed entry, tempo context menu, and TYPING/PANIC/MIDI. Hosted timing follows the host. | **Drawn in the standalone example.** Retain the original digits. Centre real glyphs at the final size and keep the three performance keys clear of the window. |
| Preset and page rail | [Plugin and FX rail variants](../crates/ca72-panel/src/strip.rs#L93), [bar targets](../crates/ca72-panel/src/presets.rs#L145). MACRO, favourite, preset-name/browser, prev/next, SAVE, PANEL, GLOBAL, KEYS, LFO, ARP, EXP and settings, with standalone FX. Button lights include closed-but-active glow. | **Drawn.** Low-profile recesses and stock amber name display. Reclaim FX space for the hosted preset name. Show selected, glow, unlit, pressed, hover and any disabled variants. |
| Compact and expanded frame | [Visibility and compact grip](../crates/ca72-plugin/src/editor.rs#L2589), [height/resize state](../crates/ca72-plugin/src/editor.rs#L2701), [page restoration](../crates/ca72-plugin/src/editor/lfo_page.rs#L423). PANEL collapses the lower bay and keeps the page choice. Browser and Audio & MIDI can reveal the necessary height. | **Drawn.** Compact cut and alternate grip locations marked. Keep their drawn and hit positions synchronized. Preserve screen fit, host-driven sizing and zoom. |

## Lower views and drawers

The rail under the face anchors every change. GLOBAL, KEYS, LFO and EXP are mutually exclusive
lower pages. MACRO replaces the performance column independently. ARP and FX are mutually exclusive
drop-down drawers. Use the editor's transition, z-order and dismissal rules for the preset browser,
lower drawers and EXP. The browser can momentarily force the expanded height.

| Surface | Source and current behaviour | Marble Run plan and draft status |
| --- | --- | --- |
| GLOBAL | [Banks and readouts](../crates/ca72-panel/src/strip.rs#L191), [press dispatch](../crates/ca72-plugin/src/editor.rs#L3493). MONO/POLY/UNISON, voices, entropy, SCATTER/DOUBLE, EVEN/CENTER, width/detune/inner, voice/drop display, auto gain, drive and level. Readouts can toggle or accept typed input according to the control. | **Block plan drawn.** Three equal-height blocks with rails reserved for hierarchy. Keep editable windows, OFF/muted states and voice activity distinct. |
| KEYS | [Keyboard geometry and targets](../crates/ca72-panel/src/keyboard.rs#L18), [editor keyboard dispatch](../crates/ca72-plugin/src/editor.rs#L3588). 44 keys, octave down/up, range display, note source/held state and drawer backplate hit. | **Drawn at full width.** 26 white and 18 black keys in F-to-C order. Keep actual tapered black-key positions and white-key cutouts from source at integration. Pressed travel must be visible on white and black keys. |
| LFO | [Four columns, scopes and targets](../crates/ca72-panel/src/strip/lfo.rs#L42), [mode, routes and scope menus](../crates/ca72-plugin/src/editor/lfo_page.rs#L627), [panel control indexing](../crates/ca72-panel/src/controls.rs#L585). ON, UNI, waveform/shape, rate and timing, phase, fade, mode, MONO, OUT/level, scopes with moving traces and MODULATES displays. | **Block plan drawn.** Four repeating ivory cards with dark scope windows. Keep selector legends, synced/free states, status dots and the interactive scope, output and MODULATES menu. |
| MACRO | [Column placement and targets](../crates/ca72-panel/src/strip/macros.rs), [scene, rename and context actions](../crates/ca72-plugin/src/editor/macros.rs#L101). Six macro controls, jacks and names, routing, hover, text entry and contextual actions. | **Block plan drawn.** Swap the lower wheel column for a two-by-three grid of wells. The selected page remains visible beside it and the upper performance controls stay available. |
| EXP | [MPE/velocity page geometry](../crates/ca72-panel/src/strip/mpe.rs#L37), [entry and hit dispatch](../crates/ca72-plugin/src/editor.rs#L3185). Input indicator, PRESSURE/TIMBRE mod and cutoff units, MODULATES display, VELOCITY last-note/response curve, curve/floor readouts and controls. | **Block plan drawn.** Two rows for expression and velocity, with broad graph and amber displays. Retain unavailable input, idle and live note states. |
| ARP | [Banks and readout hits](../crates/ca72-panel/src/strip/arp.rs#L38), [drawer input and state](../crates/ca72-plugin/src/editor.rs#L3285). ON/HOLD, UP/DOWN/UP-DOWN/RANDOM/ORDER, RATE/OCTAVES/GATE/SWING, editable readouts. | **Block plan drawn.** Shallow drawer with switch banks at left and knob/window pairs at right. Keep the selected lower page visible below the drawer. |
| Standalone FX | [Drawer targets and geometry](../crates/ca72-panel/src/strip/fx.rs#L37), [FX interaction](../crates/ca72-plugin/src/fx_view.rs), [pinned control interaction](../crates/ca72-plugin/src/editor/fx_pins.rs). Four ordered slots, name/open, bypass, lock and reorder, effect finder and parameter list, search and grouping, ALL/PINNED, pin targets and editable fields/arrows. Effect GUI/fallback and scan/empty/busy/error states are conditional. | **Block plan drawn.** Put the post-synth slots left to right. Keep room below for pins and catalog/parameter listings. Preserve the separate effect window's existing editor ownership and use themed chrome for app-owned fallback surfaces. |
| Preset browser | [Browser and modal state engine](../crates/ca72-plugin/src/presets.rs), [browser hit targets](../crates/ca72-panel/src/presets.rs#L176), [drawer drawing and actions](../crates/ca72-panel/src/presets/drawer.rs#L187). Name/search/tag fields, evidence/status, list and row stars, ALL/FACTORY/MINE/FAVORITES, tag filters, scrolling, RENAME/TAGS/DELETE/REVERT/SAVE AS/RESTORE/MIDI LEARN/CLOSE/INIT, update controls, edit/confirmation and empty states. | **Block plan drawn.** Full-width slide with detail/actions, filterable list and tag/filter region. Retain the amber matrix, input focus, confirmations and distinct scroll/selection/favourite states. |
| MIDI list and map | [Browser MIDI hits](../crates/ca72-panel/src/presets/drawer.rs#L934), [map marks and input](../crates/ca72-plugin/src/editor/mapping.rs), [learn actions](../crates/ca72-plugin/src/learning.rs). Learn/cancel/remove, waiting and assignment status, selected rows, mapping outlines and unavailable choices. | **Plan drawn with browser.** Replace the list in place for learn and use state-coloured overlays on the visible control surface. |

## Menus, modals and overlays

| Surface | Source and current behaviour | Marble Run plan and draft status |
| --- | --- | --- |
| Settings and submenus | [SETTINGS menu and group layout](../crates/ca72-plugin/src/learning.rs#L804). Look and installed packs, lettering, ticks/titles, frequency dials, window size, What's New, hover cables, wheel source, MPE input/timbre, standalone Audio & MIDI and conditional Agents status, allow/off and copy setup. | **Block plan drawn.** Fit grouped columns below the gear, including compact sizes. Preserve current, unavailable and hover treatments. |
| Control context menus | [Right-click routing](../crates/ca72-plugin/src/editor.rs#L4038), [context menu generation](../crates/ca72-plugin/src/learning.rs#L512), [modulation menus](../crates/ca72-plugin/src/editor/lfo_page.rs#L1277). MIDI learn/remove, glide/bend/wheel settings, waveform/mode choices, quality visibility, modulation assignment/depth/removal, scope colour/edges, macro rename and FX pins/slots. | **Planned.** Anchor to the invoking control, constrain to the window and retain headings, selection, hover, disabled and waiting states. |
| Live modulation and status | [Modulation renderer and hit geometry](../crates/ca72-panel/src/modulation.rs), [editor composition](../crates/ca72-plugin/src/editor.rs#L5199), [value entry](../crates/ca72-panel/src/value_entry.rs). Live cable, source jack, destination halo, depth arcs/popup/scrub, hovered/dragged state, tips, typing/caret/selection, learning feedback, realtime warnings and ULTRA note. Include oscillator shape orb, scope dots and velocity/voice meter activity. | **Planned.** Draw these dynamically over the face. Use rounded navy windows and real amber display text. Distinguish modulation cables from cobalt audio rails via shape and colour. Reserve ring and popup room around adjacent controls. |
| Standalone Audio & MIDI | [Device settings and choices](../crates/ca72-plugin/src/standalone_settings.rs#L98). Device/channel pairs in and out, sample rate, buffer, MIDI auto/manual, device/channel, tempo, dropdown/scroll/focus, changing/applying/failure, DONE/APPLY/CANCEL as appropriate. | **Block plan drawn.** Panel-centred modal with keyboard focus, reserved menu drop space and visible operation status. |
| What's New and startup errors | [Release-note modal](../crates/ca72-panel/src/whats_new.rs), [editor lifecycle](../crates/ca72-plugin/src/editor.rs#L2166), [standalone startup error](../crates/ca72-plugin/src/standalone_error.rs#L21). Scrollable release notes and dismiss path, separate startup-error window when a display exists. | **Block plan drawn.** Modal shares the navy-and-ivory display treatment. Keep the startup error readable in its own window with its close/keyboard path. |

## Integration notes

- Use `Params::param_map()`, `ca72_panel::controls::CONTROLS` and editor hit/draw targets when the
  canonical inventory merges. Keep actionable labels, repeated items, conditional controls and
  indicators distinguishable. Join by canonical ID, then check the draft positions against the
  stock hit geometry. Keep the relocated tempo corner and fixed column controls tied to both
  draw and hit coordinates. Preserve source-owned behavior from the panel crate and plugin-kit.
- Use `Arrangement::read` and existing hit and draw paths for stock placement checks. Dynamic
  list rows, page visibility and modal input capture need explicit preview fixtures. For the
  heavier geometry, bring each scene, rendered state and hit area into §4 coverage.
- The editor outline spans 1920 SVG units inside the annotated sheet. Use a 2× working scale
  for a 3840-unit face.
  The expanded outline is 1345 viewBox units high with a 513-unit bay. Calibrate final dimensions
  with the original effective hit targets at the same logical width. Keep selector legends,
  the swept volume of moving controls and the intended shadow footprint out of the rail clearance.
  The rail section uses two 5-unit diameters and a 6-unit gap, with a 20-unit total footprint
  including the edges. At callout A the level knob centre sits 61 units from the rail centreline.
  Allowing 38.5 units for the target and 10 for the rail leaves 12.5 units of planned clear space there. The round-two audit measures updated geometry in the physical scene.
- Standalone effects process the synth output after its meters. Keep the terminal marble on
  the synth face and the optional post-synth chain in its lower drawer.
  [Audio process source](../crates/ca72-plugin/src/lib.rs#L1159)

## Concept evidence

The [draft sheet](layout-draft.svg) documents the initial geometry. These files cover the
checked concept layout. Each `layout-*` has a 1380 px companion in `default/`.
The layout proofs use representative values and UI states.

| Surface | Concept evidence |
| --- | --- |
| Upper panel, performance wheels, resize | `cycles-hero.png`, `default-hero.png`, `console-profile.png` |
| POWER, QUALITY, dormant PHONES | Hero and `study-quality-{lo,hi,ultra}.png`, `quality-states.png`, `crop-output.png` and `study-power-*.png` |
| Standalone tempo, typing, MIDI and panic | Hero and `layout-standalone.png` |
| Preset and page rail, compact frame | `layout-proof.png`, `layout-collapsed.png` |
| KEYS | `layout-proof.png`, `study-white-key-*.png`, `study-black-key-*.png` |
| GLOBAL | `layout-global.png`, `study-seven-segment.png` |
| LFO and its context menu | `layout-lfo.png`, `layout-lfo-menu.png`, `layout-lfo-waveform.png` |
| MACRO | `layout-macro.png` |
| EXP | `layout-exp.png` |
| ARP | `layout-arp.png` |
| Standalone FX and catalog | `layout-fx.png`, `layout-fx-pins.png`, `layout-fx-browser.png`, `layout-fx-parameters.png` |
| Preset browser and edit, delete and update | `layout-presets.png`, `layout-preset-edit.png`, `layout-preset-delete.png`, `layout-update-notice.png` |
| MIDI bindings | `layout-midi-list.png` |
| Settings and submenus | `layout-settings.png`, `layout-settings-submenu.png`, `layout-wheel-source.png`, `layout-window-size.png`, `layout-quality-menu.png` |
| Control context menus and modulation | `layout-parameter-menu.png`, `layout-waveform-menu.png`, `layout-modulation.png` |
| Standalone settings, notices and error | `layout-standalone-settings.png`, `layout-notices.png`, `layout-standalone-error.png` |
