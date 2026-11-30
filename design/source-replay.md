# Source and 2D proof replay

Source base `a561a27e135c699823a4360534b3fca5af26348a`. Brief commit `188feab2edfb39ba6e517035c57ed28fe73c686b`. The commit containing this report carries the proof files and [their SHA-256 checksums](checksums.sha256).

The local overnight checksum manifest matched both skill files, the overnight brief, theme catalog, theme excerpts, craft reference file and inventory snapshots. Entry 10 matches in the catalog and excerpts. The craft file covers other entries, so the brief links four collection references specific to De Stijl. CA-72's inventory snapshot SHA-256 is `939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f`.

Checked the declared ID set in `Ca72Params` and expanded the 12 nested instances of `LfoParams`, `LfoKeys` and `LfoLevel` from source. Compared that set with the synchronized inventory's mapped and excluded IDs. Reconciled the upper IDs with the official layout plus fixture definitions. The stock coordinates in [the placement comparison](upper-placement.tsv) are official face coordinates with the 130-unit top strip restored, scaled by 1380/3108. The target view uses the fallback stock width of 1380 logical pixels. Source screen fitting can choose a different opening width.

```text
Host parameter declarations: 102 direct + 56 across 12 nested instances = 158.
Snapshot: 155 unique mapped, 3 exclusions (bypass, filter_mode, lock), no declaration differences or duplicate parameter mappings.
Snapshot planning entries: 449 unique placement IDs, 25 surfaces, 139 parameter-linked placements and 310 parameterless placements.
Panel source declares a 117-entry CONTROLS array. Upper comparison: 48 stock layout controls + 5 separately drawn fixtures, 53 unique rows.
full-default.svg: 1380 × 788, 52 upper targets/fixtures drawn in planning study, 1 red plane and 1 yellow plane; 0 keyed elements.
  Closest caption pair relative to half the larger ink height: 1.67×, 'MIXER' and 'LEVEL'.
compact.svg: 1380 × 462, 52 upper targets/fixtures drawn in planning study, 1 red plane and 1 yellow plane; 0 keyed elements.
  Closest caption pair relative to half the larger ink height: 1.67×, 'MIXER' and 'LEVEL'.
lower-rail.svg: 1380 × 788, 52 upper targets/fixtures drawn in planning study, 1 red plane and 1 yellow plane; 44 keyed elements.
  Closest caption pair relative to half the larger ink height: 1.67×, 'MIXER' and 'LEVEL'.
presets-overlay.svg: 1380 × 788, 52 upper targets/fixtures drawn in planning study, 1 red plane and 1 yellow plane; 0 keyed elements.
  Closest caption pair relative to half the larger ink height: 1.67×, 'MIXER' and 'LEVEL'.
All 52 upper placement groups are identical across the stock-size SVGs.
Projected stock-size core hit shapes at proposed upper centers: 49, zero intersections, zero off-frame. Selector legend hit areas and runtime hit testing pending.
```

## Proofs at stock size

| File | What it shows |
|---|---|
| [Full default](proofs/full-default.svg) | 1380 × 788. Annotated plug-in frame with the upper route, rail, wheels and GLOBAL. |
| [Compact](proofs/compact.svg) | 1380 × 462. Plug-in upper and rail at the same placements, with the compact grip. |
| [Lower rail](proofs/lower-rail.svg) | 1380 × 788. Standalone header and FX rail variant, wheels and 44-key layout. |
| [Preset overlay](proofs/presets-overlay.svg) | 1380 × 788. Sample preset drawer above the lower bay. The sample row uses the dot-matrix glyph rows from the pinned `plugin-kit-materials` revision. |

Rasterized the proofs with librsvg for inspection. Measured caption ink from isolated 2× raster captions and checked the stock-size spacing. The SVGs use Arial for static legends as a proof font. The GLOBAL glass uses source seven-segment geometry in its unenergized appearance. Buttons reserve the locations of conditional TIMED and shape MOD targets. The final plate follows source visibility. PHONES is reserved for the separate dormant study. Key tops in the lower-rail sample mark the 44 footprints. Hinged travel and black-key hit precedence remain preview checks.

## Acceptance status

- **§1** Brief and source package committed for the preview. All surfaces inventoried and four stock-size layouts sampled. Full scene, surface states, native 4K and default render pairs, tests, and both independent critic verdicts remain pending.
- **§4** Declaration and stock geometry comparisons ran in this pass. The live `Params::param_map()` test expanded against the theme manifest, scene/export check, rendered center and legend hit checks, and interaction replay remain pending.
- **§6 items 1–5** Physical materials, same-scale reference comparison, atlas alpha, legibility under shadows, and seam luminance need the shared-rig renders. The brief records the four material and period references.
- **§6 items 6–10** Stock-size studies separate the sample preset text from the base and exercise the source glyph geometry. Final plate layers, rotary blending, detents, LED brightness, every part state and measured 4K caption centering need scene and preview evidence.
- **§6 items 11–14** The studies show symmetric upper margins, flush fields and the full stock lower-bay depth. Rendered proportions, stray geometry, native pixel density and page-specific fit need actual previews.
- **§6 items 15–18** Installed-editor host acceptance is outside the preview target. Idle and drag performance and completeness remain open. The 2D trace runs oscillators, noise and external preamp → mixer → filter/cutoff → amplifier → main output. The source verifies the feedback return and standalone FX leg, which retain their source behavior.

This source-only pass used the existing Mac group lease. It included no Cargo build, GUI, GPU work or critic contact. The later review commit needs checksums covering every surface proof plus the live source replay and runtime logs.
