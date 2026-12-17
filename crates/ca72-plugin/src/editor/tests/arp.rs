use super::*;
use arp_contour::{Point as Knot, Records, StepKind};
use arp_ui::{ArpTarget::*, Lane::*};
use nih_plug::context::process::TestProcessContext;

fn drawn(p: &Arc<Ca72Params>) {
    let c = TestProcessContext::<crate::Ca72>::new(p.clone(), 48000., ProcessMode::Offline);
    for (ptr, value) in [
        (p.arp_on.as_ptr(), 1.),
        (p.arp_direction.as_ptr(), 1.),
        (p.arp_auto_steps.as_ptr(), 0.),
        (p.arp_steps.as_ptr(), p.arp_steps.preview_normalized(16)),
        (p.arp_octaves.as_ptr(), p.arp_octaves.preview_normalized(2)),
        (p.arp_gate.as_ptr(), 0.62),
        (p.arp_swing.as_ptr(), 0.18),
    ] {
        assert!(c.automate(ptr, value));
    }
    let mut r = Records {
        velocity_points: [
            (0., 0.88),
            (0.12, 0.45),
            (0.25, 0.8),
            (0.40, 0.32),
            (0.55, 0.98),
            (0.72, 0.59),
            (0.87, 0.85),
            (1., 0.52),
        ]
        .into_iter()
        .enumerate()
        .map(|(i, (x, y))| Knot {
            id: i as i64 + 1,
            x,
            y,
        })
        .collect(),
        ..Records::default()
    };
    for i in [3, 11, 14] {
        r.step_states[i] = StepKind::Rest;
    }
    for i in [5, 9] {
        r.step_states[i] = StepKind::Tie;
    }
    p.arp_contours.store(&r);
}

/// Replay the actual gestures through the host's normalized parameter path,
/// then save to disk and reload over a different selection.
#[test]
fn arp_shape_buttons_and_rate_readout_round_trip_through_host_and_presets() {
    use crate::arp::{Direction::*, RATES};
    let dir = tempfile::tempdir().unwrap();
    let (mut e, h, p) = editing_with(Library::at(dir.path()));
    let c = TestProcessContext::<crate::Ca72>::new(p.clone(), 48000., ProcessMode::Offline);
    let apply = || {
        let calls = h.take();
        well_formed(&calls);
        for call in calls {
            if let Call::Set(ptr, v) = call {
                assert!(c.automate(ptr, v));
            }
        }
    };
    arp_open(&mut e);
    let shapes = [
        Up, Down, UpDown, Random, Order, Converge, Diverge, LowUp, RandomOnce, Drawn,
    ];
    for (i, &(label, step)) in RATES.iter().enumerate() {
        let shape = i % shapes.len();
        let point = at(&e, arp_ui::centre(Tab(ArpBank::Direction, shape)));
        click(&mut e, point);
        let readout = at(&e, arp_ui::centre(Readout(0)));
        click(&mut e, readout);
        click(&mut e, readout);
        for ch in label.chars() {
            keyed(&mut e, Key::Character(ch.to_string()));
        }
        keyed(&mut e, Key::Enter);
        apply();
        e.update_scene();
        assert_eq!(e.arp_scene.direction, shape);
        assert_eq!(e.arp_scene.readouts[0].0, label);
        assert!((e.arp_scene.knobs[0] - i as f64 / 13.).abs() < 1e-6);
        assert_eq!(p.arp().direction, shapes[shape]);
        assert_eq!(p.arp().step, step);

        let name = format!("Menu {i}");
        e.browser.save_sound(&name, Vec::new(), &p).unwrap();
        let saved = Library::at(dir.path()).find(&name).unwrap();
        assert!(c.automate(p.arp_direction.as_ptr(), if shape == 0 { 1. } else { 0. }));
        assert!(c.automate(p.arp_rate.as_ptr(), if i == 0 { 1. } else { 0. }));
        e.browser.choose(&saved, &p, &ParamSetter::new(h.as_ref()));
        apply();
        assert_eq!(p.arp().direction, shapes[shape]);
        assert_eq!(p.arp().step, step);
    }
    // A double click on the dial resets RATE from 32t to 16.
    let knob = at(&e, centre("arp_rate"));
    click(&mut e, knob);
    click(&mut e, knob);
    apply();
    assert_eq!(p.arp().step, 0.25);
}

