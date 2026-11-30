include!("native_menu_replay.rs");
include!("native_drawer_replay.rs");
include!("native_context_replay.rs");

/// Replay source-dispatched controls and capture the same renderer used by the preview window.
#[test]
#[ignore = "writes Streamline Broadcast native review frames"]
fn native_preview_replay() {
    use crate::fx_view::Effects;
    use nih_plug::context::process::TestProcessContext;
    use std::io::Write;

    let root =
        std::path::PathBuf::from(std::env::var_os("CA72_NATIVE_REVIEW").expect("review output"));
    let dir = tempfile::tempdir().unwrap();
    let library_path = dir.path().join("presets");
    let library = Library::at(library_path.clone());
    library
        .save(
            "Evening Bass",
            vec![("cutoff".into(), 3.0)],
            Some(vec!["bass".into()]),
        )
        .unwrap();
    library
        .save(
            "Broadcast Keys",
            vec![("cutoff".into(), 5.0)],
            Some(vec!["keys".into()]),
        )
        .unwrap();
    let mut host_runtime = plugin_kit_standalone::spawn(
        Box::new(NoAudio),
        None,
        plugin_kit_standalone::AppOptions {
            app_id: "ca72-native-review".into(),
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
        typed(&mut e, "Evening Bass");
        let row = row_of(&e, "Evening Bass");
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
        for (id, (x, y, r)) in art::passive_left_jacks() {
            use resvg::tiny_skia::IntRect;

            let inside = at(&e, (x - r, y - r));
            let outside = at(&e, (x + r, y + r));
            let roi = IntRect::from_ltrb(
                inside.x.ceil() as i32,
                inside.y.ceil() as i32,
                outside.x.floor() as i32,
                outside.y.floor() as i32,
            )
            .expect("visible passive socket");
            let p = at(&e, (x, y));
            go(&mut e, p);
            let before = window_frame(&mut e).clone_rect(roi).unwrap();
            assert!(e.hit(x, y).is_none(), "{id} must not hit live hardware");
            assert!(!ca72_panel::strip::velocity::hit_jack(x, y));
            host.take();
            press(&mut e);
            assert!(!e.learning.menu_open());
            assert!(e.modulating.patching.is_none());
            let held = window_frame(&mut e).clone_rect(roi).unwrap();
            release(&mut e);
            let after = window_frame(&mut e).clone_rect(roi).unwrap();
            assert_eq!(before.data(), held.data(), "{id} cannot look pressed");
            assert_eq!(
                before.data(),
                after.data(),
                "{id} cannot change after press"
            );
            assert!(
                host.take().is_empty(),
                "{id} unexpectedly wrote a host parameter"
            );
            before
                .save_png(path.join(format!("{id}-inactive.png")))
                .unwrap();
            writeln!(hits, "{id}\tvalidated read-only centre\tno active hit, cord, menu, visual change, or host gesture").unwrap();
        }
        for (target, id) in [
            (BarTarget::Star, "star"),
            (BarTarget::Prev, "prev"),
            (BarTarget::Next, "next"),
        ] {
            let centre = strip::centre(e.rail, StripTarget::Bar(target));
            assert_eq!(e.on_rail(centre), Some(target));
            let before = (e.browser.bar.favorite, e.browser.bar.name.clone());
            let p = at(&e, centre);
            click(&mut e, p);
            e.draw();
            let after = (e.browser.bar.favorite, e.browser.bar.name.clone());
            if after != before {
                writeln!(
                    hits,
                    "rail.{id}\tvalidated pointer\t{before:?} -> {after:?}"
                )
                .unwrap();
            }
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
        go(&mut e, Point { x: 2.0, y: 2.0 });
        save(&mut e, "standalone");
        for &(x, _, _, target) in &keyboard::OCTAVE_BUTTONS {
            let y = keyboard::HEADER;
            let before = e.playing.root;
            assert_eq!(keyboard::hit(before, x, y), Some(target));
            let point = at(&e, (x, y));
            click(&mut e, point);
            let id = if target == keyboard::Target::Up {
                "octave_up"
            } else {
                "octave_down"
            };
            assert_ne!(e.playing.root, before, "{id}");
            writeln!(
                hits,
                "{id}\tvalidated pointer\troot {before} -> {}",
                e.playing.root
            )
            .unwrap();
        }
        let (x, y, w, h) = keyboard::RANGE_WINDOW;
        let centre = (x + w / 2.0, y + h / 2.0);
        assert_eq!(
            keyboard::hit(e.playing.root, centre.0, centre.1),
            Some(keyboard::Target::Back)
        );
        let root = e.playing.root;
        let p = at(&e, centre);
        click(&mut e, p);
        assert_eq!(e.playing.root, root);
        assert!(!e.playing.dragging());
        writeln!(
            hits,
            "keyboard_range\tvalidated read-only centre\troot and key state unchanged"
        )
        .unwrap();

        let (x, y, w, h) = art::tempo_window(e.renderer.arrangement().plate_at());
        let p = at(&e, (x + w / 2.0, y + h / 2.0));
        let before = params.tempo();
        go(&mut e, p);
        wheel(&mut e, 1.0);
        assert_eq!(params.tempo(), before + 1.0);
        save(&mut e, "standalone-tempo-adjusted");
        wheel(&mut e, -1.0);
        assert_eq!(params.tempo(), before);
        writeln!(
            hits,
            "standalone.tempo\tvalidated pointer\tactual tempo increased one BPM and restored"
        )
        .unwrap();

        let arrangement = e.renderer.arrangement();
        let power = arrangement.power_at();
        let phones = arrangement
            .phones
            .map(|(x, y, _)| (x, y + art::TOP))
            .unwrap();
        let readonly = [
            ("phones", phones),
            (
                "power_lamp",
                (arrangement.lamp.0, arrangement.lamp.1 + art::TOP),
            ),
            (
                "overload",
                (arrangement.overload.0, arrangement.overload.1 + art::TOP),
            ),
        ];
        for (id, (x, y)) in readonly {
            assert!(e.hit(x, y).is_none(), "{id} has no active target");
            let p = at(&e, (x, y));
            host.take();
            click(&mut e, p);
            assert!(host.take().is_empty());
            writeln!(
                hits,
                "{id}\tvalidated read-only centre\tno active target or host gesture"
            )
            .unwrap();
        }
        assert_eq!(e.hit(power.0, power.1), Some(Target::Power));
        let p = at(&e, power);
        host.take();
        click(&mut e, p);
        let calls = host.take();
        assert!(
            calls
                .iter()
                .any(|call| matches!(call,Call::Set(ptr,_) if *ptr==params.power.as_ptr()))
        );
        save(&mut e, "power-switched");
        click(&mut e, p);
        writeln!(
            hits,
            "power\tvalidated pointer\treal power parameter gesture"
        )
        .unwrap();

        let p = at(
            &e,
            art::tempo_key_at(e.renderer.arrangement(), art::TempoKey::Typing),
        );
        let before = e.playing.typing;
        click(&mut e, p);
        assert_ne!(e.playing.typing, before);
        save(&mut e, "standalone-typing-selected");
        click(&mut e, p);
        assert_eq!(e.playing.typing, before);
        writeln!(
            hits,
            "standalone.typing\tvalidated pointer\ttyping toggled and restored"
        )
        .unwrap();
        let midi = at(
            &e,
            art::tempo_key_at(e.renderer.arrangement(), art::TempoKey::Midi),
        );
        click(&mut e, midi);
        assert!(e.mapping_on());
        save(&mut e, "standalone-midi-selected");
        click(&mut e, midi);
        assert!(!e.mapping_on());
        writeln!(
            hits,
            "standalone.midi\tclick twice\tmapping switched on and off"
        )
        .unwrap();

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
                let resolved = e.hit(x, y);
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
                writeln!(hits, "{}\tcentre resolution\t{resolved:?}", c.param).unwrap();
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
        writeln!(
            hits,
            "standalone.panic\tpress and release\tpanic held and restored"
        )
        .unwrap();

        page(&mut e, BarTarget::Global);
        assert_eq!(e.lower_page(), BarTarget::Global);
        writeln!(hits, "rail.global\tvalidated pointer\tGLOBAL selected").unwrap();
        go(&mut e, Point { x: 1.0, y: 1.0 });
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
                let point = at(&e, (x, y));
                host.take();
                click(&mut e, point);
                let calls = host.take();
                writeln!(
                    hits,
                    "global.{stem}.{}\tvalidated pointer\t{:?}; {calls:?}",
                    label.to_lowercase(),
                    StripTarget::Tab(bank, i)
                )
                .unwrap();
            }
        }
        context.automate(params.poly.as_ptr(), 1.0);
        context.automate(params.unison.as_ptr(), 0.0);
        context.automate(params.doubled.as_ptr(), 1.0);
        e.draw();
        for readout in Readout::ALL {
            let (x, y) = readout.at();
            let point = at(&e, (x, y));
            let id = format!("global.{readout:?}").to_lowercase();
            if readout.typed() {
                assert!(
                    matches!(strip::hit(e.rail,x,y),Some(StripTarget::Readout(r)|StripTarget::Switch(r)) if r==readout)
                );
                click(&mut e, point);
                click(&mut e, point);
                if matches!(e.typing,Some((Typed::Strip(r),_)) if r==readout) {
                    assert!(keyed(&mut e, Key::Escape));
                    writeln!(
                        hits,
                        "{id}\tvalidated pointer\ttyped entry opened and escaped"
                    )
                    .unwrap();
                } else {
                    writeln!(hits, "{id}\tguarded pointer\tno typing in the current mode").unwrap();
                }
            } else {
                host.take();
                click(&mut e, point);
                assert!(host.take().is_empty());
                writeln!(hits, "{id}\tvalidated read-only centre\tno host gesture").unwrap();
            }
        }
        replay_controls(&mut e, DrawerPlace::Strip, &mut hits);
        replay_controls(&mut e, DrawerPlace::Column, &mut hits);
        save(&mut e, "wheels");
        let jack = ca72_panel::strip::velocity::jack_at();
        let from = at(&e, jack);
        let cutoff = e.renderer.arrangement().controls
            [ca72_panel::controls::index("cutoff").unwrap()]
        .centre();
        let to = at(&e, cutoff);
        assert!(ca72_panel::strip::velocity::hit_jack(jack.0, jack.1));
        e.meters.publish_velocity(Some(1.0));
        e.draw();
        assert_eq!(
            e.scene.velocity_lit, 0,
            "source meter stays off before routing"
        );
        let dark = window_frame(&mut e).clone();
        go(&mut e, from);
        press(&mut e);
        go(&mut e, to);
        e.draw();
        assert_eq!(e.mod_scene.cord.as_ref().map(|c| c.from), Some(jack));
        save(&mut e, "velocity-dragging");
        release(&mut e);
        assert_eq!(
            params
                .lfo_patch
                .depth(crate::lfo::Source::Velocity, crate::lfo::Target::Cutoff),
            Some(0.25)
        );
        writeln!(hits,"velocity_jack\tvalidated pointer\tvisible cord and committed source route at depth 0.25").unwrap();
        go(&mut e, Point { x: 1.0, y: 1.0 });
        save(&mut e, "velocity-meter-lit");
        assert_eq!(e.scene.velocity_lit, ca72_panel::strip::velocity::LAMPS);
        for (n, (x, y, w, h)) in ca72_panel::strip::velocity::lamp_windows().enumerate() {
            let centre = (x + w / 2.0, y + h / 2.0);
            assert!(!ca72_panel::strip::velocity::hit_jack(centre.0, centre.1));
            let p = at(&e, centre);
            let (px, py) = (p.x.round() as u32, p.y.round() as u32);
            assert_ne!(
                e.composed.as_ref().unwrap().pixel(px, py),
                dark.pixel(px, py),
                "meter lamp {}",
                n + 1
            );
            host.take();
            click(&mut e, p);
            assert!(host.take().is_empty());
            writeln!(hits,"velocity_lamp.{}\tvalidated read-only centre\tnative pixel lights from velocity and ignores press",n+1).unwrap();
        }
        params
            .lfo_patch
            .remove(crate::lfo::Source::Velocity, crate::lfo::Target::Cutoff);
        page(&mut e, BarTarget::Keyboard);
        assert!(e.keyboard_shown());
        writeln!(hits, "rail.keys\tvalidated pointer\tkeyboard selected").unwrap();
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
            "rail.macro\tvalidated pointer\tMACRO selected over keyboard"
        )
        .unwrap();
        save(&mut e, "macro");
        replay_controls(&mut e, DrawerPlace::Macro, &mut hits);
        for n in 0..ca72_panel::strip::macros::MACROS {
            use ca72_panel::strip::macros::{MacroTarget, hit, jack_at, name_at};
            let (x, y, w, h) = name_at(n);
            let centre = (x + w / 2.0, y + h / 2.0);
            assert_eq!(hit(centre.0, centre.1), Some(MacroTarget::Name(n)));
            let p = at(&e, centre);
            click(&mut e, p);
            click(&mut e, p);
            assert_eq!(e.macro_view.typing.as_ref().map(|(n, _)| *n), Some(n));
            assert!(keyed(&mut e, Key::Escape));
            assert!(e.macro_view.typing.is_none());
            writeln!(
                hits,
                "macro{}.name\tvalidated pointer\tname entered and escaped",
                n + 1
            )
            .unwrap();

            let from = jack_at(n);
            assert_eq!(hit(from.0, from.1), Some(MacroTarget::Jack(n)));
            let p = at(&e, from);
            let to = at(
                &e,
                e.renderer.arrangement().controls[ca72_panel::controls::index("cutoff").unwrap()]
                    .centre(),
            );
            go(&mut e, p);
            press(&mut e);
            go(&mut e, to);
            e.draw();
            assert_eq!(e.mod_scene.cord.as_ref().map(|c| c.from), Some(from));
            if n == 4 || n == 5 {
                save(&mut e, &format!("macro{}-jack-drag", n + 1));
            }
            release(&mut e);
            assert_eq!(
                params
                    .lfo_patch
                    .depth(crate::lfo::Source::Macro(n), crate::lfo::Target::Cutoff),
                Some(0.25)
            );
            writeln!(
                hits,
                "macro{}.jack\tvalidated pointer\tregistered cord and assignment at depth 0.25",
                n + 1
            )
            .unwrap();
        }
        page(&mut e, BarTarget::Macro);
        page(&mut e, BarTarget::Lfo);
        assert!(e.page_shows());
        writeln!(hits, "rail.lfo\tvalidated pointer\tLFO page visible").unwrap();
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
        save(&mut e, "modulation-routed");
        let (x, y, w, h) = ca72_panel::strip::lfo::places(1).scope;
        let p = at(&e, (x + w / 2.0, y + h / 2.0));
        right_click(&mut e, p);
        save(&mut e, "lfo-menu");
        e.learning.close_menu();
        page(&mut e, BarTarget::Mpe);
        assert_eq!(e.lower_page(), BarTarget::Mpe);
        writeln!(hits, "rail.exp\tvalidated pointer\tExpression selected").unwrap();
        save(&mut e, "exp");
        for (i, name) in mpe_ui::KNOB_PARAMS.iter().enumerate() {
            let target = MpeTarget::Readout(i);
            let (x, y) = mpe_ui::centre(target);
            assert_eq!(mpe_ui::hit(x, y), Some(target));
            let p = at(&e, (x, y));
            click(&mut e, p);
            click(&mut e, p);
            if matches!(e.typing,Some((Typed::Mpe(j),_)) if j==i) {
                assert!(keyed(&mut e, Key::Escape));
                writeln!(
                    hits,
                    "{name}.readout\tvalidated pointer\tMPE field opened and escaped"
                )
                .unwrap();
            }
        }
        replay_controls(&mut e, DrawerPlace::Mpe, &mut hits);
        page(&mut e, BarTarget::Keyboard);
        lower_open(&mut e, Rail::Plugin, BarTarget::Arp);
        assert!(e.lower.is_open(Lower::Arp));
        writeln!(hits, "rail.arp\tvalidated pointer\tARP drawer open").unwrap();
        save(&mut e, "arp");
        for bank in arp_ui::ArpBank::ALL {
            for (i, label) in bank.words().iter().enumerate() {
                let target = ArpTarget::Tab(bank, i);
                let (x, y) = arp_ui::centre(target);
                assert_eq!(arp_ui::hit(x, y), Some(target));
                let p = at(&e, (x, y));
                host.take();
                click(&mut e, p);
                let calls = host.take();
                writeln!(
                    hits,
                    "arp.{}\tvalidated pointer\t{target:?}, {calls:?}",
                    label.to_lowercase().replace('/', "_")
                )
                .unwrap();
            }
        }
        for (i, name) in arp_ui::KNOB_PARAMS.iter().enumerate() {
            let target = ArpTarget::Readout(i);
            let (x, y) = arp_ui::centre(target);
            assert_eq!(arp_ui::hit(x, y), Some(target));
            let p = at(&e, (x, y));
            click(&mut e, p);
            click(&mut e, p);
            if matches!(e.typing,Some((Typed::Arp(j),_)) if j==i) {
                assert!(keyed(&mut e, Key::Escape));
                writeln!(
                    hits,
                    "{name}.readout\tvalidated pointer\tARP field opened and escaped"
                )
                .unwrap();
            }
        }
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
        let (mut drawer, _, _) = bare_setup(PluginApi::Standalone);
        native_drawer_replay(&mut drawer, &path, &mut hits);
        let (mut e, _, _) = bare_setup(PluginApi::Standalone);
        page(&mut e, BarTarget::Settings);
        assert!(e.learning.menu_open());
        writeln!(
            hits,
            "rail.settings\tvalidated pointer\tSET opened the source menu"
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
        let mut compact_bar = ultra.browser.bar.clone();
        compact_bar.panel = false;
        ultra.browser.bar = compact_bar;
        ultra.params.editor_expanded.store(false, Ordering::Relaxed);
        ultra.draw();
        save(&mut ultra, "ultra-notice-compact");
        ultra.browser.bar.panel = true;
        ultra.params.editor_expanded.store(true, Ordering::Relaxed);
        click(&mut ultra, p);
        assert!(!ultra.ultra_note && ultra.settings.ultra_note_read);
        save(&mut ultra, "ultra-notice-dismissed");
        writeln!(hits,"notices.ultra_first_use_dismiss\tpress before and after What's New\tpriority preserved and note read").unwrap();

        let (mut e, _, _) = bare_setup(PluginApi::Standalone);
        crate::standalone_settings::request_open();
        e.draw();
        assert!(e.standalone_dialog.is_some());
        save(&mut e, "standalone-settings");
        let dialog_dir = path.join("dialog-rows");
        let mut dialog_evidence = ContextEvidence::new(&dialog_dir);
        let crop =
            |proof: &mut ContextEvidence<'_>, e: &mut Editing, id: &str, [l, t, r, b]: [f64; 4]| {
                proof.image(
                    e,
                    &format!("standalone_settings.{id}"),
                    [l, t, r - l, b - t],
                );
            };
        for (index, (id, _)) in crate::standalone_dialog::ROWS.iter().enumerate() {
            let [l, t, r, b] = crate::standalone_dialog::row_bounds(index);
            let x = (crate::standalone_dialog::VALUE_X + r) / 2.0;
            let p = at(&e, (x, (t + b) / 2.0));
            assert_eq!(
                crate::standalone_dialog::row_at(x, (t + b) / 2.0),
                Some((index, true))
            );
            click(&mut e, p);
            let (focus, open) = e.standalone_dialog.as_ref().unwrap().replay_focus();
            assert_eq!(focus, index, "{id} receives its real pointer focus");
            if open.is_none() {
                crop(
                    &mut dialog_evidence,
                    &mut e,
                    id,
                    [l + 35.0, t, r - 35.0, b - 12.0],
                );
            }

            writeln!(hits,"standalone_settings.{id}\tvalue hit {l:.1},{t:.1},{r:.1},{b:.1}\tfocus {focus}, chooser {}",open.is_some()).unwrap();
            if open.is_some() {
                // A pointer outside a chooser closes it without acting on the underlying row.
                let p = at(&e, (22.0, 33.0));
                click(&mut e, p);
                assert!(
                    e.standalone_dialog
                        .as_ref()
                        .unwrap()
                        .replay_focus()
                        .1
                        .is_none()
                );
                crop(
                    &mut dialog_evidence,
                    &mut e,
                    id,
                    [l + 35.0, t, r - 35.0, b - 12.0],
                );
            }
        }
        let [l, t, r, b] = crate::standalone_dialog::Action::Refresh.bounds();
        let p = at(&e, ((l + r) / 2.0, (t + b) / 2.0));
        crop(&mut dialog_evidence, &mut e, "refresh", [l, t, r, b]);
        click(&mut e, p);
        save(&mut e, "standalone-settings-refresh");
        writeln!(hits,"standalone_settings.refresh\tclick footer centre\tdevice request and dialog remains open").unwrap();
        let [_, t, _, b] = crate::standalone_dialog::row_bounds(8);
        let p = at(
            &e,
            (crate::standalone_dialog::VALUE_X + 50.0, (t + b) / 2.0),
        );
        click(&mut e, p);
        save(&mut e, "standalone-settings-menu");
        for (previous, label) in [(false, "next"), (true, "previous")] {
            let (_, before, menu) = e
                .standalone_dialog
                .as_ref()
                .unwrap()
                .replay_focus()
                .1
                .expect("tempo chooser");
            let [l, t, r, b] = menu.page(previous);
            crop(
                &mut dialog_evidence,
                &mut e,
                &format!("menu_{label}"),
                [l, t, r, b],
            );
            let p = at(&e, ((l + r) / 2.0, (t + b) / 2.0));
            click(&mut e, p);
            let (_, after, _) = e
                .standalone_dialog
                .as_ref()
                .unwrap()
                .replay_focus()
                .1
                .expect("paged chooser");
            assert!(
                if previous {
                    after < before
                } else {
                    after > before
                },
                "{label} pages the real chooser"
            );
            save(&mut e, &format!("standalone-settings-page-{label}"));
            writeln!(hits,"standalone_settings.menu_{label}\tclick chooser footer\thighlight {before} -> {after}").unwrap();
        }
        let (_, _, menu) = e
            .standalone_dialog
            .as_ref()
            .unwrap()
            .replay_focus()
            .1
            .expect("tempo chooser");
        let [l, t, r, b] = menu.choice(0);
        crop(&mut dialog_evidence, &mut e, "menu_choice", [l, t, r, b]);
        let p = at(&e, ((l + r) / 2.0, (t + b) / 2.0));
        click(&mut e, p);
        assert!(
            e.standalone_dialog
                .as_ref()
                .unwrap()
                .replay_focus()
                .1
                .is_none()
        );
        writeln!(hits,"standalone_settings.menu_choice\tvalidated pointer\tfirst visible tempo choice closed chooser").unwrap();
        let [l, t, r, b] = crate::standalone_dialog::Action::Cancel.bounds();
        crop(&mut dialog_evidence, &mut e, "cancel", [l, t, r, b]);
        let p = at(&e, ((l + r) / 2.0, (t + b) / 2.0));
        click(&mut e, p);
        assert!(!e.standalone_dialog_open());
        writeln!(
            hits,
            "standalone_settings.cancel\tclick the footer\tdialog closed"
        )
        .unwrap();

        crate::standalone_settings::request_open();
        e.draw();
        let layout = crate::standalone_dialog::Action::ApplyDone;
        let [l, t, r, b] = layout.bounds();
        let (x, y) = ((l + r) / 2.0, (t + b) / 2.0);
        assert_eq!(crate::standalone_dialog::Action::at(x, y), Some(layout));
        crop(&mut dialog_evidence, &mut e, "apply_done", [l, t, r, b]);
        let p = at(&e, (x, y));
        click(&mut e, p);
        assert!(!e.standalone_dialog_open(), "DONE closes the clean dialog");
        writeln!(
            hits,
            "standalone_settings.apply_done\tvalidated pointer\tDONE closed clean source dialog"
        )
        .unwrap();

        crate::standalone_settings::request_open();
        e.draw();
        let initial = e.standalone_dialog.as_ref().unwrap().replay_focus();
        for (id, y) in [
            ("audio_backend", crate::standalone_dialog::Y + 143.0),
            ("status", crate::standalone_dialog::STATUS_Y - 9.0),
            ("error", crate::standalone_dialog::STATUS_Y + 58.0),
        ] {
            let x = crate::standalone_dialog::X + 90.0;
            crop(
                &mut dialog_evidence,
                &mut e,
                id,
                [x - 35.0, y - 24.0, x + 1800.0, y + 17.0],
            );
            assert!(crate::standalone_dialog::row_at(x, y).is_none());
            assert!(crate::standalone_dialog::Action::at(x, y).is_none());
            let p = at(&e, (x, y));
            click(&mut e, p);
            assert_eq!(
                e.standalone_dialog.as_ref().unwrap().replay_focus().0,
                initial.0
            );
            assert!(
                e.standalone_dialog
                    .as_ref()
                    .unwrap()
                    .replay_focus()
                    .1
                    .is_none()
            );
            writeln!(hits,"standalone_settings.{id}\tvalidated read-only centre\tdisplay press left source focus unchanged").unwrap();
        }

        let (mut fx, fake) = editing_effects();
        fx.fit(1.0, width, width);
        fake.parameters(0, &["Mix", "Time", "Feedback"]);
        lower_open(&mut fx, Rail::Effects, BarTarget::Fx);
        assert!(fx.lower.is_open(Lower::Fx));
        writeln!(hits, "rail.fx\tvalidated pointer\tFX drawer open").unwrap();
        save(&mut fx, "fx");
        fake.pin(0, 0).expect("assign the review FX Mix pin");
        fx.fx_view.poll(Instant::now() + Duration::from_secs(1));
        fx.draw();
        save(&mut fx, "fx-pins");
        fx.fx_view.open_list(2, false);
        save(&mut fx, "fx-browser");

        use ca72_panel::strip::fx::FxTarget;
        for order in fx_ui::FxOrder::ALL {
            let list = fx.fx_scene.list.clone().expect("catalogue open");
            let (x, y, w, h) = fx_ui::list_rect(&list);
            let points = (0..h as usize)
                .step_by(4)
                .flat_map(|dy| {
                    (0..w as usize)
                        .step_by(4)
                        .map(move |dx| (x + dx as f64, y + dy as f64))
                })
                .filter(|&(x, y)| fx_ui::list_hit(&list, x, y) == Some(FxTarget::Order(order)));
            let (mut left, mut top, mut right, mut bottom) =
                (f64::INFINITY, f64::INFINITY, 0.0_f64, 0.0_f64);
            for (px, py) in points {
                left = left.min(px);
                top = top.min(py);
                right = right.max(px);
                bottom = bottom.max(py);
            }
            assert!(left < right && top < bottom);
            let centre = ((left + right) / 2.0, (top + bottom) / 2.0);
            let p = at(&fx, centre);
            click(&mut fx, p);
            fx.draw();
            assert_eq!(
                fx.fx_scene.list.as_ref().map(|list| list.order),
                Some(order)
            );
            writeln!(
                hits,
                "fx.order.{}\tvalidated pointer\tselected sort order {order:?}",
                format!("{order:?}").to_lowercase()
            )
            .unwrap();
        }
        assert!(keyed(&mut fx, Key::Character("D".into())));
        fx.draw();
        assert_eq!(
            fx.fx_scene
                .list
                .as_ref()
                .map(|list| list.query.text.as_str()),
            Some("D")
        );
        save(&mut fx, "fx-browser-search");
        writeln!(
            hits,
            "fx_browser.search\tvalidated pointer\tsource find field accepted D and refiltered"
        )
        .unwrap();
        let (mut pins, _, _) = bare_setup(PluginApi::Standalone);
        let catalog = crate::fx_view::fake::Fake::with(
            &["Tape Delay", "Plate Reverb", "Chorus", "Equalizer"],
            &["Tape Delay", "Plate Reverb", "Chorus", "Equalizer"],
        );
        for slot in 0..4 {
            catalog.parameters(slot, &["Mix", "Time", "Feedback", "Color"]);
            for pin in 0..4 {
                assert!(catalog.pin(slot, (slot * 100 + pin) as u32).is_ok());
            }
        }
        pins.use_effects(FxView::new(Some(catalog.clone())));
        lower_open(&mut pins, Rail::Effects, BarTarget::Fx);
        pins.fx_view.poll(Instant::now() + Duration::from_secs(1));
        pins.draw();
        assert_eq!(pins.fx_scene.occupied, 4);
        save(&mut pins, "fx-pins-all-assigned");
        catalog.take();
        for slot in 0..4 {
            for pin in 0..4 {
                let id = format!("fx.slot{}.pin{}", slot + 1, pin + 1);
                let (x, y) = fx_ui::pin_at(slot, pin);
                assert_eq!(pins.fx_scene.hit(x, y), Some(FxTarget::Pin(slot, pin)));
                let target = pins.fx_pin_hit((x, y)).expect("live native pin");
                let before = catalog
                    .pins()
                    .unwrap()
                    .into_iter()
                    .find(|p| p.target == target)
                    .unwrap()
                    .value;
                let p = at(&pins, (x, y));
                go(&mut pins, p);
                press(&mut pins);
                go(&mut pins, below(p, -20.0));
                release(&mut pins);
                let after = catalog
                    .pins()
                    .unwrap()
                    .into_iter()
                    .find(|p| p.target == target)
                    .unwrap()
                    .value;
                assert_ne!(before, after, "{id} changes its backend value");
                writeln!(
                    hits,
                    "{id}\tvalidated pointer\tbackend target {target}: {before} -> {after}"
                )
                .unwrap();

                let (x, y, w, h) = fx_ui::pin_screen(slot, pin);
                for (centre, target, suffix) in [
                    (
                        (x + (w - 34.0) / 2.0, y + h / 2.0),
                        FxTarget::Field(slot, pin),
                        "value",
                    ),
                    (
                        (x + w - 17.0, y + h / 2.0),
                        FxTarget::Arrow(slot, pin),
                        "menu",
                    ),
                ] {
                    assert_eq!(pins.fx_scene.hit(centre.0, centre.1), Some(target));
                    let p = at(&pins, centre);
                    click(&mut pins, p);
                    assert!(
                        pins.fx_view.list_open(),
                        "{id}.{suffix} opens its source parameter picker"
                    );
                    writeln!(
                        hits,
                        "{id}.{suffix}\tvalidated pointer\tparameter picker opened for {target:?}"
                    )
                    .unwrap();
                    pins.fx_view.close_list();
                    pins.draw();
                }
            }
        }

        let lock = fx_ui::lock_tab();
        assert_eq!(pins.fx_scene.hit(lock.0, lock.1), Some(FxTarget::Lock));
        let p = at(&pins, lock);
        click(&mut pins, p);
        pins.draw();
        assert!(pins.fx_scene.locked);
        writeln!(
            hits,
            "fx.lock\tvalidated pointer\tchain locked in the preview backend"
        )
        .unwrap();
        click(&mut pins, p);
        catalog.take();
        for slot in 0..4 {
            for (target, suffix) in [(FxTarget::Name(slot), "name"), (FxTarget::Tab(slot), "on")] {
                let (x, y) = fx_ui::centre(target);
                assert_eq!(pins.fx_scene.hit(x, y), Some(target));
                let p = at(&pins, (x, y));
                click(&mut pins, p);
                let calls = effects_done(&mut pins, &catalog, 1);
                assert!(
                    calls.iter().any(|call| call.contains(&format!(" {slot}"))),
                    "{target:?}: {calls:?}"
                );
                writeln!(
                    hits,
                    "fx.slot{}.{suffix}\tvalidated pointer\t{target:?}, {calls:?}",
                    slot + 1
                )
                .unwrap();
            }
        }

        let (mut hosted, _, _) = bare_setup(PluginApi::Clap);
        save(&mut hosted, "plugin");
        page(&mut hosted, BarTarget::Panel);
        assert!(!hosted.expanded());
        writeln!(
            hits,
            "rail.panel\tvalidated pointer\tactive viewport collapsed"
        )
        .unwrap();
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

        let directory = path.join("menu-rows");
        std::fs::create_dir_all(&directory).unwrap();
        let mut receipts = std::fs::File::create(path.join("menu-rows.tsv")).unwrap();
        writeln!(
            receipts,
            "id\tcontext\tlabel\tenabled\tleft\ttop\tright\tbottom\tchanged_pixels\tdispatch\tasset"
        )
        .unwrap();
        let (mut menus, _, menu_params) = bare_setup(PluginApi::Standalone);
        let open_settings = |e: &mut Editing| page(e, BarTarget::Settings);
        open_settings(&mut menus);
        native_menu_witness(&mut menus, &directory, &mut receipts, "root-settings");
        for (item, context) in [
            (Item::SizeMenu, "window-size"),
            (Item::MpeMenu, "input-timbre"),
            (Item::WheelMenu(None), "wheel-source"),
        ] {
            open_settings(&mut menus);
            replay_menu_at(&mut menus, |candidate| candidate == item);
            native_menu_witness(&mut menus, &directory, &mut receipts, context);
        }
        open_settings(&mut menus);
        replay_menu_at(&mut menus, |item| item == Item::WheelMenu(None));
        replay_menu_at(&mut menus, |item| item == Item::WheelMenu(Some(128)));
        native_menu_witness(&mut menus, &directory, &mut receipts, "wheel-cc-groups");
        open_settings(&mut menus);
        replay_menu_at(&mut menus, |item| item == Item::WheelMenu(None));
        replay_menu_at(&mut menus, |item| item == Item::WheelMenu(Some(128)));
        replay_menu_at(&mut menus, |item| item == Item::WheelMenu(Some(64)));
        native_menu_witness(&mut menus, &directory, &mut receipts, "wheel-cc");
        let open_context = |e: &mut Editing, id: &str| {
            let index = ca72_panel::controls::index(id).expect("source control id");
            let p = at(e, e.renderer.arrangement().controls[index].centre());
            right_click(e, p);
        };
        for id in [
            "osc1_waveform",
            "osc2_waveform",
            "osc3_waveform",
            "glide",
            "pitch_wheel",
            "cutoff",
        ] {
            open_context(&mut menus, id);
            native_menu_witness(&mut menus, &directory, &mut receipts, id);
        }
        open_context(&mut menus, "quality");
        native_menu_witness(&mut menus, &directory, &mut receipts, "quality-shutter");
        menu_params
            .midi_map
            .assign(learnable("cutoff"), crate::learn::Cc { channel: 0, cc: 74 });
        open_context(&mut menus, "cutoff");
        native_menu_witness(&mut menus, &directory, &mut receipts, "midi-assigned");
        open_context(&mut menus, "cutoff");
        replay_menu_at(&mut menus, |item| item == Item::Learn);
        assert!(menu_params.midi_map.armed().is_some());
        open_context(&mut menus, "cutoff");
        native_menu_witness(&mut menus, &directory, &mut receipts, "midi-armed");
        key(&mut menus, Key::Escape);
        page(&mut menus, BarTarget::Lfo);
        for n in 1..=4 {
            let id = format!("lfo{n}_waveform");
            open_context(&mut menus, &id);
            native_menu_witness(&mut menus, &directory, &mut receipts, &id);
        }
        for n in 0..4 {
            use ca72_panel::strip::lfo::{LfoTarget, hit, target_centre};

            let scope = target_centre(LfoTarget::Scope(n));
            assert_eq!(hit(scope.0, scope.1), Some(LfoTarget::Scope(n)));
            let p = at(&menus, scope);
            right_click(&mut menus, p);
            assert!(menus.learning.menu_open());
            native_menu_witness(
                &mut menus,
                &directory,
                &mut receipts,
                &format!("lfo-scope-{}", n + 1),
            );
            writeln!(
                hits,
                "lfo{}.scope\tvalidated pointer\tright press opened scope menu",
                n + 1
            )
            .unwrap();

            let screen = target_centre(LfoTarget::Screen(n));
            assert_eq!(hit(screen.0, screen.1), Some(LfoTarget::Screen(n)));
            let p = at(&menus, screen);
            click(&mut menus, p);
            assert!(!menus.learning.menu_open(), "empty MODULATES is inert");
            let jack = target_centre(LfoTarget::Jack(n));
            let from = at(&menus, jack);
            let to = at(
                &menus,
                menus.renderer.arrangement().controls
                    [ca72_panel::controls::index("cutoff").unwrap()]
                .centre(),
            );
            go(&mut menus, from);
            press(&mut menus);
            go(&mut menus, to);
            release(&mut menus);
            assert_eq!(
                menu_params
                    .lfo_patch
                    .depth(crate::lfo::Source::Lfo(n), crate::lfo::Target::Cutoff),
                Some(0.25)
            );
            menus.draw();
            click(&mut menus, p);
            assert!(menus.learning.menu_open());
            if n == 3 {
                save(&mut menus, "lfo-modulates-assigned");
            }
            native_menu_witness(
                &mut menus,
                &directory,
                &mut receipts,
                &format!("lfo-modulates-{}", n + 1),
            );
            writeln!(
                hits,
                "lfo{}.modulates\tvalidated pointer\tguarded empty, opened assigned source menu",
                n + 1
            )
            .unwrap();
        }
        page(&mut menus, BarTarget::Keyboard);
        page(&mut menus, BarTarget::Macro);
        let (x, y, w, h) = ca72_panel::strip::macros::name_at(0);
        let p = at(&menus, (x + w / 2.0, y + h / 2.0));
        right_click(&mut menus, p);
        native_menu_witness(&mut menus, &directory, &mut receipts, "macro-name");
    }
    let _ = host_runtime.shutdown();
}
