# Physical recipe

The value ranges in [materials.toml](materials.toml) are starting points for the shared rig.
The concept drawings use flat swatches. Reuse the existing CA-72 mesh builders, shader
functions, sprite exporter and shadow calibration. Use the pinned plugin-kit display masks.

- **Cabinet.** Mirror two veneer leaves at the centerline in cabinet space. Warp stretched
  rings with broad curl and nest a second layer of smaller burl eyes. Keep long fibers on
  edge returns. Use low-contrast figure, tangent-frame pore bump and zero coat weight.
  The figure must remain readable at stock width. Seat screws flush behind their recess lip.
- **Panel and print.** Use fine satin enamel stipple and quiet color. The control beds remain
  flush. Use CA-72 detent scales, range and waveform glyphs, timed-note signs and readouts.
  Make 6144-wide albedo, roughness and bump maps directly from the print vectors.
- **Stepped chrome.** Shape three narrow, radiused facets in a continuous strip per side.
  Light the bevels with the glossy part of the shared rig. Keep a short bright edge and a
  smaller secondary reflection. Balance the rails and maintain identical seam grading.
- **Cast phenolic.** Give each continuous grip a rounded rim, a skirt with twelve shallow
  flutes and a moving ivory witness mark. The detent grip has a tapered raised bar and keeps
  the original stops. Put subtle warped color variation through the body and keep the rim
  satin. Use honey for rotary grips and oxblood for rockers and accents.
- **Rocker, toggle and key.** Use short over-center rockers and a chrome nut and small lever
  on three-position toggles. Model both white and black keys with different released and
  depressed hinge poses. Preserve the stock offsets, notched whites and hit priority.
  Keep the stock wheel slots and axle.
- **Sunburst and glass.** Engrave fine, flush gold rays around cutoff. Keep the dial scale
  independent of its moving pointer. Use transmissive smoked glass over the source glyph
  masks. Put amber emission in the moving displays and lamps.
- **Dormant fixtures and lamps.** Study PHONES in its recessed dark state separately.
  Reuse the existing QUALITY shutter and three source indicators. Keep the lens and dark
  bezel in a 0/22/55/100% linear-light study. Drive OVERLOAD, POWER and velocity lamps from
  their existing sources.
- **Coordinates and sprites.** Keep all plates and sprites in one orthographic world and
  apply the same AgX grade. Use metric, Y-up closed parts seated at zero with exact sprite
  pivots. Render at 3840 px width per page. Check adjacent alpha borders, caption clearance
  and seam luma after shadow calibration. Interpolate rotations with the shadow locked,
  then reuse the existing dirty-rectangle and damage-present path.
