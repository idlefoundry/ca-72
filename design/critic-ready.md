# CA-72 Marble Run · Stage 1 handoff

- **Target** — themed preview, Stage 1 concept.
- **Branch** — `ui3d/ca-72/themed-marble-run-rework` on the local `origin` mirror.
- **Concept commit** — `719d71b3854d1546df06a0a85439e08b7456e908`. This handoff is the following commit.
- **Base** — `edf1c7213d19254e5146123959be00fc7cfb2ede` from `origin/main`.
- **Brief before modeling** — `c9637605`.

## Completeness

49 mapped editor parameters from 50 host parameters, including all 44 entries in
`ca72_panel::controls::CONTROLS`. MIDI bend range is exposed to the host and has
no editor hit or display on this base. The other 10 entries cover six
non-parameter elements (two lamps, the capacity readout, nameplate, resize grip
and tooltip) and four auxiliary actions (voice decrement and increment, analog
restore and spread restore).

**59 entries, 90 hit areas, 0 missing, 0 duplicate, 0 unmapped.** The 90 areas
include 36 selectable detent legends. The test compares the canonical IDs and
states, checks mapping roles and verifies bounds, nonoverlap and hit sizes at
equal window width. It failed against the empty manifest before the mappings
were filled in. The scene build found 58 named physical/readout elements.
The tooltip appears as an overlay sample in the proof.

```sh
cargo test --locked -j 4 -p ca72-plugin --test marble_run_completeness -- --nocapture
cargo test -j 4 -p ca72-panel
cargo clippy -j 4 -p ca72-plugin --test marble_run_completeness -- -D warnings
```

## Layout and renders

- [Design brief](brief.md)
- [Source surface inventory](surfaces.md)
- [Control manifest](controls.toml)
- [Layout geometry and palette](layout.json)

| Artifact | Host path |
| --- | --- |
| Flat layout with alternate nameplate and tooltip samples | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/layout-proof.png` |
| Vector proof | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/layout-proof.svg` |
| Layout at the editor's 1380 px fallback width | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/layout-default.png` |
| Orthographic hero, 3840 × 1590 | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/hero.png` |
| Angled hero, 3840 × 2240 | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/hero-angled.png` |
| Packed Blender scene | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/marble-run.blend` |
| Final completeness log | `/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/completeness.txt` |

Rebuild from the repository root using Python 3.11+ with Shapely 2.1+ and the
host's Blender 5.0.1 wrapper. Run the Cycles batch when the GPU is free.
The layout proof rasterisation uses CairoSVG with the repository's Adventor
fonts available to fontconfig.

```sh
out=~/plugin-ui-renders/ca-72/marble-run/concept
python3 tools/marble-run/proof.py "$out"
cairosvg "$out/layout-proof.svg" -o "$out/layout-proof.png"
python3 tools/marble-run/track_mesh.py "$out"
~/.local/bin/blender -b -t 4 --python-exit-code 1 --python tools/marble-run/render.py -- "$out"
```

## Signal flow and concept choices

Follow OSC 1, OSC 2 and OSC 3 from the left through their level and enable
groups. Their three cobalt lanes converge into the mixer. The thinner
external input and noise marking feeds that junction from below. The single
groove bends between the filter clamps, straightens through loudness / VCA,
and ends in the output ball seat. The dashed feedback return runs from the
feedback knob back toward external input. The filter and loudness envelopes
sit below the stages they modulate. The performance bank and voicing strip
sit outside the audio path.

The ball is fixed, and the heroes use representative control states. The
painted beech front is a single slab. The angled view exposes the skirt,
fluted sidewalls, recessed knob crowns and their contact shadows. The front
view carries the legibility check. Full control-state rendering and runtime
integration are outside this Stage 1 handoff.

## Round 2 review

Round 2 updates the Stage 1 concept on this branch from the round 1 review
commit `746bf19e7bae37dab74db8c12c4602fd92348ffa`. Its new images are under
`/home/idlewile/plugin-ui-renders/ca-72/marble-run/concept/round-2/`.
The files are `layout-proof.svg`, `layout-proof.png`, `layout-default.png`,
`hero.png` (3840 × 1810), `hero-angled.png` (3840 × 2440), and the packed
`marble-run.blend`. Use the same rebuild commands with this output directory.

| Defect | Round 2 change |
| --- | --- |
| 01 | Darker, low-specular vermilion enamel and a warmer paint mix under the shared AgX rig. |
| 02 | Rockers have two sloped treads, hinge pins, a deep well, and a contrasting mark on the depressed end. The stepped VOICES caps show pressed and released heights side by side. |
| 03 | Open-pore grain, ray flecks, irregular paint loss at the cabinet edges, and local rub marks around fasteners and frequently used knobs. |
| 04 | Strip labels moved further from the hardware to clear its projected footprint in the angled view. |
| 05 | Later lane bends, wider lane spacing, rearranged mixer controls and a raised FILTER caption in the layout. |
| 06 | Larger Adventor footage legends, wider legend hit regions, and larger maker and percent text. |
| 07 | More balanced left and right lighting on the ivory slab. |
| 08 | Deeper recessed knob crowns with witness marks inside the recess. |
| 09 | Milled pocket in the beech with the cobalt shoulders nearly flush to the painted face. |
| 10 | Larger, dark percent labels in both heroes and both layout proofs. |
| 11 | A–440 moved to the left performance bank. |

The panel is 108 layout units taller to provide clearance for the larger
detent legends and the voice strip captions. The default-width proof remains
1380 px wide. The signal flow and source scope described above still apply.
Completeness remains 59 entries and 90 hit areas, with zero missing, duplicate,
or unmapped. The full rerun is in `round-2/completeness.txt`.

The closest of the three oscillator ENABLE frames or captions is 28.9 layout
units from the routed pocket. The footage text has approximately 9 px of cap
height in the 1380 px proof. Projecting the strip part and caption bounds along
the angled panel's local vertical gives clearance for VOICES, REAL-TIME
CAPACITY, ANALOG and SPREAD. Both heroes use the same studio and AgX settings.
