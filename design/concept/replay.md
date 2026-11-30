# Flight Director ’65 round-two replay

Use a read-only checkout of the frozen theme commit on Omarchy. The builder evidence is under `/home/idlewile/plugin-ui-renders/ca-72/flight-director-65/concept-2/`. [Round-two changes](changes-round-2.md) map the critic's findings to evidence. The round-one commit and output remain separate.

## Source inventory and proof generation

Before compiling, use the approved fleet lease or pick a compatible lease. From the checkout, set a separate output and target directory.

```bash
out=/home/idlewile/plugin-ui-renders/ca-72/flight-director-65/concept-2
replay="$out/critic/round-2"
mkdir -p "$replay/tmp"
export CARGO_TARGET_DIR="$replay/cargo-target" TMPDIR="$replay/tmp"
uptime
free -h
df -h "$replay"

nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
printf 'controls = []\n' > "$replay/empty-controls.toml"
status=0
CA72_3D_MANIFEST="$replay/empty-controls.toml"   nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture   > "$replay/completeness-empty.log" 2>&1 || status=$?
test "$status" -eq 101 && rg '449 missing' "$replay/completeness-empty.log"

CA72_3D_PACK="$PWD/design/pack" CA72_3D_DUMP=1   nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture   > "$replay/live-inventory.log" 2>&1
nice cargo run --locked -j2 -p ca72-panel --example check_pack -- design/pack
nice cargo run --locked -j2 -p ca72-panel --example export_lower_3d -- "$replay/source-layout"
nice cargo run --locked -j2 -p ca72-panel --example export_concept_art -- "$replay/native-art"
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

nice cargo clippy --locked -j2 -p ca72-panel --example export_concept_art -- -D warnings
nice cargo clippy --locked -j2 -p ca72-plugin --test panel_3d_inventory -- -D warnings
```

The comparison checks 449 physical or interactive entries. There are 139 parameter controls carrying 155 distinct host parameters, and 310 controls without a host parameter. Expected missing, duplicate, extra and unmapped counts are all zero. In the live dump, six MACRO knob positions are the source positions. The themed manifest moves those knobs up 14 units while retaining their ids, bindings, states and hit sizes.

## Evidence files

`evidence-index.tsv` lists every review file with its full path. `concept.sha256` binds the copied review evidence to `concept-commit.txt`. Each `layout-*.svg` has a matching PNG, plus a 1380 px editor-width PNG under `default/`.

| Evidence | Files |
| --- | --- |
| Primary renders | `cycles-hero.png`, **`console-profile.png`**, `default-hero.png` |
| Switch and QUALITY specimens | `switch-osc1-on.png`, `switch-osc1-off.png`, `same-switch.png`, `quality-states.png`, `native-art/quality-*.png` |
| Controls and drawers | `layout-proof`, `layout-collapsed`, `layout-global`, `layout-lfo`, `layout-macro`, `layout-exp`, `layout-arp`, `layout-fx`, `layout-fx-pins` |
| Browser and modal states | `layout-presets`, `layout-midi-list`, `layout-preset-edit`, `layout-preset-delete`, `layout-update-notice`, `layout-fx-browser`, `layout-fx-parameters` |
| Context menus and dialogs | `layout-settings`, `layout-settings-submenu`, `layout-window-size`, `layout-wheel-source`, `layout-quality-menu`, `layout-parameter-menu`, `layout-waveform-menu`, `layout-modulation`, `layout-notices`, `layout-standalone`, `layout-standalone-settings`, `layout-standalone-error` |
| Native display evidence | `native-art/display-*.png`, `native-art/digits-*.png`, `crop-displays.png` |
| 1:1 crops | `crop-source.png`, `crop-mixer.png`, `crop-quality.png`, `crop-displays.png`, `crop-engraving.png`, `crop-performance.png`, `crop-resize.png` |
| Checks | `completeness-filled.log`, `completeness-empty.log`, `live-inventory.log`, `check-pack.log`, `layout-audit.txt`, both Clippy logs, exporter and Cycles logs |

The hero and cabinet profile share the same light rig. The profile changes only the camera and render framing. The switch specimens change one modeled control while keeping the camera, crop, grade and rig fixed.
