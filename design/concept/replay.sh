#!/usr/bin/env bash
# Reproduce the drawings and bind the evidence to the exact checked-out theme commit.
set -euo pipefail
export LC_ALL=C
if [[ $# -ne 1 || $1 != /* ]]; then
  printf 'Usage: %s /absolute/new/evidence/directory\n' "$0" >&2
  exit 2
fi
out=$1
repo=$(git rev-parse --show-toplevel)
cd "$repo"
test -z "$(git status --porcelain)"
if [[ -e "$out" ]]; then
  printf 'Evidence directory already exists: %s\n' "$out" >&2
  exit 2
fi
mkdir -p "$out"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/exchange-replay.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

git rev-parse HEAD > "$out/drawing-commit.txt"
git log -2 --format='%H %s' > "$out/commit-history.log"
uname -sn > "$out/toolchain.log"
uptime >> "$out/toolchain.log"
rsvg-convert --version >> "$out/toolchain.log"
magick -version >> "$out/toolchain.log"
python3 --version >> "$out/toolchain.log"
python3 -c 'import fontTools; print("fontTools", fontTools.__version__)' >> "$out/toolchain.log"

(cd "$HOME" && sha256sum -c "$HOME/plugin-ui-themes/inputs/overnight-checksums.sha256") \
  > "$out/overnight-inputs.log"
rg -Fxf <(sed -n '/^23\. \*\*Exchange Switchboard\*\*/p' design/brief.md) \
  "$HOME/plugin-ui-themes/inputs/themes-50.md" > "$out/canonical-entry.log"
git ls-files -z design crates/ca72-panel/src crates/ca72-panel/packs/official/layout.toml \
  crates/ca72-plugin/src/{editor.rs,params.rs,standalone_settings.rs,lib.rs} \
  crates/ca72-plugin/tests/panel_3d_inventory.rs crates/ca72-plugin/tests/panel_3d \
  crates/ca72/src/voice.rs third_party/urw-gothic/URWGothic-Demi.otf |
  xargs -0 sha256sum > "$out/source-files.sha256"
sha256sum -c "$out/source-files.sha256" > "$out/source-files.log"

rev=91faf69ae98045b9c1d3b4846c7831262353be98
if [[ -n ${CA72_KIT_SOURCE:-} ]]; then
  cp -- "$CA72_KIT_SOURCE" "$scratch/plugin-kit-materials.rs"
else
  gh api "repos/idlefoundry/plugin-kit/contents/crates/plugin-kit-materials/src/lib.rs?ref=$rev" \
    --jq '.content' | base64 -d > "$scratch/plugin-kit-materials.rs"
fi
(cd "$scratch" && printf '%s  %s\n' \
  4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2 plugin-kit-materials.rs |
  sha256sum -c -) > "$out/plugin-kit-glyph-source.log"

{
  python3 -B design/concept/inventory.py "$scratch"
  cmp "$scratch/controls.toml" design/controls.toml
  cmp "$scratch/layout.toml" design/pack/layout.toml
  printf '%s\n' 'Generated manifest and pack geometry match the exact commit byte for byte.'
  rg -n 'const (X|Y|WIDTH|HEIGHT|ROW_Y|ROW_H|BUTTON_Y|ROWS):|self.app.refresh\(\).err|285.0, "REFRESH"' \
    crates/ca72-plugin/src/standalone_settings.rs
} > "$out/source-replay.log"

python3 -B design/concept/draw.py "$out" --plugin-kit-source "$scratch/plugin-kit-materials.rs" \
  > "$out/drawing-audit.log"
python3 -B design/concept/raster.py "$out" > "$out/caption-clearance.tsv"

# Literal resolution crops of the native-width drawings, cropped without resampling.
magick "$out/4k/host-global.png" -crop 1090x420+980+170 +repage "$out/crop-voice.png"
magick "$out/4k/host-lfo.png" -crop 900x825+460+1470 +repage "$out/crop-jack-field.png"
magick "$out/4k/parts-study.png" -crop 2250x400+100+880 +repage "$out/crop-key-travel.png"
magick "$out/4k/standalone-audio-midi-open.png" -crop 375x155+467+2010 +repage "$out/crop-refresh.png"

cd "$out"
find . -type f ! -name evidence.sha256 ! -name checksum-verification.log -print0 |
  sort -z | xargs -0 sha256sum > evidence.sha256
sha256sum -c evidence.sha256 > checksum-verification.log
