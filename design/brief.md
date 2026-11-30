# CA-72 Pressure Hull

Pressure Hull is an original themed treatment of the CA-72 for its 3D preview. It covers the full editor surface inventory, including the standalone-only effects rail and drawers. The existing editor’s width, compact height, expanded height and control placement are the starting geometry. The operating surface should feel like a deep-ocean instrument with a row of individually sealed compartments. The visible depth comes from cut acrylic edges, machined seats and compressed dark seals.

The source is entry 29 in `~/plugin-ui-themes/inputs/themes-50.md`, checked against the launch brief.

> 29. **Pressure Hull** (G; G's top 3). Thick acrylic, anodised titanium, visible O-rings, cyan light only at the seams. **Flow:** each stage is a sealed chamber with a viewport, and the jacks are hull penetrators. **Best:** IF-20.

The CA-72 adaptation retains the source’s construction language and follows the CA-72 circuit. Draw a left-to-right audio spine across the top bulkhead from oscillators to mixer, filter and output. Pass through the amplifier in a lower chamber directly below the filter. Keep tuning, glide and the modulation mix to the left, outside the spine. Show noise and external input entering at the mixer, A-440 entering at the amplifier, and feedback returning from the voice output to the external preamp. Standalone FX follows the synth output downstream. LFO, macro, expression and keyboard pages retain their behavior and feed control destinations through their existing routing, with dashed lines reserved for control signals in the proof.

```text
                         NOISE + EXT
                             ↓
OSCILLATORS ────────────→ MIXER ───→ FILTER
                                       ↓
                          A-440 ───→ AMPLIFIER ───→ OUTPUT ───→ standalone FX
                                       └─ voice tap → FEEDBACK → ext preamp
```

Use a bead-blasted titanium hull (#303D43) with blue-gray anodised recesses (#19262C), cool machined lips (#617078), near-black nitrile seals (#10191C), clear acrylic over a graphite backing (#0C171B), ivory print (#F1F3EB), slate secondary print (#B9CAD0) and short seam-light segments (#55D7DB). The five audio stages have inset, clipped-corner acrylic header windows with visible seal seats. Their lower titanium webs carry the knobs and switch penetrations. The rail’s preset screen and the drawer readouts also get optical seats, with shallow retainers where vertical space is tight. The compact cap thickness comes from its material edge and bevel. Its face stays within the existing button footprint.

Retain the panel’s legend font and the existing seven-segment and amber dot-matrix displays. Keep lamp and control-state colors for their existing functions and reserve new cyan illumination for the hull seams. Align captions by ink bounds, with room around the smallest lettering and no window refraction through it. Use the existing keyboard shapes and keep every hit region at least as large as the current editor’s at the same logical scale. Closed cable-free faces expose only the penetrations that the editor already represents. PHONES stays inert, and the audio input is labeled as a host route. Macro and velocity modulation jacks remain interactive under their existing rules.

## Mood references

- The Alvin sphere photo anchors the ratio of substantial seat to clear aperture. [WHOI, From the Bottom Up](https://www.whoi.edu/ocean-learning-hub/multimedia/from-the-bottom-up/)
- The newly machined Alvin sphere and acrylic window discussion guide the material transition from dark titanium into a precise polished edge. [WHOI, Rebuilding Alvin](https://www.whoi.edu/oceanus/feature/rebuilding-alvin-kurt-uetz/)
- The photograph of the Cupola inner pane guides how to show multiple edge planes and service hardware at front-on viewing angles. [NASA, Cupola scratch pane installation](https://www.nasa.gov/image-article/astronaut-samantha-cristoforetti-installs-acrylic-scratch-panes-windows/)
- The SubConn cross section and material table guide the stacked metal shoulder, dark isolator and recessed socket. [MacArtney, SubConn Low Profile](https://cdn.macartney.com/media/suxlbg1j/low_profile_9_contacts.pdf)

## Drafting scope

The source-and-drawing package uses the synchronized control inventory to plan placement and the current editor code for authoritative rail, clipping, hit and overlay geometry. One shared CA-72 studio rig, one color grade and front-on orthographic are the assumptions for the later hero and the full preview. The render stage will check legibility at 1380 logical pixels and at the 860-pixel minimum, plus large lettering and both rail variants. Live manifest checks, native renders, implementation and both critic gates follow in their authorized stages.
