# Pneumatic Works · Stage 1 · Round 3

- Work branch `ui3d/ca-72/themed-pneumatic-works-rework`
- Concept commit `f3e76169d03d1181c7e18c2b57d46ea0bbad1a3b`
- Reviewed CA-72 source `bd7f5ad8082c73f67ca5702effa574dd42316102`
- Original design brief committed before modeling at `9f58b1c`

## Review package

The [surface index](surfaces.md) lists the views. [The outlined proof](layout-proof.svg) records the main panel and rail. The full set is in `/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/round-3/`. It includes the two heroes, the packed Blender scene, all drawer and bay views, a straight-on keyboard reference and a low-angle pressed-key detail, and the three QUALITY modes. Each Cycles view is rendered natively at 3840 × 1512. Run `python3 design/check_render.py "$out"` against the completed output to check the dimensions and pixel evidence. Menu and list variations use representative editor states.

## Verification

**117 panel controls, 458 placements, 155 mapped parameters, 319 non-parameter controls, 3 exclusions.** The source check reports zero missing, duplicate, extra or unmapped IDs. The layout check verifies coverage and clearances before rendering. The selected preset row deliberately contains its child star, name and tags. The modulation ring surrounds its target. Those are separate pieces in the scene.

`visibility.tsv` records how many pixels in the Cycles object-index pass belong to each mapped target. The exporter checks every target in its own view. Extra presets and menu choices show repeated data rows and do not add source mappings. The Blender scene opened by default is the primary hero.

## Stock display correction

The [concept render folder](/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/stock-display/) contains the corrected straight-on and angled heroes, the matching layout proof, and the ARP, EXP, FX, GLOBAL, KEYS, LFO and MACRO views. The stock CA-72 renderer supplies the three- and four-cell seven-segment artwork and the full nine-row dot matrix. The modeled display bezels and the layout are the Round 3 design. ARP RATE reads `16` in the stock segmented notation, and the GLOBAL AUTO GAIN window shows a signed dB value.

Generate the stock overlays before drawing the layout proof or building the Blender scene. For a full reproduction, use `--pages` in place of the individual `--page` options below, then run `python3 design/check_render.py "$out"`.

```sh
cargo test -j 4 -p ca72-plugin --test panel_3d_inventory -- --nocapture
python3 design/check_layout.py
out="$HOME/plugin-ui-renders/ca-72/pneumatic-works/concept/stock-display"
mkdir -p "$out/source"
python3 design/artwork.py > "$out/source/display-spec.tsv"
cargo run -j 4 -p ca72-panel --example pneumatic_reference -- \
  "$out/source" - "$out/source/display-spec.tsv"
python3 design/proof.py "$out/layout-source.svg" --assets "$out/source"
cargo run -j 4 -p ca72-panel --example pneumatic_reference -- "$out/source" "$out/layout-source.svg"
cp "$out/source/layout-proof.svg" "$out/source/layout-proof.png" "$out/"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  --python design/hero.py -- --out "$out" --assets "$out/source" --samples 24 --wait-for-gpu \
  --page main --page arp --page exp --page fx --page global --page keys --page lfo --page macro
```

## Round 2 findings

| Defect | Round 3 change |
| --- | --- |
| R2-01 | Rebuilt the drawer views around the editor rail. The preset browser has eight records with names, collections, tags and stars. Settings has grouped radio pairs with amber selection marks. The other views use anchored menus, a MIDI mapping table, a device dropdown with footer arrows, a scrolling release-note card, and the FX browser and parameter list. The modulation view has a physical source socket, braided lead, lit assignment ring and depth control. |
| R2-02 | Added visible beveled ivory lips and raised chamfered ebony caps above a dark keybed. G♯3 and A3 tilt on their rear hinges in the angled and overhead views. |
| R2-03 | Spread out and captioned both wheels, the priority and pedal controls, all three sockets, and the ten-cell velocity meter. |
| R2-04 | Filled the ARP, FX and MACRO bays with larger hardware and readouts. Widened the full keyboard and enlarged its octave controls and range. |
| R2-05 | Widened MACRO, GLOBAL and SETTINGS. Rail labels share a caption size and measured bezel padding. |
| R2-06 | Modeled an upper-panel-size brass QUALITY selector with a raised lever and three equally spaced engraved detents. |
| R2-07 | Rendered every Cycles plate at 3840 × 1512. |
| R2-08 | Added a brass divider above the FILTER CONTOUR heading. |
| R2-09 | Set plausible GLOBAL, EXP and ARP readouts, including 2 octaves, 50 gate and a 1/16 rate. |
| R2-10 | Framed the LO, HI and ULTRA witnesses in walnut and removed the empty HIDDEN cell. |
| R2-11 | Raised the standalone corner 20 panel units clear of MAIN OUT. |

## Signal flow

Sources feed five mixer inlets, then Filter, VCA and Main Out. The VCA output tap returns to External Input. Modulation leads meet fixed source and destination sockets, with the contour leads reaching their pipe collars. The surface witnesses share the cast iron, walnut enclosure, brass finish and studio lights of the main panel.

Stage 1 stops here for independent review.
