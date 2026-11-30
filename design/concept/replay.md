# Flight Director ’65 concept replay

Run from the frozen CA-72 worktree on Omarchy. The branch is `ui3d/ca-72/themed-flight-director-65`. The critic uses a separate read-only checkout at the commit supplied in the handoff. Place its outputs under its own round directory. The screenshots in the builder directory remain available for comparison.

```bash
out=/home/idlewile/plugin-ui-renders/ca-72/flight-director-65/concept-1
replay="$out/critic/round-1"
mkdir -p "$replay/tmp"
export CARGO_TARGET_DIR="$replay/cargo-target" TMPDIR="$replay/tmp"
fleet pick --os linux --cuda --ram 5 --disk 15 --weight light --exclude legion --pinned --eta 15 --label 'CA-72 Flight Director concept replay'
uptime
free -h
df -h "$replay"

nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture   | tee "$replay/completeness-filled.log"
printf 'controls = []\n' > "$replay/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$replay/empty-controls.toml"   nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture   > "$replay/completeness-empty.log" 2>&1 || status=$?
test "$status" -eq 101 && rg '449 missing' "$replay/completeness-empty.log"

CA72_3D_PACK="$PWD/design/pack" CA72_3D_DUMP=1   nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture   > "$replay/live-inventory.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- design/pack
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$replay/source-layout"
nice python3 -B design/concept/draw.py "$replay"

flock /home/idlewile/plugin-ui-themes/shared/omarchy-cycles.lock bash -c '
  set -e
  uptime
  free -h
  df -h "$1"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
  export XDG_CACHE_HOME="$1/cache"
  exec nice /home/idlewile/tmp-ms20-blender/.venv/bin/python -B design/concept/hero.py "$1"
' flight-director "$replay"
```

The correct filled result is 449 controls, 155 mapped parameters, 310 non-parameter controls, and zero missing, duplicate, extra or unmapped entries. The manifest records one primary binding per parameter and alternate parameters together when they share one piece of hardware. Each dynamically populated list or menu row is represented by a reusable template. The inventory dump includes every ID and binding. Three exclusions have recorded reasons.

The existing compositor baseline can be replayed with the mounted lab artifact from `origin/main`. It verifies lower controls, EXP and the browser and shows the starting page set. The themed ARP proof comes from its editor controls. The existing compositor has no ARP scene.

```bash
nice cargo run --locked -j2 -p ca72-panel --example render_full_3d --   crates/ca72-panel/assets/cycles3d   /mnt/lab-ca72/artifacts/ca-72/ca72-3d-minimoog-ui/preset-cycles/lower   "$replay/baseline-preview"
nice cargo test --locked -j2 -p ca72-panel -- --test-threads=2
nice cargo test --locked -j2 -p ca72-plugin --lib every_control_operates_a_parameter
nice cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

Release the replay lease with `fleet release <lease-id>` when finished.

## Builder artifacts

All these files are under `/home/idlewile/plugin-ui-renders/ca-72/flight-director-65/concept-1/`. The SVGs with the same basenames as the layout PNGs are vector proofs.

| File | Evidence |
| --- | --- |
| `cycles-hero.png` | Main flat-orthographic 3840 × 2409 Cycles study. One state of the upper desk, rail, wheels and KEYS |
| `console-profile.png` | Angled chassis study under the same rig. Shows the 9.5° slope relative to the console base |
| `layout-proof.png` | Full upper plate and KEYS proof at 3840 × 2410 |
| `layout-global.png` | GLOBAL page and wheels |
| `layout-lfo.png` | Four LFO channels |
| `layout-macro.png` | MACRO lanes beside the keybed |
| `layout-arp.png` | ARP above the keyboard, using the live source control inventory |
| `layout-exp.png` | EXP and velocity controls |
| `layout-fx.png`, `layout-fx-pins.png`, `layout-fx-browser.png` | Standalone effect slots, per-slot pins and browser |
| `layout-presets.png`, `layout-preset-edit.png`, `layout-midi-list.png` | Preset, editing and MIDI Learn views |
| `layout-settings.png`, `layout-settings-submenu.png`, `layout-parameter-menu.png` | Settings and per-control menus |
| `layout-modulation.png`, `layout-notices.png` | Routing actions, notifications and release notes |
| `layout-standalone.png`, `layout-standalone-settings.png` | Standalone tempo corner and audio/MIDI settings |
| `crop-dial.png`, `crop-lamp-button.png`, `crop-guard.png` | 1:1 hero detail of knobs, lamp pushbuttons and guarded toggles |
| `crop-display.png`, `crop-keybed.png`, `crop-engraving.png` | 1:1 hero detail of glass, keys, crackle and lettering |
| `initial-hero.png`, `initial-layout.png` | Earlier concept before recovering exact theme entry #6 |
| `completeness-filled.log`, `completeness-empty.log`, `themed-seed.log` | Source check, required rejection and live inventory dump |
| `check-pack.log`, `panel-tests.log`, `editor-mapping-test.log`, `clippy.log` | Layout, Rust tests and lints |
| `export-lower.log`, `render-full-3d-baseline.log`, `cycles.log` | Source key geometry export, existing compositor baseline and themed render logs |
| `concept.sha256` | Hashes of the builder's final artwork and verification logs |

To reproduce the 1:1 crops after rendering, set `images="$replay"` and run the following.

```bash
magick "$images/cycles-hero.png" -crop 555x390+1810+225 +repage "$images/crop-dial.png"
magick "$images/cycles-hero.png" -crop 480x270+585+340 +repage "$images/crop-lamp-button.png"
magick "$images/cycles-hero.png" -crop 690x250+3135+1110 +repage "$images/crop-guard.png"
magick "$images/cycles-hero.png" -crop 900x245+1480+1340 +repage "$images/crop-display.png"
magick "$images/cycles-hero.png" -crop 720x560+545+1568 +repage "$images/crop-keybed.png"
magick "$images/cycles-hero.png" -crop 600x290+1750+60 +repage "$images/crop-engraving.png"
```
