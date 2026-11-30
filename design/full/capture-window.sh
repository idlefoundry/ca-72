#!/usr/bin/env bash
# Capture an isolated X11 preview and exercise its real pointer dispatch.
set -euo pipefail
out=$(realpath "$1")
width="$2"
target="${CARGO_TARGET_DIR:-"$out/cargo-target"}/debug"
export CA72_NATIVE_LAYOUT="$PWD/design/pack"
export CA72_NATIVE_ART="$out/pack"
export CA72_NATIVE_WIDTH="$width"
export CA72_PREVIEW_FX_HELPER="$target/ca72-fx-helper"
export IDLE_FOUNDRY_SHARED=$(mktemp -d "$out/tmp/window-$width.XXXXXX")
mkdir -p "$IDLE_FOUNDRY_SHARED" "$out/window"
export target out width
xvfb-run -a -s '-screen 0 4080x2400x24 -dpi 96' bash <<'CAPTURE'
set -euo pipefail
nice -n 12 "$target/examples/native_preview" > "$out/checks/window-$width.log" 2>&1 &
pid=$!
trap 'if kill -0 "$pid" 2>/dev/null; then kill -TERM "$pid"; wait "$pid" || true; fi' EXIT
for attempt in $(seq 1 90); do
    kill -0 "$pid"
    window=$(xdotool search --onlyvisible --name '^CA-72' 2>/dev/null | tail -1 || true)
    if [[ -n "$window" ]]; then
        break
    fi
    sleep .5
done
test -n "$window"
xwininfo -id "$window" > "$out/checks/window-$width-geometry.log"
xwininfo -root -tree > "$out/checks/window-$width-tree.log"
grep -q "Width: $width" "$out/checks/window-$width-geometry.log"
# The standalone host has a native child. Capture the screen region so the child is included.
capture() {
    import -window root -crop "${width}x$(( (width*1775+1554)/3108 ))+0+0" "$1"
}
for attempt in $(seq 1 45); do
    capture "$out/window/$width-initial.png"
    if identify -format '%[fx:mean>0.03]' "$out/window/$width-initial.png" | grep -q '^1$'; then
        break
    fi
    sleep .5
done
identify -format '%[fx:mean>0.03]' "$out/window/$width-initial.png" | grep -q '^1$'
# The fresh session opens the source release note. Use its visible button on the child.
px() { printf '%d\n' "$(($1*width/3108))"; }
xdotool mousemove --window "$window" "$(px 2535)" "$(px 1548)" click 1
sleep 1
capture "$out/window/$width-keys.png"
xdotool mousemove --window "$window" "$(px 3011)" "$(px 978)" click 1
sleep 1
capture "$out/window/$width-settings.png"
! cmp -s "$out/window/$width-keys.png" "$out/window/$width-settings.png"
xdotool windowfocus "$window" key Escape ctrl+q
for attempt in $(seq 1 20); do
    if ! kill -0 "$pid" 2>/dev/null; then
        status=0
        wait "$pid" || status=$?
        printf 'preview_exit=%s\n' "$status" > "$out/checks/window-$width-close.log"
        if (( status == 0 )); then
            exit 0
        fi
        # The production wrapper can time out stopping the device-free session
        # after the native window has closed. Preserve the diagnostic.
        grep -Fq 'Standalone shutdown did not finish within two seconds' "$out/checks/window-$width.log"
        exit
    fi
    sleep .25
done
printf 'preview_exit=timeout; terminated by the private Xvfb capture\n' > "$out/checks/window-$width-close.log"
exit 1
CAPTURE
