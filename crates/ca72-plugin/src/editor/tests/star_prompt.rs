use super::*;
use crate::update::{star_config, star_prompt};
use ca72_panel::star::{Card, Hit};
use plugin_kit_update::star::{Scene as StarScene, StarPrompt};
use std::cell::Cell;
use std::rc::Rc;

const IDLE: Duration = Duration::from_secs(30);

fn card(e: &Editing) -> Option<&Card> {
    e.star.as_ref()?.card.as_ref()
}

fn frame(e: &mut Editing, now: Instant) -> bool {
    e.tick_star(true, now);
    e.draw();
    card(e).is_some()
}

fn question(now: Instant, dismissed: &Rc<Cell<bool>>) -> star::Star {
    let saved = dismissed.clone();
    star::Star::new(StarPrompt::with(
        star_config(),
        5,
        false,
        now,
        move || saved.set(true),
        |_| panic!("no Star press"),
        |_| panic!("no browser"),
    ))
}

#[test]
fn settings_count_once_and_keep_the_choice_across_editors() {
    let dir = tempfile::tempdir().expect("settings folder");
    let path = dir.path().join("settings.toml");
    std::fs::write(
        &path,
        "format = 1\nstandalone_tempo = 137\nlast_version_shown = '0.3.2'\n[extra]\nkeep = true\n",
    )
    .expect("initial settings");
    let start = Instant::now();
    for _ in 1..5 {
        let mut prompt = star_prompt(&path, start).expect("counted");
        prompt.tick(start + IDLE);
        assert_eq!(prompt.scene(), StarScene::Hidden);
    }
    let mut fifth = star_prompt(&path, start).expect("fifth");
    let mut sixth = star_prompt(&path, start).expect("another window");
    fifth.tick(start + IDLE - Duration::from_millis(1));
    assert_eq!(fifth.scene(), StarScene::Hidden);
    fifth.tick(start + IDLE);
    assert!(matches!(fifth.scene(), StarScene::Prompt { .. }));
    fifth.press_dismiss();
    sixth.tick(start + IDLE);
    assert_eq!(sixth.scene(), StarScene::Hidden);
    Settings::keep(&path, Change::EditorWidth(1200)).expect("save a preference");
    let mut reopened = star_prompt(&path, start).expect("reopened");
    reopened.tick(start + IDLE);
    assert_eq!(reopened.scene(), StarScene::Hidden);
    let table = std::fs::read_to_string(&path)
        .expect("file")
        .parse::<toml::Table>()
        .expect("settings");
    assert_eq!(table["star_prompt_opens"].as_integer(), Some(6));
    assert_eq!(table["star_prompt_dismissed"].as_bool(), Some(true));
    assert_eq!(table["last_version_shown"].as_str(), Some("0.3.2"));
    assert_eq!(table["extra"]["keep"].as_bool(), Some(true));
    assert_eq!(Settings::read(&path).tempo, 137);
    assert_eq!(Settings::read(&path).editor_width, 1200);
    std::fs::write(&path, "format = 1\nstar_prompt_opens = 4\n").expect("reset");
    let mut waiting = star_prompt(&path, start).expect("waiting");
    std::fs::write(&path, "broken = [").expect("unreadable");
    waiting.tick(start + IDLE);
    assert_eq!(waiting.scene(), StarScene::Hidden);
    assert!(star_prompt(&path, start).is_none());
    assert_eq!(
        std::fs::read_to_string(path).expect("unchanged"),
        "broken = ["
    );
}

