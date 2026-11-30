# Atomic Utility ’58

Themed CA-72 preview for `idlefoundry/ca-72`, with every editor and standalone surface in scope. Branch `ui3d/ca-72/themed-atomic-utility-58` starts at `origin/main` (`a561a27e`). This brief supersedes the speculative brief at `07567f2`. Atomic Utility ’58 is the base for Civil Defense Bunker and After the Fall.

> 1. **Atomic Utility '58** ★(4: S O G N). Cream and teal enamelled steel, Bakelite knobs, chrome Googie trim, needle meters, warm tungsten light. **Flow:** numbered stage bays along a riveted conduit, with a pilot lamp or valve in each bay that lights in signal order. **Best:** CA-72.

The entry matches `themes-50.md` line 26 and `theme-entries.md` line 3 in the supplied local inputs. The face should feel like a late-1950s domestic appliance built around a bench instrument. Use broad cream steel panels, deep teal stove enamel, black-brown fluted Bakelite and slender, swept chrome edges. Keep the spears and bevels on the cabinet and conduit, away from captions. Use low, amber incandescent pilot lamps in individual dark sockets. Reserve the output and mixer area for broad cream-dial needle meters with dark markings and a red headroom arc.

## Signal route

```text
                         02 MIXER ───► 03 FILTER ───► 04 AMP ───► 05 OUTPUT
                        ▲   ▲   ▲           ▲                ▲          ├─ Plug-in out
01 SOURCES ─────────────┘   │   │      Filter contour  Loudness contour  └─ Standalone FX → out
(OSC 1–3, NOISE)  External in   │
                        FEEDBACK RETURN ◄──────────────── Per-voice amp output

    SETUP   Tune · Glide · Mod Mix · Osc Mod · A-440 · Quality · Power
    RAIL    Preset and surface navigation
    LOWER   Wheels · Global · Keys · LFO · Macro · Expression · ARP · Standalone FX
```

Print each stage number once on a teal bay header. One continuous riveted chrome conduit with right-pointing seams links five amber pilot positions. Use a short ordered visual onset along the conduit when audio is active, with a bounded display-only decay. Keep the audio path and its timing intact. Input and output meters are proposed preview diagnostics. Specify their actual taps with the orchestrator before wiring them, and keep the stock overload, power and QUALITY behaviors separate. Draw the per-voice feedback return as a distinct reverse arrow to the external input side of the mixer. Use a dashed key-control line and keep the contour rows within their own destination bays. Direction, stage names and labels stay readable with the lamps dark.

## Construction and lettering

| Part | Starting color and construction |
| --- | --- |
| Cabinet and face | Cream enamelled steel `#E0D3AA`; dielectric satin, roughness 0.48–0.58, clearcoat 0. Symmetric creams at the sides and rolled edges. |
| Bay fields and rail | Teal `#12646D`, deep teal `#133F46`, cream lettering `#FFF3CF`, dark ink `#282F35`. Fields sit in the same plane as the face. |
| Knobs and switches | Black-brown Bakelite `#373534`, roughness 0.47–0.57, clearcoat 0. Flutes, softly rounded edges, cream witness indices. Black and cream keytops keep their hinge movement. |
| Conduit and trim | Chrome `#ADADAB`, metallic 1, roughness 0.20–0.28. Narrow swept Googie tips, stamped joins and paired rivets. Limit polished highlights to metal. |
| Meters and lamps | Cream paper dials, charcoal needles, red `#9F3C30` headroom, amber `#FFBE67` pilots and warm tungsten key. Keep needle, lamp drive and QUALITY art dynamic. |

Use bold condensed lettering for the title and stage headings and plain medium sans serif for functional legends. Keep the stock seven-segment digits and amber dot-matrix font in their original roles. Preserve the visible meaning and stock hit extents at a given editor width. Use 1380 logical pixels as the comparison width and verify legibility at the actual preview opening size later. Center glyphs within their measured cap bounds. Use the shared rig at one world-space center with AgX, flat orthographic views and vector silkscreen at 1.4× 4K or higher. Start from the shared knob, rocker, toggle, lamp, jack and key meshes. The needle mechanism, swept trim and riveted conduit require original geometry.

## Mood references

- The 1958 Frigidaire catalog sets the scale of the enamel fields and the thin division between finishes. [The Henry Ford collection](https://www.thehenryford.org/collections/explore/artifact/548566)
- Norms La Cienega supplies the swept roofline and directional pennant rhythm for the chrome channel and its joints. [Los Angeles Conservancy](https://www.laconservancy.org/learn/historic-places/norms-la-cienega/)
- The Hickok tester supplies the inset meter, legible scale bands and the hierarchy between meter and hand controls. [Smithsonian National Museum of American History](https://www.americanhistory.si.edu/collections/object/nmah_1336495)
- The Aquamarine Musaphonic radio sketch supplies the color contrast between its case and pale controls. [Cooper Hewitt collection](https://www.si.edu/object/design-musaphonic-clock-radio-blue%3Achndm_1992-183-5)

## Surfaces and evidence

Upper face and compact/expanded states, preset rail, Global, wheels, Keys, four LFO banks, Macro, Expression, ARP, preset browser, settings, MIDI list, modulation and entry overlays, notices, resize, standalone controls, standalone device settings, FX rail, pins and FX browser. The surface ledger will track geometry and state evidence for each.

The Windows package covers source and flat 2D drafting. Reuse the panel crate and the existing `tools/panel-3d` pipeline. The orchestrator owns the checked skin-pack run and hero render before the independent concept critique. Full 3D production follows the concept PASS.
