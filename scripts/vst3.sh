#!/usr/bin/env bash
# Builds the self-contained VST3 bundle, target/bundled/CA-72.vst3, from the CLAP bundle in
# target/bundled using clap-wrapper (MIT) and Steinberg's MIT-licensed VST3 SDK v3.8.1_build_84
# (zero GPLv3 vst3-sys).
#
#   macOS:    embeds CA-72.clap in Contents/PlugIns/CA-72.clap (matching the CLAP's architectures,
#             universal when built with `cargo xtask bundle-universal`).
#   Linux:    embeds CA-72.clap in Contents/Resources/CA-72.clap.
#   Windows:  embeds CA-72.clap in Contents/Resources/CA-72.clap.
#
# Honours VST3_SDK_DIR (or VST3_SDK_ROOT), CLAP_WRAPPER_DIR (or CLAP_WRAPPER_ROOT), and
# CLAP_SDK_DIR (or CLAP_SDK_ROOT).
set -euo pipefail

VST3_SDK_TAG="v3.8.1_build_84"

root="$(cd "$(dirname "$0")/.." && pwd)"
version="$(sed -n 's/^version = "\(.*\)"/\1/p' "$root/Cargo.toml" | head -n 1)"
target_dir="${CARGO_TARGET_DIR:-$root/target}"
mkdir -p "$target_dir"
target_dir="$(cd "$target_dir" && pwd)"
bundles="$target_dir/bundled"
clap="$bundles/CA-72.clap"
build="$target_dir/vst3"
third="$root/third_party/kit"

case "$(uname -s)" in
Darwin) os=macos ;;
Linux) os=linux ;;
MINGW* | MSYS* | CYGWIN*) os=windows ;;
*) echo "vst3.sh: $(uname -s) is not a platform the plug-in is built for" >&2; exit 1 ;;
esac

[ -n "$version" ] || { echo "vst3.sh: no version in $root/Cargo.toml" >&2; exit 1; }
if [ "$os" = macos ]; then
    [ -e "$clap/Contents/MacOS/CA-72" ] || { echo "vst3.sh: $clap is missing: build the CLAP bundle first" >&2; exit 1; }
else
    [ -f "$clap" ] || { echo "vst3.sh: $clap is missing: build the CLAP bundle first" >&2; exit 1; }
fi
command -v cmake > /dev/null || { echo "vst3.sh: CMake 3.27 or later is not installed" >&2; exit 1; }

cmake_path() {
    if [ "$os" = windows ] && command -v cygpath > /dev/null 2>&1; then
        cygpath -m "$1"
    else
        printf '%s' "$1"
    fi
}

clap_wrapper="${CLAP_WRAPPER_DIR:-${CLAP_WRAPPER_ROOT:-$third/clap-wrapper}}"
clap_sdk="${CLAP_SDK_DIR:-${CLAP_SDK_ROOT:-$third/clap}}"
[ -f "$clap_wrapper/CMakeLists.txt" ] || { echo "vst3.sh: clap-wrapper missing at $clap_wrapper" >&2; exit 1; }
[ -f "$clap_sdk/include/clap/clap.h" ] || { echo "vst3.sh: CLAP headers missing at $clap_sdk" >&2; exit 1; }

vst3_sdk="${VST3_SDK_DIR:-${VST3_SDK_ROOT:-}}"
if [ -z "$vst3_sdk" ]; then
    vst3_sdk="$target_dir/vst3sdk-$VST3_SDK_TAG"
    if [ ! -f "$vst3_sdk/public.sdk/source/main/pluginfactory.cpp" ]; then
        rm -rf "$vst3_sdk"
        echo "Cloning Steinberg VST3 SDK $VST3_SDK_TAG (MIT) into $vst3_sdk ..."
        git clone -q --depth 1 --branch "$VST3_SDK_TAG" https://github.com/steinbergmedia/vst3sdk.git "$vst3_sdk"
        git -C "$vst3_sdk" submodule update -q --init --depth 1 base cmake pluginterfaces public.sdk
    fi
