//! CA-72 controls from nih-plug, the panel, and the editor's separately drawn hit targets.
use std::collections::BTreeMap;

use ca72_panel::arrangement::hit_bounds;
use ca72_panel::controls::{Kind, Place};
use ca72_panel::presets::{self, BarTarget, PresetKey, Tab};
use ca72_panel::strip::{self, arp, fx, lfo, macros, mpe, velocity};
use ca72_panel::{Arrangement, art, interact, keyboard};
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;

use super::{Control, Manifest};

const PRESS: &[&str] = &["released", "pressed"];
const VALUE: &[&str] = &["blank", "live", "editing", "invalid"];
const DISPLAY: &[&str] = &["blank", "live"];
const LIGHT: &[&str] = &["off", "dim", "mid", "bright"];
const TAB: &[&str] = &["released", "pressed", "selected", "disabled"];
const ROW: &[&str] = &["normal", "hover", "selected", "disabled"];
type Point = (f64, f64);
type Window = (f64, f64, f64, f64);

fn rect((x, y, w, h): Window) -> (Point, [f64; 4]) {
    ((x + w / 2.0, y + h / 2.0), [x, y, x + w, y + h])
}

fn around((x, y): Point, (w, h): Point) -> (Point, [f64; 4]) {
    rect((x - w / 2.0, y - h / 2.0, w, h))
}

struct Inventory {
    manifest: Manifest,
    parameters: BTreeMap<String, (String, Vec<String>)>,
}

impl Inventory {
    #[allow(unsafe_code)] // nih-plug exposes parameter metadata through ParamPtr.
    fn new() -> Self {
        let params = Ca72Params::default();
        let parameters: BTreeMap<_, _> = params
            .param_map()
            .into_iter()
            .map(|(id, ptr, _group)| {
                // SAFETY: the pointers refer to params, which is alive for the entire walk.
                let (name, states) = unsafe {
                    let states = match ptr.step_count() {
                        Some(steps) if steps > 0 => (0..=steps)
                            .map(|i| ptr.normalized_value_to_string(i as f32 / steps as f32, false))
                            .collect(),
                        _ => ["minimum", "interpolated", "maximum"]
                            .map(String::from)
                            .to_vec(),
                    };
                    (ptr.name().to_owned(), states)
                };
                (id, (name, states))
            })
            .collect();
        Self {
            manifest: Manifest::default(),
            parameters,
        }
    }

    fn exclude(&mut self, id: &str, reason: &str) {
        assert!(self.parameters.remove(id).is_some(), "{id}");
        self.manifest.excluded.insert(id.into(), reason.into());
    }

    fn add(
        &mut self,
        surface: &str,
        id: &str,
        kind: &str,
        geometry: (Point, [f64; 4]),
        states: &[&str],
    ) -> &mut Control {
        let ((x, y), hit) = geometry;
        self.manifest.controls.push(Control {
            id: id.into(),
            label: id
                .rsplit('.')
                .next()
                .unwrap_or(id)
                .replace('_', " ")
                .to_uppercase(),
            kind: kind.into(),
            param: Vec::new(),
            surface: surface.into(),
            element: id.replace('.', "/"),
            states: states.iter().map(|s| (*s).into()).collect(),
            pos: [x, y],
            hit,
        });
        self.manifest
            .controls
            .last_mut()
            .expect("the control just added")
    }

    fn bind(&mut self, ids: &[&str], label: Option<&str>) {
        let control = self
            .manifest
            .controls
            .last_mut()
            .expect("the control to bind");
        for (i, id) in ids.iter().enumerate() {
            let (name, states) = self
                .parameters
                .remove(*id)
                .unwrap_or_else(|| panic!("parameter {id} is absent or was bound twice"));
            if i == 0 {
                control.label = label.unwrap_or(&name).into();
            }
            control.param.push((*id).into());
            control
                .states
                .extend(states.into_iter().map(|state| format!("{id}: {state}")));
        }
    }

    fn screen(&mut self, surface: &str, id: &str, window: Window, states: &[&str]) {
        self.add(surface, id, "display", rect(window), states);
    }

