# Editor surfaces at edf1c721

| Surface | Source | Stage 1 representation |
| --- | --- | --- |
| Main face | `ca72-panel/src/{art,controls,interact,render}.rs` | Front layout and heroes. All physical controls, selectors with six clickable legends apiece, POWER, power lamp and overload lamp. The momentary tooltip follows a hovered or operated control. |
| Left-hand controller | `ca72-panel/src/{art,controls,render}.rs` | Front layout and heroes. GLIDE, DECAY, PITCH and MODULATION, with MIDI motion on the same wheel bodies. |
| Nameplate | `ca72-panel/src/art.rs`, `ca72-plugin/src/editor.rs` | CA-72 face on the front proof and heroes. Model DEEZ reverse legend in the proof and both faces plus the turn declared in the manifest. |
| Resize grip | `ca72-panel/src/interact.rs`, `ca72-plugin/src/editor.rs` | Front layout and heroes. Bottom-right hit target. |
| Voice strip | `ca72-panel/src/strip.rs`, `ca72-plugin/src/editor.rs` | Front layout and heroes. POLY, VOICES 2–10 with minus and plus actions, real-time capacity and overload text, ANALOG and SPREAD with independent slider and restore-toggle hits. |
| Tooltips | `ca72-plugin/src/editor.rs::tip`, `ca72-panel/src/render.rs` | Overlay placement and hidden / value states in the manifest. Sample overlay in the layout proof. |
| Standalone | `ca72-plugin/examples/standalone.rs` | Same surfaces and states. The framework wrapper handles device selection outside the editor. |

The pinned editor mounts the front face and voice strip only. It has no
in-editor keyboard, tabs, preset rail or drawer, patchable jacks, quality
selector, settings panel or other modal. The small jack markings on the
original left column are passive illustrations. MIDI bend range is a host
parameter with no editor control.
