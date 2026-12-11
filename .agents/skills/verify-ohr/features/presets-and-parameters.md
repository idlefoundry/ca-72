# Presets and parameters

Ohr can load factory sounds, adjust their parameters and save a separate user
preset. Recalling that preset restores the edited sound.

## Sub-features

- `preset-load` browses FACTORY and loads **Felt Bass**.
- `preset-edit` changes **CUTOFF FREQUENCY** and marks the patch as edited.
- `preset-save` saves a new user preset and recalls it after loading another sound.

## How to get to it (user POV)

Click the preset name on the rail to open the drawer, then choose **FACTORY** or
search under **FIND**. The drawer and the rail arrows can load presets. Adjust a
knob on the panel. Save from the rail's **SAVE** button or the drawer's **SAVE AS**.

## Driving it with X11

**Preconditions.** Use a fresh standalone profile, dismiss first-run notes, and
confirm the visible rail and the **CUTOFF FREQUENCY** knob. The name
`Ohr Verify Cutoff` must be unused.

- **Load.** In the Classic 1333 × 761 window use `ohr_click 'preset name' 350 404`.
  Use `ohr_shot drawer` to locate **FACTORY** and **Felt Bass**, then click with
  `ohr_click` at the measured coordinates. Double-click the preset row with
  `xdotool mousemove --window "$ohr_window" "$preset_x" "$preset_y" click --repeat 2 1`,
  where `preset_x` and `preset_y` are the row center. The drawer closes and the
  rail shows **Felt Bass**.
- **Edit.** In that layout run
  `xdotool mousemove --window "$ohr_window" 856 124` and capture the tooltip after
  it appears. Scroll with `xdotool click --repeat 6 4`. Confirm **CUTOFF FREQUENCY**
  changed and the rail shows an edited dot. Capture the changed value.
- **Save.** Run `ohr_click SAVE 886 404`. Once the name field has focus, enter
  `xdotool key ctrl+a; xdotool type 'Ohr Verify Cutoff'; xdotool key Return`.
  Confirm the new name and the file with
  `find "$ohr_scratch/data" -type f -name 'Ohr Verify Cutoff.toml'`.
- **Recall.** Load **Felt Bass** again from **FACTORY**, then select **MINE** and
  double-click **Ohr Verify Cutoff**. Capture the rail and the same cutoff tooltip.
  Require the saved value and the absence of the edited dot.

## Gotchas

- Re-locate coordinates if the geometry changes. If the cutoff is already at its
  upper bound, scroll down with button 5 and record that direction.
- Loading from the drawer can change which presets the rail arrows step through.
- Saving with an existing factory name can shadow the factory preset. Use the
  unique name above, in the disposable library.
