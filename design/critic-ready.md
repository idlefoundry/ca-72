# Brass Orrery concept review

- **Branch** `ui3d/ca-72/themed-brass-orrery-rework`
- **Review commit** `1ec87eae5539af8768a3f24d3f819efe3c4f76cd`
- **Base** Local `origin/main` at `edf1c7213d19254e5146123959be00fc7cfb2ede`
- **Target** Stage 1 themed preview

The design brief was committed at `072333fd` before modeling. The branch tip adds this handoff to the review commit.

## Source and evidence

| Item | Path |
| --- | --- |
| Brief and mood references | [design/brief.md](brief.md) |
| Surface inventory | [design/surfaces.md](surfaces.md) |
| Control manifest and placement | [design/controls.toml](controls.toml) |
| Layout generator | [design/orrery/layout.py](orrery/layout.py) |
| Blender scene and render source | [design/orrery/hero.py](orrery/hero.py) |
| 2D proof at default editor width | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/layout-proof.png` |
| Vector proof | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/layout-proof.svg` |
| Tooltip and reverse badge | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/layout-state-study.png` |
| Orthographic hero, 3840 × 2480 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/hero.png` |
| Angled hero, 3200 × 2250 | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/hero-angled.png` |
| Blender scene with both cameras and packed fonts | `/home/idlewile/plugin-ui-renders/ca-72/brass-orrery/concept/brass-orrery.blend` |

## Completeness

50 parameter IDs from `Params::param_map()`, with 49 mapped to the editor and one automation-only exclusion, MIDI bend range. The 49 include all 44 entries from `ca72_panel::controls::CONTROLS`. The manifest adds 15 non-parameter placements, for 64 named scene elements. The VOICES steps and ANALOG/SPREAD switches each have their own hit targets and refer to a single owner for their parameter.

**0 missing, 0 duplicate, 0 unmapped.** The source check failed on the empty manifest and rejected a duplicate Cutoff record and a deliberately wrong scene name. The layout check verified bounds and separation for 99 face footprints, including all 36 selector legend targets. The tooltip occupies a transient overlay. The panel and plug-in library suites passed all 20 tests, and Clippy passed for both crates.

```sh
cargo test --locked -j 4 -p ca72-plugin --lib brass_orrery_completeness -- --nocapture
cargo test --locked -j 4 -p ca72-panel -p ca72-plugin --lib
cargo clippy --locked -j 4 -p ca72-panel -p ca72-plugin --tests
```

Recreate the vector proofs and renders with Python 3.11+ and Blender 5.0.1. Both heroes share one light rig. The final render used CPU Cycles with eight threads after the shared GPU ran out of memory during a draft.

```sh
out=~/plugin-ui-renders/ca-72/brass-orrery/concept
python3 design/orrery/layout.py "$out"
blender -b -t 8 --python-exit-code 1 -P design/orrery/hero.py -- "$out" --cpu
```

## Signal flow in the proof

Follow each oscillator's inward arrow from the outer chapter ring to its level and on switch. The three channels join the brass mix bus. The External Input preamp and Noise enter the same bus at the left. The Overload jewel sits beside External Input. The bus curls clockwise below the centre and enters the glass Filter aperture. The radial trace leaves the aperture to the right and passes through VCA, then Output.

Broken lines show the control-voltage paths from keyboard tracking and modulation switches to the filter, from Filter Contour through Contour Amount, and from Loudness Contour into the VCA. A-440 takes a separate branch to the VCA. The internal feedback path leaves the per-voice VCA output before the main output controls and returns through the Feedback knob to External Input.

The concept covers the editor at the requested mirror base. It uses a 2400 × 1550 design face and moves the wheel group to the right beneath the VCA. The mirror base predates the extra editor pages in the overnight reference. The manifest records alternate states for later review. The two renders show representative states and the layout study shows the tooltip and flipped badge.
