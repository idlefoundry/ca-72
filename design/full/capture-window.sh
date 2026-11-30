#!/usr/bin/env bash
# Capture an isolated X11 preview and exercise its real pointer dispatch.
set -euo pipefail
out=$(realpath "$1")
width="$2"
target="$out/cargo-target/debug"
export CA72_PNEUMATIC_LAYOUT="$PWD/design/pack"
export CA72_PNEUMATIC_ART="$out/pack"
export CA72_PNEUMATIC_WIDTH="$width"
export CA72_PREVIEW_FX_HELPER="$target/ca72-fx-helper"
IDLE_FOUNDRY_SHARED=$(mktemp -d /dev/shm/ca72-pneumatic-preview.XXXXXXXX)
export IDLE_FOUNDRY_SHARED
trap 'rm -rf -- "$IDLE_FOUNDRY_SHARED"' EXIT
mkdir -p "$out/window"
export target out width
xvfb-run -a -s '-screen 0 4080x2400x24 -dpi 96' bash <<'CAPTURE'
set -euo pipefail
nice -n 12 "$target/examples/pneumatic_preview" > "$out/checks/window-$width.log" 2>&1 &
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
# Startup may show What's New for a fresh sandbox. Escape closes the notice.
xdotool windowfocus "$window" key Escape
sleep 1
capture "$out/window/$width-keys.png"
px() { printf '%d\n' "$(($1*width/3108))"; }
xdotool mousemove --window "$window" "$(px 3011)" "$(px 978)" click 1
sleep 1
capture "$out/window/$width-settings.png"
# The source Settings menu reflows on a narrower viewport, moving its standalone row.
if [[ "$width" == 1380 ]]; then
    audio_y=1297
else
    audio_y=1478
fi
xdotool mousemove --window "$window" "$(px 2800)" "$(px "$audio_y")" click 1
sleep 1
capture "$out/window/$width-audio-midi.png"
python -B - "$out/window/$width-keys.png" "$out/window/$width-audio-midi.png" <<'PY'
from PIL import Image, ImageStat
import sys

def corner(path):
    with Image.open(path) as image:
        return ImageStat.Stat(image.convert("L").crop((30, 30, 80, 70))).mean[0]

# The native modal scrim extends over the entire cabinet, including the nameplate.
assert corner(sys.argv[2]) < corner(sys.argv[1])*.7, "Audio & MIDI did not open"
PY
xdotool mousemove --window "$window" "$(px 550)" "$(px 1548)" click 1
sleep 1
capture "$out/window/$width-audio-midi-refresh.png"
xdotool windowfocus "$window" key Escape
# Let the device-free host process the refresh and the modal close before quitting.
sleep 3
xdotool windowfocus "$window" key ctrl+q
for attempt in $(seq 1 20); do
    if ! kill -0 "$pid" 2>/dev/null; then
        wait "$pid"
        exit
    fi
    sleep .25
done
echo "Preview process did not exit after Ctrl+Q" >&2
exit 1
CAPTURE
