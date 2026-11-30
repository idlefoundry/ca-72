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
        go(&mut e, Point { x: 2.0, y: 2.0 });
        save(&mut e, "standalone");

        let replay_controls = |e: &mut Editing, place: DrawerPlace, hits: &mut std::fs::File| {
            let controls = e.renderer.arrangement().controls.clone();
            let bindings = params.param_map();
            for (index, c) in controls
                .iter()
                .enumerate()
                .filter(|(_, c)| c.place == place)
            {
                let (x, y) = c.centre();
                if place == DrawerPlace::Panel && e.hit(x, y) != Some(Target::Control(index)) {
                    writeln!(
                        hits,
                        "{}\tcentre\thidden or disabled in this state",
                        c.param
                    )
                    .unwrap();
                    continue;
                }
                let p = at(e, (x, y));
                go(e, p);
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
                writeln!(hits, "{}\t{action}\t{changed:?}", c.param).unwrap();
            }
        };
        replay_controls(&mut e, DrawerPlace::Panel, &mut hits);
        let context =
            TestProcessContext::<crate::Ca72>::new(params.clone(), 48_000.0, ProcessMode::Realtime);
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

        page(&mut e, BarTarget::Global);
        save(&mut e, "global");
        replay_controls(&mut e, DrawerPlace::Strip, &mut hits);
        replay_controls(&mut e, DrawerPlace::Column, &mut hits);
        save(&mut e, "wheels");
        page(&mut e, BarTarget::Keyboard);
        let m = at(
            &e,
            strip::centre(e.rail, StripTarget::Bar(BarTarget::Macro)),
        );
        go(&mut e, m);
        press(&mut e);
        save(&mut e, "rail-held");
        release(&mut e);
        assert!(e.keyboard_shown() && e.macros_show());
        save(&mut e, "macro");
        replay_controls(&mut e, DrawerPlace::Macro, &mut hits);
        page(&mut e, BarTarget::Macro);
        page(&mut e, BarTarget::Lfo);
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
        save(&mut e, "exp");
        replay_controls(&mut e, DrawerPlace::Mpe, &mut hits);
        page(&mut e, BarTarget::Keyboard);
        lower_open(&mut e, Rail::Plugin, BarTarget::Arp);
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
