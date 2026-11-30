# Idle Foundry Forge

44. **Idle Foundry Forge** ★(2: N G). Sand-cast black iron, milled steel plates, heat-blued levers, a forge-ember glow. **Flow:** cast troughs glow along the path and brighten from dark iron to polished at the output. **Best:** CA-72. The studio's own name.

## Launch brief (§9)

- **Plugin** `idlefoundry/ca-72`. **Mode** themed. **Theme** Idle Foundry Forge, an original treatment.
- **Scope** all surfaces. **Target** preview. **Branch** `ui3d/ca-72/themed-idle-foundry-forge`, based on `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`.
- **Done when** the skill's §1 requirements hold, including two independent critic passes. Verify §1, §4 and §6 before calling the theme finished.
- **Current assignment** CPU-only source and drawing evidence on Legion under group lease `f1a8664c85`. Freeze and publish the theme branch fast-forward and give the packet to the orchestrator. Native checks and any critic launch depend on the next assignment. Keep the supplied lease for coordinator release.
- **Ask first** before pushing to main, opening or merging a PR, tagging, releasing, signing or deleting any pre-existing files. Never run `scripts/validate.sh`.
- **Style** reuse the stock panel crate, plugin-owned drawing and interaction, plugin-kit and the panel-3d rig. Require completeness coverage and preserve existing behaviour.
- **Shared machine** check load, keep builds modest and run one GPU batch at a time when authorized. Keep scratch and output outside the worktree and disable Python bytecode writes.
- **Report** follow §8 and distinguish CPU evidence from native checks and critic verdicts.

## Material and typography

A low, wide sand casting surrounds dark knife-cut engraving and recessed steel beds. Slight graphite grain rests in the iron rather than interfering with captions. Milled surfaces show shallow directional marks, a soft broad upper-left catch and a thin bright cut edge. The progression is graphite `#1e2021`, smut-black `#101214`, mill slate `#41484c` and polished steel `#969fa2`. Heat-blue `#426784` and oxide violet `#42435c` belong on the working levers. The recessed trough fades from banked copper `#82422e` to ember `#ea8951` and a warm polished lip `#ffd4aa` at output. Lettering uses the stock compact legend face with warm ivory `#f0e1cb`, and the source amber dot matrix and seven-segment glyphs for their existing display roles. The source QUALITY art and inactive fixtures retain their identifying treatment.

## Layout and assumptions

```
OSC 1–3 ─┐
NOISE ───┼─► MIXER ──► LADDER FILTER ──► VCA ──► SUM / MAIN OUT ──► optional standalone FX
EXT ─────┘                 │              │
                         contour       loudness contour
           EXT PREAMP ◄── per-voice feedback tap (separate return)
```

Keep stock control positions and input geometry at the concept stage. The original cast runner ties stage headings together around the stock mixer and filter groups, with the lower direction change in the amplifier block. A-440 joins at the VCA. Tuning and modulation sit outside the main runner. The iron-to-polished progression is engraved into that route and does not represent a live meter. Power, overload, QUALITY, keys, cables and displays have separate state layers. A single upper-left studio direction governs all plates and part drawings. Use stock proportions for 1380 default and 860 minimum widths, along with direct 3840-wide witnesses.

Scope includes the upper instrument and conditional controls, both rails and folded panel, GLOBAL and wheels, KEYS and octave controls, LFO, MACRO, EXP, ARP, standalone FX, preset browser and MIDI, settings and contextual menus, standalone corner and Audio & MIDI, notices and first-use ULTRA. See the [surface audit](surfaces.md) and [craft sources](references.md).
