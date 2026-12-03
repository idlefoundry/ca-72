# CA-72 Ligne Claire Explorer · Stage 1, round 3

Review source `31937a83e7b2a71250b697f576a688eef5007783` on `ui3d/ca-72/themed-ligne-claire-explorer-moebius-school-rework`.
This revision uses the round-2 editor tree at `7f8ffe37`. The critic confirmed that the subsequent preset-name fix left the control and parameter definitions unchanged.

## Review evidence

- [Upper front at native width](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/front-4k.png), [angled hero](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/hero-angled.png), [layout proof](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/layout-proof.png) and [packed scene](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/concept.blend).
- [KEYS](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/keys.png), [GLOBAL](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/global.png), [LFO](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/lfo.png), [ARP](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/arp.png), [MACRO](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/macro.png), [EXP](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/exp.png), [FX](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/fx.png), [presets](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/presets.png), [settings](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/settings.png) and [Audio & MIDI](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/pages/standalone_settings.png).
- [Mechanical and lamp states](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/states.png), [performance travel and velocity states](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/states-motion.png), and [secondary layout proofs](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/proofs).
- [Front keyboard crop](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/keybed.png), [cap lettering](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/rail.png), [performance legends](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/performance.png), [quality places](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/quality.png), [header artwork](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/header.png), and [lamp comparison](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/details/lamps.png).

The ten page images are 3840 × 3034. The taller frame accommodates the existing 1958-pixel upper and the enlarged lower bay at the same scale. Each page was rendered as an assembled instrument in Cycles under the shared rig. After calibrating the lamps, I refreshed only the three shared indicator regions from the matching native upper render. Opaque face sheets use the same limestone enamel. Transient overlays remain flat concept proofs. The lab share was unmounted, so the artifacts are in the existing local render tree.

## Round 2 corrections

| Defect | Change |
| --- | --- |
| R2-D01 | Recessed the keyboard in a dark well with cheek blocks and a front rail. The 44 keys retain their source spacing and notched outlines. White keys have an overhanging lip and gap shadows. Tall, near-black satin keys have visible shoulder and front chamfers. The states sheet retains hinge travel. |
| R2-D02 | Dark lenses are smoked glass. A radial shader adds scene-linear amber emission through low, mid and peak states, with a nearly white core and a restrained glare halo. The upper OVERLOAD is dark in the idle patch. |
| R2-D03 | Measured real glyph bounds, fit each row at a common size with at least 12% side padding, and centered the resulting ink. The rail now gives more room to its caps, and ARP and GLOBAL have deeper, chamfered caps. |
| R2-D04 | Restored VELOCITY, LOW / LAST / HIGH, GLIDE / DECAY / RETRIGGER ON and QUALITY ULTRA / HI / LO. Re-spaced the two switch rows. |
| R2-D05 | Composed all ten pages under the upper face and rail at native width. Added voice and stereo banks, framed ARP and FX blocks, four routed LFO lanes, six macro lanes, expression routing and a library area. Interactive page targets retain at least the source width and height at equal scale, except the standalone dialog study, which shows mutually exclusive chooser controls alongside device rows. Its exact stock targets remain in the inventory. |
| R2-D06 | Replaced the badge caption with REVERSE and left space below the badge. |
| R2-D07 | Replaced the isolated strokes with layered ochre and coral mesa fills, dark contours and a cerulean disk. |

## Verification

```sh
cargo test -j 4 -p ca72-plugin --test panel_3d_inventory -- --nocapture
```

The test walks 117 canonical panel controls and maps 155 visible parameters plus 317 non-parameter placements. The manifest contains 456 unique placements, with zero missing, duplicate, extra or unmapped. The packed scene audit counts 456 named objects and 44 closed key meshes with outward normals. The cap audit centers 105 measured face labels. See [lamp measurements](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/lamp-measurements.txt), [packed scene check](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/scene-check.txt), [source test output](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/completeness.txt), [primary Cycles log](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/cycles-primary.log) and [page Cycles log](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-3/cycles-pages.log).

The main routing remains oscillator / noise / sidechain → mixer → filter → loudness amp → output, with the dashed phones return to external input. The modulation bays show the local flow from scopes and macro pots to their modulation outputs. The FX arrows run downstream of the synth output.

## Round 3 critic Major: loudness ATTACK scale

The round-3 critic failed `e6f91645` on one Major: the LOUDNESS CONTOUR ATTACK scale ran `.2` and `.01` into the jigsaw divider with the filter plate, and the time-scale numerals on both contours touched their own ticks.

- Time-scale numerals are now placed from URW Gothic Demi ink boxes at the rendered size (`layout.scale_anchor`), clear of the tick by 1.3 units of paper. The stock 0–10 scales are unchanged.
- The loudness knobs moved to x = 1126 / 1208 / 1280, and the amplifier/output join moved from 1310 to 1318 so SUSTAIN keeps its margin. The contour rule now starts at 1116, off the filter plate's tab, and the ADSR legend is centred on the widened plate.
- `design/concept/clearance.py` measures every printed scale numeral against ticks, plate edges and other lettering. The old layout fails 26 checks; this one passes all of them. Run `uv run --no-project --with pytest --with pillow pytest design/concept` (17 tests).
- Renders (RTX 4080, OptiX): `/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-4/front-4k.png` and `pages/keys.png`, with the pre-fix baseline in `round-3-baseline-e6f91645/`.
