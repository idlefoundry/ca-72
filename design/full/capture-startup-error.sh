#!/usr/bin/env bash
# The shipped startup-error window, with a message independent of audio hardware.
set -euo pipefail
out=$(realpath "$1")
preview=$(realpath "$2")
mkdir -p "$out/window" "$out/checks"
export out preview
xvfb-run -a -s '-screen 0 1024x768x24 -dpi 96' bash <<'CAPTURE'
set -euo pipefail
if [[ ${CA72_STARTUP_TRACE:-} == 1 ]]; then set -x; fi
pid=
trap 'if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then kill -TERM "$pid"; wait "$pid" || true; fi' EXIT
show_error() {
    nice -n 12 "$preview" --startup-error-proof &
    pid=$!
    window=
    for attempt in $(seq 1 60); do
        kill -0 "$pid"
        window=$(xdotool search --onlyvisible --name '^CA-72.*error$' 2>/dev/null | tail -1 || true)
        [[ -z "$window" ]] || break
        sleep .25
    done
    test -n "$window"
    xdotool windowfocus "$window"
}
exited() {
    for attempt in $(seq 1 30); do
        if ! kill -0 "$pid" 2>/dev/null; then
            wait "$pid"
            pid=
            return
        fi
        sleep .2
    done
    return 1
}
show_error
sleep .25
geometry=$(xwininfo -id "$window")
width=$(awk '/Width:/ {print $2}' <<< "$geometry")
height=$(awk '/Height:/ {print $2}' <<< "$geometry")
design_width=720
design_height=$(((height * design_width + width / 2) / width))
read -r l t r b < <("$preview" --startup-error-close-bounds "$design_height")
x=$(((l+r) * width / (2 * design_width)))
y=$(((t+b) * height / (2 * design_height)))
import -window "$window" "$out/window/startup-error.png"
xdotool mousemove --window "$window" "$x" "$((b*height/design_height+1))" click 1
sleep .2
kill -0 "$pid"
xdotool mousemove --window "$window" "$x" "$y" click 1
exited
printf 'pointer\t%s\t%s\t%s,%s,%s,%s\tinside dismissed, underside kept open\n' "$width" "$height" "$l" "$t" "$r" "$b" > "$out/checks/startup-error.tsv"
for key in Return Escape; do
    show_error
    xdotool key "$key"
    exited
    printf '%s\t%s\t%s\t%s,%s,%s,%s\tdismissed\n' "$key" "$width" "$height" "$l" "$t" "$r" "$b" >> "$out/checks/startup-error.tsv"
done
CAPTURE
