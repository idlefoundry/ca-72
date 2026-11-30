/// Capture production drawer hit zones. The inventory has one template for
/// populated rows, so the fixture picks a named row from a private library.
fn native_drawer_press(
    e: &mut Editing,
    dir: &std::path::Path,
    receipts: &mut std::fs::File,
    id: &str,
    centre: (f64, f64),
    expected: presets_ui::DrawerTarget,
) {
    use resvg::tiny_skia::IntRect;
    use std::io::Write;

    let hit = |x, y| presets_ui::drawer_hit(&e.browser.drawer, x, y) == Some(expected);
    let (x, y) = centre;
    assert!(hit(x, y), "{id} source hit");
    let edge = |dx, dy| {
        let (mut inside, mut outside) = (0., 1.);
        while outside < 3108. && hit(x + dx * outside, y + dy * outside) {
            inside = outside;
            outside *= 2.;
        }
        while outside - inside > 0.5 {
            let between = (inside + outside) / 2.;
            if hit(x + dx * between, y + dy * between) {
                inside = between;
            } else {
                outside = between;
            }
        }
        inside
    };
    let p = in_drawer(e, (x - edge(-1., 0.), y - edge(0., -1.)));
    let q = in_drawer(e, (x + edge(1., 0.), y + edge(0., 1.)));
    let centre_point = in_drawer(e, centre);
    let [l, t, r, b] = [
        p.x.ceil() as u32,
        p.y.ceil() as u32,
        q.x.floor() as u32,
        q.y.floor() as u32,
    ];
    let frame = window_frame(e);
    let rect = IntRect::from_ltrb(
        l as i32,
        t as i32,
        r.min(frame.width()) as i32,
        b.min(frame.height()) as i32,
    )
    .expect("drawer element in native window");
    let tile = frame
        .clone_rect(rect)
        .expect("source hit reaches composed frame");
    let name = format!("{id}.png");
    tile.save_png(dir.join(&name)).unwrap();
    writeln!(
        receipts,
        "{id}\t{l}\t{t}\t{}\t{}\t{name}",
        rect.right(),
        rect.bottom()
    )
    .unwrap();
    click(e, centre_point);
    e.draw();
}

