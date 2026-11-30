# Sculpted Biodesign for CA-72

Themed preview for idlefoundry/ca-72. Original design on `ui3d/ca-72/themed-sculpted-biodesign-colani`, based on `origin/main` at `a561a27e135c699823a4360534b3fca5af26348a`. All surfaces are in scope. The draft uses the supplied Mac group lease and standard CA-72 window widths.

> 14. **Sculpted Biodesign (Colani)** (N). Glossy bone-and-tangerine fibreglass, crater recesses, an organic kidney-shaped shell. **Flow:** moulded channels pour from the oscillator bowls into a central filter basin. **Best:** Highstead.

Entry 14 in `~/plugin-ui-themes/inputs/themes-50.md`, also present verbatim in `theme-entries.md`. The plug-in assignment is CA-72. Its three oscillator bowls and larger mixer determine the geometry.

A broad bone-coloured moulding swells at the left to hold the oscillator wells, pinches down above the lower rail and swells again around the filter cutoff. A tangerine return shell follows the edge where the two mouldings meet. A recessed path converges where the mixer actually sums, then bends into the filter basin and out through the loudness section. The lower pages sit in one service opening beneath the shell. Bone gelcoat carries the glossy reflections. The basin floor and switches have a satin finish, the captured bushings are brushed metal, and the glass is smoked amber. The shell, section shapes and captions are original.

| Role | Starting colour |
| --- | --- |
| Bone gelcoat | `#E7D9C0` |
| Tangerine gelcoat | `#D66232` |
| Bowl floor | `#C3AD91` |
| Satin hand controls | `#372B29` |
| Recess markings | `#A54223` |
| Printed legends | `#302521` |
| Screen glass | `#221A17` |

Keep existing URW Gothic for fixed legends and the source amber dot matrix and seven-segment drawings for displays. Engrave short stage names on the moulding and keep the original control captions at hand level. Allocate at least half a cap height of clear space between neighbouring glyph boxes. Reserve room for state-dependent labels in live overlays.

```text
OSC 1 ─┐
OSC 2 ─┼── MIXER ── FILTER ── LOUDNESS ── OUTPUT ── [standalone FX]
OSC 3 ─┘     ↑          ↑          ↑
NOISE ───────┤     FILTER CONTOUR   LOUDNESS CONTOUR
EXT INPUT ───┘
```

Oscillator 3 can also drive modulation. FEEDBACK returns the output to the external preamp leg. Both have their own local labels. The main moulded channel carries the forward audio path. Tuning, performance, quality and power have separate spaces.

The surface inventory must cover the upper controls and fixtures, preset rail and compact view, lower GLOBAL/KEYS/LFO/MACRO/EXP/ARP pages, preset and MIDI drawers, settings and nested menus, editing overlays, help and release notes, standalone controls and FX surfaces. Start with existing CA-72 state and interaction code and the synchronized inventory for planning. Verify the live inventory before concept review.

Design references are the Design Museum’s interview with Colani for his fibreglass workflow, the GRASSI catalogue’s Poly-COR for the basin-to-stem transition, Bröhan Museum’s Colani and Art Nouveau exhibition for organic contours, and the open-mould manufacturing notes for what the visible joint and gelcoat can plausibly do. The detailed references and the cues taken from each are recorded in the source comparison.

Assumptions for this pass are reversible. Keep the source aspect and lower-page depth in the placement drawings. Use a straight keyboard datum and a symmetric service opening under the asymmetric upper shell. The gloss and round-over are material and geometry directions for the eventual same-rig study. No press, latch, selected tab or display value belongs on the static plate.
