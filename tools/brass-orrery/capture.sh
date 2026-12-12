#!/usr/bin/env bash
# Run at the checkout root with a private output directory on the lab share.
set -euo pipefail
out="${1:?usage: tools/brass-orrery/capture.sh output-directory}"
mkdir -p "$out"
keys="$(mktemp -d "$out/.keys-XXXXXX")"
trap 'rm -rf "$keys"' EXIT
bin="${ORRERY_BIN:-${CARGO_TARGET_DIR:-target}/release/examples/orrery}"
"$bin" video 3840 "$keys" | ffmpeg -hide_banner -loglevel warning -y \
    -f rawvideo -pixel_format rgba -video_size 3840x2400 -framerate 60 -i - \
    -filter_complex_threads 3 \
    -filter_complex '[0:v]scale=2304:1440:flags=lanczos:out_color_matrix=bt709,format=yuv420p,split=2[mp4][webm]' \
    -map '[mp4]' -an -c:v libx264 -preset fast -crf 15 -threads 4 -movflags +faststart \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 "$out/orrery.mp4" \
    -map '[webm]' -an -c:v libvpx-vp9 -row-mt 1 -tile-columns 2 -threads 5 \
    -deadline good -cpu-used 4 -crf 22 -b:v 0 -colorspace bt709 -color_primaries bt709 \
    -color_trc bt709 "$out/orrery.webm"
ffmpeg -hide_banner -loglevel error -y -i "$keys/key-0.png" -i "$keys/key-65.png" \
    -i "$keys/key-179.png" -i "$keys/key-324.png" -filter_complex_threads 4 \
    -filter_complex '[0:v][1:v]hstack[top];[2:v][3:v]hstack[bot];[top][bot]vstack,scale=5120:3200:flags=lanczos,format=rgb24' \
    -frames:v 1 -update 1 "$out/keyframes.png"
ffmpeg -hide_banner -loglevel error -y -i "$keys/key-0.png" -vf scale=1440:900:flags=lanczos \
    -frames:v 1 -q:v 2 -update 1 "$out/poster.jpg"
cp tools/brass-orrery/index.html "$out/"
for ext in mp4 webm; do
    ffprobe -v error -count_frames -select_streams v:0 \
        -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration \
        "$out/orrery.$ext"
done
