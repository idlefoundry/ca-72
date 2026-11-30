use std::io::Write as _;

struct ContextEvidence<'a> {
    directory: &'a std::path::Path,
    images: std::fs::File,
    actions: std::fs::File,
}

impl<'a> ContextEvidence<'a> {
    fn new(directory: &'a std::path::Path) -> Self {
        std::fs::create_dir_all(directory).unwrap();
        let mut output = Self {
            directory,
            images: std::fs::File::create(directory.join("pixels.tsv")).unwrap(),
            actions: std::fs::File::create(directory.join("interactions.tsv")).unwrap(),
        };
        writeln!(output.images, "id\tleft\ttop\tright\tbottom\tasset").unwrap();
        writeln!(output.actions, "id\taction\tobserved").unwrap();
        output
    }

    fn image(&mut self, e: &mut Editing, id: &str, [x, y, w, h]: [f64; 4]) {
        use resvg::tiny_skia::IntRect;
        let start = at(e, (x, y));
        let end = at(e, (x + w, y + h));
        let frame = window_frame(e);
        let l = (start.x.ceil().max(0.0)) as i32;
        let t = (start.y.ceil().max(0.0)) as i32;
        let r = (end.x.floor() as i32).min(frame.width() as i32);
        let b = (end.y.floor() as i32).min(frame.height() as i32);
        let pixels = IntRect::from_ltrb(l, t, r, b).expect(id);
        let proof = format!("{id}.png");
        frame
            .clone_rect(pixels)
            .expect(id)
            .save_png(self.directory.join(&proof))
            .unwrap();
        writeln!(self.images, "{id}\t{l}\t{t}\t{r}\t{b}\t{proof}").unwrap();
    }

    fn action(&mut self, id: &str, evidence: impl std::fmt::Display) {
        writeln!(self.actions, "{id}\tvalidated pointer\t{evidence}").unwrap();
    }
}

fn context_review_rail(e: &mut Editing, evidence: &mut ContextEvidence<'_>) {
    let rail = e.rail;
    let point = |e: &Editing, target| at(e, strip::centre(rail, StripTarget::Bar(target)));
    let id_for = [
        (BarTarget::Name, "rail.name"),
        (BarTarget::Save, "rail.save"),
        (BarTarget::Prev, "rail.prev"),
        (BarTarget::Next, "rail.next"),
    ];
    for (target, id) in id_for {
        let centre = strip::centre(rail, StripTarget::Bar(target));
        assert_eq!(e.on_rail(centre), Some(target));
        let bounds = if target == BarTarget::Name {
            let (x, y, w, h) = rail.name();
            [x, y, w, h]
        } else {
            let &(x, w, _) = rail.keys().iter().find(|k| k.2 == target).unwrap();
            [
                x - w / 2.0,
                strip::RAIL_Y - strip::KEY_H / 2.0,
                w,
                strip::KEY_H,
            ]
        };
        evidence.image(e, id, bounds);
    }
    let name = point(e, BarTarget::Name);
    click(e, name);
    assert!(e.browser.open);
    slid(e);
    evidence.action("rail.name", "source display opened the browser");

    let tab = in_drawer(e, presets_ui::tab_centre(presets_ui::Tab::Mine));
    click(e, tab);
    e.draw();
    assert!(e.browser.drawer.mine);
    let row = row_of(e, "Evening Bass");
    let row = in_drawer(e, presets_ui::row_centre(&e.browser.drawer, row).unwrap());
    click(e, row);
    e.draw();
    assert_eq!(e.browser.bar.name, "Evening Bass");
    if e.browser.open {
        click(e, name);
        slid(e);
    }
    for (target, id) in [
        (BarTarget::Prev, "rail.prev"),
        (BarTarget::Next, "rail.next"),
    ] {
        let before = e.browser.bar.name.clone();
        let p = point(e, target);
        click(e, p);
        e.draw();
        assert_ne!(
            e.browser.bar.name, before,
            "{id} must step between distinct presets"
        );
        evidence.action(id, format!("{before} -> {}", e.browser.bar.name));
    }

    let p = point(e, BarTarget::Save);
    click(e, p);
    assert_eq!(e.browser.drawer.editing, Some(presets_ui::Edit::Save));
    assert_eq!(e.browser.drawer.focus, Some(presets_ui::FieldId::SaveName));
    evidence.action("rail.save", "SAVE began the source Save As workflow");
    assert!(keyed(e, Key::Escape));
    assert!(e.browser.drawer.editing.is_none());
    if e.browser.open {
        click(e, name);
        slid(e);
    }
}

