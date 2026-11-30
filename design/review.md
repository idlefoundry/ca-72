# Ligne Claire Explorer source and vector handoff

This is the CPU-only source and vector assignment for the themed CA-72 preview.
The review target is the head of
`ui3d/ca-72/themed-ligne-claire-explorer-moebius-school`. The adjacent
evidence directory names the exact commit and has its own checksums.

The manifest accounts for **458 roles, 155 mapped parameter IDs, 319 roles
without a parameter, and 3 source exclusions**. The static source replay
checked the parameter declarations including the four LFO groups, the 117 panel
declarations, and the retained and corrected non-parameter source roles.
It reported zero missing, duplicate, extra, or unmapped entries in that
comparison. The widget catalogue distinguishes data-backed roles from fixed
positions. The Rust gate is staged for live `Params::param_map()` validation.

The drawings keep the expanded 1380 px default and both 1380 px and 860 px
compact windows. Stock and themed coordinates are recorded at those widths.
The default-height layout uses the source's 3108 × 1775 drawing and the compact
layout ends at y = 1041. The 3840-wide rasters are rendered directly from the
vectors at those ratios. The native preview can evaluate its final dimensions
when the Cycles compositor is wired.

## Evidence and replay

On Legion, use a fresh directory under
`~/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/` and provide a
plugin-kit Git store containing the revision locked by CA-72.

```sh
PYTHONDONTWRITEBYTECODE=1 bash design/source/replay.sh \
  "$HOME/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/recheck" \
  "$HOME/Projects/Code/plugin-kit-agent"
```

The replay uses Python, Pycairo, Fontconfig, rsvg-convert, and ImageMagick.
It produces the source-position drawings, the themed proofs, close-up crops,
the linked stock/theme comparison, source and raster replay logs, and a
checksum manifest. `placement-comparison.tsv` records compared rectangles.
`host-profiles.tsv` records fixed rectangles across the expanded and compact
host/FX profiles. Transient overlays and clipped drawers use the original
view and state examples listed in [surfaces.md](surfaces.md).

The geometry keeps source circular targets and keyboard outline precedence in
the runtime design. Keyboard white-key AABBs include the notches, and the real
point test uses the notched shapes and prioritizes accidentals. Margins around
the MACRO knob and its jack intersect in their source hit envelopes, with
knob geometry checked first. Screen and overlay rows can also intersect their
source-inherited base layer. The view precedence and resolved hit id still
require the native replay. Text outlines use URW Gothic for section heads and
Liberation Sans for English legends. Display bitmaps, seven-segment masks,
waveform/filter pictograms, and printed note shapes come from CA-72 and its
locked plugin-kit. Vector travel is a sketch with numerical targets. Menu
widths and runtime status, choice, and row contents are illustrative where
they depend on source font metrics, installed devices, or the user's library.

The staged Rust inventory reuses the source reader brought forward from
GitHub commit `234fa53ddd2d92d583a721b87d03c892b05fc5c6` on the
Deep-Space Freighter branch. It opens the theme pack through `Look::open`,
compares the Arrangement control targets, walks `Params::param_map()`,
rejects an empty manifest, and names missing or duplicate roles. The inherited
template keys were checked against this checkout. The audit added the
standalone Refresh, both picker footer actions, the status and realtime
warning, the first-use ULTRA dismissal, inert GLIDE/DECAY jacks, and the FX
rescan row. It replaced an old FX confirmation placeholder with the source
replacement-mode heading.

When the render-stage assignment authorizes native checks:

```sh
cargo run -p ca72-panel --example check_pack -- design/pack
cargo test -p ca72-plugin --test panel_3d_inventory -- --nocapture
cargo test -p ca72-panel
cargo clippy -p ca72-panel -p ca72-plugin --all-targets -- -D warnings
```

The tests above and all Cargo commands are pending. Rust formatting and
`git diff --check` are part of the source replay. Use the existing preview
examples, `tools/panel-3d/studio_rig.py`, and the locked plugin-kit for the
next stage. Reconcile any count or geometry difference from the live inventory
before freezing a native review commit.

## §1 completion audit

