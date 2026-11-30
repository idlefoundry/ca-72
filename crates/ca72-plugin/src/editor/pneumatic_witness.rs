use super::*;
use crate::learning::{Item, ModItem};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};

type Bounds = [f64; 4];

mod notices {
    use super::*;
    include!("pneumatic_notices.rs");
}

mod effect_browser {
    use super::*;
    include!("pneumatic_effect_browser.rs");
}

struct Witness {
    output: BufWriter<std::fs::File>,
    width: u32,
    folder: PathBuf,
}

impl Witness {
    fn new(root: &Path, width: u32, name: &str) -> Self {
        let folder = root.join(width.to_string()).join(name);
        std::fs::create_dir_all(&folder).unwrap();
        let output = BufWriter::new(std::fs::File::create(folder.join("witness.tsv")).unwrap());
        let mut witness = Self {
            output,
            width,
            folder,
        };
        writeln!(
            witness.output,
            "id\tview\tstate\trole\tbounds\tink_pixels\tink_y\toutcome"
        )
        .unwrap();
        witness
    }

    fn save(&self, name: &str, frame: &ca72_panel::Pixmap) {
        assert_eq!(frame.width(), self.width);
        frame
            .save_png(self.folder.join(format!("{name}.png")))
            .unwrap();
    }

    fn row(&mut self, row: &MenuRow, view: &str, outcome: &str) {
        let [l, t, r, b] = row.bounds;
        writeln!(
            self.output,
            "{}\t{view}\t{}\t{:?}\t{l:.3},{t:.3},{r:.3},{b:.3}\t{}\t{},{}\t{outcome}",
            row.id, row.state, row.action, row.ink, row.ink_y.0, row.ink_y.1
        )
        .unwrap();
    }
}

#[derive(Debug)]
struct MenuRow {
    id: String,
    action: Item,
    bounds: Bounds,
    state: &'static str,
    ink: usize,
    ink_y: (u32, u32),
}

fn menu_id(item: Item, label: &str, view: &str) -> Option<String> {
    use crate::mod_wheel::Source;
    use Item::*;
    let id = match item {
        Look(Skin::Worn) => "settings.look_realistic",
        Look(Skin::Drawn) => "settings.look_classic",
        Pack(_) => "settings.installed_look",
        Lettering(ca72_panel::Lettering::Standard) => "settings.lettering_standard",
        Lettering(ca72_panel::Lettering::Large) => "settings.lettering_large",
        TicksTitles(ca72_panel::TicksTitles::Standard) => "settings.print_standard",
        TicksTitles(ca72_panel::TicksTitles::Quiet) => "settings.print_quiet",
        Dials(Law::Semitones) => "settings.dials_semitones",
        Dials(Law::Hardware) => "settings.dials_hardware",
        SizeMenu => "settings.window_size",
        Size(_) => "settings_submenu.window_size_choice",
        WhatsNew => "settings.whats_new",
        HoverCables(_) => "settings.hover_cables",
        WheelMenu(None) => "settings.wheel_source",
        WheelMenu(Some(_)) => "settings_submenu.wheel_cc_choice",
        WheelSource(Source::Cc(_)) if view.starts_with("wheel-cc") => {
            "settings_submenu.wheel_cc_choice"
        }
        WheelSource(_) => "settings_submenu.wheel_source_choice",
        MpeMenu => "settings.mpe_options",
        MpeInput(_) => "settings_submenu.mpe_input",
        TimbreRest(_) => "settings_submenu.timbre_rest",
        StandaloneSettings => "settings.audio_midi",
        Agents(true) => "settings.agents_allow",
        Agents(false) => "settings.agents_off",
        Setup(_) => "settings.agent_setup",
        Not if label.starts_with("SETUP: ") => "settings.agent_setup",
        Not if view == "settings" && label.starts_with("NOT REAL-TIME") => "notices.realtime",
        Not if view == "settings" || view == "settings-bridge" => "settings.agent_status",
        Head if view == "modulation-target" && label.contains('·') => "modulation_overlay.source",
        Head if view.starts_with("lfo-destinations") && label.contains('·') => {
            "modulation_overlay.target"
        }
        Show | Hide => "settings_submenu.quality_shutter",
        Learn => "settings_submenu.midi_learn",
        Cancel => "settings_submenu.midi_cancel",
        Remove => "settings_submenu.midi_remove",
        List => "settings_submenu.midi_list",
        Rect(n, _) => return Some(format!("osc{}_shape_mode", n + 1)),
        GlideRange(_) => "glide_range",
        BendRange(_) => "midi_bend_range",
        Mod(ModItem::Wave(n, _)) => return Some(format!("lfo{}.wave_mode", n + 1)),
        Mod(ModItem::Reverse(n)) => return Some(format!("lfo{}.reverse", n + 1)),
        Mod(ModItem::Depth(..)) => "modulation_overlay.depth",
        Mod(ModItem::Remove(..)) => "modulation_overlay.remove",
        Mod(ModItem::RemoveAll(_)) => "modulation_overlay.remove_all",
        Mod(ModItem::Assign(..)) => "modulation_overlay.assign",
        Mod(ModItem::Edges(..)) => "modulation_overlay.lfo_edges",
        Mod(ModItem::Color(..)) => "modulation_overlay.lfo_colour",
        Mod(ModItem::MacroColor(..)) => "modulation_overlay.macro_colour",
        Mod(ModItem::Rename(_)) => "modulation_overlay.macro_rename",
        Mod(ModItem::Repin(_)) => "fx_browser.repin",
        Mod(ModItem::Unpin(_)) => "fx_browser.unpin",
        Fx(crate::fx_view::FxAction::Replace(_)) => "fx_browser.replace",
        Fx(crate::fx_view::FxAction::Remove(_)) => "fx_browser.remove",
        Fx(crate::fx_view::FxAction::Retry(_)) => "fx_browser.retry",
        _ => return None,
    };
    Some(id.into())
}

fn center([l, t, r, b]: Bounds) -> (f64, f64) {
    ((l + r) * 0.5, (t + b) * 0.5)
}

pub(super) fn pixels(e: &Editing, bounds: Bounds) -> resvg::tiny_skia::IntRect {
    let [l, t, r, b] = bounds;
    let scale = e.renderer.scale();
    let left = (l * scale).ceil() as i32;
    let top = ((t - e.renderer.top()) * scale).ceil() as i32;
    let right = (r * scale).floor() as i32;
    let bottom = ((b - e.renderer.top()) * scale).floor() as i32;
    resvg::tiny_skia::IntRect::from_ltrb(left, top, right, bottom).unwrap()
}

fn menu_rows(e: &mut Editing, book: &Witness, view: &str) -> Vec<MenuRow> {
    // Clear the pointer before capturing the resting rows. It must not paint a control's tip
    // over an inactive menu row or change a label's foreground in the measurement.
    go(e, Point { x: 1.0, y: 1.0 });
    e.draw();
    let menu = e.learning.menu().expect("source menu").clone();
    let actions = e.learning.review_items().to_vec();
    let font = e.renderer.fonts();
    assert_eq!(actions.len(), menu.items.len());
    let bounds: Vec<_> = (0..actions.len())
        .map(|i| menu.item_bounds(font, i).unwrap())
        .collect();
    let frame = e.composed.as_ref().expect("source menu was rendered");
    book.save(view, frame);
    let port = editor_window_bounds(e.renderer.top(), e.expanded());
    let mut rows = Vec::new();
    for (index, ((label, enabled), item)) in menu.items.iter().zip(actions).enumerate() {
        let area @ [l, t, r, b] = bounds[index];
        let (x, y) = center(area);
        assert_eq!(menu.hit(font, x, y), Some(Some(index)), "{view} {label}");
        for (ox, oy) in [(l + 0.5, y), (r - 0.5, y), (x, t + 0.5), (x, b - 0.5)] {
            assert_eq!(menu.hit(font, ox, oy), Some(Some(index)), "{view} {label}");
        }
        for (ox, oy) in [(l - 0.5, y), (r + 0.5, y), (x, t - 0.5), (x, b + 0.5)] {
            assert_ne!(
                menu.hit(font, ox, oy),
                Some(Some(index)),
                "{view} {label} leaks"
            );
        }
        assert!(l >= port[0] && t >= port[1] && r <= port[2] + 0.01 && b <= port[3] + 0.01);
        let Some(id) = menu_id(item, label, view) else {
            continue;
        };
        // The menu paint's text lies in this row away from the frame and column rules. The
        // minimum uses the actual menu ink palette, including dim text. The blank body never
        // reaches it, so a filled row by itself cannot provide glyph evidence.
        let text = pixels(
            e,
            [l + menu.size * 0.76, t + 2.0, r - menu.size * 0.4, b - 2.0],
        );
        let mut ink = 0;
        let mut y_min = u32::MAX;
        let mut y_max = 0;
        for py in text.top() as u32..text.bottom() as u32 {
            for px in text.left() as u32..text.right() as u32 {
                let p = frame.pixel(px, py).unwrap();
                if p.red() > 77 && p.green() > 76 && p.blue() > 60 {
                    ink += 1;
                    y_min = y_min.min(py);
                    y_max = y_max.max(py);
                }
            }
        }
        assert!(ink > 5, "{view} {label}: no visible ink");
        rows.push(MenuRow {
            id,
            action: item,
            bounds: area,
            state: if menu.marked.contains(&index) {
                "selected"
            } else if *enabled {
                "enabled"
            } else {
                "disabled"
            },
            ink,
            ink_y: (y_min, y_max),
        });
    }
    for (i, &[l, t, r, b]) in bounds.iter().enumerate() {
        for &[l2, t2, r2, b2] in &bounds[i + 1..] {
            assert!(r.min(r2) - l.max(l2) < 0.001 || b.min(b2) - t.max(t2) < 0.001);
        }
    }
    rows
}

fn choose_item(e: &mut Editing, item: Item) {
    let index = e
        .learning
        .review_items()
        .iter()
        .position(|&it| it == item)
        .unwrap();
    let (x, y) = center(
        e.learning
            .menu()
            .unwrap()
            .item_bounds(e.renderer.fonts(), index)
            .unwrap(),
    );
    click(e, at(e, (x, y)));
}