fn context_review_notices(e: &mut Editing, evidence: &mut ContextEvidence<'_>) {
    let notes = crate::whats_new::assemble(Some("0.2.3"), crate::update::VERSION).unwrap();
    e.show_release_notes(notes);
    e.draw();
    let [body, track] = e.whats_new.as_ref().unwrap().native_review_regions();
    evidence.image(e, "notices.release_notes", body);
    evidence.action(
        "notices.release_notes",
        "source release notes populated in a fitted modal",
    );
    evidence.image(e, "notices.release_notes_scroll", track);
    let view = e.whats_new.as_ref().unwrap();
    assert!(view.scrolls());
    let button = view.button();
    evidence.image(e, "notices.release_notes_close", button);
    let before = e.whats_new.as_ref().unwrap().position();
    let p = at(e, (1554.0, 700.0));
    go(e, p);
    wheel(e, -3.0);
    e.draw();
    assert!(e.whats_new.as_ref().unwrap().position() > before);
    evidence.action(
        "notices.release_notes_scroll",
        "pointer wheel advanced the source release notes",
    );
    let [x, y, w, h] = button;
    let p = at(e, (x + w / 2.0, y + h / 2.0));
    click(e, p);
    assert!(e.whats_new.is_none());
    evidence.action(
        "notices.release_notes_close",
        "GOT IT closed the open release notes",
    );
}

fn context_review_resize(e: &mut Editing, host: &Host, evidence: &mut ContextEvidence<'_>) {
    let (x, y) = (art::W - 27.0, art::H - 27.0);
    assert_eq!(e.hit(x, y), Some(Target::Grip));
    evidence.image(e, "resize_grip", [art::W - 55.0, art::H - 55.0, 55.0, 55.0]);
    let p = at(e, (x, y));
    let original = e.width;
    let pending = host.resizes.load(Ordering::Relaxed);
    go(e, p);
    press(e);
    assert!(e.resizing.is_some());
    let movement = if original >= 3840 { -60.0 } else { 60.0 };
    go(
        e,
        Point {
            x: p.x + movement,
            y: p.y,
        },
    );
    e.grip();
    assert_eq!(host.resizes.load(Ordering::Relaxed), pending + 1);
    assert_ne!(e.width, original);
    release(e);
    evidence.action(
        "resize_grip",
        format!("real host resize {} -> {}", original, e.width),
    );
}

#[test]
#[ignore = "writes native contextual source witnesses"]
fn native_context_replay() {
    let root = std::path::PathBuf::from(std::env::var_os("CA72_NATIVE_REVIEW").unwrap());
    let dir = tempfile::tempdir().unwrap();
    for name in ["Evening Bass", "Broadcast Keys"] {
        Library::at(dir.path().to_owned())
            .save(
                name,
                vec![("cutoff".into(), 5.0)],
                Some(vec!["review".into()]),
            )
            .unwrap();
    }
    for width in [1380, 3840] {
        let directory = root.join(width.to_string()).join("context-rows");
        let mut evidence = ContextEvidence::new(&directory);
        let (mut e, host, _) = editing_for_api(
            Ca72Params::default(),
            Library::at(dir.path().to_owned()),
            PluginApi::Standalone,
        );
        e.fit(1.0, width, width);
        e.draw();
        context_review_rail(&mut e, &mut evidence);
        context_review_notices(&mut e, &mut evidence);
        context_review_fx(width, &mut evidence);
        context_review_resize(&mut e, &host, &mut evidence);
        let (mut drawer, _, _) = editing_for_api(
            Ca72Params::default(),
            Library::at(dir.path().to_owned()),
            PluginApi::Standalone,
        );
        drawer.fit(1.0, width, width);
        drawer.draw();
        context_review_drawer(&mut drawer, width, &mut evidence);
        let (mut e, host, _) = editing_for_api(
            Ca72Params::default(),
            Library::at(dir.path().to_owned()),
            PluginApi::Standalone,
        );
        e.fit(1.0, width, width);
        e.draw();
        context_review_modulation(&mut e, &host, &mut evidence);
        context_review_displays(&mut e, &host, &mut evidence);
        context_review_settings(&mut e, &mut evidence);
    }
}

