#!/usr/bin/env bash
# Use from the isolated Streamline worktree after the physical pack is built.
set -euo pipefail

out=$(realpath "${1:?full preview output directory}")
mkdir -p "$out"/{checks,tmp,replay,window}
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$out/cargo-target"}
export TMPDIR="$out/tmp"
{
  hostname
  uptime
  cat /proc/pressure/{cpu,memory,io}
  free -h
  df -h "$out"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
} > "$out/checks/runtime-load.log"

build() {
  nice cargo --config 'profile.dev.package.ca72-panel.opt-level=3' \
    --config 'profile.dev.package.ca72-plugin.opt-level=2' "$@"
}

build build --locked -j2 -p ca72-plugin --features native-preview --example native_preview \
  > "$out/checks/preview-build.log" 2>&1
nice cargo build --locked -j2 -p ca72-fx-helper > "$out/checks/helper-build.log" 2>&1

export CA72_NATIVE_LAYOUT="$PWD/design/pack" CA72_NATIVE_ART="$out/pack" CA72_NATIVE_REVIEW="$out/replay"
build test --locked -j2 -p ca72-plugin --features native-preview --lib \
    native_preview_replay -- --ignored --nocapture --test-threads=1 \
  > "$out/checks/native-interactions.log" 2>&1

context_status=0
build test --locked -j2 -p ca72-plugin --features native-preview --lib \
  native_context_replay -- --ignored --nocapture --test-threads=1 \
  > "$out/checks/context-interactions.log" 2>&1 || context_status=$?

bash design/full/capture-window.sh "$out" 1380
bash design/full/capture-window.sh "$out" 3840
startup_status=0
bash design/full/capture-error-window.sh "$out" || startup_status=$?
nice python -B design/full/verify_outputs.py "$out" > "$out/checks/full-verification.log" 2>&1

if [[ ! -f "$out/tmp/physical-base.blend" ]]; then
  cp "$out/streamline-broadcast.blend" "$out/tmp/physical-base.blend"
fi
blender_python="$HOME/tmp-ms20-blender/.venv/bin/python"
nice "$blender_python" -B design/full/bind_compositor.py "$out" > "$out/checks/compositor-scene.log" 2>&1
nice "$blender_python" -B design/full/verify_scene.py "$out" > "$out/checks/scene.log" 2>&1
nice python -B design/full/verify_outputs.py "$out" > "$out/checks/full-verification.log" 2>&1
exit "$((context_status || startup_status))"