    // Repeated rows are templates over data (presets, MIDI CCs, plug-in discovery, etc.).
    // Their seed rectangles describe the lane within a concept overlay, in panel units.
    fn rows(&mut self, surface: &str, ids: &[&str]) {
        for (i, id) in ids.iter().enumerate() {
            self.add(
                surface,
                &format!("{surface}.{id}"),
                "row",
                around(
                    (
                        310.0 + (i % 6) as f64 * 480.0,
                        1165.0 + (i / 6) as f64 * 88.0,
                    ),
                    (438.0, 66.0),
                ),
                ROW,
            );
        }
    }
}

pub fn read(arrangement: &Arrangement) -> Manifest {
    let mut inventory = Inventory::new();
    inventory.exclude(
        "bypass",
        "Host bypass has no editor switch. The instrument has its own POWER parameter.",
    );
    inventory.exclude(
        "lock",
        "Circuit lock is available through automation and presets and has no editor hit target.",
    );
    inventory.exclude("filter_mode", "Legacy host LO/HI compatibility. The visible selector operates filter_shape and clears the legacy override.");

    panel(&mut inventory, arrangement);
    let mut dormant_jacks = art::jacks(arrangement).into_iter();
    for id in ["glide_jack", "decay_jack"] {
        let (x, y, radius, nut) = dormant_jacks.next().expect("dormant jack");
        assert!(nut);
        let diameter = 2.0 * (radius + 6.0);
        inventory.add(
            "wheels",
            id,
            "jack",
            around((x, y), (diameter, diameter)),
            &["inactive"],
        );
    }
    rail_and_global(&mut inventory);
    keys_and_modulation(&mut inventory);
    drawers(&mut inventory);
    overlays(&mut inventory, arrangement);

    assert!(
        inventory.parameters.is_empty(),
        "unassigned editor parameters: {:?}",
        inventory.parameters.keys().collect::<Vec<_>>()
    );
    let manifest = &mut inventory.manifest;
    manifest.controls.sort_by(|a, b| a.id.cmp(&b.id));
    std::mem::take(manifest)
}

fn panel(inv: &mut Inventory, arrangement: &Arrangement) {
    for c in &arrangement.controls {
        let surface = match c.place {
            Place::Panel => "upper",
            Place::Column => "wheels",
            Place::Strip => "global",
            Place::Arp => "arp",
            Place::Mpe => "exp",
            Place::Lfo => "lfo",
            Place::Macro => "macro",
        };
        let kind = match c.kind {
            Kind::Knob { .. } => "knob",
            Kind::Selector(_) => "selector",
            Kind::Rocker { .. } => "switch",
            Kind::Toggle { .. } => "toggle",
            Kind::Wheel { .. } => "wheel",
            Kind::Key => "button",
            Kind::Jack => "jack",
        };
        let (x, y) = c.centre();
        let [l, t, r, b] = match c.kind {
            Kind::Toggle { across: false, .. } => interact::TOGGLE_HIT,
            Kind::Toggle { across: true, .. } => interact::TOGGLE_HIT_ACROSS,
            Kind::Wheel { .. } => {
                let (x, y) = (36.0 * art::WHEEL_SCALE, 79.0 * art::WHEEL_SCALE);
                [-x, -y, x, y]
            }
            Kind::Jack => {
                let r = lfo::JACK_R + 10.0;
                [-r, -r, r, r]
            }
            _ => hit_bounds(&c.kind),
        };
        let states = match c.kind {
            Kind::Rocker { .. } | Kind::Key => PRESS,
            Kind::Jack => &["open", "dragging", "routed"][..],
            _ => &[],
        };
        inv.add(
            surface,
            c.param,
            kind,
            ((x, y), [x + l, y + t, x + r, y + b]),
            states,
        );
        let primary = if c.param == "filter_mode" {
            "filter_shape"
        } else {
            c.param
        };
        let mut params = vec![primary];
        let linked = if let Some(stem) = c.param.strip_suffix("_waveform") {
            Some(format!("{stem}_shape"))
        } else if let Some(stem) = c.param.strip_suffix("_frequency") {
            Some(format!("{stem}_division"))
        } else if let Some(stem) = c.param.strip_suffix("_shape_mod") {
            Some(format!("{stem}_shape_mod_dir"))
        } else {
            c.param
                .strip_suffix("_rate")
                .filter(|_| c.place == Place::Lfo)
                .map(|stem| format!("{stem}_division"))
        };
        params.extend(linked.as_deref());
        inv.bind(&params, Some(c.label));
    }
    inv.add(
        "upper",
        "power",
        "switch",
        around(arrangement.power_at(), (52.0, 128.0)),
        PRESS,
    );
    inv.bind(&["power"], None);
    for (id, (x, y), size, states) in [
        ("power_lamp", arrangement.lamp, (80.0, 80.0), LIGHT),
        ("overload", arrangement.overload, (60.0, 60.0), LIGHT),
        (
            "quality_indicator",
            arrangement.ultra,
            (116.0, 96.0),
            &["hidden", "LO hamster", "HI lamp", "ULTRA coil"][..],
        ),
    ] {
        let point = if id == "quality_indicator" {
            arrangement.ultra_at()
        } else {
            (x, y + art::TOP)
        };
        inv.add("upper", id, "lamp", around(point, size), states);
    }
    if let Some((x, y, radius)) = arrangement
        .phones
        .or_else(|| Arrangement::official().phones)
    {
        inv.add(
            "upper",
            "phones",
            "jack",
            around((x, y + art::TOP), (2.0 * radius, 2.0 * radius)),
            &["inactive"],
        );
    }
}