fn context_fx_menu(
    e: &mut Editing,
    evidence: &mut ContextEvidence<'_>,
    target: fx_ui::FxTarget,
    action: Item,
    id: &str,
) {
    let p = at(e, fx_ui::centre(target));
    right_click(e, p);
    let (_, _, label, [l, t, r, b], enabled, _) = e
        .learning
        .replay_rows(e.renderer.fonts())
        .into_iter()
        .find(|row| row.1 == action)
        .expect(id);
    assert!(enabled, "{label}");
    evidence.image(e, id, [l, t, r - l, b - t]);
    replay_menu_at(e, |item| item == action);
}

fn context_fx_hit(e: &Editing, wanted: fx_ui::FxTarget) -> [f64; 4] {
    let list = e.fx_scene.list.as_ref().expect("source chooser");
    let (x, y, w, h) = fx_ui::list_rect(list);
    let mut bounds = [f64::INFINITY, f64::INFINITY, 0.0_f64, 0.0_f64];
    for dy in (0..h as usize).step_by(3) {
        for dx in (0..w as usize).step_by(3) {
            let (u, v) = (x + dx as f64, y + dy as f64);
            if e.fx_scene.hit(u, v) == Some(wanted) {
                bounds[0] = bounds[0].min(u);
                bounds[1] = bounds[1].min(v);
                bounds[2] = bounds[2].max(u);
                bounds[3] = bounds[3].max(v);
            }
        }
    }
    let [l, t, r, b] = bounds;
    assert!(l < r && t < b, "{wanted:?}");
    assert_eq!(e.fx_scene.hit((l + r) / 2.0, (t + b) / 2.0), Some(wanted));
    [l, t, r - l, b - t]
}

fn prove_fx_press(
    e: &mut Editing,
    evidence: &mut ContextEvidence<'_>,
    target: fx_ui::FxTarget,
    id: &str,
) {
    let [x, y, w, h] = context_fx_hit(e, target);
    evidence.image(e, id, [x, y, w, h]);
    let p = at(e, (x + w / 2.0, y + h / 2.0));
    click(e, p);
    e.draw();
}