#[test]
fn arp_editing_gestures_reach_both_lanes_and_each_step() {
    let (mut e, h, p) = editing();
    drawn(&p);
    arp_open(&mut e);
    assert_eq!(e.arp_scene.total(), 16);
    for lane in [Pitch, Velocity] {
        let (x, y) = arp_ui::centre(Graph(lane));
        let here = at(&e, (x + 300., y));
        let there = at(&e, (x + 361., y - 20.));
        let points = |r: Records| {
            if lane == Pitch {
                r.pitch_points
            } else {
                r.velocity_points
            }
        };
        let before = points(p.arp_contours.records());
        go(&mut e, here);
        press(&mut e);
        go(&mut e, there);
        release(&mut e);
        let after = points(p.arp_contours.records());
        assert_eq!(after.len(), before.len() + 1);
        assert!(
            after
                .iter()
                .any(|pt| (pt.x - (0.5 + 361. / arp_ui::GRAPH_W)).abs() < 0.001)
        );
        right_click(&mut e, there);
        assert_eq!(points(p.arp_contours.records()), before);
    }
    for i in 0..16 {
        let x = arp_ui::GRAPH_X + (i as f64 + 0.5) * arp_ui::GRAPH_W / 16.;
        let pos = at(&e, (x, arp_ui::STEP_Y));
        let original = p.arp_contours.records().step_states[i];
        click(&mut e, pos);
        assert_ne!(p.arp_contours.records().step_states[i], original);
        click(&mut e, pos);
        click(&mut e, pos);
        assert_eq!(p.arp_contours.records().step_states[i], original);
    }
    for (i, (name, _)) in arp_contour::PRESETS.iter().enumerate() {
        let pos = at(&e, arp_ui::centre(Preset(i)));
        click(&mut e, pos);
        assert_eq!(p.arp_contours.records().pitch_preset, *name);
    }
    h.take();
    for (t, q) in [
        (Auto, p.arp_auto_steps.as_ptr()),
        (Wait(true), p.arp_rests_ties.as_ptr()),
        (Invert(Pitch), p.arp_pitch_invert.as_ptr()),
        (Reverse(Pitch), p.arp_pitch_reverse.as_ptr()),
        (Invert(Velocity), p.arp_velocity_invert.as_ptr()),
        (Reverse(Velocity), p.arp_velocity_reverse.as_ptr()),
    ] {
        let pos = at(&e, arp_ui::centre(t));
        click(&mut e, pos);
        assert_eq!(h.take(), [Call::Begin(q), Call::Set(q, 1.), Call::End(q)]);
    }
    let pos = at(&e, arp_ui::centre(Steps(1)));
    click(&mut e, pos);
    let q = p.arp_steps.as_ptr();
    assert_eq!(
        h.take(),
        [
            Call::Begin(q),
            Call::Set(q, p.arp_steps.preview_normalized(17)),
            Call::End(q)
        ]
    );
}

