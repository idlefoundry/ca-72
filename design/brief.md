# CA-72 Orbital Module

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Orbital Module, an original spacecraft instrument with warm white insulation and individually serviceable controls in hard directional daylight. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-orbital-module` from `origin/main` (worktree).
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

## Canonical theme

27. **Orbital Module** (O). Off-white beta cloth, Velcro, handrails, Kapton labels, checklists, harsh sunlight. **Flow:** a numbered procedure strip, and cables routed through clips. **Best:** IF-20.

## Direction

Begin with a quilted removable beta-cloth perimeter in warm white (#e8e3d6). The instrument itself is a satin off-white deck (#d6d0c1) with a graphite phenolic grip (#242a29), muted amber polyimide-backed labels (#c38a42), charcoal lettering (#242a29), hard-anodized handrails (#849090), and slate hook-and-loop fasteners (#4b5555). Use compact URW Gothic legends from the repository. Preserve the existing dot-matrix and seven-segment glyphs in every source-backed readout.

```text
01 OSCILLATORS + NOISE + EXTERNAL INPUT
                ↓
02 MIXER → 03 LADDER FILTER → 04 VCA / LOUDNESS → 05 OUTPUT / FX
        ↑                         │
        └────── FEEDBACK ────────┘
```

Place modulation and contours beneath their destinations. Keep tuning, glide, presets and playing controls on separate sections. Treat the clips as restraints for a fixed harness along the cabinet rim and the numbered routes as printed traces. CA-72 has no interactive panel patch cables. The source drawing will refine the feedback takeoff and output ordering from the signal code.

## Scope and assumptions

Upper instrument, preset rail, GLOBAL, KEYS, LFO, MACRO, EXP, ARP, preset browser, settings (including standalone Audio & MIDI), power, quality, FX rack, menus, overlays, warnings and source-supported modal states. Preserve existing interaction reach across the regular and compact layouts. The preliminary stage is CPU-only on Omarchy under the shared lease. Native render, live replay and concept critic require the orchestrator's next assignment.

## Mood references

- NASA's EVA photo collection for handrail clearance, standoffs and hard shadows. [Walking in Space](https://www.nasa.gov/gallery/walking-in-space/)
- Apollo cue card fastening for the checklist and removable text cards. [Apollo Lunar Surface Journal, Velcro](https://www.nasa.gov/wp-content/uploads/static/history/alsj/WOTM/WOTM-Velcro.html)
- Apollo glove checklist photographs for label organization. [Apollo 11 Image Library](https://nasa.gov/wp-content/uploads/static/history/alsj/a11/images11.html)
- Cassini blanket fabrication for layering at the blanket edge and amber film. [NASA Science, Onboard Systems](https://science.nasa.gov/learn/basics-of-space-flight/chapter11-4/)
