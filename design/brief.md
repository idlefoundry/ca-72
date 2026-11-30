## 9. Brief template (for the launcher)

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** <name, mood, base theme if a
> variation>. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-lagos-sign-shop` from `origin/main` (worktree).
> **Done when:** the skill's §1 list is all true, including an independent critic PASS (§12)
> on the concept and on the full build. Before you call it finished, check your work against
> §1, §4 and §6 and say how each was verified.
> **Keep going:** don't stop while an approved next step exists. Make reasonable, reversible
> assumptions and state them. Stop only for a scope change, a real blocker, a decision only
> Nolan can make, or an action on the ask-first list.
> **Ask first before:** pushing to main, opening or merging a PR, tagging, releasing, signing,
> or deleting anything you didn't create. Never run `scripts/validate.sh`.
> **Style:** reuse the existing panel crate, `tools/panel-3d` and `plugin-kit` code, and keep the
> behaviour other code relies on. Add tests only where they catch a regression; the completeness
> test is required. Keep code readable, with no needless abstraction.
> **Shared machine:** check load first, one GPU render batch at a time, modest parallel builds;
> clean up background jobs at the end.
> **Final report:** per §8, readable without your work log.

## Canonical theme entry

37. **Lagos Sign Shop** (S). Gloss-painted steel, hand-lettered ultramarine and tomato-red section bands, daylight. **Flow:** a painted sign band per stage, read in order. **Best:** CA-72.

## Design

Street-facing utility lettering on gloss-painted steel in soft daylight. Use a warm
white ground (#f4e8cc), ultramarine (#233d9f) and tomato red (#b82e26) bands,
charcoal ink (#202a39), satin phenolic knobs, ivory markers and nickel hardware.
Painted title shapes have filled brush strokes with slight baseline variation.
Functional captions use the shipped URW Gothic. Amber dots and seven segments
use the CA-72 and plugin-kit glyphs. Wide white fields keep shadows and hardware
clear of the legends.

```text
Oscillators ───► Mixer ───► Filter ───► Amp ───► Voice sum / Main Out
Noise + Ext ───►   ▲                     │                     └► standalone FX
                   └─ Ext ◄─ Voice feedback
```

The filter and loudness contours sit beside their respective stages. The controller
strip and the global controls sit away from the audio trace. LFO, macro and
expression connections use live overlays. The painted audio arrows are fixed
circuit legends. See [surface audit](surfaces.md) and [references](references.md).

The concept keeps the stock control centres so the proposal can use the existing
CA-72 hit-test order, text positions and scale model. Drawings at 1380 and 860
logical pixels and a direct 3840-pixel raster share one coordinate system.
The LED, knob, rocker, toggle, jack and key studies are front-on vector proposals
for the shared studio rig. Use original stage shapes and the existing CA-72
hardware meshes, Worn QUALITY artwork and the preview compositor in the next stage.