fn action_outcome(e: &mut Editing, host: &Host, item: Item) -> &'static str {
    use Item::*;
    let expected_param = match item {
        Rect(n, _) => Some(
            [
                e.params.osc1_shape_mode.as_ptr(),
                e.params.osc2_shape_mode.as_ptr(),
                e.params.osc3_shape_mode.as_ptr(),
            ][n],
        ),
        GlideRange(_) => Some(e.params.glide_range.as_ptr()),
        BendRange(Some(_)) => Some(e.params.midi_bend_range.as_ptr()),
        Mod(ModItem::Wave(n, _)) => Some(e.params.lfo(n).shape_mode.as_ptr()),
        Mod(ModItem::Reverse(n)) => Some(e.params.lfo_keys(n).reverse.as_ptr()),
        _ => None,
    };
    host.take();
    choose_item(e, item);
    e.draw();
    if let Some(param) = expected_param {
        assert!(
            host.take()
                .iter()
                .any(|call| matches!(call, Call::Set(p, _) if *p == param)),
            "{item:?} sent no value for the source binding"
        );
        return "host set the bound parameter";
    }
    let map = &e.params.midi_map;
    let menu_has = |pred: fn(&Item) -> bool| e.learning.review_items().iter().any(pred);
    match item {
        Look(skin) => assert_eq!(e.renderer.look().base, skin),
        Pack(i) => assert_eq!(
            e.renderer.look().id,
            e.installed[i].look.as_ref().unwrap().id
        ),
        Lettering(lettering) => assert_eq!(e.settings.lettering, lettering),
        TicksTitles(print) => assert_eq!(e.settings.ticks_titles, print),
        Dials(law) => assert_eq!(e.settings.frequency, law),
        HoverCables(on) => assert_eq!(e.settings.hover_cables, on),
        SizeMenu => assert!(menu_has(|item| matches!(item, Size(_)))),
        Size(width) => assert_eq!(e.gripped, Some(width)),
        WhatsNew => assert!(e.whats_new.is_some()),
        StandaloneSettings => assert!(e.standalone_dialog.is_some()),
        MpeMenu => assert!(menu_has(|item| matches!(item, MpeInput(_)))),
        MpeInput(mode) => assert_eq!(e.params.mpe_mode(), mode),
        TimbreRest(rest) => assert_eq!(e.params.timbre_rest(), rest),
        WheelMenu(None) => assert!(menu_has(|item| matches!(item, WheelSource(_)))),
        WheelMenu(Some(128)) => assert!(menu_has(|item| matches!(item, WheelMenu(Some(0..128))))),
        WheelMenu(Some(_)) => assert!(menu_has(|item| matches!(item, WheelSource(_)))),
        WheelSource(src) => assert_eq!(map.wheel_source(), src),
        Show => assert!(e.settings.shutter),
        Hide => assert!(!e.settings.shutter),
        Learn => assert!(map.armed().is_some()),
        Cancel => assert!(map.armed().is_none()),
        Remove => assert!(map.assignment(learnable("cutoff")).is_none()),
        List => assert!(e.learning.list),
        BendRange(None) => assert!(e.knob_entry.is_some()),
        Mod(ModItem::Depth(..)) => assert!(e.knob_entry.is_some()),
        Mod(ModItem::Rename(n)) => {
            assert!(
                e.macro_view
                    .typing
                    .as_ref()
                    .is_some_and(|(active, _)| *active == n)
            );
        }
        Mod(ModItem::Assign(src, target)) => {
            assert!(e.params.lfo_patch.depth(src, target).is_some())
        }
        Mod(ModItem::Remove(src, target)) => {
            assert!(e.params.lfo_patch.depth(src, target).is_none())
        }
        Mod(ModItem::RemoveAll(src)) => assert_eq!(e.params.lfo_patch.count(src), 0),
        Mod(ModItem::Color(n, color)) => assert_eq!(e.settings.lfo_colors[n], color),
        Mod(ModItem::MacroColor(n, color)) => assert_eq!(e.settings.macro_colors[n], color),
        Mod(ModItem::Edges(n, edges)) => assert_eq!(e.params.lfo_patch.edges(n), edges),
        _ => panic!("missing outcome assertion for {item:?}"),
    }
    "asserted the editor or host state after pointer dispatch"
}

fn open_settings_witness(e: &mut Editing) {
    let xy = strip::centre(e.rail, StripTarget::Bar(BarTarget::Settings));
    click(e, at(e, xy));
    assert!(e.learning.menu_open());
}

fn right_on(e: &mut Editing, control: &str) {
    let i = ca72_panel::controls::index(control).unwrap();
    let xy = e.renderer.arrangement().controls[i].centre();
    right_click(e, at(e, xy));
    assert!(e.learning.menu_open(), "{control}");
}

fn restore(e: &mut Editing, baseline: Settings) {
    if e.browser.open {
        e.browser.show(false, &e.params);
        e.follow_drawer();
    }
    e.browser
        .slide_began(Instant::now() - crate::presets::SLIDE * 2);
    e.params.midi_map.cancel();
    e.learning.close_menu();
    e.learning.list = false;
    e.whats_new = None;
    e.standalone_dialog = None;
    e.knob_entry = None;
    e.end_rename(false);
    e.gripped = None;
    e.settings = baseline;
    if !e.renderer.look().uses_native_assets() {
        e.draw_in(pneumatic_look().unwrap());
    }
    e.draw();
}

fn verify_menu(
    e: &mut Editing,
    host: &Host,
    book: &mut Witness,
    view: &str,
    open_menu: impl Fn(&mut Editing),
) {
    let baseline = e.settings;
    open_menu(e);
    let rows = menu_rows(e, book, view);
    for row in rows {
        if matches!(row.action, Item::Agents(_) | Item::Setup(_)) {
            // Copying setup touches the desktop clipboard and ALLOW can start the real
            // external bridge. Their source state was captured; no external side effect
            // is initiated by the review process.
            book.row(
                &row,
                view,
                "source row only: app bridge or clipboard outcome not replayed",
            );
            continue;
        }
        if !matches!(row.action, Item::Not) {
            restore(e, baseline);
            open_menu(e);
            // Current values or a conditional MIDI binding can change between menu runs.
            let enabled = e
                .learning
                .review_items()
                .iter()
                .position(|&it| it == row.action)
                .and_then(|i| e.learning.menu().unwrap().items.get(i))
                .is_some_and(|(_, enabled)| *enabled);
            if enabled && row.state == "enabled" {
                let outcome = action_outcome(e, host, row.action);
                book.row(&row, view, outcome);
                continue;
            }
            if row.state != "enabled" && !enabled {
                let index = e
                    .learning
                    .review_items()
                    .iter()
                    .position(|&it| it == row.action);
                if index.is_some() {
                    choose_item(e, row.action);
                    assert!(
                        e.learning.menu_open(),
                        "disabled or selected row dispatched"
                    );
                    book.row(&row, view, "inactive row left the source menu open");
                    continue;
                }
            }
        }
        book.row(&row, view, "source row drawn");
    }
    restore(e, baseline);
}

#[test]
#[ignore = "writes source-positioned Pneumatic Works menu witnesses"]
fn pneumatic_context_witness() {
    use crate::lfo::Source;
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let dir = tempfile::tempdir().unwrap();
    let mut runtime = plugin_kit_standalone::spawn(
        Box::new(NoAudio),
        None,
        plugin_kit_standalone::AppOptions {
            app_id: "ca72-pneumatic-menu-review".into(),
            state_dir: dir.path().join("audio"),
            device_access: false,
        },
    )
    .unwrap();
    runtime.wait_ready(Duration::from_secs(8)).unwrap();
    plugin_kit_standalone::AppHandle::install_current(&runtime.handle());
    for width in [1380, 3840] {
        let (mut e, host, params) = editing_for_api(
            Ca72Params::default(),
            Library::at(dir.path().join("presets")),
            PluginApi::Standalone,
        );
        e.fit(1.0, width, width);
        e.draw();
        let mut book = Witness::new(&root, width, "source-menus");
        verify_menu(&mut e, &host, &mut book, "settings", open_settings_witness);
        for (name, item) in [
            ("window-size", Item::SizeMenu),
            ("wheel", Item::WheelMenu(None)),
            ("mpe", Item::MpeMenu),
        ] {
            verify_menu(&mut e, &host, &mut book, name, |e| {
                open_settings_witness(e);
                choose_item(e, item);
            });
        }
        verify_menu(&mut e, &host, &mut book, "wheel-cc-ranges", |e| {
            open_settings_witness(e);
            choose_item(e, Item::WheelMenu(None));
            choose_item(e, Item::WheelMenu(Some(128)));
        });
        for cc in (0..128).step_by(16) {
            verify_menu(
                &mut e,
                &host,
                &mut book,
                &format!("wheel-cc-{cc:03}"),
                |e| {
                    open_settings_witness(e);
                    choose_item(e, Item::WheelMenu(None));
                    choose_item(e, Item::WheelMenu(Some(128)));
                    choose_item(e, Item::WheelMenu(Some(cc)));
                },
            );
        }
        for id in [
            "osc1_waveform",
            "osc2_waveform",
            "osc3_waveform",
            "glide",
            "quality",
            "pitch_wheel",
        ] {
            verify_menu(&mut e, &host, &mut book, id, |e| right_on(e, id));
        }
        let cutoff = learnable("cutoff");
        params
            .midi_map
            .assign(cutoff, crate::learn::Cc { channel: 0, cc: 74 });
        verify_menu(&mut e, &host, &mut book, "midi-bound", |e| {
            e.params
                .midi_map
                .assign(cutoff, crate::learn::Cc { channel: 0, cc: 74 });
            right_on(e, "cutoff");
        });
        verify_menu(&mut e, &host, &mut book, "midi-armed", |e| {
            e.params.midi_map.arm(cutoff);
            right_on(e, "cutoff");
        });
        params.midi_map.cancel();
        let lfo = at(&e, strip::centre(e.rail, StripTarget::Bar(BarTarget::Lfo)));
        click(&mut e, lfo);
        for n in 0..4 {
            verify_menu(&mut e, &host, &mut book, &format!("lfo-{}", n + 1), |e| {
                let (x, y, w, h) = ca72_panel::strip::lfo::places(n).scope;
                right_click(e, at(e, (x + w / 2.0, y + h / 2.0)));
            });
            let id = format!("lfo{}_waveform", n + 1);
            verify_menu(&mut e, &host, &mut book, &id, |e| right_on(e, &id));
            verify_menu(
                &mut e,
                &host,
                &mut book,
                &format!("lfo-destinations-{}", n + 1),
                |e| {
                    let source = Source::Lfo(n);
                    e.params
                        .lfo_patch
                        .assign(source, crate::lfo::Target::Cutoff, 0.25)
                        .unwrap();
                    e.draw();
                    let (x, y, w, h) = ca72_panel::strip::lfo::places(n).screen;
                    click(e, at(e, (x + w / 2.0, y + h / 2.0)));
                },
            );
        }
        verify_menu(&mut e, &host, &mut book, "modulation-target", |e| {
            e.params
                .lfo_patch
                .assign(Source::Lfo(0), crate::lfo::Target::Cutoff, 0.25)
                .unwrap();
            right_on(e, "cutoff");
        });
        verify_menu(&mut e, &host, &mut book, "modulation-assign", |e| {
            let (x, y, w, h) = art::tempo_window(e.renderer.arrangement().plate_at());
            right_click(e, at(e, (x + w / 2.0, y + h / 2.0)));
        });
        verify_menu(&mut e, &host, &mut book, "velocity-context", |e| {
            e.params
                .lfo_patch
                .assign(Source::Velocity, crate::lfo::Target::Cutoff, 0.25)
                .unwrap();
            right_click(e, at(e, ca72_panel::strip::velocity::jack_at()));
        });
        let p = at(
            &e,
            strip::centre(e.rail, StripTarget::Bar(BarTarget::Macro)),
        );
        click(&mut e, p);
        assert!(e.macros_show());
        verify_menu(&mut e, &host, &mut book, "macro-context", |e| {
            let (x, y, w, h) = macro_ui::name_at(0);
            right_click(e, at(e, (x + w / 2.0, y + h / 2.0)));
        });
    }
    runtime.shutdown().unwrap();
}