fn rail_and_global(inv: &mut Inventory) {
    for &(x, w, target) in strip::Rail::Effects.keys() {
        let (id, states) = match target {
            BarTarget::Panel => ("panel", TAB),
            BarTarget::Star => ("star", TAB),
            BarTarget::Prev => ("prev", PRESS),
            BarTarget::Name => ("name", DISPLAY),
            BarTarget::Next => ("next", PRESS),
            BarTarget::Save => ("save", PRESS),
            BarTarget::Settings => ("settings", PRESS),
            BarTarget::Global => ("global", TAB),
            BarTarget::Keyboard => ("keys", TAB),
            BarTarget::Arp => ("arp", TAB),
            BarTarget::Fx => ("fx", TAB),
            BarTarget::Mpe => ("exp", TAB),
            BarTarget::Lfo => ("lfo", TAB),
            BarTarget::Macro => ("macro", TAB),
        };
        inv.add(
            "rail",
            &format!("rail.{id}"),
            "button",
            around((x, strip::RAIL_Y), (w, strip::KEY_H)),
            states,
        );
    }
    inv.screen(
        "rail",
        "rail.name",
        strip::Rail::Effects.name(),
        &["blank", "named", "dirty", "browser_open"],
    );
    for bank in strip::Bank::ALL {
        for (i, word) in bank.words().iter().enumerate() {
            let name = match bank {
                strip::Bank::Mode => "voice_mode",
                strip::Bank::Stereo => "stereo_mode",
                strip::Bank::Placement => "placement",
                strip::Bank::Auto => "auto_gain",
            };
            let id = format!("global.{name}.{}", word.to_lowercase());
            inv.add("global", &id, "tab", around(bank.tab(i), strip::TAB), TAB)
                .label = (*word).into();
            match (bank, i) {
                (strip::Bank::Mode, 1) => inv.bind(&["poly"], Some(word)),
                (strip::Bank::Mode, 2) => inv.bind(&["unison"], Some(word)),
                (strip::Bank::Stereo, 1) => inv.bind(&["doubled"], Some(word)),
                (strip::Bank::Placement, 1) => inv.bind(&["placement"], Some(word)),
                (strip::Bank::Auto, 0) => inv.bind(&["auto_gain"], Some(word)),
                _ => (),
            }
        }
    }
    for readout in strip::Readout::ALL {
        let id = format!("global.{}", format!("{readout:?}").to_lowercase());
        inv.screen(
            "global",
            &id,
            readout.window(),
            if readout.typed() { VALUE } else { DISPLAY },
        );
    }
    inv.screen(
        "global",
        "global.voice_field",
        strip::DISPLAY,
        &["idle", "scatter", "double"],
    );
    let radius = (velocity::JACK_R + 10.0) * 2.0;
    inv.add(
        "wheels",
        "velocity_jack",
        "jack",
        around(velocity::jack_at(), (radius, radius)),
        &["open", "dragging", "routed"],
    );
    for (n, window) in velocity::lamp_windows().enumerate() {
        inv.add(
            "wheels",
            &format!("velocity_lamp.{}", n + 1),
            "lamp",
            rect(window),
            LIGHT,
        );
    }
    inv.add(
        "window",
        "resize_grip",
        "grip",
        rect((
            art::GRIP[0],
            art::GRIP[1],
            art::GRIP[2] - art::GRIP[0],
            art::GRIP[3] - art::GRIP[1],
        )),
        &["idle", "dragging"],
    );
}

