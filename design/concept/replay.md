# Streamline Broadcast · native concept round two

Mode B, CA-72 preview, all source surfaces. The original [brief](../brief.md),
[material recipes](../materials.toml), and [draft evidence](../verification.md) record
the design inputs. The [round-two changes](changes-round-2.md), [native layout](../pack/layout.toml) and
[live manifest](../controls.toml) supersede the draft coordinates for this review.
This stage is ready for an independent concept verdict once the committed evidence
is frozen. The instrument's full runtime preview is the following stage.

The concept keeps the stock 3108 × 1775 drawing envelope. The 4K full panel is
3840 × 2193, with a 3840 × 1286 compact plate. The default is 1380 pixels wide.
The directly rendered default hero is 1380 × 788. The native proofs use the same
vertical camera, spatial scale and AgX grade, including the hosted and standalone
rail variants. Default page proofs are the native frame resampled to the editor's
actual width. The 2D pack checker writes a 789-pixel high preview at that width
because its backing pixmap rounds up.

## Source parity and the standalone dialog fix

The starting Flight Director and Pneumatic round-one inventories had 15 Audio & MIDI
templates, including a synthetic `standalone_settings.tempo_source` row. The shipped
dialog has one **TEMPO** field. The old list omitted four source regions: **REFRESH**,
**PREVIOUS PAGE**, **NEXT PAGE**, and the read-only **STATUS** line. The existing **ISSUE**
row remains separate. The two page targets can move in opposite directions under the same
open chooser and therefore have distinct IDs. APPLY and DONE share a target and one ID.

The source definitions from Pneumatic round two at
`73acb52f550b6c615e6141042eee3d49557b271f` are shared by the production dialog and
[the compiled inventory](../../crates/ca72-plugin/tests/panel_3d/inventory.rs).
[The standalone layout code](../../crates/ca72-plugin/src/standalone_dialog.rs) supplies the
rows, the action dispatch, the choice template and the separate page hit regions. The
live backend and status/issue geometry comes from the dialog's source baselines. REFRESH
occupies `[405, 1510, 690, 1585]` and responds to Enter on its keyboard focus. The
standalone test checks the pointer and keyboard paths, excludes the area below REFRESH,
and activates both paging regions inside the actual Tempo menu.

Audio & MIDI has **18** entries: nine settings, three footer actions, three chooser
targets (a repeatable choice row and two page actions), and three read-only displays
(backend, status, issue). By ID and geometry, Streamline's full 18-entry section matches
the Pneumatic round-two source audit. Streamline's native proofs use its own burgundy
panel dressing, cream captions and nickel trim. The stock dialog's test-generated
reference captures are under `source-layout/dialog/`.

Other CA-72 theme branches should take the generic dialog definitions and dispatch,
the `standalone_settings` inventory function, and the geometry/keyboard tests from the
round-two source change. Regenerate each manifest against its own theme pack. The
REFRESH-only negative check should report one missing ID. Preserve one logical ID for
APPLY/DONE and draw the fresh focus and paging states at the actual source bounds.

First-use ULTRA owns one click-anywhere dismissal across the active window. The source test and native notice proof reuse the editor’s note builder. The complete proof reports **453 placements**, including 155 hosted IDs across 139
parameter-bound placements and 314 non-parameter placements on 25 surfaces. Missing,
duplicate, extra and unmapped are zero. `bypass`, legacy `filter_mode` and `lock` are the
documented exceptions. Other typed overlay inventories describe repeated runtime
templates. Their concept state tables supplement attached popup examples and remain
inputs to the full interaction and hit proof.

## Replay

Run from the exact commit in a separate checkout with a private target and output
directory. Keep the shared rig and OptiX lock. The source replay checks stock hit sizes,
every upper control and selector legend centre, the standalone corner, and three
negative mutations. Render only under an Omarchy lease.