#[test]
#[ignore = "writes native selector input and pose witnesses"]
fn pneumatic_selector_witness() {
    use ca72_panel::controls::Legends;
    use nih_plug::context::process::TestProcessContext;
    use resvg::tiny_skia::IntRect;

    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let scratch = tempfile::tempdir().unwrap();
    for width in [1380, 3840] {
        let (mut e, host, params) = editing_for_api(
            Ca72Params::default(),
            Library::at(scratch.path().join("presets")),
            PluginApi::Standalone,
        );
        e.fit(1.0, width, width);
        e.draw();
        let context =
            TestProcessContext::<crate::Ca72>::new(params.clone(), 48_000.0, ProcessMode::Realtime);
        let mapping = params.param_map();
        let folder = root.join(width.to_string()).join("selectors");
        std::fs::create_dir_all(&folder).unwrap();
        let mut log = BufWriter::new(std::fs::File::create(folder.join("selectors.tsv")).unwrap());
        writeln!(log, "id\tbinding\tpath\tdetent\tobserved_normalized").unwrap();
        let controls = e.renderer.arrangement().controls.clone();
        for (i, c) in controls.iter().enumerate() {
            let Kind::Selector(legends) = c.kind else {
                continue;
            };
            let lfo = c.place == DrawerPlace::Lfo;
            if lfo && !e.page_shows() {
                let xy = strip::centre(e.rail, StripTarget::Bar(BarTarget::Lfo));
                let p = at(&e, xy);
                click(&mut e, p);
                e.draw();
            }
            let min = *legends.places().start();
            let max = *legends.places().end();
            let binding = if c.param == "filter_mode" {
                "filter_shape"
            } else {
                c.param
            };
            let ptr = mapping.iter().find(|(id, _, _)| id == binding).unwrap().1;
            let normalized = |slot: usize| (slot - min) as f32 / (max - min) as f32;
            let set = |e: &mut Editing, slot| {
                assert!(context.automate(ptr, normalized(slot)));
                e.last_press = None;
                e.draw();
                assert!(
                    (e.value_of(i) - legends.at(slot as f64)).abs() < 0.001,
                    "{} source value",
                    c.param
                );
                host.take();
            };
            let verify = |log: &mut BufWriter<std::fs::File>, path: &str, slot: usize| {
                let calls = host.take();
                let value = calls
                    .iter()
                    .rev()
                    .find_map(|call| match call {
                        Call::Set(p, v) if *p == ptr => Some(*v),
                        _ => None,
                    })
                    .unwrap_or_else(|| panic!("{} {path} no host value: {calls:?}", c.param));
                assert!(
                    (value - normalized(slot)).abs() < 0.001,
                    "{} {path}: {value}, want {}",
                    c.param,
                    normalized(slot)
                );
                assert!(calls.iter().any(|c| *c == Call::Begin(ptr)));
                assert!(calls.iter().any(|c| *c == Call::End(ptr)));
                writeln!(log, "{}\t{binding}\t{path}\t{slot}\t{value}", c.param).unwrap();
            };
            let xy = c.centre();
            let hit = |e: &Editing, x, y| {
                if lfo {
                    ca72_panel::interact::hit_lfo(e.renderer.layout(), x, y)
                } else {
                    e.hit(x, y)
                }
            };
            assert_eq!(hit(&e, xy.0, xy.1), Some(Target::Control(i)));
            let mut poses = std::collections::BTreeSet::new();
            for slot in legends.places() {
                set(&mut e, if slot == min { max } else { min });
                let (dx, dy) = e.renderer.layout().legend_at(legends, slot);
                let p = (xy.0 + dx, xy.1 + dy);
                assert_eq!(hit(&e, p.0, p.1), Some(Target::Legend(i, slot)));
                let p = at(&e, p);
                click(&mut e, p);
                verify(&mut log, "legend click", slot);
                set(&mut e, slot);
                go(&mut e, Point { x: 2., y: 2. });
                let s = e.renderer.scale();
                let q = (46. * s).round() as u32;
                let rect = IntRect::from_xywh(
                    (xy.0 * s).round() as i32 - q as i32,
                    (xy.1 * s).round() as i32 - q as i32,
                    2 * q,
                    2 * q,
                )
                .unwrap();
                let pose = window_frame(&mut e).clone_rect(rect).unwrap();
                assert!(
                    poses.insert(pose.data().to_vec()),
                    "{} detent {slot} repeats pixels",
                    c.param
                );
                pose.save_png(folder.join(format!("{}-{slot}.png", c.param)))
                    .unwrap();
            }
            for (path, dx, dy) in [
                ("vertical accumulated drag", 0., -2.),
                ("horizontal accumulated drag", 2., 0.),
            ] {
                set(&mut e, min);
                let p = at(&e, xy);
                go(&mut e, p);
                press(&mut e);
                for step in 1..=8 {
                    let steps = f64::from(step);
                    go(
                        &mut e,
                        Point {
                            x: p.x + dx * steps,
                            y: p.y + dy * steps,
                        },
                    );
                }
                release(&mut e);
                verify(&mut log, path, min + 1);
            }
            set(&mut e, min);
            let p = at(&e, (xy.0 + 8., xy.1));
            click(&mut e, p);
            verify(&mut log, "right side click", min + 1);
            set(&mut e, max);
            let p = at(&e, (xy.0 - 8., xy.1));
            click(&mut e, p);
            verify(&mut log, "left side click", max - 1);
            set(&mut e, min);
            let p = at(&e, xy);
            go(&mut e, p);
            wheel(&mut e, 1.);
            e.end_gestures();
            verify(&mut log, "wheel up", min + 1);
            set(&mut e, max);
            let p = at(&e, xy);
            go(&mut e, p);
            wheel(&mut e, -1.);
            e.end_gestures();
            verify(&mut log, "wheel down", max - 1);
            set(&mut e, min);
            let p = at(&e, xy);
            go(&mut e, p);
            e.mouse(MouseEvent::ButtonPressed {
                button: MouseButton::Left,
                modifiers: Modifiers::CONTROL,
            });
            assert!(
                e.knob_entry
                    .as_ref()
                    .is_some_and(|entry| entry.is_value_of(i))
            );
            let text = match legends {
                Legends::Ranges => "2",
                Legends::Poles | Legends::Modes => "4",
                _ => "6",
            };
            assert!(keyed(&mut e, Key::Character(text.into())));
            assert!(keyed(&mut e, Key::Enter));
            assert!(e.knob_entry.is_none());
            verify(&mut log, "typed exact value", max);
        }
    }
}

fn difference(
    before: &ca72_panel::Pixmap,
    after: &ca72_panel::Pixmap,
    area: resvg::tiny_skia::IntRect,
) -> usize {
    before
        .clone_rect(area)
        .expect("before crop")
        .pixels()
        .iter()
        .zip(after.clone_rect(area).expect("after crop").pixels())
        .filter(|(a, b)| a != b)
        .count()
}

fn shown_delta(e: &mut Editing, before: &ca72_panel::Pixmap, bounds: Bounds) -> usize {
    let rect = pixels(e, bounds);
    let amount = difference(before, window_frame(e), rect);
    assert!(amount > 0, "no local state change inside {bounds:?}");
    amount
}

fn show_dialog(e: &mut Editing) {
    // The standalone host's request is also used by the window's menu. The rail
    // Settings -> Audio & MIDI path is independently driven by the window capture.
    crate::standalone_settings::request_open();
    e.draw();
    assert!(e.standalone_dialog.is_some());
}

