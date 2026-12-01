# CA-72 Ligne Claire Explorer · Stage 1

Themed preview concept on `ui3d/ca-72/themed-ligne-claire-explorer-moebius-school-rework`.
The render source and completeness check are at `09a937a8912741b48e4dec09464c8f28482dbb75`, based on `origin/main` at `edf1c721`. A separate commit records this handoff.

## Review files

- [Design brief](brief.md), committed before modeling as `46096cfd`.
- [Editor surfaces](surfaces.md) and [manifest and layout specification](manifest.json).
- [Flat layout proof](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/layout-proof.png) and [SVG source](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/layout-proof.svg). The bottom row shows alternate editor states.
- [Orthographic hero, 3840 × 1985](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/hero.png) and [angled hero, 3200 × 2033](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/hero-angled.png).
- [Blender scene](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/concept.blend) with packed fonts and both cameras.
- [Cycles log](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/cycles.log) and [completeness log](/home/idlewile/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept/completeness.txt).

## Completeness

Run from the repository root.

```sh
cargo test -j 4 -p ca72-plugin --test ligne_claire_completeness -- --nocapture
```

The source test walks 50 host parameters and the 44 entries in `ca72_panel::controls::CONTROLS`. The host-only MIDI bend range accounts for the difference between 50 host parameters and 49 visible parameter bindings. There are 15 additional editor elements, for 64 total. The test reports 0 missing, 0 duplicate and 0 unmapped, and checks the concept hit rectangles for containment and overlap. It reported the expected IDs as missing with an empty manifest. Blender verified 64 named scene elements. The existing panel suite, all 12 editor tests, and the targeted Clippy run also passed.

## Signal-flow trace

Start in the ochre oscillator bank. Follow the bus into the coral mixer, where the oscillator levels and switches join noise and the external-input sidechain. The bus crosses the cerulean ladder filter, then the loudness amplifier, then the main output. The filter contour and key tracking stay under the filter. The loudness contour and A–440 reference stay with the amplifier. The dashed line brings the phones feedback back to the external-input mixer path. The left bay contains performance controls, and the footer contains voice and character controls.

## Reproduce the concept

```sh
out="$HOME/plugin-ui-renders/ca-72/ligne-claire-explorer-moebius-school/concept"
python3 design/concept/layout.py "$out/layout-proof.svg"
cairosvg "$out/layout-proof.svg" -o "$out/layout-proof.png"
blender -b -t 6 --python-exit-code 1 -P design/concept/hero.py -- "$out"
```

The flat proof PNG is a CairoSVG raster of the SVG. The two heroes share a Cycles studio rig and grade. The physical inspection points are the layered enamel and steel at the joints, mild chips near the edges, and the raised skirt, fluting and curved inlay on each ivory knob. Period labels use a sheared cut of the panel's Adventor. Values and status text use upright Adventor.

Scope is based on the editor at the requested base. The overnight reference branch was absent from the mirror. The two Cycles views capture a representative instrument state. The flat proof supplies examples of the reversible badge, runtime warning and tooltip. Interactive preview integration and per-state render sets are beyond this stage. Ready for independent concept review.