#[test]
fn whats_new_takes_escape_and_a_full_idle_interval_follows_every_close() {
    let (mut e, host, _) = editing();
    let start = Instant::now();
    let dismissed = Rc::new(Cell::new(false));
    e.star = Some(question(start, &dismissed));
    e.show_release_notes(crate::whats_new::current());
    assert!(!frame(&mut e, start + IDLE));
    assert!(keyed(&mut e, Key::Escape));
    assert!(e.whats_new.is_none() && !dismissed.get());
    let mut now = start + IDLE;
    for _ in 0..2 {
        assert!(!frame(&mut e, now));
        now += IDLE;
        assert!(!frame(&mut e, now - Duration::from_millis(1)));
        assert!(frame(&mut e, now));
        assert!(matches!(
            card(&e).map(Card::scene),
            Some(StarScene::Prompt { .. })
        ));
        e.show_release_notes(crate::whats_new::current());
        // An overlay can open after ticking but before the very same draw.
        e.draw();
        assert!(card(&e).is_none());
        assert!(keyed(&mut e, Key::Escape));
        assert!(!dismissed.get());
    }
    assert!(!frame(&mut e, now));
    assert!(frame(&mut e, now + IDLE));
    let keys = HostKeys::default();
    keys.star_escape.store(
        e.star.as_ref().is_some_and(star::Star::can_dismiss),
        Ordering::Release,
    );
    let escape = HostKey {
        character: None,
        key_code: 6,
        modifiers: 0,
        down: true,
    };
    assert!(!keys.offer(HostKey {
        character: Some('a'),
        key_code: 0,
        ..escape
    }));
    assert!(keys.offer(escape));
    assert!(e.keyed(&keys.take()[0]));
    assert!(dismissed.get());
    assert!(!frame(&mut e, now + IDLE * 2));
    assert!(host.take().is_empty());
}

#[test]
fn input_restarts_the_wait_and_drawers_and_learning_take_priority() {
    let (mut e, _, params) = editing();
    let dismissed = Rc::new(Cell::new(false));
    let now = Instant::now();
    for action in 0..3 {
        e.star = Some(question(now - IDLE, &dismissed));
        match action {
            0 => go(&mut e, Point { x: 1.0, y: 1.0 }),
            1 => wheel(&mut e, 1.0),
            _ => {
                keyed(&mut e, Key::Shift);
            }
        }
        assert!(!frame(&mut e, now + IDLE / 2));
    }
    e.open_settings();
    assert!(!frame(&mut e, now + IDLE * 2));
    assert!(keyed(&mut e, Key::Escape));
    assert!(!e.learning.menu_open());
    e.learning.learn(&params.midi_map, learnable("cutoff"));
    assert!(!frame(&mut e, now + IDLE * 3));
    assert!(keyed(&mut e, Key::Escape));
    assert!(params.midi_map.armed().is_none());
    e.browser.show(true, &params);
    assert!(!frame(&mut e, now + IDLE * 4));
    assert!(keyed(&mut e, Key::Escape));
    assert!(!e.browser.open && !dismissed.get());
}

fn successful_question(start: Instant, ran: &Rc<Cell<bool>>, saved: &Rc<Cell<bool>>) -> star::Star {
    let dismissed = saved.clone();
    let invoked = ran.clone();
    star::Star::new(StarPrompt::with(
        star_config(),
        5,
        false,
        start,
        move || dismissed.set(true),
        move |slug| {
            assert_eq!(slug, "idlefoundry/ca-72");
            assert!(!invoked.replace(true));
            // Supply an already finished, successful process without using GitHub.
            let mut child = std::process::Command::new(std::env::current_exe()?)
                .args(["--list", "--exact", "no_such_test"])
                .stdout(std::process::Stdio::null())
                .spawn()?;
            assert!(child.wait()?.success());
            Ok(child)
        },
        |_| panic!("success should not open a browser"),
    ))
}

fn target(e: &Editing, hit: Hit) -> Point {
    let c = card(e).expect("card");
    (0..e.window_height())
        .step_by(5)
        .find_map(|y| {
            (e.width / 2..e.width).step_by(5).find_map(|x| {
                let p = Point {
                    x: f64::from(x),
                    y: f64::from(y),
                };
                (c.hit(p.x * e.dpr, p.y * e.dpr) == Some(hit)).then_some(p)
            })
        })
        .expect("button")
}

