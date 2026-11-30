#!/usr/bin/env bash
# Rebuild the vector evidence at a clean, committed theme revision. No build or rendering.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
output=$(realpath -m "${1:?usage: bash design/replay.sh NEW_EVIDENCE_DIRECTORY PLUGIN_KIT_MATERIALS_RS}")
kit_source=$(realpath "${2:?pass plugin-kit-materials/src/lib.rs from the locked revision}")
inputs="$HOME/plugin-ui-themes/inputs"
mkdir "$output"
export LC_ALL=C

(cd "$HOME" && sha256sum -c "$inputs/overnight-checksums.sha256") > "$output/input-checksums.log"
cp "$kit_source" "$output/plugin-kit-materials.rs"
(
    cd "$output"
    echo '4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2  plugin-kit-materials.rs' | sha256sum -c
) > "$output/display-source.log"
{
    git rev-parse HEAD
    git ls-tree -r HEAD -- design crates/ca72/src/voice.rs crates/ca72-plugin crates/ca72-panel/src
    fc-match -f 'Caption font: %{family} / %{style}\n' 'URW Gothic:style=Demi'
    sha256sum third_party/urw-gothic/URWGothic-Demi.otf
} > "$output/source-commit.log"

python3 -B design/elevations.py "$inputs/inventories/ca-72.toml" "$output/plugin-kit-materials.rs" "$output" > "$output/source-draft.log"
{
    cmp design/controls.toml "$output/controls.toml"
    cmp design/layout.toml "$output/layout.toml"
    for default in "$output"/*-default.svg; do
        name=${default%-default.svg}
        cmp <(tail -n +2 "$default") <(tail -n +2 "$name-minimum.svg")
        cmp <(tail -n +2 "$default") <(tail -n +2 "$name-4k-placement.svg")
        printf '%s shares outlines at 860, 1380 and 3840 px\n' "${name##*/}"
        if [[ -f "design/proofs/${default##*/}" ]]; then
            cmp "$default" "design/proofs/${default##*/}"
        fi
    done
} > "$output/placement.log"
(
    cd "$output"
    sha256sum -- *.svg *.toml *.rs *.log > SHA256SUMS
    sha256sum -c SHA256SUMS
)