```bash
set -euo pipefail
out="$HOME/plugin-ui-renders/ca-72/streamline-broadcast/replay"
mkdir -p "$out/checks" "$out/tmp"
export CARGO_TARGET_DIR="$out/cargo-target" TMPDIR="$out/tmp"
bash design/concept/replay-source.sh "$out"
nice cargo test --locked -j2 -p ca72-plugin --lib \
  ultra_first_use_dismiss_consumes_press_on_both_window_sizes
CA72_DIALOG_EVIDENCE="$out/source-layout/dialog" nice cargo test --locked -j2 \
  -p ca72-plugin --features standalone-production --lib standalone_settings::tests \
  -- --test-threads=1
nice cargo test --locked -j2 -p ca72-panel --lib
nice cargo clippy --locked -j2 -p ca72-plugin --features standalone-production \
  --test panel_3d_inventory -- -D warnings
nice cargo clippy --locked -j2 -p ca72-panel --example export_concept_art -- -D warnings

flock --verbose "$HOME/plugin-ui-themes/shared/omarchy-cycles.lock" bash -c '
  set -e
  uptime
  free -h
  df -h "$1"
  nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv
  export XDG_CACHE_HOME="$1/cache"
  exec nice "$HOME/tmp-ms20-blender/.venv/bin/python" -B design/concept/hero.py "$1"
' streamline-broadcast "$out" > "$out/checks/cycles.log" 2>&1

nice python -B design/concept/plates.py "$out"
nice python -B design/concept/audit.py "$out"
```

The folder `~/plugin-ui-renders/ca-72/streamline-broadcast/concept-2` contains the
builder's files, including `concept-commit.txt`, `concept.sha256` and the file index.
Run `sha256sum -c concept.sha256` from that folder to check the exact set.

## Review files

| Item | Files under the evidence directory |
|---|---|
| Scene and full views | `streamline-broadcast.blend`, `hero.png`, `hero-default.png`, `cycles-plugin.png` |
| Blank plate, print and live state | `static-face.png`, `static-print.png`, `dynamic-ink.png` |
| Pages, drawers and overlays | `plates/`, corresponding `default/`, and `checks/plate-coverage.tsv` |
| Six 1:1 crops | `crops/` |
| Travel and fixture state exemplars | `travel-switch.png`, `travel-button.png`, `travel-keys.png`, `travel-panic.png`, `travel-navigation.png`, `rotary-states.png`, `selector-states.png`, `toggle-states.png`, `lamp-states.png`, `quality-states.png`, `conditional-controls.png`, `conditional-bank-labelled.png`, `conditional-bank-default.png`, `dormant-phones.png` |
| Source glyphs and runtime layout | `native-art/`, `source-layout/`, `default-pack.png` |
| Source and geometry checks | `checks/source-replay.log`, `checks/completeness-*.log`, `checks/live-inventory.log`, `checks/upper-pixels.tsv`, `checks/scene-elements.tsv`, `checks/lighting.tsv` |
| Glyph and travel checks | `checks/caption-clearance.tsv`, `checks/dot-centering.tsv`, `checks/travel.tsv` |

## Concept checklist

