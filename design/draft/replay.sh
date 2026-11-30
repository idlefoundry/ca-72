#!/usr/bin/env bash
# From the repository root. Outputs are flat SVG/PNG diagrams, generated one at a time.
set -euo pipefail
if [[ $# != 1 ]]; then
    echo "Usage: bash design/draft/replay.sh EMPTY_EVIDENCE_FOLDER" >&2
    exit 2
fi
out=$(realpath -m "$1")
if [[ -d "$out" && -n "$(find "$out" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    echo "Choose an empty evidence folder for this replay." >&2
    exit 2
fi
inputs=/home/idlewile/plugin-ui-themes/inputs
font_source=$(find /home/idlewile/.cargo/git/checkouts/plugin-kit-* \
    -path '*/91faf69/crates/plugin-kit-materials/src/lib.rs' -print -quit)
kit_revision=91faf69ae98045b9c1d3b4846c7831262353be98
[[ -f "$font_source" ]]
[[ "$(git -C "$(dirname "$font_source")" rev-parse HEAD)" == "$kit_revision" ]]
[[ -z "$(git -C "$(dirname "$font_source")" status --porcelain -- lib.rs)" ]]
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$out"
(
    cd /home/idlewile
    sha256sum -c "$inputs/overnight-checksums.sha256"
) > "$out/shared-inputs.log"
{
    git log -1 --format='Commit %H%nAuthor %an <%ae>%nCommitter %cn <%ce>'
    git branch --show-current
    git status --short
    git rev-parse origin/main
    git -C "$(dirname "$font_source")" rev-parse HEAD
    python --version
    rsvg-convert --version
    sha256sum "$font_source"
    sha256sum crates/ca72-panel/packs/official/layout.toml Cargo.lock
    git ls-files crates/ca72-panel/src crates/ca72-plugin/src crates/ca72/src tools/panel-3d design |
        xargs -r sha256sum
    cmp third_party/urw-gothic/URWGothic-Demi.otf "$(fc-match 'URW Gothic:style=Demi' -f '%{file}')"
    sha256sum third_party/urw-gothic/URWGothic-Demi.otf
} > "$out/source-identity.log"
python design/draft/draw.py "$inputs/inventories/ca-72.toml" "$font_source" "$out"
if [[ -f design/controls.toml ]]; then
    cmp design/controls.toml "$out/controls.toml"
fi
for svg in "$out"/*.svg; do
    rsvg-convert "$svg" -o "${svg%.svg}.png"
done
python design/draft/check_rasters.py "$out" > "$out/raster-replay.log"
(
    cd "$out"
    find . -maxdepth 1 -type f ! -name checksums.sha256 -print0 |
        LC_ALL=C sort -z | xargs -0 sha256sum > checksums.sha256
    sha256sum -c checksums.sha256 >/dev/null
)