fn native_drawer_replay(e: &mut Editing, path: &std::path::Path, hits: &mut std::fs::File) {
    use presets_ui::{DrawerTarget as Target, Edit, FieldId, MidiAction, Tab};
    use std::io::Write;

    let dir = path.join("drawer-rows");
    std::fs::create_dir_all(&dir).unwrap();
    let mut receipts = std::fs::File::create(path.join("drawer-rows.tsv")).unwrap();
    writeln!(receipts, "id\tleft\ttop\tright\tbottom\tasset").unwrap();
    let mut input = |e: &mut Editing, id, centre, target| {
        native_drawer_press(e, &dir, &mut receipts, id, centre, target);
    };
    let mut observed = |id, result| writeln!(hits, "{id}\tvalidated pointer\t{result}").unwrap();

    open(e);
    for (tab, id) in [
        (Tab::Factory, "presets.factory"),
        (Tab::Favourites, "presets.favourites"),
        (Tab::All, "presets.all"),
        (Tab::Mine, "presets.mine"),
    ] {
        input(e, id, presets_ui::tab_centre(tab), Target::Tab(tab));
        assert_eq!(presets_ui::tab_of(&e.browser.drawer), tab);
        observed(id, "source tab and result set selected");
    }
    let chip = e
        .browser
        .drawer
        .chips
        .iter()
        .position(|(tag, _)| tag.eq_ignore_ascii_case("bass"))
        .unwrap();
    let centre = presets_ui::chip_centre(&e.browser.drawer, chip).unwrap();
    input(e, "preset_list.tag_chip", centre, Target::Chip(chip));
    assert!(e.browser.drawer.chips[chip].1);
    observed("preset_list.tag_chip", "bass filter selected");
    let row = row_of(e, "Evening Bass");
    let centre = presets_ui::star_centre(&e.browser.drawer, row).unwrap();
    let marked = e.browser.drawer.rows[row].favorite;
    input(e, "preset_list.star", centre, Target::Star(row));
    assert_ne!(e.browser.drawer.rows[row].favorite, marked);
    observed("preset_list.star", "result favourite changed");
    input(
        e,
        "presets.search",
        presets_ui::search_centre(),
        Target::Field(FieldId::Search),
    );
    assert_eq!(e.browser.drawer.focus, Some(FieldId::Search));
    assert!(keyed(e, Key::Character("E".into())));
    assert_eq!(e.browser.drawer.search.text, "E");
    observed("presets.search", "search took focus and query");
    let row = row_of(e, "Evening Bass");
    let centre = presets_ui::row_centre(&e.browser.drawer, row).unwrap();
    input(e, "preset_list.row", centre, Target::Row(row));
    assert_eq!(e.browser.bar.name, "Evening Bass");
    observed("preset_list.row", "source preset selected");

    for (key, edit, id) in [
        (PresetKey::Rename, Edit::Rename, "presets.rename"),
        (PresetKey::Tags, Edit::Tags, "presets.tags"),
        (
            PresetKey::Delete,
            Edit::Delete { factory: false },
            "presets.delete",
        ),
        (PresetKey::SaveAs, Edit::Save, "presets.save_as"),
    ] {
        input(e, id, presets_ui::key_centre(key), Target::Key(key));
        assert_eq!(e.browser.drawer.editing, Some(edit));
        observed(id, "expected source workflow opened");
        let fields: &[(FieldId, &str)] = match edit {
            Edit::Rename => &[(FieldId::Edit, "preset_edit.edit_field")],
            Edit::Save => &[
                (FieldId::SaveName, "preset_edit.save_name"),
                (FieldId::SaveTags, "preset_edit.save_tags"),
            ],
            _ => &[],
        };
        for &(field, id) in fields {
            let centre = presets_ui::field_centre(&e.browser.drawer, field).unwrap();
            input(e, id, centre, Target::Field(field));
            assert_eq!(e.browser.drawer.focus, Some(field));
            observed(id, "source edit field took focus");
        }
        assert!(keyed(e, Key::Escape));
        assert!(e.browser.drawer.editing.is_none());
        if edit == Edit::Rename {
            observed("preset_edit.cancel", "Escape cancelled the rename");
        }
    }
    for (key, id, hint) in [
        (
            PresetKey::Revert,
            "presets.revert",
            "Only a factory preset you changed",
        ),
        (
            PresetKey::Restore,
            "presets.restore",
            "No factory preset was deleted",
        ),
    ] {
        input(e, id, presets_ui::key_centre(key), Target::Key(key));
        assert!(
            e.browser.drawer.hint.starts_with(hint),
            "{id}: {}",
            e.browser.drawer.hint
        );
        observed(id, hint);
    }

    input(
        e,
        "presets.midi_learn",
        presets_ui::midi_centre(),
        Target::Key(PresetKey::MidiLearn),
    );
    assert!(e.learning.list);
    observed("presets.midi_learn", "opened source MIDI list");
    let map = e.params.midi_map.clone();
    let list = e.browser.drawer.midi.as_ref().unwrap();
    let row = (list.first..(list.first + 2))
        .find(|&row| row != list.chosen)
        .unwrap();
    let centre = presets_ui::midi_row_centre(list, row).unwrap();
    input(e, "midi_list.row", centre, Target::MidiRow(row));
    assert_eq!(e.browser.drawer.midi.as_ref().unwrap().chosen, row);
    observed("midi_list.row", "pointer selected MIDI row");
    let control = e.learning.chosen();
    for (action, id) in [
        (MidiAction::Learn, "midi_list.learn"),
        (MidiAction::Cancel, "midi_list.cancel"),
        (MidiAction::Remove, "midi_list.remove"),
    ] {
        if action == MidiAction::Remove {
            map.assign(control, crate::learn::Cc { channel: 0, cc: 74 });
            e.draw();
        }
        let list = e.browser.drawer.midi.as_ref().unwrap();
        let centre = presets_ui::midi_action_centre(list, row, action).unwrap();
        input(e, id, centre, Target::MidiAction(row, action));
        match action {
            MidiAction::Learn => assert_eq!(map.armed(), Some(control)),
            MidiAction::Cancel => assert_eq!(map.armed(), None),
            MidiAction::Remove => assert_eq!(map.assignment(control), None),
        }
        observed(id, "production MIDI map reflected requested action");
    }
    input(
        e,
        "presets.close",
        presets_ui::key_centre(PresetKey::Close),
        Target::Key(PresetKey::Close),
    );
    assert!(!e.browser.open);
    observed("presets.close", "source drawer closed");
}
