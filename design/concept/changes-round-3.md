# CA-72 Pneumatic Works concept · round three

Themed preview for all CA-72 surfaces. The exact review commit is recorded in
`concept-commit.txt`. The independent round-two review was a FAIL with two major and nine
minor findings. The round-three evidence is in `~/plugin-ui-renders/ca-72/pneumatic-works/concept-3`
on Omarchy. The previous two freezes retain their original checksums.

## Changes from the independent review

| Finding | Change and evidence |
| --- | --- |
| 01 · Mixer 8s | Separated the four ON seats from the mixer numerals, retained a stagger between adjacent scales, and adjusted the neighboring Feedback dial. The VOLUME heading is centered across the pot column. See the mixer crop, the 1380 px KEYS proof and the exact ON-seat versus native scale mask check. |
| 02a · Mod Mix | Routed the braid through the open lower-right side of the Mod Mix scale to OSC MOD. Paired M feedthroughs carry the second branch behind the casting to FILTER MOD. The source NOISE legend and the panel lip stay clear. |
| 02b · Filter contour | Moved the braid into the clear strip beside the filter envelope and terminated it below and to the right of Amount of Contour. This is the contour injection at the filter control node. |
| 02c · Velocity | Used paired V feedthroughs in the open area above the velocity jack and below the left side of Cutoff. The wire enters the filter area at the assigned target. The keyboard rail and Pitch and Mod wheels stay clear. See `plates/wheels.png` and `default/wheels.png`. |
| 03 · Brass | Moved the alloy toward yellow and reduced the center polish on the turned finish under the same studio rig. For variations, `pw.brass.satin` uses `#ae904d`, metallic 1.0, roughness 0.42 and anisotropy 0.30. `pw.brass.satin.turned` keeps that alloy and adds radial machining with a 0.41 center roughness. |
| 04 · Headings | Aligned ON with VOLUME, separated MODE and POLES from ATTACK and DECAY, and centered FILTER CONTOUR across the contour controls. Compare the mixer and filter crops and default KEYS proof. |
| 05 · Independent MACRO | KEYS remains lit with MACRO open. See `default/macro.png`. |
| 06 · Active rail indicator | Increased the visible height and contrast at 1380 px. The released, selected, hover and physical held proofs use the same rail. See `default/rail-states.png` and `rail-held.png`. |
| 07 · Audio & MIDI read-only text | Added two fixtures through the shipped dialog renderer to show real-time warning detail and remedy, both alone and alongside an issue. The clock note moves below them. Source SVG text and baselines are recorded in `checks/dialog-read-only.tsv`. The issue stays at status +67 in source. The warning detail moves to +101 when an issue occupies +67. These are display states of the same modal. |
| 08 · Earlier source extraction | The round-two shared Audio & MIDI geometry stays in place. Its previously reported footer caption alignment is a scope decision for Nolan before any merge. The round-three dialog addition is test-only. |
| 09 · Context and PANIC | Anchored Waveform, Glide and Pitch to their originating source hits, removed example captions from the wheel legends, and rendered released and held PANIC cap positions under the same camera. See `default/parameter-menu.png`, `default/standalone.png` and `travel-standalone.png`. Other contextual plates remain representative. |
| Additional audit · First-use ULTRA | Added `notices.ultra_notice_dismiss`, a non-parameter action on the Notices surface. The expanded hit is `[0, 0, 3108, 1775]`. The compact viewport clips it at `y = 1041`. A press outside the visible note still consumes the click, persists `Change::NoteRead` and leaves the underlying control untouched. The runtime test covers both view heights and reads the recorded setting from disk. Source note art supplies both text variants for the shown expanded and compact proofs, with a dismissed proof at the same ULTRA state. The checker rejects either an omitted action or a narrowed hit. |

## Verification

The first-use ULTRA coverage adds one placement to the previously verified source census.
The checked-in theme and separate stock export each report 453 placements, 155 mapped host
parameters, 314 non-parameter placements, and zero missing, duplicate, extra or unmapped.
The three hidden parameters are recorded with reasons in the manifest. The empty file
fails with every source placement missing. The source replay is in [replay.md](replay.md).
The panel suite passed 129 tests with nine ignored. All seven standalone settings tests,
both focused ULTRA tests, and all three inventory tests passed. The exact theme pack loaded
and the three Clippy checks passed with warnings denied.

The native OptiX masks include physical hardware and ink, and the alpha audit adds the
shipped dial glyphs, source hit rectangles, front-panel borders, keyboard rail and applicable
overlay foregrounds. It treats every nonzero alpha pixel as occupied and repeats the comparison
at 1380 px after filtering. A view whose foreground covers a run omits that complete connection
while the foreground is present. The transparent ink check measures both heroes against their
respective native backgrounds.

The audio pipe connects the oscillator bank, Noise and External Input to the mixer, FILTER,
AMPLIFIER, voice sum/spread and MAIN OUTPUT. The feedback return runs to the External Input
preamp. A-440 enters at the amplifier. In standalone, the FX chain follows MAIN OUTPUT.
The braids carry Mod Mix to the oscillator and filter modulation switches, the filter contour
through Amount of Contour, the loudness contour to the amplifier and the illustrated Velocity
assignment to Cutoff. Paired IDs identify the hidden runs under the panel.

## Concept checklist

| §6 | Builder evidence |
| --- | --- |
| 1 · Finish | Native crops show matte iron, grained oiled walnut, metallic satin brass and clear glass. |
| 2 · References | Flanged unions follow the Parsons reference, the narrow seated manometer follows John Davis and Budenberg, and the dark wood and small brass-and-glass highlights follow the chest and Argand references in the brief. |
| 3 · Atlas edges | Deferred to full build. |
| 4 · Legibility | Native and default proofs plus full-alpha clearance for braids and mixer seats. |
| 5 · Lighting | Hosted and standalone rails are rendered from the same camera, materials and light rig. |
| 6 · Dynamic ink | Both heroes have zero changes outside the separate dynamic ink alpha. |
| 7 · Knobs and detents | Native pack center and selector legend checks pass. Runtime motion is a full-build check. |
| 8 · Lamps | POWER and Velocity use a separate linear-light layer. QUALITY uses all three source assets. |
| 9 · States | Physical key and rocker travel, held rail and PANIC, LO range, dialog and notice states have concept proofs. Exhaustive production states are a full-build check. |
| 10 · Type | The source font, scale glyphs and dot/segment artwork are reused. Centering is measured on the rendered rail and glass. |
| 11 · Proportions | Preserved native hit sizes, symmetrical case trim and source keyboard geometry. |
| 12 · Hardware | Modeled flanges, fasteners, bezels and casting structure follow the Pneumatic Works brief. |
| 13 · Native width | Native 3840 px Cycles bases, proof plates and 1380 px replays. |
| 14 · Lower space | Full lower bay retained for each page and compact variant crops at the rail. |
| 15 · Host | Preview target. Real-host integration is outside this concept review. |
| 16 · Performance | Live compositor measurements are deferred to full build. |
| 17 · Signal flow | Follow the bolted audio pipe and the separate modulation connections described above. |
| 18 · Completeness | Live source, exact pack, source hit and proof coverage reports are in the freeze. |

The §1 and §4 concept handoff contains the source comparison, all surface proofs, the native
hardware scene check, and the checks above. Exhaustive per-state atlas, compositor interaction
and live performance evidence belong to the full-build stage after a concept PASS. The
round-three independent verdict is pending.
