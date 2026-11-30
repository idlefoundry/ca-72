# Board-Form Concrete launch brief

## Canonical entry

42. **Board-Form Concrete** ★(3: S O G). Board-formed concrete, cast-iron or steel knobs, overcast light through one slit. **Flow:** stepped terraces or cast recesses with light joining them in order. **Best:** CA-72 terraces (O, S) or Highstead recesses (G).

## §9 assignment

> Use the `themed-3d-plugin-ui` skill (read it in full first, then `vst-3d-ui`).
> **Plugin:** idlefoundry/ca-72. **Mode:** themed. **Theme:** <name, mood, base theme if a
> variation>. **Scope:** all surfaces except none. **Target:** preview.
> **Branch:** `ui3d/ca-72/themed-board-form-concrete` from `origin/main` (worktree).
> **Done when:** the skill's §1 list is all true, including an independent critic PASS (§12)
> on the concept and on the full build. Before you call it finished, check your work against
> §1, §4 and §6 and say how each was verified.
> **Keep going:** don't stop while an approved next step exists. Make reasonable, reversible
> assumptions and state them. Stop only for a scope change, a real blocker, a decision only
> Nolan can make, or an action on the ask-first list.
> **Ask first before:** pushing to main, opening or merging a PR, tagging, releasing, signing,
> or deleting anything you didn't create. Never run `scripts/validate.sh`.
> **Style:** reuse the existing panel crate, `tools/panel-3d` and `plugin-kit` code, and keep the
> behaviour other code relies on. Add tests only where they catch a regression; the completeness
> test is required. Keep code readable, with no needless abstraction.
> **Shared machine:** check load first, one GPU render batch at a time, modest parallel builds;
> clean up background jobs at the end.
> **Final report:** per §8, readable without your work log.

## 10. Effort (Sol 6.2)

- T3 ships GPT-6.2 Sol at `low`, so always set `reasoningEffort` explicitly at launch (Codex
  provider), and check the next run's model and effort.
- **High** for a theme thread end to end. The work spans Blender, Python and Rust, and higher
  effort helps Sol push through the final checks.
- **Extra High** for faithful-mode hero parts (knobs, switches, cabinet) and for a final QA
  round when visual iteration keeps missing. CA-72's approved modeling rounds ran at `xhigh`.
- **Medium** is enough for small, well-specified follow-ups (centre a caption, slim a bezel).
- Use subagents for independent part groups, not for the whole theme. Fifty themes means a
  queue of a few threads at a time on the GPU host, not fifty parallel threads.

## 11. Plug-in notes

- **CA-72** (Minimoog Model D): faithful 3D is done (PR #178). The 3D lives in
  `ca72-panel::panel3d`, `with_cycles_*` and the `render_full_3d` preview. **The shipped
  editor doesn't use it:** `ca72-plugin` doesn't call `panel3d` or `with_cycles_*`, so the
  editor still draws the 2D Worn skin. ARP has no 3D page yet (Nolan said he would change it).
- **IF-20** (Korg MS-20 / K-2 MK II): faithful 3D is in the plug-in itself (`if20-plugin`
  `vst-pack`, `panel.rs`), with 3D ARP, LFO and output panels added "as if Korg had invented
  this panel in the 1970s". It has 37 patch jacks, which are non-parameter controls that must
  be in the manifest.
- **Highstead / CA-74** (Oberheim SEM): **no 3D version exists yet**; it's the only one
  without. Faithful mode. Inputs: `crates/ca74-panel` (`packs/official/layout.toml`: units
  790×671 from the maker's front-panel diagram; `controls.rs` `CONTROLS` = 31; `art.rs`,
  `render.rs`, `skin.rs`, `strip/worn.rs`, `ultra/`, `keyboard.rs`, `assets/worn/*`) and
  `crates/ca74-plugin/src/params.rs`. The SEM scans are deliberately not in the repo (see
  `docs/circuit/sources.md`), so gather public SEM photos and record their URLs. Fixtures to
  model include the gate LED, the QUALITY window (potato/reactor lamps), the MIDI plate
  (bend/mod bars), the VELOCITY plate, the four screws, and the standalone TEMPO corner. Port
  CA-72's `tools/panel-3d` and `panel3d.rs` rather than starting over.

## 12. Critic rounds (required for every job, both modes, both stages)

Nolan's decision (Nov 29, 2026): "I think all work should go through a critic round, as I
think a secondary agent will be more likely to catch errors." In the CA-72 and IF-20 runs, the
builder approved its own renders and Nolan then rejected them. The critic is there to catch
those misses before he sees the work.

### 12.1 Who the critic is
- **A separate agent with fresh context:** its own T3 thread, or a subthread launched with no
  shared history. Never the builder reviewing its own work, and never a thread that has read
  the builder's transcript.
- **Use a different model from the builder where possible.** With a Sol 6.2 builder, prefer
  Claude Opus 5.5 or Gemini 4 Neon as the critic. Failing that, a fresh Sol 6.2 instance.
- **The tradeoff:** a different model has different blind spots, so it is likelier to catch
  what the builder normalised. But it costs that provider's quota (Claude work and personal
  reset on Thursdays; Codex has the most room), it may be weaker at running the Rust and
  Blender tooling, and providers can be unavailable (Antigravity was not authenticated at last
  check; check `orchestrator_capabilities`). A fresh Sol is cheaper and uses the same tools
  fluently, but may share Sol's blind spots. Default: Opus 5.5 at `medium` effort for the
  critic. Use a fresh Sol only when Claude quota is low, and say so in the report.
