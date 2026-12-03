# Working on the CA-72 as an agent

These rules are for coding agents (Claude, Codex and others) working on the owner's
machines: the Mac, the Omarchy desktop, the Omarchy laptop and the Windows PC. Several agents
often work at once, on several machines. The rules keep their work from being lost or
colliding, and keep the disks from filling. How to build, test and record decisions is in
CONTRIBUTING.md and the README.

## GitHub is the only meeting place

- Start from GitHub: `git fetch origin`, and branch from `origin/<base>`. Don't fetch, pull or
  copy work from another machine's checkout, and don't add remotes that point at one.
- Push your branch to `origin` before you stop, finished or not, and push again whenever you
  commit something worth keeping. Work that is only on one machine is work that can be lost.
- Never push to `main` directly or force-push a branch you didn't create; `main` changes
  through pull requests the owner merges.
- Don't delete branches, local or on GitHub; the owner prunes them.

## One worktree per task

- Do your task in its own worktree, beside the main checkout:
  `git worktree add <code folder>/ca-72-w-<topic> -b <topic> origin/<base>`. The code folder
  is `~/Code` on the Mac and the desktop, `~/Projects/Code` on the laptop and
  `C:\Users\idlewile\Code` on Windows.
- Don't work in the main checkout (`<code folder>/ca-72`): the owner or another agent may be
  using it, and switching its branch pulls the ground from under them.
- Don't put worktrees or clones anywhere else (`~/.cache`, `/tmp`, `~/Documents`, `~/Music`).
  A worktree your tool makes for itself (Codex's `~/.codex/worktrees`, Claude Code's
  `.claude/worktrees`) is fine, under the same rules.
- When the task's branch is pushed and the work is merged or set aside, remove the worktree
  with `git worktree remove` (the branch stays). Before removing one, check that it has no
  uncommitted changes and that nothing is running in it.

## Big files go to the lab share

- Renders, measurements, captures, recordings, bundles and other large output go to the shared
  lab storage, in `/mnt/lab/artifacts/ca-72/<topic>/` on Linux or `~/lab/artifacts/ca-72/<topic>/`
  on the Mac, not into the repository or the code folder. Check the share is mounted
  (`df` shows the NAS) before writing to it.
- `target/` is disposable: every Sunday, `scripts/clean-targets.sh` deletes the build output of
  any checkout nobody has built in for three days, on the Mac, the desktop and the laptop
  (installed as `~/.local/bin/ca72-clean-targets`, run by a systemd user timer on Linux and a
  LaunchAgent on the Mac; `-n` shows what it would delete). Keep nothing there you need.
- Check free disk space before a long build or a large capture (`df -h`). The Mac's disk is
  the tightest.

## Rules and enforcement

| Rule | What enforces it |
| --- | --- |
| Put standalone installer test payload changes in `stage_standalone_payload`. | Both Linux installer suites use `scripts/installer_fixture.py`. The window identity property runs the installer across four prefix forms and reports missing inputs with the fixture location. |
| Ship the MCP bridge and effects helper beside the standalone. | The Linux archive property in `scripts/test-standalone-install.py` verifies exact companion bytes and execute permissions across three binary payload sizes. `scripts/test-windows-zip.py` checks the manual Windows ZIP and its CI artifact inputs. |
| Wait for a forked child to reach exec before demanding inherited seat locks be gone. | The inherited-seat property in `crates/ca72-plugin/src/seats.rs` gates exec on the first observed lock and checks eventual release for several seat counts. |
| Keep engine outputs finite on bounded input, keep old audio out of a newly prepared idle rate, and mute the instrument after its POWER fade. | Generated rate, sample, quality and block cases in `crates/ca72-plugin/tests/properties.rs`. |
| Keep POLY inside its configured voice limit and reuse the released slot when the same note returns during DOUBLE changes. | Generated note and DOUBLE sequences in `crates/ca72-plugin/tests/properties.rs`. |
| Preserve the release when the host partitions the same audio into short blocks. | The generated partition property in `crates/ca72-plugin/tests/engine_robustness.rs`. |
| Preserve raw preset values and metadata, clamp applied controls, and preserve saved state on restore. | Generated persistence cases in `crates/ca72-plugin/tests/properties.rs` and `crates/ca72-plugin/tests/clap_host.rs`. |
| Make repeated host resets idempotent. | Generated audible-note cases in `crates/ca72-plugin/tests/clap_host.rs`. Its ignored fresh-instance case records the residual after one reset. |
| Preserve both channels bit for bit with the effects chain empty. | Generated stereo inputs and block sizes in `crates/ca72-fx/tests/properties.rs`. |
