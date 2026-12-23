# Ohr verification map

Use [the verification skill](../SKILL.md) for launch and cleanup, then choose the
matching feature and entry point. These recipes start with a fresh Linux profile
and the Classic skin unless they say otherwise.

## Baseline preconditions

- Work from the thread's checkout and record its source SHA and the executable hash.
- Launch the standalone on a private Xvfb display. Require a passing doctor and a
  painted editor before input. The standalone recipes default to `--no-devices`.
- Use the REAPER recipe's separate home directory for CLAP scanning and loading.
- Use built-in factory presets. Report a missing preset or control as a failed precondition.

## Driving conventions

- Use visible control names and confirm coordinates in a fresh screenshot.
- Start each feature with its own disposable state, unless it explicitly checks reopening.
- Capture before, action and result. Check persistence by reopening from the same
  disposable profile before removing it.
- Record the format, entry point and any unmet precondition with the evidence.

## Features

- [Standalone panel and session](standalone-panel.md) covers fresh launch, panel
  visibility, graceful exit and reopening.
- [Playing from the keyboard](keyboard.md) covers pointer and computer-keyboard notes.
- [Presets and parameters](presets-and-parameters.md) covers loading a factory sound,
  editing a knob, saving a named preset and recalling it.
- [CLAP loading](clap-loading.md) covers scanning a staged bundle and opening a new
  instrument instance in REAPER.
