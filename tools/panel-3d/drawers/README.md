# Cabinet drawers and active controls

The mechanical looks share the 3,108-unit strip. The upper faces use their
own 3,840-pixel manifests. Keep all dial centres in the arrangement so the
engraving, witness and pointer target share the same origin. The studio
selectors span the whole continuous range. Brass has a seventh atlas cell
for the travel beyond the six detents.

## Rebuild

Use Blender 5.1 with Cycles and OptiX, then Python 3 with Pillow built with
libimagequant. Choose an
empty output directory outside the checkout for the raw renders. From the
repository root run

```sh
export DRAWER_WORK="$(mktemp -d)"
blender -b --factory-startup -t 5 --python-exit-code 1 -P tools/panel-3d/drawers/render.py
python3 tools/panel-3d/drawers/pack.py
```

For a selective rerender in the same directory, set `ONLY` to a comma-separated
list of `bed,bed-c,fittings,plates,jack,wheel`. Repack afterwards.

The 44 keys have two spacings. The usual range starts on F. The lowest and
highest MIDI ranges start on C. For each spacing, render the complete bed at
rest, the naturals hinged down, and the sharps hinged down. The two down
passes share a texture because the key outlines are disjoint. The editor
uses the same natural key notches as hit testing to copy the changed spans.
Marble Run keeps its keys in the cabinet and a note monitor in the drawer.
Both Pneumatic Works wheels sample one 33-frame atlas. The metalwork stays
fixed as the cylinder and index turn.

## Checks and captures

Run the following after preparing the pinned dependencies. Set
`CA72_WINDOWS` to an output directory outside the repository.

```sh
cargo test --release -p ca72-panel --test mechanical
cargo test --release -p ca72-panel --lib continuous_witness
cargo test --release -p ca72-panel --lib cycles_chords
cargo test --release -p ca72-plugin --features standalone-production --lib full_window_active -- --ignored
cargo test --release -p ca72-plugin --features standalone-production --lib full_window_timings -- --ignored --nocapture
```

The active fixture uses the standalone editor with synthetic meter input.
The timing check enforces a 60 Hz budget at p99 for CPU composition at 1,920 pixels with a moving filter,
output, wheels, overload and three modulation orbs. They exclude display
presentation, audio processing and PNG encoding.