fn context_review_fx(width: u32, evidence: &mut ContextEvidence<'_>) {
    use crate::fx_view::{Effects, FxAction, Health};
    use fx_ui::FxTarget;
    let (mut e, fake) = editing_effects();
    e.fit(1.0, width, width);
    fake.parameters(0, &["Mix", "Time", "Feedback"]);
    lower_open(&mut e, Rail::Effects, BarTarget::Fx);
    context_fx_menu(
        &mut e,
        evidence,
        FxTarget::Name(0),
        Item::Fx(FxAction::Parameters(0)),
        "fx_browser.all_parameters",
    );
    assert!(e.fx_scene.list.as_ref().unwrap().find.is_some());
    evidence.action(
        "fx_browser.all_parameters",
        "source parameter catalogue opened",
    );
    prove_fx_press(
        &mut e,
        evidence,
        FxTarget::Filter(true),
        "fx_browser.pinned_parameters",
    );
    assert!(
        e.fx_scene
            .list
            .as_ref()
            .unwrap()
            .find
            .as_ref()
            .unwrap()
            .pinned
    );
    evidence.action(
        "fx_browser.pinned_parameters",
        "source filter switched to pinned parameters",
    );
    let [x, y, w, h] = context_fx_hit(&e, FxTarget::Filter(false));
    let p = at(&e, (x + w / 2.0, y + h / 2.0));
    click(&mut e, p);
    e.draw();
    let list = e.fx_scene.list.as_ref().unwrap();
    let row = list.rows.iter().position(|row| row.name == "Mix").unwrap();
    prove_fx_press(
        &mut e,
        evidence,
        FxTarget::Row(row),
        "fx_browser.parameter_row",
    );
    assert!(
        effects_done(&mut e, &fake, 1)
            .iter()
            .any(|command| command.starts_with("pin "))
    );
    assert!(
        fake.pins()
            .unwrap()
            .iter()
            .any(|pin| pin.slot == 0 && pin.id == 0)
    );
    evidence.action(
        "fx_browser.parameter_row",
        "clicking the source parameter row pinned Mix",
    );
    assert!(keyed(&mut e, Key::Escape));
    assert!(
        !e.fx_view.list_open(),
        "Escape closed the source parameter catalogue"
    );
    e.draw();
    let p = at(&e, fx_ui::centre(FxTarget::Pin(0, 0)));
    right_click(&mut e, p);
    let unpin = e
        .learning
        .replay_rows(e.renderer.fonts())
        .into_iter()
        .find(|row| {
            matches!(
                row.1,
                Item::Mod(crate::learning::ModItem::Unpin(_)) | Item::Fx(FxAction::Unpin(_))
            )
        });
    if let Some((_, item, _, [l, t, r, b], true, _)) = unpin {
        evidence.image(&mut e, "fx_browser.unpin", [l, t, r - l, b - t]);
        replay_menu_at(&mut e, |candidate| candidate == item);
        effects_done(&mut e, &fake, 1);
        assert!(
            !fake
                .pins()
                .unwrap()
                .iter()
                .any(|pin| pin.slot == 0 && pin.id == 0)
        );
        evidence.action(
            "fx_browser.unpin",
            "source context item removed the Mix pin",
        );
    } else {
        e.learning.close_menu();
    }

    context_fx_menu(
        &mut e,
        evidence,
        FxTarget::Name(0),
        Item::Fx(FxAction::Replace(0)),
        "fx_browser.replace",
    );
    assert_eq!(e.fx_scene.list.as_ref().unwrap().title, "REPLACE SLOT 1");
    evidence.action("fx_browser.replace", "source replacement catalogue opened");
    for order in fx_ui::FxOrder::ALL {
        let rect = context_fx_hit(&e, FxTarget::Order(order));
        evidence.image(
            &mut e,
            &format!("fx.order.{}", format!("{order:?}").to_lowercase()),
            rect,
        );
    }
    // FIND owns its preceding field and ends before the sort headings.
    let [left, top, width, height] = context_fx_hit(&e, FxTarget::Order(fx_ui::FxOrder::Name));
    let (panel_x, _, _, _) = fx_ui::list_rect(e.fx_scene.list.as_ref().unwrap());
    let x = panel_x + (left - panel_x) / 2.0;
    assert!(matches!(
        e.fx_scene.hit(x, top + height / 2.0),
        Some(FxTarget::Find(_))
    ));
    evidence.image(
        &mut e,
        "fx_browser.search",
        [panel_x + 20.0, top, left - panel_x - 30.0, height],
    );
    assert!(width > 0.0);
    let list = e.fx_scene.list.as_ref().unwrap();
    let row = list
        .rows
        .iter()
        .position(|row| row.name == "Flanger")
        .unwrap();
    prove_fx_press(
        &mut e,
        evidence,
        FxTarget::Row(row),
        "fx_browser.effect_row",
    );
    assert_eq!(effects_done(&mut e, &fake, 1), ["replace 0 Flanger"]);
    evidence.action(
        "fx_browser.effect_row",
        "selecting the Flanger row replaced actual slot 1",
    );
    context_fx_menu(
        &mut e,
        evidence,
        FxTarget::Name(1),
        Item::Fx(FxAction::Remove(1)),
        "fx_browser.remove",
    );
    assert_eq!(effects_done(&mut e, &fake, 1), ["remove 1"]);
    evidence.action("fx_browser.remove", "source menu removed slot 2");

    fake.slots.lock().unwrap()[0].health = Health::NotResponding;
    e.fx_view.poll(Instant::now() + Duration::from_secs(1));
    e.draw();
    assert_eq!(e.fx_scene.slots[0].word, Some(fx_ui::FxWord::NotResponding));
    context_fx_menu(
        &mut e,
        evidence,
        FxTarget::Name(0),
        Item::Fx(FxAction::Retry(0)),
        "fx_browser.retry",
    );
    assert_eq!(effects_done(&mut e, &fake, 1), ["retry 0"]);
    evidence.action("fx_browser.retry", "faulted source slot sent a retry");
}

