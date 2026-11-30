# Pocket Instrument concept handoff

This package defines the Pocket Instrument theme for the CA-72 preview. It keeps the editor's 3108-unit width and 1380 logical-pixel default. The compact cut at y1041 maps to 462 logical pixels. The expanded cut at y1775 maps to 788 logical pixels. Both use the same scale.

- [Design brief](brief.md) records the exact theme entry, route and three hardware mood references.
- [Surface list](surfaces.md) describes the editor's pages, drawers, overlays and runtime conditions. [Materials](materials.md) specifies the plate, controls and lettering.
- [Compact plug-in](compact.svg) and [compact standalone](standalone.svg) show both toolbar variants. [Lower bay](lower.svg) shows GLOBAL/wheels, KEYS/MACRO, LFO, EXP, ARP and FX/pins. [Overlays](overlays.svg) shows the open preset and MIDI drawers, slot 1 FX browser, SETTINGS, modulation/value-entry placement, compact What’s New and standalone Audio & MIDI.
- [Drawing coordinates](layout.toml) define the stages and the upper grid. [Control manifest](controls.toml) carries the full synchronized set of IDs, parameter associations, proposed element names, named states and geometry or source anchors. REFRESH was added from the live standalone dialog. The inventory’s `standalone_settings.tempo_source` describes context in the TEMPO row.

The numbered plate reads left to right from the three oscillators and noise to MIX, the filter and VCA, then voice placement and main output. The external input joins at MIX through its preamp. The amplifier's per-voice feed returns to that input before voice placement and gain. Oscillator 3/noise modulation and the contour paths are separate from the forward audio line. A-440 joins at the VCA's output section. The standalone processes its optional FX after synth gain and metering.

Upper coordinates can seed a skin-pack layout. Convert from frame coordinates to face coordinates by subtracting 130 from upper `y` values. The header controls stay in header space. The drawing shows bodies and captions, with click bounds in the manifest. Selector legend hit rectangles, numeric ticks and conditional TIMED/MOD legends remain defined by the live panel code. The lower SVG is a sheet of source-aligned placement studies. Its key rectangles show bounding extents, with black keys over the white-key cuts. Use `keyboard::white_shape` and `keyboard::hit` for the actual key shapes and priority. Quantized, continuous, readout and popup geometry must share the established draw/hit sources when wired.

The overlay sheet uses the real drawer apertures and modal bounds from the editor. The settings group breaks, modulation popup dimensions, list contents and status text are illustrative. Their live anchors own row widths, z-order, scrolling and clamping. Follow on-screen geometry and modal input rules from [the editor](../crates/ca72-plugin/src/editor.rs).

## Evidence and remaining checks

Run the source-only comparison on a host with the synchronized inventory installed.

```sh
python3 design/draft.py
```

It validates the pinned snapshot hash, preserves its 449 IDs and named states, and checks 450 placements after adding REFRESH. The manifest carries 155 visible parameter IDs and 311 entries with no direct parameter binding. Three host IDs have explicit exclusions. The comparison checks uniqueness, bounds and non-overlap for upper body rectangles. A static audit of the base and nested parameter declarations matched all 158 IDs. All four SVGs parsed as XML and included the designated upper controls in the compact views. Page-dependent shapes and dynamic overlay targets use the source precedence rules.

The Rust test is written for the next authorized build pass.

```sh
cargo test -p ca72-plugin --test pocket_instrument_manifest
```

That test compares `Params::param_map()` and panel `CONTROLS` with the manifest and checks keyboard and rail coverage. It needs to run before claiming live-source completeness. A real preview layout still needs `Arrangement::read`/the `check_pack` example, selector legend and popup checks, scene/atlas checks, per-control render and hit checks, and interaction checks. Retain the existing preview, panel renderer and plugin-kit event and damage paths.

| Skill gate | Source-stage status |
| --- | --- |
| §1.1 completeness, §4 | Snapshot comparison exercised. Live Rust, scene, render and interaction checks pending. |
| §1.2 every surface and state | Source inventory and layout supplied. Runtime page switching, conditional states and state artwork pending. |
| §1.3 native 4K and crops | Pending concept hero and full assembly. The preserved editor proportions correspond to 3840×1143 above the rail and 3840×2193 expanded at 4K. |
| §1.4, §6.1–6.6 materials, reference scale, alpha, print shadows, light and dynamic plate content | Recipes and mood sources supplied. Review actual renders and measure plate luma, opacity and shadows. |
| §6.7–6.10 rotation, detents, lighting states, pressed travel and captions | State names, source font metrics and conditional rules supplied. Verify pixel centring, live movement and brightness with atlases and crops. |
| §6.11–6.14 proportions, geometry, native density and lower space | Source dimensions supplied. Review screws, rails, geometry, actual pixel output and lower occupancy in the assembled preview. |
| §6.15 real plug-in host | Editor target only. This concept targets the dedicated preview. |
| §6.16–6.18 performance, signal flow and completeness | Trace checked against `voice.rs`, `engine.rs` and the plug-in output stage. Live drag/idle evidence, visual trace review and full completeness pending. |
| §1.5 tests and clippy | Pending an authorized Cargo pass. |
| §1.6 commit and push | Theme branch carries this source package. |
| §1.7–1.8 independent approvals and final evidence | Both critic rounds, rendered images and final sign-off pending. |
