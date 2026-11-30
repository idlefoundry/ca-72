# CA-72 · Bauhaus Primitives

Mode B, themed. Target is the CA-72 3D preview. All CA-72 surfaces are in scope, including standalone controls and FX where the source exposes them. This is an original theme with no parent theme. The branch starts at `origin/main` (`a561a27e135c699823a4360534b3fca5af26348a`).

Canonical entry #9, `~/plugin-ui-themes/inputs/themes-50.md`, confirmed against `theme-entries.md`:

> 9. **Bauhaus Primitives** ★(3: O G N). Primary-painted birch in a tubular chrome frame, geometric sans type. **Flow:** each stage is a shape (circle for the oscillators, triangle for the filter, square for the envelopes), joined by one black bar. **Best:** Highstead.

Apply the entry to CA-72 as assigned. The instrument should read as a painted birch workshop object in a continuously bent chrome frame. Ink and shape identify a function even in grayscale. The knobs, rockers and keys are plain hardware. Use cobalt `#2453A3` for the oscillator circle, yellow `#F0C84A` for the filter triangle, vermilion `#C13F32` for the envelope squares, warm birch `#E8D9B7`, ivory `#F6EFDC`, ink `#1A1916`, and glass `#211C18`. The chrome derives its values from the rig. Primary paint is flush on the birch.

## Audio and control layout

```
OSCILLATORS ○  ━━  MIXER ◇  ━━  FILTER △  ━━  AMP ▭  ━━  OUTPUT ⊙  ━━  (standalone FX)
                     ↑                ↑             ↑
               Noise / Ext In   □ Filter contour  □ Loudness contour
                     ↑                              ↑
                     └──────── voice feedback ──── pre-main-output tap
```

Use a single black printed audio bar with rightward flow. Each primary shape occupies its stage’s heading or control field. Envelopes sit on a thinner control branch below their stages. Noise and external input enter the mixer. A-440 joins the amplifier/output circuitry. The FEEDBACK loop returns voice output to EXTERNAL INPUT before plug-in main gain and standalone effects. Keep that return distinct from the forward bar. Tune, glide, wheel mix, quality and power sit on a separate utility band or by the wheels. ARP precedes voice triggering. LFO, macro, expression and MIDI assignments are control paths. Drive and level retain their original behavior and GLOBAL homes.

Sources: `crates/ca72/src/voice.rs` (control, mixer, filter, VCA, A-440 and feedback), `crates/ca72-plugin/src/engine.rs` (voice sum and main output gain), `crates/ca72-plugin/src/lib.rs` (external side input and post-synth standalone FX).

## Reference studies

- Marcel Breuer, B9 nesting tables, 1925–26. Use the junction of a finished plywood edge and round chrome tube. [MoMA collection](https://www.moma.org/collection/works/2641)
- Marcel Breuer, B3 club chair, 1927–28. Study the changing highlight on a bent steel tube. Use an original, symmetric instrument perimeter. [MoMA collection](https://www.moma.org/collection/works/2851)
- Herbert Bayer, Poelzig lecture letterpress, 1926. Use a sans-serif grid and typographic hierarchy for the legends. [MoMA collection](https://www.moma.org/collection/works/5101)
- Kandinsky's classroom shape-and-colour exercise. Use three legible geometric tokens with assigned circuit meanings. These are the instrument's groupings. [Bauhaus-Archiv](https://www.bauhaus.de/en/discover/article/bauhaus-knowledge-in-a-nutshell/)

## Typography, surfaces and scale

Use the panel's bundled geometric URW Gothic for printed text and the source dot-matrix and seven-segment shapes where the source draws them. Measure adjacent glyph boxes for a gap of at least half a cap height. Align captions by their visible bounds. Glass, panel markings and routing print are static. Values, indicators, selected states and physical travel belong to the live layers or a labelled state study.

Keep the stock 1380 logical-pixel design width and stock lower-bay proportions for this draft. This reversible choice gives a same-scale comparison of upper hit targets, rail, controls and keyboard. A 2D expanded KEYS view, collapsed view, lower-rail sample and preset overlay establish the layout. The product scope is upper plate, rail, wheels, GLOBAL, KEYS, LFO, MACRO, ARP, EXP, preset and MIDI drawers, settings and other editor overlays, notices, resizing, standalone controls/settings and FX. The surface register will enumerate source owners and state obligations.

Reuse the existing panel, arrangement, preview compositor, `tools/panel-3d` and plugin-kit behavior. The eventual concept gate includes a 4K Cycles hero, its default-size counterpart, same-rig part studies and the live completeness check. The design pass uses the existing Mac group lease for source inspection and 2D proofs. Production evidence will include per-surface proofs and source replay logs checksummed against the review commit.
