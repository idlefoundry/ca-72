> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** Exchange Switchboard. Original theme with no base theme. An operator's desk in quarter-sawn oak and matte black phenolic, with brushed brass station hardware, drop indicators and warm desk-lamp spill. The voice crosses the upper desk and drops into the lower routing bank.
> **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-exchange-switchboard` from `origin/main` (worktree).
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

23. **Exchange Switchboard** ★(2: O N; top 2 for both). Oak or black phenolic, brass jack fields, cloth cords with weights, drop indicators, banker's-lamp glow. **Flow:** the voice runs across the upper desk and drops into the plugboard below. **Best:** IF-20.

## CA-72 interpretation

Brass inlay follows the voice from oscillator, noise and external sources to mixer, filter, amplifier and output. At the front edge, MIDI, modulation, expression and configuration occupy a bank of inset brass carriers. Closed brass pockets carry controls and live state appropriate to each page. The CA-72's LFO, Macro and Velocity sockets route modulation. Show those existing endpoints as brass jacks. The upper audio bus is engraved. Show the cloth cord only in an assignment overlay and the counterweight in a separate mechanical study. Use a broad warm pool of studio light for the banker's-lamp effect.

| Material | Palette | Finish |
| --- | --- | --- |
| Quarter-sawn oak | #795331, #482E20 | Satin rubbed, longitudinal rays |
| Black phenolic | #22201D, #2C2924 | Dry matte, softened edge |
| Brushed brass | #A68350, #D2B17B | Satin, anisotropic, dark recessed edges |
| Engraved legends | #F2E4CA | Matte ivory |
| Glass and live amber | #1B1610, #FFB451 | Recessed, retain source glyphs |
| Modulation routing | #A1AD91 | Dashed engraving, solid brass for audio |

Use condensed sans engraved legends and retain CA-72's amber dot matrix and seven-segment artwork at the renderer's original text sites. Place the line stages left to right. Route the return from the lower bank in a different trace style because it carries control data.

```text
OSC 1–3 / NOISE / EXT → MIXER → FILTER → AMPLIFIER → OUTPUT
                    ↑ control     ↑ envelope    ↑ loudness
                    └──── lower operating bank ──────────┘
```

Surfaces include upper panel, preset and status rail, wheel bank, keyboard, LFO, macro, expression, arpeggiator, browser and its transient states, host chrome and standalone Audio & MIDI. Source hit sizes supply the initial lower bounds. Assume the original default logical width, with window height determined by the drawing and aspect policy to be decided for native preview. Prepare the 2D drawing on the assigned laptop first, with later native concept work reserved for the orchestrator. No edition-specific physical cabinet or copied marks.

## Primary mood references

- [1901 general catalogue, Manual Restoring Drop Switchboard](https://www.ietfng.org/nwf/_downloads/2d69eabb0895bbb39fd51558ce3e047d/1901%20CATALOG%20GENERAL.pdf). Quarter-sawn oak, close-packed hardware and a distinct shelf edge. The proposed finish is satin.
- [1902 US Census, Telephones and Telegraphs, Switchboards](https://upload.wikimedia.org/wikipedia/commons/d/dd/Telephones_and_telegraphs-_1902_-_%28and_Municipal_electric_fire_alarm_and_police_patrol_systems%29_%28IA_cu31924022817674%29.pdf). Shutter drops above spring jacks, brass plugs, key escutcheons and under-shelf cord pulleys.
- [1912 telephone apparatus bulletin, Cord Weights](https://www.telephonearchive.com/uploads/papers/pdfs/1912_WeCo_Bulletin_12_Catalog_ophigh_ocr_r.pdf). The rounded cord weight informs the separate mechanical study. Use dark steel in the proposed part.
