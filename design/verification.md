# Streamline Broadcast draft evidence

This is the CPU-light source-and-drawing delivery for the themed CA-72 preview. The
brief was committed first as `1d60a116`. The worktree started from
`a561a27e135c699823a4360534b3fca5af26348a`, the fetched `origin/main`.
The stage's proof consists of this directory and its checksums. See
[the brief](brief.md), [surface list](surfaces.md), [position comparison](placement.tsv),
[plotted upper positions](upper.toml), [material recipes](materials.toml), and
[check output](draft-checks.txt).

## Source comparison

The checked-in SVGs use a 3108-unit-wide drawing with the stock rail break at y=925
and lower bay at y=1041. The SVG sizes are 1380 × 788 expanded, 1380 × 462 compact
and 860 × 288 minimum compact. These are vector drawings of the stock editor envelope.
During the native preview pass, explicitly reconcile that stock aspect with the
existing 3D preview's 3840 × 1135 upper and 3840 × 2096 full formats. Check the same
anchors and glyph bounds at both scales.

`placement.tsv` is keyed by snapshot ID. It records source parameter ownership and
states to prove, the snapshot position, independently checked live coordinates where
available, and the proposed position. Live boxes rely on the source formulas and
official arrangements for upper primary hits, both resize placements (compact in the
drawing and expanded in the table), rail, standalone corner, KEYS and preset action
caps. For selectors, the box describes the primary hit and leaves the secondary
legend regions to the live replay. The rail table uses the standalone variant as does
the snapshot. The SVG rail variants come directly from the plug-in and standalone
arrays. Lower source footprints outside the directly compared set use the snapshot,
with runtime row templates left open. The stock dimensions for hands-on controls are
the minimum. Visual bodies can be smaller so captions and shadows have clearance.

The lexical comparison reads the actual `Ca72Params` struct and its nested LFO
structs and compares IDs with the snapshot and exclusions. Results are 158 declared
IDs, 155 mapped, three exclusions. The 449 inventory entries are unique. These
numbers apply to the snapshot and declaration comparison. The 117-entry live
`CONTROLS` iterator, actual `Params::param_map()`, dynamic view instances and the
new §4 Rust completeness test still need a compiled replay. Use the existing
`Arrangement::read`, `every_control_operates_a_parameter` and editor hit-test
patterns. Fail the completeness test with the IDs and surface/state involved.
The missing Audio & MIDI REFRESH row illustrates why the snapshot alone cannot
establish completeness.

## Drawings

| Proof | Contents |
|---|---|
| [Default expanded](drawings/default-expanded-1380.svg) | Plug-in upper, rail, wheels and GLOBAL |
| [Compact default](drawings/compact-1380.svg), [compact minimum](drawings/compact-860.svg) | Plug-in upper, rail and compact grip |
| [Plug-in rail](drawings/rail-plugin.svg), [standalone rail](drawings/rail-standalone.svg) | Separate source rail branches |
| [Standalone expanded](drawings/standalone-expanded.svg) | TEMPO, TYPING, MIDI and PANIC on the shell, FX on the rail |
| [KEYS](drawings/keys.svg) | 26 natural and 18 sharp keys with source offsets and octave headers |
| [LFO and MACRO](drawings/lfo-macro.svg), [EXP](drawings/expression.svg) | Lower plate footprints |
| [ARP overlay](drawings/arp-overlay.svg), [FX and pin overlay](drawings/standalone-fx-overlay.svg) | Right-bay drawer studies |
| [Preset overlay](drawings/preset-overlay.svg) | Source glass and action cap layout, separate sample dot-glyph layer |
| [Settings menu](drawings/settings-overlay.svg), [Audio & MIDI](drawings/audio-midi-modal.svg) | Representative source menu and modal, with empty value wells |
| [Parts and display glyphs](drawings/part-and-glyph-study.svg) | Natural and sharp key travel, other physical forms, source dot-matrix and seven-segment samples |

## Material and display carry-forward

Read the recipe hex values through `studio_rig.hex_to_lin`. Scale procedural textures in
object space, in metres. The shell and face use a low-contrast filled-phenolic signal
in base colour and roughness, with soft microbump and broad edge normals. Keep their
coat weight at zero. The nickel is a metal shader with a low-amplitude, directional
finish. Orient its tangent along each rib and along the wrap of the trim. Use a shallow
relief so the route reads under a normal camera without casting over captions. The
cream ink is opaque and smooth enough to keep small lettering clear. Glass may carry
a soft reflection outside the glyph area. Keep the same wardrobe across the rail,
bay, drawers and modals. Confirm material contrast under the fixed split diffuse/glossy
studio rig in `tools/panel-3d/studio_rig.py`, AgX and one grade for all parts.