fn context_drawer_text(e: &mut Editing, evidence: &mut ContextEvidence<'_>, id: &str, row: usize) {
    let [x, y, w, h] = presets_ui::native_review_text(&e.browser.drawer, id, row)
        .unwrap_or_else(|| panic!("no source text bounds for {id}"));
    let (top, _, _) = e.drawer_span().unwrap();
    evidence.image(e, id, [x, y + top, w, h]);
}

fn context_review_drawer(e: &mut Editing, width: u32, evidence: &mut ContextEvidence<'_>) {
    use presets_ui::{DrawerTarget, Edit};
    e.update = crate::update::Update::with(
        crate::update::fake::no_curl,
        crate::update::fake::no_browser,
    );
    open(e);
    let tab = in_drawer(e, presets_ui::tab_centre(presets_ui::Tab::Mine));
    click(e, tab);
    e.draw();
    let row = row_of(e, "Evening Bass");
    for id in ["preset_list.preset_name", "preset_list.preset_tags"] {
        context_drawer_text(e, evidence, id, row);
        evidence.action(
            id,
            "source row draws this field, with a single shared preset selection",
        );
    }
    let p = in_drawer(e, presets_ui::row_centre(&e.browser.drawer, row).unwrap());
    click(e, p);
    e.draw();
    assert_eq!(e.browser.bar.name, "Evening Bass");
    let centre = presets_ui::update_centre();
    assert_eq!(
        presets_ui::drawer_hit(&e.browser.drawer, centre.0, centre.1),
        Some(DrawerTarget::Update)
    );
    let (top, _, _) = e.drawer_span().unwrap();
    evidence.image(
        e,
        "presets.update",
        [centre.0 - 85.0, centre.1 + top - 21.0, 210.0, 42.0],
    );
    let p = in_drawer(e, centre);
    click(e, p);
    e.draw();
    assert_eq!(e.browser.drawer.update.text, "COULD NOT CHECK");
    evidence.action(
        "presets.update",
        "source button dispatched to a private offline update fixture",
    );
    context_drawer_text(e, evidence, "preset_list.update_status", 0);
    evidence.action(
        "preset_list.update_status",
        "shows offline result without a host parameter",
    );

    let p = in_drawer(e, presets_ui::key_centre(PresetKey::Delete));
    click(e, p);
    e.draw();
    assert!(matches!(
        e.browser.drawer.editing,
        Some(Edit::Delete { factory: false })
    ));
    context_drawer_text(e, evidence, "preset_edit.delete_message", 0);
    evidence.action(
        "preset_edit.delete_message",
        "source asks before deleting the selected private preset",
    );
    assert!(keyed(e, Key::Escape));
    assert!(e.browser.drawer.editing.is_none());

    let p = in_drawer(e, presets_ui::key_centre(PresetKey::SaveAs));
    click(e, p);
    e.draw();
    context_drawer_text(e, evidence, "preset_edit.confirm", 0);
    context_drawer_text(e, evidence, "preset_edit.cancel", 0);
    assert!(keyed(e, Key::End));
    for c in format!(" {width}").chars() {
        assert!(keyed(e, Key::Character(c.to_string())));
    }
    let chosen = e.browser.drawer.save_name.text.clone();
    assert!(keyed(e, Key::Enter));
    e.draw();
    assert_eq!(e.browser.bar.name, chosen);
    assert!(e.browser.drawer.hint.starts_with("Saved"));
    evidence.action(
        "preset_edit.confirm",
        "Enter committed the named preset in the private library",
    );
    context_drawer_text(e, evidence, "preset_edit.status", 0);
    evidence.action(
        "preset_edit.status",
        "source list displayed the successful save status",
    );

    let (x, y) = presets_ui::key_centre(PresetKey::Init);
    let (w, h) = PresetKey::Init.size();
    let (top, _, _) = e.drawer_span().unwrap();
    evidence.image(e, "presets.init", [x - w / 2.0, y + top - h / 2.0, w, h]);
    let p = in_drawer(e, (x, y));
    click(e, p);
    e.draw();
    assert_ne!(e.browser.bar.name, chosen);
    evidence.action(
        "presets.init",
        "source INIT restored fresh sound state in the private fixture",
    );

    let p = in_drawer(e, presets_ui::midi_centre());
    click(e, p);
    e.draw();
    assert!(e.learning.list);
    let member = e.learning.chosen();
    e.params
        .midi_map
        .assign(member, crate::learn::Cc { channel: 0, cc: 74 });
    e.draw();
    let list = e.browser.drawer.midi.as_ref().unwrap();
    assert_eq!(list.rows[list.chosen].assignment, "CH 1 · CC 74");
    context_drawer_text(e, evidence, "midi_list.controller_value", 0);
    evidence.action(
        "midi_list.controller_value",
        "source assigned value is rendered in the MIDI row",
    );
    context_drawer_text(e, evidence, "midi_list.reserved", 0);
    evidence.action(
        "midi_list.reserved",
        "source device-independent reservation instructions rendered",
    );
    let list = e.browser.drawer.midi.as_ref().unwrap();
    let centre =
        presets_ui::midi_action_centre(list, list.chosen, presets_ui::MidiAction::Learn).unwrap();
    let p = in_drawer(e, centre);
    click(e, p);
    e.draw();
    assert!(!e.browser.drawer.midi.as_ref().unwrap().status.is_empty());
    context_drawer_text(e, evidence, "midi_list.status", 0);
    evidence.action(
        "midi_list.status",
        "source arm transition updated the instructional status",
    );
}

