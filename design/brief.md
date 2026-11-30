# Luthier’s Soundboard

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Luthier's Soundboard, warm bench sunlight on a freshly fitted acoustic instrument (original theme). **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-luthiers-soundboard` from `origin/main` (worktree).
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

38. **Luthier's Soundboard** ★(2: N O). Bookmatched spruce and flamed maple, ebony peg knobs, purfling inlay, an f-hole, bench sunlight. **Flow:** purfling lines follow the grain to a tailpiece output. **Best:** CA-72.

## Concept assignment

The pinned origin/main base is a561a27e135c699823a4360534b3fca5af26348a. The Legion assignment covers source audit and CPU vector drawings at default, compact and 3840 widths. The orchestrator owns the concept critic and authorizes the next stage.

Use bookmatched golden spruce (#ecc992), flamed maple rails (#965a31), satin ebony (#241b18), dark and pale purfling (#4d3022 and #f7dcab), ink (#2b1912), and stock amber display glyphs on smoked glass. Keep engraved legends plain and preserve the stock dot-matrix and seven-segment glyphs. The tailpiece collects the audio trace and the f-hole marks the filter on a reserved patch of spruce. The concept keeps the stock control centres and footprint so its replacement artwork can inherit the existing hit paths.

`Oscillator 1–3 + noise + external/feedback → mixer → ladder filter → loudness amplifier → output controls → tailpiece`

Upper instrument and toolbar, GLOBAL wheels and settings, KEYS, LFO, MACRO, EXP, ARP, FX, preset browser, standalone Audio & MIDI and tempo, and source-owned overlays and conditional states are in scope. Small parts reuse the shared orthographic rig and geometry proposals.
