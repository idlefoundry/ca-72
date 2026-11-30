# Basalt Strata source and 2D handoff

This is the CA-72 themed source and 2D package for the eventual preview,
with every editor surface in scope. The frozen [brief](brief.md) at
`f41270bd68e605e07daa633288b4da4603f5ce00` remains the parent on
`ui3d/ca-72/themed-basalt-strata`. Its source is
`a561a27e135c699823a4360534b3fca5af26348a` from `origin/main`.
The commit containing this handoff is the package's exact evidence revision.

## Drawings

- [Expanded plug-in at stock size](proofs/default.svg),
  [compact](proofs/compact.svg) and [standalone](proofs/standalone.svg).
- [Every surface and its state requirements](surfaces.md), with links to all
  lower page and overlay specimens. The representative physical states and
  the dormant PHONES fixture are in the [part study](proofs/part-study.svg).
- [Same-scale placement comparison](proofs/source-comparison.svg) and
  [per-control coordinates and hit-shape basis](proofs/placement.tsv).
- [Reference research](references.md) and [reusable material recipes](materials.toml).

The proposed changes keep the stock frame and the lower coordinate system.
Upper controls can translate their existing hit bodies. The upper palette and
flush contacts make the signal path readable without arrows, numbering or
graphic traces. The material recipes are reversible starting values.
The vector captions use the stock URW Gothic ink bounds and display specimens
use source dot patterns and seven-segment patterns. Readouts, lamp fill,
selected states and transient cables belong to runtime layers. The drawings
use neutral control bodies. Dial numbering, tick geometry, popup font shaping
and compound selector legend hits still need comparison with the actual
compositor. The dormant PHONES location retains its legend.

## Audio and control route

Oscillators 1–3 and the noise generator feed switched mixer channels. Host
external input and the voice's feedback enter the external preamp and its
mixer channel. The mixer feeds the ladder, then the VCA, then the stereo voice
sum. Feedback leaves the voice on the VCA side. A–440 also enters at the VCA,
even though its switch sits in the performance band. DRIVE acts on the filter
path. Filter modulation, keyboard tracking and filter contour act on filter
control. Loudness contour acts on the VCA. The stereo sum uses MAIN OUTPUT
gain, AUTO GAIN correction and POWER fade. Standalone FX follows the synth
and its meters. ARP acts on notes upstream of voice audio. MOD MIX takes
oscillator 3 and noise as modulation sources. Live LFO, MACRO, EXP and velocity
routing use the editor's control assignments.

[Front mix and feedback](../crates/ca72/src/voice.rs#L1827),
[filter and VCA](../crates/ca72/src/voice.rs#L2915),
[output gain and fade](../crates/ca72-plugin/src/engine.rs#L3502),
[standalone FX](../crates/ca72-plugin/src/lib.rs#L1159).

## Verification

Both required skills and all synchronized inputs matched the overnight
checksums. The [source replay log](source-replay.log) and every drawing are
covered by [the evidence checksums](evidence.sha256). The source generator
verified 48 upper layout IDs against official layout TOML with zero missing
or extra IDs, 49 stock-shaped upper hit bodies inside the panel with zero body
overlaps, 12 plug-in and 13 standalone rail buttons, and the 44-key geometry.
Ten upper fixture placements are listed in the placement table. The 449
records in the synchronized planning inventory belong to the Flight Director
snapshot. They serve as lower geometry inputs and give no completeness count
for Basalt Strata. Rail and overlay geometry were taken from editor source.

All 27 SVGs parsed with unique IDs and local glyph references, replayed byte
for byte and rasterized on CPU at 1380 px wide. The default and comparison were
also rasterized at 3840 px. The replay checked clearances of the 74 tracked
upper captions using their ink boxes. The smallest gap was 0.556 of the smaller
caption's ink height. Visual comparison used the vector outputs at both
scales, and sampling verified 21 knob centre placements in both arrangements
at both widths. The upper caption measurement is scoped to the tracked
engraving labels. Lower readout and overlay states will need their own
production fit checks.

Run from this worktree with Python 3.11+, `uv` and `rsvg-convert`. Point
`dot_source` to the exact `91faf69ae98045b9c1d3b4846c7831262353be98` checkout
of plugin-kit's `crates/plugin-kit-materials/src/lib.rs`. The script writes
a new temporary directory or accepts a fresh output directory as argument
two. The alternate synchronized inputs path is `CA72_THEME_INPUTS`.

```sh
shasum -a 256 -c design/evidence.sha256
design/replay-proofs.sh "$dot_source"
git rev-parse HEAD
git ls-remote origin "refs/heads/$(git branch --show-current)"
```

## Skill gates

| Section | Evidence at this revision |
| --- | --- |
| §1.1 and §4 | Static upper ID equality, geometry and duplicate checks. Runtime `Params::param_map()` reconciliation, canonical manifest, required red/green completeness test, Blender export and per-control render and interaction remain pending. |
| §1.2 | All source surfaces inventoried with state requirements. Named editor surface drawings and part studies are available. Individual interactive states remain pending. |
| §1.3 | Two scales of 2D vectors were inspected. Native Cycles 4K renders, same-rig hero and close-up crops remain pending. |
| §1.4 | §6 evidence is below. |
| §1.5 | Panel tests, completeness test and clippy remain pending. |
| §1.6 | The theme branch carries the package and preserves the frozen brief in history. |
| §1.7 | Independent concept and full-build reviews remain pending. |
| §1.8 | This handoff and checksummed vector package cover the source pass. The full report still needs rendered images and both critic decisions. |

| §6 item | Evidence |
| --- | --- |
| 1. Material realism | Recipe and five references recorded. Render proof pending. |
| 2. Same-scale references | Stock and theme 2D placement compared. Same-scale modeled parts and finish comparison pending. |
| 3. Sprite borders | Atlas and alpha proof pending. |
| 4. Shadows and engraving | Vector ink and body review completed at stock width. Actual shadow check pending. |
| 5. Continuous lighting | Single-rig requirement recorded. Luma and calibration checks pending. |
| 6. Static/dynamic split | Neutral SVG wells and controls inspected. Exported plates and live dynamic separation pending. |
| 7. Knob motion and detents | Selector placements and source response symbols shown. Interaction and sprite interpolation pending. |
| 8. Lamp brightness | Lamp wells and illustrated parts shown. Linear-light controls and measured steps pending. |
| 9. All states | State matrix and representative 2D parts, including depressed and released keys. Full state exports pending. |
| 10. Type | Stock outlines, scoped 0.556 cap-height minimum and native display glyph specimens. Final 4K glyph centring and all dynamic text pending. |
| 11. Proportions | Symmetric outer trim and stock rail widths, with inset cap labels in the vector. Physical trim and bezel proof pending. |
| 12. Stray geometry | Flush layer recipe. Scene inspection pending. |
| 13. Native 4K | 3840-wide SVG raster for placement comparison. Native 3D export pending. |
| 14. Lower panel room | Full stock lower frame retained and inspected. Full render validation pending. |
| 15. Linux host editor | Editor-mode check is outside the preview target. |
| 16. Performance | Idle and drag measurements pending. |
| 17. Signal flow | Source and placement trace documented above. Independent reading pending. |
| 18. Completeness | Static numbers above. Full §4 proof pending. |

This source pass used the existing grouped Mac fleet lease and a CPU-only
SVG replay. No native plug-in, Rust build or tests, live workspace, GUI,
Blender, critic round or release operation was part of the pass.