fi
[ -f "$vst3_sdk/public.sdk/source/main/pluginfactory.cpp" ] || { echo "vst3.sh: VST3 SDK missing at $vst3_sdk" >&2; exit 1; }

rm -rf "$build"
mkdir -p "$build"

cmake_args=(
    -S "$(cmake_path "$root/scripts/vst3")"
    -B "$(cmake_path "$build")"
    -DCMAKE_BUILD_TYPE=Release
    -DCA72_CLAP="$(cmake_path "$clap")"
    -DCA72_VERSION="$version"
    -DCLAP_WRAPPER_ROOT="$(cmake_path "$clap_wrapper")"
    -DCLAP_SDK_ROOT="$(cmake_path "$clap_sdk")"
    -DVST3_SDK_ROOT="$(cmake_path "$vst3_sdk")"
)
if [ "$os" = macos ]; then
    archs="$(lipo -archs "$clap/Contents/MacOS/CA-72" | tr ' ' ';')"
    cmake_args+=(-DCMAKE_OSX_ARCHITECTURES="$archs" -DCMAKE_OSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-11.0}")
fi

cmake "${cmake_args[@]}" > "$build.log"
cmake --build "$(cmake_path "$build")" --config Release --parallel >> "$build.log"

rm -rf "$bundles/CA-72.vst3"
if [ "$os" = macos ]; then
    if [ -d "$build/CA-72.vst3" ]; then
        ditto "$build/CA-72.vst3" "$bundles/CA-72.vst3"
    elif [ -d "$build/Release/CA-72.vst3" ]; then
        ditto "$build/Release/CA-72.vst3" "$bundles/CA-72.vst3"
    else
        echo "vst3.sh: CMake did not emit CA-72.vst3 under $build" >&2
        exit 1
    fi
    [ -d "$bundles/CA-72.vst3/Contents/PlugIns/CA-72.clap" ] || { echo "vst3.sh: embedded CLAP missing in CA-72.vst3" >&2; exit 1; }
    plutil -replace CFBundleDisplayName -string "CA-72" "$bundles/CA-72.vst3/Contents/Info.plist"
    plutil -replace NSHighResolutionCapable -bool YES "$bundles/CA-72.vst3/Contents/Info.plist"
    plutil -replace LSMinimumSystemVersion -string "${MACOSX_DEPLOYMENT_TARGET:-11.0}" "$bundles/CA-72.vst3/Contents/Info.plist"
    codesign --force --sign - "$bundles/CA-72.vst3"
    codesign --verify --strict "$bundles/CA-72.vst3"
    echo "Created a VST3 bundle at '$bundles/CA-72.vst3' ($(lipo -archs "$bundles/CA-72.vst3/Contents/MacOS/CA-72"))"
else
    if [ -d "$build/Release/CA-72.vst3" ]; then
        cp -R "$build/Release/CA-72.vst3" "$bundles/CA-72.vst3"
    elif [ -d "$build/CA-72.vst3" ]; then
        cp -R "$build/CA-72.vst3" "$bundles/CA-72.vst3"
    else
        echo "vst3.sh: CMake did not emit CA-72.vst3 under $build" >&2
        exit 1
    fi
    if [ "$os" = linux ]; then
        [ -f "$bundles/CA-72.vst3/Contents/$(uname -m)-linux/CA-72.so" ] || { echo "vst3.sh: missing Linux VST3 binary" >&2; exit 1; }
    else
        [ -f "$bundles/CA-72.vst3/Contents/x86_64-win/CA-72.vst3" ] || { echo "vst3.sh: missing Windows VST3 binary" >&2; exit 1; }
    fi
    [ -f "$bundles/CA-72.vst3/Contents/Resources/CA-72.clap" ] || { echo "vst3.sh: embedded CLAP missing in CA-72.vst3" >&2; exit 1; }
    echo "Created a VST3 bundle at '$bundles/CA-72.vst3'"
fi
