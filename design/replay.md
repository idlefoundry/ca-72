# Source replay and preview handoff

## Signal path

1. **Sources.** The three oscillator banks choose their range and waveform. OSC 2 and OSC 3 can run timed when RANGE is LO. Audio from white/pink noise and the external preamp joins the oscillator outputs at the mixer. The oscillator bank labels share the numbering used by the mixer controls.
2. **Mixer.** The source switches and pots gate and scale the currents into the shared mixer bus. External input has its own preamp and overload lamp. GLOBAL DRIVE changes the signal reaching the filter. FEEDBACK returns the voice output to this same switched external path. The feedback graphic branches before MAIN OUT, volume, and effects. It depicts a circuit route in ink.
3. **Ladder.** CUTOFF, EMPHASIS, MODE and POLES are in the filter section. Its attack, decay and sustain act through the filter contour amount. Key tracking and FILTER MOD feed cutoff. The selected filter mode is a live detent.
4. **VCA.** LOUDNESS attack, decay and sustain feed VCA drive. The A-440 reference is injected on the output side of the VCA circuit. OSC 3 and noise additionally feed the modulation mix, routed by the wheel and OSC MOD and FILTER MOD switches. The LFO and EXP controls target the corresponding destinations via the preview's assignment logic.
5. **Output.** MAIN OUT and VOLUME control post-voice output. The standalone effects chain takes the synth signal after the synth and meters, in slots 1–4, followed by the destination selected by the host. PHONES is an inactive hardware fixture in the original art.

Code anchors are `crates/ca72/src/voice.rs` (`tick_jacks`, `tick_looped`, `FrontPart::tick`, `BackPart::tick`), `crates/ca72/src/vca.rs` (`a440`), and `crates/ca72-plugin/src/{engine,lib}.rs` (`output_gain`, `fx.process_modulated`).

## Audio & MIDI Refresh

The source dialog has local drawing units x360–2740 and y155–1635. Nine rows start at y390 on a 90-unit pitch. A click left of x890 only focuses the row. A click in the value portion opens the menu. The footer starts at y1510. Refresh owns [405,1510,690,1585), Cancel [2030,1510,2335,1585) and Apply/Done [2375,1510,2690,1585). Each left/top edge is inclusive and each right/bottom edge is exclusive.

- Open Settings → Audio & MIDI in standalone. Press Refresh at (547.5,1547.5). The dialog stays open and marks its frame dirty, assigning any `app.refresh().err()` to the local error. Confirm a new discovery poll runs.
- Reopen with focus on row 0. Tab nine times, or Shift+Tab three times, to focus index 9. Key-down Enter calls the same `app.refresh()` path. Space opens a list from applicable rows. Key-up changes nothing.
- With a list open, exercise one-row and ten-row movement, Home, End and click the paging halves. Esc closes the list first. For MIDI multi-select, toggling an individual input keeps the list open. A click outside the list dismisses it and consumes the click.
- Repeat at the default logical width and with the panel initially compact. `Editing::draw` takes the standalone request and temporarily expands to fit the modal. It releases playing keys and ends gestures before the dialog takes focus.
- Recheck valid Apply, failed Apply, no-changes Done, Cancel, hot plug and RTKit messages. Refresh submits `Command::Refresh` to the shared standalone runtime and causes a discovery poll. It preserves the unapplied edit and leaves configuration changes to Apply.

The log in the evidence bundle records the actual `Dialog::press` and `Dialog::key` branches, the geometry constants and the pinned `plugin-kit` handler. It comes from a source walk. Replay requires the authorized standalone harness.

## Checks for the next assignment

Run under an assigned build lease. Use the same worktree and exact evidence commit.

```sh
cargo test -p ca72-panel --test orbital_module_arrangement
cargo test -p ca72-plugin --test orbital_module_manifest -- --nocapture
cargo test -p ca72-plugin --features standalone-production standalone_settings::tests
cargo test -p ca72-panel
cargo clippy -p ca72-panel -p ca72-plugin --all-targets --features ca72-plugin/standalone-production -- -D warnings
```

For the negative completeness run, set `CA72_ORBITAL_MANIFEST` to a TOML override with the three documented exclusions and `controls = []` in the root table. The test must fail and print missing parameter and panel IDs. Then remove the override and compare the real live counts to the frozen source-draft log.

Use the source's `panel3d::DragController`, `Panel3DRenderer` and `examples/render_full_3d` as the preview baseline. Map every named element and state to the exported atlases before invoking the compositor. Check both inputs, text boxes, scale/offset, popup edges and the old plus new dirty rectangles when the page, cable, or focus changes. Run the hit dispatch on every centre, including repeatable or conditional rows in their actual state. Exercise centre, legend, click, scroll and small horizontal and vertical drags for exact detents. Keep linear-light lamps, the original waveform and range glyph geometry, the pinned dot font, seven-segment digit paths and the quality animation in dynamic layers.

At default and native 4K, compare the projection and check label clearance at the rendered edges of the controls and under their cast shadows. Capture each native page, default/compact, and 1:1 images of all part types with a genuinely depressed key. Work through the material, brightness, bezels, seam luma, border alpha and dirty-frame evidence. Take a dormant-only scene for the PHONES fixture and shutter. Rebuild checksums with the actual replay and scene logs before the concept critic briefing. The concept verdict gates full build.
