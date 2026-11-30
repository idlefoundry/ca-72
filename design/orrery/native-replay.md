# Brass Orrery concept replay

Start from the exact GitHub review commit in a clean worktree. The original brief at
`819a2f42` is the first Brass Orrery commit above the Pneumatic Works variation base
`f331211ce11287a8e90c4cb59b9ad7a7250ec340`. The [Legion drawing handoff](handoff.md)
records the earlier 453-placement stage. The native concept uses the verified
455-placement stock census, including the dim passive GLIDE and DECAY sockets.

On Omarchy, run with a fleet lease and the shared Cycles lock. The drawing Python
environment needs Pillow and fontTools. The Blender Python environment supplies bpy
5.0.1. ImageMagick and librsvg rasterize and compare the proof layers.

```sh
out="$HOME/plugin-ui-renders/ca-72/brass-orrery/review-$(git rev-parse --short HEAD)"
mkdir -p "$out/checks"
export PYTHONDONTWRITEBYTECODE=1
# Optionally set ORRERY_DRAWING_PYTHON to a Python with the drawing dependencies.
# Optionally set ORRERY_CARGO_TARGET to a private target outside the checkout.
bash design/orrery/source-audit.sh > "$out/checks/input-routes.log"
bash design/orrery/source-replay.sh "$out" > "$out/checks/source-replay.log" 2>&1
bash design/orrery/render-concept.sh "$out" > "$out/checks/drawing-replay.log" 2>&1
```

The live source checks compile in this checkout. They exercise the empty and filled
manifests, verify the full official and themed inventory dumps, and validate the
loadable arrangement. The exported glyphs, key outlines, device paging and ULTRA note
use the CA-72 panel and editor. The two device pages use synthetic device names with
normal dialog code and actual pointer and keyboard navigation. Tests run without
access to physical devices. Editor replay tests check that the three passive sockets
create no host calls, modulation cable or context menu.

The Cycles camera keeps one world-coordinate rig and a fixed orthographic
width through the native 3840 and 1380 px pairs. The native scene covers the upper
casting, hosted and standalone rails, wheels, keybed and compact fixtures. PNG
proofs composite the switch-dependent oscillator dial marks, source readouts and
dialogs over that assembly. Lower alternative controls and some transient menus
use drawn concept artwork. The `checks/surface-coverage.tsv` file indexes their
proofs. The bare casting omits dynamic ink and moving members. Six native-scale
crops and labelled hardware and travel sheets belong to `native-crops/`.

Production texture/atlas/state exports, render and interaction coverage for every
identity, and idle/drag timing belong to the full build after the concept verdict.
The target is a preview. No hosted CLAP/editor-mode acceptance is claimed.
