#!/usr/bin/env bash
# Build the CPU packet from a clean checkout at the commit being reviewed.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

if [[ $# != 1 ]]; then
  echo "Usage: design/concept/replay.sh EMPTY_OUTPUT_DIRECTORY" >&2
  exit 2
fi

cd "$(git rev-parse --show-toplevel)"
root=$PWD
out=$(realpath -m "$1")
case "$out/" in
  "$root/"*) echo "Choose an output directory outside the worktree" >&2; exit 2 ;;
esac
if [[ -n $(git status --porcelain) ]]; then
  echo "Commit the intended source before freezing evidence" >&2
  exit 2
fi
if [[ -e "$out" ]]; then
  echo "Choose a new output directory for this replay" >&2
  exit 2
fi

mkdir -p "$out/checks" "$out/inputs"
git rev-parse HEAD > "$out/COMMIT"
git branch --show-current > "$out/BRANCH"
{
  python -B -c 'import sys, PIL, fontTools; print(sys.version); print("Pillow", PIL.__version__); print("FontTools", fontTools.__version__)'
  rsvg-convert --version
} > "$out/checks/tool-versions.log"
cp design/{brief,surfaces,references}.md design/controls.toml design/concept/replay.md "$out/inputs/"
cp "$HOME/plugin-ui-themes/inputs/inventories/ca-72-stock-453.sha256" "$out/inputs/"
python -B design/concept/source_replay.py > "$out/checks/live-source.log"
printf 'controls = []\n' > "$out/checks/empty-controls.toml"
if python -B design/concept/source_replay.py --manifest "$out/checks/empty-controls.toml" > "$out/checks/empty-rejected.log" 2>&1; then
  echo "The empty manifest passed unexpectedly" >&2
  exit 1
fi
grep -q '^missing IDs$' "$out/checks/empty-rejected.log"
if python -B design/concept/source_replay.py --manifest "$HOME/plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml" > "$out/checks/stock-omissions.log" 2>&1; then
  echo "The incomplete stock manifest passed unexpectedly" >&2
  exit 1
fi
grep -Fq "drawing ['decay_jack', 'glide_jack']" "$out/checks/stock-omissions.log"
python -B design/concept/draw.py "$out" > "$out/checks/drawing.log"
python -B design/concept/verify_rasters.py "$out" > "$out/checks/raster-replay.log"

[[ $(cat "$out/COMMIT") == "$(git rev-parse HEAD)" && -z $(git status --porcelain) ]]
(
  cd "$out"
  find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
  sha256sum --quiet -c SHA256SUMS
)
