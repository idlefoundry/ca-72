# Kingston Dub Desk source-draft handoff

CA-72 themed preview, branch `ui3d/ca-72/themed-kingston-dub-desk` from `a561a27e135c699823a4360534b3fca5af26348a`. The §9 brief and verbatim theme entry were committed first in `dfce85e`. The drawing revision and all evidence are identified by the full SHA in `source-commit.log`.

The original drawing uses dark laminate, flush faded-aluminium headers, warm transfer lettering, moss channel caps and ochre gain caps. The same upper geometry serves the default and collapsed views. The full bay is 771 drawing units deep. The default fallback width is 1380 px, with an 860 px minimum-width proof and a 3840 px placement comparison. The main and compact drawings, Audio & MIDI and the parts study are in [proofs](proofs/). [Surface index](surfaces.md) · [Fabrication and display notes](parts.md) · [References](references.md)

## Signal flow

Oscillators 1–3, noise and external input run through their channel controls to one mixer bus. The external channel is host input or standalone input, input level ahead of the preamp, overload indication and channel ON. The mixer drives the CA-72 filter. Filter contour controls cutoff alongside the panel modulation and key tracking controls. Filter audio feeds the loudness VCA, controlled by the loudness contour. A-440 is added in the voice output stage. The physical voice output splits to its feedback amount and back to the external preamp input. MAIN OUTPUT volume and gating act later on the main signal, which reaches the host or the standalone four-slot insert chain and device. The pale dashed feedback path is a diagram of that internal circuit. The user-drawn modulation assignment cable appears independently in the live overlay study.

Sources are `crates/ca72/src/voice.rs` (`PreampPart::tick`, `Voice::tick_jacks`, `loops`, filter control inputs and `BackPart::tick`), `crates/ca72-plugin/src/engine.rs` (`output_gain` and output handling), and `crates/ca72-plugin/src/lib.rs` (audio I/O declaration and `fx.process_modulated`).

## Exact revision replay

Supply the locked plugin-kit materials source from revision `91faf69ae98045b9c1d3b4846c7831262353be98`. The drawing replay uses Python with Pycairo and installed URW Gothic Demi. It fingerprints the inputs and source, rebuilds the manifest and layouts, compares the committed primary proofs, and checks that all outlines have identical placement across viewport sizes. The output includes every surface and overlay study, the source and placement logs, and a checksum over each file. Each replay uses a fresh output directory.

```bash
out="$HOME/plugin-ui-renders/ca-72/kingston-dub-desk/source-draft-$(git rev-parse HEAD)"
kit=$(find "$HOME/.cargo/git/checkouts" -path '*/91faf69/crates/plugin-kit-materials/src/lib.rs' -print -quit)
bash design/replay.sh "$out" "$kit"
(cd "$out" && sha256sum -c SHA256SUMS)
```

The draft census found 158 declared parameter IDs, 155 mapped and three documented editor exclusions, plus all 117 declared panel IDs. The manifest has 451 placements, of which 312 are non-parameter. The 449-placement planning snapshot was reconciled with standalone Audio & MIDI Refresh and the first-use ULTRA notice. The former calls the refresh API from both its rectangular pointer region and the keyboard's Refresh focus row. The latter consumes a press and persists `NoteRead`. All manifest IDs and element names are unique. Fixed hits on composed draft surfaces have zero overlaps, including the piecewise keyboard shapes. The fallback-width main and compact proofs have at least 0.52 cap heights between measured ink boxes. Their 30-unit reference capital is 9.77 px and their smallest measured mark is 7.55 px at that width. Those measurements come from vector outlines and placement, with pixel and optical checks reserved for the native proof.

## §1 and §4 audit

| Gate | Evidence and status |
|---|---|
| Complete control mapping | Source-draft check reconciles declaration IDs, manifest bindings and the panel table. The Rust test uses live `Params::param_map()`, `CONTROLS`, `Arrangement::read` and keyboard geometry; it awaits an authorised build. Source interaction for context and dynamically repeated rows requires the live editor. |
| Surfaces and states | The indexed drawings account for the scoped surface families and their controls. Static plate, active-display samples, modulation study and dormant PHONES have distinct proofs. Live conditions, actual picker rows and host behaviour require replay. |
| 4K and crops | The 3840 px and default vectors use identical geometry. Native 4K renders, default-size render inspection and native crops are pending. |
| Tests and lint | Only the CPU-light source and vector replay was run in this assignment. Panel tests, live completeness test and clippy remain pending. |
| Revision and delivery | The push is limited to the authorised theme branch. The source-draft checksum bundle identifies the exact evidence revision. |
| Independent gates | Pending for both stages. The orchestrator owns the native concept assignment and independent concept review. The full build follows a concept PASS. |
| §8 report | This source-draft handoff accompanies the drawings and open items. Final rendered images and critic reports remain pending. |

Run `cargo test -p ca72-plugin --test kingston_dub_desk -- --nocapture` under a suitable lease. Prove the completeness test rejects an empty or missing placement in a scratch copy and rerun at the exact review revision. Check the full native state inventory against the source render and hit path, then export the matching named scene elements and sprite/atlas frames. Use the actual compositor on every surface to prove centre pixels differ from the plate, mouse hits resolve to the same parts and actions match the source. Replay Refresh by click and by Tab/Enter, including device list change or error, and record both. For cables check source and destination movement, clipping and damage across old and new extents, including detached and collapsed states. Recheck caption and hit bounds together after resizing or changing pages.

## §6 audit

| # | Source-draft evidence and native gate |
|---|---|
| 1 | Separate matte laminate, phenolic and satin metal recipes. Judge specular response from actual parts. |
| 2 | Studio interviews and fabrication studies inform the outlines and finish. Same-scale native reference comparisons are pending. |
| 3 | Shadow catcher, transparent borders and atlas overlap checks require export. |
| 4 | The vector ink gap clears the half-cap threshold. Native cast-shadow contrast awaits the shared rig. |
| 5 | One vector light direction and value range span the strips. Native seam luma, frame banding and grading are pending. |
| 6 | Transfer plate contains engraving and empty seats. Live display, conditional keys, assignment cable and lamp state have separate studies. Prove compositor separation at export. |
| 7 | Source selector pictograms and stop order are present. Small drags, clicks, scroll and continuous blending require runtime replay. |
| 8 | Dark and driven lamp drawings preserve the bezel. Native linear response across brightness levels is pending. |
| 9 | Both key types and a pushbutton have a released and depressed study. Model physical travel and render all states. |
| 10 | Actual transfer glyph outlines are ink-centred. Source dot-matrix and seven-segment tables and seven-segment dimensions are replayed. Compare the rendered glyph boxes at 4K to the one-pixel criterion. |
| 11 | Equal rails, shallow seats and stable upper placement in both heights. Verify at native sizes. |
| 12 | Strip separation is by finish and print with flush rails. Inspect the native scene for unwanted platforms or collars. |
| 13 | Widths 860, 1380 and 3840 have independently declared viewports with identical vector paths. Native pixel density remains pending. |
| 14 | The full bay accommodates all 44 keys and the alternative pages. Verify visually under native scale and by interaction. |
| 15 | Real plug-in host integration is outside the preview target. The dedicated native preview has yet to run. |
| 16 | Idle and 4K drag timing requires the native compositor. |
| 17 | Five real sources converge at one mixer bus, followed by filter, loudness VCA and main output. Voice feedback returns to the preamp input. |
| 18 | Source-draft counts and fixed-hit geometry are green. Rust, scene, render and interaction completeness are still open. |
