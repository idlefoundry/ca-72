# Atomic Utility ’58

Themed CA-72 preview for `idlefoundry/ca-72`. This is the base theme for #2 Civil Defense Bunker and #3 After the Fall. Branch `ui3d/ca-72/themed-atomic-utility-58` starts at `origin/main` (`a561a27e`). All CA-72 editor and standalone surfaces are in scope. The first Windows package freezes this brief, a source inventory and an annotated vector layout.

The separate theme entry did not turn up in the checkout, installed skill sources or available thread and Pages search. The working interpretation is a clean 1958 municipal test instrument, halfway between a laboratory bench and an appliance showroom. A wide warm-ivory enamel case frames slate-teal signal bays. Coal phenolic, brushed satin aluminium and one ochre alert color make the hardware feel like it belongs in daily service. Use original silhouettes and graphics. The front has the theme name and functional legends, with no commercial logos, government insignia or borrowed artwork.

## Layout and typing

```text
OSC 1–3 ───────┐
Noise ─────────┼──► MIXER ───────► FILTER ───────► AMP ───────► OUTPUT
External in ───┘      ▲           ▲   ▲           ▲              │
                        │        Key CV  Filter     Loudness      ├──► Plug-in out
                        │                contour    contour       └──► Standalone FX → out
                        └──────── FEEDBACK ◄── per-voice amp output

           Below: global and performance controls, keys, LFO, macro, expression
           Rail: preset navigation, ARP, standalone FX, settings, expand
```

Use solid directional rules for audio and dashed rules for control signals. Keep the amber feedback return separate from both. Seat parts on one face with equal left and right rails, and divide stages with printed rules and color inlays. Put the FILTER and LOUDNESS contours directly under their destinations. Keep Tune, Glide, Quality, voice management and the performance wheels outside the audio trace. Keep Main Output and Volume at the output end.

Use condensed period lettering only for section titles, including the theme title. Use plain, medium-weight sans serif for control legends, values, buttons, menus and annotations. Retain the CA-72 seven-segment and amber dot-matrix fonts in their original display roles. Give every rotary control, including detented selectors and knobs on secondary pages, a broad ivory index on a dark cap. Center captions by measured glyph bounds at 4K. Preserve each original hit target at the applicable default editor size. The nominal drawing width is 1380 logical px, the current editor fallback. Its normal opening width also depends on usable screen size, aspect and host constraints. Check the actual opening size in a host before accepting legibility.

## Base material recipes

Colors are sRGB starting swatches. Roughness and microrelief are tuning targets for the shared rig. Preserve one part library, world rig, AgX grade, geometric anchors and texel density across pages and variants.

| Part | Palette and recipe |
| --- | --- |
| Pressed steel chassis | Ivory baked enamel `#E5DBC3`, satin roughness 0.47–0.55, dielectric, clearcoat 0. Two frequencies of rolled texture with fine grain under 35 µm, broad highlights and a shallow turned edge. |
| Printed stage fields | Slate teal `#245650` and deep teal `#163A38`, matte roughness 0.53–0.60. Fields share the plate's plane. Silkscreen cream `#FFF2CF` on teal and coal `#172725` on ivory. Start vector textures at 1.4× the native 4K width or above. Restrict the accent ochre `#C38542` to flow return and attention states. |
| Rotary parts and keys | Coal phenolic `#1E2926`, roughness 0.46–0.55, clearcoat 0, shallow flutes and a molded cream index `#FFF2CF`. Nylon or ivory satin keytops `#F5E8CC`, charcoal sharps `#25302C`. Key and rocker pressed poses travel about the hinge. |
| Hardware | Bead-brushed aluminium `#A3AAA1`, metallic 1, roughness 0.33–0.41, fine directional grain. Limit narrow highlights to turned rims and fasteners. Keep the face flat under controls. |
| Windows and lamps | Recessed smoke glass `#182724` with amber emitters `#FFBD62` and dark bezel. Preserve the existing QUALITY motific art where appropriate. Keep display ink, lamp drive and QUALITY animations dynamic, with lit levels composited in linear light. |

Civil Defense Bunker can keep the same recipes and interface hierarchy with olive enamel, ochre hardware accents and modest service wear. After the Fall can start from the same parts with scuffed steel edges, mismatched service replacements and aged enamel. Wear and substitutions stay out of legend and index zones and preserve all pivots, hit targets, caption space and display contrast. These are starting directions for each branch, with no variants created in this package.

## Mood references

- Richard Arbib, *Design for Musaphonic Clock Radio in Blue* (1958). Use blue-green and pale control accents and narrow metal detailing. [Cooper Hewitt collection record](https://www.si.edu/object/design-musaphonic-clock-radio-blue%3Achndm_1992-183-5)
- *Presenting Golden Anniversary Models… 1958 Frigidaire Appliances* (1958). Use appliance-scale color fields and clean, readily wiped surfaces. [The Henry Ford trade catalog](https://www.thehenryford.org/collections/explore/artifact/548566)
- *Beckman Model DU Spectrophotometer in use at Althouse Research Laboratory* (1951). Use the bench instrument's practical relationship between controls, display and hand reach. [Science History Institute photograph](https://digital.sciencehistory.org/works/dz010q07r)
- Nuclear Measurements Corp. GS-3CD, early CD V-700 survey meter. Use compact meter framing and direct detent markings as cues for fixture scale and for the later Bunker variant. [ORAU collection photographs](https://www.orau.org/health-physics-museum/collection/civil-defense/cdv-instruments/cdv-700.html)

## Surface scope

Upper panel and fixtures, compact and expanded states, common preset rail, Global, 44-key keyboard and left hand, LFO, Macro, Expression, ARP drawer, preset browser, settings and transient surfaces. Include standalone-only Tempo, FX and device settings, as well as conditional control and display states. The detailed inventory will follow the live editor draw and hit paths.

The concept and full-build critic gates follow this package. The layout draft specifies intent for geometry, typography and grouping. The manifest, source/scene/render/interaction checks and real-host default-size legibility check are required in subsequent work.
