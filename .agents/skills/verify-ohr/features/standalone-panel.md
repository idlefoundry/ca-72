# Standalone panel and session

Ohr opens as a desktop instrument. Its lower panel can hide and return to the
selected page, and a normal exit saves the session for the next launch.

## Sub-features

- `panel-fresh` starts a clean standalone profile with the playable keyboard visible.
- `panel-toggle` hides and restores the lower area from the rail.
- `panel-reopen` checks the collapsed state after quitting and launching again.

## How to get to it (user POV)

Open Ohr from the Linux desktop launcher or run the standalone executable. On the
rail, press **PANEL** to hide or show the lower area, or press **KEYS** to show the
keyboard page directly. Use Ctrl+Q or the window's close button to quit.

## Driving it with X11

**Preconditions.** Use the skill's private Xvfb shell and a fresh scratch profile.
The coordinates below apply to the Classic layout in a 1333 × 761 outer window.
Check the actual **PANEL** position in `expanded.png` if the window differs.

1. Run `ohr_launch; ohr_doctor; ohr_shot startup` and inspect the frame. Dismiss
   What's New with `xdotool key Escape` if it appears. Run `ohr_shot expanded` and
   verify the rail and piano are visible.
2. Run `ohr_click PANEL 945 404`. After resize, run `ohr_doctor; ohr_shot collapsed`.
   Expect the lower piano to disappear with a reduced window height (447 px in the
   layout above).
3. Run `ohr_quit` and `test -s "$ohr_scratch/state/session.json"`. Require status 0
   for both. Run `ohr_launch; ohr_doctor; ohr_shot reopened`. The piano stays hidden
   and the window has the collapsed height.
4. Run `ohr_click PANEL 945 404`, then `ohr_doctor; ohr_shot restored`. The piano
   returns with the original height. Run `ohr_quit` and clean up as in the skill.

For the **KEYS** entry point, start from a collapsed panel, locate **KEYS** on the
rail, and click it with `ohr_click KEYS 1035 404` at the same baseline width.
Verify the same expanded piano. Record it separately if driven.

## Gotchas

- First-run release notes intercept clicks until dismissed.
- A bare Xvfb display has no window manager close button. Ctrl+Q exercises the
  graceful quit path. Record a window-manager close as unverified if it matters.
- Keep the same scratch profile for both launches. A clean profile opening with keys
  visible does not prove that the saved session restored.
