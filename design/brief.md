# Solarpunk Glasshouse

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Solarpunk Glasshouse; exact source entry below. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-solarpunk-glasshouse` from `origin/main` (worktree).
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

Pinned base: `a561a27e135c699823a4360534b3fca5af26348a`. Scope of this handoff: CPU-light source and vector proofs on Legion.

## Canonical theme entry

46. **Solarpunk Glasshouse** ★(2: N S). Terracotta and sage biopolymer, glass channels, copper root traces, conservatory sun. **Flow:** copper roots grow from the oscillator nodes to an output bloom. **Best:** Highstead, or IF-20 with vine cables.

## Concept

A conservatory instrument with a single matte terracotta shell and sage molded fittings. Flush blue-green glass in the routing band exposes a copper trace. Warm daylight grazes the upper left across the whole instrument. Use terracotta `#9D5947`, sage `#779181`, dark glass `#183F3C`, copper `#DCAB74` and pale legend ink `#FCEDD5`. Envisage high-roughness fiber-filled biopolymer, dark gasket-free recesses, and polished highlights confined to glass and the copper edges. The principal control shapes are folded seed caps, narrow leaf rockers and inset glass apertures.

Preserve the existing dot-matrix and seven-segment glyph geometry. Surface geometry and layout may change visually within the source hit zones. Place the audio trace along its own band across the upper panel.

```
Osc 1 / Osc 2 / Osc 3 ─┐
Noise / External Input ─┴→ Mixer → Ladder Filter → VCA → Output
```

Place the output bloom at the end of the copper trace. Keep performance, tuning and modulation graphics distinct from this audio route. Keep the stock layout as the starting point for interaction geometry. Plan the standalone and editor as views of the same panel, with state proof for overlays and their conditional fixtures. See [surface inventory](surfaces.md) and [references](references.md).