fn keys_and_modulation(inv: &mut Inventory) {
    let root = keyboard::Scene::default().root;
    for note in root..root + keyboard::KEYS as u8 {
        let [x0, y0, x1, y1] = keyboard::rect(root, note).expect("key in the visible range");
        let (mut centre, hit) = rect((x0, y0, x1 - x0, y1 - y0));
        // White keys' rectangular bounds include the adjacent black keys' notches.
        if !keyboard::black(note) {
            centre.1 = y1 - 50.0;
        }
        assert_eq!(
            keyboard::hit(root, centre.0, centre.1),
            Some(keyboard::Target::Note(note))
        );
        inv.add(
            "keys",
            &format!("key.{}", note - root + 1),
            if keyboard::black(note) {
                "black_key"
            } else {
                "white_key"
            },
            (centre, hit),
            PRESS,
        )
        .label = keyboard::label(note);
    }
    for (x, w, _, target) in keyboard::OCTAVE_BUTTONS {
        let id = if target == keyboard::Target::Up {
            "octave_up"
        } else {
            "octave_down"
        };
        inv.add(
            "keys",
            id,
            "button",
            around((x, keyboard::HEADER), (w, keyboard::BUTTON_H)),
            TAB,
        );
    }
    inv.screen(
        "keys",
        "keyboard_range",
        keyboard::RANGE_WINDOW,
        &["current", "lowest", "highest"],
    );
    for n in 0..macros::MACROS {
        let prefix = format!("macro{}", n + 1);
        inv.screen(
            "macro",
            &format!("{prefix}.name"),
            macros::name_at(n),
            VALUE,
        );
        inv.add(
            "macro",
            &format!("{prefix}.jack"),
            "jack",
            around(macros::jack_at(n), (53.0, 53.0)),
            &["open", "dragging", "routed"],
        );
    }
    for n in 0..4 {
        let prefix = format!("lfo{}", n + 1);
        let places = lfo::places(n);
        inv.screen(
            "lfo",
            &format!("{prefix}.scope"),
            places.scope,
            &["off", "running", "triggered"],
        );
        inv.screen(
            "lfo",
            &format!("{prefix}.modulates"),
            places.screen,
            &["unassigned", "assigned"],
        );
        for (part, suffix) in [("wave_mode", "shape_mode"), ("reverse", "reverse")] {
            let id = format!("{prefix}.{part}");
            let x = lfo::centre(n);
            let y = if part == "reverse" { 1240.0 } else { 1155.0 };
            inv.add("lfo_menu", &id, "row", around((x, y), (270.0, 52.0)), ROW);
            inv.bind(&[&format!("{prefix}_{suffix}")], None);
        }
    }
}

