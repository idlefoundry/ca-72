# CA-72 · Ligne Claire Explorer

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Ligne Claire Explorer (Moebius school), original theme. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-ligne-claire-explorer-moebius-school` from `origin/main` (worktree).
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

32. **Ligne Claire Explorer (Moebius school)** (N). Pastel ochre, cerulean and coral enamel plates, ivory dome knobs, Franco-Belgian lettering. **Flow:** jigsaw-shaped plates go from warm generators to cool filtering. **Best:** Highstead.

The catalogue names Highstead as a suggested pairing. This commission applies the
entry to CA-72 and follows CA-72's own DSP. The source and vector assignment runs
on Legion under the shared reservation. The parent owns the render host and the
concept critic gate.

## Art direction

A field instrument drawn like a Franco-Belgian expedition diagram. Thin, dark
contours separate broad opaque colors. Flush enamelled steel puzzle pieces change
from ochre at the generators and coral at the mix to cerulean at the ladder.
Domed ivory knobs carry narrow inked witness ticks. Use compact rounded upright
capitals for fixed English legends, and retain CA-72's own dot matrix,
seven-segment digits, waveform symbols and indicator art where they ship.

| Part | Color | Finish |
|---|---|---|
| Generator enamel | #F1CB86 | Satin opaque enamel, subtle micrograin |
| Mixer enamel | #EEA190 | Satin opaque enamel |
| Filter and filter contour | #8FC4D9 | Satin opaque enamel |
| Loudness and output | #C8DAD4 | Satin opaque enamel |
| Utility deck | #F4E6CF | Satin enamel |
| Domes and light keycaps | #FFF3DA | Matte ivory phenolic |
| Linework and dark keys | #283743 | Deep blue-black ink and satin dark phenolic |

```
OSCILLATORS + NOISE → MIXER → LADDER FILTER → VCA → MAIN OUTPUT → standalone FX
                       ↑                       │
                       └─ EXT INPUT ← FEEDBACK ┘
```

The dashed return takes each voice's output before the main volume and feeds
its own external-input preamp. Host side-chain or standalone external audio
also reaches the mix through EXTERNAL INPUT. Filter and loudness contours
sit beneath their own stages. Tune, glide, performance and host utilities sit
outside the audio trace. The preview keeps the source default and compact
coordinate profiles as the minimum hit-target reference. The detailed surface
audit follows in [surfaces.md](surfaces.md).

## Mood references

- Thin dark contours and the geometry of imagined exploration equipment.
  [Mœbius-Transe-Forme, Fondation Cartier](https://www.fondationcartier.com/programme/exposition/moebius-transe-forme)
- Spacing, sparse linework and the field notebook quality of the sketches.
  [Un monde réel, Fondation Cartier](https://www.fondationcartier.com/en/ways-to-visit/parcours-un-monde-reel)
- Clean scan order and upright lettering from the Franco-Belgian print tradition.
  [Musée Hergé collection](https://museeherge.be/en/)
