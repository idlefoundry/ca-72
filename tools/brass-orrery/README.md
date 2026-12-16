# Brass Orrery

Select **Settings → Look → Brass Orrery**. Turn FILTER CUTOFF to drive the train.
With power on, MOD, OSC 3 RANGE and FREQUENCY, and MOD MIX change the rate.
FILTER MOD and the filter contour add the newest sounding voice's motion. Power
off stops the clock. The knob still follows edits and automation.

The 3840 × 2400 cabinet has a recessed console for filter mode, poles, quality,
oscillator sync and modulation. The five rocker keys stay in their sockets.
A steel dash marks an unavailable key. Select LO range for sync or a continuous
waveform for modulation. The pitch and modulation wheels, glide switch and decay
switch stay on the performance plate. The remaining performance controls sit
beside the drawer. GLOBAL owns mode, voice count, entropy and width.

## Rebuild the art

The Wave 1 procedural scene is split into orthographic passes in `orrery.py`.
`spec.json` gives the design coordinates and the original study's provenance.
The scene is rebuilt from scratch. It uses Blender 5.1.2 with Metal or OptiX.
The offline tools use Python 3 with Pillow and NumPy, pngquant, the repo's
Jost SemiBold and, where installed, DIN Alternate, Georgia and Baskerville. The exporter
uses AgX Medium High Contrast and a fixed Cycles seed. Only the PNGs and
manifest under `crates/ca72-panel/assets/brass-orrery` ship with the renderer.

Run from the checkout root after verifying the lab share is mounted.

```sh
export ORRERY_WORK="$(mktemp -d "$HOME/lab/artifacts/ca-72/orrery-XXXXXX")"
python3 tools/brass-orrery/engrave.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
    --python-exit-code 1 -t 5 -P tools/brass-orrery/orrery.py
python3 tools/brass-orrery/pack.py
python3 tools/brass-orrery/check_mesh.py
```

For a console-only rebuild, start with a fresh working folder and regenerate
the engraving maps as above. These passes retain the existing movement and case.

```sh
export CYCLES_DEVICE=OPTIX
for part in console key; do
    ONLY="$part" blender -b --factory-startup --python-exit-code 1 \
        -P tools/brass-orrery/orrery.py
done
ONLY=console python3 tools/brass-orrery/pack.py
```

The packer consumes each numbered filmstrip sequence and checks the four
borders of every encoded cell, including the indexed 7 × 7 sheets. The shadow
catcher has its background veil removed, a smooth directional gain envelope,
and a zero-alpha perimeter. The knob renderer aligns both adjacent angles by
bicubic interpolation while the unrotated cast shadow stays on the plate.

## Kinematics and compositing

Coordinates start at the top left. Angles run clockwise from north. All
mechanical artwork is centred on its own half-pixel boundary. The zero frame
already includes each wheel's starting phase. The renderer uses absolute
displacements, so an accumulated rounding error cannot separate the teeth.

| Wheel | Teeth | Pitch radius in px | Displacement per sun turn |
| --- | ---: | ---: | ---: |
| Sun | 60 | 315 | +1 |
| Each fixed-axis pinion | 22 | 115.5 | −60/22 |
| Internal ring | 104 | 546 | −60/104 |
| Left and right dial indexes | 16 | 84 | −60/16 and +60/16 |

The sun and ring share (1920, 1155). The six pinions are 430.5 pixels from
that shaft. A station at angle a must land on a whole multiple of 360/164°.
Its starting tooth centre is a + 180° + 180°/22 + a × 60/22. This puts a tooth
opposite a space at both contacts. The indexes have independent shafts outside
the ring. Their speeds are coupled visually, with no direct mesh implied.

The sun follows 272° of cutoff. Filter modulation turns it on the same scale,
up to one full 272° sweep either way, with a 55 ms response, and shared
free-running phase. The phase rate in degrees per second is
2 + 12 × frequency × (0.5 + range) + 24 × wheel × (1 − mix/2),
with normalized controls. The three planet bridges follow the common phase
plus 18% of the cutoff and modulation turn. They start at −32°, 88° and 211°,
on radii of 441, 436 and 422 px. Each bridge rotates around the main shaft
while its cropped sprite turns about its own centre.

The stationary face and diffuse shadow bed are cached. Each turn restores
the 1200 × 1200 well at (1320, 555) and the two small index areas. The scan
lines receive the gears, forks, stops, bezel and orbiting arms in order.
Changed controls invalidate their old and new bounds. The crown and the
fixed crystal reflection are composited above the movement. At widths of
2000 px and up, up to eight scoped CPU lanes share disjoint rows. All work
finishes before returning to the editor. There is no renderer on the audio
thread. The existing nonblocking voice snapshot supplies the meter and
relaxed atomics carry it to the editor.

## Verify and capture

```sh
cargo test --release -p ca72-panel --lib orrery
cargo test --release -p ca72-plugin --lib brass_orrery
cargo build --release -p ca72-panel --example orrery
bin="${CARGO_TARGET_DIR:-target}/release/examples/orrery"
for width in 1380 2760 3840; do "$bin" bench "$width"; done
mkdir -p "$ORRERY_WORK/checks"
"$bin" angles 3840 "$ORRERY_WORK/checks"
tools/brass-orrery/capture.sh "$ORRERY_WORK/showcase"
```

The benchmark times 120 calls to `Renderer::render_at` after an initial draw.
It sweeps both cutoff and MOD from zero to one at a simulated 60 Hz and feeds
a sinusoidal filter displacement. It reports nearest-rank elapsed frame
times, including worker joins, with no window, host presentation, audio
processing, or encoding. `check_mesh.py` independently samples both PNG
silhouettes at 12 contacts over one full tooth pitch in ⅛° increments and
at the six requested review angles. It checks for overlapping solid teeth
and allows fractional antialiasing coverage.

The silent showcase uses the same panel renderer and a scripted eight-second
performance with simulated meter input. The capture crops to the wooden
cabinet. FFmpeg reads all 480 RGBA frames through a pipe and encodes H.264
and VP9 at 2304 × 1440 and 60 fps. The contact sheet uses frames 0, 65, 179
and 324 from the 4K source before video compression. The full lower strip
and performance section are visible in the separate `panel.png` proof.
