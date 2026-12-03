---
name: verify-ohr
description: Launch Ohr's Linux standalone editor or load its CLAP build in a disposable host profile. Use to drive the real synth UI, check user-visible changes and persistence, or collect evidence for an Ohr feature.
---

# Verify Ohr on Linux

Use [the feature map](features/README.md) to choose a journey. The main surface is the
production standalone instrument. Its panel is drawn into a native X11 window. Drive it
with X11 input and read back the screen and files. Ohr also ships as CLAP and VST3. For a
CLAP install and scan, use the [REAPER recipe](features/clap-loading.md).

## Launch

From the repository root, check `df -h .` and use Fleet to reserve the current Linux host
before compiling. Keep at least 30 GB free and cap Cargo at four jobs. Rust is pinned in
`rust-toolchain.toml`. Linux needs a C compiler, pkg-config, ALSA and X11/XCB development
libraries. For a source build of the production standalone and its companion helpers:

```bash
export CARGO_TARGET_DIR="$PWD/target"
CARGO_BUILD_JOBS=2 CA72_STANDALONE_PROFILE=dev nice -n 10 bash scripts/standalone.sh
export OHR_BINARY="$PWD/target/bundled/ca72-standalone"
```

The dev profile is for UI verification. Release timing needs the bundle profile. For a
harness check against an existing installation, set `OHR_BINARY` to the absolute path
printed by `command -v ca72-standalone` and report its SHA-256 separately from the source
revision. Use a fresh evidence directory per run.

```bash
export OHR_EVIDENCE="$PWD/.agents/skills/verify-ohr/evidence/local-run"
xvfb-run -a -s '-screen 0 1600x1000x24 -nolisten tcp' bash --noprofile --norc
```

In that shell:

```bash
source .agents/skills/verify-ohr/session.bash
ohr_launch
ohr_doctor
ohr_shot startup
```

View `startup.png`. If What's New covers the panel, dismiss it with Escape or **GOT IT**.
Capture the panel again and check that it has painted and the rail is visible before
interacting. A mapped but blank window is a startup failure. An empty profile uses
built-in factory presets and needs no login, seed files or portal. The shell helper sets
a private session, library, settings, worker seats and runtime directory. It disables
audio/MIDI device access and standard effects folders, so this baseline covers editor
behavior. Each run gets its own Xvfb display and scratch state.

## Doctor

From the same shell, run `ohr_doctor`. It checks that the process still uses
the selected executable and the captured editor window is viewable. Compare the build
revision and binary hash with the values recorded before launch. If the window is missing
or blank, inspect `$OHR_EVIDENCE/standalone.log` and a screenshot of the private display
(`import -window root "$OHR_EVIDENCE/display.png"`). An error window can have the same
class as the editor, so check its title and contents before driving.

## Drive

Read the chosen feature file. Run `ohr_shot before` and open the image to locate controls
by label. The canvas has no accessible control IDs for X11 automation. Use screenshot
coordinates relative to the captured window and record the control label with the action.

```bash
ohr_click PANEL 945 404
ohr_shot after
```

The example is for the Classic layout at the geometry listed in the
[standalone panel recipe](features/standalone-panel.md). Re-locate **PANEL** if the
layout differs. For keyboard gestures, focus the private editor with
`xdotool windowfocus --sync "$ohr_window"` and use `xdotool key`, `keydown` and `keyup`
without a `--window` argument. Let the frame repaint after an input and confirm the
expected result before moving on. Use UI actions for the proof. Editor setters and
offline renders answer separate questions.

## Evidence

Record the journey and entry point, source SHA (`git rev-parse HEAD`), build command
or installed path, binary SHA-256 (`sha256sum "$OHR_BINARY"`), and the observed result.
Keep a command transcript, a frame before and after each meaningful action, and an
independent check for persistent changes. For a saved session, show the app can read it
on reopen. For plugin loading, show the host's selected format and confirm the staged
module is mapped. Record any skipped route and its unmet precondition.

Use an evidence directory outside the scratch profile and build target. Keep concise
transcripts and compressed screenshots under `evidence/`. For audio recordings or
other large captures use the repository's lab artifacts location after checking its mount.
The device-free baseline can prove key graphics and session writes. Audio, physical MIDI,
callback timing, and driver behavior need a device-enabled setup and their own evidence.

## Cleanup

Use `ohr_quit` to send Ctrl+Q and wait for a normal exit before reading a saved session.
Use `ohr_cleanup` to remove the disposable profile, then `exit` to close the Xvfb shell.
An EXIT trap also cleans up on failure. If graceful quit fails, the helper terminates its
own child. Keep evidence outside the scratch profile and verify it after closing the
shell with `ls -lh "$OHR_EVIDENCE"`. Remove any build target you created for the run after
capturing evidence and release the Fleet lease. For REAPER, follow the host cleanup in
the CLAP recipe.

## Helpers

Source `session.bash` once in the Xvfb shell. It provides `ohr_launch` (start or
reopen in the same profile), `ohr_doctor` (report viewable geometry),
`ohr_click LABEL X Y`, `ohr_shot NAME` (write `NAME.png` in the evidence directory),
`ohr_quit` (save and exit), and `ohr_cleanup` (remove scratch state).
