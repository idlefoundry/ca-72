# Parts and routing

The unlit plate, control bodies and live overlays use the same projection. The drawing is laid out in 3108 × 1959 panel units with a 1201-unit folded stop. Publish at widths 1380, 860 and 3840. The upper is larger than stock to give the signal strap and controllers their own bands, while the lower keeps its stock scale at each width. Plate print uses the bundled URW Gothic Demi. Geometry and glyph positions are replayed without a system font.

## Surface finish and physical roles

| Element | Treatment in the drawing | Full build source |
|---|---|---|
| Cabinet, fasteners | Stained cedar, shallow even rails, exposed slotted brass fasteners | `build_cabinet.py`, `shaders_cabinet.py`, source mounting positions |
| Tile bands | Cobalt split diamonds, emerald crosses, ochre chevrons, slate lozenges, alternating output squares. Glaze catches a soft highlight and dark mortar separates the cut pieces. | Flush ceramic inserts over a common mounting plane. Shared `studio_rig.py` with a single AgX exposure. |
| Route | Hammered brass in a shallow bed, with arrow ends at stage boundaries | `build_textures.py` vector print and roughness map. Keep relief away from travel and legend zones. |
| Pot, detented selector | Satin phenolic with brass witness inlay. Smooth round pots and six or four detented positions where printed. | `build_knobs.py`, `shaders_knobs.py`, CA-72 sprite compositor. |
| Rocker, bat switch, momentary cap | Dark phenolic faces, restrained chamfer and warm metal lip. Quality bat has three stations. POWER is a vertical rocker. | `build_switches.py`, `shaders_switches.py`. Preserve cap travel, housing and source-specific directions. |
| Pitch and mod wheels | Low-sheen ribbed bodies. Pitch springs to centre. Mod holds its value. | `lower_left.py`, `render_lower_4k.py`. |
| Natural and accidental keys | Stock notch and offset polygons, cream naturals and dark accidentals. The travel study shows both key types at rest and depressed with proposed front travel. | `lower_keyboard.py`, `keyboard.rs`. Tune travel against stock release and layout behaviour. |
| Jack and plug | Brass lip, dark centre, cable colour only for attached live plugs. Velocity, LFO and macro outputs keep separate source colours. | `art.rs`, `editor/lfo_page.rs`, `editor/macros.rs`. Port over compatible-target rings and depth behaviour. |
| Dormant fixtures | PHONES on output, both GLIDE and DECAY jacks on the performance strip at half opacity. | `art.rs` `upper`, `column`, and `jacks`. Exclude from hit areas. |
| Lamps and QUALITY glass | Recessed dark glass. LO wheel/hamster and HI lens source art. ULTRA arc in the vector study represents the procedural coil position. | Existing worn assets, `ultra/`, linear-light compositor routines planned for native proof. |
| Displays | Amber dot matrix, seven-segment readouts, source-shaped lamp windows, LFO scopes and expression visual response. | `strip/worn.rs`, `keyboard.rs`, `plugin-kit-materials::font`, `art.rs`. Fit each screen to its source format and leave contents live. |
| Resize grip | Three scored grooves at the appropriate lower-right corner | `editor.rs` compact/expanded grips. |

## Signal path

Follow the upper strap from oscillator generation into the switched mixer. The mixer also takes switched noise and external input. Then the ladder filter sees cutoff, emphasis, contour, modulation and keyboard tracking. The loudness contour drives the VCA. The output volume and MAIN OUT take the result. A-440 enters the loudness/output stage, and FEEDBACK returns to the external preamp path. Once a device or host receives the result, its downstream routing is separate. Standalone FX slots insert in series before device output. Host preview omits the FX rail button and stages.

`crates/ca72/src/voice.rs` establishes the mixer/preamp, filter, feedback and VCA relationship. The controller band sits under the chain. Filter and loudness contours sit in their own stage. The lower LFO, macro, expression and keyboard controls use live assignments. The cable study links VELOCITY OUT to CUTOFF independently of the printed audio strap.