Build the rib junction and shoulder radii as original geometry, with a single
blended junction where the three oscillator lanes meet the sum. Seats stay at
the panel, with no platform under the knobs. Match real switch states and their
hinge, with the cap clear of its print. Reuse the existing QUALITY internals and
lamp behaviour. The named parts study is a flat silhouette comparison. Native proof
needs same-rig views of every physical part, including released and depressed naturals
and sharps, and a separate dormant PHONES study.

The draft caption metric uses Liberation Sans Bold at 90% horizontal scale.
Pillow font bounds supply vertical centres and approximate gap checks for the listed
upper and rail captions. The final type can change once measured against the same
targets. Use the pinned `plugin-kit-materials::font::glyph` masks where the live
dot matrix is present and `strip::worn::seven` for numeric strips. The upper drawing's
four-/six-position tick groups do not yet carry all stock waveform, range and filter
legends. Full set, secondary hit regions, states, and 4K text measurements need the
actual scene and runtime compositor.

## Gates

| Skill §1 | Status |
|---|---|
| 1. All controls and §4 | Snapshot reconciliation and primary upper bounds pass. Compiled source, native scene/atlas, render pixels and interactions pending. |
| 2. Every surface and state | Inventory and representative drawings delivered. Native states and remaining runtime surfaces pending. |
| 3. Native 4K and 1:1 crops | Pending. Drawings are SVG. |
| 4. Render checklist | Individual scopes below. Render evidence pending. |
| 5. Panel tests, completeness test, clippy | Pending. This pass used source inspection and Python only. |
| 6. Theme branch | Draft committed and remote SHA verified at handoff. |
| 7. Independent concept and full build reviews | Pending. Concept needs native proof and live-source replay before the orchestrator dispatches review. |
| 8. Final build report | Pending. This file records the source-draft evidence. |

| Skill §6 | Draft evidence or remaining proof |
|---|---|
| 1. Materials | Recipes provided. Inspect same-rig phenolic and nickel. |
| 2. References | Four period/fabrication references in brief. Same-scale comparison pending. |
| 3. Atlas borders | Native shadow calibration and alpha samples pending. |
| 4. Shadow legibility | Caption zones planned. Inspect actual casts and print at both sizes. |
| 5. One light | Shared rig named. Measure the render and seam brightness. |
| 6. Static vs dynamic | SVG main plate omits live values and selected states. Check native plate and separate runtime layers. |
| 7. Knobs and detents | Source detent count sketched. Atlas blend and input replay pending. |
| 8. Lamps | Recipe and source fixtures. Multi-brightness compositor proof pending. |
| 9. Every state | Required states listed in placement table. Key travel silhouetted. Native states pending. |
| 10. Text | Metrics for drawn upper/rail captions and source glyph samples. Native glyph centring, clipping and gaps pending. |
| 11. Proportions | Symmetric shell edges, source-size rail targets. Inspect final bezels and rail print. |
| 12. Geometry | Shallow ribs and no raised secondary decks in draft. Native scene inspection pending. |
| 13. Native 4K | Pending. Compare measured 4K/native default placement. |
| 14. Lower panel | Stock bay footprint and multiple page drawings. Native fit pending. |
| 15. Linux host | N/A for preview target. |
| 16. Performance | Dirty rectangles and idle/drag measurement pending. |
| 17. Signal flow | In the drawing, the three oscillator ribs converge at MIXER with noise and external input. The common rib passes FILTER, AMPLIFIER and OUTPUT. In source, standalone FX follows the synth. Confirm with independent reviewer on native concept. |
| 18. Completeness | §4 lexical comparison only. All live gates pending. |

When the native concept is approved for review, include every surface proof and the
source-replay log in the checksum list at that review commit. Keep large outputs on
the designated artifact storage. Supply the source scene and manifest, the native and
default-size comparisons, named part studies and the exact replay command to the
orchestrator. Concept PASS must precede full-build work.

## Re-running the drawing checks

Run from the isolated theme worktree with Python 3.11+, Pillow and Liberation Sans
Bold. The glyph source is the `plugin-kit-materials` checkout at
`91faf69ae98045b9c1d3b4846c7831262353be98` from the worktree's Cargo.lock.

```bash
python design/draw_draft.py \
  ~/plugin-ui-themes/inputs/inventories/ca-72.toml \
  ~/.cargo/git/checkouts/plugin-kit-18c194b6c1504a54/91faf69/crates/plugin-kit-materials/src/lib.rs
sha256sum -c design/proof.sha256
```
