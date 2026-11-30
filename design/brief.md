# Bubble-Era Tokyo Hi-Fi

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Bubble-Era Tokyo Hi-Fi; exact source entry below. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-bubble-era-tokyo-hi-fi` from `origin/main` (worktree).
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

## Canonical entry

19. **Bubble-Era Tokyo Hi-Fi** (N). Titanium and graphite, diamond-cut knob edges, green and amber VFD readouts, Eurostile type. **Flow:** VFD trace bars sweep into a glowing central filter bay. **Best:** CA-72.

## Concept direction

A wide late-1980s titanium-colored control deck with flush graphite wells, warm machined flashes, and a quiet smoked signal lens. Three oscillators read as separate rows above a lower performance band. Five switched inputs meet at a common collector and the green segmented route opens out at a centered filter window. Amber is reserved for the existing numeric and text displays and applicable status lights. This is an original theme with no base variation.

Palette and fabrication are in [materials.md](materials.md), period references in [references.md](references.md), and all in-scope surfaces in [surfaces.md](surfaces.md). Eurostile is intended for fixed stage headings and legends. The draft uses the bundled URW Gothic Demi for measurable captions until a licensed Eurostile face is available. Amber dot matrix and seven-segment displays keep the source glyph geometry.

```text
OSC 1 · OSC 2 · OSC 3 ─┐
NOISE ──────────────────┼→ MIXER → FILTER → VCA → MAIN VOLUME / OUTPUT → standalone FX → OUT
EXT INPUT → PREAMP ─────┘                    ↑   └→ FEEDBACK → EXT INPUT
                                         A-440
```

The default proof uses the source’s 1380 logical pixel width, including at the compact height. Separate proofs cover the 860-pixel minimum. Lower page coordinates stay source-aligned where this preserves keyboard, page or drawer behavior. Complete build and independent review are separate stages.
