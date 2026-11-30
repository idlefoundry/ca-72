# Board-Form Concrete launch brief

## Canonical entry

42. **Board-Form Concrete** ★(3: S O G). Board-formed concrete, cast-iron or steel knobs, overcast light through one slit. **Flow:** stepped terraces or cast recesses with light joining them in order. **Best:** CA-72 terraces (O, S) or Highstead recesses (G).

## §9 assignment

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Board-Form Concrete, overcast light on a stepped concrete casting. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-board-form-concrete` from `origin/main` (worktree).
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

The first assignment is the CPU-light source and drawing stage on Legion, under group lease
`f1a8664c85`. The pinned base is `a561a27e135c699823a4360534b3fca5af26348a`.
Verify the separate stock-453 checksum manifest. Freeze vector witnesses and exact-commit source
replay off-tree. The orchestrator owns the next assignment and both independent review launches.
Cargo, Blender, GPU and native windows are deferred to later assignments.
