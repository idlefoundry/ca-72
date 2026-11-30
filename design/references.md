# Exchange Switchboard references

| Primary material | What informs this design |
| --- | --- |
| [1901 general catalogue, manual restoring drop switchboard](https://www.ietfng.org/nwf/_downloads/2d69eabb0895bbb39fd51558ce3e047d/1901%20CATALOG%20GENERAL.pdf) | Quarter-sawn oak specifies the cabinet species and cut. Use a rubbed satin finish and low-contrast ray fleck across a wide horizontal desk. |
| [1902 US Census, Telephones and Telegraphs, switchboards](https://upload.wikimedia.org/wikipedia/commons/d/dd/Telephones_and_telegraphs-_1902_-_%28and_Municipal_electric_fire_alarm_and_police_patrol_systems%29_%28IA_cu31924022817674%29.pdf) | Shutter/drop construction, closely spaced jack strips, brass plug contacts and pulley weights below the shelf. Orient the plugboard below the synth voice bus. |
| [1912 telephone apparatus bulletin, Cord Weights](https://www.telephonearchive.com/uploads/papers/pdfs/1912_WeCo_Bulletin_12_Catalog_ophigh_ocr_r.pdf) | The rounded No. 116 cord weight is a form reference for the cord mechanics study. The concept uses dark steel and an original taper. No. 103 is a brass transmitter counterweight, a different application. |
| [1909 US patent D39,984, lamp shade](https://www.renevanmaarsseveen.nl/wp-content/uploads/overig10/Harrison-McFaddin-bankers-lamp-USD39984.pdf) | A shaded desk-light cue. Render a broad warm pool from an off-frame key. The study uses original cabinet, shade-free framing and no copied marks. |

The period references describe the fittings and cabinet materials. CA-72's own topology supplies the
layout. The lamp, wood finish and black phenolic are design choices. They give the panel a consistent
material vocabulary across the stock audio path, the preset rail and the lower pages.

## Source of control meaning and display art

- `crates/ca72/src/voice.rs` follows the oscillator/noise/external mix through the ladder and VCA.
  The FEEDBACK control returns the voice output into the external input preamp. See
  `Voice::tick`, `FrontPart` and `BackPart::tick`.
- `crates/ca72-plugin/src/lib.rs` processes standalone FX after synth output and meters.
- `crates/ca72-plugin/src/editor.rs` exercises an actual Macro 2 jack to Cutoff assignment in
  `a_macro_is_assigned_from_its_jack_and_its_rings_show`. Lower LFO, Macro and Velocity sockets
  represent the existing modulation mechanism. The PHONES fixture is drawn dim by source policy.
- `crates/ca72-panel/src/strip/worn.rs` supplies the amber and segment geometry. The vectors use
  the exact ASCII bitmaps from the locked revision of `plugin-kit-materials` and the shipped
  URW Gothic Demi outlines for engraving. Native code should reuse the source renderers.
