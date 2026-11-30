# Marble Run concept revision 3

The independent round-two review passed 13 of its 18 checklist items and failed the
text item. Four runtime items were outside the concept gate. This revision addresses the
two major print collisions on top of the round-two concept at
`2183926fd4c6361ff52cb94529f2e562519366e6`.

| Review finding | Revision | Evidence |
| --- | --- | --- |
| R2-D01 | Moved the TIMED and MOD controls down to clear the RANGE and WAVEFORM lettering. Moved the nearby FREQUENCY captions below their knob silhouettes. | `crop-oscillator.png`, both heroes and both caption gap tables |
| R2-D02 | Moved the NOISE TYPE rocker up and the EXT LEVEL knob left. The level captions are spaced and use the same size. Raised the two inlet legends while keeping the cobalt input tracks aligned with their switches. | `crop-mixer.png`, both heroes, and the room measured against tick, bezel and track masks |
| R2-D03 | The decorative cup reads OUT, and the switch keeps MAIN OUT. | `crop-output.png` |
| R2-D04 | The POWER and velocity lenses use richer amber and lower peak drive. All four lens exposures remain separately measured. | POWER and velocity state pairs and the render audit |
| R2-D05 | The octave buttons have larger, optically centered signs. | `crop-rail-and-range.png` |
| R2-D06 | Same-rig oblique physical travel studies remain part of the concept. Runtime pressed sprites from the face-on camera are part of the full preview. | The white/black key, rocker and pushbutton pairs |
| R2-D07 | NOISE TYPE, NOISE LEVEL and EXT LEVEL share one font scale. NOISE IN and EXT IN match one another and use the cobalt path legend treatment. | `crop-mixer.png` |
| R2-D08 | The letter audit uses isolated glyph ink rasterized in the source font, each mesh's evaluated front silhouette (including bevels), and the tick and track footprints. The actual hero's dark ink must also be visible at the predicted positions. The CPU preflight reproduces the round-two failure. | `front-silhouettes.json`, `caption-clearance-render-*.tsv`, `round-2-regression-audit.log` |

The latest live replay retains 449 canonical placements, 155 mapped host parameters and
310 other controls. The bounds of moved hit targets retain their original widths and heights.
See `canonical-diff.log` for the affected upper control IDs. Display artwork, the studio lighting
rig, sightlines, keyboard geometry, and the source-to-output route carry forward from round two.

The evaluated 4K bezel gaps are 12 px for OSC 2 RANGE and WAVEFORM, and 17 px and 19 px
for OSC 3 RANGE and WAVEFORM, respectively. The five checked mixer labels have at least
11 px of separation at 4K. All 69 upper ink groups pass at native 4K and at the separately
rendered 1380 px width. The margin table caps reported clearances at the local search radius.
The replay records local ink contrast against the surrounding enclosure and retains separate
display centering, scene-difference, and mechanical-state checks.