#[test]
#[ignore = "writes dialog evidence using real UI input with a device-free editor fixture"]
fn pneumatic_audio_midi_witness() {
    use crate::standalone_dialog::{self as dialog, Action, MenuHit};
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    // The device-free X11 replay also keeps its test host state in memory.
    #[cfg(target_os = "linux")]
    let dir = tempfile::tempdir_in("/dev/shm").unwrap();
    #[cfg(not(target_os = "linux"))]
    let dir = tempfile::tempdir().unwrap();
    let mut runtime = plugin_kit_standalone::spawn(
        Box::new(NoAudio),
        None,
        plugin_kit_standalone::AppOptions {
            app_id: "ca72-pneumatic-dialog-review".into(),
            state_dir: dir.path().join("audio"),
            device_access: false,
        },
    )
    .unwrap();
    runtime.wait_ready(Duration::from_secs(10)).unwrap();
    plugin_kit_standalone::AppHandle::install_current(&runtime.handle());
    for width in [1380, 3840] {
        let (mut e, _, params) = editing_for_api(
            Ca72Params::default(),
            Library::at(dir.path().join("presets")),
            PluginApi::Standalone,
        );
        e.fit(1.0, width, width);
        e.draw();
        let mut book = Witness::new(&root, width, "audio-midi");
        let mut record = |id: &str,
                          view: &str,
                          state: &str,
                          bounds: Bounds,
                          delta: usize,
                          outcome: &str| {
            let [l, t, r, b] = bounds;
            writeln!(book.output,"standalone_settings.{id}\t{view}\t{state}\tdialog or live readout\t{l},{t},{r},{b}\t{delta}\t\t{outcome}").unwrap();
        };
        show_dialog(&mut e);
        let no_audio = window_frame(&mut e).clone();
        e.standalone_dialog.as_mut().unwrap().review_devices();
        let running = window_frame(&mut e).clone();
        for (id, y) in [
            ("audio_backend", dialog::Y + 153.0),
            ("status", dialog::STATUS_Y),
            ("error", dialog::STATUS_Y + 67.0),
        ] {
            let bounds = [
                dialog::X + 55.,
                y - 32.,
                dialog::X + dialog::WIDTH - 55.,
                y + 7.,
            ];
            let delta = difference(&no_audio, &running, pixels(&e, bounds));
            assert!(delta > 0, "{id} did not draw its source state");
            record(
                id,
                "device-fixture",
                "live",
                bounds,
                delta,
                "source snapshot changed this readout only where drawn",
            );
        }
        for (row, (id, _)) in dialog::ROWS.iter().enumerate() {
            let bounds = dialog::row_bounds(row);
            let (_, y) = center(bounds);
            let (x, _) = center(bounds);
            let before = window_frame(&mut e).clone();
            let focus_point = (bounds[0] + 50., y);
            assert_eq!(dialog::row_at(focus_point.0, y), Some((row, false)));
            let p = at(&e, focus_point);
            click(&mut e, p);
            let d = e.standalone_dialog.as_ref().unwrap();
            assert_eq!(d.review_values().3, row);
            if row != 0 {
                let delta = shown_delta(&mut e, &before, bounds);
                record(
                    id,
                    "device-fixture",
                    "focused",
                    bounds,
                    delta,
                    "clicked label and focused its row",
                );
            }
            assert_eq!(dialog::row_at(x, y), Some((row, true)));
            let p = at(&e, (x, y));
            click(&mut e, p);
            let d = e.standalone_dialog.as_ref().unwrap();
            let (layout, start, highlight) = d.review_menu().expect(id);
            let before_config = d.review_values().0.to_owned();
            let before_tempo = d.review_values().1;
            let open = window_frame(&mut e).clone();
            let delta = difference(&before, &open, pixels(&e, layout.bounds));
            assert!(delta > 0, "{id} menu invisible");
            record(
                id,
                id,
                "open",
                layout.bounds,
                delta,
                "clicked value and received live source options",
            );
            open.save_png(book.folder.join(format!("{id}.png")))
                .unwrap();

            if *id == "midi_inputs" {
                for (id, prev, target) in [
                    ("menu_next", false, MenuHit::Next),
                    ("menu_previous", true, MenuHit::Previous),
                ] {
                    let (layout, _, previous) =
                        e.standalone_dialog.as_ref().unwrap().review_menu().unwrap();
                    let bounds = layout.page(prev);
                    let (x, y) = center(bounds);
                    assert_eq!(layout.hit(x, y), Some(target));
                    let before = window_frame(&mut e).clone();
                    let p = at(&e, (x, y));
                    click(&mut e, p);
                    let (_, _, highlight) =
                        e.standalone_dialog.as_ref().unwrap().review_menu().unwrap();
                    assert_eq!(highlight.abs_diff(previous), dialog::MENU_LIMIT);
                    let delta = shown_delta(&mut e, &before, layout.bounds);
                    record(
                        id,
                        "midi_inputs",
                        "enabled",
                        bounds,
                        delta,
                        "clicked pager and moved ten source choices",
                    );
                }
            }
            let (layout, start, highlight) = e
                .standalone_dialog
                .as_ref()
                .unwrap()
                .review_menu()
                .unwrap_or((layout, start, highlight));
            let index = if row == 0 {
                2
            } else if row == 6 {
                2
            } else if highlight == start {
                1
            } else {
                0
            };
            assert!(index < layout.visible, "{id} has no alternative");
            let choice = layout.choice(index);
            let (x, y) = center(choice);
            assert_eq!(layout.hit(x, y), Some(MenuHit::Choice(index)));
            let p = at(&e, (x, y));
            click(&mut e, p);
            e.draw();
            let d = e.standalone_dialog.as_ref().unwrap();
            if *id == "tempo" {
                assert_ne!(params.tempo().round() as u16, before_tempo);
            } else {
                assert_ne!(
                    d.review_values().0,
                    &before_config,
                    "{id} choice did not edit its draft"
                );
            }
            let remains = d.review_menu().is_some();
            assert_eq!(remains, *id == "midi_inputs");
            let delta = shown_delta(&mut e, &open, choice);
            record(
                "menu_choice",
                id,
                "selected",
                choice,
                delta,
                "clicked source option and verified draft or live tempo change",
            );
            if remains {
                assert!(keyed(&mut e, Key::Escape));
            }
        }

        let refresh = Action::Refresh.bounds();
        let (x, y) = center(refresh);
        let d = e.standalone_dialog.as_mut().unwrap();
        d.review_issue(Some("Fixture issue before refresh"));
        let before = window_frame(&mut e).clone();
        let p = at(&e, (x, refresh[3] + 0.25));
        assert_eq!(Action::at(x, refresh[3] + 0.25), None);
        click(&mut e, p);
        assert!(
            e.standalone_dialog
                .as_mut()
                .unwrap()
                .review_issue(None)
                .is_some()
        );
        let p = at(&e, (x, y));
        click(&mut e, p);
        assert!(
            e.standalone_dialog
                .as_mut()
                .unwrap()
                .review_issue(None)
                .is_none()
        );
        let issue_y = dialog::STATUS_Y + 67.;
        let delta = shown_delta(
            &mut e,
            &before,
            [
                dialog::X + 55.,
                issue_y - 32.,
                dialog::X + dialog::WIDTH - 55.,
                issue_y + 7.,
            ],
        );
        record(
            "refresh",
            "device-fixture",
            "pressed",
            refresh,
            delta,
            "source Refresh cleared its prior issue; underside did not dispatch",
        );

        let apply = Action::ApplyDone.bounds();
        let cancel = Action::Cancel.bounds();
        if let Err(reason) = e.standalone_dialog.as_ref().unwrap().review_validate() {
            let p = at(&e, center(apply));
            click(&mut e, p);
            e.draw();
            let d = e.standalone_dialog.as_mut().unwrap();
            assert!(!d.review_values().2);
            assert_eq!(d.review_issue(None), Some(reason.as_str()));
            record(
                "apply_done",
                "device-fixture",
                "disabled",
                apply,
                0,
                &reason,
            );
            window_frame(&mut e)
                .save_png(book.folder.join("apply-invalid.png"))
                .unwrap();
            let p = at(&e, center(cancel));
            click(&mut e, p);
            show_dialog(&mut e);
            e.standalone_dialog.as_mut().unwrap().review_devices();
            let channel = dialog::ROWS
                .iter()
                .position(|&(name, _)| name == "midi_channel")
                .unwrap();
            let p = at(&e, center(dialog::row_bounds(channel)));
            click(&mut e, p);
            let (list, _, _) = e.standalone_dialog.as_ref().unwrap().review_menu().unwrap();
            let p = at(&e, center(list.choice(1)));
            click(&mut e, p);
        }
        e.standalone_dialog
            .as_ref()
            .unwrap()
            .review_validate()
            .unwrap();
        let before = window_frame(&mut e).clone();
        let p = at(&e, center(apply));
        click(&mut e, p);
        let d = e.standalone_dialog.as_ref().unwrap();
        assert!(d.review_values().2, "valid draft was not queued");
        let delta = shown_delta(&mut e, &before, apply);
        record(
            "apply_done",
            "device-fixture",
            "applying",
            apply,
            delta,
            "valid draft queued with the existing device-free host",
        );

        let before = window_frame(&mut e).clone();
        let p = at(&e, center(cancel));
        click(&mut e, p);
        assert!(e.standalone_dialog.is_none());
        let delta = shown_delta(&mut e, &before, cancel);
        record(
            "cancel",
            "device-fixture",
            "pressed",
            cancel,
            delta,
            "pointer closed the draft dialog",
        );
        show_dialog(&mut e);
        let before = window_frame(&mut e).clone();
        let p = at(&e, center(apply));
        click(&mut e, p);
        assert!(e.standalone_dialog.is_none());
        let delta = shown_delta(&mut e, &before, apply);
        record(
            "apply_done",
            "device-free",
            "done",
            apply,
            delta,
            "unchanged draft closed without APPLY",
        );
    }
    std::thread::sleep(Duration::from_millis(250));
    runtime.shutdown().unwrap();
}

fn live_hit_box((x, y): (f64, f64), hits: impl Fn(f64, f64) -> bool) -> Bounds {
    assert!(hits(x, y), "witness is outside its live hit");
    // Each edge is probed through the current source hit function. These are axis slices
    // through the actual point, which keeps notches in nonrectangular controls explicit.
    let boundary = |dx: f64, dy: f64| {
        let mut hi = 1.;
        while hits(x + hi * dx, y + hi * dy) {
            hi += 1.;
            assert!(hi <= art::W, "target leaked outside viewport");
        }
        let mut lo = hi - 1.;
        for _ in 0..14 {
            let m = (lo + hi) / 2.;
            if hits(x + m * dx, y + m * dy) {
                lo = m;
            } else {
                hi = m;
            }
        }
        lo
    };
    [
        x - boundary(-1., 0.),
        y - boundary(0., -1.),
        x + boundary(1., 0.),
        y + boundary(0., 1.),
    ]
}

fn drawer_action(e: &mut Editing, xy: (f64, f64), expected: DrawerTarget) -> Bounds {
    let (top, _, _) = e.drawer_span().unwrap();
    let y = xy.1 + top;
    let bounds = live_hit_box((xy.0, y), |x, y| {
        e.in_drawer((x, y))
            .and_then(|(dx, dy)| drawer_hit(&e.browser.drawer, dx, dy))
            == Some(expected)
    });
    let p = at(e, (xy.0, y));
    click(e, p);
    e.draw();
    bounds
}

impl Witness {
    fn source(
        &mut self,
        id: &str,
        view: &str,
        state: &str,
        role: &str,
        bounds: Bounds,
        delta: usize,
        outcome: &str,
    ) {
        let [l, t, r, b] = bounds;
        writeln!(
            self.output,
            "{id}\t{view}\t{state}\t{role}\t{l:.3},{t:.3},{r:.3},{b:.3}\t{delta}\t\t{outcome}"
        )
        .unwrap();
    }
}

