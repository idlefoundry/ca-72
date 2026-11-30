# CA-72 Bathysphere

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Bathysphere, an original deep-sea instrument with riveted bronze, marine yellow and phosphor glass. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-bathysphere` from `origin/main` (worktree).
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

30. **Bathysphere** ★(3: S O N). Riveted bronze and marine yellow, verdigris, porthole gauges, phosphor sonar, water beads. **Flow:** copper capillaries feed twin HP/LP pressure gauges. **Best:** IF-20 (S suggests Highstead with a single filter station).

## Layout and materials

```
OSC 1–3 / NOISE → MIXER ← EXT / internal feedback source
                     ↓
              FILTER → LOUDNESS → FX → OUTPUT
```

Copper capillaries follow the CA-72 route. Use a single pressure station around the existing filter controls, with its source filter-response choices. Use the second porthole form at loudness or around existing telemetry. The porthole styling adds no independent pressure gauge, filter, meter or jack. Keep performance controls away from the audio trace. Preserve the shipped QUALITY opening, plated mechanisms, amber lamp and related art.

Use a dark satin bronze hull (#50392B), oxidized recesses (#263D36), marine-yellow enamel bands (#DAB34B), satin copper tubing (#CF8F5D), ivory engraving (#F0E6CE), and dark green instrument glass (#101E1B). Limit sharp specular highlights to glass, water beads and polished fastener edges. Apply stippled verdigris around seams and rivets, with clear areas under captions. Retain source dot-matrix and seven-segment glyphs wherever used. Use compact engraved capitals for new section legends. Reserve phosphor texture for existing instrument windows and retain the source live indicator colors.

## Scope and execution

Upper, rail, full and compact views, GLOBAL, KEYS, LFO, MACRO, EXP and ARP, presets and FX drawers, settings and subordinate menus, entry and informational overlays, standalone corner and Preferences, and the source-visible fixtures and their conditional states. The source inventory will refine this list. This is a preview branch. Use the shipped arrangement as the initial scale and hit-target baseline. Draw and replay on Legion before the orchestrator assigns native render work. The orchestrator starts the critic and assigns the next stage.

## Mood references

- Thick circular viewport glass and mottled hull surface. [WCS Bathysphere](https://blog.wcs.org/photo/2020/09/03/beebes-bathysphere-new-york-aquarium/)
- Hull and hatch proportions, historic expedition photograph. [WCS archive selection](https://newsroom.wcs.org/News-Releases/articleType/ArticleView/articleId/8029/WCS-is-Awarded-40k-Grant-the-National-Endowment-for-the-Humanities-for-Planning-of-New-Archive-Space.aspx)
- Yellow equipment against dark housings in the vehicle cutaway. [WHOI Alvin cutaway](https://www.whoi.edu/cms/files/OceanusV48N2_AlvinInterior_74006.pdf)
- Clean glass edge geometry and the retained rim. [WHOI viewport maintenance](https://alvinverification.whoi.edu/category/viewports/)