fn drawers(inv: &mut Inventory) {
    for bank in arp::ArpBank::ALL {
        for (i, word) in bank.words().iter().enumerate() {
            let id = format!("arp.{}", word.to_lowercase().replace('/', "_"));
            inv.add("arp", &id, "button", around(bank.tab(i), arp::TAB), TAB)
                .label = (*word).into();
            match (bank, i) {
                (arp::ArpBank::Arp, 0) => inv.bind(&["arp_on"], Some(word)),
                (arp::ArpBank::Arp, 1) => inv.bind(&["arp_latch"], Some(word)),
                (arp::ArpBank::Direction, 0) => inv.bind(&["arp_direction"], Some(word)),
                _ => (),
            }
        }
    }
    for (n, id) in arp::KNOB_PARAMS.iter().enumerate() {
        inv.screen("arp", &format!("{id}.readout"), arp::readout(n), VALUE);
    }
    for (n, id) in mpe::KNOB_PARAMS.iter().enumerate() {
        inv.screen("exp", &format!("{id}.readout"), mpe::readout(n), VALUE);
    }
    for (id, window) in [
        ("input", mpe::INPUT),
        ("last", mpe::LAST),
        ("response", mpe::RESPONSE),
        ("modulates", mpe::MODULATES),
    ] {
        inv.screen("exp", &format!("exp.{id}"), window, DISPLAY);
    }
    let drawer = presets::DrawerScene::default();
    let drawer_point = |(x, y)| (x, y + presets::DRAWER_TOP);
    for key in PresetKey::ALL {
        let (x, y) = key.centre();
        assert_eq!(
            presets::drawer_hit(&drawer, x, y),
            Some(presets::DrawerTarget::Key(key))
        );
        let id = format!("presets.{}", key.legend().to_lowercase().replace(' ', "_"));
        inv.add(
            "presets",
            &id,
            "button",
            around(drawer_point((x, y)), key.size()),
            TAB,
        );
    }
    for tab in [Tab::All, Tab::Factory, Tab::Mine, Tab::Favourites] {
        let (x, y) = presets::tab_centre(tab);
        assert_eq!(
            presets::drawer_hit(&drawer, x, y),
            Some(presets::DrawerTarget::Tab(tab))
        );
        let id = format!("presets.{}", format!("{tab:?}").to_lowercase());
        inv.add(
            "presets",
            &id,
            "tab",
            around(drawer_point((x, y)), (190.0, 31.0)),
            TAB,
        );
    }
    inv.add(
        "presets",
        "presets.search",
        "field",
        around(drawer_point(presets::search_centre()), (675.0, 46.0)),
        VALUE,
    );
    inv.add(
        "presets",
        "presets.update",
        "button",
        around(drawer_point(presets::update_centre()), (186.0, 53.0)),
        TAB,
    );
    // The browser repeats its visible row, star and tag templates for user data.
    inv.rows(
        "preset_list",
        &[
            "row",
            "star",
            "tag_chip",
            "preset_name",
            "preset_tags",
            "update_status",
        ],
    );
    inv.rows(
        "preset_edit",
        &[
            "edit_field",
            "save_name",
            "save_tags",
            "confirm",
            "cancel",
            "delete_message",
            "status",
        ],
    );
    inv.rows(
        "midi_list",
        &[
            "row",
            "learn",
            "cancel",
            "remove",
            "controller_value",
            "reserved",
            "status",
        ],
    );
}