fn context_review_displays(e: &mut Editing, host: &Host, evidence: &mut ContextEvidence<'_>) {
    let target = strip::centre(e.rail, StripTarget::Bar(BarTarget::Global));
    let p = at(e, target);
    click(e, p);
    e.draw();
    let (x, y, w, h) = strip::DISPLAY;
    assert_eq!(
        strip::hit(e.rail, x + w / 2.0, y + h / 2.0),
        Some(StripTarget::Display)
    );
    evidence.image(e, "global.voice_field", [x, y, w, h]);
    let p = at(e, (x + w / 2.0, y + h / 2.0));
    host.take();
    click(e, p);
    assert!(host.take().is_empty());
    evidence.action(
        "global.voice_field",
        "the source voice plot has a read-only hit",
    );

    mpe_open(e);
    assert!(e.expression_shows());
    e.params.heard.note();
    e.meters.publish_velocity(Some(0.64));
    e.params
        .lfo_patch
        .assign(
            crate::lfo::Source::Velocity,
            crate::lfo::Target::Cutoff,
            0.25,
        )
        .unwrap();
    e.draw();
    assert_eq!(e.mpe_scene.input, mpe_ui::Input::Mpe);
    assert!(!e.mpe_scene.last.is_empty());
    assert!(e.mpe_scene.modulates.1);
    for (id, (x, y, w, h)) in [
        ("exp.input", mpe_ui::INPUT),
        ("exp.last", mpe_ui::LAST),
        ("exp.response", mpe_ui::RESPONSE),
        ("exp.modulates", mpe_ui::MODULATES),
    ] {
        let centre = (x + w / 2.0, y + h / 2.0);
        assert!(mpe_ui::hit(centre.0, centre.1).is_none());
        evidence.image(e, id, [x, y, w, h]);
        let p = at(e, centre);
        host.take();
        click(e, p);
        assert!(host.take().is_empty());
        evidence.action(
            id,
            "source display rendered from received controller, note or route state; no action",
        );
    }
}

