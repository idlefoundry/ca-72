# Material recipes

These values are starting points for the shared Cycles rig in `tools/panel-3d/studio_rig.py`. Hex values are sRGB proof swatches. Evaluate the chosen material under the rig’s AgX grade. Scale the metric recipe against the scene mapping before applying it to shared parts.

| Surface | Base | Roughness | Geometry and detail |
|---|---|---:|---|
| Exposed stoneware | `#705342` cut side, `#e4cdb0` buff top | .70–.83 | Matte closed body with a shallow bevel on the cut edge. Mix 0.2–0.8 mm pores with a wider clay tone field. Keep the cut face continuous across joins. |
| Celadon | `#d8dbc0` thin coat, `#c3d3ba` field, `#83a992` pool | .37–.51 | IOR around 1.48. Drive darker green from thickness at basin feet and inside radii. Use a single dielectric surface with restrained specular and zero clearcoat. |
| Crazing | Desaturated grey-green near `#778c7b` | Glaze ±.04 | Irregular cells about 3–10 mm apart with secondary fracture only in the deepest glazed areas. Start with 3–7% colour modulation and relief below 0.025 mm. Fade out near lettering, apertures and contact shadows. |
| Cobalt underglaze | `#193c55` | Inherits glaze | Use vector glyphs and original brush strokes in albedo. Keep text solid. Vary brush width and pigment along each real connection, with the taper facing downstream. Raise neither stroke nor lettering above the glaze. |
| Cork | `#a97146`, pits `#76503a` | .72–.88 | Dry cellular grain, 0.25–0.9 mm across. Use for the recessed instrument grips, wheel treads and selected cap inserts. Keep skirt and key silhouette data reusable. |
| Glass and hardware | `#211e1b` glass, `#575c5b` satin metal | .27–.36 glass, .48 metal | Dark glass and satin mount. Preserve source RGB for live amber. Keep a dark ring around emitters and use source LED compositing inside the opening. |
| Keys | `#f4e9d2` light, `#334741` dark | .42–.58 | Preserve the CA-72 key footprints and offsets. Use fired satin caps and model downward hinge travel in the same orthographic rig. |

Use the same top-down camera and light coordinates for every plate, crop and moving part. Keep material masks independent from runtime glyphs, wires, lamp drive and selected state. Deepen the glaze across the audio path, with the loudness contour below the filter contour and its brush terminus at the amplifier. Keep the controllers and sockets on adjacent quiet areas. No glaze discontinuity is required at the upper/rail/lower join.

Geometry handoff: reuse the cabinet frame contract, knob anchors, switch export conventions and shadow-calibration tooling. Adapt plate and part materials before touching the compositor. Test a single satin basin and neighboring knobs at native and stock widths before scaling the pack. The shared parts are geometry starting points. The 2D studies use flat finish swatches.
