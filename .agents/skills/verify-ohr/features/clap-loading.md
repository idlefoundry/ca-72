# CLAP loading in REAPER

REAPER scans Ohr as a CLAP instrument and can open its editor on a new instrument track.

## Sub-features

- `clap-scan` finds the staged CLAP bundle in the private scan paths.
- `clap-insert` adds it to a new track and opens the editor.
- `clap-module` checks that the loaded code came from the staged bundle.

## How to get to it (user POV)

Start REAPER, configure the CLAP scan directory in **Options › Preferences ›
Plug-ins › CLAP**, and rescan. Use **Insert › Virtual instrument on new track…**
and choose Ohr's CLAP entry by Idle Foundry.

## Driving it with REAPER and X11

**Preconditions.** Install REAPER locally with `reaper` on PATH. From the repository
root, reserve the local Fleet slot as in Launch and build the bundles without
installing them.

```bash
CARGO_TARGET_DIR="$PWD/target" CARGO_BUILD_JOBS=2 nice -n 10 \
  cargo xtask bundle ca72-plugin --profile bundle
```

In a private Xvfb shell started as in Launch, set `OHR_EVIDENCE` to an absolute
evidence directory. The standalone session helper is only needed for the
standalone. Run the following to start a separate REAPER process.

```bash
mkdir -p -- "$OHR_EVIDENCE"
ohr_host=$(mktemp -d /tmp/ohr-clap.XXXXXXXX)
mkdir -p "$ohr_host"/{home/.clap,config,data,cache,runtime}
cp -a "$PWD/target/bundled/"*.clap "$ohr_host/home/.clap/"
HOME="$ohr_host/home" XDG_CONFIG_HOME="$ohr_host/config" \
  XDG_DATA_HOME="$ohr_host/data" XDG_CACHE_HOME="$ohr_host/cache" \
  XDG_RUNTIME_DIR="$ohr_host/runtime" CLAP_PATH="$ohr_host/home/.clap" \
  IDLE_FOUNDRY_SHARED="$ohr_host/data" CA72_SEATS_DIR="$ohr_host/runtime" \
  reaper -newinst -cfgfile "$ohr_host/config/reaper.ini" -nosplash -new \
  >"$OHR_EVIDENCE/reaper.log" 2>&1 &
ohr_host_pid=$!
```

- **Scan.** Capture the screen with `import -window root "$OHR_EVIDENCE/host-before.png"`.
  If asked to configure audio, select **Dummy Audio** in the disposable profile.
  Open CLAP preferences, enter the full path printed by
  `printf '%s\n' "$ohr_host/home/.clap"`, then choose **Re-scan**. Confirm the
  configured search directory and capture the scan result.
- **Insert.** Open **Insert › Virtual instrument on new track…**. Enter `Idle
  Foundry` in the filter, and select the result labeled CLAP or CLAPi. Use the
  visible menu and dialog controls with `xdotool mousemove X Y click 1` after
  locating each in a root screenshot. Capture the chooser and the editor with
  `import -window root "$OHR_EVIDENCE/clap-editor.png"` after insertion.
- **Confirm module.** Run
  `rg -F "$ohr_host/home/.clap/" "/proc/$ohr_host_pid/maps" >"$OHR_EVIDENCE/clap-module.txt"`.
  Require mappings to the staged module and a painted Ohr editor for the new track.
- **Cleanup.** Quit the private REAPER window with Ctrl+Q and discard the test
  project's save prompt. Run `wait "$ohr_host_pid"` then `rm -rf -- "$ohr_host"`.
  If the host does not respond, send TERM to the still-running child started above
  before waiting. Leave the evidence directory in place and exit the Xvfb shell.

## Gotchas

- A scan hit can come from a stale cache. Use a fresh `-cfgfile`, stage only the
  built CLAP bundle, and verify the mapped path after insertion.
- Use the guest profile and private display. An existing licensed host session
  and its normal plugin directories are outside this journey.
- If REAPER is unavailable or presents a licensing gate you cannot dismiss,
  report that precondition. The checkout's `clap_host` tests drive the linked CLAP
  entry point headlessly. They do not demonstrate that REAPER scanned the bundle.
