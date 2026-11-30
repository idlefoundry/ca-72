# CA-72 · Streamline Broadcast

Mode B, themed, preview target. This is an original treatment of the CA-72 on
`ui3d/ca-72/themed-streamline-broadcast`, based on `origin/main`. Every source surface
is in scope, including feature-gated standalone controls.

> 16. **Streamline Broadcast** ★(2: S N). Rounded burgundy Bakelite, nickel trim, cream radio-dial lettering. **Flow:** parallel oscillator ribs merge at the mixer into one broad rib that runs to the output. **Best:** CA-72.

The panel should feel like a compact broadcast receiver that was built around a
synthesizer circuit. The case is one long moulding with symmetric rounded shoulders.
Use tight nickel edges, a broad burgundy face and a quieter dark wine rail. Cream legends
and tick marks carry the dial hierarchy. Build an original horizontal cabinet with
no reference-product lettering, badge, silhouette or grille.

| Item | Drawing colour | Finish |
|---|---|---|
| Cabinet | `#572634` | Compression-moulded burgundy phenolic, rounded satin shoulder |
| Face and bay | `#40202A` | Fine-textured dark burgundy phenolic, matte |
| Rail and drawer | `#2B1720` | Wine-black phenolic, mostly flat |
| Trim | `#B8ADA6` | Satin nickel on raised edges and the shallow signal ribs |
| Legends | `#F5E5C5` | Opaque cream dial lacquer with modest tracking |
| Display glass | `#201114` | Smoked glass with a reflection outside the glyph box |
| Active glyphs | Source amber | Existing CA-72 dot-matrix pixels and seven-segment masks |

The upper circuit reads left to right. Each oscillator occupies a horizontal lane and
feeds its mixer input. Noise and external input feed the same sum. The three parallel
nickel ribs taper together at that sum. A broad rib crosses FILTER and AMPLIFIER to
OUTPUT, with standalone FX downstream of the synth. The filter and loudness envelopes
sit under their stages. Feedback returns from internal synth output to the input
preamp. If shown, it uses a fine return line distinct from the main audio rib. A-440
enters at the amplifier. Tune, glide and modulation controls sit apart from the audio
rib, with no invented audio connection.

```text
Osc 1 ───────┐
Osc 2 ───────┼─ Mixer ═══ Filter ═══ Amplifier ═══ Synth output ── [Standalone FX]
Osc 3 ───────┘                ↑          ↑
Noise / Ext ─┘           Filter env  Loudness env
```

## Legibility and surfaces

Use a medium-weight condensed sans for fixed legends, with larger stage labels and
quiet tick marks. Plan on the live editor's 1380 px default and 860 px minimum. Retain
stock hit sizes and anchor the draw and hit positions to the same coordinates. Measure
the rendered glyph bounds for centring and leave at least half a cap height between
adjacent captions. Keep live glyphs, selected state, patch cords, popovers and QUALITY
internals in compositor layers. The physical shapes must accommodate the existing
control states, including hinge travel and key travel.

Inventory the upper, compact and expanded presentations, rail, wheels, GLOBAL, KEYS,
LFO, MACRO, EXP, ARP, preset browser and edit overlays, settings and context menus,
MIDI/modulation overlays and notices, and standalone FX, pin editing, transport and
Audio & MIDI. Use the source's page and modal geometry as the provisional fit constraint.
Keep GLOBAL/KEYS/LFO/EXP/ARP separate from the left-hand wheel/MACRO bay.

Assumptions for this draft are a stock-width coordinate system, a shallow rib seated
on the upper shell and a flush version of the same trim on overlays. Draft drawings are
a placement study. Stage-to-stage routes, control sizes and display glyphs must be
checked in source and proven in the native scene and compositor before concept review.

## Period and fabrication references

- The 1935 round receiver establishes wood-flour-filled compression-moulded phenolic.
  Carry its mouldable shoulder and subdued body into a wide housing with a new outline.
  [Science Museum Group, AD36 receiver](https://collection.sciencemuseumgroup.org.uk/objects/co34542/ekco-ad36-radio-receiver-in-phenolic-plastic-case-1935)
- The 1936 moulded cabinet separates tuning scale, case and control surfaces. Use that
  contrast for the cream scales and recessed readout glass.
  [Science Museum Group, moulded broadcast receiver](https://collection.sciencemuseumgroup.org.uk/objects/co35771/broadcast-receiver-with-moulded-bakelite-cabinet)
- The 1937 receiver relates parallel ribs to a continuous curved line. Here the count,
  junction and curvature come from CA-72's three oscillator signals and their sum.
  [The Henry Ford, 558-B receiver](https://www.thehenryford.org/collections/explore/artifact/157713)
- Satin nickel provides the softened reflection of a semi-lustrous plated finish.
  Use that finish on the routing rib and inner trim.
  [Nickel Institute, Nickel Plating Handbook, chapter 5](https://nickelinstitute.org/media/lxxh1zwr/2023-nickelplatinghandbooka5_printablepdf.pdf)
