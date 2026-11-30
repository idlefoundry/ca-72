# Clear Shell '99 for CA-72

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Clear Shell '99. A smoked-violet late-1990s voice workstation. A cold, pale
> audio diagram on the recessed inner deck reads through a bright translucent lid. Moulded
> ribs frame the controls, and coloured modulation plugs mark the two ends of a live route.
> Original theme. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-clear-shell-99` from `origin/main` (worktree).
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

20. **Clear Shell '99** (S). Smoked violet translucent polycarbonate, visible ribs, coloured plugs, bright diffuse light. **Flow:** the routing printed on the inner deck stays visible under the cables. **Best:** IF-20.

## Design

A single injection-moulded lid joins a short upper voice deck and a deep lower instrument bay. A row of three oscillator lanes plugs into a common mixer bus. The lid reveals dark mounting bosses and broad ribs at the margins. Matte printing directly on the recessed violet-grey deck gives the captions a stable background. Use jade for the main audio line, amber for state lamps and lilac for modulation. Start with #3E3056 shell, #564B73 inner deck, #B5A0D9 ribs, #F4E8FD print, #F7C46A amber, #A8DBD9 audio. Use graphite-filled nylon on knobs, smoke-coloured polycarbonate at the rim, satin nickel socket barrels and opaque ivory and smoke keycaps. Keep the CA-72's source amber dot-matrix and seven-segment glyphs. Use the source Gothic family for printed captions.

```text
OSC 1 ─┐
OSC 2 ─┼→ MIXER → LADDER → VCA → OUTPUT / FX
OSC 3 ─┤             ↑        ↑
NOISE ─┤      FILTER CONTOUR  LOUDNESS CONTOUR
EXT   ─┘
```

Preserve the stock horizontal scale and support the closed lower bay as well as the source minimum width. Dedicated preview includes the voice deck, rail, wheels, Global, Keys, LFO, Macro, Expression, Arp, FX and pins, preset browser and edit modes, all routing and parameter overlays, Settings and submenus, MIDI mappings, notices, resize, and standalone transport and Audio & MIDI. The shared snapshots supply a comparison set. Source hit precedence decides overlapping states such as keys, layered modal controls and transient menus. A visible modulation cable requires an actual assignment in the preview scenario. Dormant PHONES gets a separate fixture drawing. The velocity jack gets a live assignment study.

## Mood references

- The layered, tinted enclosure under broad soft light. [1999 Apple iMac G3, The Henry Ford](https://www.thehenryford.org/collections/explore/artifact/442865)
- Smoke tint with a legible inner structure and hard rim. [Apple eMate 300 in From Beige to Bondi Blue, The Henry Ford](https://www.thehenryford.org/collections/explore/articles/detail/articles/2019/04/18/from-beige-to-bondi-blue-changing-colors-in-computer-design)
- Soft perimeter over a structural inset deck. [Apple iBook, Cooper Hewitt collection](https://collection.cooperhewitt.org/tags/personal/)
- Coloured visible hardware and injection-moulded wall transitions. [Conair SW205, Smithsonian National Museum of American History](https://americanhistory.si.edu/collections/object/nmah_1762775)

The first assignment ends at the CPU-light drawing and source audit. Native renders, compiled checks and both critic gates are subsequent assignments. The git base is `a561a27e135c699823a4360534b3fca5af26348a`.
