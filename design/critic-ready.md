# Brass Orrery concept review

- **Branch** `ui3d/ca-72/themed-brass-orrery-rework`
- **Review commit** `2c74cf6465a4754ece3f1b16d445b2f298efe35b`
- **Base** Local `origin/main` at `edf1c7213d19254e5146123959be00fc7cfb2ede`
- **Target** Stage 1 themed preview

The design brief was committed at `072333fd` before modeling. The branch tip adds this handoff to the review commit.

## Round 3 source and evidence

| Item | Path |
| --- | --- |
| Brief and mood references | [design/brief.md](brief.md) |
| Surface inventory | [design/surfaces.md](surfaces.md) |
| Control manifest and placement | [design/controls.toml](controls.toml) |
| Layout generator | [design/orrery/layout.py](orrery/layout.py) |
| Blender scene and render source | [design/orrery/hero.py](orrery/hero.py) |
| 2D proof at default editor width | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/layout-proof.png` |
| Vector proof | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/layout-proof.svg` |
| Tooltip and reverse badge | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/layout-state-study.png` |
| Orthographic hero, 3840 × 2480 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/hero.png` |
| Angled hero, 3200 × 2250 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/hero-angled.png` |
| 1:1 detail crops | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/detail/` |
| Finish measurements | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/finish-measurements.txt` |
| CPU Cycles render log | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/render.log` |
| Blender scene with both cameras and packed fonts | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-3/brass-orrery.blend` |

## Completeness

50 parameter IDs from `Params::param_map()`, with 49 mapped to the editor and one automation-only exclusion, MIDI bend range. The 49 include all 44 entries from `ca72_panel::controls::CONTROLS`. The manifest adds 15 non-parameter placements, for 64 named scene elements. The VOICES steps and ANALOG/SPREAD switches each have their own hit targets and refer to a single owner for their parameter.

**0 missing, 0 duplicate, 0 unmapped.** The source check failed on the empty manifest and rejected a duplicate Cutoff record and a deliberately wrong scene name. The layout check verified bounds and separation for 99 face footprints, including all 36 selector legend targets. The tooltip occupies a transient overlay. The panel and plug-in library suites passed all 20 tests, and Clippy passed for both crates.

```sh
cargo test --locked -j 4 -p ca72-plugin --lib brass_orrery_completeness -- --nocapture
cargo test --locked -j 4 -p ca72-panel -p ca72-plugin --lib
cargo clippy --locked -j 4 -p ca72-panel -p ca72-plugin --tests
```

Recreate the vector proofs with Python 3.11+ and FontTools, and the renders with Blender 5.0.1. The SVG embeds the outlines of the same Adventor and serif fonts used in the scene at the same scale. Both cameras use one neutral light rig. The revised heroes were rendered in CPU Cycles with eight threads while the shared GPU was busy.

```sh
out=~/plugin-ui-renders/ca-72/brass-orrery/concept/round-3
python3 design/orrery/layout.py "$out"
blender -b -t 8 --python-exit-code 1 -P design/orrery/hero.py -- "$out" --cpu
```

## Response to the round 2 review

| Defect | Change |
| --- | --- |
| r2-01 | Gave the rocker paddles part-local draw marks, roughness variation and rolled, rubbed brass edges. The upright paddles use the same finish with the brush direction turned along their long axis. |
| r2-02 | Moved OSC 3 CONTROL inward with its caption. The Blender scene checks the actual glyph box against the modeled inner flange radius. The measured clearance is 27 pixels at 4K, and the SVG proof uses the same rail widths. |
| r2-03 | Made the upper housing and voice rail share one symmetric, full-width apron. Added a mirror check to the layout verifier. |
| r2-04 | Moved FILTER onto the aperture. The face-on glass reveals a recessed engraved graticule and finely tooled optical bed through a dished annulus with a polished bevel. |
| r2-05 | Built the status window with a tinted pane, fine surface wear and a blackened internal reflector. |
| r2-06 | Broke the degree scale at the return trace crossings. |
| r2-07 | Added fine brushwork and worked edges to the blackened brass badge. |
| r2-08 | Used the same satin finish across rocker states, widened and centred the light sources, and retained the visible slot side and tilt as the state cues. |
| r2-09 | Halved the broad oxide and roughness variation while keeping the fine file marks. |
| r2-m5 | Increased the smallest operating captions by about 11–12%. |
| r2-m6 | Centred the key and the front and rear fills to reduce diagonal falloff. |

At 4K, after subtracting a Gaussian blur with a 3 px radius, sampled luma standard deviations were 6.62–10.43 across the horizontal rocker faces, 2.66 on the badge, 2.61 in the status window and 4.17 in the glass annulus. The rocker samples exclude the grooves and bevels. The badge and status samples exclude text. The annulus sample includes the recessed graticule.

In the same quiet face patches at 4K, the top-to-bottom difference on the right sidecar fell from 34 to 6 luma levels. The left-to-right difference on the voice strip fell from 30 to 1. The sampled ON-rocker median luma spread fell from 54 to 28. The OFF-rocker spread fell from 77 to 32.

The reviewed shapes retain the pierced chapter flange and turned skirts. [The Met astrolabe](https://www.metmuseum.org/art/collection/search/451699) · [Science Museum Group orrery](https://collection.sciencemuseumgroup.org.uk/objects/co56870/orrery-planetary-model)

## Signal flow in the proof

Follow each oscillator's inward arrow from the outer chapter ring to its level and on switch. The three channels join the brass bus marked MIXER. The External Input preamp and Noise enter the same bus at the left. The Overload jewel sits beside External Input. The bus curls clockwise below the centre and enters the glass Filter aperture. The radial trace leaves the aperture to the right and passes through VCA, then Output.

Broken lines show the control-voltage paths from keyboard tracking and modulation switches to the filter, from Filter Contour through Contour Amount, and from Loudness Contour into the VCA. A-440 takes a separate branch to the VCA. The internal feedback path leaves the per-voice VCA output before the main output controls and returns through the Feedback knob to External Input.

The concept covers the editor at the requested mirror base. It uses a 2400 × 1550 design face and moves the wheel group to the right beneath the VCA. The mirror base predates the extra editor pages in the overnight reference. The manifest records alternate states for later review. The two renders show representative states and the layout study shows the tooltip and flipped badge.
