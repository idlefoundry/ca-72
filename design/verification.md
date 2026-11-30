# Drawing pass verification

Worktree base is origin/main at a561a27e135c699823a4360534b3fca5af26348a.
The brief and four references were committed first in 600b1f3. The 26 synced inputs checked
against overnight-checksums.sha256 from the home directory, including the two local skills and
the exact canonical entry. This is the CPU-light drawing pass under shared fleet lease 3ea4dfc7b4.

## Reproduction and results

Run from the theme worktree root using Python 3 with Pillow and the pinned plugin-kit-materials
source in the local Cargo source cache.

~~~sh
python design/draft.py --kit-source "$HOME/.cargo/git/checkouts/plugin-kit-18c194b6c1504a54/91faf69/crates/plugin-kit-materials/src/lib.rs"
sha256sum -c design/draft-checksums.sha256
~~~

The generator writes [SVGs](drawings), [placements](placements.tsv) and [snapshot exclusions](planning-exclusions.json).
Its exact output is in [draft-checks.txt](draft-checks.txt). The separate [file checks](drawing-checks.txt)
cover geometry equality at default and minimum width, compact cropping, and example-state isolation.
The [checksum list](draft-checksums.sha256) includes all SVGs and both logs.

- Snapshot audit found 449 unique record IDs and snapshot element names. The declaration comparison
  found 158 unique host parameter IDs including nested LFO parameters, 155 mapped by the snapshot and
  three excluded with reasons. This is a source-text check against the synchronized planning inventory.
- Fifty-three upper centers and four standalone header centers differ from the prior theme’s snapshot.
  The default drawings use the current official layout with its 130-unit top offset, and the current
  mirroring rule for standalone TEMPO. The 14 standalone rail centers and 15 ARP centers agree with
  the snapshot. Rail hit areas include the source margins the planning snapshot did not include.
- The table records 130 snapshot placements tied to current source geometry or bounding formulas.
  The other 319 retain planning coordinates pending the authoritative Rust replay. It records the
  standalone Refresh action revealed by current source, plus three new theme indicators. The key
  bounds are bounding boxes for placement. The source-shaped natural key polygons and accidental
  offsets in the drawing preserve their notches and spacing. Do not use the bounding boxes to hit test.
- Default 1380×788, compact 1380×462 and minimum 860×491 SVGs use the same stock drawing grid.
  The default drawing’s 98 caption positions were measured with the bundled URW Gothic Demi
  font metrics. The drawing’s smallest excess above the half-cap-height rule is 6.25 drawing units,
  about 2.78 pixels at stock width. SVG text uses the matching installed family. The displayed
  results on a viewer with a substitute font need a separate inspection.
- The example ARP overlay uses the current segment encoding, pitch and slant. The preset and FX
  drawer examples use the pinned plugin-kit dot glyph rows. The static plates have blank readouts,
  neutral hardware and unlit meter slots. The mode, detent, modulation and pressed values belong
  to overlays or atlases. The dial and routing studies depict example states in their own SVGs.

## Signal-flow decisions

The main dial reads sources → mixer → filter → amplifier → output. The standalone dial puts
SYNTH OUT before FX, with channel meters after FX. Oscillators and noise feed the mixer, with
external input entering via its preamp. The dashed return connects the amplifier side back
to the mixer's external-input path, used only with the source feedback conditions. Filter
and loudness contours feed their own stages. POWER, QUALITY, tuning and the performance controls
are visually separate from the main audio path. A–440 is the existing reference tone on the
voice back end, not a source oscillator feeding the mixer.

Trace sources in crates/ca72/src/voice.rs (FrontPart, BackPart and the closed feedback path) and
crates/ca72-plugin/src/lib.rs (block output and standalone FX). The peak published by the latter
is a single pre-FX peak across output channels. The two final-output meters require real
per-channel output data from the preview harness, measured downstream of the standalone FX path
when present. The moving bar is a signal-flow illustration gated by activity. It implies no
per-stage peak measurement or added routing.

## Remaining gates

| Skill requirement | Drawing pass evidence | Pending |
| --- | --- | --- |
| §1.1 and §4.1–4.3 | Declaration and snapshot comparison, source placement table and selected geometry checks | A live canonical manifest and Rust completeness test using Params::param_map(), Arrangement and editor targets. Run it against empty and complete manifests. Verify named scene elements, atlas states, rendered pixels, compositor centre hits and every interaction. |
| §1.2 | All source pages and overlay families indexed in surfaces.md | Native, interactive proofs of all surfaces and control states, including menus that have only stock source and inventory evidence here |
| §1.3 | Default/compact SVGs and a vector part sheet | Native 4K plates by surface, default-size inspections and 1:1 crops of physical parts, lettering, glow and seams |
| §1.4 and §6 | See per-item status below | Visual and interaction checks on native output |
| §1.5 | Python drawing and file checks | Panel crate tests, completeness test, clippy and preview interaction run |
| §1.6 | Two isolated theme commits | The handoff carries the exact verified pushed draw-pass SHA |
| §1.7 | Independent review remains pending | Orchestrator launches the concept critic at the frozen render commit, then the full-build critic at its exact commit |
| §1.8 | Drawing handoff, paths and checksums | Full report with native images and critic reports |

| §6 item | Status |
| --- | --- |
| 1 Materials | Starting recipes written. Real metal, matte polymer and glass under the rig pending. |
| 2 References | Four sources researched and assigned to parts. Same-scale native comparison pending. |
| 3 Atlas borders | Pending export and alpha checks. |
| 4 Shadows | Caption spacing measured in vector. Cast-shadow legibility pending. |
| 5 Seams and lighting | Shared rig specified. Seam luma, edge band and grading checks pending. |
| 6 Dynamic separation | Static SVGs and examples checked by group IDs. Native plate pixel comparison pending. |
| 7 Continuous and detented controls | Source interaction reuse specified. Native blend, fine drag, click and scroll checks pending. |
| 8 Lamps | Source fixture behavior and linear-light plan documented. Brightness strip pending. |
| 9 Travel and states | Neutral geometry and example key travel drafted. Same-rig pressed/released, lamps and selector coverage pending. |
| 10 Display text | Source glyphs sampled and caption placement measured. Native 4K/default render alignment and full text legibility pending. |
| 11 Proportions | Symmetrical 15-unit trims and source rail hit geometry checked. Native cap and bezel proportions pending. |
| 12 Geometry | Single panel plane and simple machining specified. Scene inspection pending. |
| 13 Density | 6144-wide texture recipe. Native 4K allocation, render and detail check pending. |
| 14 Lower bay | Stock width and height preserved in the SVGs. Native drawer and lower-state review pending. |
| 15 Host editor | N/A at preview target. |
| 16 Performance | Preview compositor, dirty regions and zero idle work pending. |
| 17 Signal flow | Source-aligned drawing trace above. Independent reading pending. |
| 18 Completeness | Draft cross-check only. Full §4 checks pending. |

This pass used source reads, Python data and SVG checks only. No Blender renders, GUI, Cargo builds/tests,
outside checkout edits or critic work were performed. The shared group lease remains available to its other jobs.
