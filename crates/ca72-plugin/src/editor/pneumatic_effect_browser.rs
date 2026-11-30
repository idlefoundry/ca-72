use crate::fx_view::{Effects, FxAction, Health, fake::Fake};
use ca72_panel::strip::fx::{self, FxList, FxTarget};

fn wait_list(e: &mut Editing, wanted: impl Fn(&FxList) -> bool) {
    let end = Instant::now() + Duration::from_secs(4);
    loop {
        e.draw();
        if e.fx_scene.list.as_ref().is_some_and(&wanted) {
            return;
        }
        assert!(Instant::now() < end, "{:?}", e.fx_scene.list);
        std::thread::sleep(Duration::from_millis(5));
    }
}

fn named_row(e: &Editing, name: &str) -> (usize, (f64, f64)) {
    let list = e.fx_scene.list.as_ref().unwrap();
    let row = list
        .rows
        .iter()
        .position(|r| r.name == name && r.count.is_none())
        .unwrap();
    (row, fx::row_centre(list, row))
}

fn effect_menu(e: &mut Editing, book: &Witness, xy: (f64, f64), item: Item) -> MenuRow {
    let p = at(e, xy);
    right_click(e, p);
    let row = menu_rows(e, book, "effect-action")
        .into_iter()
        .find(|row| row.action == item)
        .unwrap_or_else(|| panic!("missing source row for {item:?}"));
    choose_item(e, item);
    e.draw();
    row
}

