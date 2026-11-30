# Whiplash materials and parts

Build the following recipes as an opt-in palette and reusable component meshes under
the existing `tools/panel-3d` and panel preview code. The [part drawing](proofs/parts.svg)
and [conditional study](proofs/dormant-fixtures.svg) are orthographic intentions at one
grade. Shader and travel values below are starting points for the first same-rig study.

## Materials

| Part | Construction | Cycles starting point |
|---|---|---|
| Walnut sides and face | Saw the cheeks from straight-grained walnut with small roundovers. Back the functional face with a stable substrate and book-match a veneer with a quiet seam outside the print lanes. Oil and rub back. | Warm `#39251C` to `#503526`, roughness 0.48–0.60, coat 0. Subtle long-axis density bands. Keep high contrast figure in cheeks and solid shadow beneath engraved legends. Model end grain only at exposed ends. |
| Stem, skirts and fittings | Cast the original branch terminals in bronze with fillets, then pin them into a recessed channel. Let the curved inlay remain nearly flush. Protect all engraving lanes. | Exposed bronze metallic 1, roughness 0.31–0.44. Recess patina roughness 0.57–0.66 with restrained warm brown variation. A rubbed edge exposes `#CA9C61` sparingly. Edge highlights follow geometry under the one rig. |
| Knob fruit | Press a shallow glass insert and grind its mating edge. Retain the insert in a grooved bronze body with a protected shaft carrier and working grip. Form broad uneven lobes inside a circular silhouette. | Glass IOR 1.50–1.53, a translucent opal body with modest micro-roughness 0.19–0.28, pale celadon diffuse/scatter tint, small refracted bands strongest at the skirt. The index is a high-contrast ivory cut set into the rotating insert. |
| Lamp fruit | A convex opalescent lens sits in a removable recess; patina isolates the metal from the colored lens. Vary glass density over thickness. | Keep the dark diffuser and bezel in the static plate. Build luminous states in the compositor in linear light with the existing bezel-preserving falloff. Compare 0/22/55/100% on the same camera and lighting. |
| Display glass | Smoke-tint a replaceable flat window with a small bronze inner bevel. | Dark glass with a tight, broad reflection grazing one edge. Keep amber and dark/off glyphs in the source display compositor. Under overlays keep the interior uniform enough for their weakest text states. |
| Lettering | Cut the five stage initials from original curves. Fill them lightly with warm engraving pigment. Use clear roman caps for operating legends with straight, even strokes. | Ink `#F2E0BA`, roughness 0.45. Measure after projection, including mixed glyph boxes. Print maps target 6144-pixel width. |
| Dapple | A broad patterned key falloff sits at the upper/peripheral walnut. It reads as light across one surface and across its fittings. | Start with the shared split diffuse/glossy `studio_rig.py`. A soft, world-fixed pattern on the key can be tested with the entire chassis, including ears and shadow catcher. Limit contrast in legend lanes. Keep one grade and world origin. |

Reference construction and the original works are linked in the [brief](brief.md#references).

## Reusable parts

- **Pot and rotary selector.** Reuse the shared volume and pivot conventions. Shape the insert
  within the existing small/large caps. Seat both classes from the same hardware base. Export
  continuous sweeps with 49 source-aligned frames and use the panel's bicubic, angle-aligned
  blend with fixed shadow. Preserve each selector's real stop angle and each clickable legend.
  CONTINUOUS waveform uses a full sweep and the source's click stops.
- **Rocker and bat toggle.** Reuse rocker and toggle GLB origins. Pin rocker caps at the
  correct local axis and seat their press at the expected end. For toggles export all three
  positions and both orientations where used. Retain source orientation for POWER and the
  oscillator/noise switches.
- **Buttons and rail.** Draw one basic inset cap body, sized to its source control. Keep a
  small bevel and a separate moving assembly. The cap dips on its hinge while the legend
  follows the cap. The proof includes a depressed frame. Focus, hover, press and active tint
  are composited. Preserve the original rail's width for GLOBAL and SAVE.
- **Wheels, jack and mount.** Reuse a single axle per wheel with flutes, with separate dot/line
  index and proper detent. Keep a deep opening under every real routing jack. For PHONES
  render the source's dim fixture in the separate study. Add chassis fasteners on the cabinet
  rails only where they serve mount geometry.
- **Keys.** Author light and dark mechanisms as separate meshes, rear-hinged and reused across
  the keybed. Keep (26 light + 18 dark) in the normal F-to-C span. The relief around each dark
  key follows `keyboard::white_shape`. Match the source's black-key offsets. In the study the
  down state exposes a different toe and side wall. For native proof render geometric travel,
  then exercise pointer, keyboard, held, disabled, and released states.
- **Status fixtures.** Reuse the source's QUALITY LO wheel, HI lamp and ULTRA coil. The
  surrounding bronze mouth follows open/hidden state independently of mode. Reuse velocity
  lamps and the overload/power dim-to-lit tint. The dedicated study contains the display glass,
  EQ-like response glass, grip and all hardware families at their relative sizes.

Keep meshes closed, `Y`-up in exported GLBs, with mounting plane at zero and a common pivot
convention. Use the exporter spec's scale and one fixed lighting origin for all pages,
parts and shadow catchers. Protect silhouettes and feather to exact zero alpha at every
atlas cell border. Verify seams, dark rails, medium-bright lamps and mid-blend samples by
1:1 crops when raster work is assigned.
