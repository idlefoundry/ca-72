# CA-72 Puebla Tile

Puebla Tile is a themed CA-72 concept for the dedicated preview. The instrument sits in a shallow tray of ivory glazed earthenware with a cobalt route painted across the tiles. A broad window catches the tile edges and brushed brass fittings. The route widens into a painted arc around the real FILTER MODE selector. This is an original CA-72 adaptation of entry 36, with no base theme branch.

## Source and scope

The verified local catalogue entry in `plugin-ui-themes/inputs/themes-50.md` reads:

> 36. **Puebla Tile** (S; S's top 5). Ivory glazed tiles, cobalt brushwork borders, brass hardware, window light. **Flow:** cobalt lines meet across the tile seams and open into an arc around the filter mode control. **Best:** Highstead.

The catalogue’s recommendation describes the entry’s original fit. This brief is for `idlefoundry/ca-72` on `ui3d/ca-72/themed-puebla-tile`, starting at `origin/main` commit `a561a27e135c699823a4360534b3fca5af26348a`. The Windows assignment ends at source inventory and annotated vector proofs. The overall scope covers the upper panel, both preset rails, compact and expanded layouts, persistent left hand controls, GLOBAL, KEYS, LFO, MACRO, EXP, ARP, standalone FX and settings, the preset browser, editing overlays, context menus, notices and confirmations, and all control and indicator states.

## Materials and lettering

| Part | Palette | Treatment |
| --- | --- | --- |
| Tile body | `#F4EADA`, `#EDE0CB` | Opaque ivory glaze over earthenware. Small shifts are confined to the tile shoulders and brush edges. |
| Joints | `#C9B79D` | Recessed warm grout, with aligned brush ends on the two tile shoulders. |
| Route and border | `#204A83`, `#376AA5` | A broad, readable cobalt line with a lighter bristle edge. Short border motifs stop before labels and control footprints. |
| Legends | `#192C42` | The panel’s existing upright face and dial legends. Measure captions by glyph bounds in the build. |
| Brass | `#A77B45`, `#D5B075` | Satin brass on fittings and selector skirts. Brightest highlights stay on the machined edges. |
| Moving parts | `#243849`, `#F6EDDA` | Dark phenolic knobs and tactile ivory caps, with clear pointers and contrasting selected faces. |
| Glass | `#261E1A`, `#FFC274` | Preserve CA-72’s seven-segment digits and amber dot matrix. Reuse the QUALITY hamster, HI lamp and ULTRA coil art. |

Use one broad window key from the upper left and one gentle fill in a shared world-space rig. Reserve visible glaze reflection for the ceramic, with no clearcoat on the phenolic or satin hardware. Use equal outer trims and seat hardware on the tiles. Keep lamps, displays, state markers and any moving artwork in runtime layers.

## Signal path

```text
OSC 1 / OSC 2 / OSC 3 ──┐
Noise ───────────────────┼→ Mixer → Ladder filter → Loudness VCA → Main output
EXT IN → Input preamp ───┘             ↑                 │             ↑
                                      Drive       feedback tap        A-440
                         EXT IN ←── FEEDBACK ─────────────┘
```

The cobalt route reads left to right. Separate source strokes meet at the mixer. The mixer-to-filter joint aligns at the same height on both tiles. Within the filter tile the line opens around FILTER MODE, whose detents are LO, BAND, STEEP HIGH and NOTCH. POLES sets a separate one-to-four-stage choice. The filter contour sits under the ladder and the loudness contour under the VCA. OSC 3 and noise also reach the modulation mix, distinguished from their audio route. DRIVE acts at the filter input. FEEDBACK uses the voice’s output and returns to the external input ahead of its gain and preamp. A-440 joins at the back end. The standalone FX drawer contains host effects controls. See `crates/ca72/src/voice.rs`, `crates/ca72-plugin/src/engine.rs` and `crates/ca72-plugin/src/editor.rs`.

## Mood references

- Use opaque glaze as the visual ground for legibility and hand-painted color along the edges. [Talavera de Puebla, The Met](https://www.metmuseum.org/es/essays/talavera-de-puebla)
- Use the Puebla basin’s bold cobalt line weight and keep fine marks subordinate to it. Draw new borders and junctions for the instrument. [Basin by Master Potter A, The Met](https://www.metmuseum.org/art/collection/search/674)
- Use the local craft notes’ artisan-process reference for the character of the glaze and brushwork. The institution’s slideshow returned a challenge during retrieval. [Talavera artisan process, UNESCO](https://ich.unesco.org/en/10b-representative-list-01098?id=01462&include=slideshow_inc.php)

## Drawing assumptions

Keep the official logical width and compact cut line for the first proof, with the lower workspace the full width of the existing editor. At the fallback 1380 px width the official expanded and compact heights round to 788 and 462 px. The Flight Director CA-72 snapshot is a placement comparison input. Retain live editor semantics and known hit targets wherever possible, with locally drawn geometry for the Puebla face. Keep the preset rail fixed across views, and give overlays their existing insertion and focus behavior. Reuse the panel crate, `tools/panel-3d` and `plugin-kit` when preview implementation is authorized.
