mod pneumatic_witness {
    include!("pneumatic_witness.rs");
}

/// Replay source-dispatched controls and capture the same renderer used by the preview window.
#[test]
#[ignore = "writes Pneumatic Works native review frames"]
fn pneumatic_preview_replay() {
    use crate::fx_view::Effects;
    use nih_plug::context::process::TestProcessContext;
    use std::io::Write;

    let root =
        std::path::PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").expect("review output"));
    let dir = tempfile::tempdir().unwrap();
    let library_path = dir.path().join("presets");
    let library = Library::at(library_path.clone());
    library
        .save(
            "Workshop Bass",
            vec![("cutoff".into(), 3.0)],
            Some(vec!["bass".into()]),
        )
        .unwrap();
    library
        .save(
            "Valve Keys",
            vec![("cutoff".into(), 5.0)],
            Some(vec!["keys".into()]),
        )
        .unwrap();
    let mut host_runtime = plugin_kit_standalone::spawn(
        Box::new(NoAudio),
        None,
        plugin_kit_standalone::AppOptions {
            app_id: "ca72-pneumatic-review".into(),
            state_dir: dir.path().join("audio"),
            device_access: false,
        },
    )
    .expect("device-free standalone host");
    host_runtime
        .wait_ready(Duration::from_secs(8))
        .expect("standalone ready");
    plugin_kit_standalone::AppHandle::install_current(&host_runtime.handle());

    for width in [3840, 1380] {
        let path = root.join(width.to_string());
        std::fs::create_dir_all(&path).unwrap();
        let mut hits = std::fs::File::create(path.join("interactions.tsv")).unwrap();
        writeln!(hits, "id\taction\tobserved").unwrap();
        let mut control_pixels = std::io::BufWriter::new(
            std::fs::File::create(path.join("control-pixels.tsv")).unwrap(),
        );
        writeln!(
            control_pixels,
            "id\tplace\tbinding\tbefore\tafter\tchanged_pixels"
        )
        .unwrap();
        let save = |e: &mut Editing, name: &str| {
            window_frame(e)
                .save_png(path.join(format!("{name}.png")))
                .unwrap();
            assert_eq!(e.composed.as_ref().unwrap().width(), width, "{name}");
        };
        let bare_setup = |api| {
            let (mut e, host, p) = editing_for_api(
                Ca72Params::default(),
                Library::at(library_path.clone()),
                api,
            );
            e.fit(1.0, width, width);
            e.draw();
            (e, host, p)
        };
        let page = |e: &mut Editing, key| {
            let p = at(e, strip::centre(e.rail, StripTarget::Bar(key)));
            click(e, p);
            e.draw();
        };
        let (mut e, host, params) = bare_setup(PluginApi::Standalone);
        open(&mut e);
        let search = in_drawer(&e, presets_ui::search_centre());
        click(&mut e, search);
        typed(&mut e, "Workshop Bass");
        let row = row_of(&e, "Workshop Bass");
        let p = in_drawer(
            &e,
            presets_ui::row_centre(&e.browser.drawer, row).expect("saved preset row"),
        );
        click(&mut e, p);
        save(&mut e, "preset-list");
        if e.browser.open {
            let p = at(&e, strip::centre(e.rail, StripTarget::Bar(BarTarget::Name)));
            click(&mut e, p);
            std::thread::sleep(crate::presets::SLIDE + Duration::from_millis(20));
            e.draw();
        }
        assert!(!e.browser.open);
        save(&mut e, "keys");
        for (id, (x, y, _)) in art::passive_left_jacks() {
            assert!(e.velocity_shows());
            assert!(!ca72_panel::strip::velocity::hit_jack(x, y));
            assert!(e.hit(x, y).is_none(), "{id} acquired a panel role");
            let p = at(&e, (x, y));
            host.take();
            go(&mut e, p);
            press(&mut e);
            assert!(e.drag.is_none() && !e.playing.dragging(), "{id}");
            assert!(e.modulating.patching.is_none(), "{id} initiated a cord");
            release(&mut e);
            wheel(&mut e, 1.0);
            assert!(host.take().is_empty(), "{id} changed an exposed parameter");
            writeln!(hits, "{id}\tpress, release and scroll\tpassive socket; no parameter, note or patch outcome").unwrap();
        }
        // Native keyboard interaction, with the renderer's actual default transposition.
        let root_note = e.playing.root;
        for n in 0..keyboard::KEYS {
            let note = root_note + n as u8;
            let [l, t, r, b] = keyboard::rect(root_note, note).unwrap();
            let py = if keyboard::black(note) {
                (t + b) / 2.0
            } else {
                b - 18.0
            };
            assert_eq!(
                keyboard::hit(root_note, (l + r) / 2.0, py),
                Some(keyboard::Target::Note(note))
            );
            let p = at(&e, ((l + r) / 2.0, py));
            go(&mut e, p);
            let sample = |e: &mut Editing| {
                let dpr = e.dpr;
                let frame = window_frame(e);
                let x = (p.x * dpr) as u32;
                let y = (p.y * dpr) as u32;
                (y - 2..=y + 2)
                    .flat_map(|y| (x - 2..=x + 2).map(move |x| frame.pixel(x, y)))
                    .collect::<Vec<_>>()
            };
            let released = sample(&mut e);
            press(&mut e);
            assert!(e.playing.dragging());
            assert!(e.playing.notes.pop().expect("key note on").on);
            assert_ne!(sample(&mut e), released, "held key {note} was drawn");
            if n == 5 || n == 6 {
                save(
                    &mut e,
                    if keyboard::black(note) {
                        "key-black-held"
                    } else {
                        "key-white-held"
                    },
                );
            }
            release(&mut e);
            assert!(!e.playing.notes.pop().expect("key note off").on);
            assert_eq!(sample(&mut e), released, "released key {note} was restored");
            writeln!(
                hits,
                "key.{}\tpress and release\tnote on and off for {note}, and changed then restored pixels",
                n + 1
            )
            .unwrap();
        }
        for (x, _, _, target) in keyboard::OCTAVE_BUTTONS {
            assert_eq!(
                keyboard::hit(e.playing.root, x, keyboard::HEADER),
                Some(target)
            );
            let previous = e.playing.root;
            let p = at(&e, (x, keyboard::HEADER));
            click(&mut e, p);
            let direction = if target == keyboard::Target::Up {
                12
            } else {
                -12
            };
            assert_eq!(i16::from(e.playing.root) - i16::from(previous), direction);
            let id = if direction > 0 {
                "octave_up"
            } else {
                "octave_down"
            };
            save(&mut e, id);
            writeln!(
                hits,
                "{id}\tcentre click\tlive root changed by {direction} and range glass updated"
            )
            .unwrap();
        }
        let velocity = ca72_panel::strip::velocity::jack_at();
        let destination = e.renderer.arrangement().controls
            [ca72_panel::controls::index("cutoff").unwrap()]
        .centre();
        let source = at(&e, velocity);
        let destination = at(&e, destination);
        go(&mut e, source);
        press(&mut e);
        assert!(e.modulating.patching.is_some());
        go(&mut e, destination);
        save(&mut e, "velocity-patching");
        release(&mut e);
        assert!(
            params
                .lfo_patch
                .depth(crate::lfo::Source::Velocity, crate::lfo::Target::Cutoff)
                .is_some()
        );
        e.meters.publish_velocity(Some(0.76));
        e.draw();
        assert_eq!(e.scene.velocity_lit, 8);
        save(&mut e, "velocity-lit");
        writeln!(hits, "velocity_jack\tpress, drag and release\tlive cutoff assignment; editor velocity meter lit eight segments").unwrap();
        params
            .lfo_patch
            .remove(crate::lfo::Source::Velocity, crate::lfo::Target::Cutoff);
        go(&mut e, Point { x: 2.0, y: 2.0 });
        save(&mut e, "standalone");

        for (key_name, id) in [
            (art::TempoKey::Typing, "standalone.typing"),
            (art::TempoKey::Midi, "standalone.midi"),
        ] {
            let p = at(&e, art::tempo_key_at(e.renderer.arrangement(), key_name));
            click(&mut e, p);
            assert!(match key_name {
                art::TempoKey::Typing => e.playing.typing,
                art::TempoKey::Midi => e.mapping_on(),
                _ => unreachable!(),
            });
            save(&mut e, id);
            click(&mut e, p);
            assert!(!e.playing.typing && !e.mapping_on());
            writeln!(
                hits,
                "{id}\tcentre click twice\tactivated and deactivated actual editor mode"
            )
            .unwrap();
        }
        let (tx, ty, tw, th) = art::tempo_window(e.renderer.arrangement().plate_at());
        let p = at(&e, (tx + tw / 2.0, ty + th / 2.0));
        let before = params.tempo();
        go(&mut e, p);
        wheel(&mut e, 1.0);
        assert_ne!(params.tempo(), before);
        writeln!(
            hits,
            "standalone.tempo\tcentre scroll\tlive tempo set to {}",
            params.tempo()
        )
        .unwrap();

        let context =
            TestProcessContext::<crate::Ca72>::new(params.clone(), 48_000.0, ProcessMode::Realtime);
        let mut replay_controls = |e: &mut Editing,
                                   place: DrawerPlace,
                                   hits: &mut std::fs::File| {
            let controls = e.renderer.arrangement().controls.clone();
            let bindings = params.param_map();
            for (index, c) in controls
                .iter()
                .enumerate()
                .filter(|(_, c)| c.place == place)
            {
                let (x, y) = c.centre();
                let found = match place {
                    DrawerPlace::Macro => ca72_panel::interact::hit_macro(x, y),
                    DrawerPlace::Lfo => ca72_panel::interact::hit_lfo(e.renderer.layout(), x, y),
                    DrawerPlace::Arp | DrawerPlace::Mpe => {
                        ca72_panel::interact::hit_drawer(place, x, y)
                    }
                    _ => e.hit(x, y),
                };
                if e.off_panel(index) || !e.operable(index) {
                    writeln!(
                        hits,
                        "{}\tcentre\thidden or disabled in this state",
                        c.param
                    )
                    .unwrap();
                    continue;
                }
                assert_eq!(
                    found,
                    Some(Target::Control(index)),
                    "{} source role",
                    c.param
                );
                let p = at(e, (x, y));
                go(e, p);
                let id = if c.param == "filter_mode" {
                    "filter_shape"
                } else {
                    c.param
                };
                let (_, ptr, _) = bindings.iter().find(|(key, _, _)| key == id).unwrap();
                // The active editor owns these pointers through the test runner's Arc.
                let before_value = unsafe { ptr.unmodulated_normalized_value() };
                let [l, t, r, b] = art::bounds(&c.kind);
                let surface = pneumatic_witness::pixels(e, [x + l, y + t, x + r, y + b]);
                let before = window_frame(e).clone_rect(surface).expect(c.param);
                host.take();
                let dy = if e.scene.values[index] > 0.5 {
                    40.0
                } else {
                    -40.0
                };
                let action = match c.kind {
                    Kind::Rocker { .. } | Kind::Key => {
                        click(e, p);
                        "centre click"
                    }
                    Kind::Jack | Kind::Toggle { .. } => {
                        wheel(e, if dy > 0.0 { -1.0 } else { 1.0 });
                        "centre scroll"
                    }
                    _ => {
                        press(e);
                        go(e, below(p, dy));
                        release(e);
                        "centre press and drag"
                    }
                };
                let calls = host.take();
                let changed: Vec<_> = calls
                    .iter()
                    .filter_map(|call| {
                        let Call::Set(param, value) = call else {
                            return None;
                        };
                        let id = bindings.iter().find(|(_, ptr, _)| ptr == param)?.0.as_str();
                        Some((id, *value))
                    })
                    .collect();
                assert!(
                    changed.iter().any(|(actual, _)| *actual == id),
                    "{}: source input addressed a different parameter or did nothing: {calls:?}",
                    c.param
                );
                writeln!(hits, "{}\t{action}\t{changed:?}", c.param).unwrap();
                let (binding, actual) = changed
                    .iter()
                    .rev()
                    .find(|(actual, _)| *actual == id)
                    .unwrap();
                assert!(context.automate(*ptr, *actual));
                let after = window_frame(e).clone_rect(surface).expect(c.param);
                let difference = before
                    .pixels()
                    .iter()
                    .zip(after.pixels())
                    .filter(|(a, b)| a != b)
                    .count();
                writeln!(
                    control_pixels,
                    "{}\t{place:?}\t{binding}\t{before_value}\t{actual}\t{difference}",
                    c.param
                )
                .unwrap();
                assert!(context.automate(*ptr, before_value));
                e.draw();
            }
        };
        replay_controls(&mut e, DrawerPlace::Panel, &mut hits);
        let power = e.renderer.arrangement().power_at();
        assert_eq!(e.hit(power.0, power.1), Some(Target::Power));
        host.take();
        let p = at(&e, power);
        click(&mut e, p);
        assert!(host.take().contains(&Call::Set(params.power.as_ptr(), 0.0)));
        assert!(context.automate(params.power.as_ptr(), 0.0));
        save(&mut e, "power-off");
        assert!(context.automate(params.power.as_ptr(), 1.0));
        save(&mut e, "power-on");
        writeln!(
            hits,
            "power\tcentre click\ttracker received the POWER parameter update"
        )
        .unwrap();
        for (mode, range2, range3) in [
            (crate::params::WaveMode::Continuous, 0.5, 0.5),
            (crate::params::WaveMode::Stepped, 0.0, 0.0),
        ] {
            for p in [
                &params.osc1_shape_mode,
                &params.osc2_shape_mode,
                &params.osc3_shape_mode,
            ] {
                context.automate(p.as_ptr(), p.preview_normalized(mode));
            }
            context.automate(params.osc2_range.as_ptr(), range2);
            context.automate(params.osc3_range.as_ptr(), range3);
            e.draw();
            let title = if mode == crate::params::WaveMode::Continuous {
                "waveform-continuous"
            } else {
                "range-lo"
            };
            save(&mut e, title);
            for (index, control) in e
                .renderer
                .arrangement()
                .controls
                .clone()
                .iter()
                .enumerate()
                .filter(|(_, c)| c.param.ends_with("_shape_mod") || c.param.ends_with("_timed"))
            {
                let (x, y) = control.centre();
                if e.hit(x, y) == Some(Target::Control(index)) {
                    let p = at(&e, (x, y));
                    host.take();
                    click(&mut e, p);
                    let observed = host.take().iter().any(|call| matches!(call, Call::Set(..)));
                    writeln!(
                        hits,
                        "{}\tcontextual press\thost set {observed}",
                        control.param
                    )
                    .unwrap();
                }
            }
        }
        let p = at(
            &e,
            art::tempo_key_at(e.renderer.arrangement(), art::TempoKey::Panic),
        );
        go(&mut e, p);
        press(&mut e);
        assert!(e.panic_held);
        save(&mut e, "standalone-panic-held");
        release(&mut e);
        assert!(!e.panic_held);
        writeln!(
            hits,
            "standalone.panic\tpress and release\tpressed feedback drew and released"
        )
        .unwrap();

        page(&mut e, BarTarget::Global);
        assert_eq!(e.lower_page(), BarTarget::Global);
        writeln!(
            hits,
            "rail.global\tcentre click\tsource GLOBAL page selected"
        )
        .unwrap();
        save(&mut e, "global");
        for bank in Bank::ALL {
            let stem = match bank {
                Bank::Mode => "voice_mode",
                Bank::Stereo => "stereo_mode",
                Bank::Placement => "placement",
                Bank::Auto => "auto_gain",
            };
            for (i, label) in bank.words().iter().enumerate() {
                let (x, y) = bank.tab(i);
                assert_eq!(strip::hit(e.rail, x, y), Some(StripTarget::Tab(bank, i)));
                let (ptr, state) = match bank {
                    Bank::Mode if i == 2 => (params.unison.as_ptr(), 1.0),
                    Bank::Mode => (params.poly.as_ptr(), i as f32),
                    Bank::Stereo => (params.doubled.as_ptr(), i as f32),
                    Bank::Placement => (params.placement.as_ptr(), i as f32),
                    Bank::Auto => (params.auto_gain.as_ptr(), 1.0),
                };
                assert!(context.automate(ptr, 1.0 - state));
                host.take();
                let p = at(&e, (x, y));
                click(&mut e, p);
                let calls = host.take();
                assert!(
                    calls.contains(&Call::Set(ptr, state)),
                    "{bank:?} {label}: {calls:?}"
                );
                assert!(context.automate(ptr, state));
                writeln!(
                    hits,
                    "global.{stem}.{}\tcentre click\tbound host state set to {state}",
                    label.to_lowercase()
                )
                .unwrap();
            }
        }
        assert!(context.automate(params.poly.as_ptr(), 1.0));
        assert!(context.automate(params.doubled.as_ptr(), 1.0));
        e.draw();
        replay_controls(&mut e, DrawerPlace::Strip, &mut hits);
        replay_controls(&mut e, DrawerPlace::Column, &mut hits);
        save(&mut e, "wheels");
        page(&mut e, BarTarget::Keyboard);
        assert!(e.keyboard_shown());
        writeln!(hits, "rail.keys\tcentre click\tkeyboard page visible").unwrap();
        let m = at(
            &e,
            strip::centre(e.rail, StripTarget::Bar(BarTarget::Macro)),
        );
        go(&mut e, m);
        press(&mut e);
        save(&mut e, "rail-held");
        release(&mut e);
        assert!(e.keyboard_shown() && e.macros_show());
        writeln!(
            hits,
            "rail.macro\tcentre press and release\tmacro column replaced wheels"
        )
        .unwrap();
        save(&mut e, "macro");
        replay_controls(&mut e, DrawerPlace::Macro, &mut hits);
        page(&mut e, BarTarget::Macro);
        page(&mut e, BarTarget::Lfo);
        assert!(e.page_shows());
        writeln!(hits, "rail.lfo\tcentre click\tsource LFO page visible").unwrap();
        save(&mut e, "lfo");
        replay_controls(&mut e, DrawerPlace::Lfo, &mut hits);
        let jack = at(&e, ca72_panel::strip::lfo::places(0).jack);
        let destination = at(
            &e,
            e.renderer.arrangement().controls[ca72_panel::controls::index("cutoff").unwrap()]
                .centre(),
        );
        go(&mut e, jack);
        press(&mut e);
        go(&mut e, destination);
        save(&mut e, "modulation-overlay");
        release(&mut e);
        let (x, y, w, h) = ca72_panel::strip::lfo::places(1).scope;
        let p = at(&e, (x + w / 2.0, y + h / 2.0));
        right_click(&mut e, p);
        save(&mut e, "lfo-menu");
        e.learning.close_menu();
        page(&mut e, BarTarget::Mpe);
        assert!(e.expression_shows());
        writeln!(
            hits,
            "rail.exp\tcentre click\tsource expression page visible"
        )
        .unwrap();
        save(&mut e, "exp");
        replay_controls(&mut e, DrawerPlace::Mpe, &mut hits);
        page(&mut e, BarTarget::Keyboard);
        lower_open(&mut e, Rail::Plugin, BarTarget::Arp);
        assert!(e.lower.is_open(Lower::Arp));
        writeln!(hits, "rail.arp\tcentre click\tsource ARP drawer opened").unwrap();
        save(&mut e, "arp");
        replay_controls(&mut e, DrawerPlace::Arp, &mut hits);
        page(&mut e, BarTarget::Arp);
        e.lower.slide = Some((Instant::now() - crate::presets::SLIDE * 2, false));
        e.draw();

        open(&mut e);
        save(&mut e, "presets");
        e.show_midi_list(None);
        params
            .midi_map
            .assign(learnable("cutoff"), crate::learn::Cc { channel: 0, cc: 74 });
        save(&mut e, "midi-list");
        key(&mut e, Key::Escape);
        if !e.browser.open {
            open(&mut e);
        }
        let p = in_drawer(&e, presets_ui::key_centre(PresetKey::SaveAs));
        click(&mut e, p);
        save(&mut e, "preset-edit");
        let (mut e, _, _) = bare_setup(PluginApi::Standalone);
        page(&mut e, BarTarget::Settings);
        assert!(e.learning.menu_open());
        writeln!(
            hits,
            "rail.settings\tcentre click\tsource settings menu opened"
        )
        .unwrap();
        save(&mut e, "settings");
        menu_item(&mut e, "INPUT & TIMBRE…");
        save(&mut e, "settings-submenu");
        e.learning.close_menu();
        let p = at(
            &e,
            e.renderer.arrangement().controls[ca72_panel::controls::index("glide").unwrap()]
                .centre(),
        );
        right_click(&mut e, p);
        save(&mut e, "parameter-menu");
        e.learning.close_menu();
        e.show_release_notes(crate::whats_new::current());
        save(&mut e, "notices");

        let (mut ultra, _, ultra_params) = bare_setup(PluginApi::Standalone);
        let automation = TestProcessContext::<crate::Ca72>::new(
            ultra_params.clone(),
            48_000.0,
            ProcessMode::Realtime,
        );
        for (mode, label) in [
            (QualityMode::Lo, "quality-lo"),
            (QualityMode::Hi, "quality-hi"),
            (QualityMode::Ultra, "quality-ultra"),
        ] {
            assert!(automation.automate(
                ultra_params.quality.as_ptr(),
                ultra_params.quality.preview_normalized(mode)
            ));
            ultra.motion = Motion::at(mode, 0.18);
            ultra.settings.ultra_note_read = true;
            save(&mut ultra, label);
        }
        ultra.settings.ultra_note_read = false;
        ultra.ultra_note = true;
        ultra.show_release_notes(crate::whats_new::current());
        save(&mut ultra, "notice-precedence");
        let p = at(&ultra, (15.0, 28.0));
        click(&mut ultra, p);
        assert!(ultra.ultra_note && !ultra.settings.ultra_note_read);
        ultra.whats_new = None;
        save(&mut ultra, "ultra-notice");
        click(&mut ultra, p);
        assert!(!ultra.ultra_note && ultra.settings.ultra_note_read);
        save(&mut ultra, "ultra-notice-dismissed");
        writeln!(hits,"notices.ultra_notice_dismiss\tpress before and after What's New\tpriority preserved and note read").unwrap();

        let (mut e, _, _) = bare_setup(PluginApi::Standalone);
        crate::standalone_settings::request_open();
        e.draw();
        assert!(e.standalone_dialog.is_some());
        save(&mut e, "standalone-settings");
        let [l, t, r, b] = crate::standalone_dialog::Action::Refresh.bounds();
        let p = at(&e, ((l + r) / 2.0, (t + b) / 2.0));
        click(&mut e, p);
        save(&mut e, "standalone-settings-refresh");
        let [_, t, _, b] = crate::standalone_dialog::row_bounds(8);
        let p = at(
            &e,
            (crate::standalone_dialog::VALUE_X + 50.0, (t + b) / 2.0),
        );
        click(&mut e, p);
        save(&mut e, "standalone-settings-menu");

        let (mut fx, fake) = editing_effects();
        fx.fit(1.0, width, width);
        fake.parameters(0, &["Mix", "Time", "Feedback"]);
        lower_open(&mut fx, Rail::Effects, BarTarget::Fx);
        assert!(fx.lower.is_open(Lower::Fx));
        writeln!(hits, "rail.fx\tcentre click\tsource FX drawer opened").unwrap();
        save(&mut fx, "fx");
        fake.pin(0, 0).expect("assign the review FX Mix pin");
        fx.fx_view.poll(Instant::now() + Duration::from_secs(1));
        fx.draw();
        save(&mut fx, "fx-pins");
        fx.fx_view.open_list(2, false);
        save(&mut fx, "fx-browser");

        let (mut hosted, _, _) = bare_setup(PluginApi::Clap);
        save(&mut hosted, "plugin");
        page(&mut hosted, BarTarget::Panel);
        assert!(!hosted.expanded());
        writeln!(hits, "rail.panel\tcentre click\tsource viewport collapsed").unwrap();
        save(&mut hosted, "compact");
        for _ in 0..3 {
            hosted.draw();
        }
        let t0 = Instant::now();
        let idle_repaints = (0..30).filter(|_| hosted.draw()).count();
        writeln!(
            hits,
            "idle\t30 draw calls\t{idle_repaints} redraws, {:.3} ms",
            t0.elapsed().as_secs_f64() * 1e3
        )
        .unwrap();
        assert_eq!(idle_repaints, 0);
        let (x, y) = hosted.renderer.arrangement().controls
            [ca72_panel::controls::index("cutoff").unwrap()]
        .centre();
        let p = at(&hosted, (x, y));
        go(&mut hosted, p);
        press(&mut hosted);
        let start = Instant::now();
        let mut paints = 0;
        let mut pixels = 0i64;
        for i in 1..=30 {
            go(&mut hosted, below(p, -f64::from(i) * 0.6));
            if hosted.draw() {
                paints += 1;
                if let Some(damage) = &hosted.damage {
                    pixels += damage
                        .iter()
                        .map(|[l, t, r, b]| i64::from(r - l) * i64::from(b - t))
                        .sum::<i64>();
                }
            }
        }
        writeln!(
            hits,
            "cutoff\t30 live drag frames\t{paints} redraws, {pixels} damaged pixels, {:.3} ms",
            start.elapsed().as_secs_f64() * 1e3
        )
        .unwrap();
        release(&mut hosted);
        hosted.draw();
        assert!(paints > 0 && pixels > 0);
        let mut whole = None;
        compose(
            &mut whole,
            &hosted.renderer,
            hosted.strip.frame(),
            None,
            None,
            (None, None, &hosted.modulation),
            None,
            false,
            (width, hosted.physical_height()),
        );
        assert_eq!(
            hosted.composed, whole,
            "dirty preview matches a fresh, whole compact frame"
        );
    }
    let _ = host_runtime.shutdown();
}
