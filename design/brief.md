# Grid Mimic Board

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Grid Mimic Board; exact source entry below. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-grid-mimic-board` from `origin/main` (worktree).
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

21. **Grid Mimic Board** (O; O's #1 pick). A sea-green enamelled power-station board with painted bus bars, ammeters and semaphore indicators. **Flow:** the panel is the signal diagram, and controls sit on the live lines. **Best:** IF-20 or CA-72.

## Current assignment

CPU-light source and drawing pass on Omarchy under shared lease `1ceba5e397`. Use read-only inventories. No builds, native renders, GPU/UI jobs or critic threads during this pass. Hand the draft and exact-commit evidence to the orchestrator. The later concept freeze requires inspection of the actual 4K render and its default-size counterpart, all physical parts (including released/depressed keys), and an independent critic verdict before full build.

## Draft design

See [construction and signal flow](materials.md), [reference objects](references.md), [all editor surfaces](surfaces.md), and [verification and replay](evidence-index.md).
