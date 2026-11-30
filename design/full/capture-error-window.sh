#!/usr/bin/env bash
# This is a distinct native startup window, opened with a local test message.
set -euo pipefail
out=$(realpath "$1")
preview="${CARGO_TARGET_DIR:-$out/cargo-target}/debug/examples/native_preview"
export out preview CA72_NATIVE_LAYOUT="$PWD/design/pack"
mkdir -p "$out/window" "$out/checks"
xvfb-run -a -s '-screen 0 1500x900x24 -dpi 96 -extension MIT-SHM' bash <<'CAPTURE'
set -euo pipefail
nice -n 12 "$preview" --startup-error-study > "$out/checks/startup-error-window.log" 2>&1 &
pid=$!
trap 'if kill -0 "$pid" 2>/dev/null; then kill -TERM "$pid"; wait "$pid" || true; fi' EXIT
for attempt in $(seq 1 65); do
    kill -0 "$pid"
    window=$(xdotool search --onlyvisible --name '^CA-72 .* error$' 2>/dev/null | tail -1 || true)
    if [[ -n "$window" ]]; then
        break
    fi
    sleep .25
done
test -n "$window"
geometry="$out/checks/startup-error-geometry.log"
xwininfo -id "$window" > "$geometry"
width=$(awk '/Width:/ {print $2}' "$geometry")
height=$(awk '/Height:/ {print $2}' "$geometry")
test "$width" -eq 720
for attempt in $(seq 1 24); do
    import -window "$window" "$out/window/startup-error.png"
    if identify -format '%[fx:mean>0.04]' "$out/window/startup-error.png" | grep -q '^1$'; then
        break
    fi
    sleep .25
done
visible=1
identify -format '%[fx:mean>0.04]' "$out/window/startup-error.png" | grep -q '^1$' || visible=0
xdotool mousemove --window "$window" 620 "$((height-39))" click 1
for attempt in $(seq 1 32); do
    if ! kill -0 "$pid" 2>/dev/null; then
        wait "$pid"
        printf 'CLOSE pointer released in source bounds, native 720x%s window exited successfully; visible_pixels=%s\n' "$height" "$visible" > "$out/checks/startup-error-close.log"
        test "$visible" -eq 1
        exit
    fi
    sleep .25
done
exit 1
CAPTURE
