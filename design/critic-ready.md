# Brass Orrery concept review

- **Branch** `ui3d/ca-72/themed-brass-orrery-rework`
- **Review commit** `a75e828464c2edf2a9767132305c58acf4cd1ad5`
- **Base** Local `origin/main` at `edf1c7213d19254e5146123959be00fc7cfb2ede`
- **Target** Stage 1 themed preview

The design brief was committed at `072333fd` before modeling. The branch tip adds this handoff to the review commit.

## Round 2 source and evidence

| Item | Path |
| --- | --- |
| Brief and mood references | [design/brief.md](brief.md) |
| Surface inventory | [design/surfaces.md](surfaces.md) |
| Control manifest and placement | [design/controls.toml](controls.toml) |
| Layout generator | [design/orrery/layout.py](orrery/layout.py) |
| Blender scene and render source | [design/orrery/hero.py](orrery/hero.py) |
| 2D proof at default editor width | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/layout-proof.png` |
| Vector proof | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/layout-proof.svg` |
| Tooltip and reverse badge | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/layout-state-study.png` |
| Orthographic hero, 3840 × 2480 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/hero.png` |
| Angled hero, 3200 × 2250 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/hero-angled.png` |
| 1:1 detail crops | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/detail/` |
| Steel patch measurements | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/steel-measurements.txt` |
| CPU Cycles render log | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/render.log` |
| Blender scene with both cameras and packed fonts | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/round-2/brass-orrery.blend` |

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
out=~/plugin-ui-renders/ca-72/brass-orrery/concept/round-2
python3 design/orrery/layout.py "$out"
blender -b -t 8 --python-exit-code 1 -P design/orrery/hero.py -- "$out" --cpu
```

## Response to the round 1 review

| Defect | Change |
| --- | --- |
| 01, 02 | Housing, dial, sidecar and voice strip share one world-aligned blued-steel material with the same grain scale. |
| 03 | Added directional draw-file scratches, fine oxide pits, and a packed burnish mask around the controls and rim. |
| 04 | Darkened the steel and its environment reflections. Added turned brass rails and milled webs with apertures over velvet at the chapter flange. |
| 05 | Tuned the glass tint, reflection and lighting to preserve the smoked aperture in the angled view. |
| 06 | Replaced the textured paddles with one satin brass finish. The pivot throw exposes the opposite side of the dark slot in each state. |
| 07 | Added fluted selector skirts and concentric tool grooves. Used matte bone for the pointers and dark brass for their indices. |
| 08 | Fitted dark petrol velvet in the wheel wells. |
| 09 | Routed the feedback return around the right side of the caption. |
| 10 | Put MIXER on the shared spiral and moved OSC 2's LEVEL caption beside its knob. |
| 11 | Moved the tuning and loudness headings away from the knob silhouettes, raised the title, put FILTER beside the aperture and adjusted the angled camera. |
| 12 | Changed the badge face to blackened brass. |
| 13 | Kept the engraved degree scale on the lower arc, clearing the upper selector legends. |
| 14 | Used a broad neutral key and reduced off-axis fill to even the steel illumination across the face. |
| 15 | Shaped the upper apron to expose comparable steel margins at the outside of the disc and sidecar. The toe widens to house the full-width voice rail. |
| 16 | Rebuilt both proofs with normalized Adventor outlines and a serif title. Revised the OSC 3 heading and mixer captions. |

In the 4K front render, the median saturation over sampled pixels with luma 53–75 was 0.533 on the housing, 0.524 on the dial, 0.531 on the sidecar and 0.516 on the strip. The spread was 0.017. After subtracting a 25 px Gaussian blur, luma standard deviations across those four patches were 4.00, 3.76, 4.63 and 3.93 on the 8-bit scale.

The pierced flange draws on the combination of engraved divisions and open brass work on the planispheric astrolabe. The turned section and nested rings echo the George Adams drum orrery. [The Met astrolabe](https://www.metmuseum.org/art/collection/search/451699) · [Science Museum Group orrery](https://collection.sciencemuseumgroup.org.uk/objects/co56870/orrery-planetary-model)

## Signal flow in the proof

Follow each oscillator's inward arrow from the outer chapter ring to its level and on switch. The three channels join the brass bus marked MIXER. The External Input preamp and Noise enter the same bus at the left. The Overload jewel sits beside External Input. The bus curls clockwise below the centre and enters the glass Filter aperture. The radial trace leaves the aperture to the right and passes through VCA, then Output.

Broken lines show the control-voltage paths from keyboard tracking and modulation switches to the filter, from Filter Contour through Contour Amount, and from Loudness Contour into the VCA. A-440 takes a separate branch to the VCA. The internal feedback path leaves the per-voice VCA output before the main output controls and returns through the Feedback knob to External Input.

The concept covers the editor at the requested mirror base. It uses a 2400 × 1550 design face and moves the wheel group to the right beneath the VCA. The mirror base predates the extra editor pages in the overnight reference. The manifest records alternate states for later review. The two renders show representative states and the layout study shows the tooltip and flipped badge.
