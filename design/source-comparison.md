# Source comparison and placement

Read against `a561a27e135c699823a4360534b3fca5af26348a`, the fetched `origin/main`
used when the branch started.

## Printed audio route

**Oscillators and noise → mixer → filter → amplifier → output.** The uninterrupted
ochre trace crosses the diagram boundaries at each transfer. The route has one
direction and the switches, knobs and contour controls sit inside their blocks.

- In `crates/ca72/src/voice.rs`, `FrontPart::tick` forms the bus from three loaded
  oscillator channels, noise, preamp current and mixer hiss. The oscillator and noise
  levels and enable switches sit in MIXER. The noise color selector stays with the
  sources. The oscillator range, waveform, tuning, timing and shape-modulation controls
  stay in their functional banks.
- `PreampPart::tick` feeds the bus only while EXTERNAL INPUT is on, and derives the
  overload reading from this path. `tick_looped` returns a share of a voice's VCA
  output to the preamp at the filter rate under its supported conditions. The light
  model has its own delay. The short dashed mark joins FEEDBACK to EXT INPUT. It never
  suggests a return from post-effects output.
- `BackPart::tick` sends mixer current and conductance through the filter and then the
  VCA. Filter contour amount, shape and poles, keyboard switches and filter envelope
  belong in FILTER. The loudness contour belongs in AMPLIFIER. A-440 is injected on
  the VCA signal side, so its switch is in OUTPUT with main switch and volume.
- `crates/ca72-plugin/src/engine.rs::output_gain` and the engine's final gain
  incorporate main output, volume and the POWER fade. `lib.rs` processes enabled stereo
  FX after the synth and its meters under the appropriate feature and chain state.
  The printed FX legend is conditional on that standalone surface. POWER and QUALITY
  are cabinet utilities outside the audio trace.
- Oscillator 3 and noise also feed the modulation mix. LFO, macros and expression
  can move parameters according to the runtime routing. Their physical bays and
  live overlay keep those control paths distinct from the printed audio line.

## Stock versus proposed

- [Upper placement table](proofs/upper-placement.tsv) compares the 48 official layout
  entries and five official fixtures. Stock face-local y gains the source 130-unit
  face offset. The draft stores 53 matching IDs and checks pairwise non-overlap of
  the proposed upper core rectangles. The inventory supplies most starting envelopes.
  QUALITY and conditional key zones were enlarged where needed for source affordances.
  This check has no knowledge of the renderer's selector legend and advanced hit shapes.
- The source has separate 12-key hosted and 13-key effects rails. [Rail study](proofs/lower-rail-study.svg)
  parses their actual centers and uses the corresponding 1682/1582-unit name glass.
  The stock width comes from `editor.rs::DEFAULT_WIDTH` (1380 logical px), minimum
  width from `MIN_WIDTH` (860), and compact bottom from `DRAWER_TOP` (1041 units).
  [Default](proofs/default.svg), [compact](proofs/compact.svg) and
  [minimum](proofs/minimum-width.svg) keep the same upper geometry within the available
  width. The [3840-wide vector](proofs/default-3840-vector.svg) uses the same 3108 × 1775
  viewBox and path geometry as default. The resulting full PNG dimensions still
  depend on the preview's approved composition and export.
- Drawn glyphs are from the locked plugin-kit ASCII table, CA-72's prescribed star,
  and the strip's seven segments and 44-unit pitch. The rail and readout exemplars
  show only test values. The neutral drawings have blank glass and no selected tabs.
  In the physical pack the controls and their current values and poses belong to the
  compositor. Preserve the original mapping for waveform glyphs, selector legends,
  range readout, conditional timing and display content.
- Fixed stage pairs use English and Czech. `OSCILÁTORY A ŠUM` means oscillators and
  noise, `SUMÁTOR` names the electronic summing stage, and `FILTR`, `ZESILOVAČ`
  and `VÝSTUP` designate filter, amplifier and output respectively. English operating
  legends retain source semantics. There are no period product marks or copied
  graphics. Proofs outline the vendored URW Gothic Demi to make glyph extents and
  the accented capitals reproducible across viewers.

The outline checker measures visible glyph bounds, not baseline spacing. It compares
neighboring captions against half the taller cap height. At stock width the
23-unit operating legends use a roughly 10.2 px em. Body outlines and shadowed display
crops still need the actual visual review at 1380 and 860 px, and measured centering
within one 4K pixel. Geometry of overlay samples records placements and occlusion.
It does not establish stock-equivalent runtime interaction.

## Historical comparisons

- The BM 370 front shows visual separation between the glass, its clustered controls
  and the lower connection row, with a compact folded enclosure. This design uses
  that separation for the dark amber display apertures and bench rails. The glass,
  hardware shapes and panel divisions here come from CA-72's own working surface.
  [BM 370 front photograph](https://www.amt.cz/muzeum/BM370.jpg)
- The EO 1/7 front places small readable scales by dark hand controls, close to the
  large dark display surround. That contrast informs the dark phenolic and pale
  operating legends here. The photograph supplies physical cues alongside the
  original documentation. [EO 1/7 front photograph](https://www.oscilloscopemuseum.org/uploads/8/9/7/7/89778727/rft-tpw-eo1-7-s-01-0048-tn_orig.jpg) ·
  [EO 1/7 manual](https://www.oscilloscopemuseum.org/uploads/8/9/7/7/89778727/manual_rft_eo1-7.pdf)
- TIGER's film and cure guidance supports restrained physical relief and a test
  for consistent texture across the folded sheet. Davies specifies a molded black
  phenolic part, a shallow shoulder radius, an inset shaft hole and a printed
  witness. Adopt comparable construction with original hex and chickenhead outlines.
  [TIGER Hammertone datasheet](https://pim.tiger-coatings.com/api/download/132228?force-download=1&location-context=europe) ·
  [Davies construction drawing](https://www.mouser.com/catalog/specsheets/1510ah.pdf)