fn context_review_modulation(e: &mut Editing, host: &Host, evidence: &mut ContextEvidence<'_>) {
    use crate::learning::ModItem;
    use crate::lfo::{Source, Target as Dest};
    use ca72_panel::modulation::ring_radius;
    let index = ca72_panel::controls::index("cutoff").unwrap();
    let centre = e.renderer.arrangement().controls[index].centre();
    let jack = ca72_panel::strip::velocity::jack_at();
    let from = at(e, jack);
    let to = at(e, centre);
    go(e, from);
    press(e);
    go(e, to);
    e.draw();
    let cord = e.mod_scene.cord.as_ref().unwrap().clone();
    assert_eq!(cord.from, jack);
    assert!(cord.over.is_some());
    let left = jack.0.min(centre.0) - 25.0;
    let top = jack.1.min(centre.1) - 25.0;
    evidence.image(
        e,
        "modulation_overlay.routing_cable",
        [
            left,
            top,
            (jack.0 - centre.0).abs() + 50.0,
            (jack.1 - centre.1).abs() + 85.0,
        ],
    );
    evidence.image(
        e,
        "modulation_overlay.source",
        [jack.0 - 25.0, jack.1 - 25.0, 50.0, 50.0],
    );
    evidence.image(
        e,
        "modulation_overlay.target",
        [centre.0 - 93.0, centre.1 - 93.0, 186.0, 186.0],
    );
    for (id, result) in [
        (
            "modulation_overlay.routing_cable",
            "production drag displayed the sourced cable",
        ),
        (
            "modulation_overlay.source",
            "production velocity jack is the cord origin",
        ),
        (
            "modulation_overlay.target",
            "production hit map highlighted the destination knob",
        ),
    ] {
        evidence.action(id, result);
    }
    release(e);
    assert_eq!(
        e.params.lfo_patch.depth(Source::Velocity, Dest::Cutoff),
        Some(0.25)
    );
    e.params
        .lfo_patch
        .assign(Source::Lfo(0), Dest::Cutoff, 0.42)
        .unwrap();
    go(e, Point { x: 2.0, y: 2.0 });
    go(e, to);
    e.draw();
    let knob = e
        .mod_scene
        .knobs
        .iter()
        .find(|knob| knob.control == index)
        .unwrap();
    assert!(knob.rings.len() >= 2);
    let radius = ring_radius(knob.skirt, 0, knob.rings.len()) + 6.0;
    evidence.image(
        e,
        "modulation_overlay.assignment_ring",
        [
            centre.0 - radius,
            centre.1 - radius,
            2.0 * radius,
            2.0 * radius,
        ],
    );
    evidence.action(
        "modulation_overlay.assignment_ring",
        "per-knob source depth rings confirmed after real route",
    );
    if let Some((content, x, y)) = e.scene.tip.clone() {
        let tip = art::tip(e.renderer.fonts(), x, y, &content, e.renderer.text_size());
        let [l, t, r, b] = tip.bounds;
        evidence.image(
            e,
            "modulation_overlay.tooltip",
            [tip.origin.0 + l, tip.origin.1 + t, r - l, b - t],
        );
        evidence.action(
            "modulation_overlay.tooltip",
            "production pointer hover displayed its fitted tooltip",
        );
    }

    right_click(e, to);
    let remove = e
        .learning
        .replay_rows(e.renderer.fonts())
        .into_iter()
        .find(|row| matches!(row.1, Item::Mod(ModItem::RemoveAll(_))));
    if let Some((_, item @ Item::Mod(ModItem::RemoveAll(source)), _, [l, t, r, b], true, _)) =
        remove
    {
        evidence.image(e, "modulation_overlay.remove_all", [l, t, r - l, b - t]);
        replay_menu_at(e, |choice| choice == item);
        assert_eq!(e.params.lfo_patch.count(source), 0);
        evidence.action(
            "modulation_overlay.remove_all",
            "source context menu dispatched removal of its assignments",
        );
    } else {
        e.learning.close_menu();
    }

    let p = at(
        e,
        art::tempo_key_at(e.renderer.arrangement(), art::TempoKey::Midi),
    );
    click(e, p);
    e.draw();
    let mark = e.scene.marks.iter().find(|mark| {
        (mark.rect[0]..=mark.rect[2]).contains(&centre.0)
            && (mark.rect[1]..=mark.rect[3]).contains(&centre.1)
    });
    if let Some(mark) = mark {
        let [l, t, r, b] = mark.rect;
        evidence.image(e, "modulation_overlay.midi_map_mark", [l, t, r - l, b - t]);
        evidence.action(
            "modulation_overlay.midi_map_mark",
            "source MIDI mode drew this mapped control mark",
        );
    }
    click(e, p);
    assert!(!e.mapping_on());

    go(e, to);
    e.mouse(MouseEvent::ButtonPressed {
        button: MouseButton::Left,
        modifiers: Modifiers::CONTROL,
    });
    release(e);
    assert!(
        e.knob_entry
            .as_ref()
            .is_some_and(|entry| entry.is_value_of(index))
    );
    e.draw();
    if let Some(field) = e.scene.entry.as_ref() {
        let [l, t, r, b] = field.bounds;
        evidence.image(e, "modulation_overlay.value_entry", [l, t, r - l, b - t]);
    }
    host.take();
    for c in "-2.5".chars() {
        assert!(keyed(e, Key::Character(c.to_string())));
    }
    assert!(keyed(e, Key::Enter));
    assert!(e.knob_entry.is_none());
    assert!(
        host.take()
            .iter()
            .any(|call| matches!(call,Call::Set(ptr,_) if *ptr==e.params.cutoff.as_ptr()))
    );
    evidence.action(
        "modulation_overlay.value_entry",
        "Control-click opened exact entry and committed one cutoff value",
    );
}

