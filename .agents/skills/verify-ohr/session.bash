#!/usr/bin/env bash
# Source from the private Xvfb shell described in SKILL.md.
: "${OHR_EVIDENCE:?Set OHR_EVIDENCE to an absolute evidence directory}"
: "${OHR_BINARY:?Set OHR_BINARY to the absolute standalone executable path}"
if [[ $OHR_EVIDENCE != /* || $OHR_BINARY != /* || ! -x $OHR_BINARY ||
      ! ${XAUTHORITY:-} =~ /xvfb-run\.[^/]+/Xauthority(\.[^/]+)?$ ]]; then
    printf '%s\n' 'Use absolute paths and start this shell with xvfb-run.' >&2
    return 1
fi

mkdir -p -- "$OHR_EVIDENCE" || return 1
ohr_scratch=$(mktemp -d /tmp/ohr-verify.XXXXXXXX) || return 1
mkdir -m 700 "$ohr_scratch"/{state,data,config,cache,runtime} || {
    rm -rf -- "$ohr_scratch"
    return 1
}
ohr_pid=
ohr_window=

ohr_doctor() {
    [[ -n $ohr_pid && -n $ohr_window ]] || return 1
    [[ $(readlink "/proc/$ohr_pid/exe") == "$(realpath "$OHR_BINARY")" ]] || return 1
    xwininfo -id "$ohr_window" | awk '
        /Width:/ || /Height:/ {print}
        /Map State: IsViewable/ {print; ready=1}
        END {exit !ready}'
}

ohr_launch() {
    [[ -z $ohr_pid ]] || return 1
    # The private display should have no previous Ohr editor or startup error.
    if xdotool search --class '^CA-72$' >/dev/null 2>&1; then
        printf '%s\n' 'Ohr already has a window on this display.' >&2
        return 1
    fi
    env XDG_DATA_HOME="$ohr_scratch/data" XDG_CONFIG_HOME="$ohr_scratch/config" \
        XDG_CACHE_HOME="$ohr_scratch/cache" XDG_RUNTIME_DIR="$ohr_scratch/runtime" \
        IDLE_FOUNDRY_SHARED="$ohr_scratch/data" CA72_SEATS_DIR="$ohr_scratch/runtime" \
        CA72_FX_STANDARD_FOLDERS=0 CA72_FX_PATH= \
        "$OHR_BINARY" --no-devices --state-dir "$ohr_scratch/state" \
        >>"$OHR_EVIDENCE/standalone.log" 2>&1 &
    ohr_pid=$!
    printf 'Launched Ohr PID %s on display %s\n' "$ohr_pid" "$DISPLAY"
    local attempt
    for ((attempt = 0; attempt < 300; attempt++)); do
        kill -0 "$ohr_pid" 2>/dev/null || break
        if ohr_window=$(xdotool search --onlyvisible --limit 1 --class '^CA-72$' 2>/dev/null) &&
           [[ $(xdotool getwindowname "$ohr_window") == CA-72 ]] &&
           ohr_doctor >/dev/null; then
            xdotool windowfocus --sync "$ohr_window"
            return
        fi
        sleep 0.1
    done
    printf 'Ohr editor did not appear. See %s/standalone.log\n' "$OHR_EVIDENCE" >&2
    return 1
}

ohr_click() {
    ohr_doctor >/dev/null || return 1
    printf 'Click %s at window-relative (%s, %s)\n' "$1" "$2" "$3"
    xdotool mousemove --window "$ohr_window" "$2" "$3" click 1
}

ohr_shot() {
    ohr_doctor >/dev/null || return 1
    import -window "$ohr_window" "$OHR_EVIDENCE/$1.png"
}

ohr_quit() {
    ohr_doctor >/dev/null || return 1
    printf '%s\n' 'Press Ctrl+Q'
    xdotool windowfocus --sync "$ohr_window" key ctrl+q || return 1
    local attempt status=0
    for ((attempt = 0; attempt < 100; attempt++)); do
        if ! kill -0 "$ohr_pid" 2>/dev/null; then
            wait "$ohr_pid" || status=$?
            ohr_pid=
            ohr_window=
            printf 'Ohr exit status %s\n' "$status"
            return "$status"
        fi
        sleep 0.1
    done
    printf '%s\n' 'Ohr did not exit within 10 seconds.' >&2
    return 1
}

ohr_cleanup() {
    if [[ -n $ohr_pid ]]; then
        ohr_quit || {
            # Limit signals to the live job started by this shell.
            if jobs -pr | grep -Fxq "$ohr_pid"; then
                kill "$ohr_pid" 2>/dev/null || :
                local attempt
                for ((attempt = 0; attempt < 20; attempt++)); do
                    kill -0 "$ohr_pid" 2>/dev/null || break
                    sleep 0.1
                done
                if jobs -pr | grep -Fxq "$ohr_pid"; then
                    kill -KILL "$ohr_pid" 2>/dev/null || :
                fi
            fi
            wait "$ohr_pid" 2>/dev/null || :
            ohr_pid=
            ohr_window=
        }
    fi
    rm -rf -- "$ohr_scratch"
}

trap ohr_cleanup EXIT