fn overlays(inv: &mut Inventory, arrangement: &Arrangement) {
    // The menu rows are sourced from editor.rs::context_menu and
    // learning.rs::{Item, ModItem, open_settings_menu}. Hardware-backed parameters retain
    // their separate bindings even when operated in the same menu.
    for (n, id) in [
        "osc1_shape_mode",
        "osc2_shape_mode",
        "osc3_shape_mode",
        "glide_range",
        "midi_bend_range",
    ]
    .iter()
    .enumerate()
    {
        inv.add(
            "parameter_menu",
            id,
            "row",
            around((300.0 + n as f64 * 520.0, 1120.0), (420.0, 60.0)),
            ROW,
        );
        inv.bind(&[id], None);
    }
    inv.rows(
        "settings",
        &[
            "look_realistic",
            "look_classic",
            "installed_look",
            "lettering_standard",
            "lettering_large",
            "print_standard",
            "print_quiet",
            "dials_semitones",
            "dials_hardware",
            "window_size",
            "whats_new",
            "hover_cables",
            "wheel_source",
            "mpe_options",
            "audio_midi",
            "agents_allow",
            "agents_off",
            "agent_status",
            "agent_setup",
        ],
    );
    inv.rows(
        "settings_submenu",
        &[
            "window_size_choice",
            "wheel_source_choice",
            "wheel_cc_choice",
            "mpe_input",
            "timbre_rest",
            "quality_shutter",
            "midi_learn",
            "midi_cancel",
            "midi_remove",
            "midi_list",
        ],
    );
    inv.rows(
        "modulation_overlay",
        &[
            "routing_cable",
            "assignment_ring",
            "source",
            "target",
            "depth",
            "remove",
            "remove_all",
            "assign",
            "lfo_colour",
            "lfo_edges",
            "macro_colour",
            "macro_rename",
            "value_entry",
            "entry_status",
            "tooltip",
            "midi_map_mark",
        ],
    );
    for key in art::TempoKey::ALL {
        let id = format!("standalone.{}", format!("{key:?}").to_lowercase());
        let (w, h) = art::TEMPO_KEY;
        inv.add(
            "standalone",
            &id,
            "button",
            around(art::tempo_key_at(arrangement, key), (w + 8.0, h + 12.0)),
            TAB,
        );
    }
    let (x, y, width, height) = art::tempo_window(arrangement.plate_at());
    let surround = art::TEMPO_SURROUND;
    inv.screen(
        "standalone",
        "standalone.tempo",
        (
            x - surround,
            y - surround,
            width + 2.0 * surround,
            height + 2.0 * surround,
        ),
        VALUE,
    );
    standalone_settings(inv);
    for i in 0..fx::SLOTS {
        let id = format!("fx.slot{}", i + 1);
        inv.add(
            "fx",
            &format!("{id}.name"),
            "display",
            around(fx::centre(fx::FxTarget::Name(i)), fx::SCREEN),
            &["empty", "loading", "ready", "bypassed", "error"],
        );
        inv.add(
            "fx",
            &format!("{id}.on"),
            "button",
            around(fx::tab(i), strip::TAB),
            TAB,
        );
        for pin in 0..fx::PINS {
            let id = format!("{id}.pin{}", pin + 1);
            let (x, y, w, h) = fx::pin_screen(i, pin);
            inv.add(
                "fx_pins",
                &format!("{id}.value"),
                "field",
                rect((x, y, w - 34.0, h)),
                VALUE,
            );
            inv.add(
                "fx_pins",
                &format!("{id}.menu"),
                "button",
                rect((x + w - 34.0, y, 34.0, h)),
                TAB,
            );
            let diameter = 2.0 * (art::STD.skirt + 12.0);
            inv.add(
                "fx_pins",
                &id,
                "knob",
                around(fx::pin_at(i, pin), (diameter, diameter)),
                &[
                    "empty",
                    "minimum",
                    "interpolated",
                    "maximum",
                    "detent",
                    "learning",
                ],
            );
        }
    }
    inv.add(
        "fx",
        "fx.lock",
        "button",
        around(fx::lock_tab(), strip::TAB),
        TAB,
    );
    inv.rows(
        "fx_browser",
        &[
            "search",
            "effect_row",
            "all_parameters",
            "pinned_parameters",
            "parameter_row",
            "pin",
            "value",
            "step",
            "replace",
            "remove",
            "retry",
            "repin",
            "unpin",
            "confirmation",
            "status",
        ],
    );
    for order in fx::FxOrder::ALL {
        let id = format!("fx.order.{}", format!("{order:?}").to_lowercase());
        let x = 310.0 + (order as u8) as f64 * 450.0;
        inv.add(
            "fx_browser",
            &id,
            "tab",
            around((x, 1560.0), (400.0, 52.0)),
            TAB,
        );
    }
    inv.rows(
        "notices",
        &[
            "release_notes",
            "release_notes_scroll",
            "release_notes_close",
            "update",
            "realtime",
            "standalone_error",
            "standalone_error_close",
            "settings_status",
        ],
    );
    // The first-use ULTRA press consumes the entire visible viewport and sets NoteRead.
    // The compact variant clips this same action at the bottom of the rail.
    let [l, t, r, b] = [0.0, arrangement.panel.top(), art::W, art::H];
    inv.add(
        "notices",
        "notices.ultra_notice_dismiss",
        "action",
        rect((l, t, r - l, b - t)),
        &[
            "shown expanded",
            "shown compact",
            "dismissed and read persisted",
        ],
    )
    .label = "ULTRA · HIGH FIDELITY".into();
}