#[test]
#[ignore = "writes source hit and action evidence for the preset drawer and MIDI list"]
fn pneumatic_drawer_witness() {
    use presets_ui::{Edit, FieldId, MidiAction, Tab};
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let scratch = tempfile::tempdir().unwrap();
    for width in [1380, 3840] {
        let dir = scratch.path().join(width.to_string());
        let lib = Library::at(dir.clone());
        lib.save(
            "Workshop Bass",
            vec![("cutoff".into(), 4.)],
            Some(vec!["bespoke".into()]),
        )
        .unwrap();
        lib.save("Singing Drift", vec![("cutoff".into(), 4.)], None)
            .unwrap();
        let (mut e, host, params) =
            editing_for_api(Ca72Params::default(), lib, PluginApi::Standalone);
        e.fit(1., width, width);
        e.draw();
        open(&mut e);
        let mut book = Witness::new(&root, width, "presets-midi");
        let before = window_frame(&mut e).clone();
        let search = drawer_action(
            &mut e,
            presets_ui::search_centre(),
            DrawerTarget::Field(FieldId::Search),
        );
        for glyph in "Workshop Bass".chars() {
            assert!(keyed(&mut e, Key::Character(glyph.to_string())));
        }
        e.draw();
        assert_eq!(e.browser.drawer.search.text, "Workshop Bass");
        assert_eq!(e.browser.drawer.rows.len(), 1);
        let delta = shown_delta(&mut e, &before, search);
        book.source(
            "presets.search",
            "search",
            "editing",
            "drawer search",
            search,
            delta,
            "keyboard query narrowed the live library",
        );
        book.save("search", window_frame(&mut e));

        let n = row_of(&e, "Workshop Bass");
        let selected_pos = presets_ui::row_centre(&e.browser.drawer, n).unwrap();
        let star_pos = presets_ui::star_centre(&e.browser.drawer, n).unwrap();
        let before = window_frame(&mut e).clone();
        host.take();
        let selected = drawer_action(&mut e, selected_pos, DrawerTarget::Row(n));
        assert_eq!(preset(&params), "Workshop Bass");
        assert!(
            host.take()
                .iter()
                .any(|call| matches!(call,Call::Set(ptr,_) if *ptr==params.cutoff.as_ptr()))
        );
        let delta = shown_delta(&mut e, &before, selected);
        book.source(
            "preset_list.row",
            "library",
            "selected",
            "preset row",
            selected,
            delta,
            "selected the named preset and set its cutoff through host",
        );
        let before = window_frame(&mut e).clone();
        let star = drawer_action(&mut e, star_pos, DrawerTarget::Star(n));
        assert!(e.browser.drawer.rows[n].favorite);
        let delta = shown_delta(&mut e, &before, star);
        book.source(
            "preset_list.star",
            "library",
            "selected",
            "favorite",
            star,
            delta,
            "star persisted on the source library row",
        );
        book.save("favorite", window_frame(&mut e));

        for tab in [Tab::Factory, Tab::Mine, Tab::Favourites, Tab::All] {
            let before = window_frame(&mut e).clone();
            let bounds = drawer_action(&mut e, presets_ui::tab_centre(tab), DrawerTarget::Tab(tab));
            assert_eq!(presets_ui::tab_of(&e.browser.drawer), tab);
            let delta = shown_delta(&mut e, &before, bounds);
            let id = format!("presets.{}", format!("{tab:?}").to_lowercase());
            book.source(
                &id,
                "library",
                "selected",
                "preset tab",
                bounds,
                delta,
                "switched the source library filter",
            );
        }

        // All preset writes stay in this temporary library.
        let before = window_frame(&mut e).clone();
        let k = PresetKey::SaveAs;
        let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert_eq!(e.browser.drawer.focus, Some(FieldId::SaveName));
        let area = pixels(&e, bounds);
        let delta = difference(&before, window_frame(&mut e), area);
        book.source(
            "presets.save_as",
            "save",
            "pressed",
            "save-as",
            bounds,
            delta,
            "opened the save form and focused the name",
        );
        for (field, id, text) in [
            (FieldId::SaveName, "save_name", "Valve Keys"),
            (FieldId::SaveTags, "save_tags", "warm"),
        ] {
            let xy = presets_ui::field_centre(&e.browser.drawer, field).unwrap();
            let bounds = drawer_action(&mut e, xy, DrawerTarget::Field(field));
            assert_eq!(e.browser.drawer.focus, Some(field));
            for _ in 0..40 {
                keyed(&mut e, Key::Delete);
            }
            for _ in 0..40 {
                keyed(&mut e, Key::Backspace);
            }
            for c in text.chars() {
                assert!(keyed(&mut e, Key::Character(c.to_string())));
            }
            let field = match field {
                FieldId::SaveName => &e.browser.drawer.save_name,
                FieldId::SaveTags => &e.browser.drawer.save_tags,
                _ => unreachable!(),
            };
            assert_eq!(field.text, text);
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("preset_edit.{id}"),
                "save",
                "editing",
                "preset field",
                bounds,
                delta,
                "actual keyboard text appeared in its own source field",
            );
        }
        book.save("save", window_frame(&mut e));
        assert!(keyed(&mut e, Key::Enter));
        let lib = Library::at(dir);
        assert!(lib.find("Valve Keys").is_some());
        e.draw();

        let before = window_frame(&mut e).clone();
        let i = e
            .browser
            .drawer
            .chips
            .iter()
            .position(|(tag, _)| tag == "bespoke")
            .unwrap();
        let tag = presets_ui::chip_centre(&e.browser.drawer, i).unwrap();
        let bounds = drawer_action(&mut e, tag, DrawerTarget::Chip(i));
        assert!(e.browser.drawer.chips[i].1);
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "preset_list.tag_chip",
            "library",
            "selected",
            "filter tag",
            bounds,
            delta,
            "source tag became selected and filtered the library",
        );
        drawer_action(&mut e, tag, DrawerTarget::Chip(i));

        for (k, mode, id) in [
            (PresetKey::Rename, Edit::Rename, "presets.rename"),
            (PresetKey::Tags, Edit::Tags, "presets.tags"),
            (
                PresetKey::Delete,
                Edit::Delete { factory: false },
                "presets.delete",
            ),
        ] {
            let before = window_frame(&mut e).clone();
            let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
            assert_eq!(e.browser.drawer.editing, Some(mode));
            let area = pixels(&e, bounds);
            let delta = difference(&before, window_frame(&mut e), area);
            book.source(
                id,
                "preset-edit",
                "active",
                "drawer key",
                bounds,
                delta,
                "pointer opened the source preset workflow",
            );
            let before = window_frame(&mut e).clone();
            match mode {
                Edit::Rename | Edit::Tags => {
                    let xy = presets_ui::field_centre(&e.browser.drawer, FieldId::Edit).unwrap();
                    let bounds = drawer_action(&mut e, xy, DrawerTarget::Field(FieldId::Edit));
                    assert_eq!(e.browser.drawer.focus, Some(FieldId::Edit));
                    if mode == Edit::Rename {
                        for _ in 0.."Valve Keys".len() {
                            assert!(keyed(&mut e, Key::Backspace));
                        }
                        for c in "Steam Keys".chars() {
                            assert!(keyed(&mut e, Key::Character(c.to_string())));
                        }
                    } else {
                        assert!(keyed(&mut e, Key::End));
                        for c in ", bell".chars() {
                            assert!(keyed(&mut e, Key::Character(c.to_string())));
                        }
                    }
                    let delta = shown_delta(&mut e, &before, bounds);
                    book.source(
                        "preset_edit.edit_field",
                        "preset-edit",
                        id,
                        "polymorphic text field",
                        bounds,
                        delta,
                        "source keyboard editing changed the visible text",
                    );
                    assert!(keyed(&mut e, Key::Enter));
                    let renamed = lib.find("Steam Keys").unwrap();
                    assert!(lib.find("Valve Keys").is_none());
                    if mode == Edit::Tags {
                        assert_eq!(renamed.sound.tags, ["warm", "bell"]);
                    }
                }
                Edit::Delete { .. } => {
                    assert!(lib.find("Steam Keys").is_some());
                    book.save("delete-confirm", &before);
                    assert!(keyed(&mut e, Key::Escape));
                    assert!(lib.find("Steam Keys").is_some() && e.browser.drawer.editing.is_none());
                    book.source(
                        "preset_edit.cancel",
                        "delete",
                        "Escape",
                        "keyboard alias",
                        bounds,
                        0,
                        "Escape dismissed the confirmation and kept the preset",
                    );
                    drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
                    assert!(keyed(&mut e, Key::Enter));
                    assert!(lib.find("Steam Keys").is_none());
                    book.source(
                        "preset_edit.confirm",
                        "delete",
                        "Enter",
                        "keyboard alias",
                        bounds,
                        0,
                        "Enter confirmed deletion in the temporary preset library",
                    );
                }
                _ => unreachable!(),
            }
        }
        drawer_action(
            &mut e,
            presets_ui::search_centre(),
            DrawerTarget::Field(FieldId::Search),
        );
        for _ in 0..32 {
            keyed(&mut e, Key::Delete);
            keyed(&mut e, Key::Backspace);
        }
        for c in "Singing Drift".chars() {
            assert!(keyed(&mut e, Key::Character(c.to_string())));
        }
        e.draw();
        let index = row_of(&e, "Singing Drift");
        let xy = presets_ui::row_centre(&e.browser.drawer, index).unwrap();
        drawer_action(&mut e, xy, DrawerTarget::Row(index));
        assert_eq!(preset(&params), "Singing Drift");
        let k = PresetKey::Revert;
        let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert_ne!(
            lib.find("Singing Drift").unwrap().sound.values,
            [("cutoff".into(), 4.)]
        );
        book.source(
            "presets.revert",
            "factory",
            "restored",
            "drawer key",
            bounds,
            0,
            "source Revert restored the factory sound",
        );
        let k = PresetKey::Delete;
        drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert!(keyed(&mut e, Key::Enter));
        assert!(lib.find("Singing Drift").is_none());
        let k = PresetKey::Restore;
        let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert!(lib.find("Singing Drift").is_some());
        book.source(
            "presets.restore",
            "factory",
            "restored",
            "drawer key",
            bounds,
            0,
            "source Restore re-enabled the deleted factory sound",
        );

        // MIDI choices come from the visible controller list and are not menu-row estimates.
        let k = PresetKey::MidiLearn;
        let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert!(e.learning.list);
        book.source(
            "presets.midi_learn",
            "midi",
            "selected",
            "preset drawer key",
            bounds,
            0,
            "opened the MIDI assignment list",
        );
        let midi = &params.midi_map;
        let tune = learnable("tune");
        let list = e.browser.drawer.midi.as_ref().unwrap();
        let i = list.first;
        let row = presets_ui::midi_row_centre(list, i).unwrap();
        let bounds = drawer_action(&mut e, row, DrawerTarget::MidiRow(i));
        assert_eq!(e.learning.chosen(), tune);
        book.source(
            "midi_list.row",
            "midi",
            "selected",
            "MIDI row",
            bounds,
            0,
            "source list selected the Tune binding",
        );
        for (action, id) in [
            (MidiAction::Learn, "learn"),
            (MidiAction::Cancel, "cancel"),
            (MidiAction::Remove, "remove"),
        ] {
            if action == MidiAction::Remove {
                midi.assign(tune, crate::learn::Cc { channel: 0, cc: 74 });
                e.draw();
                assert!(
                    !e.browser.drawer.midi.as_ref().unwrap().rows[i]
                        .assignment
                        .is_empty()
                );
                book.save("midi-assigned", window_frame(&mut e));
            }
            let list = e.browser.drawer.midi.as_ref().unwrap();
            let point = presets_ui::midi_action_centre(list, i, action).unwrap();
            let before = window_frame(&mut e).clone();
            let bounds = drawer_action(&mut e, point, DrawerTarget::MidiAction(i, action));
            match action {
                MidiAction::Learn => assert_eq!(midi.armed(), Some(tune)),
                MidiAction::Cancel => assert_eq!(midi.armed(), None),
                MidiAction::Remove => assert!(midi.assignment(tune).is_none()),
            }
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("midi_list.{id}"),
                "midi",
                "activated",
                "MIDI assignment action",
                bounds,
                delta,
                "pointer input produced the expected arm or assignment state",
            );
            book.save(&format!("midi-{id}"), window_frame(&mut e));
        }
        let k = PresetKey::Close;
        let bounds = drawer_action(&mut e, k.centre(), DrawerTarget::Key(k));
        assert!(!e.browser.open);
        book.source(
            "presets.close",
            "midi",
            "released",
            "drawer key",
            bounds,
            0,
            "source close action closed the drawer",
        );
    }
}

