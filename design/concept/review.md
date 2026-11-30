# Flight Director ’65 concept review, round one

For the revised concept, see the [round-two change list](changes-round-2.md).

This is an original themed CA-72 concept for the preview. Every editor and standalone surface is listed in the [surface register](../surfaces.md). The primary evidence is one head-on Cycles study with a separate angle to show the sloped cabinet, a checked skin-pack geometry, flat proofs for the other surfaces and a live-source control manifest. The independent critic owns the stage verdict.

## Canonical theme comparison

The first brief was based on an extraction that used a council rule with the same number. The corrected brief takes its wording from `~/plugin-ui-themes/inputs/themes-50.md`, entry 6. The four primary archival photographs or galleries in the [reference list](../references.md) informed the grouping, glass recesses and visual hierarchy. The hardware shapes, panel arrangement and graphic language are original.

| Exact entry | Earlier study | Corrected concept |
| --- | --- | --- |
| Grey-blue crackle paint | Smooth matte blue-grey enamel with a fine grain | Grey-blue palette from theme #6 and procedural shallow fracture relief, visible at 1:1 |
| Sloped desk console | Uniform cabinet depth | Folded cabinet with an 88 mm depth difference over the 527 mm deck, approximately 9.5°. Primary camera is perpendicular to the deck and the profile view exposes the wedge |
| Lamp pushbuttons | Neutral switch caps and amber-coloured keys | Separate smoked lenses and metal rims with lit and unlit references |
| Guarded toggles | Unguarded lever in a recess | Paired metal guards flank POWER, QUALITY and NOTE PRIORITY within their footprints |
| Engraved labels | Flat vector print | Ivory lettering mask drives a separate shallow recessed bump. The bus uses paint colour and stays flat |
| Fluorescent light | Standard broad studio key | One cool strip-shaped overhead source with subdued fill, using the same shared AgX rig for both views |
| A console bay per stage | Five bordered groups | Five distinct bays retained, reading from sources to output |
| A painted bus line | Thin ivory line and arrows | Amber painted arrows retained on the deck, with powder blue for local envelope rules |
| Envelopes beneath their stages | Filter and loudness envelopes below their stages | Retained |

Signal path as visible in the graphics **OSCILLATORS + NOISE → MIXER → FILTER → AMPLIFIER → OUTPUT**. External input and the feedback return sit in MIXER. The filter and loudness envelopes sit below their respective stages. Tune and glide are in OPERATIONS. The separately accessible lower drawer supplies standalone effects.

## §1 and §4 verification

- The source checker derives host IDs from `Params::param_map()` and panel controls from the live arrangement. It checks keyboard and browser centres against their hit functions. `Arrangement` checks upper geometry and rejects missing placements and overlaps. The checker also tests upper control centre hits and confirms the official minimum hit widths and heights are retained.
- The filled manifest has 449 controls, 155 mapped host parameters and 310 controls without a host parameter. Some controls operate more than one parameter and some menus reuse rows. The checker reports zero missing, duplicate, extra and unmapped entries. The empty file intentionally exits 101 and reports all 449 missing IDs. The three exclusions have explicit reasons.
- The concept scene checks 131 object names for visible hardware on the upper deck, rail, wheel bay and KEYS. The full scene export, atlas and state coverage, render-centre pixel comparison and interaction through the themed preview belong to the full build.
- The panel crate passed 169 tests with 9 ignored, and the existing editor mapping regression passed. Clippy passed with warnings denied for the new inventory test target. The filtered editor test emitted an existing unused `audio_refused` warning when compiled without standalone production.
- The original `render_full_3d` preview passed its baseline lower knob/tab/readout, EXP drag and preset browser checks. The themed surface proofs and colour study are separately identified.
- `check_pack` loaded the pack. The pack is unsigned and has no marketplace declaration. `check_pack` renders its own classic stock style to test the geometry and keeps the unthemed diagnostic distinct from the design evidence.
- The concept source is pushed on its own branch. The independent concept verdict, full production state and independent full-build verdict are pending. The [replay instructions](replay.md) identify the inputs and artifacts.

## §6 builder inspection

| # | Concept observation and remaining check |
| --- | --- |
| 1 | The dial flutes, matte crackle, alloy trim and smoked glass are visible in the hero and close views. The shader uses no clearcoat. |
| 2 | Compared archival console hierarchy against the deck's grouping and display recesses. A same-scale hardware reconstruction is inapplicable to this theme. |
| 3 | Atlas borders and shadow calibration await atlas export. |
| 4 | Inspected the legend positions in the flat proof and close views. Full-state shadow legibility remains to be checked. |
| 5 | Both views use one fixed fluorescent adaptation of the source rig. The hero uses one continuous desk face. Two 40 × 12 bare-enamel patches at (1812, 1334) and (1812, 1372) in the hero average 82.5 and 81.0 in 8-bit grey across the upper-to-rail rule. Cross-page grade matching awaits the individual page exports. |
| 6 | Lamp states appear on separate scene objects. Display glass is dark in the hero, and the QUALITY window is blank. Bare-plate export and runtime overlays await the full build. |
| 7 | Continuous rotation, small drags, clicks and scroll await the themed preview. |
| 8 | The study differentiates lit and unlit buttons and draws the jewel in its bezel. Linear brightness blending is a runtime check. |
| 9 | The manifest enumerates detents and required pressed states. The stills show representative states. The animated state export remains open. |
| 10 | Engravings are visible on the head-on proof. The 1 px glyph-centering measurement and live seven-segment/dot-matrix rendering remain open. The flat proofs label example values with ordinary text. |
| 11 | The pack and centre-hit checks retain official upper minimum target sizes. The full-view proof shows symmetric side trim and a full-width working rail. |
| 12 | The build uses one continuous deck. The recesses and the guards are part of the theme's specified hardware. |
| 13 | The main study is rendered at 3840 × 2409. Individual page 4K Cycles exports await the full build. |
| 14 | The 850-unit lower bay is retained. The ARP and FX sketches show shallow drawers over the bay, with keys visible beneath. |
| 15 | Real host exercise is inapplicable to this preview-target concept. |
| 16 | The baseline compositor redrew only damaged regions in its scripted checks. Theme drag and idle performance remain open. |
| 17 | The amber bus connects all five labelled bays in order. The filter and loudness envelope legends identify their local stages. |
| 18 | Source completeness passed with zero missing, duplicate, extra or unmapped entries. Scene export, render and interaction checks remain open. |