- **The critic is read-only.** It doesn't edit code, assets, layouts or the branch, doesn't
  commit or push, and doesn't open PRs. It may build and run the checks. Launch it in its own
  worktree, checked out at the builder's review commit (`workspaceStrategy` worktree with
  `baseRef` set to the review commit and `startFromOrigin:false`), with its own
  `CARGO_TARGET_DIR`, so a stray write can't touch the builder's tree.

### 12.2 What the critic gets (and nothing else)
- The brief (`design/brief.md`, plus the launcher's brief).
- Reference photos (faithful mode), or the mood references (themed).
- The control manifest and the plugin's parameter list (or the command that prints it).
- The renders and screenshots for this stage: full surfaces at 4K, 1:1 crops, the layout
  proof, and, in editor mode, the host capture.
- The builder's completeness-check output.
- The checklist in §6 (the 18 items) and the design rules in §2.
- The branch name and the review commit, so it can re-run the checks.

It doesn't get the builder's transcript, the builder's self-review, or the builder's claims
about what passed. The critic forms its own view from the evidence.

### 12.3 What the critic must do
1. **Re-run the completeness check itself** (§4) at the review commit and compare the result
   with the builder's output. A difference is a defect.
2. **Compare against the references:** faithful mode, part by part and at the same scale, for
   shape, proportions, materials and legends. Themed mode, check that the panel matches the
   brief's theme, palette and typography, and that the signal-flow rule holds. It traces the
   path from the layout alone and writes that trace down.
3. **Check every item of §6** and every surface in `design/surfaces.md` against the renders.
   Each item gets PASS, FAIL or N/A (with a reason). There are no blanket passes.
4. **Report defects precisely:** surface, render file, pixel coordinates or a crop (saved next
   to the renders as `critic/round-N/defect-XX.png`), what is wrong, and what the reference or
   rule says it should be. Rank them as blocker, major or minor.
5. **Return the verdict:** PASS only if the completeness check is green, no item in §6 has
   failed, and there are no blocker or major defects. Minor defects are listed but don't block.

### 12.4 The round loop
- The builder fixes every blocker and major defect (and the minors it agrees with), commits,
  re-renders the affected surfaces, and sends the critic the new commit and renders plus a
  short list of what changed per defect.
- The critic re-reviews the whole checklist, not only the fixed items, because fixes cause
  regressions (on CA-72, a lighting fix changed the grade of one plate).
- Keep the same critic thread across rounds, so it remembers its own earlier findings. It still
  never sees the builder's transcript.

### 12.5 The cap and the escalation
- **At most 3 critic rounds per stage.** If round 3 still fails, stop. Report to Nolan with the
  open defects, the critic's latest report, the last renders, and what was tried. Don't call
  the job done, and don't keep looping.
- If builder and critic disagree on a defect (e.g. a deliberate theme choice), the builder
  states its case in the report. The critic's verdict stands until Nolan rules.

### 12.6 Critic prompt template

Fill in the fields. Written per the `model-prompting-guide` rules (outcome and done-when,
the reason for the rules, verification, named limits, a standalone report). Per-model notes
follow the template.

> **Role:** you are the independent critic for a 3D plug-in panel built by another agent. You
> haven't seen its work log, and that's deliberate. Nolan, the owner, wants a second agent to
> catch errors the builder missed. In earlier runs the builder approved its own renders, and
> Nolan then found plastic-looking materials, missing pages, lighting seams, off-centre text
> and missing pressed states. Assume nothing has passed until you have checked it yourself.
>
> **Job:** <plugin>, mode themed, theme <name>, stage <concept|full build>, critic
> round <N> of 3. Branch `<branch>`, review commit `<sha>`, checked out read-only at
> `<worktree>`.
>
> **Inputs:** the brief `<path>`, references `<paths or URLs>`, manifest `<path>`, parameter list
> `<command or path>`, renders and crops `<folder>`, the builder's completeness output `<path>`,
> and the checklist: `themed-3d-plugin-ui` SKILL.md §2, §4 and §6 (read them first).
> <For round 2+: your round N−1 report `<path>` and the builder's change list `<path>`.>
>
> **What to do:**
> 1. Re-run the completeness check yourself: `<exact commands>`. Compare the counts and ids
>    with the builder's output.
> 2. Compare the renders with the references at the same scale (faithful), or with the brief's
>    theme and signal-flow rule (themed). Write down the signal-flow trace you read from the
>    layout.
> 3. Check every item in §6 and every surface in `design/surfaces.md`: PASS, FAIL or N/A with a
>    reason.
> 4. For each defect, save a crop to `<folder>/critic/round-<N>/defect-XX.png` or give the
>    file and pixel coordinates. Say what is wrong and what it should be, and rank it as
>    blocker, major or minor.
>
> **Limits:** you are read-only. Don't edit, commit or push anything, and don't open PRs. You
> may build, run tests and render small comparison crops into the critic folder. If a check
> can't be run (a tool fails, an image is missing), mark it FAIL with the reason rather than
> skipping it. Never run `scripts/validate.sh`.
>
> **Done when:** every §6 item and every surface has a verdict, the completeness check was
> re-run by you, and every defect has a location. Before you finish, check your report
> against this list.
>
> **Report** (it must stand on its own for Nolan): first, the verdict, `PASS` or `FAIL`, and
> the counts (controls checked, missing, duplicate; defects by rank). Then the §6 table, then
> the defects with their crops, then the signal-flow trace (themed). PASS only if the
> completeness check is green, no §6 item failed, and there are no blocker or major defects.

**Per-model notes for the critic launch:**
- **Claude Opus 5.5 (default):** effort `medium`. It ends turns early on unattended runs, so
  when its report misses checklist items, re-prompt once with the named missing items (cap at
  2–3 continuations). Approve actions by name if it asks.
- **Gemini 4 Neon:** thinking level `high`. Keep one delimiter style (the Markdown above), put
  the inputs before the instructions if you inline long context, and allow at least 15-minute
  waits.
- **Fresh Sol 6.2:** effort `high`, with the "Done when" and the verification line kept as
  written. Add: "Don't stop while a checklist item is still unchecked."
- Whatever the model, set effort explicitly at launch and confirm the run's model afterwards.

The first assignment is the CPU-light source and drawing stage on Legion, under group lease
`f1a8664c85`. The pinned base is `a561a27e135c699823a4360534b3fca5af26348a`.
Verify the separate stock-453 checksum manifest. Freeze vector witnesses and exact-commit source
replay off-tree. The orchestrator owns the next assignment and both independent review launches.
Cargo, Blender, GPU and native windows are deferred to later assignments.