#[test]
fn arp_height_follows_host_resize_replies() {
    let (mut e, h, _) = editing();
    e.show_lower_page(BarTarget::Keyboard);
    let was = e.window_height();
    h.fixed.store(true, Ordering::Relaxed);
    e.toggle_lower(Lower::Arp);
    assert_eq!(e.window_height(), was);
    assert!(!e.lower.open);
    h.fixed.store(false, Ordering::Relaxed);
    h.deferred.store(true, Ordering::Relaxed);
    e.toggle_lower(Lower::Arp);
    assert!(e.window_height() > was);
    let (id, _) = e.params.editor_resizing.requested().unwrap();
    e.params.editor_resizing.answer(id, false);
    e.draw();
    assert_eq!(e.window_height(), was);
    assert!(!e.lower.open);
    assert_eq!(e.lower_page(), BarTarget::Keyboard);
    only_lit(&e, BarTarget::Keyboard);

    e.show_lower_page(BarTarget::Lfo);
    e.toggle_lower(Lower::Fx);
    e.toggle_lower(Lower::Arp);
    let (id, _) = e.params.editor_resizing.requested().unwrap();
    e.params.editor_resizing.answer(id, false);
    e.draw();
    assert!(e.page_shows() && e.lower.is_open(Lower::Fx) && !e.tall_arp());

    e.toggle_lower(Lower::Arp);
    let (id, _) = e.params.editor_resizing.requested().unwrap();
    e.params.editor_resizing.answer(id, true);
    e.draw();
    let tall = e.window_height();
    e.show_lower_page(BarTarget::Lfo);
    let (id, _) = e.params.editor_resizing.requested().unwrap();
    e.params.editor_resizing.answer(id, false);
    e.draw();
    assert_eq!(e.window_height(), tall);
    assert!(e.lower.is_open(Lower::Arp) && e.tall_arp());
    only_lit(&e, BarTarget::Arp);
}

fn rail_click(e: &mut Editing, key: BarTarget) {
    let (x, y) = e
        .renderer
        .look()
        .instrument()
        .and_then(|i| i.rail_centre(key))
        .unwrap_or_else(|| strip::centre(e.rail, StripTarget::Bar(key)));
    let point = at(e, (x, y - e.renderer.top()));
    click(e, point);
}

const PAGES: [BarTarget; 6] = [
    BarTarget::Keyboard,
    BarTarget::Global,
    BarTarget::Lfo,
    BarTarget::Mpe,
    BarTarget::Fx,
    BarTarget::Arp,
];

fn only_lit(e: &Editing, selected: BarTarget) {
    let lit = PAGES
        .into_iter()
        .filter(|&key| strip::key_light_of(&e.browser.bar, key) == 2)
        .collect::<Vec<_>>();
    assert_eq!(lit, [selected]);
    if selected == BarTarget::Arp {
        for key in PAGES
            .into_iter()
            .chain([BarTarget::Panel, BarTarget::Macro])
        {
            if key != selected {
                assert_eq!(strip::key_light_of(&e.browser.bar, key), 0, "{key:?}");
            }
        }
    }
}

#[test]
fn macro_key_restores_remembered_macros_from_arp() {
    let (mut e, _) = editing_effects();
    e.settings.macros_shown = true;
    e.draw();
    rail_click(&mut e, BarTarget::Arp);
    e.draw();
    assert!(e.tall_arp() && e.settings.macros_shown && !e.macros_show());

    rail_click(&mut e, BarTarget::Macro);
    e.draw();
    assert!(!e.tall_arp() && e.macros_show());
    assert_eq!(strip::key_light_of(&e.browser.bar, BarTarget::Macro), 2);

    rail_click(&mut e, BarTarget::Macro);
    assert!(!e.macros_show());
}

#[test]
fn arp_exclusive_in_both_directions() {
    let (mut e, _) = editing_effects();
    e.draw();
    for page in PAGES.into_iter().filter(|&p| p != BarTarget::Arp) {
        rail_click(&mut e, page);
        e.draw();
        rail_click(&mut e, BarTarget::Arp);
        e.draw();
        only_lit(&e, BarTarget::Arp);
        assert!(e.lower.settled() && e.tall_arp());
        assert!(!e.keyboard_shown() && !e.page_shows() && !e.expression_shows());
        assert!(e.strip_scene.keyboard.is_none() && !e.strip_scene.extension());
        assert!(!e.playing.visible && !e.modulating.open && !e.expression_open);
        assert_eq!(e.lower_page(), BarTarget::Arp);
        rail_click(&mut e, page);
        e.draw();
        only_lit(&e, page);
        assert!(!e.lower.is_open(Lower::Arp) && !e.tall_arp());
        assert_eq!(
            e.window_height(),
            height_in(e.width, true, e.panel(), false)
        );
        if page == BarTarget::Fx {
            assert!(e.lower.is_open(Lower::Fx));
        } else {
            assert_eq!(e.lower_page(), page);
        }
    }
    rail_click(&mut e, BarTarget::Arp);
    rail_click(&mut e, BarTarget::Arp);
    e.draw();
    assert!(!e.expanded() && !e.tall_arp() && e.lower_top().is_none());
    assert_eq!(
        e.window_height(),
        height_in(e.width, false, e.panel(), false)
    );
}

