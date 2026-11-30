# Evidence replay and critic handoff

The first commit is the brief on the pinned base. The source and drawing stage records the themed preview at the official stock geometry. The final audit attaches to the commit in the evidence directory's `concept-commit.txt`. Use that exact commit for review.

## Exact CPU-only replay

On Legion the inputs are in `~/plugin-ui-themes/inputs`; the coordinator supplied the independently replayed 453-entry stock inventory from `f331211c`. The replay verifies the separate checksums before reading it. Use source repositories with the specified GitHub objects. The test and drawing helpers reuse the CA-72 Pneumatic Works inventory and the Bathysphere vector/source adapters, then reconcile them with pinned main and the verified newer inventory. The theme's finish, apertures and routes are original.

```sh
export PYTHONDONTWRITEBYTECODE=1
evidence="$HOME/plugin-ui-renders/ca-72/pierced-brass-tray/replay-$(git rev-parse --short HEAD)"
bash design/concept/replay.sh "$evidence" \
  "$HOME/Projects/Code/plugin-kit-w-ca72-agent" \
  "$HOME/Projects/Code/ca-74" \
  "$HOME/plugin-ui-renders/ca-72/pierced-brass-tray/research/if20.git"
(cd "$evidence" && sha256sum --quiet -c SHA256SUMS)
```

The filled comparison checks 457 IDs, 155 parameter IDs across 139 placements, 318 parameter-free fixtures/actions and three excluded host IDs with reasons. The extra four rows beyond stock 453 are the two dim hex jacks, the real-time warning and the clock/adaptation note. A separate empty manifest checks that omission is detected. The replay logs every stock-to-source hit refinement, both rail variants, all 44 keyboard positions, four physical display regions, tail states and hit bounds. The cross-check includes CA-74's transformed Refresh pointer bounds and IF-20's dependency/tree scan.

The source replay parses the current checked-out declarations and tests their relevant patterns and placement rules against the stock planning inventory. The Rust test uses `Params::param_map()`, the panel's arrangement and hit logic, and the reusable editor inventory. It is committed for the next stage. Cargo was outside this assignment, so the live Rust check is still due. Its exact entry point is:

```sh
nice cargo test --locked -j2 -p ca72-plugin --test panel_3d_inventory -- --nocapture
```

The full replay hashes both independently rasterized sizes of each SVG, measured legend rows, geometry reports, overlay difference plates, unscaled part crops and all source replay evidence. Static and composed views share the same coordinate system. The standalone folder preserves source-only proofs, and the actual runtime's dirty rectangles, pointer capture, selectors, settings and modal activation still require a harness.

## Review inputs and limits

| Review area | Exact inputs |
| --- | --- |
| Theme brief and primary reference observations | `design/brief.md`, `design/references.md`, `design/materials.md` |
| Scope, current sources and input semantics | `design/surfaces.md`, `design/input-audit.md` |
| Manifest and replay | `design/controls.toml`, `design/concept/source.py`, `design/concept/verify.py`, `source-replay.log`, `source-completeness.log`, `geometry-replay.log`, `SHA256SUMS` |
| Layout verification | `01-face-plate`, `01-compact-face-plate`, `02-compact-*`, `03-*` and overlay deltas, `04-*` |
| Conditional overlays and material direction | `05-*` through `15-*`, plus `crop-*.png` |

The next assignment comes from the orchestrator. The source/vector draft is the frozen input to prepare the physical concept. Concept critic review still requires the shared-rig hero, fully realized same-scale part proofs and native source test replay. The full build remains gated on a separate concept PASS. The independent critic should receive this branch and exact commit, the listed evidence and both skills. Use the §12.6 template and have the critic re-run the check itself.
