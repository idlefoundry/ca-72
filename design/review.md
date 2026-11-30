# Deep-Space Freighter source-draft review

CA-72, themed, preview target. The source draft includes the full and folded host elevations, all 25 surface families, separately drawn oscillator variants and dormant PHONES, a standalone rail and Audio & MIDI modal, an active routing example, part states and a keyboard travel study.

## Signal path

The five off-white audio bays read left to right. VCO 1–3 feed individual LEVEL/ON channels. The mixer also takes noise and the host sidechain through EXT IN, its preamp and the overload indicator. Mixer → ladder filter → VCA → master volume and MAIN OUTPUT → host. In standalone with the chain available, the rendered synth output continues through the FX slots. The voice output return goes into EXT IN, upstream of the EXT gate and level. The reference A–440 injects into the VCA. The filter and loudness contours sit below their destinations. OSC 3 and noise also feed the modulation mix, which can reach oscillator and filter modulation through the respective switches.

This traces `PreampPart::tick`, the front's oscillator and noise channels and `BackPart::tick` in [voice.rs](../crates/ca72/src/voice.rs). The voice return is added ahead of the preamp. `output_gain` gates the master, while `Ca72::process` applies optional standalone effects after metering. [engine.rs](../crates/ca72-plugin/src/engine.rs) · [lib.rs](../crates/ca72-plugin/src/lib.rs)

## §1 and §4

| Criterion | Evidence and status |
|---|---|
| §1.1 and §4 source coverage | The static check compares the frozen snapshot and source declarations. 450 placements, 155 mapped parameters, 311 non-parameter placements, 117 panel IDs and three intentional hidden parameter exclusions. Zero missing snapshot IDs, duplicate IDs, duplicate scene elements, or duplicate bindings. Live Rust test execution remains pending. |
| §1.2 all surfaces and states | The SVG coverage check verifies all 450 IDs appear exactly once per applicable drawing. Detailed state lists are in the manifest. Full state atlases and live states still require scene and compositor checks. |
| §1.3 native images | The 3,840-pixel vector elevation and 1,380-pixel elevation have identical normalized placements. The native Cycles hero, raster comparison, all pages and 1:1 crops remain pending. |
| §1.4 visual checklist | See below. Visual claims about rendered materials, shadows, lens emission and hardware travel await native evidence. |
| §1.5 tests | Source geometry, SVG coverage, typography outline and Rust formatting checks ran. Live source test, panel tests, Clippy and harness execution remain pending. |
| §1.6 branch | Pinned by the exact evidence packet and its Git commit metadata. |
| §1.7 critics | Concept and full-build independent gates remain pending. |
| §1.8 report | This is a source-draft report. The final report needs the actual image set, live logs and both critic verdicts. |
| §4 scene | SVG IDs and elements match the manifest. Blender objects, exported manifest and atlas states remain pending. |
| §4 render | Fixed rectangles clear across co-visible groups. Keyboard uses disjoint notched shapes. Actual bare-plate pixels, renderer center hits and drawn part clearance await the native preview. |
| §4 interaction | Source dispatch for Refresh is verified by inspection and static source assertions. The real interactions and the Rust test remain pending. |

## §6

| Item | Source-draft result | Native evidence |
|---|---|---|
| 1 Materials | ABS, nylon, nickel, rubber and glass recipes with finish and wear values. | Same-rig material crops pending. |
| 2 References | Four mood sources in the brief. | Same-scale material and part comparison pending. |
| 3 Sprite squares | Shadow cleanup specified. | Atlas borders, overlap and ambient veil pending. |
| 4 Shadows and lettering | Draft glyph boxes clear the neighboring captions. | Native shadow/lettering inspection pending. |
| 5 Common light | Single existing rig specified. | Seam luma, grade and edge-strip measurements pending. |
| 6 Static plate | Blank display and shutter geometry. Active routes and state marks in separate drawings. | Render plate audit pending. |
| 7 Knobs and selectors | Required detents and interaction replay listed. | Crossfade strip, small-drag, click and scroll pending. |
| 8 Lamps | Off, dim, middle and bright silhouettes. | Linear-light ramps and bezel preservation pending. |
| 9 States | Physical travel diagrams for white/black keys and transport, plus conditional oscillator and PHONES studies. | Full per-control states and native travel pending. |
| 10 Typography | Source dot matrix and seven-segment masks. Minimum measured gap 0.53 cap heights at default size. The smallest modeled ink cap at that width is 6.22 px. | Actual rendered glyph clearance, centering within 1 px at 4K, and minimum-size readability pending. |
| 11 Proportions | Equal shell rails, stock minimum hit dimensions, and compact grip clear in the SVG checks. | Heavy parts and pocket fit on the hero pending. |
| 12 Geometry | Flush bays, with only recessed conduit, working pieces and molded features. | Mesh inspection pending. |
| 13 Pixel density | 3,840-wide vector establishes placement. | Native raster resolution/softness check pending. |
| 14 Dock | All lower families mapped with a 734-unit dock. Grip and full key travel fit the proposed bed. | All rendered lower views pending. |
| 15 Host verification | N/A for this preview target. | Dedicated preview harness capture still required. |
| 16 Performance | Existing dirty-rect and linear lamp compositor identified. | Idle/drag test and damage coverage pending. |
| 17 Signal flow | Source trace and labelled conduits in the draft. | Independent reading of the actual rendered layout pending. |
| 18 Completeness | Static source and drawing counts match the planned inventory plus Refresh. | Source execution, scene, render and interaction gates pending. |

The source proof keeps the existing 3,108-unit width and full stock aspect to preserve the default editor scale. It moves the expanded keybed up 18 units to clear the stock grip. Dormant PHONES and conditionally presented MOD/TIMED use separate studies. Menu rows demonstrate placement of source roles and wait for real focus, enabled and repeated-data behavior. The 860-pixel folded drawing's smallest cap is approximately 4.08 px. Confirm its actual contrast at that size when native assets are available.
