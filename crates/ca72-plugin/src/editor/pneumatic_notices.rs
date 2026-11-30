fn notice_crop(book: &Witness, e: &mut Editing, name: &str, bounds: Bounds) {
    let area = pixels(e, bounds);
    window_frame(e)
        .clone_rect(area)
        .unwrap()
        .save_png(book.folder.join(format!("{name}.png")))
        .unwrap();
}

fn layer_bounds(e: &Editing, layer: art::Layer) -> Bounds {
    let (x, y) = layer.origin;
    let [l, t, r, b] = layer.bounds;
    let height = f64::from(e.physical_height()) / e.renderer.scale();
    [
        (x + l).max(0.),
        (y + t).max(0.),
        (x + r).min(art::W),
        (y + b).min(height),
    ]
}

#[test]
#[ignore = "writes local pixel and dispatch evidence for source notices"]
fn pneumatic_notices_witness() {
    use crate::update::{RELEASES, fake};
    use nih_plug::context::process::TestProcessContext;
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let scratch = tempfile::tempdir().unwrap();
    for width in [1380, 3840] {
        let (mut e, host, params) = editing_for_api(
            Ca72Params::default(),
            Library::at(scratch.path().join("presets")),
            PluginApi::Standalone,
        );
        e.fit(1., width, width);
        let context =
            TestProcessContext::<crate::Ca72>::new(params.clone(), 48_000., ProcessMode::Realtime);
        assert!(context.automate(
            params.quality.as_ptr(),
            params.quality.preview_normalized(QualityMode::Ultra),
        ));
        e.motion = Motion::at(QualityMode::Ultra, 0.18);
        e.settings.ultra_note_read = true;
        let mut book = Witness::new(&root, width, "notices");
        for expanded in [true, false] {
            params.editor_panel.store(expanded, Ordering::Relaxed);
            e.set_panel_height(expanded);
            let view = if expanded { "expanded" } else { "compact" };
            let rest = window_frame(&mut e).clone();
            assert_eq!(e.expanded(), expanded);
            e.show_release_notes(
                crate::whats_new::assemble(Some("0.2.3"), crate::update::VERSION).unwrap(),
            );
            e.draw();
            let notes = e.whats_new.as_ref().unwrap();
            let body = notes.text_bounds();
            let [x, y, w, h] = notes.button();
            let button = window_bounds((x, y, w, h));
            let track = notes.scroll_bounds().expect("combined notes scroll");
            let delta = shown_delta(&mut e, &rest, body);
            book.source(
                "notices.release_notes",
                view,
                "shown",
                "release notes text",
                body,
                delta,
                "source row only: modal text strip",
            );
            notice_crop(&book, &mut e, &format!("notes-{view}"), body);

            let p = at(&e, (x + w / 2., y + h + 1.));
            click(&mut e, p);
            assert_eq!(e.whats_new.as_ref().unwrap().position(), 0);
            let before = window_frame(&mut e).clone();
            let p = at(&e, ((track[0] + track[2]) / 2., track[3] - 2.));
            click(&mut e, p);
            assert!(e.whats_new.as_ref().unwrap().position() > 0);
            let delta = shown_delta(&mut e, &before, track);
            book.source(
                "notices.release_notes_scroll",
                view,
                "scrolled",
                "release scrollbar",
                track,
                delta,
                "pointer paged the source scrollbar",
            );
            notice_crop(&book, &mut e, &format!("notes-scroll-{view}"), body);

            let before = window_frame(&mut e).clone();
            notice_crop(&book, &mut e, &format!("notes-close-{view}"), button);
            let p = at(&e, center(button));
            click(&mut e, p);
            assert!(e.whats_new.is_none());
            let delta = shown_delta(&mut e, &before, button);
            book.source(
                "notices.release_notes_close",
                view,
                "dismissed",
                "GOT IT pointer",
                button,
                delta,
                "inside closed the modal and an underside click did not",
            );

            let state = scratch.path().join(format!("{width}-{view}.toml"));
            e.settings_file = Some(state.clone());
            e.settings.ultra_note_read = false;
            e.ultra_note = true;
            let layer = ca72_panel::learn::note(e.renderer.fonts(), &e.ultra_note());
            let full_bottom = layer.origin.1 + layer.bounds[3];
            assert!(full_bottom <= f64::from(e.physical_height()) / e.renderer.scale());
            let picture = layer_bounds(&e, layer);
            let before = window_frame(&mut e).clone();
            notice_crop(&book, &mut e, &format!("ultra-{view}"), picture);
            let (x, y) = if expanded {
                (80., art::H - 30.)
            } else {
                e.renderer.arrangement().controls[ca72_panel::controls::index("cutoff").unwrap()]
                    .centre()
            };
            let p = at(&e, (x, y));
            host.take();
            click(&mut e, p);
            assert!(!e.ultra_note && e.settings.ultra_note_read);
            assert!(Settings::read(&state).ultra_note_read && host.take().is_empty());
            let delta = shown_delta(&mut e, &before, picture);
            let target = editor_window_bounds(e.renderer.top(), expanded);
            book.source(
                "notices.ultra_notice_dismiss",
                view,
                "read persisted",
                "viewport consumes click",
                target,
                delta,
                &format!(
                    "local notice crop {picture:?}; read persisted and panel received no input"
                ),
            );
        }

        params.editor_panel.store(true, Ordering::Relaxed);
        e.set_panel_height(true);
        e.settings_file = None;
        go(&mut e, Point { x: 2., y: 2. });
        e.realtime.read = stood::through_rtkit;
        let before = window_frame(&mut e).clone();
        e.realtime.read = stood::no_rtkit;
        e.draw();
        let (caption, x, y) = e.scene.tip.clone().unwrap();
        assert!(caption.starts_with("AUDIO NOT REAL-TIME"));
        let tip = art::tip(e.renderer.fonts(), x, y, &caption, e.renderer.text_size());
        let (tempo, _, _, _) = art::tempo_window(e.renderer.arrangement().plate_at());
        assert!(x + tip.bounds[0] > art::W - tempo && x + tip.bounds[2] < tempo);
        assert!(y + tip.bounds[1] >= 0. && y + tip.bounds[3] <= art::TOP);
        let picture = layer_bounds(&e, tip);
        let delta = shown_delta(&mut e, &before, picture);
        book.source(
            "notices.realtime",
            "standalone",
            "warning",
            "source realtime notice",
            picture,
            delta,
            "source row only: RTKit failure fixture",
        );
        notice_crop(&book, &mut e, "realtime-warning", picture);
        let status = e.realtime.warning.as_ref().unwrap().row;
        crate::standalone_settings::AS_STANDALONE.with(|enabled| {
            let previous = enabled.replace(true);
            open_settings_witness(&mut e);
            enabled.set(previous);
        });
        let menu = e.learning.menu().unwrap();
        let i = menu
            .items
            .iter()
            .position(|(label, _)| label == status)
            .unwrap();
        let bounds = menu.item_bounds(e.renderer.fonts(), i).unwrap();
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "notices.settings_status",
            "settings",
            "warning",
            "source warning row",
            bounds,
            delta,
            "source row only: Audio & MIDI label while realtime warning is active",
        );
        notice_crop(&book, &mut e, "realtime-settings-row", bounds);
        e.learning.close_menu();

        e.update = Update::with(fake::no_curl, fake::browser);
        open(&mut e);
        let before = window_frame(&mut e).clone();
        let bounds = drawer_action(&mut e, presets_ui::update_centre(), DrawerTarget::Update);
        assert_eq!(e.browser.drawer.update.text, "COULD NOT CHECK");
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "presets.update",
            "library",
            "failed",
            "source update action",
            bounds,
            delta,
            "the no-network fixture changed CHECK FOR UPDATES to RELEASES PAGE",
        );
        let (x, y, w, h) = presets_ui::drawer_windows()[3];
        let (top, _, _) = e.drawer_span().unwrap();
        let picture = window_bounds((x, top + y, w, h));
        let delta = shown_delta(&mut e, &before, picture);
        notice_crop(&book, &mut e, "update-status", picture);
        drawer_action(&mut e, presets_ui::update_centre(), DrawerTarget::Update);
        assert_eq!(fake::opened(), [RELEASES.to_owned()]);
        for name in ["notices.update", "preset_list.update_status"] {
            book.source(
                name,
                "library",
                "error and releases-page",
                "source update status display",
                picture,
                delta,
                "source row only: status emitted by the same update action",
            );
        }
    }
}
