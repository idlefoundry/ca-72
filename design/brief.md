# CA-72 · Haute Horlogerie

Themed preview for all editor and standalone surfaces, based on `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. The [launch brief](launch.md) fixes the canonical theme. This is an original instrument design. The movement is laid flat in a steel cushion case. Three sets of oscillator sub-dials feed a converging gold bridge, then a sapphire-surrounded cutoff crown. Below the movement, the LFO page's four scope apertures sit in balance-wheel surrounds. The face retains the CA-72's control wording and URW Gothic, with its actual amber dot matrix and seven-segment readouts.

## Fabrication and palette

| Part | Finish and concept color |
| --- | --- |
| Cushion case and rims | Brushed steel `#a5abb4`, dark brushed flanks `#20242e`, bright polished edge only |
| Movement | Charcoal rhodium `#383b46`, engraved low-contrast radial waves bounded by the chapter rings |
| Dial hands | Heat-blued steel `#304864` with a brighter `#9abade` edge for contrast |
| Audio bridge | Brushed pale gold `#ddb67c`, flush with the plate and arrow-ended |
| Filter aperture | Cool sapphire over a dark recessed cage, open mounting for the cutoff shaft |
| Indicators | Ruby ferrules on POWER and OVERLOAD, source QUALITY illustrations behind their aperture |
| Legends and lower views | Ivory `#f0e9de`, steel edges, dark sapphire glass and original amber `#ff7028` glyphs |

Use the shared modular fluted knob, rocker, bat toggle, jack, key and lamp proposals at original hit sizes. Trim, rings and fine turning are original 2D profiles for the next stage. Use the CA-72 shared studio light in fixed world coordinates with the orthographic camera and AgX. Draw the spring travel from the hinge for keys and buttons. Keep readouts, signed depths, cables, selected states, dial hands, illuminated lamps and QUALITY inserts in live layers.

## Route

```text
Oscillator 1 ─┐
Oscillator 2 ─┼─→ Mixer ─→ Filter ─→ VCA ─→ Voice sum / Main Out ─→ Standalone FX
Oscillator 3 ─┤      ↑       ↑          ↑
Noise ────────┘      │   Filter EG   Loudness EG / A-440
External Input ──────┘       ↑
      ↑                   Mod wheel mix / assigned LFO, macro and expression routes
      └── Feedback from per-voice output
```

Filter, noise/oscillator modulation and the VCA remain separate. The fixed engraved line describes audio. Any actual assignable route appears as a live cable in its source-defined view. FEEDBACK stays visible and turnable when its return is silent. PHONES stays a visible inactive fitting.

## Design precedents

- Breguet's archive shows No. 168 with engine-turned silver and blued hands. The archive describes engraving as a way to reduce reflection and distinguish display zones. Use an original low-contrast wave field inside the dial rings, with plain metal under every caption and a solid tapered pointer. [Breguet's engine-turning archive](https://www.breguet.com/en/breguet-house/1775-1801/appearance-guilloche-watchmaking)
- The Met's catalog cover uses a Lépine watch in engine-turned silver and niello. The related collection essays show trains behind pierced balance cocks and a jewel supporting the balance pivot. Use restrained dark recesses and pin-like shapes at the bridge ends. Ruby marks retain the instrument's two real lamp positions. [Met catalog](https://www.metmuseum.org/it/met-publications/european-clocks-and-watches-in-the-metropolitan-museum-of-art) · [Escapement essay](https://www.metmuseum.org/pt/essays/seventeenth-century-european-watches) · [Delander watch](https://www.metmuseum.org/art/collection/search/194095)
- The MIH's central-balance Jaquet Droz and Leschot watch (I-2912) and double-face tourbillon (I-250) set the hierarchy for an exposed central mechanism and small subsidiary dials. The filter cage uses an original three-spoke design. The LFO scopes show traces inside the balance outlines. [MIH collection](https://www.mih.ch/fr/collections-horlogeres/)

## Assumptions

Preserve the stock 3108-unit canvas and lower-page mechanics. Use 1380 px and 860 px for the fallback default and minimum working widths, and draw at 3840 px directly from vectors. Compact also means CA-72's PANEL-collapsed viewport; prove both expanded and collapsed at each width. Device names and live field values in the standalone studies are illustrative. This phase is vector concept work on Legion. Native checks and independent review follow under the orchestrator. The references contribute fabrication cues and no copied artwork. Reused source art and glyphs retain their original notices.
