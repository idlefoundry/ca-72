# Capturing the mechanical looks

Choose a cabinet in **Settings → Look**. The look is local to this computer.
Changing it keeps the patch and MIDI assignments. The lower strip and drawers
work as before. If the taller cabinet would run off the screen, the editor asks
the host for a width that fits.

## Artwork

Each folder under `crates/ca72-panel/assets` contains a fixed Cycles plate, an
RGBA sheet and a JSON manifest. The dimensions below are for the upper face.
The editor adds the normal strip underneath.

| Folder | Plate in pixels | Moving and foreground cells |
| --- | ---: | ---: |
| `marble-run` | 3840 × 2400 | 425 |
| `pneumatic-works` | 3840 × 2400 | 84 |
| `ligne-claire` | 3840 × 1958 | 177 |

The fixed art comes from the original orthographic gallery renders. Separate
Blender 5.1.2 Cycles passes provide the exposed seats, mechanisms and foreground
pieces. Each cell has a transparent perimeter. Resampling cells individually
keeps a neighbour's shadow out of the filter. The manifest uses native pixels
from the top left. Control positions are centres. Sheet positions are the top
left of the first cell, with frames numbered across each row.

Marble Run uses 49 lit poses for each knob finish. Only the angle between the
reading and the nearest pose is applied at paint time. Marbles travel by arc
length on six cubic paths. The turntable, gates and retaining wires have
separate pivots and drawing order. Piano hits give accidentals priority and
map depth to the same velocity curve as the lower keyboard.

The pressure and VCA needles turn behind fixed bearings. The pneumatic tempo
display uses separate digit cells. In Ligne Claire the 13 bars slide behind a
common sill. Level, cutoff, modulation and resonance shape their heights.
The bars illustrate the filter response without measuring the audio spectrum.

## Replay a sweep

From the checkout root, build the example once. The same renderer and
monotonic clock entry point drive the editor, the measurements and the captures.

```sh
cargo build --release -p ca72-panel --example studio
studio="${CARGO_TARGET_DIR:-target}/release/examples/studio"
for look in marble-run pneumatic-works ligne-claire; do
    for width in 1380 2760 3840; do
        "$studio" bench "$look" "$width"
    done
    "$studio" proof "$look" 3840 "./out/$look"
done
```

The benchmark warms the renderer once and times 120 changing frames with a
60 Hz simulation clock. It reports nearest-rank p50, p95, p99 and maximum
wall times in milliseconds for CPU painting, including the worker join, wheel
and meter changes and restoration of damaged regions. It excludes loading,
scaling, host presentation and file encoding. The calling thread paints rows
alongside persistent workers. Editors share the decoded originals through a
weak cache. Closing the last editor releases the pixels.

The proof writes six face images and a panel frame that also includes the
strip controls. The video command writes 480 tightly packed RGBA frames of the
face to standard output, using the same sweep with scripted notes and meter
inputs. For example, to capture Marble Run with FFmpeg, run the following
after the build above. Use `3840x1958` for Ligne Claire.

```sh
mkdir -p ./out
"$studio" video marble-run 3840 ./out/marble-run |
    ffmpeg -f rawvideo -pixel_format rgba -video_size 3840x2400 -framerate 60 \
        -i pipe:0 -an -pix_fmt yuv420p -movflags +faststart ./out/marble-run.mp4
```