#[test]
fn arp_exclusive_pixels_after_keys_match_a_compact_open() {
    let (mut e, _, p) = editing();
    drawn(&p);
    e.fit(1., 1920, 1920);
    e.draw();
    rail_click(&mut e, BarTarget::Keyboard);
    e.draw();
    assert!(e.strip_scene.keyboard.is_some());
    rail_click(&mut e, BarTarget::Arp);
    e.draw();
    let via_keys = e.composed.clone().unwrap();
    let height = e.window_height();
    assert_eq!(height, height_in(e.width, true, e.panel(), true));
    rail_click(&mut e, BarTarget::Panel);
    e.draw();
    assert!(!e.expanded());
    rail_click(&mut e, BarTarget::Arp);
    e.draw();
    let direct = e.composed.as_ref().unwrap();
    assert_eq!(e.window_height(), height);
    assert_eq!((direct.width(), direct.height()), (1920, height));
    assert!(direct.data() == via_keys.data(), "full RGBA frame differs");
    only_lit(&e, BarTarget::Arp);
}

/// The actual editor composition and full RGBA-to-window conversion at 1920px.
/// Advance a lit step each frame and drive the animated cabinets' input.
#[test]
#[ignore = "writes editor comparisons and measures the software rendering path"]
fn arp_gallery_and_frame_cost() {
    let dir =
        std::path::PathBuf::from(std::env::var_os("CA72_ARP_GALLERY").expect("output folder"));
    std::fs::create_dir_all(&dir).unwrap();
    for (name, look) in [
        ("realistic", Look::realistic()),
        ("classic", Look::classic()),
        ("brass-orrery", Look::brass_orrery()),
        ("marble-run", Look::mechanical(Instrument::MarbleRun)),
        (
            "pneumatic-works",
            Look::mechanical(Instrument::PneumaticWorks),
        ),
        ("ligne-claire", Look::mechanical(Instrument::LigneClaire)),
    ] {
        let (mut e, _, p) = editing();
        drawn(&p);
        e.draw_in(look);
        // Hold the mechanical clock fixed across both routes, then let it
        // run normally for the timed frames below.
        let point = |e: &Editing, (x, y): (f64, f64)| at(e, (x, y - e.renderer.top()));
        for dpr in [2, 1] {
            if dpr == 2 && !matches!(name, "realistic" | "brass-orrery") {
                continue;
            }
            let width = 1920 * dpr;
            let suffix = if dpr == 2 { "-4k" } else { "" };
            e.fit(f64::from(dpr), 1920, width);
            let now = Instant::now();
            e.draw_at(now);
            let save = |e: &Editing, drawer: &str| {
                let frame = e.composed.as_ref().unwrap();
                assert_eq!(frame.width(), width);
                frame
                    .save_png(dir.join(format!("{name}-{drawer}{suffix}.png")))
                    .unwrap();
            };
            for (page, label) in [(BarTarget::Global, "global"), (BarTarget::Lfo, "lfo")] {
                rail_click(&mut e, page);
                go(&mut e, Point { x: 0., y: 0. });
                e.draw_at(now);
                only_lit(&e, page);
                assert!(!e.tall_arp());
                save(&e, label);
            }
            rail_click(&mut e, BarTarget::Keyboard);
            e.draw_at(now);
            assert!(e.strip_scene.keyboard.is_some());
            p.arp_position.store((6 << 8) + 9, Ordering::Relaxed);
            rail_click(&mut e, BarTarget::Arp);
            e.draw_at(now);
            only_lit(&e, BarTarget::Arp);
            assert!(e.lower.is_open(Lower::Arp) && e.lower.settled(), "{name}");
            assert!(e.strip_scene.keyboard.is_none());
            let after_keys = e.composed.clone().unwrap();
            save(&e, "arp");
            rail_click(&mut e, BarTarget::Arp);
            e.draw_at(now);
            assert!(!e.expanded());
            rail_click(&mut e, BarTarget::Arp);
            e.draw_at(now);
            let direct = e.composed.as_ref().unwrap();
            assert_eq!(direct.height(), after_keys.height());
            let changed = direct
                .data()
                .iter()
                .zip(after_keys.data())
                .filter(|(a, b)| a != b)
                .count();
            println!(
                "{name} {width}x{} differing bytes {changed}",
                direct.height()
            );
            assert_eq!(changed, 0, "{name}");
            if let Some(instrument) = e.renderer.look().instrument() {
                let hidden = strip::centre(e.rail, StripTarget::Bar(BarTarget::Arp));
                assert_eq!(e.on_rail(hidden), None);
                assert_eq!(
                    e.on_rail(instrument.rail_centre(BarTarget::Arp).unwrap()),
                    Some(BarTarget::Arp)
                );
            }
        }
        let velocity = point(&e, arp_ui::centre(Graph(Velocity)));
        go(&mut e, velocity);
        e.draw();
        assert_eq!(e.arp_scene.hover, Some(Graph(Velocity)), "{name}");
        let size = (1920, e.physical_height() as usize);
        let mut pixels = vec![0; size.0 * size.1];
        let mut times = Vec::new();
        for i in 0..132 {
            p.arp_position
                .store((6 << 8) + (i % 16 + 1) as u64, Ordering::Relaxed);
            let v = (i as f32 * 0.1).sin() * 0.3 + 0.5;
            e.meters.publish(0.3, (0.5, v), 7);
            e.meters.publish_filter(f64::from(v));
            e.meters.publish_levels(&[v; LEVELS], v);
            let start = Instant::now();
            assert!(e.draw());
            let frame = e.composed.as_ref().unwrap();
            window::fill(&mut pixels, size, &[frame]);
            std::hint::black_box(&pixels);
            let ms = start.elapsed().as_secs_f64() * 1000.;
            if i >= 12 {
                times.push(ms);
            }
        }
        times.sort_by(f64::total_cmp);
        println!(
            "ARP {name} 1920x{} n={} median {:.3} p95 {:.3} max {:.3} ms",
            size.1,
            times.len(),
            times[60],
            times[113],
            times[119]
        );
        // Keep the transport moving while dragging a real velocity node.
        let x = arp_ui::GRAPH_X + arp_ui::GRAPH_W * 0.55;
        let (y, h) = Velocity.bounds();
        let node = point(&e, (x, y + h * 0.02));
        go(&mut e, node);
        press(&mut e);
        assert!(e.contour_drag.is_some(), "{name}");
        times.clear();
        for i in 0..44 {
            let start = Instant::now();
            let dest = point(&e, (x, y + h * (0.05 + f64::from(i) * 0.02)));
            go(&mut e, dest);
            p.arp_position
                .store((6 << 8) + (i % 16 + 1) as u64, Ordering::Relaxed);
            let v = (i as f32 * 0.1).sin() * 0.3 + 0.5;
            e.meters.publish_filter(f64::from(v));
            e.meters.publish_levels(&[v; LEVELS], v);
            assert!(e.draw());
            window::fill(&mut pixels, size, &[e.composed.as_ref().unwrap()]);
            std::hint::black_box(&pixels);
            if i >= 4 {
                times.push(start.elapsed().as_secs_f64() * 1000.);
            }
        }
        release(&mut e);
        assert!(p.arp_contours.records().velocity_points[4].y < 0.1);
        times.sort_by(f64::total_cmp);
        println!(
            "EDIT {name} n=40 median {:.3} p95 {:.3} max {:.3} ms",
            times[20], times[37], times[39]
        );
    }
}
