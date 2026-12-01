# CA-72 · Ligne Claire Explorer

Themed concept for the CA-72 preview, based on `origin/main` at `edf1c721`. The instrument should feel like a well-kept piece of field equipment. Follow each route in dark, even strokes across colored plates, as if reading a Franco-Belgian technical illustration. The panel carries original lettering and graphics under the CA-72 name.

## Material and lettering

| Part | Finish | Palette |
| --- | --- | --- |
| Oscillators | Satin baked enamel on steel | Ochre `#dfb16d` |
| Mixer and external input | Same enamel with a warmer pigment | Coral `#d38b78` |
| Ladder filter | Same enamel with a blue pigment | Cerulean `#78afc0` |
| Loudness amplifier | Same enamel with a gray-blue pigment | Blue sage `#a3bbb3` |
| Output | Same enamel with a deeper blue pigment | Slate `#85aab8` |
| Performance and utility | Same enamel in a limestone neutral | `#c8bfaa` |
| Chassis and legends | Dark folded steel and near-black ink | `#273437`, `#172e35` |
| Knobs | Aged ivory resin over dark knurled phenolic skirts | `#e3d6b1`, `#34332d` |

The plates interlock at the audio joins. A narrow joint and exposed steel show under the enamel at edges and in small chips. Give the coating fine orange peel, restrained scuffs, and a broad satin reflection. Model the domes, knurling, witness inlays and skirt height in Blender. Use slightly slanted wide capitals for section titles and upright machine lettering for controls. Preserve the source editor's value typography. This revision has no seven-segment or dot-matrix displays.

## Layout

```text
 OSC 1 / 2 / 3 ────► MIX ◄── NOISE / EXTERNAL INPUT
                      │
                      └──► LADDER FILTER ──► LOUDNESS AMP ──► MAIN OUTPUT
                             ▲                     ▲
                      filter contour         loudness contour
                      modulation / keys        A-440 reference

 external input ◄──── feedback via the phones path ────── amp output
```

The main route reads left to right along the top. Each plate places its contour or input controls beneath the relevant stage. Keep tuning, glide, decay and wheels in the side bay. Put mono/poly, voice count and real-time capacity, analog and spread on the footer strip, with power at the far right.

## Surfaces and assumptions

Include the front panel and performance column, mixer overload and power indications, the phones/glide/decay sockets drawn in the editor, the two-sided nameplate, hover readout, resize grip and the full plug-in strip. Cover the same editor when it runs in nih-plug's standalone host. The requested base defines the scope. The older branches with tabs, a keyboard, a preset browser or a quality selector represent different editors. The host's MIDI bend-range parameter is invisible in this revision. The named overnight branch is unavailable in the mirror. Develop this concept directly from the current source.

Stage 1 uses one representative front view and an angled view from the same scene, with the alternate badge and transient surfaces documented in the flat proof.

## Mood references

- Clear contours and legible, self-contained blocks of color. [Cartoonmuseum Basel exhibition on the clear line](https://cartoonmuseum.ch/en/ausstellungen/die-abenteuer-der-ligne-claire-der-fall-herr-g-co)
- The relationship between hand lettering, wayfinding and illustration. [Joost Swarte at Galerie Martel](https://www.galeriemartel.com/2024/joost-swarte-2024/)
- The appearance of installed vitreous enamel, with small losses at the top edge and damage to a painted line. [London Transport Museum’s Imperial Wharf line diagram](https://shop.ltmuseum.co.uk/products/national-rail-imperial-wharf-line-diagram-632024)
