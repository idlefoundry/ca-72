#!/usr/bin/env bash
# CPU-only evidence. Worktree and supplied inputs are read-only during replay.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
output=$(realpath -m "${1:?pass a new evidence directory outside the worktree}")
case "$output/" in "$PWD/"*) echo "Use an output directory outside the worktree" >&2; exit 2;; esac
kit_source=$(realpath "${2:?pass plugin-kit-materials/src/lib.rs from the locked revision}")
inputs="${HOME}/plugin-ui-themes/inputs"
git diff --exit-code -- .
git diff --cached --exit-code -- .
test -z "$(git status --porcelain --untracked-files=normal)"
mkdir "$output"
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
(cd "$HOME" && sha256sum -c "$inputs/overnight-checksums.sha256") > "$output/input-checksums.log"
cp "$kit_source" "$output/plugin-kit-materials.rs"
(cd "$output" && echo '4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2  plugin-kit-materials.rs' | sha256sum -c) > "$output/glyph-source.log"
cat > "$output/fonts.conf" <<FONTS
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
  <dir>$PWD/third_party/gnu-freefont</dir>
  <dir>$PWD/third_party/urw-gothic</dir>
</fontconfig>
FONTS
export FONTCONFIG_FILE="$output/fonts.conf"
{
    git rev-parse HEAD
    git branch --show-current
    git merge-base HEAD origin/main
    git ls-tree -r HEAD -- design crates/ca72/src/voice.rs crates/ca72-plugin/src crates/ca72-plugin/tests crates/ca72-panel/src crates/ca72-panel/packs
    font=$(fc-match -f '%{file}' 'URW Gothic:style=Demi')
    note=$(fc-match -f '%{file}' FreeSerif)
    cmp "$font" third_party/urw-gothic/URWGothic-Demi.otf
    cmp "$note" third_party/gnu-freefont/FreeSerif-notes.otf
    sha256sum "$font" "$note"
    rsvg-convert --version
} > "$output/source-commit.log"
python3 -B design/concept/draw.py "$inputs/inventories/ca-72.toml" "$output/plugin-kit-materials.rs" "$output" > "$output/source-replay.log"
cmp design/controls.toml "$output/controls.toml"
{
    for proof in "$output"/*-default.svg; do
        native=${proof%-default.svg}-4k-placement.svg
        cmp <(tail -n +2 "$proof") <(tail -n +2 "$native")
        for svg in "$proof" "$native"; do
            raster=${svg%.svg}.png
            rsvg-convert "$svg" -o "$raster"
            magick identify -format '%f %wx%h\n' "$raster"
        done
    done
    magick "$output/03-global-4k-placement.png" -resize 1380x "$output/03-global-4k-downscaled.png"
    magick "$output/02-compact-host-4k-placement.png" -resize 1380x "$output/02-compact-host-4k-downscaled.png"
    for spec in 'filter:870x600+2260+260' 'wheels:450x870+18+1301' 'rail:1550x100+2260+1165'; do
        magick "$output/03-global-4k-placement.png" -crop "${spec#*:}" +repage "$output/crop-${spec%%:*}.png"
    done
    magick "$output/04-conditional-osc-and-held-keys-4k-placement.png" -crop 440x795+496+1367 +repage "$output/crop-keys.png"
    magick "$output/14-hardware-study-4k-placement.png" -crop 1750x405+2070+1010 +repage "$output/crop-key-travel.png"
} > "$output/raster-dimensions.log"
(
    cd "$output"
    sha256sum -- *.svg *.png *.toml *.rs *.log *.conf > SHA256SUMS
    sha256sum -c SHA256SUMS
)