fn fx_action(e: &mut Editing, xy: (f64, f64), target: ca72_panel::strip::fx::FxTarget) -> Bounds {
    let bounds = live_hit_box(xy, |x, y| {
        e.in_fx((x, y)) && e.fx_scene.hit(x, y) == Some(target)
    });
    let p = at(e, xy);
    click(e, p);
    e.draw();
    bounds
}

#[test]
#[ignore = "writes named FX chain, pin and browser evidence with the existing fake effects"]
fn pneumatic_fx_witness() {
    use crate::fx_view::{Effects, FxAction};
    use ca72_panel::strip::fx::{self, FxOrder, FxTarget, PINS, SLOTS};
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    for width in [1380, 3840] {
        let (mut e, _, _) = editing_standalone();
        let fake = crate::fx_view::fake::Fake::with(
            &["Chorus", "Hall", "Room", "Echo"],
            &["Delay", "Plate", "Flanger"],
        );
        for slot in 0..SLOTS {
            fake.parameters(slot, &["Mix", "Decay", "Drive", "Pan", "Level"]);
            for p in 0..PINS {
                fake.pin(slot, (slot * 100 + p) as u32).unwrap();
            }
        }
        fake.take();
        e.use_effects(FxView::new(Some(fake.clone())));
        e.fit(1., width, width);
        lower_open(&mut e, Rail::Effects, BarTarget::Fx);
        let mut book = Witness::new(&root, width, "fx");
        book.save("fx-full-pins", window_frame(&mut e));
        let before = window_frame(&mut e).clone();
        let target = FxTarget::Lock;
        let bounds = fx_action(&mut e, fx::centre(target), target);
        assert!(fake.preset_status().locked);
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "fx.lock",
            "rack",
            "selected",
            "FX chain lock",
            bounds,
            delta,
            "source chain locked",
        );
        fx_action(&mut e, fx::centre(target), target);
        assert!(!fake.preset_status().locked);
        fake.take();
        for slot in 0..SLOTS {
            fake.take();
            let target = FxTarget::Name(slot);
            let xy = fx::centre(target);
            go(&mut e, Point { x: 2., y: 2. });
            let before = window_frame(&mut e).clone();
            let bounds = fx_action(&mut e, xy, target);
            assert_eq!(effects_done(&mut e, &fake, 1), [format!("window {slot}")]);
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("fx.slot{}.name", slot + 1),
                "rack",
                "hover",
                "slot effect display",
                bounds,
                delta,
                "the source slot display highlighted and opened its effect window",
            );
            let target = FxTarget::Tab(slot);
            let before = window_frame(&mut e).clone();
            let bounds = fx_action(&mut e, fx::centre(target), target);
            assert!(
                effects_done(&mut e, &fake, 1)
                    .into_iter()
                    .any(|s| s.starts_with("bypass"))
            );
            assert!(fake.slots.lock().unwrap()[slot].bypass);
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("fx.slot{}.on", slot + 1),
                "rack",
                "bypassed",
                "slot bypass",
                bounds,
                delta,
                "backend observed the bypass change",
            );
            fx_action(&mut e, fx::centre(target), target);
            effects_done(&mut e, &fake, 1);
            for place in 0..PINS {
                let id = format!("fx.slot{}.pin{}", slot + 1, place + 1);
                let xy = fx::pin_at(slot, place);
                let target = FxTarget::Pin(slot, place);
                let matched = e.fx_scene.pin(slot, place).unwrap();
                let index = matched.target;
                let pin = fake
                    .pins
                    .lock()
                    .unwrap()
                    .iter()
                    .find(|p| p.target == index)
                    .unwrap()
                    .clone();
                assert_eq!(pin.id, (slot * 100 + place) as u32);
                assert_eq!(e.fx_pin_hit(xy), Some(index));
                let bounds = live_hit_box(xy, |x, y| e.fx_scene.hit(x, y) == Some(target));
                let before = window_frame(&mut e).clone();
                let p = at(&e, xy);
                go(&mut e, p);
                press(&mut e);
                go(&mut e, below(p, -30.));
                release(&mut e);
                let pin2 = fake
                    .pins
                    .lock()
                    .unwrap()
                    .iter()
                    .find(|p| p.target == index)
                    .unwrap()
                    .clone();
                assert!(pin2.value > pin.value && pin2.id == pin.id);
                let delta = shown_delta(&mut e, &before, bounds);
                book.source(
                    &id,
                    "rack",
                    "interpolated",
                    "FX pin knob",
                    bounds,
                    delta,
                    "drag changed the correct backend effect parameter",
                );
                for (target, suffix) in [
                    (FxTarget::Field(slot, place), "value"),
                    (FxTarget::Arrow(slot, place), "menu"),
                ] {
                    let xy = fx::centre(target);
                    let bounds = live_hit_box(xy, |x, y| e.fx_scene.hit(x, y) == Some(target));
                    go(&mut e, Point { x: 2., y: 2. });
                    let rest = window_frame(&mut e).clone();
                    let pointed = if suffix == "value" {
                        fx::pin_at(slot, place)
                    } else {
                        xy
                    };
                    let p = at(&e, pointed);
                    go(&mut e, p);
                    e.draw();
                    if suffix == "value" {
                        let shown = e.fx_scene.pin(slot, place).unwrap();
                        assert!(shown.text.as_ref().is_some_and(|text| !text.is_empty()));
                        assert_eq!(shown.target, index);
                    } else {
                        assert_eq!(e.fx_scene.hover, Some(target));
                    }
                    let delta = shown_delta(&mut e, &rest, bounds);
                    let area = pixels(&e, bounds);
                    window_frame(&mut e)
                        .clone_rect(area)
                        .unwrap()
                        .save_png(book.folder.join(format!("{id}.{suffix}-active.png")))
                        .unwrap();
                    assert_eq!(fx_action(&mut e, xy, target), bounds);
                    let list = e.fx_scene.list.as_ref().expect("real pin editor opened");
                    assert_eq!(list.slot, slot);
                    assert!(list.find.is_some());
                    book.source(
                        &format!("{id}.{suffix}"),
                        "rack",
                        "opened",
                        "pin editor control",
                        bounds,
                        delta,
                        "opened source parameter overlay for this slot",
                    );
                    assert!(keyed(&mut e, Key::Escape));
                    e.draw();
                }
            }
        }

        let xy = fx::centre(FxTarget::Name(0));
        let p = at(&e, xy);
        right_click(&mut e, p);
        for row in menu_rows(&mut e, &book, "slot-options") {
            if row.action == Item::Fx(FxAction::Replace(0)) {
                choose_item(&mut e, row.action);
                e.draw();
                assert!(e.fx_scene.list.as_ref().is_some_and(|l| l.find.is_none()));
                book.row(
                    &row,
                    "slot-options",
                    "opened real effect browser for replacement",
                );
                break;
            }
        }
        let list = e.fx_scene.list.as_ref().expect("replacement catalogue");
        let xy = fx::find_at(list, 5.5);
        let target = e.fx_scene.hit(xy.0, xy.1).expect("FIND field");
        assert!(matches!(target, FxTarget::Find(_)));
        let bounds = fx_action(&mut e, xy, target);
        let before = window_frame(&mut e).clone();
        assert!(keyed(&mut e, Key::Character("Plate".into())));
        e.draw();
        let list = e.fx_scene.list.as_ref().unwrap();
        assert_eq!(list.query.text, "Plate");
        let matches: Vec<_> = list
            .rows
            .iter()
            .filter(|row| row.count.is_none() && !row.action && !row.name.is_empty())
            .map(|row| row.name.as_str())
            .collect();
        assert_eq!(matches, ["Plate"]);
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "fx_browser.search",
            "effect-browser",
            "editing",
            "catalogue FIND",
            bounds,
            delta,
            "source keyboard input narrowed the visible catalogue",
        );
        book.save("catalogue-filtered", window_frame(&mut e));
        assert!(keyed(&mut e, Key::Escape));
        e.draw();

        let first = e.fx_scene.list.as_ref().unwrap().order;
        let alternative = FxOrder::ALL
            .into_iter()
            .find(|order| *order != first)
            .unwrap();
        let list = e.fx_scene.list.as_ref().unwrap();
        let xy = fx::find_at(list, fx::order_col(alternative) as f64 + 0.5);
        fx_action(&mut e, xy, FxTarget::Order(alternative));
        for order in FxOrder::ALL {
            let chosen = e.fx_scene.list.as_ref().unwrap();
            let xy = fx::find_at(chosen, fx::order_col(order) as f64 + 0.5);
            let before = window_frame(&mut e).clone();
            let bounds = fx_action(&mut e, xy, FxTarget::Order(order));
            assert_eq!(e.fx_scene.list.as_ref().unwrap().order, order);
            let area = pixels(&e, bounds);
            let delta = difference(&before, window_frame(&mut e), area);
            book.source(
                &format!("fx.order.{:?}", order).to_lowercase(),
                "effect-browser",
                "selected",
                "browser grouping",
                bounds,
                delta,
                "source catalogue grouping selected",
            );
        }
        let list = e.fx_scene.list.as_ref().unwrap();
        let row = list
            .rows
            .iter()
            .position(|r| r.count.is_none() && !r.name.is_empty())
            .unwrap();
        let xy = fx::row_centre(list, row);
        let before = window_frame(&mut e).clone();
        let bounds = fx_action(&mut e, xy, FxTarget::Row(row));
        let observed = effects_done(&mut e, &fake, 1);
        assert!(!observed.is_empty());
        let delta = shown_delta(&mut e, &before, bounds);
        book.source(
            "fx_browser.effect_row",
            "effect-browser",
            "activated",
            "effect catalogue result",
            bounds,
            delta,
            "selected a live catalogue result and invoked the fake backend",
        );
    }
}

