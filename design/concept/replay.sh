#!/usr/bin/env bash
# CPU-light, source and vector evidence. Worktree and inputs are read-only during replay.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
output=$(realpath -m "${1:?new evidence directory outside this worktree}")
kit=$(realpath "${2:?GitHub plugin-kit repository containing the locked revision}")
ca74=$(realpath "${3:?GitHub ca-74 repository containing the audited main revision}")
if20=$(realpath "${4:?GitHub if-20 repository containing the audited main revision}")
case "$output/" in "$PWD/"*) echo "Use an output directory outside the worktree" >&2; exit 2;; esac
mkdir "$output"
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=1

inputs="$HOME/plugin-ui-themes/inputs"
stock="$inputs/inventories/ca-72-stock-453.toml"
kit_ref=91faf69ae98045b9c1d3b4846c7831262353be98
ca74_ref=34f039007e069b685db2d9465f1503468d4defdc
if20_ref=035709653590ccabeccd6e5945c1c8dcb94a507e
(cd "$HOME" && sha256sum -c "$inputs/inventories/ca-72-stock-453.sha256") > "$output/input-checksums.log"
cp "$inputs/inventories/ca-72-stock-453.sha256" "$output/stock-input.sha256"
cp "$inputs/inventories/ca-72-stock-453-source-commit.txt" "$output/stock-source-commit.txt"
git -C "$kit" show "$kit_ref:crates/plugin-kit-materials/src/lib.rs" > "$output/plugin-kit-materials.rs"
git -C "$kit" show "$kit_ref:crates/plugin-kit-standalone/src/lib.rs" > "$output/kit-standalone.rs"
git -C "$kit" show "$kit_ref:crates/plugin-kit-standalone/src/runtime.rs" > "$output/kit-runtime.rs"
git -C "$ca74" show "$ca74_ref:crates/ca74-plugin/src/standalone_settings.rs" > "$output/ca74-standalone-settings.rs"
git -C "$ca74" show "$ca74_ref:crates/ca74-panel/src/art.rs" > "$output/ca74-art.rs"
git -C "$ca74" show "$ca74_ref:crates/ca74-plugin/src/editor.rs" > "$output/ca74-editor.rs"
(
    printf 'IF-20 main %s\n' "$if20_ref"
    git -C "$if20" show "$if20_ref:crates/if20-plugin/Cargo.toml"
    git -C "$if20" ls-tree -r --name-only "$if20_ref" -- crates/if20-plugin
    if git -C "$if20" grep -inE 'Audio & MIDI|plugin-kit-standalone|refresh\(\)\.err\(' "$if20_ref" -- crates/if20-plugin; then
        exit 1
    else
        test "$?" -eq 1
    fi
    printf 'No production Audio & MIDI or standalone Refresh entry in the IF-20 plugin at this revision.\n'
) > "$output/if20-cross-check.log"
(cd "$output" && echo '4c8ec8ecba63156d5a5f38ad41aacf518aa28690b3444228a5367884207a4cb2  plugin-kit-materials.rs' | sha256sum -c) > "$output/glyph-source.log"
cat > "$output/fonts.conf" <<FONTS
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
  <dir>$PWD/third_party/gnu-freefont</dir>
  <dir>$PWD/third_party/urw-gothic</dir>
</fontconfig>
FONTS
export FONTCONFIG_FILE="$output/fonts.conf"
{
    printf 'Theme commit %s\n' "$(git rev-parse HEAD)"
    printf 'Branch %s\n' "$(git branch --show-current)"
    printf 'First brief %s\n' "$(git log --format=%H -1 -- design/brief.md)"
    printf 'Pinned base %s\n' "$(git rev-parse aa167296^)"
    printf 'CA-74 %s\nIF-20 %s\nplugin-kit %s\n' "$ca74_ref" "$if20_ref" "$kit_ref"
    # Verify evidence inputs against HEAD while leaving any untracked scratch alone.
    git diff --exit-code HEAD -- design crates/ca72-panel crates/ca72-plugin crates/ca72 third_party Cargo.lock
    git ls-tree -r HEAD -- design crates/ca72-panel crates/ca72-plugin crates/ca72 third_party Cargo.lock
    font=$(fc-match -f '%{file}' 'URW Gothic:style=Demi')
    note=$(fc-match -f '%{file}' FreeSerif)
    cmp "$font" third_party/urw-gothic/URWGothic-Demi.otf
    cmp "$note" third_party/gnu-freefont/FreeSerif-notes.otf
    sha256sum "$font" "$note"
    rsvg-convert --version
} > "$output/source-commit.log"
git rev-parse HEAD > "$output/concept-commit.txt"
nice -n 15 python3 -B design/concept/draw.py "$stock" "$output/plugin-kit-materials.rs" "$output" > "$output/source-replay.log"
cmp design/controls.toml "$output/controls.toml"
nice -n 15 python3 -B design/concept/verify.py "$output" design/controls.toml --source-only > "$output/source-completeness.log"
for svg in "$output"/*-default.svg "$output"/*-4k-placement.svg; do
    nice -n 15 rsvg-convert "$svg" -o "${svg%.svg}.png"
done
nice -n 15 python3 -B design/concept/verify.py "$output" design/controls.toml > "$output/geometry-replay.log"
nice -n 15 magick "$output/03-global-4k-placement.png" -filter Lanczos -resize 1380x "$output/03-global-4k-at-default.png"
nice -n 15 magick "$output/02-compact-host-4k-placement.png" -filter Lanczos -resize 1380x "$output/02-compact-host-4k-at-default.png"
(
    cd "$output"
    find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
    sha256sum --quiet -c SHA256SUMS
    printf 'Verified %s exact-commit evidence files\n' "$(wc -l < SHA256SUMS)"
)
