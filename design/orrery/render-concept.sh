#!/usr/bin/env bash
# Run on the leased Omarchy GPU. Source replay writes the layout and glyph exports.
set -euo pipefail
out=$(realpath -m "${1:?provide an external evidence directory}")
drawing=${ORRERY_DRAWING_PYTHON:-python}
blender=${ORRERY_BLENDER_PYTHON:-"$HOME/tmp-ms20-blender/.venv/bin/python"}
cd "$(git rev-parse --show-toplevel)"
export PYTHONDONTWRITEBYTECODE=1 XDG_CACHE_HOME="$out/cache" TMPDIR="$out/tmp"
mkdir -p "$out"/{checks,cache,tmp,native-4k,native-default,native-crops,materials}

git rev-parse HEAD
nice "$drawing" design/orrery/native_ink.py "$out/materials"
flock --verbose "$HOME/plugin-ui-themes/shared/omarchy-cycles.lock" bash -c '
    set -e
    uptime
    free -h
    df -h "$1"
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
    exec nice "$2" design/orrery/native.py "$1"
' orrery "$out" "$blender" > "$out/checks/cycles.log" 2>&1
nice "$drawing" design/orrery/draw.py "$out"
bash design/orrery/raster-check.sh "$out"
nice "$drawing" design/orrery/draw.py "$out" --native
nice "$drawing" design/orrery/verify-native.py "$out" > "$out/checks/native-comparison.tsv"