| Requirement | State |
|---|---|
| 1. Every control present | Static source and vector identity comparison passed. Live Rust check and scene, pixel, and interaction coverage pending. |
| 2. Every surface and state | Source-vector proofs and state lists present. Complete state captures and interaction pending. |
| 3. Native full-size renders and crops | Direct 4K vector rasters and close-ups available. Native Cycles renders pending. |
| 4. Visual checklist | Source-vector findings below. Native material, animation, and performance checks pending. |
| 5. Tests and builds | Source replay and formatting only. Cargo, panel tests, and Clippy pending. |
| 6. Commit and push | Theme branch only. Verify evidence SHA against the remote head. |
| 7. Independent concept and full-build PASS | Pending. The orchestrator owns critic launch after native concept evidence. |
| 8. Final report | This handoff covers the assigned stage. The final §8 report requires the native surface proofs and critic reports. |

## §4 verification

| Check | State |
|---|---|
| 4.1 and 4.2 canonical inventory and mapping | Compared the declared parameter set and 117 panel IDs against the manifest. Verified source and theme hit-envelope sizes match, theme upper targets stay on the face, and the 53 upper rectangles do not intersect. Recorded overlay and dormant states separately from actionable targets. |
| 4.3 source check | Authored the live Rust test. The source-vector replay verifies byte-for-byte regeneration of the manifest and skin-pack layout. Native source replay is pending. |
| 4.3 scene check | Pending GLB, atlas, and sprite-name verification. |
| 4.3 render check | Compared independent 4K and default vector rasters and reviewed both scales. Native pixel difference, exact hit masks, and compositor centre checks remain pending. |
| 4.3 interaction check | Read editor dispatch and drawer, menu, and state conditions. Native event replay remains pending. |

## §6 visual audit

| Item | Finding |
|---|---|
| 1 · Materials | Pending native. The swatches and roughness targets are in [materials.md](materials.md). |
| 2 · Same-scale comparison | Vector comparison made at 1380 px against the shipped reference. Native part comparison pending. |
| 3 · Atlas squares and overlap | Pending native atlas and alpha-border checks. |
| 4 · Shadow legibility | Vector caption clearance checked at both review scales. Cast-shadow clearance pending. |
| 5 · Common rig and seams | Flush jigsaw seams visible in the vector image. Shared-rig luminance, grade, and border measurements pending. |
| 6 · Static and dynamic | Expanded and compact static vector exports omit live digits, selected states, routing and the animated aperture. Unlit hardware and inert fixtures remain. Native layer proof pending. |
| 7 · Knob motion and selector detents | Travel and position samples appear on the parts board. Continuous blend and small-gesture replay pending. |
| 8 · Linear lamps | The parts board shows four brightness samples and the source lamp assets. Linear-light interpolation and spill pending. |
| 9 · Physical travel and states | Same-projection vector key and button studies show hinge and cap travel. Complete native state capture pending. |
| 10 · Text | Outline bounds centre cap legends, and recorded neighbouring captions clear the half-cap criterion. Source display and symbol samples are present. Native 4K centring, font parity and readout replay pending. |
| 11 · Proportions | Vector rails use matching margins and full source hit dimensions. Compared the 4K and default positions. Native proportions pending. |
| 12 · Stray geometry | Vector plates sit flush. Native modelling has yet to be inspected. |
| 13 · Native 4K | Direct 3840 px vector rasterization checked. Cycles export and compositor density pending. |
| 14 · Lower-space budget | Source-height vector examples show the lower pages and actual drawer depths. Native window check pending. |
| 15 · Linux host | N/A for the preview target. |
| 16 · Performance | Pending idle damage and active 4K dragging checks. |
| 17 · Signal-flow trace | In the vector proof the ochre oscillator and noise section leads into the coral mixer, then the cerulean ladder, loudness VCA, and main output. The dashed branch returns the voice signal before main volume into the external-input mixer channel. The standalone adds available hosted FX after the synth output. |
| 18 · Completeness | Static counts above. Live Rust, scene, render, and interaction checks pending. |

The orchestrator's next stage is the native concept proof and independent
review. No owner decision arose in the source assignment.
