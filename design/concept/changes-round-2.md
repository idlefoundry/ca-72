# Pneumatic Works · concept round two

The round-one report and its crops are preserved under
`~/plugin-ui-renders/ca-72/pneumatic-works/concept-1/critic/round-1/`.
Round-two evidence is under `~/plugin-ui-renders/ca-72/pneumatic-works/concept-2/`.
The canonical theme entry and frozen brief are unchanged.

| Finding | Change | Round-two evidence |
| --- | --- | --- |
| 00 · Standalone settings coverage | Production draw, pointer dispatch and keyboard action activation use the same action definitions, button bounds, focus order and menu geometry. The nine rows use the source labels and bounds. Inventory now includes Refresh and the two pointer-operated menu page actions, records read-only status, and drops the old Tempo Source entry. The standalone dialog has a Tempo row with an immediate value change. | `native-dialog/`, `plates/standalone-settings*.png`, `checks/standalone-tests.log`, `checks/completeness-filled.log` |
| 01 · Brass reads as wood | Gold-brown metallic response, satin anisotropy and concentric roughness on turned caps. Grain stays on the oiled walnut. | `hero.png`, `crops/walnut-and-brass.png`, `crops/iron-and-flanged-mixer.png` |
| 02 · Crowded scales | Staggered mixer pots, increased oscillator frequency spacing, separated loudness dials and reorganized filter captions. KEY CONTROL moves below the contour scales. | `default-pack.png`, `default/keys.png`, `crops/filter-and-cloth.png` |
| 03 · A-440 and feedback pipe clearance | A-440 enters through the outboard channel with an upward direction mark. The separately marked feedback return taps the voice output before the sum. | `hero.png`, `crops/manometer-and-feedback.png` |
| 04 · Legend density at editor width | Increased the physical glyph sizes and used the product font and native scale glyphs. Kept the default 1380 px and native 3840 px review sizes. | `default/keys.png`, `default-pack.png`, `checks/caption-mesh.tsv` |
| 05 · Cap caption centering | Centred the evaluated glyph bounds on each engraved face. The rail and standalone caps have a separate OptiX ink mask for measuring the rasterised glyph field. | `caption-ink-mask.png`, `checks/caption-centering.tsv`, `rail-held.png` |
| 06 · Hosted walnut seam | Rendered the hosted variant from the same scene, with the native host rail layout, the wider preset glass, and bare walnut where the standalone strip has controls. | `cycles-hosted.png`, `default/plugin.png` |
| 07 · Selected and held rail states | Added the active indicators to the applicable pages and drawer states. The rail specimen shows an actual depressed KEYS cap, a hover outline on LFO and a faint ARP indicator. | `plates/rail-states.png`, `rail-held.png`, page plates |
| 08 · Cloth lead appearance | Rounded sheaths, alternating over-under strokes, endpoint seats and a directional shadow show braided modulation leads as separate dynamic art. | `dynamic-ink.png`, `crops/filter-and-cloth.png` |
| 09 · Standalone FX route | Drew the serial pipe in the standalone FX drawer from MAIN OUT through the four slots to OUT. | `plates/fx.png`, `plates/fx-pins.png` |
| 10 · LFO mode | Replaced the large field with a low lever. The native FREE, RETRIG and ENV glyphs remain visible. | `default/lfo.png` |
| 11 · Preset tabs | Fitted the captions to the measured inner cap height and width, with visible padding on the source positions. | `default/presets.png` |
| 12 · Contextual views | Anchored the representative menus to the surfaces that open them. The standalone Audio & MIDI proofs use production SVGs with the theme palette. Exact stateful wiring of other contextual previews remains a full-build item. | `plates/`, `native-dialog/`, `checks/plate-coverage.tsv` |
| 13 · TIMED visibility | The hero's oscillator 2 and 3 RANGE controls use an ordinary detent with TIMED hidden. The LO RANGE specimen shows both keys. The QUALITY state is independent of RANGE. | `cycles-hero.png`, `oscillator-lo.png` |
| 14 · Iron pipe | Darker oxide material and a wider, rounded main tube give the run a distinct profile alongside the flanges. | `crops/iron-and-flanged-mixer.png` |
| 15 · Pot witness | Restored ivory witness lines on the turned brass caps. | `hero.png`, `default/keys.png` |
| 16 · Wheel and standalone plates | Wheels shows the Pitch detent and an assigned Velocity source. Standalone shows the held PANIC cap and the Tempo menu. | `default/wheels.png`, `default/standalone.png`, `standalone-held.png` |
| 17 · Mod Mix association | Moved the legend beside the Mod Mix dial and brought the first cable end to its lower side. | `default/keys.png` |
| 18 · Key travel and element names | Added a raking comparison under the same lighting. Source-derived physical element names now match all 136 placements in the concept scene. Other surfaces remain concept plates. | `travel-keys.png`, `travel-keys-rake.png`, `checks/scene-elements.tsv` |

The production standalone tests exercise Refresh by pointer and Enter and prove that clicking
just below the cap leaves the dialog unchanged. The inventory test separately rejects a
manifest with Refresh removed and one with an enlarged underside. The two footer actions use the
left and right halves of the live menu footer, including their separate captions.
