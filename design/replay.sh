#!/usr/bin/env bash
# CPU-only evidence replay. Run from the Clear Shell '99 worktree.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(realpath --canonicalize-missing "$1")"
inputs="${2:-$HOME/plugin-ui-themes/inputs}"
kit_font="${3:-}"
if [[ -z "$kit_font" ]]; then
  candidates=("$HOME"/.cargo/git/checkouts/plugin-kit-*/91faf69/crates/plugin-kit-materials/src/lib.rs)
  kit_font="${candidates[0]}"
fi
mkdir -p -- "$out"
inputs="$(realpath "$inputs")"
kit_font="$(realpath "$kit_font")"
export PYTHONDONTWRITEBYTECODE=1
(cd "$inputs/../.." && sha256sum -c plugin-ui-themes/inputs/overnight-checksums.sha256) |
  tee "$out/shared-input-verification.log"
sha256sum -c design/source-inputs.sha256 | tee "$out/source-input-verification.log"
printf '%s  %s\n' '4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2' "$kit_font" |
  tee "$out/plugin-kit-font.sha256" | sha256sum -c
python3 design/inventory.py "$inputs/inventories/ca-72.toml" "$out" | tee "$out/source-replay.log"
python3 design/draw.py "$out" "$kit_font" | tee "$out/drawing-replay.log"
