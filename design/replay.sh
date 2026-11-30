#!/usr/bin/env bash
# Rebuild the drawing evidence for the current theme commit in a new directory.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
out=${1:?usage: bash design/replay.sh NEW_OUTPUT_DIRECTORY}
out=$(realpath -m "$out")
mkdir "$out"
inputs="$HOME/plugin-ui-themes/inputs"
kit_rev=91faf69ae98045b9c1d3b4846c7831262353be98
export LC_ALL=C
export MAGICK_THREAD_LIMIT=1

(cd "$HOME" && sha256sum -c "$inputs/overnight-checksums.sha256") > "$out/overnight-replay.log"
if [[ $# -ge 2 ]]; then
    cp -- "$2" "$out/plugin-kit-materials.rs"
else
    gh api -H 'Accept: application/vnd.github.raw+json' \
        "repos/idlefoundry/plugin-kit/contents/crates/plugin-kit-materials/src/lib.rs?ref=$kit_rev" \
        > "$out/plugin-kit-materials.rs"
fi
(cd "$out" && echo '4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2  plugin-kit-materials.rs' \
    | sha256sum -c) > "$out/glyph-replay.log"
{
    printf 'Theme commit %s\n' "$(git rev-parse HEAD)"
    printf 'Source files at that commit\n'
    git ls-tree -r HEAD -- design crates/ca72-panel/src crates/ca72-plugin/src
} > "$out/source-commit.log"

python3 -B design/draw.py \
    --snapshot "$inputs/inventories/ca-72.toml" \
    --plugin-kit-source "$out/plugin-kit-materials.rs" \
    --out "$out" > "$out/source-replay.log"

previous=${3:-}
if [[ -n $previous ]]; then
    (cd "$previous" && sha256sum -c SHA256SUMS > /dev/null)
fi
for svg in "$out"/*-default.svg "$out"/*-4k.svg; do
    image=${svg%.svg}.png
    if [[ -n $previous ]] && cmp -s "$svg" "$previous/${svg##*/}"; then
        cp -- "$previous/${image##*/}" "$image"
    else
        rsvg-convert "$svg" -o "$image"
    fi
done
for variant in default 4k; do
    img="$out/01-host-global-$variant.png"
    case $variant in
        default) upper=410x165+25+50; lower=447x155+10+514 ;;
        4k) upper=1140x459+70+139; lower=1244x431+28+1430 ;;
    esac
    magick "$img" -crop "$upper" +repage "$out/selector-crop-$variant.png"
    magick "$img" -crop "$lower" +repage "$out/performance-crop-$variant.png"
done
{
    rsvg-convert --version
    fc-match -f 'Legend font %{family} / %{style}\n' 'Liberation Sans:style=Bold'
    for image in "$out"/*.png; do
        magick identify -ping -format '%f %wx%h\n' "$image"
    done
    for large in "$out"/*-4k.svg; do
        short=${large%-4k.svg}-default.svg
        # All paths and their positions must be byte-identical below the viewport declaration.
        cmp <(tail -n +2 "$large") <(tail -n +2 "$short")
        printf '%s: identical paths at 3840 and 1380 widths\n' "${large##*/}"
    done
} > "$out/raster-replay.log"
(cd "$out" && sha256sum -- *.svg *.png *.json *.log plugin-kit-materials.rs > SHA256SUMS)
(cd "$out" && sha256sum -c SHA256SUMS)
