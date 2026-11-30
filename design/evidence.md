# Ulm Bench source and drawing handoff

CA-72 themed preview, all surfaces, from `origin/main` at
`a561a27e135c699823a4360534b3fca5af26348a`. The design brief was committed first.
The files below are the package for the orchestrator's live verification and concept render.

- [Face proof](proof-face.svg) includes the expanded plugin and the compact standalone, plus
  the compact plugin rail and grip. The filled keys show active pages and the small rail dots
  show activity on closed pages.
- [Lower-page proof](proof-pages.svg) shows the keyboard, LFO and macros, expression, arpeggiator
  and standalone effects with the pin drawer open.
- [Overlay proof](proof-overlays.svg) shows preset browsing and rename, routing and value entry,
  settings and nested choices, the effect list, and standalone Audio/MIDI.
- [Control draft](controls.toml) and [surface inventory](surfaces.md) document positions,
  hits, parameter aliases, expected states and source anchors.

The face traces oscillators, noise and external input into the mixer, then the filter,
amplifier and output. Standalone FX follows the synth output. A thin feedback return feeds
the external mix. Oscillator modulation, filter and loudness contours sit along the warm-grey
row under the audio stages.

## Reproduce the 2D checks

```sh
sha256sum ~/plugin-ui-themes/inputs/inventories/ca-72.toml
python3 design/draw_ulm.py
git diff --check
```

The shared input SHA-256 is
`939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f`.
The generator checks 449 unique IDs and element names against that local snapshot, with
155 distinct mapped parameter IDs, 310 placement entries without a parameter ID, and
three documented exclusions. It checks the rectangular bounds within each non-key surface
and the tested shared views, including both rail variants. The proof draws 44 keys using
the snapshot offsets and the source rule for white-key notches. Runtime hit priorities,
conditional controls, selector-legend hits and the published parameter list require the live
checks. The 310 entries include indicators, aliases and runtime templates.

At the official fallback width of 1380 logical pixels, the expanded window is 788 px high and
compact is 462 px. The generator centres the proofs' lettering using Liberation Sans glyph
boxes and measures horizontal fit. There are 575 measured legend placements across the three
sheets. Some representative matches
are below. The clearance column is the total of the left and right space within the allotted
label width.

| Legend | Type size (px) | Glyph height (px) | Advance (px) | Clearance (px) |
| --- | ---: | ---: | ---: | ---: |
| Contour | 11.99 | 8.44 | 42.65 | 32.83 |
| Osc 3 timed | 11.54 | 8.44 | 61.59 | 13.89 |
| White / Pink | 11.10 | 8.10 | 59.22 | 16.26 |
| Quality window | 10.66 | 9.99 | 71.67 | 17.14 |
| Global on the active rail | 10.21 | 7.55 | 31.78 | 14.40 |
| Keyboard range, F2 – C6 | 10.66 | 7.55 | 37.91 | 116.61 |
| Feedback return to external mix | 11.54 | 8.44 | 162.34 | 28.58 |

The palette in the [brief](brief.md) gives off-white and warm grey relative sRGB luminances
of 0.848 and 0.549, versus 0.082 for the cap. Secondary ink has 8.56:1 contrast against
off-white and 5.71:1 against warm grey. For the Cycles swatch test, start with sRGB-decoded
base colours, reuse `studio_rig.py` and sample the same rig across the seam and at each edge.
Suggested acceptance targets under AgX are a separation of at least 0.12 relative luminance
between the plates and 0.20 between warm grey and the caps, secondary lettering at 4.5:1 or
greater, and no unintended grade jump across a join of the same material. Verify the separate
amber display and fixture values under the same grade before freezing the material inputs.

## Verification still scheduled

**§1.** The source and drawing package is committed to the theme branch. The three SVGs
represent the specified pages and overlays. The integrated preview, live completeness test,
native 4K renders and crops, state coverage, panel tests and Clippy, plus independent concept
and full-build reviews still need to run.

**§4.** Extend the existing `a_layout_places_every_control_once_and_only_the_panels`,
`every_control_operates_a_parameter` and `every_control_is_found_at_its_centre` cases around
the theme manifest. Walk `Ca72Params::param_map()` and `ca72_panel::controls::CONTROLS` and
compare with the actual editor hits, including non-parameter surfaces. Reconcile the pending
live/template bounds in the surface inventory, prove the test rejects an incomplete manifest,
and run it against the filled one. Once the skin adapter is available, run
`cargo run -p ca72-panel --example check_pack -- <pack>`. At export, check every element and
state against its object and atlas entries. In the preview, verify the hit regions and pixels,
including selector legend clicks, and exercise every control and state.

| §6 item | Evidence available and next check |
| --- | --- |
| 1. Materials | Palette and roughness recipes specified. Inspect Cycles hero and close crop for plausible enamel and matte caps. |
| 2. Theme references | Four museum and archive sources in the brief. Compare the hero with reference details at comparable scale. |
| 3. Atlas borders | Run shadow cleanup and verify zero alpha on all cell edges. |
| 4. Shadows | Flat sample lettering inspected. Check the rendered legends around every body and penumbra. |
| 5. Lighting and seams | One rig and grade specified. Measure enamel and grey across joins and inspect the calibration edges. |
| 6. Static face | Dynamic elements identified in the inventory. Inspect the export for baked cables and lit fixtures. |
| 7. Controls | Snapshot carries state names. Test smooth knob interpolation, locked shadows and detent click/scroll/drag. |
| 8. Lamps | Existing animated QUALITY treatments identified. Inspect linear-light brightness strip and bezel retention. |
| 9. Pressed states | Flat C3 sample. Render pressed key hinge and button travel, all other control states and state combinations. |
| 10. Text | Default-width flat glyph measurements above. Measure centring at native 4K within 1 px and check real CA-72 display glyphs. |
| 11. Proportions | Equal 14-unit rails and default envelope in the proof. Verify final caps, glass and hit areas at scale. |
| 12. Stray geometry | Flush planes specified. Inspect modeled caps, seats and the assembled side edges. |
| 13. Native 4K | Export a 3840 px wide preview and inspect native crops. Draft envelope scales to about 3840 × 2193 expanded. |
| 14. Lower bay room | Default envelope allocates about 326 px to the lower bay. Inspect each 4K page with its rail and clipped states. |
| 15. Host editor | N/A for the preview target. |
| 16. Performance | Verify idle and drag with the existing dirty-rect compositor and measure sustained dragging at 4K. |
| 17. Audio path | Trace is visible on the face proof. Recheck on the hero and with the concept critic. |
| 18. Completeness | Snapshot mapping checked above. Live §4 checks and exact counts remain scheduled. |

The SVGs are flat drawings with sample display values. The quick concept hero and independent
concept review are next. Full modeling, exports and the independent full-build review follow
the concept gate.
