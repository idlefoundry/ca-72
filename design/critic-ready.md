# Pneumatic Works is ready for Stage 1 review

- Branch `ui3d/ca-72/themed-pneumatic-works-rework`
- Concept commit `1426d8770940eec5fcf90ab006a3cacb11d02684`
- Base `edf1c7213d19254e5146123959be00fc7cfb2ede` (`origin/main`)
- Target is a themed CA-72 preview.

## Review files

- [Design brief and references](brief.md), committed before modeling at `9f58b1c`
- [Surface census](surfaces.md), [control manifest](controls.toml), [layout spec](spec.json), and [flat layout proof](layout-proof.svg)
- Orthographic hero at `/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/hero.png`
- Angled hero at `/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/hero-angled.png`
- Review scene with packed fonts at `/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/concept/pneumatic-works.blend`

Both hero images are 3840 × 1512. They share one Cycles light rig and show the same illustrative control positions. The angled camera makes the turned brass skirts, fluted sidewalls, raised selector levers, and pipe fittings visible. The flat proof includes a tooltip sample. The manifest lists the remaining positions and interaction states.

## Completeness

```sh
cargo test -j 4 -p ca72-plugin --test pneumatic_completeness -- --nocapture
```

**44 panel controls, 49 visible parameters, 15 non-parameter controls, 1 excluded, 0 missing, 0 duplicate, 0 unmapped.** The one exclusion is the host-only MIDI Bend Range. The POWER switch inverts host bypass. Shared actions such as the VOICES step buttons have their own entries and the parameter binding appears once.

The check walks `Ca72Params::param_map()`, `ca72_panel::controls::CONTROLS`, and the editor's fixture and action targets. It checks the original stock centre hits, the exact keep-out and click rectangles for stepped selector legends, and that the concept retains hit sizes and clears neighbouring targets. An empty manifest failed on all 64 entries. A duplicate and a bad scene binding also failed. Blender verified 64 named control elements and that a front-view ray through each mapped centre intersects the matching geometry.

Additional checks passed with `cargo test -j 4 -p ca72-panel`, `cargo test -j 4 -p ca72-plugin --lib editor::tests`, and `cargo clippy -j 4 -p ca72-plugin --test pneumatic_completeness`.

## Signal flow

Read the flanged pipe left to right. The three oscillators, noise and External Input meet at the mixer. The main pipe continues through Filter, VCA and Main Out. The red-marked manometer reads the External Input preamp's overload level. A-440 joins at the VCA. The lower return takes the previous per-voice output back to External Input, before the main volume and switch. The woven leads show modulation through Mod Mix, the modulation switches and the contour destinations. The feedback pipe lifts clear where it crosses the cloth.

## Reproduction and scope

```sh
python3 design/proof.py design/layout-proof.svg
out="$HOME/plugin-ui-renders/ca-72/pneumatic-works/concept"
blender -b --factory-startup -t 8 --python-exit-code 1 \
  --python design/hero.py -- --out "$out" --samples 24 --wait-for-gpu
```

This is the editor at the requested base. Its lower surface is a permanent performance strip. The preset rail/browser, lower page tabs, QUALITY and settings are absent at that revision. The control coordinates retain the original panel width and hit sizes. The preview uses the stock Adventor lettering for control values and one continuous iron face within a walnut case.

Stage 1 stops here for independent review.
