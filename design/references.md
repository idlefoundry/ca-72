# Reference notes

The frozen theme entry and palette are in [the brief](brief.md). The synchronized
craft guide covers culturally specific themes around entry 41 and advises using
original patterns and plain control names. It contains no Basalt Strata entry.
This panel uses a modern stone composite and contemporary CA-72 lettering.

| Primary reference | Observation | Design inference |
| --- | --- | --- |
| [National Park Service, Devils Postpile geology and photographs](https://www.nps.gov/depo/learn/nature/geology.htm) | Contraction joints break the formation into long polygonal columns. Glaciation exposed and polished the top surfaces. | Closely spaced contact seams make a continuous flat surface read as separate pieces. The stage palette is a designed composite treatment. |
| [NPS archive, Ralph H. Anderson photograph of the glacial polish](https://npgallery.nps.gov/YOSE/AssetDetail/5a14add9d2ce40bcac42854256db2a52) | The polished ends read as a flush mosaic. The joints are visible through changes in tone. | Let palette and fine seams carry the left-to-right route, with the panels on a single plane. |
| [W Basalt, basalt slab finishes](https://www.wbasalt.com/basalt-slab) | The supplier distinguishes sawn, honed, polished and brushed finishes. Sawn material reads more matte-grey than honed or brushed. | Use a short falloff in grazing reflectance on the face and a rougher rail. Begin with a polish on the stone itself and zero coat. |
| [Agrawal Stone, black basalt finish photographs](https://kotastone.co/gallery-basalt.html) | The gallery shows honed, leathered, flamed and diamond-cut samples. The honed faces have much lower relief than the flamed faces. | Use the honed face to set grain scale. Concentrate controlled mineral streaks at the edge of each band and limit variation under lettering. |
| [University of Manchester, basalt stela of Pawerem](https://www.digitalcollections.manchester.ac.uk/view/MM-00001-08095) | The collection documents multiple kinds of inscription on worked basalt and explains their religious context. | Use the example to understand inscribed basalt as a craft surface. The pale fill, engineering characters and all decorative grain are original to this design. |

[Material recipes](materials.toml) give starting shader values, in millimetres
where labelled. Convert the swatches through the render colour pipeline and
use one world-coordinate roughness and grain field across adjacent layers.
The light should fall off continuously across a seam after accounting for the
deliberate difference in base stone colours. Keep the specular lobe broad
and fine aggregate below the size of a glyph stroke. Preserve the live
CA-72 amber glass art, hamster and wheel, lamp and coil with their actual
source state logic. Production captions use the included URW Gothic outlines,
with native plugin-kit dot matrices and CA-72 segments for readouts.
