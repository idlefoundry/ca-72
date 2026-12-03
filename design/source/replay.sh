#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

if [[ $# != 2 ]]; then
    echo "Usage: $0 <new evidence directory outside checkout> <plugin-kit git checkout>" >&2
    exit 2
fi

repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
out=$(realpath -m "$1")
kit=$(realpath "$2")
case "$out/" in
    "$repo/"*) echo "Evidence directory must be outside the checkout" >&2; exit 2 ;;
esac
mkdir "$out"
cd "$repo"
git diff --quiet
git diff --cached --quiet

{
    git log -1 --format='commit=%H%nparent=%P%nsubject=%s'
    git branch --show-current
    printf 'branch_base='
    git merge-base HEAD bd7f5ad8082c73f67ca5702effa574dd42316102
    printf 'host='
    hostname
    printf 'python='
    python --version
    printf 'rasterizer='
    rsvg-convert --version
    fc-match --format '%{file}\n' 'Liberation Sans:style=Bold' | xargs sha256sum
    fc-match --format '%{file}\n' 'URW Gothic:style=Demi' | xargs sha256sum
    printf 'command=%q %q %q\n' "$0" "$out" "$kit"
} > "$out/source-commit.txt"

{
    git diff --name-status origin/main...HEAD
    git diff --check origin/main...HEAD
    rustfmt --edition 2024 --check crates/ca72-plugin/tests/panel_3d_inventory.rs
    sha256sum "$HOME/plugin-ui-themes/inputs/inventories/ca-72.toml" \
        "$HOME/plugin-ui-themes/inputs/themes-50.md" "$HOME/plugin-ui-themes/inputs/overnight-brief.md"
    sha256sum design/brief.md design/controls.toml design/pack/layout.toml \
        design/source/*.py design/source/replay.sh \
        crates/ca72-plugin/tests/panel_3d/inventory.rs crates/ca72-plugin/tests/panel_3d_inventory.rs
} > "$out/source-inputs.log" 2>&1

python -u design/source/draw.py --kit "$kit" --output "$out" > "$out/source-drawing.log" 2>&1

# Compare the actual 4K raster at default size against the default SVG render.
# Small non-zero errors are expected from anti-aliasing across two sample grids.
{
    for pair in global compact keys lfo macro exp arp fx oscillator-conditional; do
        high="$out/$pair-3840.png"
        default="$out/$pair-1380.png"
        size=$(magick identify -format '%wx%h' "$default")
        echo "$pair: $(magick identify -format '%wx%h' "$high") -> $size"
        rmse=$(magick "$high" -resize "$size!" "$default" -metric RMSE -compare -format '%[distortion]' info:)
        echo "  normalized raster error: $rmse"
        awk -v error="$rmse" 'BEGIN { exit !(error >= 0 && error <= 0.06) }'
    done
} > "$out/source-raster-comparison.log" 2>&1

magick docs/panel.png -resize '1380x788!' "$out/stock-reference-1380.png"
magick "$out/stock-reference-1380.png" "$out/global-1380.png" -append "$out/stock-and-theme-1380.png"
magick "$out/global-3840.png" -crop 980x755+690+180 +repage "$out/crop-source-and-mix.png"
magick "$out/global-3840.png" -crop 1110x725+1765+205 +repage "$out/crop-ladder-seam.png"
magick "$out/global-3840.png" -crop 546x574+3260+525 +repage "$out/crop-quality-and-phones.png"
magick "$out/global-3840.png" -crop 463x885+9+1290 +repage "$out/crop-wheels-and-jacks.png"
magick "$out/parts-and-travel-3840.png" -crop 1248x382+92+528 +repage "$out/crop-key-travel.png"

(
    cd "$out"
    find . -maxdepth 1 -type f ! -name SHA256SUMS -printf '%f\0' \
        | sort -z | xargs -0 sha256sum > SHA256SUMS
    sha256sum --quiet -c SHA256SUMS
)
