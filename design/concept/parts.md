# Part recipes for the native concept

The SVG studies share the elevation's face-on space, palette and lighting direction. They define
visible dimensions and state geometry for the next rendering pass. Use `controls.toml` for exact part
centres and source-sized hit boxes. Treat the body widths in the drawings as the permissible
silhouette. Confirm the final shadow envelope at 3840 px and 1380 px before widening any fitting.

Use nominal 0.2 mm per drawing unit across a 621.6 mm × 384 mm face. This starting scale is reversible.
Use one fixed `tools/panel-3d/studio_rig.py` world and AgX grade with flat orthographic projection.
Seat the shared Y-up, closed-manifold parts at Y = 0 and orient witnesses toward −Z. Cut all recesses
into the deck. Use material roughness and fine directional texture to distinguish the parts.

| Part | Material and installation | Native proof |
| --- | --- | --- |
| Desk and trim | Oak rails with subdued quarter-sawn ray fleck. Warm satin oil, roughness 0.52, with rounded outer corners. Flat phenolic inserts, roughness 0.69 and no clearcoat. Flush countersunk slot screws. | Cabinet profile and one 1:1 seam. Track luma through the seam in a single grade. |
| Continuous knob | Black moulded phenolic on a dull brushed brass skirt. Low flutes, off-white witness. Small and large bodies use the same material recipe. | Existing knob export and locked-shadow bicubic blend. Same-rig endpoints, mid-motion, atlas-border proof. |
| Selector | Same phenolic family, smaller witness and exact stop angles from the source parameter states. | Every detent from the live manifest, including waveforms, ranges, poles and filter shape. |
| Rocker / tab / button | Brass escutcheon sunk into the desk, pressed black phenolic cap. Set a true rear hinge and move the leading edge in Z about 0.6 mm. Use cap artwork on the moving part. | Pivoting released / depressed pair with fixed camera and light. OFF/ON/disabled/selected when supported. |
| Three-position toggle | Dark brass nut and bead-blasted short stem on a recessed plate. | Three exact positions, including centre. Horizontal PRIORITY and upright QUALITY are distinct mounts. |
| Pitch and modulation wheels | Knurled phenolic wheels recessed in a brass-lined slot. | Show centre and limits, plus return for pitch. |
| Routed jack | Brushed brass ring and matte black well. For assignments, drape a small cloth braid with the software routing overlay. | Open, dragging, seated plug. `routing-example` uses the source-proven Macro 2 → Cutoff link. The period pulley weight has its own cutaway study. |
| PHONES | Blind brass aperture, darkened like the stock fixture. | Separate dormant fixture study. |
| Drop lamp / velocity bank | Satin brass frame around dark amber glass, shallow rectangular slider motif in the bezel for the large lamps. | Off/22%/55%/100% linear-light frames with intact bezels. Concept drawings describe the low-profile silhouette and two lamp tones. |
| QUALITY | Recessed window accepts the existing source LO hamster wheel, HI lamp or ULTRA coil. | Reuse CA-72's source artwork and demonstrate hidden and all three settings. |
| Dot-matrix and segmented glass | Dark glass and narrow brass channel. Dynamic amber ink has the source glyph geometry. | Blank plate and composited preset, range, tempo, scope/target/name values and numeric readouts at both sizes. |
| Piano keys | Ivory and black shapes, stock notches and original offsets. Pivot cut and fixed rear furrow, front stroke about 2.0 mm. | Show a released/depressed natural and sharp under the same rig. The SVG study shows depth change at the front edge. |
| Resize grip | Three diagonal cuts in the oak rail, using the source expanded and collapsed hit extents. | Default and collapsed elevations, min-width interaction smoke test. |

The off-frame light interpretation uses a broad warm area in the common world coordinate system.
Use satin brass around real modulation jacks and keep its roughness near 0.43. Apply wear to edges
sparingly so the legends and controls retain definition. Generate static print at least 1.4× the
final plate width and export the physical states into runtime layers.
