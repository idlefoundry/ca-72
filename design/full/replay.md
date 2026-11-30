# Streamline Broadcast full preview replay

The preview builds on the [approved concept](../critic.md) at
`777c4be5b783f37b08e615827cdd65ead923d2be`. The feature-gated production editor
integration was adapted from the published CA-72 mechanical checkpoint
`c5c2f3d6ceeb26b5c80aa1ba653aec981a587ea9`. The standalone layout, cabinet,
phenolic and nickel materials, popup palette, amber lenses and part poses are
Streamline's own. The feature is opt-in. The dedicated native example opens
the shipped editor on a device-free standalone wrapper with a private state
directory. Its CLAP replay uses the same source renderer and hosted rail.

## Reproduce the evidence

Run from the exact review commit in a separate worktree. Use an Omarchy lease,
a private target directory and the serial OptiX lock. The paths are local to
the render host.

```bash
set -euo pipefail
out="$HOME/plugin-ui-renders/ca-72/streamline-broadcast/full-replay"
mkdir -p "$out"/{checks,pack,tmp}
export CARGO_TARGET_DIR="$out/cargo-target" TMPDIR="$out/tmp"
bash design/concept/replay-source.sh "$out" > "$out/checks/source-replay.log" 2>&1
bash design/concept/replay-transitions.sh "$out"

flock --verbose "$HOME/plugin-ui-themes/shared/omarchy-cycles.lock" bash -c '
  set -e
  hostname
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$1"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
  export XDG_CACHE_HOME="$1/cache"
  exec nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/concept/hero.py --native "$1"
' streamline-broadcast "$out" > "$out/checks/cycles.log" 2>&1

nice python -B design/concept/plates.py "$out" --native-print-only
nice python -B design/full/pack_assets.py "$out"
nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/full/verify_scene.py "$out"
nice python -B design/concept/plates.py "$out"
nice python -B design/concept/audit.py "$out"
bash design/full/replay-runtime.sh "$out"
```

The normal source inventory and preview renderer prove different things.
`replay-source.sh` walks the host parameter map and source hit geometry and
checks the manifest, including the empty inventory and the individual REFRESH, ULTRA, GLIDE socket,
and DECAY socket omissions. The Blender scene check verifies named physical parts and isolated
source-compositor studies. Each study uses the actual rendered pixels and placement
returned by production draw and hit code at both widths. The study collections
are hidden when rendering the cabinet and remain separate from live artwork. The RGBA frame hashes and transparent borders are replayed from
the packed atlases. The installed renderer is driven at 3840 and 1380 px. It
captures source-dispatched transitions, representative latched/held states
and all 25 surface families. The two native X11 windows independently prove
the real editor viewport and input path. Parameter evidence records the host
calls actually observed during replay.

The passive sockets share the stock `art::passive_left_jacks` source with the
panel, lower-art exporter and completeness check. The native editor replay probes
each fixture while the wheel area is visible and checks for no host gesture,
route, menu or pixel change during a press. The GLIDE and DECAY labels are
shifted beside their active rockers to keep the newly rendered mounts clear.

The builder's evidence is in
`~/plugin-ui-renders/ca-72/streamline-broadcast/full-1`. From that directory,
`sha256sum -c checkpoint.sha256` verifies a development checkpoint. A complete
review uses `python -B design/full/freeze.py <evidence directory>` and verifies
`full.sha256`. The separate names keep partial evidence from being mistaken for a
full freeze. The per-ID ledgers and `checks/full-summary.json` list open gates.