fn window_bounds((x, y, w, h): (f64, f64, f64, f64)) -> Bounds {
    [x, y, x + w, y + h]
}

fn activate_page(e: &mut Editing, key: BarTarget) {
    let p = at(e, strip::centre(e.rail, StripTarget::Bar(key)));
    click(e, p);
    e.draw();
}

#[test]
#[ignore = "writes pressed and released evidence for the source rail"]
fn pneumatic_rail_witness() {
    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let scratch = tempfile::tempdir().unwrap();
    for width in [1380, 3840] {
        let library = Library::at(scratch.path().join(width.to_string()));
        library
            .save("Steam Valves", vec![("cutoff".into(), 4.)], None)
            .unwrap();
        let initial = Ca72Params::default();
        *initial.preset.write().unwrap() = "Steam Valves".into();
        let (mut e, _, params) = editing_for_api(initial, library.clone(), PluginApi::Standalone);
        e.use_effects(FxView::new(Some(crate::fx_view::fake::Fake::with(
            &["Chorus"],
            &["Delay", "Plate"],
        ))));
        e.fit(1., width, width);
        let mut book = Witness::new(&root, width, "rail");
        for (action, name) in [
            (BarTarget::Star, "star"),
            (BarTarget::Next, "next"),
            (BarTarget::Prev, "prev"),
            (BarTarget::Name, "name"),
            (BarTarget::Save, "save"),
            (BarTarget::Global, "global"),
            (BarTarget::Keyboard, "keys"),
            (BarTarget::Lfo, "lfo"),
            (BarTarget::Mpe, "exp"),
            (BarTarget::Macro, "macro"),
            (BarTarget::Arp, "arp"),
            (BarTarget::Fx, "fx"),
            (BarTarget::Settings, "settings"),
            (BarTarget::Panel, "panel"),
        ] {
            let before_preset = preset(&params);
            let before_favorite = library.find(&before_preset).unwrap().favorite;
            let before_expanded = e.expanded();
            go(&mut e, Point { x: 2., y: 2. });
            let rest = window_frame(&mut e).clone();
            let xy = strip::centre(e.rail, StripTarget::Bar(action));
            let bounds = live_hit_box(xy, |x, y| e.on_rail((x, y)) == Some(action));
            let p = at(&e, xy);
            go(&mut e, p);
            press(&mut e);
            assert_eq!(e.browser.bar.held, Some(action));
            let rect = pixels(&e, bounds);
            let held = window_frame(&mut e).clone();
            let delta = difference(&rest, &held, rect);
            let outcome = match action {
                BarTarget::Star => {
                    assert_eq!(
                        library.find(&before_preset).unwrap().favorite,
                        !before_favorite
                    );
                    "toggled the selected preset's persisted favourite"
                }
                BarTarget::Prev | BarTarget::Next => {
                    assert_ne!(preset(&params), before_preset);
                    "selected a different preset through the source rail"
                }
                BarTarget::Name => {
                    assert!(e.browser.open);
                    "opened the preset browser"
                }
                BarTarget::Save => {
                    assert_eq!(e.browser.drawer.focus, Some(FieldId::SaveName));
                    "opened the save form and focused its name"
                }
                BarTarget::Global => {
                    assert_eq!(e.lower_page(), BarTarget::Global);
                    "showed the GLOBAL panel"
                }
                BarTarget::Keyboard => {
                    assert!(e.keyboard_shown());
                    "showed the keyboard page"
                }
                BarTarget::Lfo => {
                    assert!(e.page_shows());
                    "showed the LFO page"
                }
                BarTarget::Mpe => {
                    assert!(e.expression_shows());
                    "showed the Expression page"
                }
                BarTarget::Macro => {
                    assert!(e.macros_show());
                    "replaced the wheels with the macro column"
                }
                BarTarget::Arp | BarTarget::Fx => {
                    let expected = if action == BarTarget::Arp {
                        Lower::Arp
                    } else {
                        Lower::Fx
                    };
                    assert_eq!(e.lower.which, expected);
                    assert!(e.lower.open);
                    "opened the expected source lower drawer"
                }
                BarTarget::Settings => {
                    assert!(e.learning.menu_open());
                    "opened the source Settings menu"
                }
                BarTarget::Panel => {
                    assert_ne!(e.expanded(), before_expanded);
                    "changed the live viewport state"
                }
            };
            if delta > 0 {
                held.clone_rect(rect)
                    .unwrap()
                    .save_png(book.folder.join(format!("{name}-held.png")))
                    .unwrap();
            }
            book.source(
                &format!("rail.{name}"),
                "effects rail",
                "held",
                "source rail control",
                bounds,
                delta,
                outcome,
            );
            release(&mut e);
            assert!(e.browser.bar.held.is_none());
            if delta > 0 {
                let released = window_frame(&mut e);
                let moved = difference(&held, released, rect);
                if name != "name" {
                    assert!(moved > 0, "released {name} cap did not travel");
                }
                released
                    .clone_rect(rect)
                    .unwrap()
                    .save_png(book.folder.join(format!("{name}-released.png")))
                    .unwrap();
            }
            if e.browser.open {
                e.browser.show(false, &params);
                e.follow_drawer();
                slid(&mut e);
            }
            if e.learning.menu_open() {
                e.learning.close_menu();
            }
        }
    }
}

