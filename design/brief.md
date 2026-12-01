# CA-72 Brass Orrery

Themed reimagining for the Stage 1 preview, on `ui3d/ca-72/themed-brass-orrery-rework`. A blued-steel astrolabe stands out from a long, low instrument housing. The oscillator banks sit around its upper circumference. Turning, brushing and hand wear catch the light along the brass rims. A deep instrument-glass aperture in the centre carries the cutoff spindle on a dark velvet seal.

## Materials and lettering

| Part | Finish | Palette |
| --- | --- | --- |
| Dial plate and sidecar | Continuous blued steel, polished at the machined lip, with uneven oxide and fine directional grain | `#293c49`, `#131e28` |
| Rim, inlay and knob skirts | Satin brass with radial tooling and darker oxidised recesses | `#ae8950`, `#5f4931` |
| Cutoff annulus and indicator jewels | Bevelled optical glass, smoke-blue tint and deep amber lenses | `#71949a`, `#df8c40` |
| Recesses and knob sockets | Near-black petrol velvet around the filter glass and rim | `#162326` |
| Legends | Warm ivory in the steel, buff brass against the dark route | `#efe1c5`, `#d9b775` |

Use a restrained serif for the Brass Orrery title and a bold neutral sans for controls. Use CA-72's original type for the voice count and live strip text. This base has no seven-segment or dot-matrix displays. The lower strip uses CA-72's TeX Gyre Adventor typeface.

## Routing sketch

```text
                  OSC 2
                    ↓
 OSC 1  →   per-channel MIXER   ←  OSC 3
                 ↘     ↙
 NOISE + EXT →  inward spiral → [ FILTER ] ───→ [ VCA ] ───→ OUTPUT
                                     ↑             ↑
                              FILTER CONTOUR   LOUDNESS CONTOUR
```

The brass branches are audio feed paths. An arrow at the inward curl points to the Cutoff aperture. Muted, broken lines distinguish contour and modulation connections. Feedback represents the existing internal per-voice VCA return into External Input. A-440 injects at the VCA. Controls for tuning, glide and performance sit outside the audio trace.

## Scope and assumptions

All surfaces reachable from the mirror's `origin/main` at `edf1c721` are in scope. This means the upper panel, left-hand wheels and switches, fixed POLY / VOICES / ANALOG / SPREAD strip, POWER and OVERLOAD jewels, reversible badge, resize grip, and contextual value tooltip. Hosted and standalone draw the same editor. The overnight branch is from a different source revision. Its preset browser, keys, QUALITY and lower pages are absent at the requested base. The pitch bend range is automatable and has no editor target. POWER operates the existing bypass parameter.

Use a wider-than-square editor footprint to accommodate the wheel controls, contours and strip around a circular instrument. The concept proof shows the default arrangement and a tooltip example. Alternate states are specified in the manifest. Runtime interaction and state assets follow concept review.

Render on vast-a2000 using Blender Cycles and the same light rig for both camera poses. The orthographic frame serves as the face study. The angled view exposes the spindle heights, flutes and edge bevels.

## Mood references

- Engraved circular scale and pierced brass layers. [Planispheric astrolabe, The Met](https://www.metmuseum.org/learn/educators/curriculum-resources/art-of-the-islamic-world/~/media/Files/Learn/For%20Educators/Publications%20for%20Educators/Islamic%20Teacher%20Resource/Unit4.pdf#page=6)
- Brass drum and orbital arms. [George Adams planetary model, Science Museum Group](https://collection.sciencemuseumgroup.org.uk/objects/co56870/orrery-planetary-model)
- Fine divisions and recessed mechanical depth. [Newton & Co. planetary model, Science Museum Group](https://collection.sciencemuseumgroup.org.uk/objects/co56210/orrery-planetary-model)
- Machined rims and layered silhouettes. [Benjamin Martin's small orrery, Science Museum Group](https://collection.sciencemuseumgroup.org.uk/objects/co56458/small-orrery-by-benjamin-martin)
