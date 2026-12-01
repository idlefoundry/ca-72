# CA-72 Ligne Claire Explorer · Stage 1, round 2

Review source `b12322b1bf3ba0b87475a8a82c1cd597461ccb00` on `ui3d/ca-72/themed-ligne-claire-explorer-moebius-school-rework`. The instrument code comes from GitHub main at `7f8ffe37314b1cc7cffe1be9e624083f54e93d7a`. The local mirror's older main and GitHub's main have unrelated histories. The work branch incorporates the GitHub tree with a merge so the previously published concept commits remain in its history.

## Review evidence

- [Brief](brief.md), [editor surfaces](surfaces.md) and [source census](controls.toml).
- [Upper layout proof](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/layout-proof.png) and [SVG](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/layout-proof.svg). Secondary SVG layouts are under `proofs/`.
- [Hero](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/hero.png), [angled hero](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/hero-angled.png) and [native 3840-pixel front](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/front-4k.png).
- [3D state sheet](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/states.png), [performance travel sheet](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/states-motion.png) and [Blender scene](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/concept.blend). The scene has separate collections for the main assembly, the states, and the secondary views.
- [GLOBAL](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/global.png), [KEYS](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/keys.png), [LFO](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/lfo.png), [MACRO](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/macro.png), [EXP](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/exp.png), [ARP](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/arp.png), [preset browser](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/presets.png), [settings](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/settings.png), [Audio & MIDI](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/standalone_settings.png) and [FX](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/pages/fx.png).
- [Completeness output](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/completeness.txt) and [Cycles log](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/cycles.log) and [packed-scene check](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/scene-check.txt).

- [1:1 material and rocker detail](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/details/rockers-and-enamel.png), [frequency legends](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/details/oscillator-legends.png) and [feedback clearance](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/round-2/details/feedback-legend.png).

## Verification

```sh
cargo test -j 4 -p ca72-plugin --test panel_3d_inventory -- --nocapture
```

The source check sees 117 canonical panel controls and 158 host parameters. The manifest maps 155 visible parameters and 317 non-parameter placements, for 456 placements total. A composite control can bind more than one parameter. The check reports zero missing, duplicate, extra or unmapped placements. Blender independently finds 456 unique named scene roots and 21 closed rocker caps with outward winding. The four existing keyboard geometry tests also pass. The inventory audit builds on the CA-72 Brass Orrery audit and uses the current editor's keyboard shapes and hit order, including every white-key notch.

## Round 1 corrections

| ID | Change |
| --- | --- |
| D01 | All face sheets use one limestone enamel, including the header and rail. The color progression is in the ink and routing. |
| D02 | Rocker caps have an elevated ramp, visible pins, seated wells and raking shadows. The state render shows both positions. Slider caps have raised stems and machined grooves. |
| D03 | Stronger orange peel and mottling, satin breakup, irregular edge damage with exposed steel and a raised lip, and localized handling scuffs. The beveled steel substrate is a distinct physical layer. |
| D04 | Current GitHub editor tree, 117-control source census and secondary views. The packed scene includes the full mapped inventory, including overlays and standalone surfaces. |
| D05 | Removed glyph dilation and switched to the current URW Gothic panel font. The frequency captions are clear of hardware and chips. |
| D06 | Rendered rocker and power positions, four overload levels, power off and on, QUALITY detents and aperture contents, selector detents, octave-button and key travel, slider and wheel motion, connection states, warning, tooltip and the earlier badge reverse. The current editor ships a fixed CA-72 badge. |
| D07 | Moved the feedback leg right and the return line down. The legend has its own clear area below the dial. |
| D08 | The native front camera's width equals the instrument width, yielding a 3840 × 1958 frame. Separate hero cameras retain the backdrop. |
| D09 | Removed PLAY. POWER identifies the switch. |
| D10 | Extended the body plates below the oscillator captions. |
| D11 | Added an original mesa survey and orbital trajectory vignette to the header. |
| D12 | Moved the alternate-badge caption clear of the badge and replaced the earlier fixture census with the current source-anchored audit. |

The audio trace enters the mixer from the oscillators, noise and sidechain. It runs through the ladder filter and loudness amp to the main output. The dashed return brings per-voice phones feedback back to external input. Modulation and contours stay alongside their destinations. The standalone FX chain follows the synth output.

The final images use Cycles CPU because the render host GPU was occupied. Four bare 30 × 30-pixel enamel samples on the native front measure 1.51–1.97 luma standard deviation on an 8-bit scale. The images are concept studies. Mutually exclusive contexts are shown in separate collections, and the states sheet captures representative physical controls and display states. Runtime integration is outside Stage 1.