#[test]
#[ignore = "writes local pixel and live state receipts for lower views"]
fn pneumatic_lower_witness() {
    use crate::lfo::{Source, Target as Destination};
    use ca72_panel::strip::macros::MacroTarget;
    use nih_plug::context::process::TestProcessContext;

    let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
    let temp = tempfile::tempdir().unwrap();
    for width in [1380, 3840] {
        let (mut e, host, params) = editing_for_api(
            Ca72Params::default(),
            Library::at(temp.path().join("presets")),
            PluginApi::Standalone,
        );
        e.fit(1., width, width);
        e.draw();
        let context =
            TestProcessContext::<crate::Ca72>::new(params.clone(), 48_000., ProcessMode::Realtime);
        let mut book = Witness::new(&root, width, "lower");
        activate_page(&mut e, BarTarget::Global);
        assert!(context.automate(params.poly.as_ptr(), 1.));
        assert!(context.automate(params.doubled.as_ptr(), 1.));
        e.draw();
        for item in Readout::ALL {
            let xy = item.at();
            let name = format!("global.{item:?}").to_lowercase();
            let target = strip::hit(e.rail, xy.0, xy.1);
            let p = at(&e, xy);
            if item.typed() {
                assert!(
                    matches!(target,Some(StripTarget::Readout(r)|StripTarget::Switch(r)) if r==item),
                    "{item:?}: {target:?}"
                );
                let bounds = live_hit_box(xy, |x, y| strip::hit(e.rail, x, y) == target);
                let before = window_frame(&mut e).clone();
                click(&mut e, p);
                click(&mut e, p);
                assert!(matches!(e.typing,Some((Typed::Strip(r),_)) if r==item));
                assert!(keyed(&mut e, Key::Character("3".into())));
                let delta = shown_delta(&mut e, &before, bounds);
                book.source(
                    &name,
                    "global-readout",
                    "editing",
                    "segmented readout",
                    bounds,
                    delta,
                    "double click connected the live readout to keyboard entry",
                );
                assert!(keyed(&mut e, Key::Escape));
            } else {
                assert!(target.is_none(), "{item:?}: {target:?}");
                let bounds = window_bounds(item.window());
                assert!(context.automate(params.drive.as_ptr(), 0.));
                assert!(context.automate(params.auto_gain.as_ptr(), 0.));
                let before = window_frame(&mut e).clone();
                assert!(context.automate(params.drive.as_ptr(), 0.7));
                assert!(context.automate(params.auto_gain.as_ptr(), 1.));
                let delta = shown_delta(&mut e, &before, bounds);
                host.take();
                click(&mut e, p);
                assert!(e.typing.is_none() && host.take().is_empty());
                book.source(
                    &name,
                    "global-readout",
                    "read-only",
                    "auto gain display",
                    bounds,
                    delta,
                    "source readout consumed no input",
                );
            }
        }
        for bank in Bank::ALL {
            for (i, label) in bank.words().iter().enumerate() {
                let (stem, ptr, want) = match (bank, i) {
                    (Bank::Mode, 2) => ("voice_mode", params.unison.as_ptr(), 1.),
                    (Bank::Mode, i) => {
                        assert!(context.automate(params.unison.as_ptr(), 0.));
                        ("voice_mode", params.poly.as_ptr(), i as f32)
                    }
                    (Bank::Stereo, i) => ("stereo_mode", params.doubled.as_ptr(), i as f32),
                    (Bank::Placement, i) => ("placement", params.placement.as_ptr(), i as f32),
                    (Bank::Auto, _) => ("auto_gain", params.auto_gain.as_ptr(), 1.),
                };
                let xy = bank.tab(i);
                let target = StripTarget::Tab(bank, i);
                let bounds = live_hit_box(xy, |x, y| strip::hit(e.rail, x, y) == Some(target));
                assert!(context.automate(ptr, 1. - want));
                let before = window_frame(&mut e).clone();
                let p = at(&e, xy);
                host.take();
                click(&mut e, p);
                assert!(host.take().contains(&Call::Set(ptr, want)));
                assert!(context.automate(ptr, want));
                let delta = shown_delta(&mut e, &before, bounds);
                book.source(
                    &format!("global.{stem}.{}", label.to_lowercase()),
                    "global",
                    "selected",
                    "source GLOBAL bank tab",
                    bounds,
                    delta,
                    "the exact host binding changed",
                );
            }
        }
        let bounds = window_bounds(strip::DISPLAY);
        assert!(context.automate(params.unison.as_ptr(), 0.));
        assert!(context.automate(params.poly.as_ptr(), 1.));
        assert!(context.automate(params.spread.as_ptr(), 0.7));
        assert!(context.automate(params.doubled.as_ptr(), 0.));
        e.meters.publish(0., (0., 0.), 0b1011);
        e.meters.publish_levels(&[0.3; LEVELS], 0.3);
        e.move_opening(Instant::now() + Duration::from_millis(100), QualityMode::Hi);
        let before = window_frame(&mut e).clone();
        let scatter = e.strip_scene.field.clone();
        assert!(context.automate(params.doubled.as_ptr(), 1.));
        let area = pixels(&e, bounds);
        let delta = difference(&before, window_frame(&mut e), area);
        assert_ne!(e.strip_scene.field, scatter);
        book.source(
            "global.voice_field",
            "global",
            "double",
            "source stereo voice display",
            bounds,
            delta,
            "source row only: the voices reorganized after DOUBLE",
        );
        book.save("global", window_frame(&mut e));

        activate_page(&mut e, BarTarget::Mpe);
        assert!(e.expression_shows());
        for (i, name) in mpe_ui::KNOB_PARAMS.iter().enumerate() {
            let target = MpeTarget::Readout(i);
            let xy = mpe_ui::centre(target);
            let bounds = live_hit_box(xy, |x, y| mpe_ui::hit(x, y) == Some(target));
            let before = window_frame(&mut e).clone();
            let p = at(&e, xy);
            click(&mut e, p);
            click(&mut e, p);
            assert!(matches!(e.typing,Some((Typed::Mpe(n),_)) if n==i));
            assert!(keyed(&mut e, Key::Character("3".into())));
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("{name}.readout"),
                "expression",
                "editing",
                "segmented expression readout",
                bounds,
                delta,
                "source readout accepted keyboard entry",
            );
            assert!(keyed(&mut e, Key::Escape));
        }
        let before = window_frame(&mut e).clone();
        let old_response = e.mpe_scene.response.clone();
        params.heard.note();
        e.meters.publish_velocity(Some(0.64));
        assert!(context.automate(params.velocity_curve.as_ptr(), 1.));
        params
            .lfo_patch
            .assign(Source::Velocity, Destination::Cutoff, 0.25)
            .unwrap();
        e.draw();
        assert_eq!(e.mpe_scene.input, mpe_ui::Input::Mpe);
        assert!(!e.mpe_scene.last.is_empty());
        assert!(e.mpe_scene.modulates.1);
        assert_ne!(e.mpe_scene.response, old_response);
        for (name, window) in [
            ("input", mpe_ui::INPUT),
            ("last", mpe_ui::LAST),
            ("modulates", mpe_ui::MODULATES),
            ("response", mpe_ui::RESPONSE),
        ] {
            let bounds = window_bounds(window);
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("exp.{name}"),
                "expression",
                "live",
                "source expression display",
                bounds,
                delta,
                "source row only: monitored expression and velocity changed the live display",
            );
        }
        book.save("expression", window_frame(&mut e));

        activate_page(&mut e, BarTarget::Keyboard);
        lower_open(&mut e, Rail::Plugin, BarTarget::Arp);
        for (i, name) in arp_ui::KNOB_PARAMS.iter().enumerate() {
            let target = ArpTarget::Readout(i);
            let xy = arp_ui::centre(target);
            let bounds = live_hit_box(xy, |x, y| {
                e.in_arp((x, y)) && arp_ui::hit(x, y) == Some(target)
            });
            let before = window_frame(&mut e).clone();
            let p = at(&e, xy);
            click(&mut e, p);
            click(&mut e, p);
            assert!(matches!(e.typing,Some((Typed::Arp(n),_)) if n==i));
            assert!(keyed(&mut e, Key::Character("3".into())));
            let delta = shown_delta(&mut e, &before, bounds);
            book.source(
                &format!("{name}.readout"),
                "arp",
                "editing",
                "segmented arpeggio readout",
                bounds,
                delta,
                "source readout took live keyboard entry",
            );
            assert!(keyed(&mut e, Key::Escape));
        }
        for bank in ArpBank::ALL {
            for (i, label) in bank.words().iter().enumerate() {
                let target = ArpTarget::Tab(bank, i);
                let xy = arp_ui::centre(target);
                let bounds = live_hit_box(xy, |x, y| {
                    e.in_arp((x, y)) && arp_ui::hit(x, y) == Some(target)
                });
                let (ptr, want) = match bank {
                    ArpBank::Arp if i == 0 => (params.arp_on.as_ptr(), 1.),
                    ArpBank::Arp => (params.arp_latch.as_ptr(), 1.),
                    ArpBank::Direction => (params.arp_direction.as_ptr(), i as f32 / 4.),
                };
                assert!(context.automate(ptr, if want < 0.5 { 1. } else { 0. }));
                let before = window_frame(&mut e).clone();
                host.take();
                let p = at(&e, xy);
                click(&mut e, p);
                assert!(host.take().contains(&Call::Set(ptr, want)));
                assert!(context.automate(ptr, want));
                let delta = shown_delta(&mut e, &before, bounds);
                let id = format!("arp.{}", label.to_lowercase().replace('/', "_"));
                book.source(
                    &id,
                    "arp",
                    "selected",
                    "ARP direction and switch bank",
                    bounds,
                    delta,
                    "matched the ARP host binding and state",
                );
            }
        }
        book.save("arp", window_frame(&mut e));
        activate_page(&mut e, BarTarget::Arp);
        e.lower.slide = Some((Instant::now() - crate::presets::SLIDE * 2, false));

        activate_page(&mut e, BarTarget::Macro);
        assert!(e.macros_show());
        let cutoff = ca72_panel::controls::index("cutoff").unwrap();
        let target = e.renderer.arrangement().controls[cutoff].centre();
        for n in 0..macro_ui::MACROS {
            let rect = window_bounds(macro_ui::name_at(n));
            let xy = center(rect);
            let bounds = live_hit_box(xy, |x, y| macro_ui::hit(x, y) == Some(MacroTarget::Name(n)));
            let before = window_frame(&mut e).clone();
            let p = at(&e, xy);
            click(&mut e, p);
            click(&mut e, p);
            assert!(e.macro_view.typing.as_ref().is_some_and(|(k, _)| *k == n));
            for _ in 0..7 {
                keyed(&mut e, Key::Backspace);
            }
            let name = format!("M{}", n + 1);
            assert!(keyed(&mut e, Key::Character(name.clone())));
            assert!(keyed(&mut e, Key::Enter));
            assert_eq!(params.lfo_patch.name(n), name);
            let delta = shown_delta(&mut e, &before, rect);
            book.source(
                &format!("macro{}.name", n + 1),
                "macro",
                "editing and committed",
                "dot matrix macro name",
                bounds,
                delta,
                "double click and Enter changed the source macro name",
            );
            let xy = macro_ui::jack_at(n);
            let bounds = live_hit_box(xy, |x, y| macro_ui::hit(x, y) == Some(MacroTarget::Jack(n)));
            let before = window_frame(&mut e).clone();
            let p = at(&e, xy);
            let goal = at(&e, target);
            go(&mut e, p);
            press(&mut e);
            go(&mut e, goal);
            e.draw();
            assert_eq!(e.mod_scene.cord.as_ref().map(|c| c.from), Some(xy));
            let delta = shown_delta(&mut e, &before, bounds);
            release(&mut e);
            assert_eq!(
                params
                    .lfo_patch
                    .depth(Source::Macro(n), Destination::Cutoff),
                Some(0.25)
            );
            book.source(
                &format!("macro{}.jack", n + 1),
                "macro",
                "routed",
                "macro patch jack",
                bounds,
                delta,
                "live drag connected the selected macro to cutoff",
            );
            if n == 0 {
                book.source(
                    "modulation_overlay.routing_cable",
                    "macro",
                    "dragging",
                    "source cable at its jack endpoint",
                    bounds,
                    delta,
                    "pointer launched the live cable, and release assigned cutoff",
                );
            }
        }
        book.save("macro", window_frame(&mut e));

        activate_page(&mut e, BarTarget::Lfo);
        assert!(e.page_shows());
        for n in 0..4 {
            let places = ca72_panel::strip::lfo::places(n);
            let bounds = window_bounds(places.scope);
            assert!(context.automate(params.lfo_keys(n).on.as_ptr(), 0.));
            let before = window_frame(&mut e).clone();
            assert!(context.automate(params.lfo_keys(n).on.as_ptr(), 1.));
            let delta = shown_delta(&mut e, &before, bounds);
            assert!(e.lfo_scene_now().columns[n].on);
            book.source(
                &format!("lfo{}.scope", n + 1),
                "lfo",
                "running",
                "live scope trace",
                bounds,
                delta,
                "the source LFO switch changed this scope's trace",
            );
            let bounds = window_bounds(places.screen);
            let before = window_frame(&mut e).clone();
            params
                .lfo_patch
                .assign(Source::Lfo(n), Destination::Cutoff, 0.25)
                .unwrap();
            let delta = shown_delta(&mut e, &before, bounds);
            assert!(e.lfo_scene_now().columns[n].in_use);
            let p = at(&e, center(bounds));
            click(&mut e, p);
            assert!(
                e.learning
                    .menu()
                    .is_some_and(|m| m.title.contains("MODULATES"))
            );
            book.source(
                &format!("lfo{}.modulates", n + 1),
                "lfo",
                "assigned",
                "source modulation destinations",
                bounds,
                delta,
                "screen state reflected the assignment and opened its actual destination list",
            );
            e.learning.close_menu();
        }
        book.save("lfo", window_frame(&mut e));
    }
}
