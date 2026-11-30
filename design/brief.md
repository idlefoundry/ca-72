# CA-72 Kowloon Street-Deck

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Kowloon Street-Deck; exact source entry below. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-kowloon-street-deck` from `origin/main` (worktree).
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

> 31. **Kowloon Street-Deck** (N). Smoked polycarbonate over a black PCB with gold traces, magenta and cyan LEDs, wet neon. **Flow:** thick gold bus traces with LED chevrons. **Best:** IF-20.

## Interpretation for CA-72

An original theme on CA-72's upper face and lower bay. Keep the default and compact
proportions and existing target sizes. Layer a smoked polycarbonate face (#222832) over
a black solder-mask PCB (#101318). Use brushed gold bus traces (#cfa65b) with cyan
(#5eeef0) direction lenses and restrained magenta (#ee589a) light at the edges. Keep
control tops dark satin, the lettering warm ivory (#f3e7d0), and the reflections on
the glass shallow and localized. Captions use plain function names. The source dot
matrix, seven-segment readouts and other shipped control symbols stay.

```text
OSC 1 / 2 / 3 ──┐
NOISE ───────────┼──► MIXER ──► FILTER ──► LOUDNESS VCA ──► OUTPUT
EXT IN ──────────┘
```

The upper section carries the audio bus. Controllers and performance functions sit
outside it. Feedback, tuning tone and hosted effects follow CA-72's actual circuit
and host routing. Keep the lower rail and pages for performance and configuration.

Include the upper panel, quality/ULTRA and power, full and compact preset rail,
GLOBAL, KEYS, LFO, MACRO, EXP, ARP, FX, preset drawer, editor menus and overlays,
standalone Audio & MIDI, its submenus, and conditional or dormant fixtures.
The assigned first stage is source and vector evidence on Legion. The orchestrator
owns the native concept render and independent review.

## Primary references

- The Nam Wah archive identifies the January 1971 Chatham Road South photograph. The
  catalogue identifies the print and points to on-site access. Use it for location
  and period. [Nam Wah archive, M+](https://www.mplus.org.hk/en/collection/archives/photographs-neon-signs-hong-kong-ca13-4/) · [CA13/4/43, M+](https://www.mplus.org.hk/en/collection/objects/photograph-neon-sign-for-tai-fun-lau-restaurant-on-chatham-road-south-kowloon-hong-kong-ca13-4-43/)
- M+ documents neon light over zinc, steel and paint in its account of collecting
  Sammy's Kitchen. Use the physical separation of a light stroke and its backing.
  [Collecting Neon Signs from Hong Kong’s Streets, M+](https://www.mplus.org.hk/en/magazine/collecting-neon-signs-from-hong-kongs-streets/)
- The conservation gallery documents the neon work of Kai Kee and Sammy's Kitchen
  and treats typography and engineering as separate parts of the craft. Use
  that separation for original directional strokes and plain instrumentation
  captions. [Conserving Neon Culture, M+](https://www.mplus.org.hk/en/exhibitions/conserving-neon-culture/)