| §6 | Evidence and next stage |
|---|---|
| 1 Materials | Burgundy filled phenolic and nickel are separate textured PBR materials. The shared-rig render uses subdued dielectric specular, zero coat, and anisotropy on nickel. Review the shoulder, mixer junction and knobs at 1:1. |
| 2 References | The four original sources in the brief inform the wrap, case, dial and plating. The shape and routing are original. |
| 3 Atlas borders | Runtime atlases and shadow calibration follow concept approval. |
| 4 Shadow and print | Geometry and caption crops checked against the compiled pack. Final atlas shadows will need the same check. |
| 5 One rig | Both native rail variants and all physical pages share one scene, camera and light rig. The lighting log samples across stage boundaries. |
| 6 Dynamic layers | Blank face has blank glass and unlit lenses. Caption ink and live amber states are separate. PHONES is fitted but dormant in the full and static scenes, with a separate part crop. |
| 7 Rotary and select | Continuous rotary and four filter detents are physical studies. Runtime drag and interpolation follow concept approval. |
| 8 Lamps | Four brightness exemplars use the compact linear-light overlay. LO/HI/ULTRA reuse the source QUALITY art. |
| 9 States | Physical switch, button, two key types, Panic and navigation show travel. Active page caps, conditional keys, settings and chooser examples have separate plates. Full atlas state matrix follows approval. |
| 10 Captions | Glyph bounds centre the cream ink on each marked cap. Native art supplies dot-matrix, seven-segment, wave shapes and timed scales. Check the actual 1380 px frame alongside the 4K image. |
| 11 Proportions | Stock control hit dimensions; matching rounded left and right shell margins and trim. |
| 12 Geometry | The converging ribs and shallow locating surfaces are part of the shell design. Inspection shares the orthographic rig. |
| 13 Resolution | Native 3840-wide Cycles views and a direct 1380-wide hero. Default companion plates use the stock width. |
| 14 Lower bay | Cycles hardware for KEYS, GLOBAL, LFO, MACRO, EXP, ARP and FX/pins. Overlay state illustrations preserve the source hierarchy. |
| 15 Hosted app | Preview concept. Live host integration belongs to an editor target. |
| 16 Performance | Interactive 4K behaviour follows approval. |
| 17 DSP flow | Three oscillator ribs converge at the mixer, including its auxiliary noise and external inputs. The common rib crosses FILTER, AMPLIFIER and MAIN OUTPUT. A-440 enters at the amplifier. Feedback returns via the preamp control. Standalone FX follow the synth output. Modulation is visible only in its live routing proof. |
| 18 Completeness | Compiled manifest replay plus all three negative checks. The render audit validates physical scene names, bounds and native registration. Full compositor hit and interaction replay follows approval. |

The independent concept pass, exported production atlases, live interaction, performance,
host builds and final release review are outside this frozen concept. Use the replay
and check logs to distinguish this stage's verified items from the remaining full build.

## §4 verification

| Check | Round-two result |
|---|---|
| §4.1 Source inventory | The source replay walks `Params::param_map()`, loads the panel arrangement, and reads the editor inventories. The Audio & MIDI rows and paging hit regions follow the production dialog. The ULTRA notice follows the editor's click-consuming branch. |
| §4.2 Manifest | The live dump matches `design/controls.toml` byte for byte. There are 453 distinct placement IDs across 25 surfaces. |
| §4.3 Source check | The filled manifest passes with zero missing, duplicate, extra or unmapped IDs. The empty, REFRESH-only omission and ULTRA-only omission cases each fail with their expected IDs or count. |
| §4.3 Scene check | The concept audit finds 313 named Blender elements and accounts for 140 compositor placements. Exported per-state atlases and their manifest are full-build checks. |
| §4.3 Render check | Stock upper sizes and hit centres pass source replay. The audit checks 44 moving centres, the five conditional centres, PHONES, the shared output rib and stock-width registration. Per-control overlap and compositor hit testing are full-build checks. |
| §4.3 Interaction check | Source tests exercise REFRESH by mouse and keyboard, both paging directions, and ULTRA dismissal over POWER in both window sizes. The live all-control interaction replay follows concept approval. |

## Builder verification

- The half-cap-height check passed for the measured caption groups. The source title geometry, stage captions and visible controls were also checked where the standalone transport meets the mixer and filter.
  The measured live-ink samples centre within 0.5 native pixel.
- The 36 paired proofs cover all 25 manifest surfaces. The scene audit resolves 313 physical
  names in Blender and identifies 140 compositor entries. The upper pixel check observes
  all 44 normal moving controls where drawn. The bank study shows both TIMED dials
  and all three MOD selectors. The conditional centre check compares each location
  with the hidden base state. The direct 1380 px render registers within one
  pixel of the scaled 4K frame at every tested centre.
- Panel library tests passed 129 with nine ignored. The feature-enabled standalone dialog
  suite passed seven in a serial replay. Earlier runs recorded intermittent fake-host
  shutdown timeouts and remain under `tmp/diagnostics`. The isolated MIDI test and the final full
  dialog suite passed. Clippy passed for the inventory with the production standalone
  feature and for the source-art exporter, with warnings treated as errors.