#[test]
fn the_prompt_stays_clickable_across_hover_cords_tips_and_popups() {
    use crate::lfo::{Source, Target};

    let (mut e, host, params) = editing();
    e.playing.visible = false;
    params
        .lfo_patch
        .assign(Source::Velocity, Target::Cutoff, 0.25)
        .expect("room");
    let ran = Rc::new(Cell::new(false));
    let saved = Rc::new(Cell::new(false));
    let start = Instant::now();
    e.star = Some(successful_question(start, &ran, &saved));
    assert!(!frame(&mut e, start));
    let mut now = start + IDLE;
    assert!(frame(&mut e, now));

    let jack = at(&e, ca72_panel::strip::velocity::jack_at());
    let cutoff = control_at(&e, "cutoff");
    let primary = target(&e, Hit::Star);
    go(&mut e, jack);
    assert!(frame(&mut e, now));
    assert!(!e.mod_scene.patched.is_empty());
    for (from, to) in [(jack, cutoff), (cutoff, primary)] {
        for step in 1..=16 {
            let t = f64::from(step) / 16.0;
            let p = Point {
                x: from.x + (to.x - from.x) * t,
                y: from.y + (to.y - from.y) * t,
            };
            go(&mut e, p);
            now += Duration::from_millis(16);
            assert!(frame(&mut e, now), "card lost at {p:?}");
            assert!(matches!(
                card(&e).map(Card::scene),
                Some(StarScene::Prompt { .. })
            ));
        }
        if to == cutoff {
            assert!(e.scene.tip.is_some() && e.renderer.floating());
            assert!(e.mod_scene.popup.is_some());
        }
    }
    assert!(!ran.get() && !saved.get());
    press(&mut e);
    release(&mut e);
    e.draw();
    assert!(ran.get() && saved.get());
    assert!(matches!(
        card(&e).map(Card::scene),
        Some(StarScene::Starring { .. })
    ));
    assert!(host.take().is_empty());
}

#[test]
fn only_a_primary_press_can_start_the_command_and_an_unseen_frame_reaps_it() {
    let (mut e, host, _) = editing();
    e.fit(1.5, 1000, 1500);
    let start = Instant::now();
    let ran = Rc::new(Cell::new(false));
    let saved = Rc::new(Cell::new(false));
    e.star = Some(successful_question(start, &ran, &saved));
    assert!(!frame(&mut e, start));
    let before = e.composed.clone().expect("normal panel");
    assert!(frame(&mut e, start + IDLE));
    assert!(e.composed.as_ref().expect("card").data() != before.data());
    let primary = target(&e, Hit::Star);
    let secondary = target(&e, Hit::Dismiss);
    right_click(&mut e, primary);
    wheel(&mut e, 1.0);
    let body = target(&e, Hit::Body);
    click(&mut e, body);
    assert!(!ran.get() && !saved.get() && !e.learning.menu_open());
    click(&mut e, primary);
    assert!(ran.get() && saved.get());
    e.draw();
    assert!(matches!(
        card(&e).map(Card::scene),
        Some(StarScene::Starring { .. })
    ));
    e.tick_star(false, start + IDLE);
    assert!(frame(&mut e, start + IDLE + Duration::from_secs(4)));
    assert!(matches!(
        card(&e).map(Card::scene),
        Some(StarScene::Thanks { .. })
    ));
    assert!(!frame(&mut e, start + IDLE + Duration::from_secs(5)));
    assert!(e.composed.as_ref().expect("restored").data() == before.data());
    saved.set(false);
    e.star = Some(question(start, &saved));
    assert!(frame(&mut e, start + IDLE));
    click(&mut e, secondary);
    assert!(!frame(&mut e, start + IDLE * 2));
    assert!(saved.get() && host.take().is_empty());
}
