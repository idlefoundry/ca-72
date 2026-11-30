# CA-72 Classroom Trainer

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Classroom Trainer, an original pale-blue electronics teaching instrument with a screen-printed signal lesson and an evenly lit work surface. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-classroom-trainer` from `origin/main` (worktree).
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

> 25. **Classroom Trainer** ★(2: S N). Pale-blue screen-printed aluminium, schematic symbols, primary-colour jack rings, pictograms, even classroom light. **Flow:** a block diagram printed above the jacks that teaches the first patch. **Best:** IF-20.

No base theme. The CA-72 classroom exercise uses its velocity modulation output and cutoff control. The printed diagram uses squares and arrows, and the source jack appears on GLOBAL. The headphone fixture exists as dormant source art and belongs in a separate study. The panel has a fixed synth signal path. The optional FX chain belongs to the standalone app.

```text
 OSC 1–3 ─┐                              FILTER CONTOUR    LOUDNESS CONTOUR
 NOISE ───┼──► MIXER (Σ) ──────────────────────┼───────────────────┼───────►
 EXT IN ──┘                                  FILTER ──────────── VCA ──► OUTPUT
             ▲
             └──── internal feedback via external-input gain

   FIRST PATCH (GLOBAL): VELOCITY OUT ╌╌► FILTER CUTOFF
                            drag and release, then play with different velocities
```

## Materials and typography

Pale-blue `#BDDDEF` fine satin powder on aluminium with direct matte two-component navy `#142F49` screen ink. Alternate graphics use steel blue `#45657A`, ivory `#F3EBDA` and an uncoated nickel lip `#A6B5B9`. Velocity ring yellow `#E5B43A`, LFO ring blue `#316CB6`, macro ring red `#BE4A46`; source names and boxed arrowheads carry meaning alongside colour. Dark glass `#17242B` with original amber glyph shapes. Compact case, even classroom light and slightly rounded edges. Use the bundled URW Gothic Demi for print, the source dot-matrix for original dot-matrix displays, and the original seven-segment masks for numeric windows. Match both at their original aspect, measuring actual glyph bounds for centring.

References include the original Heath ET-3100 instruction manual (operation drawings and schematic conventions), the Tektronix *Sampling Oscilloscope Circuits* teaching book (functional blocks and waveform pictograms), the Cretec screen-printed aluminium material sample, and U.S. Nameplate's aluminium processes. References supply fabrication and visual grammar. The stage plan, type hierarchy, marks and case geometry are original to this design.

## Surfaces and assignment

Upper face and both sizes of window, rail, GLOBAL with wheels, KEYS with 44 keys, LFO, MACRO overlay, EXP, ARP, standalone FX with browser and pins, preset drawer and its list and edit forms, settings and submenus, MIDI mapping, modulation assignments and parameter menus, startup/update/release/realtime notices, standalone Audio & MIDI and the standalone upper corner, resize grip. Host windows keep the host's own tempo and FX routing.

This assignment is the CPU-light drawing pass on the isolated T3 checkout, under the parent's shared lease `40bc19a6ea`. The native prototype, actual 4K Cycles proof, live completeness test, builds and critic launches are subsequent orchestrator assignments. Reversible defaults are the source 1380 px editor width and 860 px minimum width, screen ink divisions on a shared plate, and source-sized hit targets. A collapsed-window elevation is separate from minimum-width expanded proofs.
