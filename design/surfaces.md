# CA-72 editor surface census

The source is `origin/main` at `edf1c7213d19254e5146123959be00fc7cfb2ede`. The hosted and standalone example editors use the same `Ca72Editor`. The source is an earlier editor than the overnight reference. See the [concept specification](spec.json) for stage boundaries and routes, and the [control manifest](controls.toml) for all placements, bindings and states.

| Live surface | Source | Stage 1 coverage |
| --- | --- | --- |
| Upper panel | `controls::CONTROLS`, `interact::hit`, `art::control` | All instrument controls, including all six positions and individual hit centres of the RANGE/WAVEFORM legends. Mixer switches, noise color, both contours and keyboard tracking. A-440, output switch, main volume, feedback and the passive PHONES socket. |
| Left-hand controller | `controls::Place::Column`, `art::wheel_shown`, `art::background` | Pitch and modulation wheels, MIDI positions, pitch centre detent, glide and decay switches and two passive jack fittings. |
| POWER and OVERLOAD | `Editing::set_power`, `art::{power,lamp,overload}` | POWER operates inverse host bypass. The amber jewel follows power. The level driving the overload lamp moves a needle beneath a glass cover, with a red peak zone. |
| Reversible nameplate | `Target::Plate`, `art::{PLATE_NAMES,plate_turn}` | Clickable brass plate, CA-72 and Model DEEZ faces, with turning state in the manifest. Hero shows CA-72. |
| Performance strip | `strip::{hit,StripScene,StripRenderer}`, `Editing::strip_press` | POLY, VOICES with separate −/+ actions, real-time capacity and warning, ANALOG and SPREAD sliders, value readouts and restore switches. The controls that share a parameter use one binding and separate mapped actions. |
| Tooltip overlay | `Editing::tip`, `art::tip` | Floating overlay with pointer-relative placement, hidden and shown on hover, drag or scroll. The geometry is a single template. |
| Resizing | `Target::Grip`, `Editing::{moved,resize}` | Dedicated grip area on the lower edge. Preserve the aspect ratio and persisted width. |
| Standalone host | `examples/standalone.rs` | The same body and strip. Device selection is a command-line option of the nih-plug wrapper. |

## Requested surfaces absent at this base

There is no preset rail or browser, no GLOBAL/KEYS/LFO/MACRO/EXP/ARP page selection, and no editor QUALITY or settings surface. In this source the performance strip is always visible, MIDI notes come from the host, and the plug-in uses its real-time circuit quality. The later overnight editor's controls have no entry point on this revision.

`midi_bend_range` is the only excluded host parameter. It has no in-editor control or readout. POWER, by contrast, is an existing editor action on the `bypass` parameter.

The orthographic proof lays out the live front and performance strip with a tooltip witness. The heroes show a single set of illustrative values and the first nameplate face. State lists describe the Stage 1 design contract.