fn context_settings_press(
    e: &mut Editing,
    evidence: &mut ContextEvidence<'_>,
    item: Item,
    id: &str,
) {
    let p = at(
        e,
        strip::centre(e.rail, StripTarget::Bar(BarTarget::Settings)),
    );
    click(e, p);
    let (_, _, _, [l, t, r, b], enabled, _) = e
        .learning
        .replay_rows(e.renderer.fonts())
        .into_iter()
        .find(|row| row.1 == item)
        .expect(id);
    assert!(enabled, "{id}");
    evidence.image(e, id, [l, t, r - l, b - t]);
    replay_menu_at(e, |candidate| candidate == item);
}

fn context_review_settings(e: &mut Editing, evidence: &mut ContextEvidence<'_>) {
    e.set_frequency_dials(Law::Hardware);
    context_settings_press(
        e,
        evidence,
        Item::Dials(Law::Semitones),
        "settings.dials_semitones",
    );
    assert_eq!(e.settings.frequency, Law::Semitones);
    evidence.action(
        "settings.dials_semitones",
        "source settings restored the semitone law",
    );
    e.set_lettering(Lettering::Large);
    context_settings_press(
        e,
        evidence,
        Item::Lettering(Lettering::Standard),
        "settings.lettering_standard",
    );
    assert_eq!(e.settings.lettering, Lettering::Standard);
    evidence.action(
        "settings.lettering_standard",
        "source settings restored standard lettering",
    );
    e.set_ticks_titles(TicksTitles::Quiet);
    context_settings_press(
        e,
        evidence,
        Item::TicksTitles(TicksTitles::Standard),
        "settings.print_standard",
    );
    assert_eq!(e.settings.ticks_titles, TicksTitles::Standard);
    evidence.action(
        "settings.print_standard",
        "source settings restored ticks and titles",
    );
    e.keep_settings(Change::Agents(true));
    context_settings_press(e, evidence, Item::Agents(false), "settings.agents_off");
    assert!(!e.settings.agents);
    evidence.action(
        "settings.agents_off",
        "source settings turned off the isolated agent option",
    );
}
