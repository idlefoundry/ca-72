# 2D placement studies

The 2D panel uses the stock editor's nominal 1380 px width and 3108-unit coordinate system. The lower bay stays at the stock proportions. The studio previews, actual editor behavior and concept review remain pending.

| Proof | Stock-scale view |
| --- | --- |
| [Full default](full-default.svg) | 1380 × 788. Annotated signal path and control groupings, with wheels and all 44 keys. Neutral fixture bodies and blank value glass. |
| [Compact](compact.svg) | 1380 × 462. Same upper and preset rail placement, with the compact grip. |
| [Lower rail](lower-rail.svg) | 1380 × 377 crop from a 1380 × 788 frame. Standalone Effects rail and GLOBAL with illustrative display values. |
| [Preset overlay](overlay.svg) | 1380 × 788. Plug-in browser expanded below the rail, with sample dotted text and a selected row. |
| [Physical parts](parts-study.svg) | 1380 × 289 detail sheet. State sketch for released/depressed key travel, conditional TIMED and MOD caps, and the source's dormant PHONES fixture. |

[Placement comparison](placement.tsv) lists every upper control and fixture from the stock official layout, with the proposed centre, delta and reserved footprint. The source upper layout's local y is offset by 130 units so both columns use editor coordinates. The rail sample uses the two actual `strip::Rail` variants. GLOBAL, wheels and keyboard use the synchronized placements. The browser sample projects dynamic list rows and the editor's preset actions into a draft layout. Hit shape semantics, selector-legend target extents, real artwork and actual input behavior still need the panel crate and preview replay.

The section labels and arrows annotate the forward bar and return line in the full and compact drawings. The cobalt circle identifies the oscillator bank. Noise and EXTERNAL INPUT enter the mixer under the oscillator channels. The yellow triangle identifies FILTER, which feeds AMP and OUTPUT through the same bar. The two vermilion squares identify distinct contour controls. Return to EXTERNAL INPUT uses a thinner path from before main output gain. Standalone FX are after this output path. The source keeps A-440 in the amplifier/output circuit.

## Static replay

Run from the worktree with the synchronized input and a local plugin-kit checkout containing the pinned materials revision. This command uses Python 3.11+ and FontTools to project the source layout and export outline-based text.

```sh
uv run --no-project --with fonttools==4.69.1 python -B design/concept/prove.py \
  ~/plugin-ui-themes/inputs/inventories/ca-72.toml ~/Code/plugin-kit <evidence-directory>
```

The input is identical to the inventory committed at Flight Director `c8b31ab1`. The script checks its recorded digest and compares the snapshot to 158 source-declared parameter IDs (155 mapped, three recorded exclusions) and all 117 panel IDs. The 449 snapshot entries include 310 with no parameter binding and 44 keys. It checks the 53 upper planning boxes for bounds and overlap, and computes caption clearance from the bundled URW Gothic glyph outlines or the source matrix dots. Dot-matrix examples read the pinned plugin-kit table and stock rail signs. Seven-segment examples use CA-72's segment definitions and stock pitch and height. Values and selection shown in these samples belong to the live layer.

## Acceptance status

- **§1** — The design brief, surface list and 2D studies are delivered. The full preview, 4K artwork and detail crops, Rust tests and independent concept and build reviews are pending.
- **§4** — Static input consistency and upper placement checks ran. The runtime-derived `Params::param_map` manifest test, empty/filled replay, named scene and sprite check, rendered pixel and actual hit/interaction checks are pending.
- **§6** — The 2D bar, control branches, stock scale and lower bay proportions were inspected. The nearest caption gaps meet the half-cap requirement in these drawings. Measured text centring in the actual renders, material finish, seams, shadows, dynamic states, atlas quality, native 4K, live performance and completeness remain pending. The target is preview, so real-host editor acceptance does not apply. The actual 4K and default-size render pair must be inspected together before the concept is frozen.

For the next evidence package, hash the per-surface renders and crops together with their scene, source/empty/filled replay, pack, export and interaction logs at the review SHA. Each independent review must reference that same commit.
