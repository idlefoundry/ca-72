> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Kingston Dub Desk, dark laminate and faded aluminium in low studio light.
> Original theme. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-kingston-dub-desk` from `origin/main` (worktree).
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

26. **Kingston Dub Desk** (S). Dark laminate, faded aluminium, moss and ochre caps, transfer lettering, low studio light. **Flow:** channel-strip sections, with the external signal processor as its own strip. **Best:** IF-20.

# Drawing direction

A low-lit working desk, with five source strips on the left, a combined contour and filter strip, then loudness and output. The laminate case is dark umber-black `#292823`. Flush inserts are faded grey-olive aluminium `#716d57`, with moss `#626943` caps for level and ochre `#b18043` for filter, feedback and return. Transfer lettering uses warm `#ece0bf` ink. Use the bundled URW Gothic Demi for panel transfers and retain the original dot matrix and seven-segment display glyphs.

```text
OSC 1 / OSC 2 / OSC 3 / NOISE — each via its level and on switch
                                   ↓
     Host external input ──→ EXTERNAL INPUT ──→ MIXER BUS → FILTER → LOUDNESS VCA → MAIN OUTPUT
                                   ↑               ↑                          │        │
                                   └──── voice FEEDBACK (pre MAIN OUTPUT) ───┘        └─→ Host
                                   filter contour → cutoff      loudness contour → VCA     or standalone FX → device
```

The external strip contains the actual R9 input level, SW10 channel switch, preamp overload lamp and feedback amount. No auxiliary sends or decorative jacks are added. A-440 joins at the voice output stage. Performance settings, rail and lower bay are visually separate from the audio bus. The scope includes the compact host and standalone views, standalone header and Audio & MIDI device settings, the preset and FX drawers, the performance and modulation pages, context menus and notices. See [surface inventory](surfaces.md) and [research notes](references.md).

The default opening proof uses the source fallback width of 1380 logical pixels. The compact view closes the bay and uses the same upper geometry. The 860 px minimum is a secondary check. This stage freezes a vector elevation and a source-derived manifest on Omarchy under the shared light lease. Native Cycles work, live replay and independent verdicts follow the orchestrator's assignment.
