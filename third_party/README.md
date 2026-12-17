# Shared plug-in dependencies

Run `python3 scripts/prepare-deps.py` from the repository root before building a new checkout,
and after changing the pin or patches. Git applies the patches to a disposable copy under
`third_party/kit/`. Changes made in that folder disappear on the next preparation. Edit the
patches here instead. No second clone is needed. With the dependencies cached, set
`CARGO_NET_OFFLINE=true` to prepare offline.

The script uses the checkout selected by Cargo for **softbuffer** at
[plugin-kit 2052ab55](https://github.com/idlefoundry/plugin-kit/tree/2052ab554a3c2dda247a6d3058c9c94fb87cb868/third_party).
That same commit goes into the release's git source archive. The manifests here give Cargo
explicit library and test paths so it can resolve the checkout before preparation. The
workspace patch makes MIDI Learn and the plug-in share one set of parameter types.
The editor and both standalone launchers likewise use one baseview without OpenGL.

| Dependency | Upstream base | Source and local changes |
| --- | --- | --- |
| nih-plug and derive | `robbert-vdh/nih-plug@de421011f41a6d10fc8c7a6084e4f4dee0143683` | The kit has the state, bus, buffer, processing mode, MIDI Learn, resize, key, visibility, note expression and standalone fixes, including typed field validation. See the exceptions below. The bundler still uses the upstream git revision directly. |
| baseview | `RustAudio/baseview@9a0b42c09d712777b2edb4c5e0cb6baf21e988f0` | The kit has changes 1–14 from [the original log](baseview/PATCHES.md) and adds X11 focus and sleep fixes. Retain the Caps Lock translations and launcher-specific test below. |
| softbuffer | `rust-windowing/softbuffer@d871852faa1137d4615b99b9ad31c3ba80f345b5` (0.4.8) | Direct kit dependency. It keeps the per-library observer and tiled Retina presentation, and flushes X11 frames promptly. |
| clap-wrapper | `free-audio/clap-wrapper@1cca996e96f29ab2be7ae9f8cfe532bbc92e1dd6` (0.16.0) | Kit sources for VST3 and AUv2. All seven changes are shared, covering pending parameters, save, restore, ordering, idle flush, MIDI pitch bend and native occlusion. |
| CLAP headers | `free-audio/clap@69a69252fdd6ac1d06e246d9a04c0a89d9607a17` (1.2.6) | Unmodified headers from the kit. |
| AudioUnitSDK | `apple/AudioUnitSDK@53a9a2008aae7fb1b0a9f093dd523b9b12f6c0d9` (1.1.0) | Unmodified SDK from the kit. |

## Patches still needed here

- **clap-first-event** preserves [change 18](nih-plug/PATCHES.md). The lookahead in
  `handle_in_events_until` starts at the second event. Check the first timestamp before
  consuming an event that splits the block. The CLAP host tests compare the audio with the
  same automation split by the host, including immediately after reset.
- **clap-stepped-values** returns integer steps for discrete parameters, including editor
  changes, MIDI Learn events and text entry. The VST3 wrapper truncates fractional CLAP
  steps, so a value just below an integer would otherwise select the previous entry.
- **test-transport** keeps change 11's API and transport setters. The beat position is private
  to the framework. The timing and real-time tests use it to drive the actual processor.
- **quiet-host** keeps change 17, including the editor's idle hook, for the optional legacy
  VST3 adapter. The shipped VST3 embeds CLAP and uses the C++ wrapper.
- **event-loop** builds the OS-specific event loops only for their consumers, the development
  standalone and legacy VST3. CLAP uses the host callback and the kit's worker shutdown.
- **keyboard** keeps change 15. Windows caches the active layout's Caps Lock variants for
  hosts that omit `WM_CHAR`. X11 combines Shift and Lock only for letters.
- **window-identity** checks the actual desktop file and the X11 requests before mapping.

When updating, compare each patch with the new kit sources, drop fixes that have landed
there and rerun preparation. Check both standalone manifests, the CLAP host tests, both
wrapper builds and `python3 scripts/notices.py --check`. The separate effects host, its
transport and two test fixtures remain workspace members with [their own patches](daw-v3/PATCHES.md).
