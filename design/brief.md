# CA-72 Field Green Shortwave

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Field Green Shortwave, an original olive drab instrument in a ripstop-padded carrier, with molded Bakelite controls and green luminous indexes under dim instrument light. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-field-green-shortwave` from `origin/main` (worktree).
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

24. **Field Green Shortwave** ★(2: G S). Olive drab, Bakelite knobs, green luminous indexes, a ripstop-padded case, dim instrument light. **Flow:** screened compartments in path order, with the patch bay as the antenna field. **Best:** IF-20.

CA-72 uses its existing assignable LFO, macro and velocity points as the antenna field. The visual language is a painted signal bus over a single screened metal face. The case has folded corner seams, straight padded rails and a fine reinforced nylon grid. Use the palette below as the material starting points and AgX only in the native rig.

| Material | Drawing color |
|---|---|
| Padded olive ripstop | `#393e29` |
| Olive drab enamel | `#454c34` |
| Recess and screened outlines | `#22271a` |
| Brown-black satin phenolic | `#27221c` |
| Printed bone legends | `#f3edcd` |
| Green index insert and routing stencil | `#bacc83` |
| Smoked display glass | `#222921` |
| Existing amber display family | `#ffc074` |

Legends use condensed instrument caps. Displays keep CA-72's dot-matrix and seven-segment glyphs and amber treatment. Green indexes are material insets. Existing live indicators and selections are compositor layers.

```text
OSC 1/2/3 ─┐
NOISE ─────┼─ MIXER ── FILTER ── LOUDNESS VCA ── FX ── OUTPUT
EXT ───────┘                ↑          ↑
                           CONTOUR    LOUDNESS CONTOUR
OSC 3 + NOISE → MOD MIX / WHEEL → OSC or FILTER when enabled
LOUDNESS OUTPUT → FEEDBACK → EXTERNAL INPUT when enabled
```

The upper bank carries the voice. The lower bay carries playing controls, assignments, voice settings, FX and preset access. The separate routing study shows the assignable antenna points and live cable treatment. Browser and menu wells use the same enamel and print. The hosted and standalone forms share the face and rail. Audio & MIDI and standalone corner actions have dedicated evidence.

## Surfaces

Upper voice and fixtures, toolbar and tabs, expanded and collapsed forms, Wheels and GLOBAL, KEYS, LFO and LFO menus, MACRO, EXP, ARP, FX and its pin controls and browser, preset drawer/list/edit, parameter and routing overlays, MIDI learn and list, settings and submenus, notices and release notes, window grip, standalone corner and standalone Audio & MIDI dialog and choice list. Every lower page and overlay is part of the preview scope.

## Material and mood references

- Dim instrument light and a recessed dial well from the AAF's 1944 operator file, §4-3-1. [AAF Radio Operators' Information File](https://www.radiomanual.info/schemi/Surplus_Handbooks/Radio_operators_information_file_1944.pdf)
- Portable field assembly and separated antenna equipment from the 1966 Navy directory photograph. [NAVSHIPS 0967-420-0013](https://www.navy-radio.com/manuals/94200/94200.1-3-05.pdf)
- Molded phenolic as used on a period radio control. [Smithsonian Bakelite radio knob](https://www.si.edu/object/radio-knob%3Anmah_758)
- Coarser reinforcement grid over a finer nylon ground weave. [FAA Parachute Rigger Handbook, fig. 3-4](https://www.faa.gov/sites/faa.gov/files/regulations_policies/handbooks_manuals/aviation/prh_change1.pdf)

## Assumptions and stage assignment

Use the source's 3108-unit width and check proofs at the 1380-wide reference size, 860-wide minimum and 3840-wide art size. Reserve extra vertical room where captions need it. The first assignment is CPU-light drawings and reproducible source evidence only, on Legion under shared lease `40bc19a6ea`. The orchestrator owns the native concept render handoff and critic dispatch after this pass. The native render host assumption is Omarchy, subject to the next assignment and fleet load. Full build follows the independent concept verdict.
