# CA-72 Deep-Space Freighter

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Deep-Space Freighter (cassette futurism), a working freighter’s instrument service deck. New theme. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-deep-space-freighter-cassette-futurism` from `origin/main` (worktree).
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

28. **Deep-Space Freighter (cassette futurism)** ★(3: N G S). Scuffed off-white and safety-yellow plastic, small green CRTs, stencilled service notes, deck-strip light. **Flow:** hazard-striped bays and conduit mouldings, plus a grease-pencil "tech's route" over the printed schematic. **Best:** IF-20. Renamed from Neon's "Nostromo" for IP reasons.

## Design

An off-white molded console with a charcoal bulkhead, yellow access edges and recessed green display glass. An inset conduit links the audio bays. Over it, pale yellow grease-pencil arrows mark the technician’s route. Black stencils on bone identify controls. Hatch stripes identify bay divisions and the output service edge. A warm deck strip lights the recessed lip without doubling as a status lamp. Use original panel graphics and service copy.

- Molded textured ABS `#d7cfb3` with scuffed high points. Yellow molded access pieces `#e3b33e`. Charcoal enclosure `#262d2b`. Rubber wheel faces `#363c34`. Brushed nickel sockets `#8c9388`.
- Legends use condensed squared capitals, dark `#202821` on bone and `#ede8ca` on charcoal. Keep CA-72's own dot-matrix and seven-segment glyphs wherever the source uses them. Green glass `#10271c` and green phosphor `#a6e6a0` for the freighter displays. Keep the semantic amber overload lamp and QUALITY's source fixtures.
- Keep the whole audio path visible above the dock in compact mode. Use the full dock for wheels, keys, global, LFO, macro, EXP, ARP and standalone FX. Carry the material system into the preset browser, settings and their nested menus, MIDI Learn, modulation and value overlays, notices, Audio & MIDI, standalone rail and resize grip.

```text
VCO 1/2/3 ─┐
NOISE ─────┼──► MIXER ─► FILTER ─► VCA ─► MAIN OUT ─► HOST
EXT IN ────┘      ▲         ▲       ▲      │             └► standalone FX if available
             FEEDBACK       │   LOUDNESS   │
                  └─────────┼──────────────┘
                      FILTER CONTOUR
A-440 ───────────────────────────► VCA
```

The feedback arrow is shorthand for the voice's pre-host output return into the external-input path. The hosted output path has no built-in effects. The standalone branch goes through the FX host only where it is available. The output edge carries the source master volume and MAIN OUTPUT gate. The dormant PHONES fixture is reserved for a separate study. OSC 3 and noise have a separate modulation branch through MOD MIX. Place pitch controls outside the audio line and both contours below their destination stages.

Start at the 3108×1775 source canvas to preserve host scaling. Design at the stock 1380-pixel logical default width and also test the compact crop and 860-pixel minimum. Source-only drawings precede the same-rig concept hero. Use the existing panel crate and compositor, source gate predicates, and tools/panel-3d light rig. No theme is selected in the shipped editor by this preview assignment.

## Mood references

- One-handed transport controls and cassette-window recess from the [Sony TCM-100B design gallery](https://www.sony.com/en/SonyInfo/design/gallery/TCM-100B/).
- Recessed display cells and the spacing between keys and glass from the [Smithsonian Apollo Guidance Computer Display Keyboard](https://airandspace.si.edu/collection-objects/display-keyboard-apollo-guidance-computer/nasm_A19760811000).
- Service panel density, fasteners and grouped markings from the [NASA Discovery flight deck panels](https://science.nasa.gov/3d-resources/discovery-flight-deck-panels/).
- Equipment banks and passage edges from the [NASA Skylab workshop cutaways](https://www.nasa.gov/history/SP-4225/diagrams/skylab/skylab-diagram.htm).

## Source-drawing assignment

Omarchy under shared lease ff160e1b15. Read and check the shared inputs. Develop the design, mapping, source notes and drawing evidence. Native renders, live replay, Rust execution and both critic gates require a separate assignment. The orchestrator launches the critic.
