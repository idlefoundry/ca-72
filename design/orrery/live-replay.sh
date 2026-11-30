#!/usr/bin/env bash
# CPU-light inventory replay with the approved base's prebuilt test executable.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
checker=${1:?provide the prebuilt panel_3d_inventory test executable}
out=${2:?provide the external checks directory}
root=$(git rev-parse --show-toplevel)
stock="$HOME/plugin-ui-themes/inputs/inventories/ca-72-stock-453.toml"
mkdir -p "$out"
git diff --exit-code f331211ce11287a8e90c4cb59b9ad7a7250ec340 HEAD -- crates tools Cargo.lock Cargo.toml
git diff --exit-code HEAD -- design
git rev-parse HEAD
sha256sum "$checker"

printf 'controls = []\n' > "$out/empty-controls.toml"
code=0
CA72_3D_PACK="$root/design/pack" CA72_3D_MANIFEST="$out/empty-controls.toml" \
    nice "$checker" --test-threads=1 panel_3d_manifest_covers_the_live_editor --nocapture \
    > "$out/live-empty.log" 2>&1 || code=$?
test "$code" -eq 101
rg '0 controls.*453 missing' "$out/live-empty.log"

env -u CA72_3D_PACK CA72_3D_DUMP=1 CA72_3D_MANIFEST="$stock" \
    nice "$checker" --test-threads=1 panel_3d_manifest_covers_the_live_editor --nocapture \
    > "$out/live-stock.log" 2>&1
rg '453 controls.*0 missing, 0 duplicate, 0 extra, 0 unmapped' "$out/live-stock.log"

CA72_3D_DUMP=1 CA72_3D_PACK="$root/design/pack" CA72_3D_MANIFEST="$root/design/controls.toml" \
    nice "$checker" --test-threads=1 --nocapture > "$out/live-theme.log" 2>&1
rg '453 controls.*0 missing, 0 duplicate, 0 extra, 0 unmapped|test result:' "$out/live-theme.log"

# Compare every dump field to its committed mapping, including geometry and states.
python - "$out" "$root/design/controls.toml" "$stock" <<'PY'
from pathlib import Path
import re
import sys
import tomllib

out, theme, stock = map(Path, sys.argv[1:])
for log, expected in ((out/"live-theme.log", theme), (out/"live-stock.log", stock)):
    dump = re.search(
        r"(?ms)^BEGIN CA72 MANIFEST\n(.*?)^END CA72 MANIFEST", log.read_text()
    ).group(1)
    assert tomllib.loads(dump) == tomllib.loads(expected.read_text()), log
print("Live stock and theme dumps equal their exact input manifests, field for field.")
PY
