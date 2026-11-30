use crate::learning::Item;

/// Map a production menu action to a contextual template in the source inventory.
/// The menu owns the bounds and enabled state. Some actions occur in several menus.
fn native_menu_id(item: Item, label: &str, context: &str) -> Option<String> {
    use crate::fx_view::FxAction;
    use crate::learning::ModItem;
    use crate::mod_wheel::Source;

    let id = match item {
        Item::Look(Skin::Worn) => "settings.look_realistic",
        Item::Look(Skin::Drawn) => "settings.look_classic",
        Item::Pack(_) => "settings.installed_look",
        Item::Lettering(Lettering::Standard) => "settings.lettering_standard",
        Item::Lettering(Lettering::Large) => "settings.lettering_large",
        Item::TicksTitles(TicksTitles::Standard) => "settings.print_standard",
        Item::TicksTitles(TicksTitles::Quiet) => "settings.print_quiet",
        Item::Dials(Law::Semitones) => "settings.dials_semitones",
        Item::Dials(Law::Hardware) => "settings.dials_hardware",
        Item::SizeMenu => "settings.window_size",
        Item::Size(_) => "settings_submenu.window_size_choice",
        Item::WhatsNew => "settings.whats_new",
        Item::HoverCables(_) => "settings.hover_cables",
        Item::WheelMenu(None) => "settings.wheel_source",
        Item::WheelMenu(Some(_)) => "settings_submenu.wheel_cc_choice",
        Item::WheelSource(Source::Cc(_)) if context == "wheel-cc" => {
            "settings_submenu.wheel_cc_choice"
        }
        Item::WheelSource(_) => "settings_submenu.wheel_source_choice",
        Item::MpeMenu => "settings.mpe_options",
        Item::MpeInput(_) => "settings_submenu.mpe_input",
        Item::TimbreRest(_) => "settings_submenu.timbre_rest",
        Item::StandaloneSettings => "settings.audio_midi",
        Item::Agents(true) => "settings.agents_allow",
        Item::Agents(false) => "settings.agents_off",
        Item::Setup(_) => "settings.agent_setup",
        Item::Not if label.starts_with("SETUP:") => "settings.agent_setup",
        Item::Not if context == "agent-status" => "settings.agent_status",
        Item::Not if context == "realtime" => "notices.realtime",
        Item::Show | Item::Hide => "settings_submenu.quality_shutter",
        Item::Learn => "settings_submenu.midi_learn",
        Item::Cancel => "settings_submenu.midi_cancel",
        Item::Remove => "settings_submenu.midi_remove",
        Item::List => "settings_submenu.midi_list",
        Item::Rect(n, _) => return Some(format!("osc{}_shape_mode", n + 1)),
        Item::GlideRange(_) => "glide_range",
        Item::BendRange(_) => "midi_bend_range",
        Item::Fx(FxAction::Replace(_)) => "fx_browser.replace",
        Item::Fx(FxAction::Remove(_)) => "fx_browser.remove",
        Item::Fx(FxAction::Retry(_)) => "fx_browser.retry",
        Item::Fx(FxAction::Unpin(_)) => "fx_browser.unpin",
        Item::Fx(FxAction::Parameters(_)) => "fx_browser.all_parameters",
        Item::Mod(ModItem::Repin(_)) => "fx_browser.repin",
        Item::Mod(ModItem::Unpin(_)) => "fx_browser.unpin",
        Item::Mod(ModItem::Wave(n, _)) => return Some(format!("lfo{}.wave_mode", n + 1)),
        Item::Mod(ModItem::Reverse(n)) => return Some(format!("lfo{}.reverse", n + 1)),
        Item::Mod(ModItem::Color(_, _)) => "modulation_overlay.lfo_colour",
        Item::Mod(ModItem::Edges(_, _)) => "modulation_overlay.lfo_edges",
        Item::Mod(ModItem::MacroColor(_, _)) => "modulation_overlay.macro_colour",
        Item::Mod(ModItem::Rename(_)) => "modulation_overlay.macro_rename",
        Item::Mod(ModItem::Depth(_, _, _)) => "modulation_overlay.depth",
        Item::Mod(ModItem::Remove(_, _)) => "modulation_overlay.remove",
        Item::Mod(ModItem::RemoveAll(_)) => "modulation_overlay.remove_all",
        Item::Mod(ModItem::Assign(_, _)) => "modulation_overlay.assign",
        _ => return None,
    };
    Some(id.to_owned())
}

fn replay_menu_at(e: &mut Editing, predicate: impl Fn(Item) -> bool) {
    let (_, _, _, [l, t, r, b], _, _) = e
        .learning
        .replay_rows(e.renderer.fonts())
        .into_iter()
        .find(|row| predicate(row.1))
        .expect("production menu row");
    let p = at(e, ((l + r) / 2.0, (t + b) / 2.0));
    click(e, p);
    e.draw();
}

fn native_menu_witness(
    e: &mut Editing,
    directory: &std::path::Path,
    report: &mut std::fs::File,
    context: &str,
) {
    use resvg::tiny_skia::IntRect;
    use std::io::Write;

    let rows = e.learning.replay_rows(e.renderer.fonts());
    assert!(!rows.is_empty(), "{context} was not opened");
    let active = window_frame(e).clone();
    e.learning.close_menu();
    let bare = window_frame(e).clone();
    for (i, item, label, [l, t, r, b], enabled, action) in rows {
        let Some(id) = native_menu_id(item, &label, context) else {
            continue;
        };
        let width = active.width();
        let height = active.height();
        let p = at(e, (l, t));
        let q = at(e, (r, b));
        let x = (p.x * e.dpr).ceil().max(0.0) as u32;
        let y = (p.y * e.dpr).ceil().max(0.0) as u32;
        let x1 = ((q.x * e.dpr).floor() as u32).min(width);
        let y1 = ((q.y * e.dpr).floor() as u32).min(height);
        let rect = IntRect::from_xywh(x as i32, y as i32, x1 - x, y1 - y)
            .expect("visible native menu item");
        let visible = active.clone_rect(rect).unwrap();
        let backing = bare.clone_rect(rect).unwrap();
        let changed = visible
            .data()
            .chunks_exact(4)
            .zip(backing.data().chunks_exact(4))
            .filter(|(a, b)| a != b)
            .count();
        assert!(changed > 0, "{id} not drawn in {context}");
        let file = format!("{context}-{i:02}.png");
        visible.save_png(directory.join(&file)).unwrap();
        writeln!(
            report,
            "{id}\t{context}\t{}\t{enabled}\t{x}\t{y}\t{x1}\t{y1}\t{changed}\t{action:?}\t{file}",
            label.replace('\t', " ")
        )
        .unwrap();
    }
}