#[test]
#[ignore = "writes real FX browser and pin state witnesses"]
fn pneumatic_effect_browser_witness() {
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    for width in [1380, 3840] {
        let (mut e, _, _) = editing_standalone();
        let fake = Fake::with(&["Chorus", "Hall"], &["Plate", "Flanger"]);
        fake.parameters(0, &["Mix", "Rate", "Depth", "Tone", "Width"]);
        fake.pin(0, 0).unwrap();
        fake.touched.lock().unwrap().insert(0, vec![0]);
        fake.take();
        e.use_effects(FxView::new(Some(fake.clone())));
        e.fit(1., width, width);
        lower_open(&mut e, Rail::Effects, BarTarget::Fx);
        let mut book = Witness::new(&root, width, "effect-browser");
        let xy = fx::centre(FxTarget::Name(0));
        let p = at(&e, xy);
        right_click(&mut e, p);
        choose_item(&mut e, Item::Fx(FxAction::Parameters(0)));
        wait_list(&mut e, |list| {
            list.rows.iter().any(|row| row.name == "Depth")
        });

        for (pinned, col, id) in [
            (true, 51., "fx_browser.pinned_parameters"),
            (false, 44., "fx_browser.all_parameters"),
        ] {
            let list = e.fx_scene.list.as_ref().unwrap();
            let xy = fx::find_at(list, col);
            let before = window_frame(&mut e).clone();
            let bounds = fx_action(&mut e, xy, FxTarget::Filter(pinned));
            let list = e.fx_scene.list.as_ref().unwrap();
            assert_eq!(list.find.as_ref().unwrap().pinned, pinned);
            assert_eq!(list.rows.iter().any(|row| row.name == "Depth"), !pinned);
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                id,
                "parameters",
                "selected",
                "source parameter filter",
                bounds,
                delta,
                "pointer selected the filter and updated the displayed rows",
            );
        }

        let old = window_frame(&mut e).clone();
        let (row, xy) = named_row(&e, "Depth");
        let bounds = fx_action(&mut e, xy, FxTarget::Row(row));
        assert_eq!(effects_done(&mut e, &fake, 1), ["pin 0 2"]);
        wait_list(&mut e, |list| list.note == "2 OF 4 PINNED");
        let list = e.fx_scene.list.as_ref().unwrap();
        assert!(
            list.rows
                .iter()
                .any(|r| r.name == "Depth" && r.pinned.is_some())
        );
        let status = fx::list_status_bounds(list);
        let delta = shown_delta(&mut e, &old, bounds);
        for id in ["fx_browser.parameter_row", "fx_browser.pin"] {
            book.source(
                id,
                "parameters",
                "pinned",
                "parameter row / pin conditional alias",
                bounds,
                delta,
                "the actual parameter row pinned Depth through the backend",
            );
        }
        let delta = shown_delta(&mut e, &old, status);
        book.source(
            "fx_browser.status",
            "parameters",
            "2 OF 4 PINNED",
            "source header status",
            status,
            delta,
            "source row only: live count changed after pinning",
        );
        book.save("two-pins", window_frame(&mut e));

        let (row, xy) = named_row(&e, "Depth");
        let old = window_frame(&mut e).clone();
        let bounds = fx_action(&mut e, xy, FxTarget::Row(row));
        assert_eq!(effects_done(&mut e, &fake, 1), ["unpin 1"]);
        wait_list(&mut e, |list| list.note == "1 OF 4 PINNED");
        let delta = shown_delta(&mut e, &old, bounds);
        book.source(
            "fx_browser.unpin",
            "parameters",
            "unpinned",
            "parameter row / unpin conditional alias",
            bounds,
            delta,
            "the already-pinned row removed that exact pin",
        );
        assert!(keyed(&mut e, Key::Escape));
        e.draw();

        let xy = fx::pin_at(0, 0);
        let row = effect_menu(&mut e, &book, xy, Item::Mod(ModItem::Repin(0)));
        wait_list(&mut e, |list| {
            list.title == "REPLACE MIX" && list.rows.iter().any(|r| r.name == "Width")
        });
        let (r, xy) = named_row(&e, "Width");
        fx_action(&mut e, xy, FxTarget::Row(r));
        assert_eq!(effects_done(&mut e, &fake, 1), ["repin 0 4"]);
        assert!(
            fake.pins
                .lock()
                .unwrap()
                .iter()
                .any(|p| p.id == 4 && p.target == 0)
        );
        book.row(
            &row,
            "effect-pin-menu",
            "opened replacement and retained the same backend target",
        );
        assert!(keyed(&mut e, Key::Escape));
        e.draw();

        fake.pins.lock().unwrap()[0].steps = 4;
        e.fx_view.poll(Instant::now() + Duration::from_secs(1));
        e.draw();
        let xy = fx::pin_at(0, 0);
        let bounds = live_hit_box(xy, |x, y| e.fx_scene.hit(x, y) == Some(FxTarget::Pin(0, 0)));
        let field = FxTarget::Field(0, 0);
        let xy2 = fx::centre(field);
        let value_bounds = live_hit_box(xy2, |x, y| e.fx_scene.hit(x, y) == Some(field));
        let old = window_frame(&mut e).clone();
        let p = at(&e, xy);
        go(&mut e, p);
        press(&mut e);
        go(&mut e, below(p, -60.));
        release(&mut e);
        let value = fake.pins.lock().unwrap()[0].value;
        assert_ne!(value, 0.35);
        assert!((value * 4. - (value * 4.).round()).abs() < 1e-7);
        let delta = shown_delta(&mut e, &old, bounds);
        book.source(
            "fx_browser.step",
            "rack",
            "stepped",
            "source pin when steps > 0",
            bounds,
            delta,
            "live gesture set a discrete backend value",
        );
        go(&mut e, p);
        e.draw();
        assert!(e.fx_scene.pin(0, 0).unwrap().text.is_some());
        let delta = shown_delta(&mut e, &old, value_bounds);
        book.source(
            "fx_browser.value",
            "rack",
            "pointed value",
            "same source pin's numeric display",
            value_bounds,
            delta,
            "source value field displayed the pointer-controlled pin value",
        );
        fake.take();

        fake.slots.lock().unwrap()[0].health = Health::Crashed;
        e.fx_view.poll(Instant::now() + Duration::from_secs(2));
        e.draw();
        let xy = fx::centre(FxTarget::Name(0));
        let row = effect_menu(&mut e, &book, xy, Item::Fx(FxAction::Retry(0)));
        assert_eq!(effects_done(&mut e, &fake, 1), ["retry 0"]);
        book.row(
            &row,
            "failed-effect",
            "retry reached the intended backend slot",
        );

        let row = effect_menu(&mut e, &book, xy, Item::Fx(FxAction::Remove(0)));
        assert_eq!(effects_done(&mut e, &fake, 1), ["remove 0"]);
        let names: Vec<_> = fake
            .slots
            .lock()
            .unwrap()
            .iter()
            .map(|slot| slot.name.clone())
            .collect();
        assert_eq!(names, ["Hall"]);
        book.row(
            &row,
            "effect-action",
            "remove deleted the intended backend slot",
        );
    }
}
