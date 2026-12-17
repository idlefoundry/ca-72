#!/usr/bin/env bash
# Validates the bundles in target/bundled (`cargo xtask bundle ca72-plugin --profile bundle`) with
# clap-validator, pluginval at strictness 10 and Steinberg's VST3 validator; on macOS the Audio
# Unit as well (scripts/auv2.sh), with Apple's auval and pluginval. An Audio Unit is validated
# where hosts find it, so it is first copied into ~/Library/Audio/Plug-Ins/Components, over any
# CA-72.component there, and left there. Each is fetched
# from its GitHub release (checked against its SHA-256), or for Steinberg's built from the
# VST3 SDK, into $CA72_VALIDATORS (default target/validators). Needs curl, unzip (or 7z,
# Python or PowerShell), git, cmake and a C++ compiler (on Windows, Visual Studio's); on Linux
# without a display, xvfb-run for pluginval's editor tests, or CA72_SKIP_GUI_TESTS=1 to leave
# those out (as on any machine whose screen is in use).
set -euo pipefail

CLAP_VALIDATOR=0.4.1
CLAP_BUILD=0.4.1-127-g152b982
PLUGINVAL=v1.0.4
VST3_SDK=v3.8.1_build_84

root="$(cd "$(dirname "$0")/.." && pwd)"
bundles="$root/target/bundled"
dir="${CA72_VALIDATORS:-$root/target/validators}"
mkdir -p "$dir"

case "$(uname -s)" in
Darwin)
    os=macos
    clap_asset=clap-validator-$CLAP_BUILD-macos-universal.zip
    clap_sha=bbec8cd7d18274e549d5d8c12ece3cec54be966129388dd2e742b9957f2ba9f1
    pluginval_asset=pluginval_macOS.zip
    pluginval_sha=3c4c533bda0c5059eea3ddaea752d757ee2025041f0f47e6bcb0e87f6082b29f
    ;;
Linux)
    os=linux
    clap_asset=clap-validator-$CLAP_BUILD-ubuntu-22.04.zip
    clap_sha=49edadcfb407ea0dd946ce418300e853fbd2660fa4b0d00e4f19ff8eef24ad90
    pluginval_asset=pluginval_Linux.zip
    pluginval_sha=c01c49d8063965c4c2dea8324468336768f5c9139e0b1caebde14c2400b55352
    if [ "$(uname -m)" != x86_64 ]; then
        echo "validate.sh: the validators' Linux builds are for x86-64 only" >&2
        exit 1
    fi
    ;;
MINGW* | MSYS* | CYGWIN*)
    os=windows
    clap_asset=clap-validator-$CLAP_BUILD-windows.zip
    clap_sha=d935c3af0a45c3911ea2e900f4aa5d6709dac82bb485f0c4ce28648ab2cd0c10
    pluginval_asset=pluginval_Windows.zip
    pluginval_sha=c08e61ce3b96db41636f8ec7e76f4c7e2c13ebdac7fa1b5a1f52b4f32ec715ab
    ;;
*) echo "validate.sh: $(uname -s) is not a platform the plug-in is built for" >&2; exit 1 ;;
esac
exe=""
[ "$os" = windows ] && exe=.exe