fn standalone_settings(inv: &mut Inventory) {
    let source = include_str!("../../src/standalone_settings.rs");
    let constant = |name| {
        source
            .split_once(&format!("const {name}: f64 = "))
            .expect("dialog layout constant")
            .1
            .split_once(';')
            .expect("constant terminator")
            .0
            .parse::<f64>()
            .expect("numeric layout constant")
    };
    let (x, y, w, h, row_y, row_h) = (
        constant("X"),
        constant("Y"),
        constant("WIDTH"),
        constant("HEIGHT"),
        constant("ROW_Y"),
        constant("ROW_H"),
    );
    let surface = "standalone_settings";
    let mut add = |id: &str, label: &str, kind, bounds: Window, states| {
        inv.add(
            surface,
            &format!("{surface}.{id}"),
            kind,
            rect(bounds),
            states,
        )
        .label = label.into();
    };
    let rows = [
        ("output_device", "OUTPUT DEVICE"),
        ("output_channels", "OUTPUT CHANNELS"),
        ("external_input", "EXTERNAL INPUT"),
        ("input_channels", "INPUT CHANNELS"),
        ("sample_rate", "SAMPLE RATE"),
        ("buffer_size", "BUFFER REQUEST"),
        ("midi_inputs", "MIDI INPUTS"),
        ("midi_channel", "MIDI CHANNEL"),
        ("tempo", "TEMPO"),
    ];
    assert!(source.contains("const ROWS: usize = 9;"));
    for (index, (id, label)) in rows.into_iter().enumerate() {
        assert!(source.contains(&format!("\"{label}\"")));
        add(
            id,
            label,
            "field",
            (x, row_y + index as f64 * row_h, w, row_h),
            &["rest", "focused", "open", "selected"],
        );
    }
    let button_y = y + h - 125.0;
    add(
        "refresh",
        "REFRESH",
        "button",
        (x + 45.0, button_y, 285.0, 75.0),
        &["released", "focused", "pressed"],
    );
    add(
        "cancel",
        "CANCEL",
        "button",
        (x + w - 710.0, button_y, 305.0, 75.0),
        &["released", "focused", "pressed"],
    );
    add(
        "apply_done",
        "DONE",
        "button",
        (x + w - 365.0, button_y, 315.0, 75.0),
        &[
            "done", "apply", "applying", "disabled", "focused", "pressed",
        ],
    );

    // Representative ten-choice viewport. Its actual row and count depend on the live devices.
    let menu_width = w - 570.0;
    let menu_height = 10.0 * 64.0 + 72.0;
    let menu_x = x + 535.0;
    let menu_y = (row_y + rows.len() as f64 * row_h)
        .min(button_y - menu_height - 15.0)
        .max(y + 190.0);
    let footer_y = menu_y + 640.0;
    add(
        "menu_choice",
        "CHOICE",
        "row",
        (menu_x, menu_y, menu_width, 64.0),
        ROW,
    );
    add(
        "menu_previous",
        "PREVIOUS PAGE",
        "button",
        (menu_x, footer_y, menu_width / 2.0, 72.0),
        TAB,
    );
    add(
        "menu_next",
        "NEXT PAGE",
        "button",
        (menu_x + menu_width / 2.0, footer_y, menu_width / 2.0, 72.0),
        TAB,
    );

    let status_y = row_y + rows.len() as f64 * row_h + 50.0;
    for (id, label, baseline) in [
        ("audio_backend", "AUDIO BACKEND", y + 153.0),
        ("status", "STATUS", status_y),
        ("error", "ISSUE", status_y + 67.0),
    ] {
        add(
            id,
            label,
            "display",
            (x + 55.0, baseline - 31.0, w - 110.0, 40.0),
            DISPLAY,
        );
    }
    add(
        "realtime_warning",
        "REALTIME WARNING",
        "display",
        (x + 55.0, status_y + 38.0, w - 110.0, 106.0),
        &["hidden", "detail", "remedy", "with other issue"],
    );
    add(
        "audio_clock_note",
        "AUDIO CLOCK NOTE",
        "display",
        (x + 55.0, status_y + 105.0, w - 110.0, 73.0),
        &["baseline", "below realtime warning"],
    );
}
