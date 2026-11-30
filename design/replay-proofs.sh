#!/usr/bin/env bash
# CPU-only source replay. Optional second argument selects a fresh output directory.
set -euo pipefail
cd "$(dirname "$0")/.."
dot_source=${1:?Pass an absolute path to pinned plugin-kit-materials/src/lib.rs}
inputs=${CA72_THEME_INPUTS:-"$HOME/plugin-ui-themes/inputs"}
out=${2:-$(mktemp -d "${TMPDIR:-/tmp}/ca72-basalt-replay.XXXXXXXX")}
if [[ -e "$out/default.svg" ]]; then
    echo "Use a fresh output directory." >&2
    exit 1
fi
uv run --no-project --with fonttools==4.60.1 python design/draw-proofs.py \
    --inventory "$inputs/inventories/ca-72.toml" --dot-source "$dot_source" --output "$out"
diff -qr design/proofs "$out"
echo "Committed and replayed drawings match byte for byte."
mkdir -p "$out/raster"
for proof in "$out"/*.svg; do
    name=$(basename "$proof" .svg)
    rsvg-convert -o "$out/raster/$name.png" "$proof"
done
rsvg-convert -w 3840 -o "$out/raster/default-3840.png" "$out/default.svg"
rsvg-convert -w 3840 -o "$out/raster/source-comparison-3840.png" "$out/source-comparison.svg"
echo "All drawings rasterized at 1380 px, plus default and source comparison at 3840 px."
echo "Replay output: $out"