sha() {
    if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

# A zip archive unpacked into a folder, with whichever tool the machine has: some CI images
# (Windows among them) ship without unzip. Native Windows tools get Windows paths.
extract_zip() {
    local archive="$1" dest="$2" win_archive="$1" win_dest="$2"
    if command -v cygpath > /dev/null 2>&1; then
        win_archive="$(cygpath -w "$archive")"
        win_dest="$(cygpath -w "$dest")"
    fi
    if command -v unzip > /dev/null 2>&1; then
        unzip -qo "$archive" -d "$dest"
    elif command -v 7z > /dev/null 2>&1; then
        7z x -y -o"$win_dest" "$win_archive" > /dev/null
    elif command -v python3 > /dev/null 2>&1; then
        python3 -m zipfile -e "$archive" "$dest"
    elif command -v python > /dev/null 2>&1; then
        python -m zipfile -e "$archive" "$dest"
    elif command -v powershell.exe > /dev/null 2>&1; then
        powershell.exe -NoProfile -Command \
            "Expand-Archive -LiteralPath '$win_archive' -DestinationPath '$win_dest' -Force"
    else
        echo "validate.sh: no unzip, 7z, python or PowerShell to unpack $archive" >&2
        exit 1
    fi
}

# A release asset into a folder, checked against its SHA-256 and unpacked.
fetch() {
    local repo="$1" tag="$2" asset="$3" sum="$4" into="$5"
    mkdir -p "$into"
    curl -fsSL -o "$into/$asset" "https://github.com/$repo/releases/download/$tag/$asset"
    local got
    got="$(sha "$into/$asset")"
    if [ "$got" != "$sum" ]; then
        echo "validate.sh: $asset has SHA-256 $got, not $sum" >&2
        rm -f "$into/$asset"
        exit 1
    fi
    extract_zip "$into/$asset" "$into"
}

# clap-validator's macOS and Linux archives hold a tarball, keeping the binary executable
# (on macOS, in a folder of its own).
work="$dir/clap-validator-$CLAP_VALIDATOR"
clap=""
[ -d "$work" ] && clap="$(find "$work" -type f -name "clap-validator$exe" | head -n 1)"
if [ -z "$clap" ]; then
    fetch free-audio/clap-validator "$CLAP_VALIDATOR" "$clap_asset" "$clap_sha" "$work"
    (cd "$work" && for t in ./*.tar.gz; do [ -e "$t" ] && tar xzf "$t"; done; true)
    clap="$(find "$work" -type f -name "clap-validator$exe" | head -n 1)"
fi

pluginval_dir="$dir/pluginval-$PLUGINVAL"
case "$os" in
macos) pluginval="$pluginval_dir/pluginval.app/Contents/MacOS/pluginval" ;;
*) pluginval="$pluginval_dir/pluginval$exe" ;;
esac
if [ ! -x "$pluginval" ]; then
    fetch Tracktion/pluginval "$PLUGINVAL" "$pluginval_asset" "$pluginval_sha" "$pluginval_dir"
    chmod +x "$pluginval"
fi

# Only the validator's own submodules, and none of the SDK's examples or VSTGUI.
sdk="$dir/vst3sdk-$VST3_SDK"
vst3=""
[ -d "$sdk/build/bin" ] && vst3="$(find "$sdk/build/bin" -type f -name "validator$exe" | head -n 1)"
if [ -z "$vst3" ]; then
    rm -rf "$sdk"
    git clone -q --depth 1 --branch "$VST3_SDK" https://github.com/steinbergmedia/vst3sdk "$sdk"
    git -C "$sdk" submodule update -q --init --depth 1 base cmake pluginterfaces public.sdk
    cmake -S "$sdk" -B "$sdk/build" -DCMAKE_BUILD_TYPE=Release \
        -DSMTG_ENABLE_VST3_PLUGIN_EXAMPLES=OFF -DSMTG_ENABLE_VST3_HOSTING_EXAMPLES=OFF \
        -DSMTG_ENABLE_VSTGUI_SUPPORT=OFF
    cmake --build "$sdk/build" --config Release --target validator --parallel
    vst3="$(find "$sdk/build/bin" -type f -name "validator$exe" | head -n 1)"
fi

gui=()
display=()
if [ "${CA72_SKIP_GUI_TESTS:-0}" = 1 ]; then
    gui=(--skip-gui-tests)
elif [ "$os" = linux ] && [ -z "${DISPLAY:-}" ]; then
    if ! command -v xvfb-run > /dev/null; then
        echo "validate.sh: no display and no xvfb-run: install xvfb, or set CA72_SKIP_GUI_TESTS=1" >&2
        exit 1
    fi
    display=(xvfb-run -a)
fi

# Exercise the Linux input/presentation boundary on a real native surface. Use the
# same disposable display as the editor validator when there is no desktop.
if [ "$os" = linux ] && [ "${CA72_SKIP_GUI_TESTS:-0}" != 1 ]; then
    echo "== Linux native panel resize"
    ${display[@]+"${display[@]}"} cargo test --manifest-path "$root/Cargo.toml" \
        -p ca72-plugin --lib --features standalone-production \
        editor::linux_resize_tests -- --ignored --nocapture --test-threads=1
    # A typed key held through the X server's own repeats (decisions.md R-X11-REPEAT).
    echo "== Linux typed keys held"
    ${display[@]+"${display[@]}"} cargo test --manifest-path "$root/Cargo.toml" \
        -p ca72-plugin --lib playing::x11_tests -- --ignored --nocapture --test-threads=1
fi

# A local Linux wrapper build provides the SDK and the native test host.
if [ "$os" = linux ] && [ -f "$root/target/vst3/CMakeCache.txt" ]; then
    echo "== VST3 arpeggiator parameters"
    cmake --build "$root/target/vst3" --config Release --target arp-roundtrip
    "$root/target/vst3/arp-roundtrip" "$bundles/CA-72.vst3"
fi

echo "== clap-validator $CLAP_VALIDATOR"
"$clap" validate "$bundles/CA-72.clap"
echo "== pluginval $PLUGINVAL, strictness 10${gui[*]:+, editor tests skipped}"
${display[@]+"${display[@]}"} "$pluginval" --strictness-level 10 --validate-in-process \
    ${gui[@]+"${gui[@]}"} --validate "$bundles/CA-72.vst3"
echo "== Steinberg's VST3 validator, SDK $VST3_SDK"
"$vst3" "$bundles/CA-72.vst3"

if [ "$os" = macos ]; then
    if [ ! -e "$bundles/CA-72.component" ]; then
        echo "validate.sh: $bundles/CA-72.component is missing: build it with scripts/auv2.sh" >&2
        exit 1
    fi
    components="$HOME/Library/Audio/Plug-Ins/Components"
    mkdir -p "$components"
    rm -rf "$components/CA-72.component"
    ditto "$bundles/CA-72.component" "$components/CA-72.component"
    # The system's registry of Audio Units, restarted so that it reads the new copy now.
    killall -9 AudioComponentRegistrar 2> /dev/null || true
    echo "== auval, strict"
    auval -strict -v aumu CA72 IdlF
    if [ "$(uname -m)" = arm64 ] && [[ "$(lipo -archs "$components/CA-72.component/Contents/MacOS/CA-72")" == *x86_64* ]] &&
        arch -x86_64 /usr/bin/true 2> /dev/null; then
        echo "== auval, strict, the Intel slice (Rosetta)"
        arch -x86_64 auval -strict -v aumu CA72 IdlF
    fi
    # AUval's nested -strict -stress 20 simulates 20 seconds of audio, not wall time.
    # ULTRA/unison and retained tails can take over 30 seconds without child output;
    # pluginval 1.0.4 reads that output in blocking 2048-byte chunks. Give this AU
    # invocation a finite three-minute inactivity budget. Keep every conformance,
    # stress and editor test; other formats retain pluginval's default timeout.
    # Evidence and the original failures: docs/au-validation.md.
    echo "== pluginval $PLUGINVAL, strictness 10, the Audio Unit, 180000 ms timeout${gui[*]:+ (editor tests skipped)}"
    "$pluginval" --strictness-level 10 --validate-in-process --timeout-ms 180000 ${gui[@]+"${gui[@]}"} \
        --validate "$components/CA-72.component"
fi
